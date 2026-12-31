"""Collect help and tool schemas only. Never call upstream desktop tools."""
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import hashlib
import json
import re
from typing import NotRequired, TypedDict
from dataclasses import dataclass


@dataclass(frozen=True)
class Help:
    usage: str
    commands: tuple[str, ...]
    options: tuple[str, ...]


@dataclass(frozen=True)
class Tool:
    name: str
    fields: tuple[str, ...]
    risk: str
    digest: str


def parse_help(raw: str) -> Help:
    section = ""
    usage = ""
    commands: list[str] = []
    options: list[str] = []
    for line in raw.splitlines():
        if line.startswith("Usage: "):
            usage = line.removeprefix("Usage: ")
        elif line and not line.startswith(" "):
            section = line
        elif section == "Commands:":
            command = re.match(r"^  ([A-Za-z0-9_-]+)(?:\s|$)", line)
            if command and command[1] != "help":
                commands.append(command[1])
        elif section == "Options:" and re.match(r"^(?:  -|      --)", line):
            options.append(re.split(r"  +", line.strip())[0])
    if not usage:
        raise ValueError("Missing usage")
    return Help(usage, tuple(commands), tuple(options))


class Schema(TypedDict):
    properties: NotRequired[dict[str, object]]
    required: NotRequired[list[str]]



class Descriptor(TypedDict):
    name: str
    inputSchema: Schema
    risk: NotRequired[dict[str, str]]


class Listing(TypedDict):
    tools: list[Descriptor]
    nextCursor: NotRequired[str]


class Frame(TypedDict):
    id: NotRequired[int]
    result: NotRequired[Listing]


def project(items: list[Descriptor]) -> tuple[Tool, ...]:
    found: dict[str, Tool] = {}
    for item in items:
        name = item["name"]
        if not name or name in found:
            raise ValueError("Invalid or duplicate tool name")
        schema = item["inputSchema"]
        required = set(schema.get("required", []))
        fields = tuple(key + ("*" if key in required else "") for key in sorted(schema.get("properties", {})))
        digest = hashlib.sha256(json.dumps(schema, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        found[name] = Tool(name, fields, item.get("risk", {}).get("class", ""), digest)
    if not found:
        raise ValueError("No tools returned")
    return tuple(found[name] for name in sorted(found))


def read_tools(raw: str) -> tuple[Tool, ...]:
    for line in raw.splitlines():
        frame: Frame = json.loads(line)
        if frame.get("id") == 2:
            if "result" not in frame or frame["result"].get("nextCursor"):
                raise ValueError("Incomplete discovery")
            return project(frame["result"]["tools"])
    raise ValueError("No tools/list response")


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
AGENT = BUILD / "agent-pin/target/debug/agent-desktop"
CUA = BUILD / "cua-pin/libs/cua-driver/rust/target/debug/cua-driver"
FERRO = BUILD / "ferro-desktop"


@dataclass(frozen=True)
class Probe:
    binary: Path
    home: Path

    def run(self, *args: str, stdin: str = "") -> str:
        env = {"PATH": os.defpath, "HOME": str(self.home), "CUA_HOME": str(self.home / ".cua"),
               "DO_NOT_TRACK": "1", "CUA_TELEMETRY": "0", "NO_COLOR": "1", "COLUMNS": "200"}
        result = subprocess.run([self.binary, *args], cwd=self.home, env=env, capture_output=True,
                                text=True, input=stdin, timeout=20)
        if result.returncode:
            raise RuntimeError(f"{self.binary.name} {args} failed {result.returncode}: {result.stderr[:400]}")
        return result.stdout

    def cli(self, *path: str) -> list[Help]:
        entry = parse_help(self.run(*path, "--help"))
        entries = [entry]
        for command in entry.commands:
            entries.extend(self.cli(*path, command))
        return entries

    def discover(self, *flags: str) -> tuple[Tool, ...]:
        init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                           "clientInfo": {"name": "inventory", "version": "1.0.0"}}}
        frames = [init, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                  {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}]
        return read_tools(self.run("mcp", *flags, stdin="".join(json.dumps(frame) + "\n" for frame in frames)))


class PortableTool(TypedDict):
    name: str
    input_schema: Schema


class Contract(TypedDict):
    tools: list[PortableTool]
    contract_version: str


def pinned(path: str) -> str:
    pin = subprocess.check_output(["git", "rev-parse", "HEAD:" + path], cwd=ROOT, text=True).strip()
    checkout = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT/path, text=True).strip()
    if checkout != pin:
        raise ValueError(f"Expected {path} at {pin}")
    return pin


def code(value: str) -> str:
    return chr(96) + value.replace("|", "\\|") + chr(96)


def cli_rows(version: str, entries: list[Help]) -> list[str]:
    common = set.intersection(*(set(entry.options) for entry in entries))
    lines = [f"## {version} CLI", "", f"{len(entries)} help pages including the root command.", ""]
    if common:
        lines.extend(["Options shared across these pages include " + ", ".join(map(code, sorted(common))) + ".", ""])
    lines.extend(["| Usage | Other options |", "| --- | --- |"])
    for entry in entries:
        flags = ", ".join(code(option) for option in entry.options if option not in common)
        lines.append(f"| {code(entry.usage)} | {flags or '—'} |")
    return lines + [""]


def tool_rows(label: str, tools: tuple[Tool, ...], implemented: tuple[Tool, ...] | None) -> list[str]:
    local = {t.name: t for t in (implemented or ())}
    lines = [f"## {label}", "", f"{len(tools)} advertised tools.", "",
             "| Tool | Input fields | Risk | Schema fingerprint | Ferro discovery |",
             "| --- | --- | --- | --- | --- |"]
    for tool in tools:
        match = local.get(tool.name)
        status = "local schema" if implemented is None else "absent"
        if match:
            status = "same schema" if match.digest == tool.digest else "different schema"
        fields = ", ".join(map(code, tool.fields)) or "—"
        lines.append(f"| {code(tool.name)} | {fields} | {tool.risk or '—'} | {code(tool.digest[:12])} | {status} |")
    return lines + [""]


def generate(home: Path) -> str:
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise ValueError("This baseline is for macOS arm64")
    agent, cua = Probe(AGENT, home), Probe(CUA, home)
    av, cv = agent.run("--version").strip(), cua.run("--version").strip()
    contract: Contract = json.loads((ROOT / "deps/cuda-drivers/libs/cua-driver/contract/manifest.json").read_text())
    portable = project([Descriptor(name=item["name"], inputSchema=item["input_schema"]) for item in contract["tools"]])
    local = Probe(FERRO,home)
    ferro = local.discover()
    packed = local.discover("--packed-mcp")
    legacy = local.discover("--legacy-mcp")
    text_only = local.discover("--text-only")
    lines = ["# Interface inventory for macOS arm64", "",
             "Generated by " + code("python3 -B ci/inventory.py") + " from pinned development builds. See the [reproduction steps](parity.md#reproduce-the-interface-inventory).", "",
             f"- {av} at {code(pinned('deps/agent-desktop'))}",
             f"- {cv} at {code(pinned('deps/cuda-drivers'))}",
             f"- Cua portable contract {contract['contract_version']}", "",
             "Help pages and tool discovery establish what is advertised. They do not prove behavior. A trailing asterisk marks a required top-level field. Fingerprints are the first 12 hex characters of SHA-256 over sorted compact input schema JSON, including descriptions and nested options. Risk labels are supplied by the server. A dash means no value was advertised.", "",
             "Cua discovery uses a direct process with the overlay disabled and no extra grants. The packed, legacy and text-only tables compare with the matching Ferro profiles. Other upstream tables compare against default Ferro MCP. The four local tables record what Ferro advertises without comparing a tool to itself. Daemon, embedded, restricted-policy and other OS inventories remain open.", ""]
    lines.extend(cli_rows(av, agent.cli()))
    lines.extend(cli_rows(cv, cua.cli()))
    for label, tools in [("agent-desktop MCP", agent.discover()), ("Cua portable SDK", portable),
                         ("Cua packed MCP", cua.discover("--direct", "--no-overlay")),
                         ("Cua legacy MCP", cua.discover("--direct", "--no-overlay", "--legacy-mcp")),
                         ("Cua text-only MCP", cua.discover("--direct", "--no-overlay", "--text-only")),
                         ("Ferro MCP", ferro), ("Ferro packed MCP",packed), ("Ferro legacy MCP", legacy), ("Ferro text-only MCP",text_only)]:
        profile: tuple[Tool, ...] | None = ferro
        if label.startswith("Ferro "):
            profile = None
        elif label == "Cua packed MCP":
            profile = packed
        elif label == "Cua legacy MCP":
            profile = legacy
        elif label == "Cua text-only MCP":
            profile = text_only
        lines.extend(tool_rows(label,tools,profile))
    return "\n".join(lines)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=BUILD) as work:
        print(generate(Path(work)), end="")
