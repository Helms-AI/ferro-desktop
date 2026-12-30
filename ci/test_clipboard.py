"""Exercise both clipboard protocols on a process-private AppKit pasteboard."""
import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_library import BUILD, ROOT


ONE_PIXEL = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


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

    def test_clipboard_png(self) -> None:
        png = ONE_PIXEL
        source = self.driver.parent / "private image.png"
        target = self.driver.parent / "export.png"
        source.write_bytes(png)
        bad = self.driver.parent / "private bad.png"
        bad.write_bytes(png[:-1] + b"\0")
        calls: list[tuple[str, dict[str, str | list[str]]]] = [
            ("desktop_clipboard_get", {"format":"auto"}),
            ("desktop_clipboard_set", {"image":str(source)}),
            ("clipboard_read", {}),
            ("desktop_clipboard_set", {"image":str(bad)}),
            ("desktop_clipboard_get", {"format":"auto","out":str(target)}),
            ("clipboard_write", {"image_path":str(source)}),
            ("desktop_clipboard_get", {"format":"image","out":str(target)}),
            ("desktop_clipboard_set", {"file_url":[str(source)]}),
            ("desktop_clipboard_get", {"format":"auto"}),
            ("desktop_clipboard_clear", {}),
            ("desktop_clipboard_get", {"format":"auto"}),
        ]
        frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                              "params":{"name":name,"arguments":args}}) for i,(name,args) in enumerate(calls)]
        lines = self.invoke("mcp", payload="\n".join(frames)+"\n").splitlines()
        rows = [json.loads(line)["result"]["structuredContent"] for line in lines]
        self.assertEqual(rows[0]["data"]["text"],"private 🐚")
        self.assertEqual(rows[1]["data"]["type"],"image")
        self.assertIn("public.png",rows[2]["types"])
        self.assertIsNone(rows[2]["text"])
        self.assertFalse(rows[3]["ok"])
        self.assertEqual(rows[5]["written_type"],"image")
        for index in (1,2,3,5):
            self.assertNotIn("private",lines[index])
        for index in (4,6):
            self.assertEqual(rows[index]["data"],{"type":"image","width":1,"height":1,"path":str(target)})
        self.assertEqual(target.read_bytes(),png)
        self.assertEqual(target.stat().st_mode & 0o777,0o600)
        self.assertEqual(rows[8]["data"]["file_urls"],[str(source)])
        self.assertEqual(rows[10]["data"],{"type":"auto","found":False})
        self.assertEqual(json.loads(self.invoke("clipboard-set","--image",str(source)))["data"]["type"],"image")
        self.assertEqual(json.loads(self.invoke("clipboard-get","--format","png","--out",str(target)))["data"],{"type":"image","found":False})

    def test_image_rejection(self) -> None:
        import zlib
        png = ONE_PIXEL
        source = self.driver.parent / "private rejected.png"
        corrupt = bytearray(png)
        start = png.index(b"IDAT")
        end = start + 4 + int.from_bytes(png[start-4:start],"big")
        corrupt[start+4:end] = bytes(end-start-4)
        corrupt[end:end+4] = zlib.crc32(corrupt[start:end]).to_bytes(4,"big")
        for data in (png[:33],png+b"more",bytes(corrupt)):
            with self.subTest(length=len(data)):
                source.write_bytes(data)
                result = subprocess.run([self.driver, "clipboard-set", "--image", str(source)],
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(json.loads(result.stdout)["error"]["code"],"INVALID_ARGS")
                self.assertNotIn("private",result.stdout + result.stderr)
        source.write_bytes(png)
        link = self.driver.parent / "link.png"
        link.symlink_to(source)
        calls = [("desktop_clipboard_set", {"image":str(link)}),
                 ("desktop_clipboard_get", {}),
                 ("desktop_clipboard_set", {"image":str(source)}),
                 ("desktop_clipboard_get", {"format":"image","out":str(link)}),
                 ("desktop_clipboard_get", {"format":"image"})]
        frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                              "params":{"name":name,"arguments":args}}) for i,(name,args) in enumerate(calls)]
        lines = self.invoke("mcp",payload="\n".join(frames)+"\n").splitlines()
        rows = [json.loads(line)["result"]["structuredContent"] for line in lines]
        self.assertFalse(rows[0]["ok"])
        self.assertEqual(rows[1]["data"]["text"],"private 🐚")
        self.assertTrue(rows[2]["ok"])
        self.assertFalse(rows[3]["ok"])
        self.assertTrue(link.is_symlink())
        export = Path(rows[4]["data"]["path"])
        self.assertTrue(export.name.startswith("ferro-desktop-clipboard-"))
        self.assertEqual(export.read_bytes(),png)
        self.addCleanup(export.unlink)
        self.assertEqual(export.stat().st_mode & 0o777,0o600)

    def test_private_session_images(self) -> None:
        source = self.driver.parent / "session.png"
        source.write_bytes(ONE_PIXEL)
        calls = [("desktop_clipboard_set", {"image":str(source)}), ("desktop_clipboard_get", {"format":"image"})]
        frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                              "params":{"name":name,"arguments":args}}) for i,(name,args) in enumerate(calls)]
        outputs: list[Path] = []
        label = self.driver.parent.name
        for session in (label,label,label.upper()):
            lines = self.invoke("--session",session,"mcp",payload="\n".join(frames)+"\n").splitlines()
            path = Path(json.loads(lines[1])["result"]["structuredContent"]["data"]["path"])
            self.assertTrue(path.name.startswith("ferro-desktop-clipboard-"))
            self.assertEqual(path.read_bytes(),source.read_bytes())
            if path.parent.name.startswith("ferro-desktop-session-") and path.parent not in [p.parent for p in outputs]:
                self.addCleanup(path.parent.rmdir)
            self.addCleanup(path.unlink)
            outputs.append(path)
        self.assertEqual(len(set(outputs)),3)
        self.assertEqual(outputs[0].parent,outputs[1].parent)
        self.assertNotEqual(outputs[0].parent,outputs[2].parent)
        for path in outputs:
            self.assertEqual(path.parent.stat().st_mode & 0o777,0o700)
            self.assertNotIn(label.lower(),str(path).lower())

    def test_mixed_formats(self) -> None:
        target = self.driver.parent / "mixed.png"
        for files in (True, False):
            env = {**os.environ, "FERRO_TEST_PNG":base64.b64encode(ONE_PIXEL).decode("ascii")}
            if files:
                env["FERRO_TEST_URL"] = self.driver.as_uri()
            result = subprocess.run([self.driver,"clipboard-get","--format=auto","--out",target],
                                    text=True,env=env,capture_output=True,check=True,timeout=10)
            data = json.loads(result.stdout)["data"]
            if files:
                self.assertEqual(data,{"type":"file_urls","file_urls":[str(self.driver)]})
                self.assertFalse(target.exists())
            else:
                self.assertEqual(data["type"],"image")
                self.assertEqual(target.read_bytes(),ONE_PIXEL)

    def test_file_races(self) -> None:
        calls = [("desktop_clipboard_set", {"file_url":[str(self.driver)]}), ("desktop_clipboard_get", {})]
        payload = "".join(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                                     "params":{"name":name,"arguments":args}})+"\n"
                          for i,(name,args) in enumerate(calls))
        for race in (False,True):
            env = {**os.environ,"FERRO_TEST_FAILED_WRITE":"1"}
            if race:
                env["FERRO_TEST_RACE"] = "1"
            result = subprocess.run([self.driver,"mcp"], input=payload, env=env, text=True,
                                    capture_output=True, check=True, timeout=10)
            write, read = [json.loads(row)["result"]["structuredContent"] for row in result.stdout.splitlines()]
            self.assertEqual(write["error"]["disposition"]["retry"], "unsafe")
            self.assertEqual(read["data"], {"type":"text","text":"another owner"} if race else {"type":"text","found":False})
        stale = subprocess.run([self.driver,"clipboard-get","--format=fileurls"], text=True,
                               env={**os.environ,"FERRO_TEST_READ_RACE":"1"}, capture_output=True, timeout=10)
        self.assertEqual(stale.returncode, 1)
        self.assertEqual(json.loads(stale.stdout)["error"]["code"], "ACTION_FAILED")

    def test_untrusted_urls(self) -> None:
        for seed in ("file://example.org/private", "file:///private%00suffix", "embedded-nul"):
            with self.subTest(seed=seed):
                result = subprocess.run([self.driver, "clipboard-get", "--format", "file_urls"],
                                        env={**os.environ,"FERRO_TEST_FILE_URL":seed},
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(json.loads(result.stdout)["error"]["code"], "ACTION_FAILED")
                self.assertNotIn("private",result.stdout + result.stderr)

    def test_file_urls(self) -> None:
        first = self.driver.parent / "private #🐚%20.txt"
        first.touch()
        alias = self.driver.parent / "link"
        alias.symlink_to(first)
        paths = [str(first), str(alias), str(first)]
        get = ("desktop_clipboard_get", {"format":"file-urls"})
        calls: list[tuple[str, dict[str, str | list[str]]]] = [
            get, ("desktop_clipboard_set", {"file_url": paths}), get,
            ("desktop_clipboard_set", {"file_url": [str(first), str(first)+"missing"]}), get,
            ("clipboard_write", {"file_path": str(alias)}), get,
            ("clipboard_write", {"file_path": str(first.parent)}),
            ("clipboard_write", {"file_path": str(alias), "text":"bad"}),
            ("desktop_clipboard_set", {"file_url": []}),
            ("desktop_clipboard_set", {"file_url": [str(first)] * 1025}), get,
        ]
        frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                              "params":{"name":name,"arguments":args}}, ensure_ascii=False)
                  for i,(name,args) in enumerate(calls)]
        lines = self.invoke("mcp", payload="\n".join(frames)+"\n").splitlines()
        self.assertEqual(len(lines), len(calls))
        replies = [json.loads(line) for line in lines]
        self.assertEqual(replies[0]["result"]["structuredContent"]["data"], {"found":False,"type":"file_urls"})
        self.assertEqual(replies[1]["result"]["structuredContent"]["data"]["type"], "file_urls")
        for index in (2,4,6,11):
            self.assertEqual(replies[index]["result"]["structuredContent"]["data"],
                             {"type":"file_urls","file_urls":paths if index < 6 else [str(first.resolve())]})
        self.assertEqual(replies[5]["result"]["structuredContent"]["written_type"], "file_url")
        for index in (1,3,5,7,8,9,10):
            self.assertNotIn("private", lines[index])
            if index not in (1,5):
                self.assertTrue("error" in replies[index] or replies[index]["result"]["isError"])
        self.assertEqual(json.loads(self.invoke("clipboard-set","--file-url",str(first),"--file-url",str(alias)))["data"]["type"],"file_urls")
        self.assertEqual(json.loads(self.invoke("clipboard-get","--format=file-urls"))["data"]["found"],False)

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
