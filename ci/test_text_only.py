"""Only request pixels from an owned test window with an explicit file target."""
from pathlib import Path
import json
import sys
import tempfile
from typing import TypedDict
import unittest
from inventory import BUILD, CUA, FERRO, Probe, pinned

sys.path.insert(0,str(BUILD.parent/"tests"))
from test_capture import APP, Fixture, build_fixture, windows


class Block(TypedDict):
    type: str


class State(TypedDict, total=False):
    snapshot_id: str
    capture_id: str | None
    screenshot_png_b64: str


class Result(TypedDict):
    content: list[Block]
    structuredContent: State
    isError: bool


class TextOnly(unittest.TestCase):
    def test_window(self) -> None:
        pinned("deps/cuda-drivers")
        app = Fixture(build_fixture(APP,"tests/fixtures/Capture.swift"))
        self.addCleanup(app.close)
        self.assertEqual(app.stdout.readline(),"ready active=false\n")
        target = windows(app)["Red"]
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            home = Path(directory)
            for binary in (CUA,FERRO):
                flags = ["--direct","--no-overlay"] if binary==CUA else []
                driver = Probe(binary,home)
                for output in (False,True):
                    with self.subTest(driver=binary.name,output=output):
                        path = home/(binary.name+".png")
                        args: dict[str,str|int] = {"pid":app.pid,"window_id":int(target["id"][2:]),
                            "include_screenshot":True,"include_accessibility_tree":True,"screenshot_format":"png"}
                        if output:
                            args["screenshot_out_file"] = str(path)
                        init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                                "capabilities":{},"clientInfo":{"name":"ferro-test","version":"1.0.0"}}}
                        call = {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_window_state","arguments":args}}
                        frames = [init,{"jsonrpc":"2.0","method":"notifications/initialized"},call]
                        raw = driver.run("mcp",*flags,"--text-only",stdin="".join(json.dumps(f)+"\n" for f in frames))
                        result: Result = next(json.loads(line)["result"] for line in raw.splitlines() if json.loads(line).get("id")==2)
                        self.assertFalse(result.get("isError"),str(result["content"])[0:180])
                        self.assertEqual([block["type"] for block in result["content"]],["text"])
                        data = result["structuredContent"]
                        self.assertIn("snapshot_id",data)
                        self.assertNotIn("screenshot_png_b64",data)
                        self.assertEqual(path.exists(),output)
                        if output:
                            self.assertEqual(path.read_bytes()[:8],b"\x89PNG\r\n\x1a\n")
                        else:
                            self.assertIsNone(data.get("capture_id"))


if __name__ == "__main__":
    unittest.main()
