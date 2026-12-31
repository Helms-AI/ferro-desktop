"""Run only in a private D-Bus and Xvfb session with no host desktop mounts."""
from pathlib import Path
import base64
import json
import os
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

class LinuxDesktop(unittest.TestCase):
    bin: Path
    fixture: Path
    app: subprocess.Popen[str]

    @classmethod
    def setUpClass(cls) -> None:
        stage = tempfile.TemporaryDirectory()
        cls.addClassCleanup(stage.cleanup)
        cls.bin = Path(stage.name)/"ferro-desktop"
        cls.fixture = Path(stage.name)/"FerroLinuxFixture"
        shutil.copy(sys.executable,cls.fixture)
        installed = os.environ.get("FERRO_TEST_RUNTIME")
        if installed:
            cls.bin = Path(installed).resolve()
        else:
            subprocess.run(["sh","ci/build-linux.sh",cls.bin],check=True,timeout=40)

    def setUp(self) -> None:
        flags = ["--form"] if self._testMethodName.startswith("test_form") else []
        if self._testMethodName == "test_form_text_styles": flags.append("--styles")
        if self._testMethodName.startswith("test_clipboard"): flags = ["--clipboard"]
        if self._testMethodName.startswith("test_clipboard_cua"):
            flags.extend(["--target","UTF8_STRING","--trace-selection"])
        if self._testMethodName.startswith("test_clipboard_png"):
            flags.extend(["--target","image/png"])
            if self._testMethodName.endswith("_bad"): flags.append("--bad-png")
        if self._testMethodName == "test_clipboard_auto_unsafe_cache":
            flags.extend(["--target","image/png","--trace-selection"])
        if self._testMethodName.startswith("test_clipboard_files"):
            mode = self._testMethodName.split("_")[-1]
            flags.extend(["--target","x-special/gnome-copied-files" if mode=="gnome" else "text/uri-list"])
            if mode in ("malformed","remote"): flags.append("--"+mode)
        if self._testMethodName.startswith("test_clipboard_target"):
            targets = {"latin":"STRING","plain":"text/plain","utf8":"text/plain;charset=utf-8"}
            flags.extend(["--target",targets[self._testMethodName.split("_")[-1]]])
        if self._testMethodName == "test_clipboard_limit": flags.append("--over-limit")
        if self._testMethodName == "test_clipboard_large": flags.append("--large")
        if self._testMethodName == "test_clipboard_empty": flags.append("--empty")
        if self._testMethodName.startswith("test_disclosure"): flags = ["--disclosures"]
        if self._testMethodName.startswith("test_choice"): flags = ["--choices"]
        if self._testMethodName.startswith("test_windows"): flags = ["--windows"]
        if self._testMethodName=="test_windows_cua_minimized": flags.append("--minimize-peer")
        if self._testMethodName.startswith("test_windows_event_rename"): flags.append("--rename-window")
        if self._testMethodName.startswith("test_scroll"): flags = ["--scroll"]
        if self._testMethodName.startswith("test_wheel") or self._testMethodName=="test_key_holds": flags = ["--scroll","--wheel"]
        if self._testMethodName=="test_wheel_takeover": flags.append("--takeover")
        if self._testMethodName=="test_wheel_interruption": flags.append("--interrupt")
        if self._testMethodName == "test_negative_origin": flags = ["--negative-origin"]
        if self._testMethodName == "test_inventory_depth": flags = ["--deep-inventory"]
        if self._testMethodName.startswith("test_surface"): flags = ["--surface"]
        if self._testMethodName == "test_wait": flags = ["--delay"]
        if self._testMethodName.startswith("test_shape"): flags = ["--shape"]
        self.app = subprocess.Popen([self.fixture,"tests/fixtures/atspi_app.py",*flags],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        self.addCleanup(self.app.communicate, timeout=5)
        self.addCleanup(self.app.terminate)
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(5))
        self.assertEqual(self.app.stdout.readline().strip(),"ready")

    def cli(self,*args: str) -> str:
        return subprocess.check_output([self.bin,*args],text=True,timeout=8)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_cua(self) -> None:
        args = ({},{"include_text":False},{"include_text":"true"},{"session":"bad/path"},{"file":True})
        def frame(data: str) -> str:
            return '{"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"clipboard_read","arguments":'+data+'}}\n'
        replies = subprocess.check_output([self.bin,"mcp"],text=True,timeout=8,
                                          input="".join(frame(json.dumps(item)) for item in args))
        self.assertNotIn("café",replies)
        first, second, *invalid = map(json.loads,replies.splitlines())
        self.assertEqual(first,second)
        for error in invalid: self.assertEqual(error["error"]["code"],-32602)
        result = first["result"]["structuredContent"]
        self.assertTrue(result["supported"])
        self.assertTrue(result["privacy_sensitive"])
        self.assertTrue(result["content_redacted_from_telemetry"])
        self.assertIsNone(result["text"])
        self.assertEqual(result["types"],["UTF8_STRING"])
        self.assertEqual(result["types"],sorted(set(result["types"])))
        assert self.app.stdout
        with selectors.DefaultSelector() as check:
            check.register(self.app.stdout,selectors.EVENT_READ)
            self.assertFalse(check.select(.1))
        response = json.loads(subprocess.check_output([self.bin,"mcp"],text=True,timeout=8,
                              input=frame('{"session":"public","include_text":true}')))["result"]
        self.assertEqual(response["structuredContent"]["text"],"café")
        self.assertNotIn("café",response["content"][0]["text"])
        self.assertEqual(json.loads(self.cli("call","clipboard_read","{}")),result)
        self.assertEqual(json.loads(self.cli("clipboard_read",'{"include_text":true}'))["text"],"café")

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_cua_failure(self) -> None:
        request = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"clipboard_read","arguments":{"include_text":true}}}\n'
        listing = '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n'
        failed, recovered = map(json.loads,subprocess.check_output([self.bin,"mcp"],text=True,timeout=8,
                                env={**os.environ,"WAYLAND_DISPLAY":"test"},input=request+listing).splitlines())
        self.assertTrue(failed["result"]["isError"])
        detail = failed["result"]["structuredContent"]
        self.assertEqual(detail["error_code"],"clipboard_unavailable")
        self.assertFalse(detail["supported"])
        self.assertNotIn("text",detail)
        self.assertTrue(recovered["result"]["tools"])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_auto_unsafe_cache(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            alias = Path(home)/"link"
            alias.symlink_to(home,target_is_directory=True)
            proc = subprocess.run([self.bin,"clipboard-get","--format","auto"],capture_output=True,timeout=8,
                                  env={**os.environ,"XDG_CACHE_HOME":str(alias)})
            self.assertEqual(list(Path(home).iterdir()),[alias])
        self.assertEqual(proc.returncode,1)
        self.assertEqual(json.loads(proc.stdout)["error"]["code"],"ACTION_NOT_SUPPORTED")
        assert self.app.stdout
        with selectors.DefaultSelector() as check:
            check.register(self.app.stdout,selectors.EVENT_READ)
            self.assertFalse(check.select(.1))

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_png(self) -> None:
        expected = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
        with tempfile.TemporaryDirectory() as home:
            root = Path(home)
            for index,binary in enumerate((os.environ.get("AGENT_DESKTOP_LINUX"),self.bin)):
                if not binary: continue
                for fmt in ("image","png","auto"):
                    target = root/f"雪 {index} {fmt}.png"
                    reply = subprocess.check_output([binary,"clipboard-get","--format",fmt,"--out",target],
                                env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"},timeout=8)
                    self.assertEqual(json.loads(reply)["data"],{"type":"image","width":1,"height":1,"path":str(target)})
                    self.assertEqual(target.read_bytes(),expected)
                    if index: self.assertEqual(target.stat().st_mode & 0o777,0o600)
            original = root/"original.png"
            original.write_bytes(b"keep")
            link = root/"link.png"
            link.symlink_to(original)
            alias = root/"alias"
            alias.symlink_to(root,target_is_directory=True)
            output = root/"output.png"
            frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                                "params":{"name":"desktop_clipboard_get","arguments":{"format":"auto","out":str(path)}}})
                      for i,path in enumerate((original,link,alias/"escape.png",output))]
            responses = subprocess.check_output([self.bin,"mcp"],input="\n".join(frames)+"\n",text=True,timeout=10)
            replies = [json.loads(line)["result"]["structuredContent"] for line in responses.splitlines()]
            self.assertEqual([r["ok"] for r in replies],[False,False,False,True])
            self.assertEqual(original.read_bytes(),b"keep")
            self.assertFalse((root/"escape.png").exists())
            self.assertEqual(output.read_bytes(),expected)
            self.assertEqual(output.stat().st_mode & 0o777,0o600)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_png_bad(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            target = Path(home)/"bad.png"
            result = subprocess.run([self.bin,"clipboard-get","--format=png","--out",target],
                                    capture_output=True,timeout=8)
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stdout)["error"]["code"],"ACTION_FAILED")
            self.assertEqual(list(Path(home).iterdir()),[])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_png_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"XDG_CACHE_HOME":home,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            pin = os.environ.get("AGENT_DESKTOP_LINUX")
            if pin:
                reply = subprocess.check_output([pin,"clipboard-get","--format","image"],env=env,timeout=10)
                data = json.loads(reply)["data"]
                self.assertEqual(data["type"],"image")
                self.assertEqual(Path(data["path"]).stat().st_mode & 0o777,0o600)
            paths: list[Path] = []
            for label in ("Project","project","Project",""):
                env["XDG_CACHE_HOME"] = home + ("///" if not label else "")
                prefix = [self.bin,"--session",label] if label else [self.bin]
                reply = subprocess.check_output([*prefix,"clipboard-get","--format","auto"],env=env,timeout=10)
                target = Path(json.loads(reply)["data"]["path"])
                self.assertTrue(target.resolve().is_relative_to(Path(home)))
                self.assertEqual(target.parent.stat().st_mode & 0o777,0o700)
                self.assertEqual(target.stat().st_mode & 0o777,0o600)
                paths.append(target)
            self.assertEqual(len(set(paths)),4)
            self.assertEqual(len({target.parent for target in paths}),3)
            self.assertEqual(paths[0].parent,paths[2].parent)
            frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                                "params":{"name":"desktop_clipboard_get","arguments":{"format":"image"}}})
            result = subprocess.check_output([self.bin,"--session","Project","mcp"],env=env,
                                             input=frame+"\n",text=True,timeout=10)
            exported = Path(json.loads(result)["result"]["structuredContent"]["data"]["path"])
            self.assertEqual(exported.parent,paths[0].parent)
            self.assertNotIn(exported,paths)
            self.assertEqual(exported.read_bytes(),paths[0].read_bytes())
            exported.parent.chmod(0o755)
            failed = subprocess.run([self.bin,"--session","Project","clipboard-get","--format=image"],
                                    env=env,capture_output=True,timeout=10)
            self.assertEqual(failed.returncode,1)
            self.assertEqual(len(list(exported.parent.iterdir())),3)

    def check_auto(self, expected: str) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            for binary in (os.environ.get("AGENT_DESKTOP_LINUX"),self.bin):
                if not binary: continue
                out = subprocess.check_output([binary,"clipboard-get","--format=auto"],env=env,timeout=8)
                self.assertEqual(json.loads(out)["data"],json.loads(expected))
            frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                                "params":{"name":"desktop_clipboard_get","arguments":{"format":"auto"}}})
            response = subprocess.check_output([self.bin,"mcp"],input=frame+"\n",text=True,timeout=8)
            self.assertEqual(json.loads(response)["result"]["structuredContent"]["data"],json.loads(expected))

    def check_files(self, mode: str) -> None:
        for binary in (os.environ.get("AGENT_DESKTOP_LINUX"),self.bin):
            if not binary: continue
            with tempfile.TemporaryDirectory() as home:
                proc = subprocess.run([binary,"clipboard-get","--format","file-urls"],
                                      env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"},
                                      capture_output=True,text=True,timeout=8)
                self.assertEqual(proc.returncode,1 if mode=="malformed" else 0,(binary,proc.stdout[:200]))
                response = json.loads(proc.stdout)
                if mode=="malformed":
                    self.assertEqual(response["error"]["code"],"ACTION_FAILED")
                    self.assertNotIn("data",response)
                elif mode=="remote":
                    self.assertEqual(response["data"],{"type":"file_urls","found":False})
                else:
                    self.assertEqual(response["data"],{"type":"file_urls","file_urls":["/tmp/café #.txt","/tmp/second+item"]})

        if mode in ("local","gnome"):
            self.check_auto(json.dumps(response["data"]))
        requests = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                                "params":{"name":"desktop_clipboard_get","arguments":{"format":value}}})
                    for i,value in enumerate(("file_urls","fileurls","text"))]
        result = subprocess.run([self.bin,"mcp"],input="\n".join(requests)+"\n",text=True,
                                capture_output=True,check=True,timeout=10)
        first, second, text = [json.loads(line)["result"]["structuredContent"] for line in result.stdout.splitlines()]
        self.assertEqual(first,second)
        if mode == "malformed":
            self.assertEqual(first["error"]["code"],"ACTION_FAILED")
            self.assertNotIn("café",result.stdout)
            self.assertNotIn("data",first)
        else:
            self.assertEqual(first["data"],response["data"])
        self.assertEqual(text["data"],{"type":"text","found":False})

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_files_local(self) -> None:
        self.check_files("local")

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_files_gnome(self) -> None:
        self.check_files("gnome")

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_files_remote(self) -> None:
        self.check_files("remote")

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_files_malformed(self) -> None:
        self.check_files("malformed")

    def check_text_target(self) -> None:
        cua = json.loads(self.cli("call","clipboard_read",'{"include_text":true}'))
        self.assertIsNone(cua["text"])
        self.assertEqual(len(cua["types"]),1)
        for binary in (os.environ.get("AGENT_DESKTOP_LINUX"),self.bin):
            if not binary: continue
            with tempfile.TemporaryDirectory() as home:
                response = subprocess.check_output([binary,"clipboard-get","--format","text"],
                                                   env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"},
                                                   text=True,timeout=8)
                self.assertEqual(json.loads(response)["data"],{"type":"text","text":"café"},str(binary))

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_target_latin(self) -> None:
        self.check_text_target()

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_target_plain(self) -> None:
        self.check_text_target()

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_target_utf8(self) -> None:
        self.check_text_target()

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_text(self) -> None:
        formats = json.loads(self.cli("call","clipboard_read","{}"))
        self.assertEqual(formats["types"],["COMPOUND_TEXT","STRING","TEXT","UTF8_STRING",
                                          "text/plain","text/plain;charset=utf-8"])
        self.assertIsNone(formats["text"])
        expected = {"type":"text","text":'private "雪" 🌐\n'}
        self.check_auto(json.dumps(expected))
        for args in ([],["--format=text"],["--format","plain_text"]):
            self.assertEqual(json.loads(self.cli("clipboard-get",*args))["data"],expected)
        frames = [json.dumps({"jsonrpc":"2.0","method":"tools/call","id":i,
                              "params":{"name":"desktop_clipboard_get","arguments":args}})
                  for i,args in enumerate(({"format":"text"},{"format":"image","out":False},{"text":True},{}))]
        proc = subprocess.run([self.bin,"mcp"],input="\n".join(frames)+"\n",text=True,
                              capture_output=True,check=True,timeout=8)
        replies = [json.loads(row) for row in proc.stdout.splitlines()]
        self.assertNotIn("private",proc.stderr)
        for index in (0,3):
            self.assertEqual(replies[index]["result"]["structuredContent"]["data"],expected)
        for index in (1,2):
            self.assertEqual(replies[index]["error"]["code"],-32602)
        for values in ({"DISPLAY":""},{"WAYLAND_DISPLAY":"wayland-fake"},{"XDG_SESSION_TYPE":"wayland"}):
            failed = subprocess.run([self.bin,"clipboard-get"],env={**os.environ,**values},capture_output=True,text=True,timeout=8)
            self.assertEqual(failed.returncode,1)
            self.assertNotIn("private",failed.stdout+failed.stderr)
        self.app.terminate()
        self.app.wait(timeout=3)
        self.assertEqual(json.loads(self.cli("clipboard-get"))["data"],{"type":"text","found":False})
        self.check_auto('{"type":"auto","found":false}')

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_limit(self) -> None:
        request = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                              "params":{"name":"desktop_clipboard_get","arguments":{}}})
        listing = json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/list"})
        proc = subprocess.run([self.bin,"mcp"],input=request+"\n"+listing+"\n",
                              capture_output=True,text=True,check=True,timeout=12)
        failure, catalog = map(json.loads,proc.stdout.splitlines())
        error = failure["result"]["structuredContent"]["error"]
        self.assertEqual(error["code"],"ACTION_FAILED")
        self.assertIn("64 MiB",error["message"])
        self.assertTrue(catalog["result"]["tools"])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_large(self) -> None:
        expected = "雪" * 6000000
        for binary in (os.environ.get("AGENT_DESKTOP_LINUX"),self.bin):
            if not binary: continue
            with tempfile.TemporaryDirectory() as home:
                proc = subprocess.run([binary,"clipboard-get"],capture_output=True,text=True,timeout=15,
                                      env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"})
                self.assertEqual(proc.returncode,0,proc.stdout[:250])
                value = json.loads(proc.stdout)["data"]["text"]
                self.assertEqual(len(value),len(expected))
                self.assertTrue(value == expected)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_empty(self) -> None:
        self.assertEqual(json.loads(self.cli("clipboard_read",'{"include_text":true}'))["text"],"")
        self.assertEqual(json.loads(self.cli("clipboard-get"))["data"],{"type":"text","text":""})

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_timeout(self) -> None:
        request = json.dumps({"jsonrpc":"2.0","method":"tools/call","id":1,
                              "params":{"name":"desktop_clipboard_get"}})+"\n"
        self.app.send_signal(signal.SIGSTOP)
        try:
            recovery = '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n'
            start = time.monotonic()
            result = subprocess.run([self.bin,"mcp"],input=request+recovery,text=True,
                                    capture_output=True,check=True,timeout=9)
            self.assertLess(time.monotonic()-start,8)
            failure, listing = [json.loads(line)["result"] for line in result.stdout.splitlines()]
            self.assertTrue(failure["isError"])
            self.assertEqual(failure["structuredContent"]["error"]["code"],"TIMEOUT")
            self.assertIn("desktop_clipboard_get",[item["name"] for item in listing["tools"]])
        finally:
            self.app.send_signal(signal.SIGCONT)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB") and os.environ.get("AGENT_DESKTOP_LINUX"),"Private X server and pin required")
    def test_clipboard_pin(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            for args in ([],["--format","text"],["--format=plaintext"]):
                expected = subprocess.check_output([os.environ["AGENT_DESKTOP_LINUX"],"clipboard-get",*args],
                                                   env=env,text=True,timeout=10)
                self.assertEqual(json.loads(self.cli("clipboard-get",*args)),json.loads(expected))

            expected = subprocess.check_output([os.environ["AGENT_DESKTOP_LINUX"],"clipboard-clear"],
                                               env=env,text=True,timeout=10)
            self.assertEqual(json.loads(self.cli("clipboard-clear")),json.loads(expected))

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_clipboard_clear(self) -> None:
        self.assertIn("text",json.loads(self.cli("clipboard-get"))["data"])
        refused = subprocess.run([self.bin,"clipboard-clear"],env={**os.environ,"WAYLAND_DISPLAY":"wayland-fake"},
                                 capture_output=True,text=True,timeout=8)
        self.assertEqual(refused.returncode,1)
        self.assertIn("text",json.loads(self.cli("clipboard-get"))["data"])
        frames = [json.dumps({"jsonrpc":"2.0","method":"tools/call","id":i,
                              "params":{"name":"desktop_clipboard_clear","arguments":args}})
                  for i,args in enumerate(({"force":True},{}))]
        proc = subprocess.run([self.bin,"mcp"],input="\n".join(frames)+"\n",text=True,
                              capture_output=True,check=True,timeout=8)
        invalid, cleared = map(json.loads,proc.stdout.splitlines())
        self.assertEqual(invalid["error"]["code"],-32602)
        self.assertEqual(cleared["result"]["structuredContent"]["data"]["disposition"],
                         {"delivery":"delivered_unverified","retry":"unsafe"})
        self.assertEqual(json.loads(self.cli("clipboard-get"))["data"],{"type":"text","found":False})
        self.assertTrue(json.loads(self.cli("clipboard-clear"))["ok"])
        for args in ("{}",'{"include_text":true}'):
            missing = subprocess.run([self.bin,"call","clipboard_read",args],capture_output=True,text=True,timeout=8)
            self.assertEqual(missing.returncode,1)
            self.assertEqual(json.loads(missing.stdout),{"supported":False,"capability":"clipboard.read",
                             "status":"unavailable","error_code":"clipboard_unavailable",
                             "privacy_sensitive":True,"content_redacted_from_telemetry":True})

    def disclosure_run(self,binary: str) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            def run(*args: str) -> str:
                proc = subprocess.run([binary,*args],env=env,capture_output=True,text=True,timeout=10)
                self.assertEqual(proc.returncode,0,(proc.stdout[:480],proc.stderr[:160]))
                return proc.stdout
            tree = json.loads(run("snapshot","--app","FerroLinuxFixture"))["data"]["tree"]
            control = next(n for n in tree["children"][0]["children"] if n.get("name")=="Details")
            self.assertEqual(control["role"],"switch")
            self.assertEqual(control["available_actions"],["Click","Expand","Collapse","SetFocus"])
            target = control["ref_id"]
            for command,expected,changed in (("expand",True,True),("expand",True,False),("collapse",False,True),("collapse",False,False)):
                data = json.loads(run(command,target,"--timeout-ms","800"))["data"]
                self.assertEqual(data["details"]["verification_scope"],"element_state")
                self.assertEqual("expanded" in data["post_state"].get("states",[]),expected)
                self.assertEqual(data["disposition"]["delivery"],"delivered_verified" if changed else "not_delivered")
                self.assertEqual(json.loads(run("is",target,"--property","expanded"))["data"]["result"],expected)
                assert self.app.stdout
                with selectors.DefaultSelector() as ready:
                    ready.register(self.app.stdout,selectors.EVENT_READ)
                    self.assertEqual(bool(ready.select(.5 if changed else .12)),changed)
                    if changed:
                        self.assertEqual(self.app.stdout.readline().strip(),str(expected))

    def test_form_text_styles(self) -> None:
        result = json.loads(self.cli("find","--app","FerroLinuxFixture","--name","Query","--first"))
        ref = result["data"]["match"]["ref_id"]
        args = ("get",ref,"--property","text-styles")
        reply = subprocess.run([self.bin,*args],capture_output=True,text=True,timeout=8)
        self.assertEqual(reply.returncode,0,reply.stdout)
        page = json.loads(reply.stdout)["data"]["value"]
        for opts,code in [(("--limit=0",),"INVALID_ARGS"),(("--limit","16385"),"INVALID_ARGS"),
                          (("--timeout-ms=0",),"TIMEOUT"),(("--timeout-ms=86400001",),"INVALID_ARGS")]:
            failure = subprocess.run([self.bin,*args,*opts],capture_output=True,text=True,timeout=8)
            self.assertNotEqual(failure.returncode,0,opts)
            self.assertEqual(json.loads(failure.stdout)["error"]["code"],code)
        self.assertEqual(page["total_chars"],8)
        self.assertFalse(page["truncated"])
        self.assertEqual([(r["start"],r["end"],r["text"],r["bold"]) for r in page["runs"]],
                         [(0,5,"Go 🦊 ",False),(5,8,"now",True)])
        part = json.loads(self.cli(*args,"--offset","3","--limit","3"))["data"]["value"]
        self.assertTrue(part["truncated"])
        self.assertEqual([r["text"] for r in part["runs"]],["🦊 ","n"])
        self.assertEqual(json.loads(self.cli(*args,"--offset=9"))["data"]["value"],
                         {"total_chars":8,"truncated":False,"runs":[]})

        client = self.rpc()
        tree = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]["data"]
        controls = tree["tree"]["children"][0]["children"]
        by_name = {node["name"]:node["ref_id"] for node in controls if "ref_id" in node}
        button = self.invoke(client,"get",ref_id=by_name["Search café"],property="text-styles")
        self.assertIn("ACTION_NOT_SUPPORTED",button)
        token = by_name["Query"]
        live = self.invoke(client,"get",ref_id=token,property="text-styles")
        self.assertEqual(json.loads(live)["result"]["structuredContent"]["data"]["value"],page)
        self.invoke(client,"clear",ref_id=token)
        empty = self.invoke(client,"get",ref_id=token,property="text-styles")
        self.assertEqual(json.loads(empty)["result"]["structuredContent"]["data"]["value"],
                         {"total_chars":0,"truncated":False,"runs":[]})
        self.invoke(client,"set_value",ref_id=token,value="mask-request")
        hidden = self.invoke(client,"get",ref_id=token,property="text-styles")
        self.assertNotIn("never-return-this",hidden)
        self.assertIn("STALE_REF",hidden)
        for run in page["runs"]:
            self.assertEqual(run.get("color_hex"),"#1234AB",run)
            self.assertEqual(run["font_size_pt"],14)
            self.assertTrue(run["italic"] and run["underline"] and run["strikethrough"])

    def test_form_wait_element(self) -> None:
        scope = ["--app","FerroLinuxFixture"]
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env = {**os.environ,"AGENT_DESKTOP_HOME":home.name,"DO_NOT_TRACK":"1"}
        for binary in (str(self.bin),os.environ.get("AGENT_DESKTOP_LINUX")):
            if not binary:
                continue
            with self.subTest(driver=Path(binary).name):
                def run(*args: str) -> str:
                    result = subprocess.run([binary,*args],capture_output=True,timeout=10,env=env)
                    self.assertEqual(result.returncode,0,result.stdout[:300])
                    return result.stdout.decode()
                ref = json.loads(run("find",*scope,"--name","Query","--first"))["data"]["match"]["ref_id"]
                for kind in ("exists","enabled","visible","value","actionable"):
                    args = [] if kind=="exists" else ["--predicate",kind]
                    if kind=="value":
                        args += ["--value","Initial"]
                    if kind=="actionable":
                        args += ["--action","set-value"]
                    reply = run("wait","--element",ref,"--timeout","3000",*args)
                    self.assertNotIn("Initial",reply)
                    data = json.loads(reply)["data"]
                    self.assertEqual((data["found"],data["ref"],data["predicate"]),(True,ref,kind))
                    self.assertTrue(data["observed"]["matched" if kind=="value" else kind])
                    if kind=="value":
                        self.assertEqual(data["observed"],{"matched":True,"value_present":True,"expected_chars":7,"value_chars":7})
                timeout = subprocess.run([binary,"wait","--element",ref,"--predicate","value","--value","secret 🌳","--timeout","550"],capture_output=True,timeout=10,env=env)
                self.assertEqual(timeout.returncode,1)
                self.assertNotIn(b"secret",timeout.stdout)
                self.assertNotIn(b"Initial",timeout.stdout)
                error = json.loads(timeout.stdout)["error"]
                self.assertEqual(error["code"],"TIMEOUT")
                self.assertEqual(error["details"]["last_observed"]["expected_chars"],8)
                self.assertEqual(json.loads(run("get",ref,"--property","value"))["data"]["value"],"Initial")
                if binary == str(self.bin):
                    destination = subprocess.run([binary,"get",ref,"--property","url"],
                                                 capture_output=True,timeout=10,env=env)
                    self.assertNotEqual(destination.returncode,0)
                    self.assertEqual(json.loads(destination.stdout)["error"]["code"],"PLATFORM_NOT_SUPPORTED")

    def test_form_wait_mcp(self) -> None:
        client = self.rpc()
        tree = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]["data"]
        controls = tree["tree"]["children"][0]["children"]
        button,disabled,field = [node["ref_id"] for node in controls[:3]]
        def wait(ref: str,**values: str | int) -> str:
            return self.invoke(client,"wait",element=ref,timeout=650,**values)
        self.assertIn("error",json.loads(wait(field,predicate="value")))
        self.assertIn("error",json.loads(wait(field,predicate="visible",action="click")))
        self.assertIn("error",json.loads(wait(field,predicate="actionable",action="unknown")))
        self.assertTrue(json.loads(wait(button,predicate="actionable"))["result"]["structuredContent"]["data"]["observed"]["actionable"])
        self.assertEqual(json.loads(wait(button,predicate="actionable",action="clear"))["result"]["structuredContent"]["error"]["code"],"ACTION_NOT_SUPPORTED")
        self.assertEqual(json.loads(wait(disabled,predicate="enabled"))["result"]["structuredContent"]["error"]["details"]["last_observed"],{"enabled":False,"applicable":True})
        self.assertIn("SNAPSHOT_NOT_FOUND",self.invoke(self.rpc(),"wait",element=field,timeout=650))
        self.invoke(client,"clear",ref_id=field)
        self.assertTrue(json.loads(wait(field,predicate="value",value=""))["result"]["structuredContent"]["data"]["observed"]["matched"])
        self.invoke(client,"set_value",ref_id=field,value="mask-request")
        masked = wait(field,predicate="value",value="never-return-this")
        self.assertNotIn("never-return-this",masked)
        self.assertIn("STALE_REF",masked)

    def test_event_protocol(self) -> None:
        client = self.rpc()
        def observe(event: str, **options: str | int) -> str:
            return self.invoke(client,"wait",event=event,**options)
        for args in ({"window":"Catalog"},{"window_id":"w-123"},{"text":"secret"}):
            self.assertIn("error",json.loads(observe("app-launched",timeout=0,**args)))
        result = json.loads(observe("app-launched",timeout=0))["result"]["structuredContent"]
        self.assertEqual(result["error"]["code"],"TIMEOUT")
        self.assertIsNone(result["error"]["details"]["baseline_counts"])
        for event in ("app-terminated","window-closed"):
            missing = json.loads(observe(event,app="AbsentFerroFixture",timeout=1000))["result"]["structuredContent"]["data"]
            self.assertTrue(missing["target_unresolved"])
            self.assertEqual(missing["event"],{"app":"AbsentFerroFixture","kind":event.replace("-","_")})
        app = "FerroLinuxFixture"
        tree = json.loads(self.invoke(client,"snapshot",app=app))["result"]["structuredContent"]["data"]
        ref = "@"+tree["snapshot_id"]+":e1"
        timeout = json.loads(observe("focus-changed",app=app,timeout=450))["result"]["structuredContent"]["error"]
        self.assertEqual(timeout["details"]["baseline_counts"],{"apps":1,"windows":1,"surfaces":0})
        self.assertTrue(json.loads(self.invoke(client,"is",ref_id=ref,property="enabled"))["result"]["structuredContent"]["data"]["result"])

    def test_event_process(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            name = "FerroPeer"
            executable = Path(home)/name
            shutil.copy(sys.executable,executable)
            def watch(event: str,*options: str) -> subprocess.Popen[bytes]:
                proc = subprocess.Popen([self.bin,"wait","--event",event,"--app",name,"--timeout","5000",*options],stdout=subprocess.PIPE)
                self.addCleanup(proc.communicate,timeout=7)
                self.addCleanup(proc.terminate)
                time.sleep(.45)
                self.assertIsNone(proc.poll(),event)
                return proc
            launched = watch("app-launched")
            opened = watch("window-opened","--window",'Catalog "A" • café')
            with subprocess.Popen([executable,"tests/fixtures/atspi_app.py"],stdout=subprocess.PIPE) as peer:
                try:
                    def verify(proc: subprocess.Popen[bytes],kind: str) -> str:
                        raw,_ = proc.communicate(timeout=7)
                        self.assertEqual(proc.returncode,0,raw[:400])
                        event = json.loads(raw)["data"]["event"]
                        self.assertEqual((event["kind"],event["pid"],event["app"]),(kind,peer.pid,name))
                        return str(event.get("window_id",""))
                    verify(launched,"app_launched")
                    wid = verify(opened,"window_opened")
                    self.assertTrue(wid)
                    ended = watch("app-terminated")
                    closed = watch("window-closed","--window-id",wid)
                finally:
                    peer.terminate()
                    peer.wait(timeout=5)
                self.assertEqual(verify(closed,"window_closed"),wid)
                verify(ended,"app_terminated")

    def check_event_window(self,binary: str) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            scope = ["--app","FerroLinuxFixture"]
            rows = json.loads(subprocess.check_output([binary,"list-windows",*scope],env=env,timeout=8))["data"]
            target = next(row for row in rows if row["title"]=="Second window")
            ref = json.loads(subprocess.check_output([binary,"find",*scope,"--window-id",target["id"],"--name","Search café","--first"],env=env,timeout=8))["data"]["match"]["ref_id"]
            with subprocess.Popen([binary,"wait",*scope,"--event","window-closed","--window-id",target["id"],"--timeout","4500"],env=env,stdout=subprocess.PIPE) as proc:
                time.sleep(.55)
                self.assertIsNone(proc.poll())
                subprocess.check_output([binary,"click",ref],env=env,timeout=8)
                raw,_ = proc.communicate(timeout=7)
                self.assertEqual(proc.returncode,0,raw[:450])
                event = json.loads(raw)["data"]["event"]
                self.assertEqual((event["kind"],event["pid"],event["window_id"],event["title"]),("window_closed",self.app.pid,target["id"],target["title"]))

    def test_windows_event_rename(self) -> None:
        self.check_event_window(str(self.bin))

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_windows_event_rename_pin(self) -> None:
        self.check_event_window(os.environ["AGENT_DESKTOP_LINUX"])

    def test_windows_event(self) -> None:
        self.check_event_window(str(self.bin))

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_windows_event_pin(self) -> None:
        self.check_event_window(os.environ["AGENT_DESKTOP_LINUX"])

    def verify_inventory(self,kind: str,opened: bool) -> None:
        binary,app,owner = self.bin,"FerroLinuxFixture",self.app.pid
        pin = os.environ.get("AGENT_DESKTOP_LINUX")
        reference = None
        if pin:
            probe = subprocess.run([pin,"list-surfaces","--app",app],capture_output=True,timeout=10)
            self.assertEqual(probe.returncode,0,probe.stdout[:450])
            reference = json.loads(probe.stdout)["data"]
        read = subprocess.run([binary,"list-surfaces","--app",app],capture_output=True,timeout=10)
        self.assertEqual(read.returncode,0,(read.stdout[:400],ascii(reference)[:650]))
        reply = json.loads(read.stdout)
        self.assertEqual((reply["ok"],reply["command"],reply["data"]["pid"]),(True,"list-surfaces",owner))
        rows = reply["data"]["surfaces"]
        self.assertEqual([row["type"] for row in rows if row["type"] in ("menu","sheet")],[kind] if opened else [])
        windows = json.loads(subprocess.check_output([binary,"list-windows","--app",app],timeout=10))["data"]
        self.assertEqual({row["id"] for row in rows if row["type"]=="window"},{w["id"] for w in windows if w["pid"]==owner})
        if reference is not None:
            self.assertCountEqual(rows,reference["surfaces"])

    def check_surface(self,binary: Path,kind: str) -> None:
        app,fixture = "FerroLinuxFixture",self.app
        assert fixture.stdin
        args = [binary,"wait","--app",app]
        def state(*flags: str) -> None:
            result = subprocess.run([*args,*flags,"--timeout","2500"],capture_output=True,timeout=8)
            self.assertEqual(result.returncode,0,result.stdout[:400])
            self.assertTrue(json.loads(result.stdout)["data"]["found"])
        state("--menu-closed")
        for transition in ("appeared","dismissed"):
            with subprocess.Popen([*args,"--event","surface-"+transition,"--timeout","4500"],stdout=subprocess.PIPE) as pending:
                time.sleep(.6)
                self.assertIsNone(pending.poll(),transition)
                cmd = kind if transition=="appeared" else "hide"
                fixture.stdin.write(cmd+"\n")
                fixture.stdin.flush()
                raw,_ = pending.communicate(timeout=7)
                self.assertEqual(pending.returncode,0,raw[:400])
                data = json.loads(raw)["data"]
                self.assertNotIn("target_unresolved",data)
                event = data["event"]
                self.assertEqual((event["kind"],event["surface"],event["pid"]),("surface_"+transition,kind,fixture.pid))
                state("--menu" if kind=="menu" and transition=="appeared" else "--menu-closed")
                if binary == self.bin:
                    self.verify_inventory(kind,transition=="appeared")

    def test_surface_menu(self) -> None:
        self.check_surface(self.bin,"menu")

    def test_surface_sheet(self) -> None:
        self.check_surface(self.bin,"sheet")

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_surface_sheet_pin(self) -> None:
        self.check_surface(Path(os.environ["AGENT_DESKTOP_LINUX"]),"sheet")

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_surface_menu_pin(self) -> None:
        self.check_surface(Path(os.environ["AGENT_DESKTOP_LINUX"]),"menu")

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_negative_origin(self) -> None:
        args = ["list-windows","--app","FerroLinuxFixture"]
        expected = json.loads(subprocess.check_output([os.environ["AGENT_DESKTOP_LINUX"],*args],timeout=8))["data"][0]["bounds"]
        self.assertLess(expected["x"],0)
        self.assertLess(expected["y"],0)
        self.assertEqual(json.loads(self.cli(*args))["data"][0]["bounds"],expected)

    def scroll_fixture(self, binary: str) -> None:
        scope = ["--app","FerroLinuxFixture"]
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            def run(*args: str) -> str:
                return subprocess.check_output([binary,*args],env=env,text=True,timeout=10)
            visible = json.loads(run("find",*scope,"--name","Product 0","--first"))["data"]["match"]["ref_id"]
            reply = json.loads(run("scroll-to",visible,"--timeout-ms=1500"))["data"]
            self.assertEqual(reply["steps"],[{"label":"Component.ScrollTo","mechanism":"semantic_api","outcome":"skipped","verified":True}])
            token = json.loads(run("find",*scope,"--name","Product 25","--first"))["data"]["match"]["ref_id"]
            proc = subprocess.run([binary,"scroll-to",token,"--timeout-ms=200"],env=env,capture_output=True,timeout=6)
            self.assertEqual(proc.returncode,1,proc.stdout[:280])
            failure = json.loads(proc.stdout)["error"]
            self.assertEqual(failure["code"],"TIMEOUT")
            self.assertEqual(failure["disposition"],{"delivery":"not_delivered","retry":"safe"})
            self.assertEqual(failure["details"]["kind"],"actionability_timeout")
            self.assertEqual(failure["details"]["last_report"]["report"]["checks"][0]["reason"],"live bounds unavailable")
            self.assertNotEqual(json.loads(run("list-windows",*scope))["data"][0]["title"],"Last product visible")

    def wheel_state(self, command: str="inspect") -> tuple[int,...]:
        assert self.app.stdin and self.app.stdout
        self.app.stdin.write(command+"\n")
        self.app.stdin.flush()
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(3))
        fields = self.app.stdout.readline().split()
        self.assertEqual(fields[0],"state")
        return tuple(int(x) for x in fields[1:])

    def wheel_run(self, binary: str) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            def run(*args: str, code: int=0) -> str:
                result = subprocess.run([binary,*args],env=env,text=True,capture_output=True,timeout=9)
                self.assertEqual(result.returncode,code,(args,result.stdout[:450],result.stderr[:160]))
                return result.stdout
            tree = json.loads(run("snapshot","--app","FerroLinuxFixture","--include-bounds"))["data"]["tree"]
            area = tree["children"][0]["children"][-1]
            self.assertEqual(area["role"],"scrollarea")
            self.assertEqual(area["available_actions"],["SetFocus","Scroll"])
            view = area["children"][0]
            self.assertEqual(view["role"],"group")
            self.assertEqual(view["available_actions"],["Scroll"])
            bounds = area["bounds"]
            center = tuple(round(bounds[key]+bounds[extent]/2) for key,extent in (("x","width"),("y","height")))
            token = area["ref_id"]
            initial = self.wheel_state()
            for flags,expected in ((["scroll",token],"POLICY_DENIED"),
                                   (["--headed","scroll",token,"--amount=0"],"INVALID_ARGS"),
                                   (["--headed","scroll",token,"--amount","1001"],"INVALID_ARGS")):
                error = json.loads(run(*flags,code=1))["error"]
                self.assertEqual(error["code"],expected,error)
                self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})
                self.assertEqual(self.wheel_state(),initial)
            for index,direction in enumerate(("down","up","right","left")):
                flags = [] if index==0 else ["--amount=3","--direction",direction]
                receipt = json.loads(run("--headed","scroll",token,*flags))["data"]
                self.assertEqual(receipt["action"],"scroll")
                self.assertEqual(receipt["steps"],[{"label":"XTEST.scroll","mechanism":"physical_synthetic",
                                                     "outcome":"succeeded","verified":False}])
                self.assertEqual(receipt["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
                time.sleep(.2)
                x,y,ticks,px,py,active = self.wheel_state()
                self.assertEqual((x>0,y>0),(direction=="right",direction=="down"),(direction,x,y,ticks))
                self.assertEqual(ticks,(index+1)*3)
                self.assertEqual((px,py),center)
                self.assertEqual(active,initial[-1])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel(self) -> None:
        self.wheel_run(str(self.bin))

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB") and os.environ.get("AGENT_DESKTOP_LINUX"),"Private X server and pin required")
    def test_wheel_pin(self) -> None:
        self.wheel_run(os.environ["AGENT_DESKTOP_LINUX"])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_mcp(self) -> None:
        scope = ["--session","wheel"]
        found = json.loads(self.cli(*scope,"find","--app","FerroLinuxFixture","--role","scrollarea","--first"))
        self.assertTrue(found["data"].get("match"),found)
        ref = found["data"]["match"]["ref_id"]
        initial = self.wheel_state()
        for flags,code in ((scope,"POLICY_DENIED"),(["--headed"],"SNAPSHOT_NOT_FOUND")):
            result = json.loads(self.invoke(self.rpc(*flags),"scroll",ref_id=ref))["result"]["structuredContent"]
            self.assertEqual(result["error"]["code"],code)
        client = self.rpc(*scope,"--headed")
        for bad in ({"amount":-1},{"amount":True},{"direction":2},{"timeout_ms":1.5},{"extra":1}):
            self.assertEqual(json.loads(self.invoke(client,"scroll",ref_id=ref,**bad))["error"]["code"],-32602)
        self.assertEqual(initial,self.wheel_state())
        result = json.loads(self.invoke(client,"scroll",ref_id=ref,amount=1))["result"]["structuredContent"]
        self.assertTrue(result["ok"],result)
        time.sleep(.2)
        self.assertEqual(self.wheel_state()[2],1)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_refusals(self) -> None:
        scope = ["--app","FerroLinuxFixture","--first"]
        def target(role: str) -> str:
            data = json.loads(self.cli("find",*scope,"--role",role))["data"]
            self.assertTrue(data.get("match"),data)
            return str(data["match"]["ref_id"])
        def refused(ref: str,code: str,*args: str,wayland: bool=False) -> None:
            initial = self.wheel_state()
            env = {**os.environ,"XDG_SESSION_TYPE":"wayland"} if wayland else os.environ
            result = subprocess.run([self.bin,"--headed","scroll",ref,*args],env=env,capture_output=True,timeout=8)
            self.assertEqual(result.returncode,1,result.stdout[:300])
            error = json.loads(result.stdout)["error"]
            self.assertEqual(error["code"],code,error)
            self.assertEqual(error["disposition"]["delivery"],"not_delivered")
            self.assertEqual(self.wheel_state(),initial)
        refused(target("button"),"ACTION_NOT_SUPPORTED")
        ref = target("scrollarea")
        refused(ref,"TIMEOUT","--timeout-ms=0")
        refused(ref,"PLATFORM_NOT_SUPPORTED",wayland=True)
        self.wheel_state("cover")
        time.sleep(.25)
        initial = self.wheel_state()
        with subprocess.Popen([self.bin,"--headed","scroll",ref],stdout=subprocess.PIPE) as proc:
            end = time.monotonic()+6
            while proc.poll() is None and time.monotonic()<end:
                self.assertEqual(self.wheel_state("glow"),(0,0),"No indicator on refused input")
                time.sleep(.05)
            raw,_ = proc.communicate(timeout=8)
            self.assertEqual(proc.returncode,1,raw[:340])
            error = json.loads(raw)["error"]
            self.assertEqual(error["code"],"ACTION_FAILED")
            self.assertEqual(error["disposition"]["delivery"],"not_delivered")
        self.assertEqual(self.wheel_state(),initial)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_interruption(self) -> None:
        result = json.loads(self.cli("find","--app","FerroLinuxFixture","--role","scrollarea","--first"))
        ref = result["data"]["match"]["ref_id"]
        run = subprocess.run([self.bin,"--headed","scroll",ref,"--amount","100"],timeout=8,capture_output=True)
        self.assertEqual(run.returncode,1,run.stdout[:300])
        error = json.loads(run.stdout)["error"]
        self.assertEqual(error["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
        self.assertTrue(error["details"]["physical_delivery_started"])
        time.sleep(.15)
        _,_,ticks,x,y,_ = self.wheel_state()
        self.assertEqual((x,y),(19,21))
        self.assertTrue(0<ticks<100)
        self.assertEqual(error["details"]["delivered_clicks"],ticks)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_session(self) -> None:
        before = self.wheel_state()
        with subprocess.Popen([self.bin,"--headed","mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as client:
            for delay in (0.0,5.4):
                time.sleep(delay)
                self.assertTrue(json.loads(self.invoke(client,"version"))["result"]["structuredContent"]["ok"])
                self.assertEqual(self.wheel_state(),before)
                rim,halo = self.wheel_state("glow")
                self.assertGreater(rim,1)
                self.assertEqual(halo,0)
            client.communicate(timeout=3)
        self.assertEqual(self.wheel_state("glow"),(0,0))

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_key_holds(self) -> None:
        cases=(("shift",False,"ACTION_NOT_SUPPORTED"),("bad+x",True,"INVALID_ARGS"),
               ("option+F4",False,"POLICY_DENIED"),("ctrl+alt+f12",False,"POLICY_DENIED"),
               ("control+option+delete",False,"POLICY_DENIED"),("win+tab",False,"POLICY_DENIED"),
               ("super",False,"POLICY_DENIED"),("alt+f4",True,"ACTION_NOT_SUPPORTED"),
               ("cmd+q",False,"ACTION_NOT_SUPPORTED"),("ctrl+alt+f13",False,"ACTION_NOT_SUPPORTED"))
        with tempfile.TemporaryDirectory() as home:
            before=self.wheel_state()
            for command in ("key-down","key-up"):
                client=self.rpc()
                for combo,force,code in cases:
                    with self.subTest(command=command,combo=combo,force=force):
                        args=[command,combo,*(["--force"] if force else [])]
                        result=subprocess.run([self.bin,*args],capture_output=True,text=True,timeout=5)
                        self.assertEqual(result.returncode,1,result.stdout[:120])
                        expected=json.loads(result.stdout)
                        self.assertEqual(expected["error"]["code"],code)
                        pin=os.environ.get("AGENT_DESKTOP_LINUX")
                        if pin:
                            paired=subprocess.run([pin,*args],text=True,capture_output=True,timeout=5,
                                env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"})
                            self.assertEqual(paired.returncode,1)
                            self.assertEqual(expected,json.loads(paired.stdout))
                        raw=json.loads(self.invoke(client,command.replace("-","_"),combo=combo,force=force))
                        self.assertEqual(raw["result"]["structuredContent"],expected)
                        self.assertEqual(self.wheel_state(),before)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_holds(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            before=self.wheel_state()
            for command in ("mouse-down","mouse-up"):
                for prefix,code in (([],"POLICY_DENIED"),(["--headed"],"ACTION_NOT_SUPPORTED")):
                    for binary in (os.environ.get("AGENT_DESKTOP_LINUX"),str(self.bin)):
                        if binary is None:
                            continue
                        with self.subTest(command=command,code=code,binary=binary):
                            result=subprocess.run([binary,*prefix,command,"--xy","222,312","--modifiers","shift"],
                                text=True,capture_output=True,timeout=5,
                                env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"})
                            self.assertEqual(result.returncode,1,result.stdout[:120])
                            self.assertEqual(json.loads(result.stdout)["error"]["code"],code)
                    client=self.rpc(*prefix)
                    raw=json.loads(self.invoke(client,command.replace("-","_"),xy="222,312",button="middle"))
                    self.assertEqual(raw["result"]["structuredContent"]["error"]["code"],code)
                    self.assertEqual(self.wheel_state(),before)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_holds_stale_wayland(self) -> None:
        before=self.wheel_state()
        with tempfile.TemporaryDirectory() as home:
            env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1","XDG_SESSION_TYPE":"wayland",
                 "WAYLAND_DISPLAY":str(Path(home)/"absent.sock")}
            for command in ("mouse-down","mouse-up"):
                for binary in (os.environ.get("AGENT_DESKTOP_LINUX"),str(self.bin)):
                    if binary is None:
                        continue
                    with self.subTest(command=command,binary=binary):
                        result=subprocess.run([binary,"--headed",command,"--xy","222,312"],
                                              text=True,capture_output=True,timeout=5,env=env)
                        self.assertEqual(result.returncode,1)
                        self.assertEqual(json.loads(result.stdout)["error"]["code"],"ACTION_NOT_SUPPORTED")
                        self.assertEqual(self.wheel_state(),before)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_mouse(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            for binary in [os.environ.get("AGENT_DESKTOP_LINUX"),str(self.bin)]:
                if binary is None:
                    continue
                before = self.wheel_state()
                for args,code in ((["mouse-move","--xy","222,312"],"POLICY_DENIED"),
                                  (["--headed","mouse-move","--xy=-1,30"],"INVALID_ARGS"),
                                  (["--headed","mouse-move","--xy","222,312"],"")):
                    run = subprocess.run([binary,*args],capture_output=True,text=True,timeout=9,
                                         env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"})
                    self.assertEqual(run.returncode,int(bool(code)),run.stdout[:240])
                    result = json.loads(run.stdout)
                    if code:
                        self.assertEqual(result["error"]["code"],code)
                        self.assertEqual(self.wheel_state(),before)
                    else:
                        data = result["data"]
                        self.assertEqual(data["target"],{"kind":"pointer","point":{"x":222,"y":312}})
                        self.assertEqual(data["steps"][0]["mechanism"],"physical_synthetic")
                        self.assertEqual(data["disposition"]["retry"],"unsafe")
                        self.assertEqual(self.wheel_state(),(*before[:3],222,312,before[-1]))
        before = self.wheel_state()
        result = subprocess.run([self.bin,"--headed","mouse-move","--xy","301,400"],text=True,
                                env={**os.environ,"XDG_SESSION_TYPE":"wayland"},capture_output=True,timeout=3)
        self.assertEqual(json.loads(result.stdout)["error"]["code"],"PLATFORM_NOT_SUPPORTED")
        for xy in ("NaN,30","-1,20","2,","1e999,20","20,30,40"):
            invalid = subprocess.run([self.bin,"--headed","mouse-move","--xy",xy],capture_output=True,timeout=3)
            self.assertEqual(json.loads(invalid.stdout)["error"]["code"],"INVALID_ARGS")
        self.assertEqual(self.wheel_state(),before)
        client = self.rpc("--headed")
        for bad in ({"xy":12},{"xy":"240,310","other":True},{}):
            self.assertEqual(json.loads(self.invoke(client,"mouse_move",**bad))["error"]["code"],-32602)
        response = json.loads(self.invoke(client,"mouse_move",xy="612,380"))["result"]["structuredContent"]
        self.assertTrue(response["ok"],response)
        self.assertGreater(response["data"]["details"]["delivered_events"],12)
        self.assertEqual(self.wheel_state()[3:5],(612,380))
        self.assertGreater(self.wheel_state("path")[0],10)
        self.assertGreater(min(self.wheel_state("glow")),1)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_takeover(self) -> None:
        run = subprocess.run([self.bin,"--headed","mouse-move","--xy=310,215"],capture_output=True,timeout=9)
        self.assertEqual(run.returncode,1,run.stdout[:200])
        self.assertEqual(json.loads(run.stdout)["error"]["disposition"]["retry"],"unsafe")
        self.assertEqual(self.wheel_state()[2:5],(0,19,21))

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Isolated X server required")
    def test_wheel_feedback(self) -> None:
        token = json.loads(self.cli("find","--app","FerroLinuxFixture","--role","scrollarea","--first"))["data"]["match"]["ref_id"]
        self.assertEqual(self.wheel_state("glow"),(0,0))
        start = time.monotonic()
        with subprocess.Popen([self.bin,"--headed","scroll",token],stdout=subprocess.PIPE) as client:
            while self.wheel_state()[2]==0 and time.monotonic()-start < 3:
                time.sleep(.03)
            self.assertGreater(self.wheel_state("path")[0],6)
            for delay in (0,.8,2.1,4.7):
                time.sleep(max(0,start+delay-time.monotonic()))
                rim,halo = self.wheel_state("glow")
                self.assertGreater(rim,1)
                self.assertGreater(halo,1)
            raw,_ = client.communicate(timeout=5)
            self.assertTrue(json.loads(raw)["ok"])
        self.assertGreaterEqual(time.monotonic()-start,5.0)
        # XCloseDisplay removes our windows, then GTK repaints the exposed
        # viewport asynchronously. Still require zero blue pixels in both probes.
        deadline = time.monotonic()+.25
        observed = self.wheel_state("glow")
        while observed != (0,0) and time.monotonic()<deadline:
            time.sleep(.01)
            observed = self.wheel_state("glow")
        self.assertEqual(observed,(0,0))

    def test_wheel_wayland_inventory(self) -> None:
        data = json.loads(subprocess.check_output([self.bin,"snapshot","--app","FerroLinuxFixture"],
                         env={**os.environ,"XDG_SESSION_TYPE":"wayland"},timeout=9))["data"]
        area = data["tree"]["children"][0]["children"][-1]
        self.assertEqual(area["role"],"scrollarea")
        self.assertNotIn("Scroll",area.get("available_actions",[]))
        self.assertNotIn("Scroll",area["children"][0].get("available_actions",[]))

    def test_scroll_mcp(self) -> None:
        client = self.rpc()
        found = json.loads(self.invoke(client,"find",app="FerroLinuxFixture",name="Product 0",first=True))["result"]["structuredContent"]
        ref = found["data"]["match"]["ref_id"]
        for params in ({"timeout_ms":-1},{"timeout_ms":"1"},{"app":"unknown"},{"timeout_ms":False}):
            invalid = json.loads(self.invoke(client,"scroll_to",ref_id=ref,**params))
            self.assertEqual(invalid["error"]["code"],-32602)
        result = json.loads(self.invoke(client,"scroll_to",ref_id=ref))["result"]["structuredContent"]
        self.assertEqual(result["data"]["steps"][0]["outcome"],"skipped")
        self.assertIn("--timeout-ms",self.cli("scroll-to","--help"))
        other = self.rpc()
        refused = json.loads(self.invoke(other,"scroll_to",ref_id=ref))["result"]["structuredContent"]
        self.assertEqual(refused["error"]["code"],"SNAPSHOT_NOT_FOUND")
        self.assertEqual(refused["error"]["disposition"],{"delivery":"not_delivered","retry":"safe"})
        invalid_cli = subprocess.run([self.bin,"scroll-to",ref,"--timeout-ms=1","--timeout-ms=2"],capture_output=True)
        self.assertEqual(invalid_cli.returncode,2)

    def test_scroll(self) -> None:
        self.scroll_fixture(str(self.bin))

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_scroll_pin(self) -> None:
        self.scroll_fixture(os.environ["AGENT_DESKTOP_LINUX"])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private X11 session required")
    def test_screenshot(self) -> None:
        import gi
        gi.require_version("GdkPixbuf","2.0")
        from gi.repository import GdkPixbuf
        def pixels(blob: bytes) -> bytes:
            loader = GdkPixbuf.PixbufLoader.new_with_type("png")
            self.assertTrue(loader.write(blob))
            self.assertTrue(loader.close())
            image = loader.get_pixbuf()
            self.assertEqual((image.get_width(),image.get_height()),(width,height))
            self.assertEqual(image.get_n_channels(),3)
            return bytes(image.get_pixels())

        bounds = json.loads(self.cli("list-displays"))["data"][0]["bounds"]
        width,height = bounds["width"],bounds["height"]
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            reference = os.environ.get("AGENT_DESKTOP_LINUX")
            actual = json.loads(self.cli("screenshot","--screen","0"))
            encoded = actual["data"].pop("data")
            metadata = {"version":"2.6","command":"screenshot","ok":True,
                        "data":{"format":"png","width":width,"height":height,"scale_factor":1.0}}
            self.assertEqual(actual,metadata)
            expected = pixels(base64.b64decode(encoded,validate=True))
            self.assertNotEqual(expected.count(0),len(expected))
            if reference:
                other = json.loads(subprocess.check_output([reference,"screenshot"],timeout=12,env=env))
                sample = pixels(base64.b64decode(other["data"].pop("data"),validate=True))
                self.assertEqual(other,metadata)
                self.assertTrue(sample==expected,"Decoded primary display differs from the pin")
            target = Path(home)/"display 雪.png"
            saved = json.loads(self.cli("screenshot",str(target)))["data"]
            self.assertEqual(saved,{**metadata["data"],"path":str(target)})
            self.assertEqual(target.stat().st_mode & 0o777,0o600)
            self.assertTrue(pixels(target.read_bytes())==expected)
            original = target.read_bytes()
            for args in (["--screen","1"],["--app","missing"],["--window-id","bad"],[str(target)]):
                refusal = subprocess.run([self.bin,"screenshot",*args],capture_output=True,timeout=8)
                self.assertNotEqual(refusal.returncode,0)
                self.assertNotIn(b"iVBOR",refusal.stdout)
            self.assertEqual(target.read_bytes(),original)
            destination = Path(home)/"mcp.png"
            cases = [{"app":"missing"},{"screen":False},{"screen":0,"output_path":str(destination)},{}]
            frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                                 "params":{"name":"desktop_screenshot","arguments":args}}) for i,args in enumerate(cases)]
            result = subprocess.check_output([self.bin,"mcp"],input="\n".join(frames)+"\n",text=True,timeout=12)
            replies = list(map(json.loads,result.splitlines()))
            self.assertEqual([r["id"] for r in replies],list(range(len(cases))))
            for failure in replies[:2]: self.assertEqual(failure["error"]["code"],-32602)
            self.assertEqual(replies[2]["result"]["structuredContent"]["data"]["path"],str(destination))
            self.assertTrue(pixels(destination.read_bytes())==expected)
            inline = replies[3]["result"]
            self.assertEqual(inline["structuredContent"],metadata)
            text,image = inline["content"]
            self.assertEqual(json.loads(text["text"]),metadata)
            self.assertEqual((image["type"],image["mimeType"]),("image","image/png"))
            self.assertTrue(pixels(base64.b64decode(image["data"],validate=True))==expected)
            for values in ({"DISPLAY":""},{"XDG_SESSION_TYPE":"wayland"},{"WAYLAND_DISPLAY":"wayland-missing"}):
                denied = subprocess.run([self.bin,"screenshot"],env={**env,**values},capture_output=True,timeout=5)
                self.assertEqual(denied.returncode,1)
                self.assertFalse(json.loads(denied.stdout)["ok"])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private X11 session required")
    def test_desktop_metadata(self) -> None:
        bounds = json.loads(self.cli("list-displays"))["data"][0]["bounds"]
        display = {"width":bounds["width"],"height":bounds["height"],"scale_factor":1.0}
        self.assertEqual(json.loads(self.cli("call","get_desktop_state",'{"metadata_only":"display"}')),display)
        self.cli("--headed","mouse-move","--xy","221,314")
        point = {"source":"x11","x":221,"y":314}
        self.assertEqual(json.loads(self.cli("get_desktop_state",'{"metadata_only":"pointer"}')),point)
        args = [{},{"metadata_only":"screen"},{"metadata_only":False},{"metadata_only":"display","include_screenshot":True},
                {"metadata_only":"pointer","session":"probe"},{"metadata_only":"display"}]
        frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                             "params":{"name":"get_desktop_state","arguments":a}}) for i,a in enumerate(args)]
        replies = list(map(json.loads,subprocess.check_output([self.bin,"mcp"],input="\n".join(frames)+"\n",
                                                           text=True,timeout=10).splitlines()))
        self.assertEqual([r["id"] for r in replies],list(range(len(args))))
        for failure in replies[:-2]: self.assertEqual(failure["error"]["code"],-32602)
        for reply,expected in zip(replies[-2:],(point,display),strict=True):
            self.assertFalse(reply["result"]["isError"])
            self.assertEqual(reply["result"]["structuredContent"],expected)
            self.assertEqual([c["type"] for c in reply["result"]["content"]],["text"])
        texts = ("✅ Cursor at (221, 314)",f"✅ Main display: {bounds['width']}x{bounds['height']} pixels @ 1x")
        for reply,text in zip(replies[-2:],texts,strict=True):
            self.assertEqual(reply["result"]["content"],[{"type":"text","text":text}])
        for mode,text in zip(("pointer","display"),texts,strict=True):
            raw = json.dumps({"metadata_only":mode})
            self.assertEqual(self.cli("get_desktop_state","--text",raw).strip(),text)
            self.assertEqual(self.cli("call","get_desktop_state",raw,"--text").strip(),text)
            duplicate = subprocess.run([self.bin,"get_desktop_state","--text",raw,"--text"],
                                       capture_output=True,timeout=5)
            self.assertEqual(duplicate.returncode,2)
        for values in ({"DISPLAY":""},{"WAYLAND_DISPLAY":"wayland-test"},{"XDG_SESSION_TYPE":"wayland"}):
            result = subprocess.run([self.bin,"get_desktop_state",'{"metadata_only":"pointer"}'],
                                    env={**os.environ,**values},capture_output=True,timeout=4)
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stdout)["code"],"unavailable")

    def test_display_inventory(self) -> None:
        response = json.loads(self.cli("list-displays"))
        self.assertTrue(response["ok"],response)
        self.assertEqual(response["command"],"list-displays")
        displays = response["data"]
        self.assertTrue(displays)
        self.assertTrue(displays[0]["is_primary"])
        for display in displays:
            self.assertTrue(display["id"])
            self.assertGreater(display["bounds"]["width"],0)
            self.assertGreater(display["bounds"]["height"],0)
            self.assertGreater(display["scale"],0)
        client = self.rpc()
        self.assertEqual(json.loads(self.invoke(client,"list_displays"))["result"]["structuredContent"],response)
        self.assertEqual(json.loads(self.invoke(client,"list_displays",app="test"))["error"]["code"],-32602)

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_display_inventory_pin(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            for display,wayland in ((os.environ["DISPLAY"],None),(None,None),(":9876",None),
                                    (os.environ["DISPLAY"],"wayland-missing"),(None,"wayland-missing"),
                                    ("unix"+os.environ["DISPLAY"],None)):
                with self.subTest(display=display,wayland=wayland):
                    env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
                    for key in ("WAYLAND_DISPLAY","DISPLAY","XDG_SESSION_TYPE"):
                        env.pop(key,None)
                    if display: env["DISPLAY"] = display
                    if wayland: env.update(WAYLAND_DISPLAY=wayland,XDG_RUNTIME_DIR=home)
                    def run(binary: str) -> str:
                        return subprocess.run([binary,"list-displays"],capture_output=True,text=True,env=env,timeout=8).stdout
                    expected = json.loads(run(os.environ["AGENT_DESKTOP_LINUX"]))
                    self.assertEqual(expected["ok"],display in (os.environ["DISPLAY"],"unix"+os.environ["DISPLAY"]))
                    self.assertEqual(json.loads(run(str(self.bin))),expected)

    def test_inventory_depth(self) -> None:
        rows = json.loads(self.cli("list-surfaces","--app","FerroLinuxFixture"))["data"]["surfaces"]
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["type"],"window")
        self.assertEqual(rows[0]["unclassified"],["sheet","menu"])

    def test_inventory_mcp(self) -> None:
        client = self.rpc()
        app = "FerroLinuxFixture"
        snapshot = json.loads(self.invoke(client,"snapshot",app=app))["result"]["structuredContent"]["data"]
        ref = "@"+snapshot["snapshot_id"]+":e1"
        listed = json.loads(self.invoke(client,"list_surfaces",app=app))["result"]["structuredContent"]
        self.assertEqual(listed,json.loads(self.cli("list-surfaces","--app="+app)))
        self.assertEqual(listed["data"]["pid"],self.app.pid)
        self.assertEqual(listed["data"]["surfaces"],[{"id":snapshot["window"]["id"],"type":"window","title":'Catalog "A" • café'}])
        self.assertTrue(json.loads(self.invoke(client,"is",ref_id=ref,property="enabled"))["result"]["structuredContent"]["data"]["result"])
        for key,value in (("app",""),("app",1),("pid",self.app.pid)):
            self.assertEqual(json.loads(self.invoke(client,"list_surfaces",**{key:value}))["error"]["code"],-32602)
        absent = json.loads(self.invoke(client,"list_surfaces",app="FerroAbsentApp"))["result"]["structuredContent"]
        self.assertEqual((absent["command"],absent["error"]["code"]),("list-surfaces","APP_NOT_FOUND"))

    def test_surface_mcp(self) -> None:
        client = self.rpc()
        app = "FerroLinuxFixture"
        self.assertIn("error",json.loads(self.invoke(client,"wait",app=app,menu=True,menu_closed=True)))
        self.assertIn("error",json.loads(self.invoke(client,"wait",app=app,menu="true")))
        self.assertIn("error",json.loads(self.invoke(client,"wait",event="surface-appeared")))
        closed = json.loads(self.invoke(client,"wait",app=app,menu_closed=True,timeout=2000))["result"]["structuredContent"]
        self.assertTrue(closed["data"]["found"])
        timed = json.loads(self.invoke(client,"wait",app=app,menu=True,timeout=400))["result"]["structuredContent"]
        self.assertEqual(timed["error"]["code"],"TIMEOUT")
        self.assertEqual(timed["error"]["details"]["predicate"],"menu")

    def test_wait(self) -> None:
        binary,app,title,label = self.bin,"FerroLinuxFixture",'Catalog "A" • café',"Search café"
        def run(*args: str) -> str:
            return subprocess.check_output([binary,*args],timeout=8).decode()
        self.assertEqual(json.loads(run("wait","2"))["data"],{"waited_ms":2})
        scope = ("wait","--app",app,"--timeout","2000")
        self.assertEqual(json.loads(run(*scope,"--window","catalog"))["data"]["window"]["title"],title)
        found = json.loads(run(*scope,"--text",label,"--count","1"))["data"]
        self.assertEqual(found["count"],1)
        self.assertTrue(found["ref"].startswith("@"+found["snapshot_id"]+":e"))
        for text,count in (("private-missing","1"),(label,"0")):
            failed = subprocess.run([binary,"wait","--app",app,"--text",text,"--count",count,"--timeout","125"],capture_output=True,timeout=8)
            self.assertEqual(failed.returncode,1)
            self.assertNotIn(text.encode(),failed.stdout)
            self.assertEqual(json.loads(failed.stdout)["error"]["code"],"TIMEOUT")
        self.assertTrue(json.loads(run("is",found["ref"],"--property","enabled"))["data"]["result"])
        absent = json.loads(run(*scope,"--text","absent","--count","0"))["data"]
        self.assertEqual((absent["count"],absent["ref"]),(0,None))
        client = self.rpc()
        reply = json.loads(self.invoke(client,"wait",app=app,text=label,timeout=2000))["result"]["structuredContent"]
        ref = reply["data"]["ref"]
        self.assertIn("error",json.loads(self.invoke(client,"wait",ms=True)))
        self.assertTrue(json.loads(self.invoke(client,"is",ref_id=ref,property="enabled"))["result"]["structuredContent"]["data"]["result"])
        self.assertFalse(json.loads(self.invoke(client,"click",ref_id=ref))["result"]["isError"])
        changed = json.loads(self.invoke(client,"wait",app=app,text="Updated",timeout=2500))["result"]["structuredContent"]["data"]
        self.assertGreaterEqual(changed["elapsed_ms"],100)
        self.assertNotEqual(changed["ref"],ref)

    def test_disclosure(self) -> None:
        self.disclosure_run(str(self.bin))

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the Linux pin")
    def test_disclosure_pin(self) -> None:
        self.disclosure_run(os.environ["AGENT_DESKTOP_LINUX"])

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_disclosure_disabled(self) -> None:
        for binary in (os.environ["AGENT_DESKTOP_LINUX"],str(self.bin)):
            with tempfile.TemporaryDirectory() as home:
                env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
                tree = json.loads(subprocess.check_output([binary,"snapshot","--app","FerroLinuxFixture"],
                                                          env=env,timeout=8))["data"]["tree"]
                ref = next(n["ref_id"] for n in tree["children"][0]["children"] if n.get("name")=="Locked options")
                for command in ("expand","collapse"):
                    for ms,code in (("0","ACTION_FAILED"),("90","TIMEOUT")):
                        with self.subTest(binary=binary,command=command,ms=ms):
                            proc = subprocess.run([binary,command,ref,"--timeout-ms="+ms],env=env,
                                                  capture_output=True,timeout=8)
                            self.assertEqual(proc.returncode,1)
                            error = json.loads(proc.stdout)["error"]
                            self.assertEqual(error["code"],code)
                            self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})
                            details = error["details"]
                            if ms != "0":
                                self.assertTrue(error["recovery"]["requires_fresh_snapshot"])
                                self.assertGreaterEqual(details["elapsed_ms"],int(ms))
                                details = details["last_report"]["report"]
                            self.assertIn({"check":"enabled","status":"fail","reason":"live enabled state is false"},
                                          details["checks"])

    def test_disclosure_wait_enabled(self) -> None:
        client = self.rpc()
        snapshot = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]
        refs = {n.get("name"):n.get("ref_id") for n in snapshot["data"]["tree"]["children"][0]["children"]}
        self.assertFalse(json.loads(self.invoke(client,"click",ref_id=refs["Enable options"]))["result"]["isError"])
        ref = refs["Locked options"]
        self.assertFalse(json.loads(self.invoke(client,"is",ref_id=ref,property="enabled"))["result"]["structuredContent"]["data"]["result"])
        outcome = json.loads(self.invoke(client,"wait",element=ref,predicate="enabled",timeout=2500))["result"]["structuredContent"]["data"]
        self.assertGreater(outcome["elapsed_ms"],100)
        self.assertEqual(outcome["observed"],{"enabled":True,"applicable":True})
        self.assertFalse(json.loads(self.invoke(client,"is",ref_id=ref,property="expanded"))["result"]["structuredContent"]["data"]["result"])

    def test_disclosure_enablement(self) -> None:
        client = self.rpc()
        snapshot = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]
        refs = {n.get("name"):n.get("ref_id") for n in snapshot["data"]["tree"]["children"][0]["children"]}
        self.assertFalse(json.loads(self.invoke(client,"click",ref_id=refs["Enable options"]))["result"]["isError"])
        ref = refs["Locked options"]
        self.assertFalse(json.loads(self.invoke(client,"is",ref_id=ref,property="enabled"))["result"]["structuredContent"]["data"]["result"])
        result = json.loads(self.invoke(client,"expand",ref_id=ref,timeout_ms=2500))["result"]["structuredContent"]
        self.assertEqual(result["data"]["disposition"]["delivery"],"delivered_verified")
        self.assertIn("expanded",result["data"]["post_state"]["states"])

    def test_disclosure_revert(self) -> None:
        match = json.loads(self.cli("find","--app","FerroLinuxFixture","--role","switch","--name","Reverting options","--first"))["data"]["match"]
        proc = subprocess.run([self.bin,"expand","--timeout-ms=0",match["ref_id"]],capture_output=True,timeout=8)
        self.assertEqual(proc.returncode,1)
        error = json.loads(proc.stdout)["error"]
        self.assertEqual(error["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(.5))
            self.assertEqual(self.app.stdout.readline().strip(),"reverted")
            self.assertFalse(ready.select(.15))

    def test_disclosure_mcp(self) -> None:
        client = self.rpc()
        snapshot = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]
        refs = {n.get("name"):n.get("ref_id") for n in snapshot["data"]["tree"]["children"][0]["children"]}
        for value in (True,"123",-1):
            err = json.loads(self.invoke(client,"expand",ref_id=refs["Details"],timeout_ms=value))
            self.assertEqual(err["error"]["code"],-32602)
        for name,code in (("Locked options","ACTION_FAILED"),("Search café","ACTION_NOT_SUPPORTED")):
            err = json.loads(self.invoke(client,"expand",ref_id=refs[name],timeout_ms=0))["result"]["structuredContent"]["error"]
            self.assertEqual(err["code"],code)
            self.assertEqual(err["disposition"]["delivery"],"not_delivered")
        for action,expected in (("expand",True),("collapse",False)):
            data = json.loads(self.invoke(client,action,ref_id=refs["Details"],timeout_ms=0))["result"]["structuredContent"]["data"]
            self.assertEqual("expanded" in data["post_state"].get("states",[]),expected)
        self.assertIn("--timeout-ms",self.cli("expand","--help"))

    def choice_run(self,binary: str) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            def run(*args: str,code: int=0) -> str:
                proc = subprocess.run([binary,*args],env=env,capture_output=True,text=True,timeout=8)
                self.assertEqual(proc.returncode,code,proc.stdout[:240])
                return proc.stdout
            tree = json.loads(run("snapshot","--app","FerroLinuxFixture"))["data"]["tree"]
            children = tree["children"][0]["children"]
            row = next(n for n in children if n.get("name")=="Remember")
            self.assertEqual(row["role"],"checkbox")
            self.assertIn("Click",row["available_actions"])
            target = row["ref_id"]
            disabled = next(n for n in children if n.get("name")=="Unavailable choice")["ref_id"]
            self.assertEqual(json.loads(run("get",disabled,"--property","states"))["data"],
                             {"ref":disabled,"property":"states","value":["disabled","checked"]})
            for prop,applicable in [("selected",True),("expanded",False)]:
                self.assertEqual(json.loads(run("is",target,"--property",prop))["data"],
                                 {"ref":target,"property":prop,"applicable":applicable,"result":False})
            for action in ("check","uncheck","toggle"):
                for ms,code in (("0","ACTION_FAILED"),("90","TIMEOUT")):
                    error = json.loads(run(action,disabled,"--timeout-ms="+ms,code=1))["error"]
                    self.assertEqual(error["code"],code)
                    self.assertEqual(error["disposition"]["delivery"],"not_delivered")
            for action,checked in (("check",True),("uncheck",False)):
                result = json.loads(run(action,target,"--timeout-ms","500"))["data"]
                self.assertEqual("checked" in result["post_state"].get("states",[]),checked)
                assert self.app.stdout
                self.assertEqual(self.app.stdout.readline().strip(),str(checked))
            for command,expected,changed in [("check",True,True),("check",True,False),("toggle",False,True),("uncheck",False,False)]:
                receipt = json.loads(run(command,target))["data"]
                self.assertEqual(receipt["details"]["verification_scope"],"element_state")
                self.assertEqual("checked" in receipt["post_state"].get("states",[]),expected)
                self.assertEqual(receipt["disposition"]["delivery"],"delivered_verified" if changed else "not_delivered")
                self.assertEqual("checked" in json.loads(run("get",target,"--property","states"))["data"]["value"],expected)
                state = json.loads(run("is",target,"--property","checked"))["data"]
                self.assertTrue(state["applicable"])
                self.assertIs(state["result"],expected)
                assert self.app.stdout
                with selectors.DefaultSelector() as ready:
                    ready.register(self.app.stdout,selectors.EVENT_READ)
                    self.assertEqual(bool(ready.select(.5 if changed else .1)),changed)
                    if changed:
                        self.assertEqual(self.app.stdout.readline().strip(),str(expected))

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_choice_reference(self) -> None:
        self.choice_run(os.environ["AGENT_DESKTOP_LINUX"])

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_choice_state_filter(self) -> None:
        app = "FerroLinuxFixture"
        for states in (["checked"],["disabled","checked=true"],["checked=0"],["checked=1","checked=false"],
                       ["disabled=false","checked"],["enabled"],["checked=yes"]):
            flags = [part for state in states for part in ("--state",state)]
            expected = ""
            for binary in (os.environ["AGENT_DESKTOP_LINUX"],self.bin):
                result = subprocess.run([binary,"find","--app",app,"--role","checkbox","--count",*flags],
                                        text=True,capture_output=True,timeout=8)
                self.assertEqual(result.returncode,int(states[0] in ("enabled","checked=yes")),(binary,states))
                value = json.dumps(json.loads(result.stdout),sort_keys=True)
                if expected:
                    self.assertEqual(value,expected)
                expected = value
            frame = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                     "params":{"name":"desktop_find","arguments":{"app":app,"role":"checkbox","states":states,"count":True}}}
            reply = json.loads(subprocess.check_output([self.bin,"mcp"],text=True,input=json.dumps(frame)+"\n",timeout=8))
            self.assertEqual(json.dumps(reply["result"]["structuredContent"],sort_keys=True),expected)

    def test_choice_cli(self) -> None:
        self.choice_run(str(self.bin))

    def test_choice_reversion(self) -> None:
        client = self.rpc()
        controls = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]["data"]["tree"]["children"][0]["children"]
        target = next(n for n in controls if n.get("name")=="Reverts")["ref_id"]
        result = json.loads(self.invoke(client,"check",ref_id=target))["result"]
        self.assertTrue(result["isError"])
        error = result["structuredContent"]["error"]
        self.assertEqual(error["code"],"ACTION_FAILED")
        self.assertEqual(error["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(1))
            self.assertEqual(self.app.stdout.readline().strip(),"reverted")
            self.assertFalse(ready.select(.15))
        self.assertFalse(error["details"]["postcondition_satisfied"])

    def test_choice_enablement(self) -> None:
        self.check_choice_enablement(timeout_ms=2500)

    def test_choice_default_enablement(self) -> None:
        self.check_choice_enablement()

    def check_choice_enablement(self,**options: int) -> None:
        client = self.rpc()
        snapshot = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]
        refs = {n.get("name"):n.get("ref_id") for n in snapshot["data"]["tree"]["children"][0]["children"]}
        self.assertFalse(json.loads(self.invoke(client,"click",ref_id=refs["Enable choice"]))["result"]["isError"])
        ref = refs["Unavailable choice"]
        self.assertFalse(json.loads(self.invoke(client,"is",ref_id=ref,property="enabled"))["result"]["structuredContent"]["data"]["result"])
        result = json.loads(self.invoke(client,"toggle",ref_id=ref,**options))["result"]["structuredContent"]
        self.assertEqual(result["data"]["disposition"]["delivery"],"delivered_verified")
        self.assertNotIn("checked",result["data"]["post_state"].get("states",[]))
        assert self.app.stdout
        with selectors.DefaultSelector() as events:
            events.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(events.select(1))
            self.assertEqual(self.app.stdout.readline().strip(),"False")
            self.assertFalse(events.select(.2))

    def test_choice_mcp(self) -> None:
        client = self.rpc()
        def call(tool: str,**params: str) -> str:
            return json.dumps(json.loads(self.invoke(client,tool,**params))["result"]["structuredContent"])
        controls = json.loads(call("snapshot",app="FerroLinuxFixture"))["data"]["tree"]["children"][0]["children"]
        refs = {n.get("name"):n.get("ref_id") for n in controls}
        timed = json.loads(self.invoke(client,"toggle",ref_id=refs["Unavailable choice"],timeout_ms=90))
        self.assertEqual(timed["result"]["structuredContent"]["error"]["code"],"TIMEOUT")
        self.assertEqual(json.loads(call("check",ref_id=refs["Unavailable choice"]))["error"]["code"],"TIMEOUT")
        self.assertEqual(json.loads(call("toggle",ref_id=refs["Search café"]))["error"]["code"],"ACTION_NOT_SUPPORTED")
        disabled = next(n for n in controls if n.get("name")=="Unavailable choice")
        self.assertEqual(set(disabled["states"]),{"disabled","checked"})
        ref = refs["Remember"]
        for prop,applicable in [("selected",True),("expanded",False)]:
            self.assertEqual(json.loads(call("is",ref_id=ref,property=prop))["data"],
                             {"ref":ref,"property":prop,"applicable":applicable,"result":False})
        rect = json.loads(call("get",ref_id=ref,property="bounds"))["data"]
        self.assertTrue(rect["live"])
        self.assertGreater(rect["value"]["height"],0)
        for tool,value in [("check",True),("uncheck",False),("toggle",True)]:
            self.assertEqual(json.loads(call(tool,ref_id=ref))["data"]["details"]["verification_scope"],"element_state")
            self.assertEqual("checked" in json.loads(call("get",ref_id=ref,property="states"))["data"]["value"],value)
            self.assertIs(json.loads(call("is",ref_id=ref,property="checked"))["data"]["result"],value)

    def compare_find(self,binary: str) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"XDG_CACHE_HOME":home,"DO_NOT_TRACK":"1"}
            def run(*args: str) -> str:
                proc = subprocess.run([binary,*args],env=env,capture_output=True,text=True,timeout=8)
                self.assertEqual(proc.returncode,0,proc.stdout[:160]+proc.stderr[:130])
                self.assertNotIn("never-return-this",proc.stdout)
                return proc.stdout
            find = ["find","--app","FerroLinuxFixture"]
            limited = json.loads(run(*find,"--role","button","--limit","1"))["data"]
            self.assertEqual(limited["total_matches"],2)
            self.assertTrue(limited["truncated"])
            row, = limited["matches"]
            self.assertTrue(row["interactive"])
            self.assertEqual(row["path"],['window:Catalog "A" • café','group'])
            self.assertEqual(row["name"],"Search café")
            for flags in [("--last",),("--nth","1")]:
                match = json.loads(run(*find,"--role","button",*flags))["data"]["match"]
                self.assertEqual(match["name"],"Unavailable")
                self.assertIn("disabled",match["states"])
                self.assertEqual(json.loads(run("get",match["ref_id"],"--property","title"))["data"]["value"],"Unavailable")
            none = json.loads(run(*find,"--role","button","--name","Search","--exact","--first"))["data"]
            self.assertIsNone(none["match"])
            query = json.loads(run(*find,"--role","textfield","--value","Initial","--first"))["data"]["match"]
            self.assertEqual(query["name"],"Query")
            self.assertEqual(query["value"],"Initial")
            self.assertEqual(json.loads(run(*find,"--role","button","--text","CAFÉ","--count"))["data"],{"count":1})
            self.assertEqual(json.loads(run("get",query["ref_id"],"--property","value"))["data"]["value"],"Initial")
            private = json.loads(run(*find,"--name","Private field","--first"))["data"]["match"]
            self.assertIsNone(private["value"])
            self.assertIn("secure",private["states"])

    def test_form_find(self) -> None:
        self.compare_find(str(self.bin))

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_form_find_pin(self) -> None:
        self.compare_find(os.environ["AGENT_DESKTOP_LINUX"])

    def test_form_find_isolated(self) -> None:
        app = "FerroLinuxFixture"
        client = self.rpc()
        other = self.rpc()
        def find(**filters: str | int | bool) -> str:
            return json.dumps(json.loads(self.invoke(client,"find",app=app,**filters))["result"]["structuredContent"]["data"])
        row = json.loads(find(native_id="catalog-query",description="catalog",first=True))["match"]
        self.assertEqual(row["name"],"Query")
        ref = row["ref_id"]
        self.assertEqual(json.loads(find(value="never-return-this",count=True)),{"count":0})
        self.assertEqual(json.loads(find(name="Query",count=True)),{"count":1})
        self.assertEqual(json.loads(self.invoke(client,"get",ref_id=ref,property="value"))["result"]["structuredContent"]["data"]["value"],"Initial")
        self.assertTrue(json.loads(self.invoke(other,"get",ref_id=ref))["result"]["isError"])
        self.assertEqual(json.loads(find(role="button",limit=0))["total_matches"],2)
        self.assertTrue(json.loads(self.invoke(client,"get",ref_id=ref))["result"]["isError"])

    def test_form_unrelated_change(self) -> None:
        session = ["--session","unrelated"]
        rows = json.loads(self.cli(*session,"find","--app","FerroLinuxFixture"))["data"]["matches"]
        refs = {item.get("name"):item["ref_id"] for item in rows}
        button,field = refs["Search café"],refs["Query"]
        self.assertTrue(json.loads(self.cli(*session,"click",button))["ok"])
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(2))
            self.assertEqual(self.app.stdout.readline().strip(),"Search café")
        stale = subprocess.run([self.bin,*session,"click",button],capture_output=True,timeout=8)
        self.assertEqual(json.loads(stale.stdout)["error"]["code"],"STALE_REF")
        unchanged = subprocess.run([self.bin,*session,"get",field,"--property","value"],capture_output=True,timeout=8)
        self.assertEqual(unchanged.returncode,0,unchanged.stdout)
        self.assertEqual(json.loads(unchanged.stdout)["data"]["value"],"Initial")

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private GTK fixture required")
    def test_form_busy_timeout(self) -> None:
        app = "FerroLinuxFixture"
        client = self.rpc("--session","busy-traversal")
        found = json.loads(self.invoke(client,"find",app=app,role="button",name="CAFÉ",first=True))
        token = found["result"]["structuredContent"]["data"]["match"]["ref_id"]
        self.app.send_signal(signal.SIGSTOP)
        try:
            start = time.monotonic()
            reply = json.loads(self.invoke(client,"snapshot",app=app,timeout_ms=150))
            self.assertLess(time.monotonic()-start,1.5)
            payload = reply["result"]["structuredContent"]
            self.assertEqual(payload["error"]["code"],"TIMEOUT")
            self.assertNotIn("data",payload)
        finally:
            self.app.send_signal(signal.SIGCONT)
        value = json.loads(self.cli("--session","busy-traversal","get",token,"--property","title"))
        self.assertEqual(value["data"]["value"],"Search café")
        fresh = json.loads(self.invoke(client,"snapshot",app=app,timeout_ms=3000))
        self.assertTrue(fresh["result"]["structuredContent"]["data"]["complete"])

    def test_form_deadlines(self) -> None:
        catalog = json.loads(subprocess.check_output([self.bin,"mcp"],text=True,timeout=8,
                             input='{"jsonrpc":"2.0","method":"tools/list","id":1}\n'))["result"]["tools"]
        for cmd in ("find","snapshot"):
            schema = next(t["inputSchema"] for t in catalog if t["name"]=="desktop_"+cmd)
            self.assertEqual(schema["properties"]["timeout_ms"]["type"],"integer")
            self.assertIn("--timeout-ms",self.cli(cmd,"--help"))
        app = "FerroLinuxFixture"
        client = self.rpc()
        original = json.loads(self.invoke(client,"find",app=app,role="button",name="CAFÉ",first=True))
        token = original["result"]["structuredContent"]["data"]["match"]["ref_id"]
        for command in ("find","snapshot"):
            for limit,code in ((0,"TIMEOUT"),(86400001,"INVALID_ARGS")):
                expected = ""
                for binary in (os.environ.get("AGENT_DESKTOP_LINUX"),self.bin):
                    if not binary:
                        continue
                    result = subprocess.run([binary,command,"--app",app,"--timeout-ms",str(limit)],
                                            capture_output=True,text=True,timeout=8)
                    self.assertEqual(result.returncode,1,(binary,command,limit))
                    payload = json.loads(result.stdout)
                    self.assertNotIn("data",payload)
                    self.assertEqual(payload["error"]["code"],code)
                    if expected:
                        self.assertEqual(json.dumps(payload,sort_keys=True),expected)
                    expected = json.dumps(payload,sort_keys=True)
                reply = json.loads(self.invoke(client,command,app=app,timeout_ms=limit))
                self.assertEqual(json.dumps(reply["result"]["structuredContent"],sort_keys=True),expected)
        count = json.loads(self.invoke(client,"find",app=app,timeout_ms=5000,role="button",count=True))
        self.assertEqual(count["result"]["structuredContent"]["data"]["count"],2)
        value = json.loads(self.invoke(client,"get",ref_id=token,property="title"))
        self.assertEqual(value["result"]["structuredContent"]["data"]["value"],"Search café")
        snap = json.loads(self.cli("snapshot","--app",app,"--timeout-ms=3000"))
        self.assertTrue(snap["data"]["complete"])

    def test_form_find_mcp(self) -> None:
        session = ["--session","finders"]
        client = self.rpc(*session)
        def find(**args: str | int | bool) -> str:
            return self.invoke(client,"find",app="FerroLinuxFixture",**args)
        reply = json.loads(find(role="button",name="CAFÉ",first=True))
        ref = reply["result"]["structuredContent"]["data"]["match"]["ref_id"]
        self.assertEqual(json.loads(find(role="button",count=True))["result"]["structuredContent"]["data"],{"count":2})
        self.assertEqual(json.loads(self.cli(*session,"get",ref,"--property","title"))["data"]["value"],"Search café")
        for invalid in [find(nth="1"),find(role=True),find(count=True,last=True),find(limit=-1),find(unknown="x")]:
            self.assertEqual(json.loads(invalid)["error"]["code"],-32602)
        self.assertTrue(json.loads(self.invoke(client,"click",ref_id=ref))["result"]["structuredContent"]["ok"])
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(2))
            self.assertEqual(self.app.stdout.readline().strip(),"Search café")

    def test_windows_session(self) -> None:
        app = "FerroLinuxFixture"
        client = self.rpc("--session","twins")
        reply = json.loads(self.invoke(client,"list_windows",app=app))["result"]["structuredContent"]
        windows = reply["data"]
        self.assertEqual(len(windows),2)
        self.assertEqual(json.loads(self.cli("list-windows"))["data"],windows)
        ids = {row["title"]:row["id"] for row in windows}
        self.assertEqual(len(set(ids.values())),2)
        peer = ids["Second window"]
        main = ids['Catalog "A" • café']
        for item in windows:
            self.assertEqual(item["pid"],self.app.pid)
            self.assertTrue(item["accessible"] and item["visible"])
            self.assertFalse(item["minimized"])
            self.assertGreater(item["bounds"]["width"],0)
        snap = json.loads(self.invoke(client,"snapshot",window_id=peer,app=app))["result"]["structuredContent"]["data"]
        self.assertEqual(snap["window"]["title"],"Second window")
        scoped = json.loads(self.cli("snapshot","--window-id",main,"--app",app))["data"]
        self.assertEqual(scoped["window"]["id"],main)
        selection = json.loads(self.invoke(client,"find",app=app,window_id=peer,role="button",name="Search café",first=True))["result"]["structuredContent"]
        ref = selection["data"]["match"]["ref_id"]
        self.assertEqual(selection["data"]["match"]["path"],["window:Second window"])
        self.assertTrue(json.loads(self.cli("--session","twins","click",ref))["ok"])
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(2))
            self.assertEqual(self.app.stdout.readline().strip(),"second closed")
            again = json.loads(self.invoke(client,"click",ref_id=ref))["result"]["structuredContent"]
            self.assertEqual(again["error"]["code"],"STALE_REF")
            for command in ("snapshot","find"):
                failure = subprocess.run([self.bin,command,"--app",app,"--window-id",peer],capture_output=True,timeout=6)
                self.assertEqual(json.loads(failure.stdout)["error"]["code"],"WINDOW_NOT_FOUND")
            self.assertFalse(ready.select(.1))
        remaining, = json.loads(self.cli("list-windows","--app",app))["data"]
        self.assertEqual(remaining["id"],main)

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_windows_focus_pin(self) -> None:
        app = "FerroLinuxFixture"
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            def pinned(*args: str) -> str:
                return subprocess.check_output([os.environ["AGENT_DESKTOP_LINUX"],*args],env=env,text=True,timeout=15)
            windows = json.loads(pinned("list-windows","--app",app))["data"]
            self.assertEqual(len(windows),2)
            first,second = windows
            cases = (("--app",app,"--window-id",second["id"]),("--app",app,"--title",first["title"]))
            expected = [json.loads(pinned("focus-window",*args)) for args in cases]
            for args,reply in zip(cases,expected):
                self.assertEqual(json.loads(self.cli("focus-window",*args)),reply)
            for row,reply in zip((second,first),expected):
                frame = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_focus_window",
                         "arguments":{"app":app,"window_id":row["id"]}}}
                raw = subprocess.check_output([self.bin,"mcp"],text=True,input=json.dumps(frame)+"\n",timeout=8)
                self.assertEqual(json.loads(raw)["result"]["structuredContent"],reply)
                current = json.loads(pinned("list-windows","--app",app))["data"]
                self.assertEqual([r["id"] for r in current if r["is_focused"]],[row["id"]])
            rejected = subprocess.run([self.bin,"focus-window","--app",app,"--title","missing-98"],
                                      capture_output=True,text=True,timeout=8)
            self.assertEqual(json.loads(rejected.stdout)["error"]["code"],"WINDOW_NOT_FOUND")

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_windows_pin(self) -> None:
        app = "FerroLinuxFixture"
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            def pinned(*args: str) -> str:
                return subprocess.check_output([os.environ["AGENT_DESKTOP_LINUX"],*args],env=env,text=True,timeout=10)
            expected = json.loads(pinned("list-windows","--app",app))
            self.assertEqual(len(expected["data"]),2)
            self.assertEqual(json.loads(self.cli("list-windows","--app",app)),expected)
            for row in expected["data"]:
                args = ["--app",app,"--window-id",row["id"]]
                self.assertEqual(json.loads(self.cli("snapshot",*args))["data"]["window"],
                                 json.loads(pinned("snapshot",*args))["data"]["window"])
                query = ["find",*args,"--role","button","--count"]
                self.assertEqual(json.loads(self.cli(*query)),json.loads(pinned(*query)))
            self.assertEqual(json.loads(self.cli("snapshot","--app",app))["data"]["window"],
                             json.loads(pinned("snapshot","--app",app))["data"]["window"])

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX") and not os.environ.get("FERRO_TEST_WM"),
                         "Requires pinned binary and unmanaged X11")
    def test_inventory_unmanaged(self) -> None:
        for command in ("list-windows","list-apps"):
            for app in ("FerroLinuxFixture","","AbsentFixture"):
                with self.subTest(command=command,app=app):
                    self.compare_unmanaged(command,app)

    def compare_unmanaged(self, command: str, app: str) -> None:
        expected = ""
        flags = ["--app",app] if app else []
        for binary in (os.environ["AGENT_DESKTOP_LINUX"],self.bin):
            result = subprocess.run([binary,command,*flags],text=True,capture_output=True,timeout=8)
            empty = app=="AbsentFixture" and command=="list-apps"
            self.assertEqual(result.returncode,0 if empty else 1)
            payload = json.loads(result.stdout)
            if not empty:
                self.assertNotIn("data",payload)
                if app=="AbsentFixture":
                    self.assertEqual(payload["error"]["code"],"APP_NOT_FOUND")
                else:
                    self.assertEqual(payload["error"]["details"]["kind"],"native_window_unproven")
            value = json.dumps(payload,sort_keys=True)
            if expected:
                self.assertEqual(value,expected)
            expected = value
        frame = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                 "params":{"name":"desktop_"+command.replace("-","_"),
                           "arguments":{"app":app} if app else {}}}
        reply = json.loads(subprocess.check_output([self.bin,"mcp"],text=True,input=json.dumps(frame)+"\n",timeout=8))
        self.assertEqual(json.dumps(reply["result"]["structuredContent"],sort_keys=True),expected)

    def test_windows_deadlines(self) -> None:
        self.compare_deadlines("list-windows")

    def test_apps_deadlines(self) -> None:
        self.compare_deadlines("list-apps")

    def compare_deadlines(self, command: str) -> None:
        app = "FerroLinuxFixture"
        args = [command,"--app",app]
        expected = json.loads(self.cli(*args))
        if command == "list-apps":
            self.assertEqual(len(expected["data"]["apps"]),1)
        else:
            self.assertEqual(len(expected["data"]),2)
        frame = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                 "params":{"name":"desktop_"+command.replace("-","_"),"arguments":{"app":app,"timeout_ms":5000}}}
        for timeout,code in ((5000,""),(0,"TIMEOUT"),(86400001,"INVALID_ARGS")):
            outputs: list[str] = []
            for binary in (os.environ.get("AGENT_DESKTOP_LINUX"),self.bin):
                if not binary:
                    continue
                with tempfile.TemporaryDirectory() as home:
                    result = subprocess.run([binary,*args,"--timeout-ms",str(timeout)],text=True,
                                            env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"},
                                            capture_output=True,timeout=10)
                self.assertEqual(result.returncode,1 if code else 0,(binary,result.stdout[:150]))
                payload = json.loads(result.stdout)
                if code:
                    self.assertEqual(payload["error"]["code"],code)
                else:
                    self.assertEqual(payload,expected)
                outputs.append(json.dumps(payload,sort_keys=True))
            self.assertEqual(outputs[0],outputs[-1])
        reply = json.loads(subprocess.check_output([self.bin,"mcp"],text=True,input=json.dumps(frame)+"\n",timeout=8))
        self.assertEqual(reply["result"]["structuredContent"],expected)

    def test_windows_invalid(self) -> None:
        missing = subprocess.run([self.bin,"list-windows","--app","Absent"],capture_output=True,timeout=6)
        self.assertEqual(json.loads(missing.stdout)["error"]["code"],"APP_NOT_FOUND")
        client = self.rpc()
        for cmd in ("find","snapshot"):
            for bad in ("","wrong",42):
                self.assertEqual(json.loads(self.invoke(client,cmd,app="FerroLinuxFixture",window_id=bad))["error"]["code"],-32602)
        self.assertEqual(json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture",name="x"))["error"]["code"],-32602)

    def test_shape_cli(self) -> None:
        args = ["snapshot","--app","FerroLinuxFixture"]
        root = json.loads(self.cli(*args,"--max-depth","0"))["data"]
        self.assertTrue(root["complete"])
        self.assertEqual(root["ref_count"],0)
        self.assertEqual(root["tree"]["children_count"],1)
        self.assertNotIn("children",root["tree"])
        self.assertNotIn("bounds",root["tree"])
        frame = json.loads(self.cli(*args,"--max-depth","1","--include-bounds"))["data"]
        nodes = frame["tree"]["children"][0]["children"]
        self.assertEqual(nodes[2]["role"],"statictext")
        self.assertEqual(nodes[3]["name"],"Outer")
        self.assertEqual(nodes[3]["children_count"],1)
        self.assertNotIn("children",nodes[3])
        self.assertGreater(nodes[0]["bounds"]["height"],0)
        self.assertIn("ref_id",nodes[3])
        self.assertEqual(json.loads(self.cli("get",nodes[3]["ref_id"],"--property","role"))["data"]["value"],"group")
        blocked = subprocess.run([self.bin,"click",nodes[3]["ref_id"]],capture_output=True,timeout=5)
        self.assertEqual(json.loads(blocked.stdout)["error"]["code"],"ACTION_NOT_SUPPORTED")
        self.assertNotIn("Deep",self.cli(*args,"--skeleton"))
        self.assertNotIn("Passive status",self.cli(*args,"-i"))
        self.assertIn("Deep",self.cli(*args,"--compact"))
        for flags in [("--max-depth","51"),("--max-depth","-1"),("--max-depth","2","--max-depth","3")]:
            self.assertEqual(subprocess.run([self.bin,*args,*flags],capture_output=True,timeout=5).returncode,2)

    def test_shape_session(self) -> None:
        session = ["--session","shape"]
        client = self.rpc(*session)
        def snap(**options: str | int | bool) -> str:
            return self.invoke(client,"snapshot",app="FerroLinuxFixture",**options)
        raw = snap(max_depth=2,interactive_only=True,compact=True,include_bounds=True)
        self.assertNotIn("Passive status",raw)
        self.assertNotIn("Deep",raw)
        tree = json.loads(raw)["result"]["structuredContent"]["data"]["tree"]
        children = tree["children"][0]["children"]
        self.assertIn("bounds",children[0])
        self.assertEqual(children[2]["children"][0]["children_count"],1)
        button = next(item for item in children if item.get("name")=="After")
        self.assertTrue(json.loads(self.cli(*session,"click",button["ref_id"]))["ok"])
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(2))
            self.assertEqual(self.app.stdout.readline().strip(),"After")
        for invalid in [snap(include_bounds="true"),snap(max_depth=True),snap(max_depth="1"),snap(skeleton=42)]:
            self.assertEqual(json.loads(invalid)["error"]["code"],-32602)

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_shape_pin(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            for flags in [("--max-depth","0"),("--max-depth","1"),("--max-depth","2","--include-bounds"),
                          ("--compact",),("--interactive-only",),("--skeleton","--include-bounds","--compact","-i")]:
                with self.subTest(flags=flags):
                    args = ["snapshot","--app","FerroLinuxFixture",*flags]
                    expected = json.loads(subprocess.check_output([os.environ["AGENT_DESKTOP_LINUX"],*args],env=env,timeout=9))["data"]
                    actual = json.loads(self.cli(*args))["data"]
                    for result in (actual,expected):
                        self.assertTrue(result["complete"])
                        if "children" in result["tree"]:
                            secure = result["tree"]["children"][0]["children"][-1]
                            self.assertIn("secure",secure["states"])
                            self.assertNotIn("value",secure)
                            # The pin grants a password reference. Ferro deliberately withholds it.
                            secure.pop("ref_id",None)
                            secure.pop("available_actions",None)
                    self.assertEqual(json.loads(json.dumps(actual["tree"]).replace(actual["snapshot_id"],"ID")),
                                     json.loads(json.dumps(expected["tree"]).replace(expected["snapshot_id"],"ID")))

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private X11 session required")
    def test_windows_activation(self) -> None:
        pid = self.app.pid
        def focused() -> str:
            rows = json.loads(self.cli("list-windows","--app","FerroLinuxFixture"))["data"]
            active, = [r["title"] for r in rows if r["is_focused"]]
            return str(active)
        def activate(raw: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run([self.bin,"call","bring_to_front",raw],capture_output=True,text=True,timeout=6)
        rows = json.loads(self.cli("call","list_windows",json.dumps({"pid":pid})))["windows"]
        windows = {str(row["title"]):int(row["window_id"]) for row in rows}
        if not os.environ.get("FERRO_TEST_WM"):
            reply = activate(json.dumps({"pid":pid,"window_id":next(iter(windows.values()))}))
            self.assertEqual(reply.returncode,1)
            self.assertEqual(json.loads(reply.stderr)["refusal"]["code"],"foreground_unavailable")
            self.assertIn("managed X11",json.loads(reply.stderr)["refusal"]["message"])
            return
        initial = focused()
        other, = [name for name in windows if name!=initial]
        target = windows[other]
        raw = json.dumps({"pid":pid,"window_id":target})
        for invalid in (raw[:-1]+',"pid":1}',raw[:-1]+',"extra":false}',"{}",
                        json.dumps({"pid":pid+1,"window_id":target}),
                        json.dumps({"pid":pid,"window_id":target+(1<<32)})):
            self.assertNotEqual(activate(invalid).returncode,0)
            self.assertEqual(focused(),initial)
        for env in ({"WAYLAND_DISPLAY":"wayland-test"},{"XDG_SESSION_TYPE":"wayland"},{"DISPLAY":""}):
            blocked = subprocess.run([self.bin,"call","bring_to_front",raw],env={**os.environ,**env},
                                     capture_output=True,timeout=6)
            self.assertEqual(blocked.returncode,1)
            self.assertEqual(focused(),initial)
        for previous in (windows[initial],target):
            response = activate(raw)
            self.assertEqual(response.returncode,0,response.stderr)
            data = json.loads(response.stdout)
            self.assertEqual(data,{"pid":pid,"window_id":target,"previous_window_id":previous,
                             "front_window_id":target,"activated":True,"request_accepted":True,
                             "unminimized":False,"path":"x11_net_active_window","status":"activated",
                             "exact_window_effect":{"verified":True}})
            self.assertEqual(focused(),other)
        for profile in ("--legacy-mcp","--text-only"):
            frame = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"bring_to_front",
                     "arguments":{"pid":pid,"window_id":windows[initial],"session":"win"}}}
            response = json.loads(subprocess.check_output([self.bin,"mcp",profile],input=json.dumps(frame)+"\n",
                                                          text=True,timeout=6))
            self.assertTrue(response["result"]["structuredContent"]["activated"])
            self.assertEqual(focused(),initial)
        result = activate(json.dumps({"pid":pid}))
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["front_window_id"],windows[focused()])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private X11 session required")
    def test_windows_frame(self) -> None:
        def frames() -> dict[int,dict[str,int]]:
            listed = json.loads(self.cli("call","list_windows",json.dumps({"pid":self.app.pid})))
            return {row["window_id"]:row["bounds"] for row in listed["windows"] if row["pid"]==self.app.pid}

        original = frames()
        self.assertEqual(len(original),2)
        target,sibling = sorted(original)
        first = original[target]
        args = {"pid":self.app.pid,"window_id":target,"x":74.5,"y":88,
                "width":first["width"]+41,"height":first["height"]+38}
        raw = json.dumps(args)
        for bad in (raw[:-1]+',"pid":1}',raw[:-1]+',"extra":0}',
                    json.dumps({**args,"width":0}),json.dumps({**args,"window_id":4294967295}),
                    json.dumps({**args,"pid":self.app.pid+1})):
            refused = subprocess.run([self.bin,"call","set_window_frame",bad],capture_output=True,timeout=5)
            self.assertNotEqual(refused.returncode,0)
        for env in ({"WAYLAND_DISPLAY":"wayland-test"},{"XDG_SESSION_TYPE":"wayland"}):
            blocked = subprocess.run([self.bin,"call","set_window_frame",raw],env={**os.environ,**env},
                                     capture_output=True,timeout=5)
            self.assertNotEqual(blocked.returncode,0)
        self.assertEqual(frames(),original)
        result = json.loads(self.cli("call","set_window_frame",raw))
        self.assertEqual(result["route"],"system_api")
        self.assertEqual(result["delivery"],{"mode":"not_applicable"})
        managed = bool(os.environ.get("FERRO_TEST_WM"))
        self.assertEqual(result["effect"],"confirmed" if managed else "suspected_noop")
        expected = {"x":75,"y":88,"width":first["width"]+41,"height":first["height"]+38}
        self.assertEqual(frames(),{target:expected if managed else first,sibling:original[sibling]})
        request = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"set_window_frame",
                   "arguments":{"pid":self.app.pid,"window_id":target,**first}}}
        reply = json.loads(subprocess.check_output([self.bin,"mcp"],input=json.dumps(request)+"\n",text=True,timeout=5))
        self.assertEqual(reply["result"]["structuredContent"]["effect"],"confirmed")
        self.assertEqual(frames(),original)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private X11 session required")
    def test_windows_cua(self) -> None:
        params = {"pid":self.app.pid,"on_screen_only":True}
        result = json.loads(self.cli("call","list_windows",json.dumps(params)))
        rows = result["windows"]
        self.assertEqual({w["title"] for w in rows},{'Catalog "A" • café',"Second window"})
        self.assertEqual([w["z_index"] for w in rows],[0,1])
        self.assertEqual(len({w["window_id"] for w in rows}),2)
        for item in rows:
            self.assertEqual(item["pid"],self.app.pid)
            self.assertGreater(item["window_id"],0)
            self.assertTrue(item["is_on_screen"])
            self.assertEqual(item["bounds"],{k:item[k] for k in ("x","y","width","height")})
            self.assertTrue(item["app_name"])
        self.assertEqual(json.loads(self.cli("list_windows",'{"pid":4294967295}')),{"windows":[]})
        for app in ("ATSPI","  Spi_ApP  ","\u2003ATSPI\u00a0","","  "):
            filtered = json.loads(self.cli("list_windows",json.dumps({**params,"app":app})))
            self.assertEqual(filtered,result)
        for query in ({"app":"Catalog"},{"app":"FakeLabel"},{"app":"ATSPI","pid":4294967295}):
            self.assertEqual(json.loads(self.cli("list_windows",json.dumps(query))),{"windows":[]})
        self.assertEqual(json.loads(self.cli("list_windows",'{"app":"ATSPI","on_screen_only":true}')),result)
        self.assertNotEqual(subprocess.run([self.bin,"list_windows",'{"app":"","app":"ATSPI"}'],
                                           capture_output=True,timeout=8).returncode,0)
        frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                             "params":{"name":"list_windows","arguments":value}})
                  for i,value in enumerate(({"pid":0},{"pid":"42"},{"pid":4294967296},{"on_screen_only":1},{"app":False},{"app":"\x00"},{**params,"app":"  ATSPI "}))]
        replies = list(map(json.loads,subprocess.check_output([self.bin,"mcp"],input="\n".join(frames)+"\n",
                                                           text=True,timeout=10).splitlines()))
        for failure in replies[:-1]: self.assertEqual(failure["error"]["code"],-32602)
        self.assertEqual(replies[-1]["result"]["structuredContent"],result)

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private X11 session required")
    def test_windows_cua_minimized(self) -> None:
        rows = json.loads(self.cli("list_windows",json.dumps({"pid":self.app.pid})))["windows"]
        self.assertEqual({item["title"]:item["is_on_screen"] for item in rows},
                         {'Catalog "A" • café':True,"Second window":False})
        visible = json.loads(self.cli("list_windows",json.dumps({"pid":self.app.pid,"on_screen_only":True})))
        self.assertEqual([item["title"] for item in visible["windows"]],['Catalog "A" • café'])
        for values in ({"WAYLAND_DISPLAY":"unsupported"},{"DISPLAY":""}):
            blocked = subprocess.run([self.bin,"call","list_windows","{}"],env={**os.environ,**values},
                                     capture_output=True,text=True,timeout=5)
            self.assertEqual(blocked.returncode,1)
            self.assertNotIn("windows",json.loads(blocked.stdout))

        if os.environ.get("FERRO_TEST_WM"):
            target = next(row["window_id"] for row in rows if not row["is_on_screen"])
            data = json.loads(self.cli("call","bring_to_front",json.dumps({"pid":self.app.pid,"window_id":target})))
            self.assertEqual(data["front_window_id"],target)
            restored = json.loads(self.cli("list_windows",json.dumps({"pid":self.app.pid,"on_screen_only":True})))
            self.assertIn(target,[row["window_id"] for row in restored["windows"]])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private Linux session required")
    def test_windows_apps(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env = {**os.environ,"HOME":directory,"XDG_DATA_HOME":str(root/"user"),"XDG_DATA_DIRS":str(root/"share")}
            for name,scope,extra in (("public","user",""),("public","share",""),("hidden","share","Hidden=true"),
                                     ("invisible","user","NoDisplay=true"),("link","share","Type=Link")):
                entry = root/scope/"applications"/(name+".desktop")
                entry.parent.mkdir(exist_ok=True,parents=True)
                kind = extra if extra=="Type=Link" else "Type=Application"
                entry.write_text(f"[Desktop Entry]\nName=Demo {scope}\n{kind}\nExec=/opt/desktop/fixture --open %U\n{extra}\n")
                os.utime(entry,(1700000000,1700000000))
            expected = {"active":False,"bundle_id":"public","kind":"desktop","last_used":"2023-11-14T22:13:20Z",
                        "launch_path":"/opt/desktop/fixture --open","name":"Demo user","pid":0,"running":False,"windows":[]}
            catalog = json.loads(subprocess.check_output([self.bin,"call","list_apps","{}"],env=env,text=True,timeout=8))
            self.assertEqual([row for row in catalog["apps"] if row["bundle_id"]],[expected])
            app = next(row for row in catalog["apps"] if row["pid"]==self.app.pid)
            self.assertTrue(app["running"])
            self.assertEqual(app["name"],"FerroLinuxFixtu")
            self.assertEqual(app["windows"],json.loads(self.cli("list_windows",json.dumps({"pid":self.app.pid})))["windows"])
            frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                                 "params":{"name":"list_apps","arguments":value}})
                      for i,value in enumerate(({"running":True},{}))]
            invalid, result = map(json.loads,subprocess.check_output([self.bin,"mcp"],env=env,text=True,timeout=8,
                                                         input="\n".join(frames)+"\n").splitlines())
            self.assertEqual(invalid["error"]["code"],-32602)
            self.assertIn(expected,result["result"]["structuredContent"]["apps"])
            wm_class = app["windows"][0]["app_name"]
            launcher = root/"user/applications/public.desktop"
            with launcher.open("a") as stream: stream.write("StartupWMClass="+wm_class.swapcase()+"\n")
            os.utime(launcher,(1700000000,1700000000))
            matched = json.loads(subprocess.check_output([self.bin,"list_apps"],env=env,text=True,timeout=8))
            linked = [row for row in matched["apps"] if row["bundle_id"]=="public" or row["pid"]==self.app.pid]
            self.assertEqual(linked,[{**expected,"pid":self.app.pid,"running":True,"windows":app["windows"]}])

    @unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB"),"Private Linux session required")
    def test_windows_apps_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root/"applications"
            folder.mkdir()
            record = b"[Desktop Entry]\nType=Application\nName=Decoy\nExec=/opt/decoy\n"
            (root/"unrelated").write_bytes(record)
            (folder/"alias.desktop").symlink_to(root/"unrelated")
            os.mkfifo(folder/"pipe.desktop")
            (folder/"huge.desktop").write_bytes(record+b"#"*1048576)
            (folder/"partial.desktop").write_bytes(record+b"\x00Hidden=true\n")
            env = {**os.environ,"XDG_DATA_HOME":directory,"XDG_DATA_DIRS":str(root/"empty")}
            data = subprocess.check_output([self.bin,"list_apps"],env=env,text=True,timeout=5)
            self.assertEqual([row["bundle_id"] for row in json.loads(data)["apps"] if row["bundle_id"]],[])

    def test_offline_help(self) -> None:
        env = {"PATH":"/usr/bin:/bin"}
        raw = subprocess.check_output([self.bin,"help","--json"],env=env,text=True,timeout=3)
        catalog = json.loads(raw)
        self.assertEqual(catalog["platform"],"linux-aarch64")
        self.assertNotIn("macOS",raw)
        self.assertNotIn("Cua",raw)
        self.assertIn("AT-SPI",self.cli("--help"))
        self.assertEqual(self.cli("version"),self.cli("--version"))
        request = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        reply = subprocess.check_output([self.bin,"mcp"],input=request,text=True,env=env,timeout=3)
        live = {t["name"]:t["inputSchema"] for t in json.loads(reply)["result"]["tools"]}
        pages = {p["mcp_tool"]:p for p in catalog["commands"] if p["mcp_tool"]}
        self.assertEqual({k:v["input_schema"] for k,v in pages.items()},live)
        self.assertTrue(pages["desktop_click"]["mutates_ui"])
        self.assertTrue(pages["bring_to_front"]["mutates_ui"])
        self.assertTrue(pages["set_window_frame"]["mutates_ui"])
        self.assertFalse(live["set_window_frame"]["additionalProperties"])
        self.assertTrue(pages["desktop_scroll_to"]["mutates_ui"])
        self.assertEqual(set(live["desktop_scroll_to"]["properties"]),{"ref_id","timeout_ms"})
        self.assertFalse(pages["desktop_snapshot"]["mutates_ui"])
        self.assertEqual([p["mcp_tool"] for p in catalog["commands"] if p["may_capture_pixels"]],["desktop_screenshot"])
        self.assertIn("AT-SPI",self.cli("snapshot","--help"))
        self.assertIn("ferro-desktop click",pages["desktop_click"]["usage"])
        self.assertIn("link",self.cli("click","--help"))
        self.assertIn("webarea",self.cli("snapshot","--help"))
        self.assertIn("--session",catalog["session"])
        self.assertIn("desktop_scroll",pages)
        self.assertTrue(pages["desktop_scroll"]["mutates_ui"])
        self.assertEqual(set(live["desktop_scroll"]["properties"]),{"ref_id","timeout_ms","direction","amount"})
        self.assertIn("--headed",self.cli("scroll","--help"))
        self.assertEqual(len(pages),36)
        for name in ("desktop_key_down","desktop_key_up"):
            self.assertFalse(pages[name]["mutates_ui"])
            self.assertEqual(set(live[name]["properties"]),{"combo","force"})
        for name in ("desktop_mouse_down","desktop_mouse_up"):
            self.assertFalse(pages[name]["mutates_ui"])
            self.assertEqual(set(live[name]["properties"]),{"xy","button","modifiers"})
        self.assertTrue(pages["desktop_focus_window"]["mutates_ui"])
        self.assertEqual(set(live["desktop_focus_window"]["properties"]),{"app","window_id","title"})
        self.assertEqual(live["get_desktop_state"]["required"],["metadata_only"])
        self.assertEqual(live["get_desktop_state"]["properties"]["metadata_only"]["enum"],["display","pointer"])
        self.assertFalse(pages["get_desktop_state"]["mutates_ui"])
        self.assertEqual(live["list_apps"]["properties"],{})
        self.assertEqual(set(live["list_windows"]["properties"]),{"pid","app","on_screen_only"})
        read = next(t for t in json.loads(reply)["result"]["tools"] if t["name"]=="clipboard_read")
        self.assertEqual(read["capabilities"],["clipboard.read","clipboard.types"])
        self.assertTrue(read["annotations"]["readOnlyHint"])
        self.assertTrue(read["risk"]["operation_sensitive"])
        self.assertEqual(set(live["clipboard_read"]["properties"]),{"include_text","session"})
        self.assertFalse(pages["clipboard_read"]["mutates_ui"])
        self.assertTrue(pages["desktop_clipboard_clear"]["mutates_ui"])
        self.assertFalse(pages["desktop_clipboard_get"]["mutates_ui"])
        self.assertIn("file_urls",live["desktop_clipboard_get"]["properties"]["format"]["enum"])
        self.assertIn("file-urls",self.cli("clipboard-get","--help"))
        self.assertIn("64 MiB",self.cli("clipboard-get","--help"))
        self.assertTrue(pages["desktop_mouse_move"]["mutates_ui"])
        self.assertEqual(set(live["desktop_mouse_move"]["properties"]),{"xy"})
        for command,props in [("get",("bounds","states","live")),("is",("expanded","selected","applicable"))]:
            for prop in props:
                self.assertIn(prop,self.cli(command,"--help"))
        for field in ("compact","interactive_only","skeleton","include_bounds","max_depth"):
            self.assertIn(field,live["desktop_snapshot"]["properties"])
            self.assertIn("--"+field.replace("_","-"),self.cli("snapshot","--help"))
        self.assertFalse(pages["desktop_list_windows"]["mutates_ui"])
        for command in ("snapshot","find"):
            self.assertIn("--window-id",self.cli(command,"--help"))
        self.assertIn("--nth",self.cli("find","--help"))
        self.assertFalse(pages["desktop_find"]["mutates_ui"])
        for action in ("check","uncheck","toggle"):
            self.assertTrue(pages["desktop_"+action]["mutates_ui"])
            self.assertIn("checked",self.cli(action,"--help"))
        for tool in ("desktop_focus","desktop_set_value","desktop_clear"):
            self.assertTrue(pages[tool]["mutates_ui"])
        for tool in ("desktop_get","desktop_is"):
            self.assertFalse(pages[tool]["mutates_ui"])
        self.assertIn("--headed",self.cli("focus","--help"))
        self.assertIn("value",self.cli("set-value","--help"))
        self.assertIn("unsafe",catalog["retry"])

    def test_no_bus(self) -> None:
        env = {"PATH":"/usr/bin:/bin","DBUS_SESSION_BUS_ADDRESS":"unix:path=/missing-session",
               "AT_SPI_BUS_ADDRESS":"unix:path=/missing-accessibility"}
        result = subprocess.run([self.bin,"list-apps"],capture_output=True,text=True,env=env,timeout=5)
        self.assertEqual(result.returncode,1,result.stderr[:200])
        self.assertEqual(json.loads(result.stdout)["error"]["code"],"PERM_DENIED")

    def test_duration_queue(self) -> None:
        batch=[{"jsonrpc":"2.0","id":i,"method":"tools/call",
                "params":{"name":"desktop_wait","arguments":{"ms":250}}} for i in range(9)]
        data="".join(json.dumps(frame)+"\n" for frame in batch)
        data+='{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":2}}\n'
        data+='{"jsonrpc":"2.0","method":"ping","id":"ready"}\n'
        raw=subprocess.check_output([self.bin,"mcp"],text=True,input=data,timeout=6)
        replies=[json.loads(line) for line in raw.splitlines()]
        self.assertEqual([r["id"] for r in replies[:2]],[8,"ready"])
        self.assertTrue(replies[0]["result"]["isError"])
        self.assertEqual(sorted(r["id"] for r in replies[2:]),[0,1,3,4,5,6,7])

    def test_message_limit(self) -> None:
        ping=b'{"jsonrpc":"2.0","method":"ping","id":7}'
        limit=4194304
        data=b" \t\r\n"+ping.ljust(limit)+b"\n"+ping.ljust(limit+1)+b"\n"+ping+b"\0suffix\n"+ping
        raw=subprocess.check_output([self.bin,"mcp"],input=data,timeout=18)
        accepted,large,invalid,last=[json.loads(line) for line in raw.splitlines()]
        self.assertEqual(accepted,{"jsonrpc":"2.0","id":7,"result":{}})
        self.assertEqual(last,accepted)
        self.assertEqual(large["error"]["code"],-32600)
        self.assertIsNone(large["id"])
        self.assertEqual(invalid["error"]["code"],-32700)

    def test_invalid(self) -> None:
        for args in (["snapshot","--app",""],["list-apps","--app",""],["click","@e1"]):
            result = subprocess.run([self.bin,*args],capture_output=True,text=True,timeout=5)
            self.assertEqual(result.returncode,2)
            self.assertIn("--help",result.stderr)
        frames = [json.dumps({"jsonrpc":"2.0","method":"tools/call","id":1,
            "params":{"name":"desktop_click","arguments":bad}}) for bad in [None,True,[],{},{"ref_id":2},{"ref_id":"@e1","extra":""}]]
        response = subprocess.check_output([self.bin,"mcp"],input="\n".join(frames)+"\n",text=True,timeout=5)
        self.assertEqual([json.loads(line)["error"]["code"] for line in response.splitlines()],[-32602]*len(frames))

    def test_inventory(self) -> None:
        version = json.loads(self.cli("version"))["data"]
        self.assertEqual((version["os"],version["target"]),("linux","aarch64"))
        apps = json.loads(self.cli("list-apps","--app","ferrolinux"))
        item, = apps["data"]["apps"]
        self.assertEqual(item["name"],"FerroLinuxFixture")
        self.assertEqual(item["pid"],self.app.pid)
        boot = Path("/proc/sys/kernel/random/boot_id").read_text()[:8]
        start = Path(f"/proc/{self.app.pid}/stat").read_text().rsplit(")",1)[1].split()[19]
        self.assertEqual(item["process_instance"],f"{boot}:{start}")
        self.assertEqual(item["presentation"],"foreground")
        self.assertEqual(json.loads(self.cli("list-apps","--app","AbsentFixture"))["data"]["apps"],[])
        frames = ['{"jsonrpc":"2.0","id":1,"method":"tools/list"}',
                  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"desktop_list_apps","arguments":{"app":"FerroLinuxFixture"}}}']
        raw = subprocess.check_output([self.bin,"mcp"],input="\n".join(frames)+"\n",text=True,timeout=8)
        catalog, result = map(json.loads,raw.splitlines())
        self.assertIn("desktop_list_apps",[t["name"] for t in catalog["result"]["tools"]])
        self.assertEqual(result["result"]["structuredContent"],apps)

    def rpc(self,*flags: str) -> subprocess.Popen[str]:
        client = subprocess.Popen([self.bin,*flags,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        self.addCleanup(client.communicate,timeout=5)
        self.addCleanup(client.terminate)
        return client

    def invoke(self,client: subprocess.Popen[str],tool: str,**values: str | int | bool) -> str:
        assert client.stdin and client.stdout
        frame = {"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"desktop_"+tool,"arguments":values}}
        client.stdin.write(json.dumps(frame)+"\n")
        client.stdin.flush()
        with selectors.DefaultSelector() as ready:
            ready.register(client.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(11 if tool=="scroll" else 8 if tool=="check" else 5))
        line = client.stdout.readline()
        self.assertNotIn("never-return-this",line)
        self.assertTrue(line)
        return line

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary")
    def test_form_pin(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            for binary in (os.environ["AGENT_DESKTOP_LINUX"],str(self.bin)):
                with self.subTest(driver=Path(binary).name):
                    def run(*args: str,code: int=0) -> str:
                        proc = subprocess.run([binary,*args],env=env,capture_output=True,text=True,timeout=8)
                        self.assertEqual(proc.returncode,code,proc.stdout[:160])
                        self.assertNotIn("never-return-this",proc.stdout)
                        return proc.stdout
                    tree = json.loads(run("snapshot","--app","FerroLinuxFixture"))["data"]["tree"]
                    field = tree["children"][0]["children"][2]
                    self.assertEqual(field["role"],"textfield")
                    self.assertIn("SetValue",field["available_actions"])
                    identifier = field["ref_id"]
                    self.assertEqual(json.loads(run("get","--property=value",identifier))["data"]["value"],
                                     json.loads(run("get",identifier))["data"]["value"])
                    self.assertTrue(json.loads(run("is","--property","enabled",identifier))["data"]["result"])
                    self.assertEqual(json.loads(run("get","@smissing:e1","--property=invalid",code=1))["error"]["code"],"INVALID_ARGS")
                    self.assertIn("SetFocus",field["available_actions"])
                    token = field["ref_id"]
                    self.assertEqual(json.loads(run("focus",token,code=1))["error"]["code"],"POLICY_DENIED")
                    for command,text in (("set-value","é 🌳"),("clear","")):
                        args = [text] if text else []
                        action = json.loads(run(command,token,*args))["data"]
                        self.assertEqual(action["steps"][0]["label"],"EditableText.SetTextContents")
                        self.assertEqual(action["disposition"]["delivery"],"delivered_verified")
                        self.assertEqual(json.loads(run("get",token,"--property","value"))["data"]["value"],text)
                        self.assertFalse(json.loads(run("is",token,"--property","focused"))["data"]["result"])
                    for args,expected in ((["set-value",token,"editing Δ","--timeout-ms=500"],"editing Δ"),
                                          (["set-value",token,"--","--timeout-ms=10"],"--timeout-ms=10"),
                                          (["clear","--timeout-ms","500",token],"")):
                        self.assertEqual(json.loads(run(*args))["data"]["disposition"]["delivery"],"delivered_verified")
                        self.assertEqual(json.loads(run("get",token,"--property","value"))["data"]["value"],expected)
                    for raw in (b"private-marker\xff",b"private-marker\x00",b"x"*131073,"private-marker Δ".encode(),b""):
                        piped = subprocess.run([binary,"set-value",token,"--stdin"],input=raw,env=env,
                                               capture_output=True,timeout=8)
                        self.assertNotIn(b"private-marker",piped.stdout+piped.stderr)
                        if raw in (b"","private-marker Δ".encode()):
                            self.assertEqual(piped.returncode,0)
                            self.assertEqual(json.loads(run("get",token,"--property","value"))["data"]["value"],raw.decode())
                        else:
                            self.assertEqual(json.loads(piped.stdout)["error"]["code"],"INVALID_ARGS")
                            self.assertEqual(json.loads(run("get",token,"--property","value"))["data"]["value"],"")
                    disabled = tree["children"][0]["children"][1]["ref_id"]
                    for ms in ("0","90"):
                        attempt = json.loads(run("--headed","focus",disabled,"--timeout-ms="+ms))["data"]
                        self.assertEqual(attempt["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
                        self.assertEqual(attempt["steps"][0]["label"],"Component.GrabFocus")
                        self.assertFalse(json.loads(run("is",disabled,"--property","focused"))["data"]["result"])
                    self.assertTrue(json.loads(run("--headed","focus",token,"--timeout-ms=0"))["ok"])
                    self.assertTrue(json.loads(run("is",token,"--property","focused"))["data"]["result"])
                    button = tree["children"][0]["children"][0]["ref_id"]
                    self.assertTrue(json.loads(run("--headed","focus",button))["ok"])

    def test_form_session(self) -> None:
        name = "forms_"+str(self.app.pid)
        session = ("--session",name)
        snap = ("snapshot","--app","FerroLinuxFixture")
        prefix = "@"+json.loads(self.cli(*session,*snap))["data"]["snapshot_id"]+":e"
        field = prefix+"3"
        self.assertEqual(json.loads(self.cli(*session,"get",field))["data"]["value"],"Initial")
        client = self.rpc(*session)
        other = self.rpc("--session","other")
        for isolated in [other,self.rpc()]:
            error = json.loads(self.invoke(isolated,"set_value",ref_id=field,value="incorrect"))["result"]
            self.assertEqual(error["structuredContent"]["error"]["code"],"SNAPSHOT_NOT_FOUND")
        value = "Café 🎈"
        result = json.loads(self.invoke(client,"set_value",ref_id=field,value=value))["result"]
        self.assertFalse(result["isError"],result)
        self.assertEqual(json.loads(self.cli("get",field,"--property","value",*session))["data"]["value"],value)
        tree = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]["data"]
        new = "@"+tree["snapshot_id"]+":e3"
        self.assertNotEqual(new,field)
        rejected = subprocess.run([self.bin,*session,"clear",field],capture_output=True,text=True,timeout=6)
        self.assertEqual(json.loads(rejected.stdout)["error"]["code"],"SNAPSHOT_NOT_FOUND")
        for cmd in (["clear",new],["set-value",new,"--help"]):
            self.assertTrue(json.loads(self.cli(*session,*cmd))["ok"])
        self.assertEqual(json.loads(self.invoke(client,"get",ref_id=new))["result"]["structuredContent"]["data"]["value"],"--help")
        newer = json.loads(self.cli(*session,*snap))["data"]["snapshot_id"]
        refused = json.loads(self.invoke(client,"clear",ref_id=new))["result"]
        self.assertEqual(refused["structuredContent"]["error"]["code"],"SNAPSHOT_NOT_FOUND")
        button = "@"+newer+":e1"
        self.assertTrue(json.loads(self.cli(*session,"click",button))["ok"])
        again = subprocess.run([self.bin,*session,"click",button],capture_output=True,text=True,timeout=6)
        self.assertEqual(json.loads(again.stdout)["error"]["code"],"STALE_REF")
        invalid = subprocess.run([self.bin,"--session","../escape",*snap],capture_output=True,timeout=6)
        self.assertEqual(invalid.returncode,2)

    def test_form_cache(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"XDG_CACHE_HOME":home,"FERRO_DESKTOP_SESSION":"test_cache"}
            def run(*args: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run([self.bin,*args],capture_output=True,env=env,text=True,timeout=8)
            snap = run("snapshot","--app","FerroLinuxFixture")
            self.assertEqual(snap.returncode,0)
            field = "@"+json.loads(snap.stdout)["data"]["snapshot_id"]+":e3"
            self.assertEqual(run("set-value",field,"sensitive marker").returncode,0)
            records = list(Path(home).glob("ferro-desktop/*.json"))
            self.assertEqual(len(records),1)
            record, = records
            self.assertEqual(record.stat().st_mode & 0o777,0o600)
            self.assertEqual(record.parent.stat().st_mode & 0o777,0o700)
            for marker in ("Initial","sensitive marker","Private field","Query","never-return-this"):
                self.assertNotIn(marker,record.read_text())
            original = record.read_text()
            payload = json.loads(original)
            stamp = payload.pop("time")
            self.assertGreater(stamp,0)
            invalid = [payload, {**payload,"time":0}, {**payload,"time":stamp+900_000_000}]
            if stamp > 900_000_000:
                invalid.append({**payload,"time":stamp-900_000_000})
            for candidate in invalid:
                with self.subTest(stamp=candidate.get("time")):
                    record.write_text(json.dumps(candidate))
                    self.assertEqual(json.loads(run("get",field).stdout)["error"]["code"],"SNAPSHOT_NOT_FOUND")
            record.write_text(original)
            record.chmod(0o644)
            self.assertNotEqual(run("clear",field).returncode,0)
            record.unlink()
            other = Path(home)/"target"
            other.write_text(original)
            record.symlink_to(other)
            self.assertNotEqual(run("get",field).returncode,0)
            self.assertEqual(other.read_text(),original)

    def test_form_mask(self) -> None:
        client = self.rpc()
        tree = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]["data"]
        ref = "@"+tree["snapshot_id"]+":e3"
        failure = json.loads(self.invoke(client,"set_value",ref_id=ref,value="mask-request"))["result"]
        self.assertTrue(failure["isError"])
        self.assertEqual(failure["structuredContent"]["error"]["disposition"]["retry"],"unsafe")
        for tool in ("get","clear"):
            outcome = json.loads(self.invoke(client,tool,ref_id=ref))["result"]["structuredContent"]
            self.assertEqual(outcome["error"]["code"],"STALE_REF")

    def test_form_semantic(self) -> None:
        client = self.rpc()
        def call(tool: str,**values: str | int | bool) -> str:
            line = self.invoke(client,tool,**values)
            self.assertIn("structuredContent",line,line[:280])
            return json.dumps(json.loads(line)["result"]["structuredContent"])
        data = json.loads(call("snapshot",app="FerroLinuxFixture"))["data"]
        controls = data["tree"]["children"][0]["children"]
        field,locked,secure = controls[2:]
        self.assertEqual((field["role"],field["name"]),("textfield","Query"))
        self.assertIn("SetValue",field["available_actions"])
        self.assertNotIn("SetValue",locked.get("available_actions",[]))
        self.assertNotIn("ref_id",secure)
        ref = field["ref_id"]
        before = json.loads(call("is",ref_id=ref,property="focused"))["data"]["result"]
        self.assertFalse(before)
        denied = json.loads(call("focus",ref_id=ref))["error"]
        self.assertEqual(denied["code"],"POLICY_DENIED")
        self.assertTrue(denied["details"]["foreground_effect"])
        self.assertEqual(json.loads(call("get",ref_id=ref,property="value"))["data"]["value"],"Initial")
        self.assertEqual(json.loads(call("set_value",ref_id=controls[0]["ref_id"],value="wrong"))["error"]["code"],"ACTION_NOT_SUPPORTED")
        for tool,expected in [("set_value","Café 🎈"),("clear","")]:
            line = call(tool,ref_id=ref,**({"value":expected} if tool=="set_value" else {}))
            self.assertNotIn("Caf",line)
            result = json.loads(line)["data"]
            self.assertEqual(result["disposition"],{"delivery":"delivered_verified","retry":"unsafe"})
            self.assertEqual(result["details"]["verification_scope"],"element_value")
            self.assertEqual(result["steps"][0]["label"],"EditableText.SetTextContents")
            self.assertEqual(json.loads(call("get",ref_id=ref,property="value"))["data"]["value"],expected)
            self.assertEqual(json.loads(call("is",ref_id=ref,property="focused"))["data"]["result"],before)
            assert self.app.stdout
            with selectors.DefaultSelector() as ready:
                ready.register(self.app.stdout,selectors.EVENT_READ)
                self.assertTrue(ready.select(3))
                self.assertEqual(self.app.stdout.readline().strip(),"value="+expected)
        self.assertTrue(json.loads(call("set_value",ref_id=ref,value="--timeout-ms=10",timeout_ms=500))["ok"])
        self.assertEqual(json.loads(call("get",ref_id=ref,property="value"))["data"]["value"],"--timeout-ms=10")
        self.assertTrue(json.loads(call("clear",timeout_ms=500,ref_id=ref))["ok"])
        self.assertEqual(json.loads(call("get",ref_id=ref,property="value"))["data"]["value"],"")
        for invalid in [{"ref_id":ref},{"ref_id":ref,"value":"a\x00b"},{"ref_id":ref,"value":"x","extra":"x"}]:
            self.assertEqual(json.loads(self.invoke(client,"set_value",**invalid))["error"]["code"],-32602)

    @unittest.skipUnless(os.environ.get("FERRO_TEST_WM") or os.environ.get("AGENT_DESKTOP_LINUX"),"Needs an active window in the private Openbox session")
    def test_form_headed(self) -> None:
        client = self.rpc("--headed")
        snap = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]
        ref = snap["data"]["tree"]["children"][0]["children"][2]["ref_id"]
        for expected in ("delivered_verified","not_delivered"):
            response = json.loads(self.invoke(client,"focus",ref_id=ref,timeout_ms=150))["result"]["structuredContent"]
            self.assertEqual(response["data"]["disposition"]["delivery"],expected)
            state = json.loads(self.invoke(client,"is",ref_id=ref,property="focused"))["result"]["structuredContent"]
            self.assertTrue(state["data"]["result"])

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires pinned CLI")
    def test_click_deadlines(self) -> None:
        for binary in (os.environ["AGENT_DESKTOP_LINUX"],str(self.bin)):
            with tempfile.TemporaryDirectory() as home:
                env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
                data = json.loads(subprocess.check_output([binary,"snapshot","--app","FerroLinuxFixture"],
                                                          env=env,text=True,timeout=8))["data"]
                ref = next(n["ref_id"] for n in data["tree"]["children"][0]["children"] if n.get("name")=="Unavailable")
                for ms,code in (("0","ACTION_FAILED"),("90","TIMEOUT"),("","TIMEOUT")):
                    with self.subTest(binary=binary,ms=ms):
                        options = ["--timeout-ms="+ms] if ms else []
                        started = time.monotonic()
                        proc = subprocess.run([binary,"click",ref,*options],env=env,
                                              text=True,capture_output=True,timeout=8)
                        self.assertEqual(proc.returncode,1)
                        error = json.loads(proc.stdout)["error"]
                        self.assertEqual(error["code"],code)
                        details = error["details"]
                        if ms != "0":
                            self.assertEqual(error["recovery"],{"strategy":"inspect_state_then_retry_original",
                                "retryable":True,"requires_fresh_snapshot":True,"retry_after_ms":250})
                            self.assertEqual(details["timeout_ms"],int(ms or "5000"))
                            self.assertGreaterEqual(details["elapsed_ms"],details["timeout_ms"])
                            self.assertEqual(details["last_report"]["phase"],"preflight")
                            details = details["last_report"]["report"]
                        self.assertFalse(details["actionable"])
                        self.assertIn({"check":"enabled","reason":"live enabled state is false","status":"fail"},
                                      details["checks"])
                        if not ms:
                            self.assertGreaterEqual(time.monotonic()-started,4.8)
                        self.assertEqual(error["disposition"]["delivery"],"not_delivered")

    def test_click_mcp_deadline(self) -> None:
        client = self.rpc()
        snapshot = json.loads(self.invoke(client,"snapshot",app="FerroLinuxFixture"))["result"]["structuredContent"]
        refs = {n.get("name"):n.get("ref_id") for n in snapshot["data"]["tree"]["children"][0]["children"]}
        refusal = json.loads(self.invoke(client,"click",ref_id=refs["Unavailable"],timeout_ms=90))["result"]
        self.assertEqual(refusal["structuredContent"]["error"]["code"],"TIMEOUT")
        success = json.loads(self.invoke(client,"click",ref_id=refs["Search café"],timeout_ms=500))["result"]
        self.assertEqual(success["structuredContent"]["data"]["disposition"]["retry"],"unsafe")
        assert self.app.stdout
        with selectors.DefaultSelector() as events:
            events.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(events.select(2))
            self.assertEqual(self.app.stdout.readline().strip(),"Search café")
            self.assertFalse(events.select(.2))

    def test_cua_sessions(self) -> None:
        for profile in ("--legacy-mcp","--text-only"):
            client = subprocess.Popen(
                [self.bin,"mcp",profile],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
            self.addCleanup(client.communicate,timeout=5)
            self.addCleanup(client.terminate)
            def exchange(method: str,params: str) -> str:
                assert client.stdin and client.stdout
                frame = {"jsonrpc":"2.0","id":1,"method":method,"params":json.loads(params)}
                client.stdin.write(json.dumps(frame)+"\n")
                client.stdin.flush()
                with selectors.DefaultSelector() as gate:
                    gate.register(client.stdout,selectors.EVENT_READ)
                    self.assertTrue(gate.select(4))
                line = client.stdout.readline()
                self.assertTrue(line,profile)
                return line
            def call(name: str,**args: str|int) -> str:
                response = json.loads(exchange("tools/call",json.dumps({"name":name,"arguments":args})))
                return json.dumps(response["result"]["structuredContent"])
            tools = json.loads(exchange("tools/list","{}"))["result"]["tools"]
            self.assertEqual({t["name"] for t in tools},{"get_session","start_session","list_sessions","end_session",
                             "list_apps","list_windows","get_desktop_state","clipboard_read","set_window_frame","bring_to_front"})
            self.assertEqual({t["name"] for t in tools if "session" not in t["inputSchema"]["properties"]},{"list_sessions"})
            self.assertEqual(json.loads(call("list_sessions"))["sessions"],[])
            self.assertEqual(json.loads(call("get_session",session="test"))["code"],"session_not_started")
            self.assertTrue(json.loads(call("start_session",session="test"))["active"])
            self.assertFalse(json.loads(call("start_session",session="test"))["revived"])
            self.assertEqual(json.loads(call("get_session",session="test"))["transport"],"mcp_stdio")
            self.assertTrue(json.loads(call("start_session",session="sibling"))["active"])
            self.assertEqual(json.loads(call("list_sessions",limit=1))["next_cursor"],"o:1")
            self.assertEqual(json.loads(call("list_sessions",cursor="o:1"))["sessions"][0]["session"],"test")
            self.assertFalse(json.loads(call("end_session",session="test"))["active"])
            self.assertEqual(json.loads(call("list_windows",session="test"))["refusal"]["code"],"session_ended")
            self.assertEqual(json.loads(call("get_session",session="test"))["code"],"session_not_started")
            self.assertTrue(json.loads(call("start_session",session="test"))["revived"])
            self.assertEqual(json.loads(call("get_session",session="sibling"))["state"],"active")
            self.assertEqual(json.loads(call("start_session",session="__cua_runtime_x"))["code"],"invalid_arguments")
            self.assertIn("error",json.loads(exchange("tools/call",'{"name":"desktop_click","arguments":{}}')))
            windows = json.loads(call("list_windows",session="live",pid=self.app.pid))["windows"]
            self.assertEqual({row["pid"] for row in windows},{self.app.pid})
            self.assertFalse(json.loads(call("get_session",session="live"))["implicit"])
            for filters in (dict(pid=self.app.pid,session="live"),dict(pid=self.app.pid,session="live",app=windows[0]["app_name"])):
                self.assertEqual(json.loads(call("list_windows",**filters))["windows"],windows)
            self.assertIn("apps",json.loads(call("list_apps",session="live")))
            other = subprocess.check_output([self.bin,"mcp",profile],text=True,timeout=5,
                input='{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"list_sessions","arguments":{}}}\n')
            self.assertEqual(json.loads(other)["result"]["structuredContent"]["sessions"],[])

    def test_click(self) -> None:
        client = subprocess.Popen([self.bin,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        self.addCleanup(client.communicate,timeout=5)
        self.addCleanup(client.terminate)
        def send(name: str,key: str,value: str) -> str:
            assert client.stdin and client.stdout
            client.stdin.write(json.dumps({"jsonrpc":"2.0","id":3,"method":"tools/call",
                "params":{"name":name,"arguments":{key:value}}})+"\n")
            client.stdin.flush()
            with selectors.DefaultSelector() as ready:
                ready.register(client.stdout,selectors.EVENT_READ)
                self.assertTrue(ready.select(8))
            line = client.stdout.readline()
            self.assertNotIn("never-return-this",line)
            self.assertIn("structuredContent",line)
            return line
        def snap() -> str:
            data = json.loads(send("desktop_snapshot","app","FerroLinuxFixture"))["result"]["structuredContent"]["data"]
            return "@"+data["snapshot_id"]+":e"
        old = snap()
        current = snap()
        self.assertNotEqual(old,current)
        for token,code in [(old+"1","SNAPSHOT_NOT_FOUND"),(current+"2","TIMEOUT"),(current+"3","STALE_REF")]:
            result = json.loads(send("desktop_click","ref_id",token))["result"]
            self.assertTrue(result["isError"])
            self.assertEqual(result["structuredContent"]["error"]["code"],code)
        result = json.loads(send("desktop_click","ref_id",current+"1"))["result"]
        self.assertFalse(result["isError"])
        self.assertEqual(result["structuredContent"]["data"]["disposition"]["retry"],"unsafe")
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(3))
            self.assertEqual(self.app.stdout.readline().strip(),"Search café")
            self.assertFalse(ready.select(0.15))
        changed = json.loads(send("desktop_click","ref_id",current+"1"))["result"]
        self.assertTrue(changed["isError"])
        self.assertEqual(changed["structuredContent"]["error"]["code"],"STALE_REF")

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary and an X11 window manager")
    def test_pinned(self) -> None:
        pin = os.environ["AGENT_DESKTOP_LINUX"]
        args = ["--app","FerroLinuxFixture"]
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            for command in ("list-apps","snapshot"):
                upstream = subprocess.check_output([pin,command,*args],text=True,env=env,timeout=8)
                expected = json.loads(upstream)["data"]
                actual = json.loads(self.cli(command,*args))["data"]
                if command=="list-apps":
                    self.assertEqual(actual,expected)
                    continue
                for key in ("app","window","complete"):
                    self.assertEqual(actual[key],expected[key])
                queue = [(actual["tree"],expected["tree"])]
                while queue:
                    node,other = queue.pop()
                    for key in ("role","name","states"):
                        self.assertEqual(node.get(key),other.get(key))
                    if other["role"]=="button":
                        self.assertIn("Click",other["available_actions"])
                        self.assertIn("Click",node["available_actions"])
                        self.assertEqual(node["ref_id"].split(":")[1],other["ref_id"].split(":")[1])
                    queue.extend(zip(node.get("children",[]),other.get("children",[]),strict=True))

    def test_tree(self) -> None:
        raw = self.cli("snapshot","--app","FerroLinuxFixture")
        self.assertNotIn("never-return-this",raw)
        data = json.loads(raw)["data"]
        self.assertEqual(data["app"],"FerroLinuxFixture")
        self.assertEqual(data["window"]["title"],'Catalog "A" • café')
        self.assertRegex(data["window"]["id"],r"^w-\d+\.\d+-org-a11y-atspi-accessible-\d+$")
        self.assertTrue(data["complete"])
        self.assertEqual(data["tree"]["role"],"window")
        queue = [data["tree"]]
        while queue:
            node = queue.pop()
            queue.extend(node.get("children",[]))
            if node.get("name")=="Search café":
                self.assertEqual(node["role"],"button")
                self.assertIn("Click",node["available_actions"])
                self.assertEqual(node["ref_id"],"@"+data["snapshot_id"]+":e1")
            elif node.get("name")=="Unavailable":
                self.assertIn("disabled",node["states"])
            elif node.get("name")=="Private field":
                self.assertNotIn("ref_id",node)
                self.assertEqual(node["role"],"textfield")
                self.assertIn("secure",node["states"])
        self.assertIn("Private field",raw)
        self.assertIn("Search café",raw)
        self.assertIn("Unavailable",raw)
        self.assertEqual(data["ref_count"],2)
        missing = subprocess.run([self.bin,"snapshot","--app","AbsentFixture"],capture_output=True,text=True,timeout=8)
        self.assertEqual(missing.returncode,1)
        self.assertEqual(json.loads(missing.stdout)["error"]["code"],"APP_NOT_FOUND")

if __name__ == "__main__":
    unittest.main()
