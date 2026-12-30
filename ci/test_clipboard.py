"""Exercise both clipboard protocols on a process-private AppKit pasteboard."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_library import BUILD, ROOT


class Clipboard(unittest.TestCase):
    driver: Path

    @classmethod
    def setUpClass(cls) -> None:
        scratch = tempfile.TemporaryDirectory(dir=BUILD)
        cls.addClassCleanup(scratch.cleanup)
        stage = Path(scratch.name)
        module = stage / "clipboard.ll"
        cls.driver = stage / "isolated"
        subprocess.run([BUILD / "release/ferro", "build", "--plugger", "plugger.lock", "src",
                        "--emit-llvm", module, "-o", stage / "unused"], cwd=ROOT, check=True)
        flags: list[str] = json.loads((ROOT / "plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
        subprocess.run(["clang", "-target", "arm64-apple-macosx15.0.0", "-O2", "-fobjc-arc", module,
                        ROOT / "tests/fixtures/private_pasteboard.m", *flags, "-o", cls.driver],
                       cwd=ROOT, check=True)

    def invoke(self, *args: str, payload: str = "") -> str:
        response = subprocess.run([self.driver, *args], input=payload, capture_output=True, text=True, timeout=10)
        self.assertEqual(response.returncode, 0, response.stderr)
        return response.stdout

    def test_cli(self) -> None:
        self.assertEqual(json.loads(self.invoke("clipboard-get"))["data"], {"type":"text","text":"private 🐚"})
        for args in (("clipboard-set", "--stdin"), ("clipboard-set", "--", "--help"), ("clipboard-clear",)):
            result = json.loads(self.invoke(*args, payload="line\n"))
            self.assertTrue(result["ok"])
            self.assertEqual(result["data"]["action"], args[0])
            self.assertEqual(result["data"]["disposition"]["retry"], "unsafe")
        for payload in (b"bad\x00value", bytes([255]), b"a"*131073):
            failed = subprocess.run([self.driver, "clipboard-set", "--stdin"], input=payload,
                                    capture_output=True, timeout=10)
            self.assertNotEqual(failed.returncode, 0)
            self.assertNotIn(b"bad", failed.stderr)

    def test_privacy(self) -> None:
        summary = self.invoke("call", "clipboard_read", "{}")
        self.assertNotIn("private", summary)
        data = json.loads(summary)
        self.assertIsNone(data["text"])
        self.assertTrue(data["privacy_sensitive"])
        self.assertEqual(data["types"], sorted(set(data["types"])))
        self.assertIn("public.utf8-plain-text", data["types"])
        self.assertEqual(json.loads(self.invoke("clipboard_read", '{"include_text":true}'))["text"], "private 🐚")

    def test_reject_ambiguous_writes(self) -> None:
        frames: list[str] = []
        for raw in ('{"text":"a","text":"b"}', '{"text":"a","t\\u0065xt":"b"}',
                    '{"text":"a\\u0000b"}', '{"text":false}', '{"image":"not-a-file"}'):
            frames.append('{"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_clipboard_set","arguments":'+raw+'}}')
        frames.append('{"jsonrpc":"2.0","method":"tools/call","id":2,"params":{"name":"desktop_clipboard_get"}}')
        lines = self.invoke("mcp", payload="\n".join(frames)+"\n").splitlines()
        self.assertEqual(len(lines), len(frames))
        for line in lines[:-1]:
            self.assertEqual(json.loads(line)["error"]["code"], -32602)
        self.assertEqual(json.loads(lines[-1])["result"]["structuredContent"]["data"]["text"],"private 🐚")

    def test_mcp(self) -> None:
        calls: list[tuple[str, dict[str, str | bool]]] = [
            ("desktop_clipboard_set", {"text":"line\n🌐"}),
            ("clipboard_read", {}),
            ("clipboard_read", {"include_text":True}),
            ("clipboard_write", {"text":"unpublished"}),
            ("desktop_clipboard_set", {"text":"wrong", "unexpected":True}),
            ("desktop_clipboard_get", {"format":"text"}),
            ("desktop_clipboard_clear", {}),
            ("desktop_clipboard_get", {}),
        ]
        frames = [json.dumps({"jsonrpc":"2.0", "id":i, "method":"tools/call",
                              "params":{"name":name,"arguments":args}}) for i,(name,args) in enumerate(calls)]
        lines = self.invoke("mcp", payload="\n".join(frames)+"\n").splitlines()
        self.assertEqual(len(lines),len(calls))
        replies = [json.loads(line) for line in lines]
        self.assertEqual(replies[0]["result"]["structuredContent"]["data"]["disposition"]["delivery"],"delivered_verified")
        self.assertIsNone(replies[1]["result"]["structuredContent"]["text"])
        self.assertEqual(replies[2]["result"]["structuredContent"]["text"],"line\n🌐")
        self.assertNotIn("unpublished",lines[3])
        self.assertEqual(replies[3]["result"]["structuredContent"]["written_type"],"text")
        self.assertEqual(replies[4]["error"]["code"],-32602)
        self.assertEqual(replies[5]["result"]["structuredContent"]["data"]["text"],"unpublished")
        self.assertTrue(replies[6]["result"]["structuredContent"]["ok"])
        self.assertEqual(replies[7]["result"]["structuredContent"]["data"],{"found":False,"type":"text"})


if __name__ == "__main__":
    unittest.main()
