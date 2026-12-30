"""Exercise the exact allowed payload from a path outside the repository."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "plugin"


class Vendor(TypedDict):
    output: list[str]
    build: str
    test: str


class Launch(TypedDict):
    command: str
    args: list[str]


class Package(unittest.TestCase):
    def test_vendored_plugin(self) -> None:
        self.assertTrue((SOURCE / "vendor.json").is_file(), "Missing vendor contract")
        spec: Vendor = json.loads((SOURCE / "vendor.json").read_text())
        self.assertTrue(spec["build"] and spec["test"])
        with tempfile.TemporaryDirectory(prefix="Ferro Desktop ") as directory:
            root = Path(directory)
            for item in spec["output"]:
                self.assertFalse(Path(item).is_absolute() or ".." in Path(item).parts)
                source = SOURCE / item
                dest = root / item
                if source.is_dir():
                    shutil.copytree(source, dest)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, dest)
            binary = root / "runtime/ferro-desktop"
            self.assertTrue(os.access(binary, os.X_OK))
            for target in ("macos-arm64","linux-aarch64"):
                native = root / "runtime" / ("ferro-desktop-"+target)
                self.assertTrue(os.access(native,os.X_OK),native.name)
                if target=="linux-aarch64":
                    header = native.read_bytes()[:20]
                    self.assertEqual(header[:6],b"\x7fELF\x02\x01")
                    self.assertEqual(header[18:20],b"\xb7\x00")
            self.assertTrue((root / "runtime/libferro_desktop.dylib").is_file())
            self.assertTrue((root / "include/agent_desktop.h").is_file())
            self.assertTrue((root / "include/cua_driver_abi.h").is_file())
            self.assertFalse((root / "deps").exists())
            self.assertFalse((root / "src").exists())
            version = json.loads(subprocess.check_output([binary, "version"], cwd=root))["data"]["version"]
            probe = root / "embedded-probe"
            subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", root / "include",
                            ROOT / "tests/fixtures/displays.c", root / "runtime/libferro_desktop.dylib",
                            "-Xlinker", "-rpath", "-Xlinker", root / "runtime", "-o", probe], check=True)
            output = subprocess.check_output([probe, "--version"], text=True, timeout=5)
            self.assertEqual(json.loads(output)["data"]["version"], version)
            subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", root / "include",
                            ROOT / "tests/fixtures/cua_sdk.c", root / "runtime/libferro_desktop.dylib",
                            "-Xlinker", "-rpath", "-Xlinker", root / "runtime", "-o", probe], check=True)
            metadata = subprocess.check_output([probe], text=True, timeout=5).splitlines()[1]
            self.assertEqual(json.loads(metadata)["driver_version"], version)
            self.assertIn("desktop_snapshot", (root / "skills/ferro-desktop/SKILL.md").read_text())
            for client in ("", ".claude-plugin", ".codex-plugin", ".antigravity-plugin", ".cursor-plugin"):
                manifest = json.loads((root / client / "plugin.json").read_text())
                self.assertEqual((manifest["name"], manifest["version"]), ("ferro-desktop", version))
                self.assertEqual(manifest["repository"], "https://github.com/Helms-AI/ferro-desktop")
                if "mcpServers" in manifest:
                    self.assertTrue((root / manifest["mcpServers"]).is_file())
            self.assertEqual(json.loads((root / "mcp.json").read_text()).get("$schema"),
                             "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json")
            for config, variable in ((".mcp.json", "CLAUDE_PLUGIN_ROOT"), ("mcp.json", "PLUGIN_ROOT"),
                                     ("mcp_config.json", "PLUGIN_ROOT"), (".cursor-plugin/mcp.json", "CURSOR_PLUGIN_ROOT")):
                launch: Launch = json.loads((root / config).read_text())["mcpServers"]["ferro-desktop"]
                if config == "mcp.json":
                    self.assertEqual(launch["command"], "./runtime/ferro-desktop")
                    self.assertEqual(launch["args"], ["mcp"])
                    argv = [str(root / launch["command"]), *launch["args"]]
                else:
                    self.assertEqual(launch["command"], "/usr/bin/env")
                    command = launch["args"][0].replace("$" + "{" + variable + "}", str(root))
                    self.assertEqual(Path(command), binary)
                    self.assertEqual(launch["args"][1:], ["mcp"])
                    argv = [launch["command"], command, *launch["args"][1:]]
                frames = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"desktop_version"}}\n'
                stdout = subprocess.check_output(argv, input=frames, text=True,
                                                 cwd=root.parent, timeout=8, env={"PATH": "/usr/bin:/bin"})
                tools, result = [json.loads(line)["result"] for line in stdout.splitlines()]
                self.assertEqual(len(tools["tools"]), 65)
                names = {tool["name"] for tool in tools["tools"]}
                self.assertEqual(len(names),len(tools["tools"]))
                self.assertTrue({"get_config","desktop_session_start","desktop_session_list","desktop_session_end",
                                 "desktop_hover","desktop_drag","desktop_mouse_wheel","desktop_mouse_click","desktop_mouse_down","desktop_mouse_up","desktop_key_down","desktop_key_up","desktop_dismiss_all_notifications","desktop_dismiss_notification","desktop_notification_action","desktop_list_notifications","desktop_session_gc","desktop_trace_show","desktop_trace_export"} <= names)
                self.assertTrue({"bring_to_front","desktop_focus_window","desktop_minimize","desktop_restore","desktop_maximize"} <= names)
                self.assertIn("desktop_status", {tool["name"] for tool in tools["tools"]})
                self.assertEqual(result["structuredContent"]["data"]["version"], version)

    def test_windows_package(self) -> None:
        spec: Vendor = json.loads((SOURCE/"vendor.json").read_text())
        path = "runtime/ferro-desktop-windows-x86_64.exe"
        self.assertIn(path,spec["output"])
        self.assertIn("mcp.windows.json",spec["output"])
        launch: Launch = json.loads((SOURCE/"mcp.windows.json").read_text())["mcpServers"]["ferro-desktop"]
        self.assertEqual(launch["command"],"./"+path)
        self.assertEqual(launch["args"],["mcp"])
        image = (SOURCE/path).read_bytes()
        self.assertEqual(image[:2],b"MZ")
        header = int.from_bytes(image[60:64],"little")
        self.assertEqual(image[header:header+6],b"PE\0\0\x64\x86")

    def test_ci_publication(self) -> None:
        self.assertFalse((ROOT / ".github/workflows/marketplace.yml").exists(), "Legacy marketplace.yml must be removed")
        path = ROOT / ".github/workflows/ferro.yml"
        self.assertTrue(path.is_file(), "Missing centralized ferro.yml workflow")
        workflow = path.read_text()
        for fragment in ("push:", "branches: [main]", "Helms-AI/ferro-workflows/.github/workflows/ferro-ci-desktop.yml@",
                         "marketplace: Helms-AI/ferro-marketplace", "plugin-path: plugin", "secrets: inherit"):
            self.assertIn(fragment, workflow)
        self.assertNotIn("pull_request_target", workflow)
        self.assertNotIn("\n    steps:", workflow)
        self.assertNotIn("\n      run:", workflow)


if __name__ == "__main__":
    unittest.main()
