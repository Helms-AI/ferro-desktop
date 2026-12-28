"""Link a disposable display provider for capture routing and denial tests."""
import base64
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from inventory import BUILD, ROOT


class Synthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory(dir=BUILD)
        cls.addClassCleanup(tmp.cleanup)
        stage = Path(tmp.name)
        module = stage / "test.ll"
        cls.binary = stage / "synthetic"
        subprocess.run([BUILD / "release/ferro", "build", "--plugger", "plugger.lock", "src",
                        "--emit-llvm", module, "-o", stage / "unused"], check=True, cwd=ROOT)
        code = module.read_text()
        for name in ("CGMainDisplayID", "CGGetActiveDisplayList", "CGDisplayBounds", "CGDisplayCopyDisplayMode",
                     "CGDisplayModeGetWidth", "CGDisplayModeGetPixelWidth", "CGDisplayModeRelease",
                     "CGDisplayCreateImage", "CGWindowListCreateImage", "CGPreflightScreenCaptureAccess"):
            if "@" + name + "(" not in code:
                raise AssertionError("Missing provider symbol " + name)
            code = code.replace("@" + name + "(", "@fixture" + name + "(")
        module.write_text(code)
        flags: list[str] = json.loads((ROOT / "plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
        subprocess.run(["clang", "-target", "arm64-apple-macosx15.0.0", "-O2", module,
                        ROOT / "tests/fixtures/display_provider.c", *flags, "-o", cls.binary], check=True)
        imports = subprocess.check_output(["nm", "-u", cls.binary], text=True)
        if "_CGDisplayCreateImage" in imports or "_CGWindowListCreateImage" in imports:
            raise AssertionError("Unexpected live capture function in test binary")

    def test_display_indices(self) -> None:
        records = json.loads(subprocess.check_output([self.binary, "list-displays"]))["data"]
        self.assertEqual([row["id"] for row in records], ["43", "20", "75"])
        self.assertEqual(records[1]["bounds"]["x"], -20)
        for args, width in [((), 86), (("--screen", "0"), 86), (("--screen", "1"), 40), (("--screen", "2"), 150)]:
            shot = json.loads(subprocess.check_output([self.binary, "screenshot", *args]))["data"]
            png = base64.b64decode(shot["data"], validate=True)
            self.assertEqual((shot["width"], shot["height"], shot["scale_factor"]), (width, 20, 2))
            self.assertEqual(int.from_bytes(png[16:20], "big"), width)

    def test_display_failures(self) -> None:
        for key, code in [("DENY", "PERM_DENIED"), ("CHANGE", "APP_UNRESPONSIVE")]:
            proc = subprocess.run([self.binary, "screenshot"], env={key: "1"}, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stdout)["error"]["code"], code)
            self.assertNotIn("iVBOR", proc.stdout)

    def test_escaped_selector(self) -> None:
        frame = r'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_screenshot","\u0061rguments":{"screen":1}}}'
        result = json.loads(subprocess.check_output([self.binary, "mcp"], input=frame+"\n", text=True))["result"]
        self.assertEqual(result["structuredContent"]["data"]["width"], 40)


if __name__ == "__main__":
    unittest.main()
