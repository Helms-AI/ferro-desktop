"""Check partial macOS application lists without inspecting live applications."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_library import BUILD, ROOT


class AppInventory(unittest.TestCase):
    def test_filtered_inventory(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            stage = Path(tmp)
            module = stage / "inventory.ll"
            binary = stage / "inventory"
            subprocess.run([BUILD / "release/ferro", "build", "--plugger", "plugger.lock", "src",
                            "--emit-llvm", module, "-o", stage / "unused"], cwd=ROOT, check=True)
            flags: list[str] = json.loads((ROOT / "plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            subprocess.run(["clang", "-target", "arm64-apple-macosx15.0.0", "-fobjc-arc", "-Wall", "-Werror",
                            "-O2", module, ROOT / "tests/fixtures/AppInventory.m", *flags, "-o", binary], check=True)
            app = "FerroMissingInventoryFixture89"
            call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": "desktop_list_apps", "arguments": {"app": app}}}
            with self.subTest(transport="cli", invalid="transient"):
                raw = subprocess.check_output([binary, "list-apps", "--app", app], text=True,
                                              env={"HOME": tmp, "TRANSIENT_INVENTORY": "1"}, timeout=8)
                self.assertEqual(json.loads(raw)["data"], {"apps": []})
            for complete in (True, False):
                env = {"HOME": tmp}
                if complete:
                    env["COMPLETE_INVENTORY"] = "1"
                expected = {"apps": []} if complete else {
                    "apps": [], "complete": False,
                    "skipped": [{"field": "pid", "index": 0, "pid": -1}, {"field": "pid", "index": 2, "pid": 0}]}
                with self.subTest(complete=complete, transport="mixed"):
                    raw = subprocess.check_output([binary, "list-apps"], text=True, env=env, timeout=8)
                    data = json.loads(raw)["data"]
                    rows = data.pop("apps")
                    self.assertEqual([row["name"] for row in rows], ["FerroInventoryVisible"])
                    self.assertEqual({**data, "apps": []}, expected)
                with self.subTest(complete=complete, transport="cli"):
                    raw = subprocess.check_output([binary, "list-apps", "--app", app], text=True, env=env, timeout=8)
                    self.assertEqual(json.loads(raw)["data"], expected)
                with self.subTest(complete=complete, transport="mcp"):
                    raw = subprocess.check_output([binary, "mcp"], input=json.dumps(call) + "\n",
                                                  text=True, env=env, timeout=8)
                    self.assertEqual(json.loads(raw)["result"]["structuredContent"]["data"], expected)


if __name__ == "__main__":
    unittest.main()
