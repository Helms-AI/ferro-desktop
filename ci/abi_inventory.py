"""Audit public C declarations against a local release build on macOS."""
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from inventory import ROOT, pinned


@dataclass(frozen=True)
class Contract:
    name: str
    repository: str
    header: str
    prefix: str


REFERENCES = (
    Contract("agent-desktop", "deps/agent-desktop", "crates/ffi/include/agent_desktop.h", "ad_"),
    Contract("Cua Driver", "deps/cuda-drivers", "libs/cua-driver/rust/include/cua_driver_abi.h", "cua_"),
)


def declarations(path: Path, prefix: str) -> dict[str, str]:
    output = subprocess.check_output(["clang", "-std=c11", "-fsyntax-only", "-Xclang", "-ast-dump=json",
                                      "-x", "c", path], text=True)
    ast: object = json.loads(output)
    if not isinstance(ast, dict) or not isinstance(ast.get("inner"), list):
        raise ValueError("Missing Clang translation unit")
    signatures: dict[str, str] = {}
    for node in ast["inner"]:
        if not isinstance(node, dict) or node.get("kind") != "FunctionDecl":
            continue
        name, info = node.get("name"), node.get("type")
        if not isinstance(name, str) or not name.startswith(prefix):
            continue
        if not isinstance(info, dict) or not isinstance(signature := info.get("qualType"), str):
            raise ValueError(f"Missing signature for {name}")
        if name in signatures and signatures[name] != signature:
            raise ValueError(f"Conflicting declarations for {name}")
        signatures[name] = signature
    if not signatures:
        raise ValueError(f"No declarations in {path.name}")
    return signatures


def report() -> str:
    local: dict[str, str] = {}
    for contract in REFERENCES:
        name = Path(contract.header).name
        header = ROOT / "plugin/include" / name
        if header.read_bytes() != (ROOT / "embedded" / name).read_bytes():
            raise ValueError(f"Rebuild the plugin to update {name}")
        local.update(declarations(header, ""))
    binary = ROOT / "plugin/runtime/libferro_desktop.dylib"
    symbols = subprocess.check_output(["nm", "-gUj", binary], text=True).splitlines()
    exports = {symbol[1:] for symbol in symbols if symbol.startswith(("_ad_", "_cua_"))}
    public = {name for name in local if name.startswith(("ad_", "cua_"))}
    if exports != public:
        raise ValueError(f"Header and library disagree on {sorted(exports ^ public)}")
    lines = ["# Embedded interfaces on macOS arm64", "",
             "Run `sh ci/build-plugin.sh` followed by `python3 -B ci/abi_inventory.py` with both pins checked out.",
             "Clang supplies C function types. The export column checks the packaged library with nm.",
             "Matching type spellings do not verify structure layout, enum values, lifetimes or runtime behavior.", ""]
    remaining = set(exports)
    for contract in REFERENCES:
        revision = pinned(contract.repository)
        entries = declarations(ROOT / contract.repository / contract.header, contract.prefix)
        count = len(exports.intersection(entries))
        remaining.difference_update(entries)
        lines.extend([f"## {contract.name}", "", f"`{contract.header}` at `{revision}`", "",
                      f"{count} of {len(entries)} declared names exported.", "",
                      "| Symbol | Pinned C function type | Ferro declaration | Library |",
                      "| --- | --- | --- | --- |"])
        for name, signature in sorted(entries.items()):
            actual = local.get(name)
            status = "absent" if actual is None else ("same spelling" if actual == signature else f"`{actual}`")
            delivery = "exported" if name in exports else "absent"
            lines.append(f"| `{name}` | `{signature}` | {status} | {delivery} |")
        lines.append("")
    if remaining:
        lines.append("Additional exported names include " + ", ".join(sorted(remaining)))
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(), end="")
