"""Sample only the driver overlay and disposable fixture windows."""
import json
import os
import time
import subprocess
import unittest
from pathlib import Path
from fixture_app import Fixture, build_fixture
from test_interop import BINARY
from test_browser import read_event, reference


class Feedback(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        subprocess.run(["swiftc", "-strict-concurrency=complete", "-warnings-as-errors",
                        "tests/fixtures/Indicator.swift", "-o", ".build/indicator"], check=True)

    def check_action(self, name: str, role: str, label: str, width: int, height: int) -> None:
        app = "Ferro" + name + "Fixture"
        fixture = Fixture(build_fixture(app, "tests/fixtures/" + name + ".swift"))
        self.addCleanup(fixture.close)
        read_event(fixture)
        with subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
            def send(tool: str, **args: str) -> None:
                assert server.stdin
                server.stdin.write(json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                    "params":{"name":tool,"arguments":args}}) + "\n")
                server.stdin.flush()
            for _ in range(30):
                send("desktop_snapshot", app=app)
                tree = json.loads(json.loads(read_event(server))["result"]["content"][0]["text"])["data"]["tree"]
                ref = reference(tree, role, label)
                if ref:
                    break
                time.sleep(0.05)
            self.assertTrue(ref)
            with self.watch(server.pid, fixture.pid, name) as watcher:
                send("desktop_focus" if name == "Browser" else "desktop_check", ref_id=ref)
                reply = json.loads(read_event(server))
                self.assertFalse(reply["result"]["isError"], reply)
                self.assertEqual(watcher.wait(timeout=6), 0, "Missing glow, cursor, or cleanup")
                assert watcher.stdout
                w, h = map(int, watcher.stdout.read().split())
                self.assertEqual(w, width)
                self.assertAlmostEqual(h, height, delta=5)
            if name == "Choices":
                self.assertEqual(read_event(fixture), "Subscribe 1 active=false")

    def watch(self, pid: int, fixture: int, name: str, glide: bool=False) -> subprocess.Popen[str]:
        preview = [str(Path(".build", name + ".png"))] if os.getenv("FERRO_TEST_PREVIEW") else []
        return subprocess.Popen([".build/indicator", str(pid), str(fixture), *preview], stdout=subprocess.PIPE, text=True,
                                env={**os.environ,"EXPECT_GLIDE":"1" if glide else "0","MINIMUM_GLOW": "1" if name in {"Profile","Mouse"} else "0"})

    def test_idle_session(self) -> None:
        with subprocess.Popen([BINARY,"--headed","mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as server:
            assert server.stdin
            with subprocess.Popen([".build/indicator",str(server.pid),"0"],stdout=subprocess.PIPE,text=True,
                                  env={**os.environ,"SESSION_GLOW":"1"}) as watcher:
                try:
                    time.sleep(.8)
                    for i in range(2):
                        server.stdin.write(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/list"})+"\n")
                        server.stdin.flush()
                        self.assertIn("result",json.loads(read_event(server)))
                        time.sleep(5.5 if i==0 else .6)
                    self.assertEqual(watcher.wait(timeout=4),0,"Screen rim missing during idle time")
                finally:
                    server.stdin.close()
            self.assertEqual(server.wait(timeout=7),0)

    def test_page_glow(self) -> None:
        self.check_action("Browser", "textfield", "Search catalog", 600, 380)

    def test_profile_page_glow(self) -> None:
        app = "FerroProfileBrowser"
        fixture = Fixture(build_fixture(app,"tests/fixtures/Browser.swift"),"--profile-title")
        self.addCleanup(fixture.close)
        read_event(fixture)
        prefix = [BINARY,"--session","profile-glow"]
        windows = json.loads(subprocess.check_output([*prefix,"list-windows","--app",app]))["data"]
        self.assertEqual(len(windows),1)
        self.assertEqual(windows[0]["title"],"Ferro local browser")
        for _ in range(30):
            snapshot = subprocess.run([*prefix,"snapshot","--app",app,"--window-id",windows[0]["id"]],
                                      capture_output=True,timeout=8)
            self.assertEqual(snapshot.returncode,0,snapshot.stdout[:300])
            ref = reference(json.loads(snapshot.stdout)["data"]["tree"],"button","Search")
            if ref:
                break
            time.sleep(.05)
        self.assertTrue(ref)
        field = reference(json.loads(snapshot.stdout)["data"]["tree"],"textfield","Search catalog")
        self.assertTrue(field)
        for args in (["focus",field],["set-value",field,"demo"],["scroll-to",ref]):
            with self.subTest(command=args[0]):
                result = subprocess.run([*prefix,"--headed",*args],timeout=10,capture_output=True)
                self.assertEqual(result.returncode,0,result.stdout[:240])
        self.check_visible_action(prefix,fixture,field,ref,"focus")
        for headed, expected in [(False,"POLICY_DENIED"),(True,"STALE_REF")]:
            proc_args = [*prefix,*(["--headed"] if headed else []),"highlight",ref]
            if headed:
                proc_args.append(ref.split(":")[0]+":e1999")
            failure = subprocess.run(proc_args,capture_output=True,timeout=8)
            self.assertEqual(failure.returncode,1)
            self.assertEqual(json.loads(failure.stdout)["error"]["code"],expected)
        for mode in ("cli","mcp","click"):
            self.check_visible_action(prefix,fixture,field,ref,mode)
        self.assertEqual(read_event(fixture),"fixture://catalog/results?q=demo active=false")

    def check_visible_action(self, prefix: list[Path | str], fixture: Fixture, field: str, ref: str, mode: str) -> None:
        args = {"cli":["highlight",field,ref],"mcp":["mcp"],"click":["click",ref],"focus":["focus",field]}[mode]
        payload = None
        if mode=="mcp":
            payload = (json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
                "name":"desktop_highlight","arguments":{"ref_ids":[field,ref]}}})+"\n").encode()
        with subprocess.Popen([*prefix,"--headed",*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
            with self.watch(proc.pid,fixture.pid,"Profile",mode in ("cli","mcp")) as watcher:
                raw,_ = proc.communicate(input=payload,timeout=12)
                self.assertEqual(proc.returncode,0,raw[:300])
                if mode in ("cli","mcp"):
                    data = json.loads(raw)
                    if mode=="mcp":
                        data = data["result"]["structuredContent"]
                    self.assertEqual(data["data"]["highlighted"],2)
                self.assertEqual(watcher.wait(timeout=8),0,"Browser page glow or cursor missing")
                assert watcher.stdout
                self.assertEqual([round(float(x)) for x in watcher.stdout.read().split()],[600,380])

    def test_window_glow(self) -> None:
        self.check_action("Choices", "checkbox", "Subscribe", 320, 272)

    @unittest.skipUnless(Path(".build/release/ferro").is_file() and Path("plugger.lock").is_file(), "Requires source compiler for isolated mouse provider")
    def test_mouse_glow(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory(dir=".build") as tmp:
            module = Path(tmp, "mouse.ll")
            binary = Path(tmp, "mouse")
            subprocess.run([".build/release/ferro", "build", "--plugger", "plugger.lock", "src",
                            "--emit-llvm", module, "-o", Path(tmp, "unused")], check=True)
            code = module.read_text()
            for symbol in ("CGEventPost", "CGEventGetLocation", "CGEventSourceButtonState"):
                self.assertTrue("@" + symbol + "(" in code, symbol)
                code = code.replace("@" + symbol + "(", "@fixture" + symbol + "(")
            module.write_text(code)
            flags: list[str] = json.loads(Path("plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            subprocess.run(["clang", "-target", "arm64-apple-macosx15.0.0", "-O2", module,
                            "tests/fixtures/Mouse.c", *flags, "-o", binary], check=True)
            self.assertNotIn("_CGEventPost", subprocess.check_output(["nm", "-u", binary], text=True))
            with subprocess.Popen([binary, "--headed", "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
                with self.watch(server.pid, 0, "Mouse") as watcher:
                    assert server.stdin
                    server.stdin.write(json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                        "params":{"name":"desktop_mouse_move","arguments":{"xy":"420,300"}}}) + "\n")
                    server.stdin.flush()
                    response = json.loads(read_event(server,timeout=10))
                    server.stdin.close()
                    self.assertEqual(watcher.wait(timeout=8), 0)
                    data = json.loads(response["result"]["content"][0]["text"])["data"]
                    self.assertEqual((data["x"], data["y"]), (420, 300))
                    self.assertEqual(data["disposition"]["delivery"], "delivered_verified")
            for interrupt in (False,True):
                with self.subTest(interrupt=interrupt):
                    env = {**os.environ,"TRACE_POINTER":"1"}
                    if interrupt:
                        env["INTERRUPT_POINTER"]="1"
                    run = subprocess.run([binary,"--headed","mouse-move","--xy=420,300"],capture_output=True,
                                         text=True,env=env,timeout=10)
                    moves = [float(row.split()[1]) for row in run.stderr.splitlines() if row.startswith("move ")]
                    answer = json.loads(run.stdout)
                    if interrupt:
                        self.assertEqual(len(moves),6)
                        self.assertEqual(run.returncode,1)
                        self.assertEqual(answer["error"]["disposition"]["retry"],"unsafe")
                    else:
                        self.assertGreater(len(moves),12)
                        self.assertAlmostEqual(moves[-1],420)
                        self.assertEqual(answer["data"]["details"]["delivered_events"],len(moves))
                        gaps = [right-left for left,right in zip([100.0]+moves,moves)]
                        self.assertGreaterEqual(min(gaps),0)
                        self.assertLess(max(gaps),40)
                        self.assertLess(max(gaps[0],gaps[-1]),max(gaps)/2)
            for xy in ("420,300", "5.5,5"):
                self.assertTrue(json.loads(subprocess.check_output([binary, "--headed", "mouse-move", "--xy="+xy]))["ok"])
            for xy in ("1,", "NaN,300", "1,2,3", "-999999,0"):
                proc = subprocess.run([binary, "--headed", "mouse-move", "--xy", xy], capture_output=True)
                self.assertEqual(json.loads(proc.stdout)["error"]["code"], "INVALID_ARGS")

    def test_mouse_requires_host_opt_in(self) -> None:
        proc = subprocess.run([BINARY, "mouse-move", "--xy", "420,300"], capture_output=True)
        self.assertEqual(json.loads(proc.stdout)["error"]["code"], "POLICY_DENIED")
        frame = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                 "params":{"name":"desktop_mouse_move","arguments":{"xy":"420,300"}}}
        reply = subprocess.check_output([BINARY, "mcp"], input=json.dumps(frame)+"\n", text=True)
        self.assertIn("POLICY_DENIED", reply)
