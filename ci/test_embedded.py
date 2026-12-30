"""Compile an independent C client against our header or the pinned public header."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"


class Embedded(unittest.TestCase):
    def test_clipboard_abi(self) -> None:
        library = BUILD / "libferro_desktop.dylib"
        pinned = ROOT / "deps/agent-desktop/crates/ffi/include"
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            client = Path(directory) / "clipboard-client"
            for header in (pinned, ROOT / "embedded"):
                if header == pinned and not (header / "agent_desktop.h").is_file():
                    continue
                with self.subTest(header=header.name):
                    subprocess.run(["clang", "-fobjc-arc", "-Wall", "-Wextra", "-Werror", "-I", header,
                                    ROOT / "tests/fixtures/clipboard.m", library, "-framework", "AppKit",
                                    "-Wl,-rpath," + str(BUILD), "-o", client], check=True)
                    subprocess.run([client], check=True, timeout=15)

    def test_display_abi(self) -> None:
        library = BUILD / "libferro_desktop.dylib"
        self.assertTrue(library.is_file(), "Missing embedded display library")
        headers = [ROOT / "embedded"]
        pinned = ROOT / "deps/agent-desktop/crates/ffi/include"
        if (pinned / "agent_desktop.h").is_file():
            headers.append(pinned)
        expected = json.loads(subprocess.check_output([BUILD / "ferro-desktop", "list-displays"]))["data"]
        version = json.loads(subprocess.check_output([BUILD / "ferro-desktop", "version"]))
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            client = Path(directory) / "display-client"
            for header in headers:
                with self.subTest(header=header.name):
                    subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", header,
                                    ROOT / "tests/fixtures/displays.c", library, "-Wl,-rpath," + str(BUILD),
                                    "-o", client], check=True)
                    lines = subprocess.check_output([client], text=True, timeout=12).splitlines()
                    self.assertEqual(json.loads(lines[0]), version)
                    self.assertEqual(len(lines) - 1, len(expected))
                    for line, display in zip(lines[1:], expected, strict=True):
                        key, primary, *numbers = line.split()
                        self.assertEqual(key, display["id"])
                        self.assertEqual(int(primary), display["is_primary"])
                        self.assertEqual(list(map(float, numbers)),
                                         [display["bounds"][k] for k in ("x", "y", "width", "height")] + [display["scale"]])


if __name__ == "__main__":
    unittest.main()
