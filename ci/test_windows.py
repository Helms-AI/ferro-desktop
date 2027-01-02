"""Run on a disposable Windows x64 runner with a locally owned Tk fixture."""
import ctypes
import json
import os
from ctypes import wintypes
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import threading
import tkinter as tk
import unittest
from typing import TypedDict

class Rectangle(TypedDict):
    x: int
    y: int
    width: int
    height: int

class Node(TypedDict, total=False):
    ref_id: str
    role: str
    name: str
    states: list[str]
    bounds: Rectangle
    children: list["Node"]

class Window(TypedDict):
    id: str
    app_name: str
    process_instance: str
    title: str
    bounds: Rectangle
    pid: int
    visible: bool
    minimized: bool
    is_focused: bool

class App(TypedDict):
    pid: int
    name: str
    process_instance: str

class Inventory(TypedDict):
    apps: list[App]
    windows: list[Window]

class Windows(unittest.TestCase):
    binary = Path("plugin/runtime/ferro-desktop-windows-x86_64.exe").resolve()
    pin = Path(".build/pin/agent-desktop.exe").resolve()
    app = Path(sys.executable).name

    def cli(self, binary: Path, *args: str) -> str:
        proc = subprocess.run([binary,*args],capture_output=True,timeout=12)
        self.assertEqual(proc.returncode,0,(proc.stderr[:200],proc.stdout[:350]))
        return proc.stdout.decode("utf-8")

    def inventory(self, binary: Path) -> Inventory:
        def rows(cmd: str) -> str:
            return self.cli(binary,cmd,"--app",self.app)
        windows: list[Window] = json.loads(rows("list-windows"))["data"]
        apps: list[App] = json.loads(rows("list-apps"))["data"]["apps"]
        owned = [w for w in windows if w["pid"] == self.fixture.pid]
        self.assertEqual({w["title"] for w in owned},set(self.names))
        self.assertEqual(len(owned),2)
        process, = [a for a in apps if a["pid"] == self.fixture.pid]
        self.assertEqual(process["name"],self.app)
        for window in owned:
            self.assertRegex(window["id"],r"^w-[1-9][0-9]*$")
            self.assertTrue(window["visible"])
            self.assertFalse(window["minimized"])
            self.assertEqual(window["process_instance"],process["process_instance"])
            self.assertGreater(window["bounds"]["width"],100)
        return {"apps":[process],"windows":sorted(owned,key=lambda w:w["title"])}

    def pointer_position(self) -> tuple[int,int]:
        point = wintypes.POINT()
        self.assertTrue(self.user.GetCursorPos(ctypes.byref(point)))
        return point.x,point.y

    def setUp(self) -> None:
        self.names = ['Ferro "Catalog" café 🚀','Ferro Δεύτερο']
        extra = ["--styles"] if self._testMethodName in ("test_rich_text_styles","test_style_interruption") else []
        if self._testMethodName == "test_form_text_styles":
            extra = ["--plain-range"]
        self.fixture = subprocess.Popen([sys.executable,__file__,"--fixture",*self.names,*extra],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.addCleanup(self.fixture.wait,timeout=5)
        self.addCleanup(self.fixture.terminate)
        assert self.fixture.stdout
        self.assertEqual(self.fixture.stdout.readline().strip(),b"ready")
        self.user = ctypes.WinDLL("user32")
        self.user.GetForegroundWindow.restype = ctypes.c_void_p
        self.foreground = self.user.GetForegroundWindow()
        self.pointer = self.pointer_position()

    def tearDown(self) -> None:
        self.assertEqual(self.pointer,self.pointer_position())
        self.assertEqual(self.foreground,self.user.GetForegroundWindow())

    def style_reference(self, *flags: str) -> str:
        binary = Path(".build/styles-pin/target/debug/agent-desktop.exe").resolve(strict=True)
        with tempfile.TemporaryDirectory(dir=".build") as directory:
            env = {**os.environ,"AGENT_DESKTOP_HOME":str(Path(directory).resolve()/"state"),"DO_NOT_TRACK":"1"}
            scope = ["--app",self.app,"--window-id",self.target()]
            found = subprocess.run([binary,"find",*scope,"--native-id","105","--first"],
                                   env=env,timeout=12,capture_output=True)
            self.assertNotIn(b"secret-fixture",found.stdout)
            self.assertEqual(found.returncode,0,(found.stdout[:500],found.stderr[:200]))
            field = json.loads(found.stdout)["data"]["match"]["ref_id"]
            result = subprocess.run([binary,"get",field,"--property","text-styles",*flags],
                                    env=env,capture_output=True,timeout=12)
            self.assertNotIn(b"secret-fixture",result.stdout)
            return result.stdout.decode("utf-8")

    def test_classic_text_styles(self) -> None:
        expected = json.loads(self.style_reference())
        print("Classic edit reference",expected.get("error",{}).get("code","supported"),flush=True)
        scope = ["--app",self.app,"--window-id",self.target()]
        ref = json.loads(self.cli(self.binary,"find",*scope,"--native-id","105","--first"))["data"]["match"]["ref_id"]
        reply = subprocess.run([self.binary,"get",ref,"--property","text-styles"],capture_output=True,timeout=12)
        actual = json.loads(reply.stdout)
        self.assertTrue(expected["ok"],expected)
        self.assertTrue(actual["ok"],actual)
        self.assertEqual(actual["data"]["value"],expected["data"]["value"])
        self.assertEqual(actual["data"]["value"]["runs"][0]["text"],"Initial")
        part = json.loads(self.cli(self.binary,"get",ref,"--property=text-styles","--offset=1","--limit=3"))
        wanted = json.loads(self.style_reference("--offset=1","--limit=3"))
        self.assertEqual(part["data"]["value"],wanted["data"]["value"])

    def test_style_interruption(self) -> None:
        probe = Path(".build/interrupted-styles.exe").resolve(strict=True)
        scope = ["--app",self.app,"--window-id",self.target()]
        found = json.loads(self.cli(probe,"find",*scope,"--native-id","105","--first"))
        token = found["data"]["match"]["ref_id"]
        args = ["get",token,"--property","text-styles","--limit","10"]
        for mode in ("early","late","unavailable"):
            with self.subTest(mode=mode):
                response = subprocess.run([probe,*args],capture_output=True,timeout=12,
                                          env={**os.environ,"FIXTURE_STYLE_ERROR":mode})
                result = json.loads(response.stdout)
                if mode == "late":
                    self.assertEqual(response.returncode,0,result)
                    page = result["data"]["value"]
                    self.assertTrue(page["truncated"])
                    self.assertEqual([(run["start"],run["end"],run["text"]) for run in page["runs"]],
                                     [(0,6,"Alpha ")])
                else:
                    self.assertEqual(response.returncode,1,result)
                    self.assertEqual(result["error"]["code"],"TIMEOUT" if mode=="early" else "STALE_REF")
                    self.assertNotIn(b"Alpha",response.stdout)
                recovered = json.loads(self.cli(probe,*args))["data"]["value"]
                self.assertEqual([run["text"] for run in recovered["runs"]],["Alpha ","Beta"])

    def test_rich_text_styles(self) -> None:
        args = ["find","--app",self.app,"--window-id",self.target(),"--native-id","105","--first"]
        field = json.loads(self.cli(self.binary,*args))["data"]["match"]["ref_id"]
        page = json.loads(self.cli(self.binary,"get",field,"--property=text-styles","--limit=10"))["data"]["value"]
        self.assertEqual([(run["start"],run["end"],run["text"]) for run in page["runs"]],
                         [(0,6,"Alpha "),(6,10,"Beta")])
        styled = page["runs"][1]
        self.assertTrue(styled["bold"])
        self.assertTrue(styled["italic"])
        self.assertEqual(styled["color_hex"],"#1234AB")
        self.assertEqual(styled["font_size_pt"],14)
        self.assertEqual(self.native_text(),"Alpha Beta")
        reference = json.loads(self.style_reference("--limit=10"))
        self.assertTrue(reference["ok"],reference)
        self.assertEqual(page,reference["data"]["value"])

    def test_form_text_styles(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        def ref(control: str) -> str:
            result = json.loads(self.cli(self.binary,"find",*scope,"--native-id",control,"--first"))
            token: str = result["data"]["match"]["ref_id"]
            self.assertTrue(token)
            return token
        field = ref("105")
        args = ["get",field,"--property","text-styles"]
        page = json.loads(self.cli(self.binary,*args))["data"]["value"]
        self.assertEqual(page["total_chars"],7)
        self.assertFalse(page["truncated"])
        self.assertEqual(page,json.loads(self.style_reference())["data"]["value"])
        with subprocess.Popen([self.binary,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
            assert proc.stdin and proc.stdout
            try:
                find = {"name":"desktop_find","arguments":{"app":self.app,"window_id":scope[-1],"native_id":"105","first":True}}
                proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":find}).encode()+b"\n")
                proc.stdin.flush()
                current = json.loads(proc.stdout.readline())["result"]["structuredContent"]["data"]["match"]["ref_id"]
                get = {"name":"desktop_get","arguments":{"ref_id":current,"property":"text-styles"}}
                proc.stdin.write(json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/call","params":get}).encode()+b"\n")
                proc.stdin.flush()
                style = json.loads(proc.stdout.readline())["result"]["structuredContent"]
                self.assertTrue(style["ok"],style)
                self.assertEqual(style["data"]["value"]["runs"][0]["text"],"Initial")
                self.assertEqual(style["data"]["value"],page)
            finally:
                proc.stdin.close()
                proc.wait(timeout=8)
        self.assertEqual([(r["start"],r["end"],r["text"]) for r in page["runs"]],[(0,7,"Initial")])
        part = json.loads(self.cli(self.binary,*args,"--offset=1","--limit","3"))["data"]["value"]
        self.assertTrue(part["truncated"])
        self.assertEqual([(r["start"],r["end"],r["text"]) for r in part["runs"]],[(1,4,"nit")])
        self.assertEqual(json.loads(self.cli(self.binary,*args,"--offset","7"))["data"]["value"],
                         {"runs":[],"total_chars":7,"truncated":False})
        for flags,code in [(("--limit=0",),"INVALID_ARGS"),(("--limit","16385"),"INVALID_ARGS"),
                           (("--timeout-ms=0",),"TIMEOUT"),(("--timeout-ms=86400001",),"INVALID_ARGS")]:
            failure = subprocess.run([self.binary,*args,*flags],capture_output=True,timeout=10)
            self.assertNotEqual(failure.returncode,0)
            self.assertEqual(json.loads(failure.stdout)["error"]["code"],code)
        unsupported = subprocess.run([self.binary,"get",ref("100"),"--property=text-styles"],
                                     capture_output=True,timeout=10)
        self.assertEqual(json.loads(unsupported.stdout)["error"]["code"],"ACTION_NOT_SUPPORTED")
        self.assertEqual(self.native_text(),"Initial")

    def test_form_wait_element(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary in (self.binary,self.pin):
            with self.subTest(driver=Path(binary).name):
                def run(*args: str) -> str:
                    result = subprocess.run([binary,*args],capture_output=True,timeout=10)
                    self.assertEqual(result.returncode,0,result.stdout[:300])
                    return result.stdout.decode()
                ref = json.loads(run("find",*scope,"--native-id","105","--first"))["data"]["match"]["ref_id"]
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
                # The pin replaces last_observed with a retryable native error
                # if the last read intersects its deadline. A second read-only
                # comparison still has to provide the complete value evidence.
                for ms in ("550","1250"):
                    timeout = subprocess.run([binary,"wait","--element",ref,"--predicate","value","--value","secret 🌳","--timeout",ms],capture_output=True,timeout=10)
                    self.assertEqual(timeout.returncode,1)
                    self.assertNotIn(b"secret",timeout.stdout)
                    self.assertNotIn(b"Initial",timeout.stdout)
                    error = json.loads(timeout.stdout)["error"]
                    self.assertEqual(error["code"],"TIMEOUT")
                    details = error["details"]
                    self.assertEqual((details["predicate"],details["timeout_ms"]),("value",int(ms)))
                    observed = details["last_observed"]
                    if binary==self.pin and ms=="550" and isinstance(observed,dict) and "error" in observed:
                        self.assertIn(observed["error"],("TIMEOUT","ELEMENT_NOT_FOUND","APP_UNRESPONSIVE"))
                        self.assertIsInstance(observed["message"],str)
                        print("Pinned value wait ended on a retryable read",observed["error"],flush=True)
                        continue
                    self.assertEqual(observed,{"matched":False,"value_present":True,"value_chars":7,"expected_chars":8})
                    break
                self.assertEqual(json.loads(run("get","--property=value",ref))["data"]["value"],"Initial")
                self.assertTrue(json.loads(run("is","--property","enabled",ref))["data"]["result"])
                self.assertEqual(json.loads(run("get",ref,"--property","value"))["data"]["value"],"Initial")
                if binary == self.binary:
                    destination = subprocess.run([binary,"get",ref,"--property","url"],
                                                 capture_output=True,timeout=10)
                    self.assertNotEqual(destination.returncode,0)
                    self.assertEqual(json.loads(destination.stdout)["error"]["code"],"PLATFORM_NOT_SUPPORTED")

    def check_window_event(self,binary: Path,rename: bool=False) -> None:
        windows = self.inventory(binary)["windows"]
        target = next(row for row in windows if row["title"]==self.names[1])
        scope = [binary,"wait","--app",self.app,"--window-id",target["id"],"--window",target["title"]]
        baseline = subprocess.run([*scope,"--event","window-opened","--timeout","550"],capture_output=True,timeout=8)
        self.assertEqual(baseline.returncode,1,baseline.stdout[:300])
        error = json.loads(baseline.stdout)["error"]
        self.assertEqual(error["code"],"TIMEOUT")
        self.assertEqual(error["details"]["baseline_counts"]["windows"],2)
        with subprocess.Popen([*scope,"--event","window-closed","--timeout","4500"],stdout=subprocess.PIPE) as pending:
            time.sleep(.65)
            self.assertIsNone(pending.poll())
            assert self.fixture.stdin and self.fixture.stdout
            if rename:
                self.fixture.stdin.write(b"rename-window\n")
                self.fixture.stdin.flush()
                self.assertEqual(self.fixture.stdout.readline().strip(),b"renamed-window")
                time.sleep(.45)
                self.assertIsNone(pending.poll())
            self.fixture.stdin.write(b"close\n")
            self.fixture.stdin.flush()
            self.assertEqual(self.fixture.stdout.readline().strip(),b"closed")
            self.foreground = self.user.GetForegroundWindow()
            raw,_ = pending.communicate(timeout=7)
            self.assertEqual(pending.returncode,0,raw[:400])
            data = json.loads(raw)["data"]
            self.assertTrue(data["found"])
            self.assertNotIn("target_unresolved",data)
            event = data["event"]
            self.assertEqual((event["kind"],event["pid"],event["title"],event["window_id"]),("window_closed",self.fixture.pid,target["title"],target["id"]))

    def test_event_hidden_process(self) -> None:
        assert self.fixture.stdin and self.fixture.stdout
        def toggle_windows(command: bytes) -> None:
            assert self.fixture.stdin and self.fixture.stdout
            self.fixture.stdin.write(command+b"\n")
            self.fixture.stdin.flush()
            self.assertEqual(self.fixture.stdout.readline().strip(),command)
            self.foreground = self.user.GetForegroundWindow()
        def watch(event: str,*options: str) -> subprocess.Popen[bytes]:
            proc = subprocess.Popen([self.binary,"wait","--app",self.app,"--event",event,"--timeout","6000",*options],stdout=subprocess.PIPE)
            self.addCleanup(proc.communicate,timeout=8)
            self.addCleanup(proc.terminate)
            time.sleep(.6)
            self.assertIsNone(proc.poll(),event)
            return proc
        terminated = watch("app-terminated")
        toggle_windows(b"hide")
        time.sleep(.55)
        self.assertIsNone(terminated.poll(),"withdrawing both windows must not imply process exit")
        opened = watch("window-opened","--window",self.names[0])
        toggle_windows(b"show")
        raw,_ = opened.communicate(timeout=8)
        self.assertEqual(opened.returncode,0,raw[:400])
        data = json.loads(raw)["data"]["event"]
        self.assertEqual((data["kind"],data["pid"],data["title"]),("window_opened",self.fixture.pid,self.names[0]))
        self.assertIsNone(terminated.poll())
        self.fixture.terminate()
        self.fixture.wait(timeout=5)
        # Destroying the active fixture can leave no foreground HWND
        # until Windows selects its successor. Keep the teardown check.
        deadline = time.monotonic()+1
        self.foreground = self.user.GetForegroundWindow()
        while self.foreground is None and time.monotonic()<deadline:
            time.sleep(.01)
            self.foreground = self.user.GetForegroundWindow()
        raw,_ = terminated.communicate(timeout=8)
        self.assertEqual(terminated.returncode,0,raw[:400])
        event = json.loads(raw)["data"]["event"]
        self.assertEqual((event["kind"],event["pid"]),("app_terminated",self.fixture.pid))

    def test_window_event_rename(self) -> None:
        self.check_window_event(self.binary,rename=True)

    def test_window_event_rename_pin(self) -> None:
        self.check_window_event(self.pin,rename=True)

    def test_window_event(self) -> None:
        self.check_window_event(self.binary)

    def test_window_event_pin(self) -> None:
        self.check_window_event(self.pin)

    def verify_inventory(self,kind: str,opened: bool) -> None:
        binary,app,owner = self.binary,self.app,self.fixture.pid
        pin = self.pin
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
        app,fixture = self.app,self.fixture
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
                cmd = kind if transition=="appeared" else "dismiss"
                fixture.stdin.write((cmd+"\n").encode())
                fixture.stdin.flush()
                raw,_ = pending.communicate(timeout=7)
                self.assertEqual(pending.returncode,0,raw[:400])
                data = json.loads(raw)["data"]
                self.assertNotIn("target_unresolved",data)
                event = data["event"]
                self.assertEqual((event["kind"],event["surface"],event["pid"]),("surface_"+transition,kind,fixture.pid))
                state("--menu" if kind=="menu" and transition=="appeared" else "--menu-closed")
                if binary == self.binary:
                    self.verify_inventory(kind,transition=="appeared")
        self.foreground = self.user.GetForegroundWindow()

    def test_surface_menu(self) -> None:
        self.check_surface(self.binary,"menu")

    def test_surface_sheet(self) -> None:
        self.check_surface(self.binary,"sheet")

    def test_surface_sheet_pin(self) -> None:
        self.check_surface(self.pin,"sheet")

    def test_wait(self) -> None:
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"close\n")
        self.fixture.stdin.flush()
        self.assertEqual(self.fixture.stdout.readline().strip(),b"closed")
        self.foreground = self.user.GetForegroundWindow()
        binary,app,title,label = self.binary,self.app,self.names[0],"Save order"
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

    @unittest.skipUnless(os.environ.get("GITHUB_ACTIONS")=="true" and
                         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted",
                         "The Cua reference runs only on disposable hosted Windows")
    def test_cua_desktop_metadata(self) -> None:
        pin = Path(".build/cua-0.87.0/cua-driver.exe").resolve()
        frames = [json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}}),
            json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"})]
        modes = ("display","pointer")
        for index,mode in enumerate(modes,start=2):
            frames.append(json.dumps({"jsonrpc":"2.0","id":index,"method":"tools/call",
                                     "params":{"name":"get_desktop_state","arguments":{"metadata_only":mode}}}))
        payload = ("\n".join(frames)+"\n").encode()
        reference: list[str] = []
        summaries: list[str] = []
        for command in ([pin,"mcp","--direct","--legacy-mcp"],[self.binary,"mcp"]):
            output = subprocess.check_output(command,input=payload,timeout=20)
            replies = [json.loads(line) for line in output.splitlines()]
            for index,mode in enumerate(modes,start=2):
                reply = next(msg for msg in replies if msg.get("id")==index)
                self.assertIn("result",reply,command[0].name)
                data = reply["result"]["structuredContent"]
                if mode=="display":
                    self.assertGreater(data["width"],0)
                    self.assertGreater(data["height"],0)
                    self.assertGreater(data["scale_factor"],0)
                else:
                    self.assertEqual((data["x"],data["y"]),self.pointer)
                if command[0]==pin:
                    reference.append(json.dumps(data,sort_keys=True))
                    summaries.append(reply["result"]["content"][0]["text"])
                else:
                    self.assertEqual(data,json.loads(reference[index-2]))
                    self.assertEqual(reply["result"]["content"],[{"type":"text","text":summaries[index-2]}])
        for mode,expected,summary in zip(modes,reference,summaries,strict=True):
            for prefix in (["call","get_desktop_state"],["get_desktop_state"]):
                actual = json.loads(self.cli(self.binary,*prefix,json.dumps({"metadata_only":mode})))
                self.assertEqual(actual,json.loads(expected))
                self.assertEqual(self.cli(self.binary,*prefix,"--text",json.dumps({"metadata_only":mode})).strip(),summary)
        for raw in ('{}','{"metadata_only":false}','{"metadata_only":"display","include_screenshot":true}'):
            self.assertEqual(subprocess.run([self.binary,"call","get_desktop_state",raw],
                                            capture_output=True,timeout=8).returncode,2)

    @unittest.skipUnless(os.environ.get("GITHUB_ACTIONS")=="true" and
                         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted",
                         "The Cua reference runs only on disposable hosted Windows")
    def test_window_focus(self) -> None:
        first,second = self.inventory(self.pin)["windows"]
        for window in (first,second):
            args = ["focus-window","--app",self.app,"--window-id",window["id"]]
            expected = json.loads(self.cli(self.pin,*args))
            self.foreground = int(window["id"][2:])
            self.assertEqual(self.user.GetForegroundWindow(),self.foreground)
            self.assertEqual(expected["data"]["focused"]["id"],window["id"])
            self.assertEqual(json.loads(self.cli(self.binary,*args)),expected)
        for window in (first,second):
            frame = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_focus_window",
                     "arguments":{"app":self.app,"title":window["title"]}}}
            reply = subprocess.check_output([self.binary,"mcp"],input=json.dumps(frame)+"\n",encoding="utf-8",timeout=10)
            result = json.loads(reply)["result"]["structuredContent"]
            self.assertTrue(result["ok"],result)
            self.foreground = int(window["id"][2:])
            self.assertEqual(self.user.GetForegroundWindow(),self.foreground)
            self.assertEqual(result["data"]["focused"]["title"],window["title"])
            self.assertEqual(result["data"]["focused"]["id"],window["id"])
            self.assertTrue(result["data"]["focused"]["is_focused"])
        bad = subprocess.run([self.binary,"focus-window","--app",self.app,"--title","missing-98"],
                             capture_output=True,timeout=10)
        self.assertEqual(json.loads(bad.stdout)["error"]["code"],"WINDOW_NOT_FOUND")

    @unittest.skipUnless(os.environ.get("GITHUB_ACTIONS")=="true" and
                         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted",
                         "Foreground comparison requires disposable Windows")
    def test_bring_to_front(self) -> None:
        pin = Path(".build/cua-0.87.0/cua-driver.exe").resolve()
        pid = self.fixture.pid
        first,second = [int(w["id"][2:]) for w in self.inventory(self.pin)["windows"]]
        if self.foreground == first:
            first,second = second,first
        for binary,flags,target in ((pin,["--direct","--legacy-mcp"],first),
                                    (self.binary,["--legacy-mcp"],second),
                                    (self.binary,["--text-only"],first),
                                    (self.binary,[],first)):
            previous = self.user.GetForegroundWindow()
            init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{
                    "protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}}
            call = {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
                    "name":"bring_to_front","arguments":{"pid":pid,"window_id":target}}}
            steps = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
            rows = subprocess.check_output([binary,"mcp",*flags],input=("\n".join(steps)+"\n").encode(),timeout=20)
            reply = next(json.loads(line) for line in rows.splitlines() if json.loads(line).get("id")==2)
            print("Window activation",binary.name,json.dumps(reply)[:850],flush=True)
            self.assertEqual(self.user.GetForegroundWindow(),target)
            self.foreground = target
            self.assertIn("result",reply)
            self.assertFalse(reply["result"].get("isError",False))
            if binary == self.binary:
                data = reply["result"]["structuredContent"]
                self.assertEqual(data,{"activated":True,"pid":pid,"window_id":target,"front_window_id":target,
                                 "previous_window_id":previous,"status":"activated","request_accepted":True,
                                 "path":"set_foreground_window","unminimized":False,
                                 "exact_window_effect":{"verified":True}})
        for bad in ({"pid":pid+1,"window_id":second},{"pid":pid,"window_id":second+(1<<32)}):
            result = subprocess.run([self.binary,"call","bring_to_front",json.dumps(bad)],capture_output=True,timeout=8)
            self.assertEqual(result.returncode,1)
            self.assertEqual(self.user.GetForegroundWindow(),first)
        self.user.ShowWindow(wintypes.HWND(second),6)
        self.assertTrue(self.user.IsIconic(wintypes.HWND(second)))
        data = json.loads(self.cli(self.binary,"call","bring_to_front",json.dumps({"pid":pid,"window_id":second})))
        self.assertTrue(data["unminimized"])
        self.assertEqual(self.user.GetForegroundWindow(),second)
        self.foreground = second
        self.assertFalse(self.user.IsIconic(wintypes.HWND(second)))
        again = json.loads(self.cli(self.binary,"call","bring_to_front",json.dumps({"pid":pid})))
        self.assertEqual(again["window_id"],second)
        self.assertEqual(self.user.GetForegroundWindow(),second)

    def test_window_frame(self) -> None:
        pin = Path(".build/cua-0.87.0/cua-driver.exe").resolve()
        pid = self.fixture.pid

        def current() -> dict[str,tuple[int,Rectangle]]:
            params = json.dumps({"pid":pid,"on_screen_only":True})
            rows = json.loads(self.cli(self.binary,"call","list_windows",params))["windows"]
            return {r["title"]:(r["window_id"],r["bounds"]) for r in rows if r["pid"]==pid}

        original = current()
        target, frame = original[self.names[0]]
        requested: Rectangle = {"x":frame["x"]+7,"y":frame["y"]+8,
                                "width":frame["width"]+13,"height":frame["height"]+16}
        expected = {**original,self.names[0]:(target,requested)}

        def place(binary: Path, bounds: Rectangle) -> str:
            args = {"pid":pid,"window_id":target,**bounds}
            init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{
                    "protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}}
            call = {"jsonrpc":"2.0","id":2,"method":"tools/call",
                    "params":{"name":"set_window_frame","arguments":args}}
            steps = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
            flags = ["--direct","--legacy-mcp"] if binary==pin else []
            rows = subprocess.check_output([binary,"mcp",*flags],input=("\n".join(steps)+"\n").encode(),timeout=20)
            reply = next(json.loads(line) for line in rows.splitlines() if json.loads(line).get("id")==2)
            self.assertIn("result",reply,reply)
            payload = reply["result"]["structuredContent"]
            self.assertEqual(payload["effect"],"confirmed",payload)
            return json.dumps(payload,sort_keys=True)

        reference = place(pin,requested)
        self.assertEqual(current(),expected)
        place(pin,frame)
        self.assertEqual(current(),original)
        print("Pinned window frame",reference,flush=True)
        self.assertEqual(place(self.binary,requested),reference)
        self.assertEqual(current(),expected)
        args = {"pid":pid,"window_id":target,**frame}
        result = json.loads(self.cli(self.binary,"call","set_window_frame",json.dumps(args)))
        self.assertEqual(result["effect"],"confirmed")
        for bad in ({**args,"pid":pid+1},{**args,"height":0},{**args,"window_id":0},{**args,"unexpected":1}):
            refused = subprocess.run([self.binary,"call","set_window_frame",json.dumps(bad)],capture_output=True,timeout=8)
            self.assertNotEqual(refused.returncode,0)
        self.assertEqual(current(),original)

    @unittest.skipUnless(os.environ.get("GITHUB_ACTIONS")=="true" and
                         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted",
                         "The Cua reference runs only on disposable hosted Windows")
    def test_cua_sessions(self) -> None:
        pin = Path(".build/cua-0.87.0/cua-driver.exe").resolve()
        def probe(binary: Path, flags: list[str]) -> str:
            with subprocess.Popen([binary,"mcp",*flags],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                  encoding="utf-8") as client:
                timer = threading.Timer(30,client.kill)
                timer.start()
                def exchange(index: int, method: str, params: str) -> str:
                    assert client.stdin and client.stdout
                    frame = {"jsonrpc":"2.0","id":index,"method":method,"params":json.loads(params)}
                    client.stdin.write(json.dumps(frame)+"\n")
                    client.stdin.flush()
                    for line in client.stdout:
                        row = json.loads(line)
                        if row.get("id")==index:
                            self.assertIn("result",row,(binary.name,method,row))
                            return json.dumps(row["result"])
                    raise AssertionError((binary.name,flags,method,index,"unexpected EOF"))
                def call(index: int, name: str, **args: str|int) -> str:
                    result = exchange(index,"tools/call",json.dumps({"name":name,"arguments":args}))
                    return json.dumps(json.loads(result)["structuredContent"])
                try:
                    exchange(1,"initialize",'{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}')
                    assert client.stdin
                    client.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
                    tools = json.loads(exchange(2,"tools/list","{}"))["tools"]
                    if binary != pin:
                        self.assertEqual({t["name"] for t in tools},{"list_windows","get_desktop_state","clipboard_read",
                            "set_window_frame","bring_to_front","start_session","end_session","get_session","list_sessions"})
                        self.assertEqual({t["name"] for t in tools if "session" not in t["inputSchema"]["properties"]},{"list_sessions"})
                    self.assertEqual(json.loads(call(3,"list_sessions"))["sessions"],[])
                    windows = json.loads(call(4,"list_windows",session="review",pid=self.fixture.pid))["windows"]
                    self.assertEqual({row["pid"] for row in windows},{self.fixture.pid})
                    self.assertEqual(json.loads(call(5,"get_session",session="review"))["state"],"active")
                    self.assertTrue(json.loads(call(6,"start_session",session="other"))["active"])
                    self.assertEqual(json.loads(call(7,"list_sessions",limit=1))["next_cursor"],"o:1")
                    self.assertFalse(json.loads(call(8,"end_session",session="review"))["active"])
                    lookup = json.loads(call(9,"get_session",session="review"))
                    # v0.87 refused lookup before dispatch. The pinned lifecycle
                    # handler returns session_not_started for a closed session.
                    if binary == pin:
                        self.assertEqual(lookup["refusal"]["code"],"session_ended")
                    else:
                        self.assertEqual(lookup["code"],"session_not_started")
                    ended = json.loads(call(10,"list_windows",session="review"))["refusal"]["code"]
                    self.assertEqual(ended,"session_ended")
                    self.assertTrue(json.loads(call(11,"start_session",session="review"))["revived"])
                    self.assertFalse(json.loads(call(12,"end_session",session="other"))["active"])
                    return str(ended)
                finally:
                    try:
                        client.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        client.kill()
                        client.communicate()
                        raise
                    finally:
                        timer.cancel()
        reference = probe(pin,["--direct","--legacy-mcp"])
        for profile in ("--legacy-mcp","--text-only"):
            self.assertEqual(probe(self.binary,[profile]),reference)

    def test_cua_untitled_shell_classes(self) -> None:
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"shell-classes\n")
        self.fixture.stdin.flush()
        control, *shells = json.loads(self.fixture.stdout.readline())
        self.assertEqual(len(set([control,*shells])),4)
        self.assertTrue(all([control,*shells]))
        self.assertEqual(self.foreground,self.user.GetForegroundWindow(),"shell fixture setup changed focus")
        pid = self.fixture.pid
        rows = json.loads(self.cli(self.binary,"call","list_windows",json.dumps({"pid":pid})))["windows"]
        listed = {row["window_id"]:row for row in rows if row["pid"] == pid}
        self.assertIn(control,listed)
        self.assertEqual(listed[control]["title"],"")
        for handle in [control,*shells]:
            owner = wintypes.DWORD()
            self.user.GetWindowThreadProcessId(wintypes.HWND(handle),ctypes.byref(owner))
            self.assertEqual(owner.value,pid)
            self.assertTrue(self.user.IsWindowVisible(wintypes.HWND(handle)))
            args = {"pid":pid,"window_id":handle,**listed[control]["bounds"]}
            result = subprocess.run([self.binary,"call","set_window_frame",json.dumps(args)],
                                    capture_output=True,timeout=8)
            if handle == control:
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(json.loads(result.stdout)["effect"],"confirmed")
            else:
                self.assertNotIn(handle,listed)
                self.assertNotEqual(result.returncode,0)
                self.assertIn(b"window_not_found",result.stderr+result.stdout)

    def test_cua_untitled_frame(self) -> None:
        assert self.fixture.stdin and self.fixture.stdout
        pid = self.fixture.pid
        rows = json.loads(self.cli(self.binary,"call","list_windows",json.dumps({"pid":pid})))["windows"]
        row = next(r for r in rows if r["title"] == self.names[1])
        args = {"pid":pid,"window_id":row["window_id"],**row["bounds"]}
        for action in (b"blank",b"spaces",b"unicode",b"owned"):
            self.fixture.stdin.write(action+b"\n")
            self.fixture.stdin.flush()
            handle, tool = json.loads(self.fixture.stdout.readline())
            self.assertEqual(handle,row["window_id"])
            for target in (handle,tool):
                result = subprocess.run([self.binary,"call","set_window_frame",json.dumps({**args,"window_id":target})],
                                        capture_output=True,timeout=8)
                if action == b"owned" or target == tool:
                    self.assertNotEqual(result.returncode,0)
                else:
                    self.assertEqual(result.returncode,0,result.stdout)
                    self.assertEqual(json.loads(result.stdout)["effect"],"confirmed")

    def test_cua_untitled_windows(self) -> None:
        assert self.fixture.stdin and self.fixture.stdout
        pid = self.fixture.pid
        for action in (b"blank", b"spaces", b"unicode", b"owned", b"minimized", b"hidden"):
            self.fixture.stdin.write(action+b"\n")
            self.fixture.stdin.flush()
            handle, tool = json.loads(self.fixture.stdout.readline())
            for args in ({"pid":pid},{"pid":pid,"on_screen_only":True},{},{"app":"python"}):
                rows = json.loads(self.cli(self.binary,"call","list_windows",json.dumps(args)))["windows"]
                own = {row["window_id"]:row for row in rows if row["pid"] == pid}
                self.assertNotIn(tool,own)
                if "pid" in args and action in (b"blank",b"spaces",b"unicode"):
                    self.assertIn(handle,own,action)
                    self.assertEqual(own[handle]["title"],"")
                    self.assertTrue(own[handle]["is_on_screen"])
                else:
                    self.assertNotIn(handle,own,action)
                self.assertIn(self.names[0],[row["title"] for row in own.values()])

    def test_cua_window_inventory(self) -> None:
        pin = Path(".build/cua-0.87.0/cua-driver.exe").resolve()
        frames = [json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}}),
            json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"})]
        queries = [{"pid":self.fixture.pid},{"pid":self.fixture.pid,"on_screen_only":True},{"pid":4294967295}]
        for index,args in enumerate(queries,start=2):
            frames.append(json.dumps({"jsonrpc":"2.0","id":index,"method":"tools/call",
                                     "params":{"name":"list_windows","arguments":args}}))
        payload = ("\n".join(frames)+"\n").encode()
        reference: list[str] = []
        for command in ([pin,"mcp","--direct","--legacy-mcp"],[self.binary,"mcp"]):
            output = subprocess.check_output(command,input=payload,timeout=20)
            replies = [json.loads(line) for line in output.splitlines()]
            for index in range(2,5):
                reply = next(msg for msg in replies if msg.get("id")==index)
                self.assertIn("result",reply,command[0].name)
                data = reply["result"]["structuredContent"]
                rows = data["windows"]
                self.assertTrue(all(row["pid"]==self.fixture.pid for row in rows))
                self.assertEqual({row["title"] for row in rows},set(self.names+["Tool fixture"]) if index<4 else set())
                if command[0]==pin:
                    reference.append(json.dumps(data,sort_keys=True))
                else:
                    self.assertEqual(json.dumps(data,sort_keys=True),reference[index-2])
        for index,args in enumerate(queries):
            for prefix in (["call","list_windows"],["list_windows"]):
                actual = json.loads(self.cli(self.binary,*prefix,json.dumps(args)))
                self.assertTrue(all(row["pid"]==self.fixture.pid for row in actual["windows"]))
                self.assertEqual(actual,json.loads(reference[index]))
        for raw in ('{"pid":0}','{"pid":4294967296}','{"pid":1,"pid":2}','{"on_screen_only":1}'):
            self.assertEqual(subprocess.run([self.binary,"call","list_windows",raw],
                                            capture_output=True,timeout=8).returncode,2)

    def test_window_deadlines(self) -> None:
        self.compare_deadlines("list-windows")

    def test_app_deadlines(self) -> None:
        self.compare_deadlines("list-apps")

    def compare_deadlines(self, command: str) -> None:
        for timeout,code in ((5000,""),(0,"TIMEOUT"),(86400001,"INVALID_ARGS")):
            expected: list[Window] = []
            expected_apps: list[App] = []
            for binary in (self.pin,self.binary):
                result = subprocess.run([binary,command,"--app",self.app,"--timeout-ms",str(timeout)],
                                        encoding="utf-8",capture_output=True,timeout=10)
                self.assertEqual(result.returncode,1 if code else 0,(binary.name,timeout))
                payload = json.loads(result.stdout)
                if code:
                    self.assertEqual(payload["error"]["code"],code)
                    self.assertEqual(payload["error"]["details"]["timeout_ms"],timeout)
                elif command == "list-apps":
                    apps: list[App] = [app for app in payload["data"]["apps"] if app["pid"]==self.fixture.pid]
                    self.assertEqual(len(apps),1)
                    self.assertEqual(apps[0]["name"],self.app)
                    if binary==self.pin:
                        expected_apps = apps
                    else:
                        self.assertEqual(apps,expected_apps)
                else:
                    owned: list[Window] = [row for row in payload["data"] if row["pid"]==self.fixture.pid]
                    self.assertEqual({row["title"] for row in owned},set(self.names))
                    if binary==self.pin:
                        expected = owned
                    else:
                        self.assertEqual(owned,expected)
        frame = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                 "params":{"name":"desktop_"+command.replace("-","_"),"arguments":{"app":self.app,"timeout_ms":0}}}
        reply = json.loads(subprocess.check_output([self.binary,"mcp"],encoding="utf-8",input=json.dumps(frame)+"\n",timeout=8))
        self.assertEqual(reply["result"]["structuredContent"]["error"]["code"],"TIMEOUT")

    def test_inventory(self) -> None:
        expected = self.inventory(self.pin)
        self.assertEqual(self.inventory(self.binary), expected)
        alias = Path(self.app).stem.upper()
        for binary in (self.pin,self.binary):
            rows: list[Window] = json.loads(self.cli(binary,"list-windows","--app",alias))["data"]
            selected = [w for w in rows if w["pid"] == self.fixture.pid]
            self.assertEqual(sorted(selected,key=lambda w:w["title"]),expected["windows"])
        self.assertEqual(json.loads(self.cli(self.binary,"list-windows","--app","NoSuchFerroWindow.exe"))["data"],[])
        self.assertEqual(subprocess.run([self.binary,"list-apps","--unknown"],timeout=8).returncode,2)

    def target(self) -> str:
        windows = self.inventory(self.pin)["windows"]
        return next(w["id"] for w in windows if w["title"]==self.names[0])

    def check_tree(self, raw: str, target: str, *, pinned: bool = False) -> Rectangle:
        self.assertNotIn("secret-fixture",raw)
        self.assertNotIn("Other window",raw)
        data = json.loads(raw)["data"]
        self.assertTrue(data["complete"])
        self.assertEqual(data["window"]["id"],target)
        tree: Node = data["tree"]
        def flatten(node: Node) -> list[Node]:
            return [node]+[item for child in node.get("children",[]) for item in flatten(child)]
        rows = flatten(tree)
        button, = [n for n in rows if n.get("name")=="Save order"]
        self.assertEqual(button["role"],"button")
        self.assertGreater(button["bounds"]["height"],0)
        self.assertTrue(any("disabled" in n.get("states",[]) for n in rows if n.get("name")=="Unavailable"))
        secure, = [n for n in rows if "secure" in n.get("states",[])]
        self.assertNotIn("value",secure)
        if not pinned:
            self.assertNotIn("ref_id",secure)
        return button["bounds"]

    def test_snapshot(self) -> None:
        target = self.target()
        args = ["snapshot","--app",self.app,"--window-id",target,"--include-bounds"]
        pin = self.cli(self.pin,*args)
        expected = self.check_tree(pin,target,pinned=True)
        actual = self.cli(self.binary,*args)
        self.assertEqual(self.check_tree(actual,target),expected)
        top = json.loads(self.cli(self.binary,*args,"--max-depth","0"))["data"]["tree"]
        self.assertGreater(top["children_count"],0)
        self.assertNotIn("children",top)
        short = self.cli(self.binary,*args,"--compact","-i","--skeleton")
        self.assertIn("Save order",short)
        self.assertNotIn("Passive status",short)
        self.assertNotIn("secret-fixture",short)
        for flag in ("-1","51","1x"):
            self.assertEqual(subprocess.run([self.binary,*args,"--max-depth",flag],capture_output=True,timeout=8).returncode,2)
        missing = subprocess.run([self.binary,"snapshot","--app","MissingUIA.exe","--window-id",target],capture_output=True,timeout=8)
        self.assertEqual(json.loads(missing.stdout)["error"]["code"],"APP_NOT_FOUND")

    def test_find_states(self) -> None:
        target = self.target()
        for states,count in ((["disabled"],1),(["disabled=false"],0),(["disabled=1","focused=0"],1),
                             (["disabled","disabled=0"],0)):
            flags = [part for flag in states for part in ("--state",flag)]
            expected = ""
            for binary in (self.pin,self.binary):
                raw = self.cli(binary,"find","--app",self.app,"--window-id",target,
                               "--name","Unavailable","--exact","--count",*flags)
                payload = json.loads(raw)
                self.assertEqual(payload["data"],{"count":count})
                if expected:
                    self.assertEqual(json.dumps(payload,sort_keys=True),expected)
                expected = json.dumps(payload,sort_keys=True)
            frame = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_find",
                     "arguments":{"app":self.app,"window_id":target,"name":"Unavailable","exact":True,
                                  "count":True,"states":states}}}
            response = subprocess.check_output([self.binary,"mcp"],encoding="utf-8",input=json.dumps(frame)+"\n",timeout=10)
            self.assertEqual(json.dumps(json.loads(response)["result"]["structuredContent"],sort_keys=True),expected)

    def test_find(self) -> None:
        args = ["find","--app",self.app,"--window-id",self.target()]
        for binary in (self.pin,self.binary):
            found = json.loads(self.cli(binary,*args,"--name","Save order","--exact","--first"))["data"]["match"]
            self.assertEqual(found["role"],"button")
            self.assertEqual(found["name"],"Save order")
            self.assertTrue(found["interactive"])
            self.assertEqual(json.loads(self.cli(binary,*args,"--name","Other window","--count"))["data"]["count"],0)
        self.assertEqual(json.loads(self.cli(self.binary,*args,"--native-id","100","--count"))["data"]["count"],1)
        self.assertEqual(json.loads(self.cli(self.binary,*args,"--value","secret-fixture","--count"))["data"]["count"],0)
        self.assertEqual(json.loads(self.cli(self.binary,*args,"--name","ORDER","--count"))["data"]["count"],1)

    def test_read_reference(self) -> None:
        target = self.target()
        for binary in (self.pin,self.binary):
            with self.subTest(driver=binary.name):
                scope = ["--app",self.app,"--window-id",target]
                result = json.loads(self.cli(binary,"find",*scope,"--name","Unavailable","--first"))["data"]
                ref = result["match"]["ref_id"]
                self.assertTrue(ref)
                for prop,expected in [("title","Unavailable"),("text","Unavailable"),("role","button"),("states",["disabled"])]:
                    read = json.loads(self.cli(binary,"get",ref,"--property",prop))["data"]
                    self.assertEqual(read,{"property":prop,"ref":ref,"value":expected})
                bounds = json.loads(self.cli(binary,"get",ref,"--property","bounds"))["data"]
                self.assertTrue(bounds["live"])
                self.assertEqual(bounds["value"]["width"],180)
                for prop,expected,applicable in [("enabled",False,True),("visible",True,True),("selected",False,True),
                                                 ("checked",False,False),("expanded",False,False)]:
                    read = json.loads(self.cli(binary,"is",ref,"--property",prop))["data"]
                    self.assertEqual(read,{"property":prop,"ref":ref,"applicable":applicable,"result":expected})

    def test_traversal_deadlines(self) -> None:
        target = self.target()
        scope = ["--app",self.app,"--window-id",target]
        session = ["--session","TimedTree"]
        lookup = ["find",*scope,"--name","Save order","--first"]
        token = json.loads(self.cli(self.binary,*session,*lookup))["data"]["match"]["ref_id"]
        for command in ("find","snapshot"):
            for limit,code in ((0,"TIMEOUT"),(86400001,"INVALID_ARGS")):
                expected = ""
                for binary in (self.pin,self.binary):
                    proc = subprocess.run([binary,*session,command,*scope,"--timeout-ms",str(limit)],
                                          capture_output=True,timeout=10)
                    self.assertEqual(proc.returncode,1,(binary.name,command,limit))
                    payload = json.loads(proc.stdout)
                    self.assertEqual(payload["error"]["code"],code)
                    if expected:
                        self.assertEqual(json.dumps(payload,sort_keys=True),expected)
                    expected = json.dumps(payload,sort_keys=True)
                frame = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_"+command,
                         "arguments":{"app":self.app,"window_id":target,"timeout_ms":limit}}}
                reply = subprocess.check_output([self.binary,*session,"mcp"],encoding="utf-8",input=json.dumps(frame)+"\n",timeout=8)
                self.assertEqual(json.dumps(json.loads(reply)["result"]["structuredContent"],sort_keys=True),expected)
        self.cli(self.binary,*session,"find",*scope,"--count","--timeout-ms=5000")
        self.assertEqual(json.loads(self.cli(self.binary,*session,"get",token))["data"]["value"],"Save order")
        snap = json.loads(self.cli(self.binary,*session,"snapshot",*scope,"--timeout-ms","3000"))
        self.assertTrue(snap["data"]["complete"])

    def test_sessions(self) -> None:
        target = self.target()
        scope = ["--app",self.app,"--window-id",target]
        session = ["--session","ScopeA"]
        def find() -> str:
            return json.loads(self.cli(self.binary,*session,"find",*scope,"--name","Save order","--first"))["data"]["match"]["ref_id"]
        def expect_failure(label: str,ref: str,code: str) -> None:
            result = subprocess.run([self.binary,"--session",label,"get",ref],capture_output=True,timeout=10)
            self.assertEqual(result.returncode,1,result.stderr[:130])
            self.assertEqual(json.loads(result.stdout)["error"]["code"],code)
        ref = find()
        expect_failure("scopea",ref,"SNAPSHOT_NOT_FOUND")
        self.cli(self.binary,*session,"find",*scope,"--count")
        self.assertEqual(json.loads(self.cli(self.binary,*session,"get",ref))["data"]["value"],"Save order")
        newer = find()
        expect_failure("ScopeA",ref,"SNAPSHOT_NOT_FOUND")
        expect_failure("ScopeA",newer.split(":")[0]+":e2048","STALE_REF")
        self.assertEqual(subprocess.run([self.binary,"--session","../bad","get",newer],capture_output=True,timeout=8).returncode,2)
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"rename\n")
        self.fixture.stdin.flush()
        self.assertEqual(self.fixture.stdout.readline().strip(),b"renamed")
        expect_failure("ScopeA",newer,"STALE_REF")

    def test_closed_window(self) -> None:
        windows = self.inventory(self.binary)["windows"]
        def find(index: int, name: str) -> str:
            target = next(w["id"] for w in windows if w["title"]==self.names[index])
            args = ["--session",f"window{index}","find","--app",self.app,"--window-id",target,"--name",name,"--first"]
            return json.loads(self.cli(self.binary,*args))["data"]["match"]["ref_id"]
        first = find(0,"Save order")
        other = find(1,"Other window")
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"close\n")
        self.fixture.stdin.flush()
        self.assertEqual(self.fixture.stdout.readline().strip(),b"closed")
        self.foreground = self.user.GetForegroundWindow()
        expired = subprocess.run([self.binary,"--session","window1","get",other],capture_output=True,timeout=8)
        self.assertEqual(expired.returncode,1)
        self.assertEqual(json.loads(expired.stdout)["error"]["code"],"STALE_REF")
        self.assertEqual(json.loads(self.cli(self.binary,"--session","window0","get",first))["data"]["value"],"Save order")

    def test_cli_mcp_session(self) -> None:
        target = self.target()
        session = ["--session","bridge"]
        scope = {"app":self.app,"window_id":target}
        ref = json.loads(self.cli(self.binary,*session,"find","--app",self.app,"--window-id",target,
                                  "--name","Save order","--first"))["data"]["match"]["ref_id"]
        def request(tool: str,**args: str | int) -> bytes:
            return json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                               "params":{"name":"desktop_"+tool,"arguments":args}}).encode()+b"\n"
        payload = request("get",ref_id=ref,property="role")+request("snapshot",**scope,max_depth=2)
        raw = subprocess.check_output([self.binary,*session,"mcp"],input=payload,timeout=12)
        self.assertNotIn(b"secret-fixture",raw)
        read,snap = [json.loads(line)["result"]["structuredContent"]["data"] for line in raw.splitlines()]
        self.assertEqual(read["value"],"button")
        def locate(node: Node) -> str:
            if node.get("name")=="Unavailable":
                return node["ref_id"]
            return next((ref for child in node.get("children",[]) if (ref:=locate(child))),"")
        button = locate(snap["tree"])
        self.assertTrue(button)
        self.assertFalse(json.loads(self.cli(self.binary,*session,"is",button,"--property","enabled"))["data"]["result"])
        isolated = json.loads(subprocess.check_output([self.binary,"mcp"],input=request("get",ref_id=button),timeout=8))
        self.assertEqual(isolated["result"]["structuredContent"]["error"]["code"],"SNAPSHOT_NOT_FOUND")

    def test_cache_contract(self) -> None:
        import winreg
        import hashlib
        session = "ExpiryFixture"
        scope = ["--session",session]
        target = self.target()
        response = json.loads(self.cli(self.binary,*scope,"find","--app",self.app,"--window-id",target,
                                       "--name","Save order","--first"))["data"]
        ref = response["match"]["ref_id"]
        key = hashlib.sha256(session.encode()).hexdigest()
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\FerroDesktopSessions",0,
                            winreg.KEY_QUERY_VALUE|winreg.KEY_SET_VALUE) as cache:
            record,kind = winreg.QueryValueEx(cache,key)
            self.assertEqual(kind,winreg.REG_SZ)
            self.assertNotIn("Save order",record)
            self.assertNotIn("secret-fixture",record)
            data = json.loads(record)
            self.assertEqual(set(data),{"time","id","window","pid","instance","keys"})
            self.assertRegex(data["keys"],r"^(?:[0-9a-f]{64})+$")
            self.assertEqual(data["id"],response["snapshot_id"])
            for stamp in (0, data["time"]+900000, max(0,data["time"]-900000)):
                data["time"] = stamp
                winreg.SetValueEx(cache,key,0,kind,json.dumps(data,separators=(",",":")))
                stale = subprocess.run([self.binary,*scope,"get",ref],capture_output=True,timeout=10)
                self.assertEqual(json.loads(stale.stdout)["error"]["code"],"SNAPSHOT_NOT_FOUND")
            winreg.DeleteValue(cache,key)

    def action_count(self) -> int:
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"events\n")
        self.fixture.stdin.flush()
        return int(self.fixture.stdout.readline())

    def wait_for_actions(self, expected: int) -> None:
        deadline = time.monotonic()+1
        while self.action_count()<expected and time.monotonic()<deadline:
            time.sleep(.02)
        self.assertEqual(self.action_count(),expected)
        time.sleep(.1)
        self.assertEqual(self.action_count(),expected)

    def test_disclosure(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary in (self.binary,self.pin):
            with self.subTest(driver=binary.name):
                match = json.loads(self.cli(binary,"find",*scope,"--native-id","113","--first"))["data"]["match"]
                self.assertTrue(match["ref_id"])
                ref = match["ref_id"]
                for cmd,opened,changed in (("expand",True,True),("expand",True,False),("collapse",False,True),("collapse",False,False)):
                    data = json.loads(self.cli(binary,cmd,ref,"--timeout-ms","1500"))["data"]
                    self.assertEqual(data["details"]["verification_scope"],"element_state")
                    self.assertEqual("expanded" in data["post_state"].get("states",[]),opened)
                    self.assertEqual(data["steps"][0]["verified"],True)
                    assert self.fixture.stdin and self.fixture.stdout
                    self.fixture.stdin.write(b"dropdown\n")
                    self.fixture.stdin.flush()
                    self.assertEqual(int(self.fixture.stdout.readline()),int(opened))
                    self.assertEqual(data["disposition"]["delivery"],"delivered_verified" if changed else "not_delivered")
                    self.assertEqual(json.loads(self.cli(binary,"is",ref,"--property","expanded"))["data"]["result"],opened)
                    if binary == self.pin:
                        self.foreground = self.user.GetForegroundWindow()
                    else:
                        self.assertEqual(self.foreground,self.user.GetForegroundWindow())

    def test_disclosure_refusals(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        ref = json.loads(self.cli(self.binary,"find",*scope,"--native-id","100","--first"))["data"]["match"]["ref_id"]
        result = subprocess.run([self.binary,"expand","--timeout-ms=0",ref],capture_output=True,timeout=10)
        self.assertEqual(json.loads(result.stdout)["error"]["code"],"ACTION_NOT_SUPPORTED")
        self.assertEqual(self.action_count(),0)
        for args in (("--timeout-ms","-1"),("--timeout-ms=10","--timeout-ms=5")):
            self.assertEqual(subprocess.run([self.binary,"expand",ref,*args],capture_output=True,timeout=10).returncode,2)

    def test_button(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for index,binary in enumerate((self.binary,self.pin)):
            with self.subTest(driver=binary.name):
                ref = json.loads(self.cli(binary,"find",*scope,"--native-id","100","--first"))["data"]["match"]["ref_id"]
                data = json.loads(self.cli(binary,"click",ref))["data"]
                self.assertEqual(data["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
                self.assertFalse(data["steps"][-1]["verified"])
                self.wait_for_actions(index+1)
                if binary == self.pin:
                    self.foreground = self.user.GetForegroundWindow()
                self.assertEqual(self.user.GetForegroundWindow(),self.foreground)
                self.assertEqual(self.pointer_position(),self.pointer)

    def test_click_deadlines(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary in (self.pin,self.binary):
            ref = json.loads(self.cli(binary,"find",*scope,"--native-id","101","--first"))["data"]["match"]["ref_id"]
            for ms,code in (("0","ACTION_FAILED"),("90","TIMEOUT"),("","TIMEOUT")):
                with self.subTest(driver=binary.name,ms=ms):
                    options = ["--timeout-ms="+ms] if ms else []
                    # The pinned poller can time out during its final UIA read.
                    # Sample once more only on this disabled test control after
                    # checking non-delivery. Require a full report on every driver.
                    for attempt in range(2):
                        started = time.monotonic()
                        result = subprocess.run([binary,"click",ref,*options],capture_output=True,timeout=10)
                        self.assertEqual(result.returncode,1)
                        error = json.loads(result.stdout)["error"]
                        self.assertEqual(error["code"],code)
                        if not ms:
                            self.assertGreaterEqual(time.monotonic()-started,4.8)
                        self.assertEqual(error["disposition"]["delivery"],"not_delivered")
                        details = error["details"]
                        if ms != "0":
                            self.assertEqual(error["recovery"],{"strategy":"inspect_state_then_retry_original",
                                "retryable":True,"requires_fresh_snapshot":True,"retry_after_ms":250})
                            self.assertEqual(details["timeout_ms"],int(ms or "5000"))
                            self.assertGreaterEqual(details["elapsed_ms"],details["timeout_ms"])
                            self.assertEqual(details["last_report"]["phase"],"preflight")
                            details = details["last_report"]["report"]
                        if "actionable" in details:
                            break
                        summary = (details.get("kind"),details.get("complete"),sorted(details))
                        print("Incomplete preflight",binary.name,ms or "default",summary,flush=True)
                        self.assertEqual(binary,self.pin)
                        self.assertEqual(attempt,0)
                        self.assertEqual(code,"TIMEOUT")
                        self.assertEqual(details.get("kind"),"live_element_evidence",summary)
                        self.assertIs(details.get("complete"),False)
                        self.assertEqual(self.action_count(),0)
                    self.assertFalse(details["actionable"])
                    self.assertIn({"check":"enabled","reason":"live enabled state is false","status":"fail"},
                                  details["checks"])
        self.assertEqual(self.action_count(),0)

    def test_unavailable_enablement(self) -> None:
        fixture = Path(".build/unavailable-state.exe").resolve()
        scope = ["--app",self.app,"--window-id",self.target()]
        for key,command in (("100","click"),("108","toggle"),("105","clear")):
            with self.subTest(command=command):
                target = json.loads(self.cli(fixture,"find",*scope,"--native-id",key,"--first"))["data"]["match"]
                result = subprocess.run([fixture,command,target["ref_id"],"--timeout-ms=90"],
                                        capture_output=True,timeout=8)
                self.assertEqual(result.returncode,1)
                error = json.loads(result.stdout)["error"]
                self.assertEqual(error["code"],"STALE_REF")
                self.assertEqual(error["disposition"]["delivery"],"not_delivered")
        self.assertEqual(self.action_count(),0)
        self.assertEqual(self.native_checked(),0)
        self.assertEqual(self.native_text(),"Initial")

    def test_click_rejections(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        def locate(key: str) -> str:
            return str(json.loads(self.cli(self.binary,"find",*scope,"--native-id",key,"--first"))["data"]["match"]["ref_id"])
        old = locate("100")
        for key,code in (("101","TIMEOUT"),("105","ACTION_NOT_SUPPORTED"),("old","SNAPSHOT_NOT_FOUND")):
            result = subprocess.run([self.binary,"click",old if key=="old" else locate(key)],capture_output=True,timeout=10)
            self.assertEqual(result.returncode,1)
            error = json.loads(result.stdout)["error"]
            self.assertEqual(error["code"],code)
            self.assertEqual(error["disposition"]["delivery"],"not_delivered")
        target = locate("100")
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"rename\n")
        self.fixture.stdin.flush()
        self.assertEqual(self.fixture.stdout.readline().strip(),b"renamed")
        result = subprocess.run([self.binary,"click",target],capture_output=True,timeout=10)
        self.assertEqual(json.loads(result.stdout)["error"]["code"],"STALE_REF")
        self.assertEqual(self.action_count(),0)

    def focused_id(self) -> int:
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"focus\n")
        self.fixture.stdin.flush()
        return int(self.fixture.stdout.readline())

    def test_focus_policy(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary,key in ((self.pin,"105"),(self.binary,"100")):
            with self.subTest(driver=binary.name):
                ref = json.loads(self.cli(binary,"find",*scope,"--native-id",key,"--first"))["data"]["match"]["ref_id"]
                denied = subprocess.run([binary,"focus",ref],capture_output=True,timeout=10)
                self.assertEqual(denied.returncode,1,denied.stderr[:180])
                self.assertEqual(json.loads(denied.stdout)["error"]["code"],"POLICY_DENIED")
                self.assertEqual(self.foreground,self.user.GetForegroundWindow())
                result = json.loads(self.cli(binary,"--headed","focus",ref,"--timeout-ms=0"))["data"]
                self.foreground = self.user.GetForegroundWindow()
                self.assertTrue(result["steps"][-1]["verified"])
                self.assertEqual(self.focused_id(),int(key))
                self.assertTrue(json.loads(self.cli(binary,"is",ref,"--property","focused"))["data"]["result"])
                self.assertEqual(self.action_count(),0)

    def test_stateless_mouse_holds(self) -> None:
        for command in ("mouse-down","mouse-up"):
            for prefix,code in (([],"POLICY_DENIED"),(["--headed"],"ACTION_NOT_SUPPORTED")):
                for binary in (self.pin,self.binary):
                    with self.subTest(command=command,headed=bool(prefix),driver=binary.name):
                        result=subprocess.run([binary,*prefix,command,"--xy","222,312","--modifiers","shift"],
                                              text=True,capture_output=True,timeout=8)
                        self.assertEqual(result.returncode,1,result.stdout[:120])
                        self.assertEqual(json.loads(result.stdout)["error"]["code"],code)
                tool="desktop_"+command.replace("-","_")
                request={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                    "name":tool,"arguments":{"xy":"222,312","button":"middle"}}}
                payload=subprocess.check_output([self.binary,*prefix,"mcp"],text=True,timeout=10,
                                                input=json.dumps(request)+"\n")
                error=json.loads(payload)["result"]["structuredContent"]["error"]
                self.assertEqual(error["code"],code)
                self.assertEqual(error["disposition"]["delivery"],"not_delivered")
            self.assertIn("Stateless",self.cli(self.binary,command,"--help"))

    def test_stateless_key_holds(self) -> None:
        cases=(("shift",False,"ACTION_NOT_SUPPORTED"),("bad+x",True,"INVALID_ARGS"),
               ("alt+f4",False,"POLICY_DENIED"),("option+tab",False,"POLICY_DENIED"),
               ("control+shift+escape",False,"POLICY_DENIED"),("cmd+x",False,"POLICY_DENIED"),
               ("win+e",False,"POLICY_DENIED"),("super+r",False,"POLICY_DENIED"),
               ("meta+d",False,"POLICY_DENIED"),("shift+win+l",False,"POLICY_DENIED"),
               ("ctrl+shift+esc",True,"ACTION_NOT_SUPPORTED"),("cmd+q",False,"ACTION_NOT_SUPPORTED"))
        for command in ("key-down","key-up"):
            tool="desktop_"+command.replace("-","_")
            for combo,force,code in cases:
                with self.subTest(command=command,combo=combo,force=force):
                    args=[command,combo,*(["--force"] if force else [])]
                    pin=subprocess.run([self.pin,*args],text=True,capture_output=True,timeout=8)
                    self.assertEqual(pin.returncode,1)
                    expected=json.loads(pin.stdout)
                    self.assertEqual(expected["error"]["code"],code)
                    result=subprocess.run([self.binary,*args],text=True,capture_output=True,timeout=8)
                    self.assertEqual(result.returncode,1)
                    self.assertEqual(json.loads(result.stdout),expected)
                    request={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                        "name":tool,"arguments":{"combo":combo,"force":force}}}
                    payload=subprocess.check_output([self.binary,"mcp"],text=True,timeout=10,
                                                    input=json.dumps(request)+"\n")
                    self.assertEqual(json.loads(payload)["result"]["structuredContent"],expected)
            self.assertIn("Stateless",self.cli(self.binary,command,"--help"))

    def test_headed_mcp(self) -> None:
        session = ["--session","focusCase"]
        ref = json.loads(self.cli(self.binary,*session,"find","--app",self.app,"--window-id",self.target(),
                                 "--native-id","105","--first"))["data"]["match"]["ref_id"]
        def frame(args: dict[str,str|bool|int]) -> bytes:
            return (json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                "name":"desktop_focus","arguments":args}})+"\n").encode()
        query = frame({"ref_id":ref,"timeout_ms":150})
        raw = subprocess.check_output([self.binary,*session,"mcp"],input=frame({"ref_id":ref,"headed":True})+query,timeout=12)
        bad,denied = [json.loads(line) for line in raw.splitlines()]
        self.assertEqual(bad["error"]["code"],-32602)
        self.assertEqual(denied["result"]["structuredContent"]["error"]["code"],"POLICY_DENIED")
        self.assertEqual(self.foreground,self.user.GetForegroundWindow())
        raw = subprocess.check_output([self.binary,*session,"--headed","mcp"],input=query,timeout=12)
        self.foreground = self.user.GetForegroundWindow()
        self.assertFalse(json.loads(raw)["result"]["isError"],raw[:300])
        self.assertEqual(self.focused_id(),105)
        self.assertTrue(json.loads(self.cli(self.binary,*session,"is",ref,"--property","focused"))["data"]["result"])
        self.assertEqual(self.action_count(),0)

    def native_checked(self) -> int:
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"checked\n")
        self.fixture.stdin.flush()
        return int(self.fixture.stdout.readline())

    def test_checkbox(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        count = 0
        for binary in (self.binary,self.pin):
            with self.subTest(driver=binary.name):
                ref = json.loads(self.cli(binary,"find",*scope,"--native-id","108","--first"))["data"]["match"]["ref_id"]
                for cmd,value,changed in (("check",1,True),("check",1,False),("toggle",0,True),
                                          ("uncheck",0,False),("toggle",1,True),("uncheck",0,True)):
                    data = json.loads(self.cli(binary,cmd,ref))["data"]
                    self.assertEqual(self.native_checked(),value)
                    count += int(changed)
                    assert self.fixture.stdin and self.fixture.stdout
                    self.fixture.stdin.write(b"events\n")
                    self.fixture.stdin.flush()
                    self.assertEqual(int(self.fixture.stdout.readline()),count)
                    self.assertEqual(data["steps"][0]["verified"],True)
                    if not changed:
                        self.assertEqual(data["steps"][0]["label"],"AlreadyInState")
                    self.assertEqual("checked" in data["post_state"].get("states",[]),bool(value))
                    self.assertEqual(data["disposition"]["delivery"],"delivered_verified" if changed else "not_delivered")
                    self.assertEqual(data["details"]["verification_scope"],"element_state")
                    live = json.loads(self.cli(binary,"is",ref,"--property","checked"))["data"]
                    self.assertTrue(live["applicable"])
                    self.assertEqual(live["result"],bool(value))
                    if binary == self.binary:
                        self.assertEqual(self.foreground,self.user.GetForegroundWindow())
                        self.assertEqual(self.pointer,self.pointer_position())
                        tree = json.loads(self.cli(binary,"snapshot",*scope))["data"]["tree"]
                        def checked(node: Node) -> bool:
                            return ("checked" in node.get("states",[]) if node.get("name")=="Subscribe"
                                    else any(checked(c) for c in node.get("children",[])))
                        self.assertEqual(checked(tree),bool(value))
                        found = json.loads(self.cli(binary,"find",*scope,"--native-id","108","--first"))["data"]["match"]
                        self.assertEqual("checked" in found["states"],bool(value))
                        ref = found["ref_id"]
                    else:
                        self.foreground = self.user.GetForegroundWindow()
                match = json.loads(self.cli(binary,"find",*scope,"--native-id","108","--first"))["data"]["match"]
                self.assertNotIn("checked",match.get("states",[]))

    def test_mixed_checkbox(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary,key in ((self.binary,"110"),(self.pin,"111")):
            with self.subTest(driver=binary.name):
                ref = json.loads(self.cli(binary,"find",*scope,"--native-id",key,"--first"))["data"]["match"]["ref_id"]
                for cmd,expected in (("check",1),("toggle",0)):
                    receipt = json.loads(self.cli(binary,cmd,ref))["data"]
                    self.assertEqual([step["verified"] for step in receipt["steps"]],[False,True])
                    assert self.fixture.stdin and self.fixture.stdout
                    self.fixture.stdin.write(key.encode()+b"\n")
                    self.fixture.stdin.flush()
                    self.assertEqual(int(self.fixture.stdout.readline()),expected)
                    if binary == self.pin:
                        self.foreground = self.user.GetForegroundWindow()
                    else:
                        self.assertEqual(self.foreground,self.user.GetForegroundWindow())

    def test_checkbox_reverted_by_app(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        ref = json.loads(self.cli(self.binary,"find",*scope,"--native-id","112","--first"))["data"]["match"]["ref_id"]
        proc = subprocess.run([self.binary,"check",ref],capture_output=True,timeout=10)
        self.assertEqual(proc.returncode,1)
        error = json.loads(proc.stdout)["error"]
        self.assertEqual(error["code"],"ACTION_FAILED")
        self.assertEqual(error["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
        self.assertFalse(json.loads(self.cli(self.binary,"is",ref,"--property","checked"))["data"]["result"])
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"events\n")
        self.fixture.stdin.flush()
        self.assertEqual(int(self.fixture.stdout.readline()),1)

    def test_checkbox_deadlines(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary in (self.pin,self.binary):
            ref = json.loads(self.cli(binary,"find",*scope,"--native-id","109","--first"))["data"]["match"]["ref_id"]
            for action in ("check","uncheck","toggle"):
                for ms,code in (("0","ACTION_FAILED"),("90","TIMEOUT")):
                    with self.subTest(driver=binary.name,action=action,ms=ms):
                        result = subprocess.run([binary,action,ref,"--timeout-ms="+ms],capture_output=True,timeout=10)
                        self.assertEqual(result.returncode,1)
                        error = json.loads(result.stdout)["error"]
                        self.assertEqual(error["code"],code)
                        self.assertEqual(error["disposition"]["delivery"],"not_delivered")
        self.assertEqual(self.native_checked(),0)

    def test_checkbox_rejections(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for key,code in (("100","ACTION_NOT_SUPPORTED"),("109","TIMEOUT")):
            ref = json.loads(self.cli(self.binary,"find",*scope,"--native-id",key,"--first"))["data"]["match"]["ref_id"]
            result = subprocess.run([self.binary,"toggle",ref],capture_output=True,timeout=10)
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stdout)["error"]["code"],code)
        self.assertEqual(self.native_checked(),0)

    def native_text(self) -> str:
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"read\n")
        self.fixture.stdin.flush()
        return str(json.loads(self.fixture.stdout.readline()))

    def test_write_field(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary in (self.binary,self.pin):
            with self.subTest(driver=binary.name):
                ref = json.loads(self.cli(binary,"find",*scope,"--native-id","105","--first"))["data"]["match"]["ref_id"]
                for cmd,value in (("set-value","Edited café Δ"),("clear","")):
                    args = [value] if value else []
                    data = json.loads(self.cli(binary,cmd,ref,*args))["data"]
                    self.assertEqual(self.native_text(),value)
                    self.assertEqual(data["disposition"]["delivery"],"delivered_verified")
                    self.assertEqual(data["details"]["verification_scope"],"element_value")
                    if binary == self.binary:
                        self.assertEqual(self.foreground,self.user.GetForegroundWindow())
                        self.assertFalse(json.loads(self.cli(binary,"is",ref,"--property","focused"))["data"]["result"])
                    else:
                        # The pinned driver's native edit activates the fixture.
                        self.foreground = self.user.GetForegroundWindow()

                for args,expected in ((["set-value",ref,"Timed Δ","--timeout-ms=500"],"Timed Δ"),
                                      (["clear","--timeout-ms","500",ref],"")):
                    result = json.loads(self.cli(binary,*args))["data"]
                    self.assertEqual(result["disposition"]["delivery"],"delivered_verified")
                    self.assertEqual(self.native_text(),expected)
                self.foreground = self.user.GetForegroundWindow()

    def test_field_stdin(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary in (self.binary,self.pin):
            ref = json.loads(self.cli(binary,"find",*scope,"--native-id","105","--first"))["data"]["match"]["ref_id"]
            for raw in (b"private-marker\xff",b"private-marker\x00",b"x"*131073,"private-marker Δ".encode(),b""):
                before = self.native_text()
                result = subprocess.run([binary,"set-value",ref,"--stdin"],input=raw,capture_output=True,timeout=10)
                current = self.user.GetForegroundWindow()
                if binary == self.pin and result.returncode == 0:
                    self.assertIn(current,(self.foreground,int(scope[-1][2:])))
                    self.foreground = current
                else:
                    self.assertEqual(self.foreground,current)
                self.assertNotIn(b"private-marker",result.stdout+result.stderr)
                if raw in (b"","private-marker Δ".encode()):
                    self.assertEqual(result.returncode,0)
                    self.assertEqual(self.native_text(),raw.decode())
                else:
                    self.assertEqual(json.loads(result.stdout)["error"]["code"],"INVALID_ARGS")
                    self.assertEqual(self.native_text(),before)

    def test_protected_fields(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        old = json.loads(self.cli(self.binary,"find",*scope,"--native-id","105","--first"))["data"]["match"]["ref_id"]
        for key in ("100","106","107"):
            ref = json.loads(self.cli(self.binary,"find",*scope,"--native-id",key,"--first"))["data"]["match"]["ref_id"]
            proc = subprocess.run([self.binary,"set-value",ref,"Sensitive"],capture_output=True,timeout=12)
            self.assertEqual(proc.returncode,1)
            self.assertNotIn(b"Sensitive",proc.stdout)
            self.assertEqual(json.loads(proc.stdout)["error"]["code"],"TIMEOUT" if key=="106" else "ACTION_NOT_SUPPORTED")

        stale = subprocess.run([self.binary,"clear",old],capture_output=True,timeout=12)
        self.assertEqual(stale.returncode,1)
        self.assertEqual(json.loads(stale.stdout)["error"]["code"],"SNAPSHOT_NOT_FOUND")
        self.assertEqual(self.native_text(),"Initial")

    def test_wait_live_edit(self) -> None:
        target = self.target()
        scope = ["--app",self.app,"--window-id",target]
        found = json.loads(self.cli(self.binary,"find",*scope,"--native-id","105","--first"))["data"]["match"]
        self.assertEqual(found["value"],"Initial")
        ref = found["ref_id"]
        assert self.fixture.stdin and self.fixture.stdout
        proc = subprocess.Popen([self.binary,"wait","--element",ref,"--predicate","value","--value","Updated café","--timeout","5000"],stdout=subprocess.PIPE)
        self.addCleanup(proc.wait,timeout=8)
        time.sleep(.65)
        self.assertIsNone(proc.poll())
        self.fixture.stdin.write(b"edit\n")
        self.fixture.stdin.flush()
        self.assertEqual(self.fixture.stdout.readline().strip(),b"edited")
        raw,_ = proc.communicate(timeout=8)
        self.assertEqual(proc.returncode,0,raw[:250])
        self.assertNotIn(b"Updated",raw)
        self.assertNotIn(b"Initial",raw)
        data = json.loads(raw)["data"]
        self.assertTrue(data["observed"]["matched"])
        self.assertEqual(data["ref"],ref)
        self.assertEqual(self.native_text(),"Updated café")

    def test_live_edit(self) -> None:
        target = self.target()
        scope = ["--app",self.app,"--window-id",target]
        found = json.loads(self.cli(self.binary,"find",*scope,"--native-id","105","--first"))["data"]["match"]
        self.assertEqual(found["value"],"Initial")
        ref = found["ref_id"]
        assert self.fixture.stdin and self.fixture.stdout
        self.fixture.stdin.write(b"edit\n")
        self.fixture.stdin.flush()
        self.assertEqual(self.fixture.stdout.readline().strip(),b"edited")
        for prop in ("text","value"):
            data = json.loads(self.cli(self.binary,"get",ref,"--property",prop))["data"]
            self.assertEqual(data["value"],"Updated café")
        self.assertEqual(json.loads(self.cli(self.binary,"find",*scope,"--name","Other window","--count"))["data"]["count"],0)

    def test_help_references(self) -> None:
        manual = json.loads(self.cli(self.binary,"help","--json"))
        self.assertIn("--session",manual["session"])
        for action in ("bring_to_front","desktop_set_value","desktop_clear","desktop_check","desktop_uncheck","desktop_toggle","desktop_click","desktop_focus","desktop_expand","desktop_collapse"):
            page, = [page for page in manual["commands"] if page["mcp_tool"]==action]
            self.assertTrue(page["mutates_ui"])
        for command,props in (("get",("bounds","states","title","text","value","role")),
                              ("is",("visible","focused","enabled","selected","checked","expanded"))):
            page, = [page for page in manual["commands"] if page["mcp_tool"]=="desktop_"+command]
            self.assertEqual(page["path"],command)
            self.assertFalse(page["mutates_ui"])
            for prop in props:
                self.assertIn(prop,self.cli(self.binary,command,"--help"))

    def test_scroll_unsupported(self) -> None:
        scope = ["--app",self.app,"--window-id",self.target()]
        for binary in (self.pin,self.binary):
            with self.subTest(driver=binary.name):
                ref = json.loads(self.cli(binary,"find",*scope,"--name","Save order","--first"))["data"]["match"]["ref_id"]
                proc = subprocess.run([binary,"scroll-to",ref,"--timeout-ms=1500"],capture_output=True,timeout=10)
                self.assertEqual(proc.returncode,1,proc.stderr[:120])
                error = json.loads(proc.stdout)["error"]
                self.assertEqual(error["code"],"ACTION_FAILED")
                self.assertEqual(error["details"]["kind"],"scroll_into_view_unsupported")
                self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})

    def test_negative_cursor_coordinates(self) -> None:
        binary = Path(".build/negative-cursor.exe").resolve()
        args = '{"metadata_only":"pointer"}'
        self.assertEqual(json.loads(self.cli(binary,"get_desktop_state",args)),{"x":-1920,"y":-45})
        self.assertEqual(self.cli(binary,"get_desktop_state","--text",args).strip(),"✅ Cursor at (-1920, -45)")

    def test_negative_origin(self) -> None:
        target = self.inventory(self.pin)["windows"][0]
        self.assertEqual(target["pid"],self.fixture.pid)
        move = self.user.SetWindowPos
        move.argtypes = [wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,
                         ctypes.c_int,ctypes.c_int,wintypes.UINT]
        move.restype = wintypes.BOOL
        self.assertTrue(move(int(target["id"][2:]),None,-45,-25,0,0,0x15))
        expected = self.inventory(self.pin)["windows"][0]["bounds"]
        self.assertLess(expected["x"],0)
        self.assertLess(expected["y"],0)
        self.assertEqual(self.inventory(self.binary)["windows"][0]["bounds"],expected)

    def test_display_inventory_pin(self) -> None:
        expected = json.loads(self.cli(self.pin,"list-displays"))
        self.assertTrue(expected["ok"])
        self.assertTrue(expected["data"][0]["is_primary"])
        for display in expected["data"]:
            self.assertRegex(display["id"],r"^monitor-[0-9]+$")
            self.assertGreater(display["scale"],0)
            self.assertGreater(display["bounds"]["width"],0)
            self.assertGreater(display["bounds"]["height"],0)
        self.assertEqual(json.loads(self.cli(self.binary,"list-displays")),expected)
        self.assertIn("DPI",self.cli(self.binary,"list-displays","--help"))
        for arg in ("--app","--headed-invalid"):
            invalid = subprocess.run([self.binary,"list-displays",arg,"unused"],capture_output=True,timeout=10)
            self.assertNotEqual(invalid.returncode,0)

    def check_cua_clipboard(self, expected: str, previous: int) -> None:
        pin = Path(".build/cua-0.87.0/cua-driver.exe").resolve()
        frames = [json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}}),
            json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"})]
        for index,arguments in enumerate(({},{"include_text":True}),start=2):
            frames.append(json.dumps({"jsonrpc":"2.0","id":index,"method":"tools/call",
                                     "params":{"name":"clipboard_read","arguments":arguments}}))
        payload = ("\n".join(frames)+"\n").encode()
        reference: list[str] = []
        for command in ([pin,"mcp","--direct","--legacy-mcp"],[self.binary,"mcp"]):
            result = subprocess.run(command,input=payload,capture_output=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr[:250])
            replies = [json.loads(line) for line in result.stdout.splitlines()]
            for index in (2,3):
                response = next(msg for msg in replies if msg.get("id")==index)
                self.assertIn("result",response)
                output = response["result"]
                self.assertNotIn(expected,json.dumps(output["content"],ensure_ascii=False))
                data = output["structuredContent"]
                self.assertTrue(data["supported"])
                self.assertIn("CF_UNICODETEXT",data["types"])
                self.assertEqual(data["types"],sorted(set(data["types"])))
                self.assertTrue(data["privacy_sensitive"])
                self.assertTrue(data["content_redacted_from_telemetry"])
                self.assertEqual(data["text"],expected if index==3 else None)
                if command[0]==pin:
                    reference.append(json.dumps(data,sort_keys=True))
                else:
                    self.assertEqual(json.dumps(data,sort_keys=True),reference[index-2])
            self.assertEqual(self.user.GetClipboardSequenceNumber(),previous)
        for args,index in [(["call","clipboard_read","{}"],0),(["clipboard_read",'{"include_text":true}'],1)]:
            self.assertEqual(json.loads(self.cli(self.binary,*args)),json.loads(reference[index]))
        for raw in ('{"include_text":1}','{"include_text":true,"include_text":false}','{"other":true}'):
            rejected = subprocess.run([self.binary,"call","clipboard_read",raw],capture_output=True,timeout=8)
            self.assertEqual(rejected.returncode,2)
            self.assertNotIn(expected.encode(),rejected.stdout+rejected.stderr)
        self.assertEqual(self.user.GetClipboardSequenceNumber(),previous)

    def check_clipboard_files(self, home: str, previous: int) -> None:
        files = [str(Path(home)/name) for name in ("café #.txt","雪 🌐.txt")]
        script = ("Add-Type -AssemblyName System.Windows.Forms; "
                  "$paths = New-Object System.Collections.Specialized.StringCollection; "
                  "[void]$paths.Add($env:FIRST_PATH); [void]$paths.Add($env:SECOND_PATH); "
                  "[System.Windows.Forms.Clipboard]::SetFileDropList($paths)")
        env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
        self.assertEqual(self.user.GetClipboardSequenceNumber(),previous)
        subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Sta","-Command",script],
                       env={**env,"FIRST_PATH":files[0],"SECOND_PATH":files[1]},check=True,timeout=15)
        self.assertTrue(self.user.IsClipboardFormatAvailable(15))
        sequence = self.user.GetClipboardSequenceNumber()
        for args in (["--format","file-urls"],["--format=fileurls"],["--format","auto"]):
            pin = json.loads(subprocess.check_output([self.pin,"clipboard-get",*args],env=env,timeout=10))
            self.assertEqual(pin["data"],{"type":"file_urls","file_urls":files})
            self.assertEqual(json.loads(self.cli(self.binary,"clipboard-get",*args)),pin)
        calls = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                             "params":{"name":"desktop_clipboard_get","arguments":{"format":fmt}}})
                 for i,fmt in enumerate(("file_urls","text","file-urls","auto"))]
        output = subprocess.check_output([self.binary,"mcp"],input=("\n".join(calls)+"\n").encode(),timeout=10)
        data = [json.loads(line)["result"]["structuredContent"]["data"] for line in output.splitlines()]
        self.assertEqual(data,[pin["data"],{"type":"text","found":False},pin["data"],pin["data"]])
        self.assertEqual(self.user.GetClipboardSequenceNumber(),sequence)
        self.assertTrue(all(not Path(name).exists() for name in files))
        oversized = ("Add-Type -AssemblyName System.Windows.Forms; "
                     "$paths = New-Object System.Collections.Specialized.StringCollection; "
                     "1..1025 | ForEach-Object { [void]$paths.Add($env:FIRST_PATH + $_) }; "
                     "[System.Windows.Forms.Clipboard]::SetFileDropList($paths)")
        self.assertEqual(self.user.GetClipboardSequenceNumber(),sequence)
        subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Sta","-Command",oversized],
                       env={**env,"FIRST_PATH":files[0]},check=True,timeout=15)
        sequence = self.user.GetClipboardSequenceNumber()
        for binary in (self.pin,self.binary):
            result = subprocess.run([binary,"clipboard-get","--format","file-urls"],
                                    env=env,capture_output=True,timeout=10)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(json.loads(result.stdout)["error"]["code"],"ACTION_FAILED")
            self.assertNotIn(Path(files[0]).name,json.dumps(json.loads(result.stdout),ensure_ascii=False))
        self.assertEqual(self.user.GetClipboardSequenceNumber(),sequence)

    def check_held_clipboard(self, has_text: bool) -> None:
        holder = tk.Tk()
        holder.withdraw()
        try:
            hwnd = wintypes.HWND(holder.winfo_id())
            self.assertTrue(self.user.OpenClipboard(hwnd))
            self.user.GetOpenClipboardWindow.restype = wintypes.HWND
            try:
                with tempfile.TemporaryDirectory() as home:
                    for binary in (self.pin,self.binary):
                        busy = subprocess.run([binary,"clipboard-get"],capture_output=True,timeout=6,
                                              env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"})
                        self.assertEqual(self.user.GetOpenClipboardWindow(),hwnd.value)
                        if not has_text:
                            self.assertEqual(busy.returncode,0)
                            self.assertEqual(json.loads(busy.stdout)["data"],{"type":"text","found":False})
                            continue
                        self.assertNotEqual(busy.returncode,0)
                        self.assertEqual(json.loads(busy.stdout)["error"]["code"],"TIMEOUT")
            finally:
                self.assertTrue(self.user.CloseClipboard())
        finally:
            holder.destroy()

    def check_changing_clipboard(self, home: str) -> None:
        assert self.fixture.stdin and self.fixture.stdout
        for changes in (1,2):
            for binary in (self.pin,self.binary):
                with self.subTest(changes=changes,reader=binary.name):
                    self.fixture.stdin.write(f"clipboard-{changes}\n".encode())
                    self.fixture.stdin.flush()
                    self.assertEqual(self.fixture.stdout.readline().strip(),b"armed")
                    result = subprocess.run([binary,"clipboard-get"],capture_output=True,timeout=10,
                                            env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"})
                    self.fixture.stdin.write(b"clipboard-status\n")
                    self.fixture.stdin.flush()
                    observed = self.fixture.stdout.readline().strip()
                    self.assertEqual(observed,b"2","Both reads must sample the owner")
                    response = json.loads(result.stdout)
                    if changes==1:
                        self.assertEqual(result.returncode,0)
                        self.assertEqual(response["data"],{"type":"text","found":False})
                    else:
                        self.assertNotEqual(result.returncode,0)
                        self.assertEqual(response["error"]["code"],"TIMEOUT")

    def check_stalled_owner(self, home: str) -> None:
        # The test thread waits for the child without pumping window messages.
        owner = tk.Tk()
        owner.withdraw()
        try:
            hwnd = wintypes.HWND(owner.winfo_id())
            self.assertTrue(self.user.OpenClipboard(hwnd))
            try:
                self.assertEqual(self.user.CountClipboardFormats(),0)
                self.assertTrue(self.user.EmptyClipboard())
            finally:
                self.assertTrue(self.user.CloseClipboard())
            self.user.GetClipboardOwner.restype = wintypes.HWND
            self.assertEqual(self.user.GetClipboardOwner(),hwnd.value)
            for binary in (self.pin,self.binary):
                result = subprocess.run([binary,"clipboard-get"],capture_output=True,timeout=6,
                                        env={**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"})
                self.assertNotEqual(result.returncode,0,binary.name)
                self.assertEqual(json.loads(result.stdout)["error"]["code"],"APP_UNRESPONSIVE")
        finally:
            owner.destroy()

    @unittest.skipUnless(os.environ.get("GITHUB_ACTIONS")=="true" and
                         os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted",
                         "Only a disposable hosted runner may seed a clipboard")
    def test_clipboard_get(self) -> None:
        self.assertEqual(self.user.CountClipboardFormats(),0,"A fresh test clipboard is required")
        for binary in (self.pin,self.binary):
            empty_auto = json.loads(self.cli(binary,"clipboard-get","--format=auto"))
            self.assertEqual(empty_auto["data"],{"type":"auto","found":False})
        empty = json.loads(self.cli(self.binary,"clipboard-get"))
        self.assertEqual(empty["data"],{"type":"text","found":False})
        self.assertIn("UTF-16",self.cli(self.binary,"clipboard-get","--help"))
        with self.subTest(case="held empty clipboard"):
            self.check_held_clipboard(False)
        expected = 'Ferro "雪" 🌐'
        with tempfile.TemporaryDirectory() as home:
            self.check_changing_clipboard(home)
            with self.subTest(case="stalled owner"):
                self.check_stalled_owner(home)
            script = ("Add-Type -AssemblyName System.Windows.Forms; "
                      "[System.Windows.Forms.Clipboard]::SetText($env:FIXTURE_TEXT)")
            subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Sta","-Command",script],
                           env={**os.environ,"FIXTURE_TEXT":expected},check=True,timeout=15)
            self.assertTrue(self.user.IsClipboardFormatAvailable(13))
            sequence = self.user.GetClipboardSequenceNumber()
            with self.subTest(case="held Unicode text"):
                self.check_held_clipboard(True)
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            for args in ([],["--format","text"],["--format=plaintext"],["--format=auto"]):
                pin = json.loads(subprocess.check_output([self.pin,"clipboard-get",*args],env=env,timeout=12))
                self.assertEqual(pin["data"],{"type":"text","text":expected})
                self.assertEqual(json.loads(self.cli(self.binary,"clipboard-get",*args)),pin)
            frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                                 "params":{"name":"desktop_clipboard_get","arguments":arg}})
                      for i,arg in enumerate(({"text":True},{"format":"image"},{"format":"plain_text"},{}))]
            replies = list(map(json.loads,subprocess.check_output([self.binary,"mcp"],
                               input=("\n".join(frames)+"\n").encode(),timeout=12).splitlines()))
            for invalid in replies[:2]: self.assertEqual(invalid["error"]["code"],-32602)
            for valid in replies[2:]:
                self.assertEqual(valid["result"]["structuredContent"]["data"],{"type":"text","text":expected})
            self.assertEqual(self.user.GetClipboardSequenceNumber(),sequence)
            with self.subTest(case="Cua clipboard privacy"):
                self.check_cua_clipboard(expected,sequence)
            self.check_clipboard_files(home,sequence)

    def test_duration_queue(self) -> None:
        batch=[{"jsonrpc":"2.0","id":i,"method":"tools/call",
                "params":{"name":"desktop_wait","arguments":{"ms":250}}} for i in range(9)]
        data="".join(json.dumps(frame)+"\n" for frame in batch)
        data+='{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":2}}\n'
        data+='{"jsonrpc":"2.0","method":"ping","id":"ready"}\n'
        raw=subprocess.check_output([self.binary,"mcp"],text=True,input=data,timeout=6)
        replies=[json.loads(line) for line in raw.splitlines()]
        self.assertEqual([r["id"] for r in replies[:2]],[8,"ready"])
        self.assertTrue(replies[0]["result"]["isError"])
        self.assertEqual(sorted(r["id"] for r in replies[2:]),[0,1,3,4,5,6,7])

    def test_message_limit(self) -> None:
        ping=b'{"jsonrpc":"2.0","method":"ping","id":7}'
        limit=4194304
        data=b" \t\r\n"+ping.ljust(limit)+b"\n"+ping.ljust(limit+1)+b"\n"+ping+b"\0suffix\n"+ping
        raw=subprocess.check_output([self.binary,"mcp"],input=data,timeout=18)
        accepted,large,invalid,last=[json.loads(line) for line in raw.splitlines()]
        self.assertEqual(accepted,{"jsonrpc":"2.0","id":7,"result":{}})
        self.assertEqual(last,accepted)
        self.assertEqual(large["error"]["code"],-32600)
        self.assertIsNone(large["id"])
        self.assertEqual(invalid["error"]["code"],-32700)

    def test_mcp(self) -> None:
        version = json.loads(self.cli(self.binary,"version"))["data"]
        self.assertEqual(version,{"os":"windows","target":"x86_64","version":os.environ.get("FERRO_VERSION") or Path("VERSION").read_text().strip()})
        manual = json.loads(self.cli(self.binary,"help","--json"))
        self.assertEqual(manual["platform"],"windows-x86_64")
        self.assertIn("--app",self.cli(self.binary,"list-windows","--help"))
        self.assertIn("--timeout-ms",self.cli(self.binary,"scroll-to","--help"))
        config = json.loads(Path("plugin/mcp.windows.json").read_text())["mcpServers"]["ferro-desktop"]
        command = (Path("plugin")/config["command"]).resolve()
        self.assertEqual(command,self.binary)
        self.assertEqual(config["args"],["mcp"])
        with subprocess.Popen([command,*config["args"]],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
            assert proc.stdin and proc.stdout
            def call(method: str, params: str = "{}") -> bytes:
                assert proc.stdin and proc.stdout
                msg = {"jsonrpc":"2.0","id":"α","method":method,"params":json.loads(params)}
                proc.stdin.write(json.dumps(msg,ensure_ascii=False).encode()+b"\n")
                proc.stdin.flush()
                line = proc.stdout.readline()
                self.assertEqual(json.loads(line)["id"],"α")
                return line
            try:
                self.assertEqual(json.loads(call("initialize"))["result"]["serverInfo"]["version"],version["version"])
                tools = json.loads(call("tools/list"))["result"]["tools"]
                read = next(t for t in tools if t["name"]=="clipboard_read")
                self.assertFalse(read["inputSchema"]["properties"]["include_text"]["default"])
                self.assertEqual(read["capabilities"],["clipboard.read","clipboard.types"])
                self.assertTrue(read["annotations"]["readOnlyHint"])
                self.assertIn("include_text",self.cli(self.binary,"clipboard_read","--help"))
                for bad in ({"include_text":1},{"extra":True},{"session":"../invalid"}):
                    invalid = json.dumps({"name":"clipboard_read","arguments":bad})
                    self.assertEqual(json.loads(call("tools/call",invalid))["error"]["code"],-32602)
                self.assertEqual({t["name"] for t in tools},{"desktop_key_down","desktop_key_up","desktop_mouse_down","desktop_mouse_up","desktop_version","desktop_focus_window","list_windows","set_window_frame","bring_to_front","get_desktop_state","clipboard_read","desktop_clipboard_get","desktop_scroll","desktop_scroll_to","desktop_list_displays","desktop_list_windows","desktop_list_surfaces","desktop_list_apps","desktop_snapshot","desktop_find","desktop_get","desktop_is","desktop_set_value","desktop_clear","desktop_check","desktop_uncheck","desktop_toggle","desktop_click","desktop_focus","desktop_expand","desktop_collapse","desktop_wait"})
                event = json.dumps({"name":"desktop_wait","arguments":{"app":"AbsentFerroFixture.exe","event":"app-terminated","timeout":1500}})
                missing = json.loads(call("tools/call",event))["result"]["structuredContent"]["data"]
                self.assertTrue(missing["target_unresolved"])
                self.assertEqual(missing["event"]["kind"],"app_terminated")
                closed = json.dumps({"name":"desktop_wait","arguments":{"app":self.app,"menu_closed":True,"timeout":2500}})
                self.assertTrue(json.loads(call("tools/call",closed))["result"]["structuredContent"]["data"]["found"])
                delay = json.dumps({"name":"desktop_wait","arguments":{"ms":1}})
                self.assertEqual(json.loads(call("tools/call",delay))["result"]["structuredContent"]["data"],{"waited_ms":1})
                target = self.target()
                scope = {"app":self.app,"window_id":target}
                query = json.dumps({"name":"desktop_snapshot","arguments":{**scope,"include_bounds":True}})
                snap = json.loads(call("tools/call",query))["result"]["structuredContent"]
                self.check_tree(json.dumps(snap),target)
                query = json.dumps({"name":"desktop_find","arguments":{**scope,"name":"Save order","first":True}})
                match = json.loads(call("tools/call",query))["result"]["structuredContent"]["data"]["match"]
                for bad in ({"timeout_ms":-1},{"timeout_ms":"2"},{"extra":True}):
                    invalid_scroll = json.dumps({"name":"desktop_scroll_to","arguments":{"ref_id":match["ref_id"],**bad}})
                    self.assertEqual(json.loads(call("tools/call",invalid_scroll))["error"]["code"],-32602)
                for bad in ({"amount":-1},{"amount":True},{"direction":2},{"amount":"3"},{"timeout_ms":1.5},{"unknown":1}):
                    invalid = json.dumps({"name":"desktop_scroll","arguments":{"ref_id":match["ref_id"],**bad}})
                    self.assertEqual(json.loads(call("tools/call",invalid))["error"]["code"],-32602)
                monitor = json.dumps({"name":"desktop_list_displays","arguments":{}})
                self.assertEqual(json.loads(call("tools/call",monitor))["result"]["structuredContent"],
                                 json.loads(self.cli(self.pin,"list-displays")))
                for bad in ({"app":self.app},{"screen":0},["unexpected"]):
                    malformed = json.dumps({"name":"desktop_list_displays","arguments":bad})
                    self.assertEqual(json.loads(call("tools/call",malformed))["error"]["code"],-32602)
                inventory = json.dumps({"name":"desktop_list_surfaces","arguments":{"app":self.app}})
                listing = json.loads(call("tools/call",inventory))["result"]["structuredContent"]["data"]
                self.assertEqual(listing,json.loads(self.cli(self.binary,"list-surfaces","--app="+self.app))["data"])
                self.assertEqual(listing["pid"],self.fixture.pid)
                self.assertEqual({r["title"] for r in listing["surfaces"] if r["type"]=="window"},set(self.names))
                for argument in ({"pid":self.fixture.pid},{"app":1},{"app":""}):
                    invalid = json.dumps({"name":"desktop_list_surfaces","arguments":argument})
                    self.assertEqual(json.loads(call("tools/call",invalid))["error"]["code"],-32602)
                self.assertEqual(match["name"],"Save order")
                query = json.dumps({"name":"desktop_wait","arguments":{"element":match["ref_id"],"predicate":"actionable","action":"click","timeout":3000}})
                check = json.loads(call("tools/call",query))["result"]["structuredContent"]
                self.assertTrue(check["data"]["observed"]["actionable"])
                current = match["ref_id"]
                query = json.dumps({"name":"desktop_click","arguments":{"ref_id":current}})
                delivery = json.loads(call("tools/call",query))["result"]["structuredContent"]["data"]
                self.assertEqual(delivery["disposition"]["delivery"],"delivered_unverified")
                self.wait_for_actions(1)
                for tool,prop,expected in (("get","role","button"),("is","enabled",True)):
                    query = json.dumps({"name":"desktop_"+tool,"arguments":{"ref_id":current,"property":prop}})
                    data = json.loads(call("tools/call",query))["result"]["structuredContent"]["data"]
                    self.assertEqual(data["value" if tool=="get" else "result"],expected)
                query = json.dumps({"name":"desktop_find","arguments":{**scope,"native_id":"105","first":True}})
                field = json.loads(call("tools/call",query))["result"]["structuredContent"]["data"]["match"]["ref_id"]
                query = json.dumps({"name":"desktop_get","arguments":{"ref_id":field,"property":"text-styles"}})
                style = json.loads(call("tools/call",query))["result"]["structuredContent"]
                expected = json.loads(self.style_reference())
                self.assertTrue(expected["ok"],expected)
                self.assertTrue(style["ok"],style)
                self.assertEqual(style["data"]["value"],expected["data"]["value"])
                self.assertEqual(style["data"]["value"]["runs"][0]["text"],"Initial")
                for bad in ({"ref_id":field},{"ref_id":field,"value":"a\0b"},{"ref_id":field,"value":123}):
                    query = json.dumps({"name":"desktop_set_value","arguments":bad})
                    self.assertEqual(json.loads(call("tools/call",query))["error"]["code"],-32602)
                self.assertEqual(self.native_text(),"Initial")
                for name,value in (("desktop_set_value","MCP café"),("desktop_clear","")):
                    args = {"ref_id":field}
                    if value:
                        args["value"] = value
                    result = json.loads(call("tools/call",json.dumps({"name":name,"arguments":args})))["result"]
                    self.assertFalse(result["isError"],result)
                    self.assertEqual(self.native_text(),value)
                query = json.dumps({"name":"desktop_find","arguments":{**scope,"native_id":"108","first":True}})
                box = json.loads(call("tools/call",query))["result"]["structuredContent"]["data"]["match"]["ref_id"]
                for action,value in (("check",1),("uncheck",0),("toggle",1)):
                    query = json.dumps({"name":"desktop_"+action,"arguments":{"ref_id":box}})
                    reply = json.loads(call("tools/call",query))["result"]
                    self.assertFalse(reply["isError"],reply)
                    self.assertEqual(self.native_checked(),value)
                query = json.dumps({"name":"desktop_find","arguments":{**scope,"native_id":"113","first":True}})
                combo = json.loads(call("tools/call",query))["result"]["structuredContent"]["data"]["match"]["ref_id"]
                for value in (True,-1,"50"):
                    query = json.dumps({"name":"desktop_expand","arguments":{"ref_id":combo,"timeout_ms":value}})
                    self.assertEqual(json.loads(call("tools/call",query))["error"]["code"],-32602)
                for action in ("expand","collapse"):
                    query = json.dumps({"name":"desktop_"+action,"arguments":{"ref_id":combo,"timeout_ms":1500}})
                    reply = json.loads(call("tools/call",query))["result"]
                    self.assertFalse(reply["isError"],reply)
                    self.assertEqual(reply["structuredContent"]["data"]["disposition"]["delivery"],"delivered_verified")
                for options in ({"include_bounds":"true"},{"max_depth":True},{"window_id":"w--1"},{"unknown":False}):
                    query = json.dumps({"name":"desktop_snapshot","arguments":{**scope,**options}})
                    self.assertEqual(json.loads(call("tools/call",query))["error"]["code"],-32602)
                for command in ("list-apps","list-windows"):
                    name = "desktop_"+command.replace("-","_")
                    query = json.dumps({"name":name,"arguments":{"app":self.app}})
                    result = json.loads(call("tools/call",query))["result"]
                    self.assertFalse(result["isError"])
                    self.assertEqual(result["structuredContent"],json.loads(self.cli(self.binary,command,"--app",self.app)))
                for bad in ('{"app":42}','{"extra":true}','{"app":""}'):
                    params = '{"name":"desktop_list_windows","arguments":'+bad+'}'
                    self.assertEqual(json.loads(call("tools/call",params))["error"]["code"],-32602)
            finally:
                proc.stdin.close()
                proc.wait(timeout=6)
        self.assertEqual(proc.returncode,0)


class ScrollViewer(unittest.TestCase):
    def test_scroll_ancestor(self) -> None:
        self.exercise(Windows.binary)

    def test_scroll_ancestor_pin(self) -> None:
        self.exercise(Windows.pin)

    def test_directional(self) -> None:
        self.exercise(Windows.binary,True)

    def test_directional_pin(self) -> None:
        self.exercise(Windows.pin,True)

    def test_horizontal(self) -> None:
        self.exercise(Windows.binary,True,"horizontal")

    def test_horizontal_pin(self) -> None:
        self.exercise(Windows.pin,True,"horizontal")

    def test_partial_scroll(self) -> None:
        self.exercise(Windows.binary,True,"replace")

    def exercise(self, binary: Path, directional: bool = False, mode: str = "") -> None:
        with tempfile.TemporaryDirectory() as private:
            self.exercise_viewport(binary,directional,mode,Path(private,"rendered"))

    def exercise_viewport(self, binary: Path, directional: bool, mode: str, marker: Path) -> None:
        fixture_args = [mode] if mode else []
        with subprocess.Popen(["powershell.exe","-STA","-NoProfile","-NonInteractive","-File",
                               "tests/fixtures/scroll-window.ps1",marker,*fixture_args]) as fixture:
            try:
                # A cold PowerShell/WPF start can exceed the operation deadline.
                # Start measuring discovery only once both fixture windows exist.
                startup = time.monotonic()+45
                while not marker.exists():
                    self.assertIsNone(fixture.poll(),"Scroll fixture exited before rendering")
                    if time.monotonic() >= startup:
                        self.fail("PowerShell did not render the scroll fixture within 45 seconds")
                    time.sleep(.1)
                self.assertEqual(marker.read_text(encoding="ascii"),str(fixture.pid))

                def wait_for(title: str) -> Window:
                    until = time.monotonic()+10
                    while time.monotonic() < until:
                        self.assertIsNone(fixture.poll())
                        rows: list[Window] = json.loads(subprocess.check_output(
                            [Windows.binary,"list-windows","--app","powershell.exe"],timeout=6,creationflags=subprocess.CREATE_NO_WINDOW))["data"]
                        for row in rows:
                            if row["pid"]==fixture.pid and row["title"]==title:
                                return row
                        time.sleep(.1)
                    self.fail((title,[w["title"] for w in rows if w["pid"]==fixture.pid]))
                window = wait_for("Ferro viewport ready")
                scope = ["--app","powershell.exe","--window-id",window["id"]]
                user = ctypes.WinDLL("user32")
                user.GetForegroundWindow.restype = ctypes.c_void_p
                witness = wait_for("Ferro focus witness")
                focus = int(witness["id"][2:])
                until = time.monotonic()+4
                while user.GetForegroundWindow()!=focus and time.monotonic()<until:
                    time.sleep(.05)
                time.sleep(.6)
                self.assertEqual(user.GetForegroundWindow(),focus,("initial",window["id"]))
                before = wintypes.POINT()
                self.assertTrue(user.GetCursorPos(ctypes.byref(before)))
                if directional:
                    prefix = [binary,"--session","wpf-scroll"] if binary==Windows.binary else [binary]
                    def target() -> str:
                        found = subprocess.run([*prefix,"find",*scope,"--name","Records viewport","--exact","--first"],
                                               capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
                        self.assertEqual(found.returncode,0,found.stdout[:400])
                        ref = json.loads(found.stdout)["data"]["match"]["ref_id"]
                        self.assertIsInstance(ref,str,found.stdout[:400])
                        return str(ref)

                    token = target()
                    horizontal = mode=="horizontal"
                    forward,back = ("right","left") if horizontal else ("down","up")
                    wrong,reverse = ("down","up") if horizontal else ("right","left")
                    for flags,code in ((["--direction",wrong],"ACTION_FAILED"),(["--direction="+reverse],"ACTION_FAILED"),
                                       (["--amount","0"],"INVALID_ARGS"),(["--amount=1001"],"INVALID_ARGS")):
                        result = subprocess.run([*prefix,"scroll",token,*flags],capture_output=True,
                                                timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
                        self.assertNotEqual(result.returncode,0,result.stdout[:400])
                        error = json.loads(result.stdout)["error"]
                        self.assertEqual(error["code"],code,error)
                        if code=="ACTION_FAILED":
                            self.assertEqual(error["details"]["kind"],"axis_not_scrollable")
                            self.assertEqual(error["details"]["axis"],"vertical" if horizontal else "horizontal")
                    if binary==Windows.binary:
                        expired = subprocess.run([*prefix,"--headed","scroll",token,"--direction",forward,"--timeout-ms","0"],
                                                 timeout=10,creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True)
                        self.assertEqual(json.loads(expired.stdout)["error"]["code"],"TIMEOUT")
                        blocked = subprocess.run([*prefix,"scroll",token,"--direction",forward],capture_output=True,
                                                 timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)
                        self.assertEqual(json.loads(blocked.stdout)["error"]["code"],"POLICY_DENIED")
                    self.assertEqual(user.GetForegroundWindow(),focus)
                    self.assertEqual(wait_for("Ferro viewport ready")["id"],window["id"])
                    if mode=="replace":
                        partial = subprocess.run([*prefix,"--headed","scroll",token,"--amount","100"],
                                                 capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
                        self.assertEqual(partial.returncode,1,partial.stdout[:400])
                        error = json.loads(partial.stdout)["error"]
                        self.assertEqual(error["code"],"STALE_REF",error)
                        self.assertEqual(error["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
                        self.assertEqual(error["details"]["requested_steps"],100)
                        self.assertTrue(0 < error["details"]["completed_steps"] < 100)
                        self.assertTrue(error["details"]["action_may_have_completed"])
                        self.assertEqual(wait_for("Ferro viewport moving")["id"],window["id"])
                        return
                    for direction,state,edge in ((forward,"moving",False),(back,"ready",False),(back,"ready",True)):
                        token = target()
                        if binary==Windows.binary and direction==back:
                            request = json.dumps({"id":1,"jsonrpc":"2.0","method":"tools/call","params":{
                                "name":"desktop_scroll","arguments":{"direction":back,"amount":3,"ref_id":token}}})
                            result = subprocess.run([*prefix,"--headed","mcp"],input=(request+"\n").encode(),
                                                    capture_output=True,timeout=15,creationflags=subprocess.CREATE_NO_WINDOW)
                            reply = json.loads(result.stdout)
                            self.assertIn("result",reply,reply)
                            envelope = reply["result"]["structuredContent"]
                        else:
                            options = ["--headed"] if binary==Windows.binary else []
                            flags = [] if direction=="down" else ["--direction",direction,"--amount=3"]
                            result = subprocess.run([*prefix,*options,"scroll",token,*flags],capture_output=True,
                                                    timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
                            envelope = json.loads(result.stdout)
                        self.assertTrue(envelope["ok"],envelope)
                        receipt = envelope["data"]
                        self.assertEqual(receipt["action"],"scroll")
                        self.assertEqual(receipt["steps"][0]["label"],"ScrollPattern.Scroll")
                        self.assertEqual(receipt["disposition"]["retry"],"unsafe")
                        self.assertEqual(receipt["steps"][0]["mechanism"],"semantic_api")
                        self.assertEqual(receipt["steps"][0]["verified"],not edge,receipt)
                        self.assertEqual(receipt["disposition"]["delivery"],
                                         "delivered_unverified" if edge else "delivered_verified",receipt)
                        self.assertEqual(wait_for("Ferro viewport "+state)["id"],window["id"])
                        after = wintypes.POINT()
                        self.assertTrue(user.GetCursorPos(ctypes.byref(after)))
                        self.assertEqual((before.x,before.y),(after.x,after.y))
                    return
                for name,end in (("Last record","bottom"),("First record","ready")):
                    query = [binary,"find",*scope,"--name",name,"--exact","--first"]
                    found = subprocess.run(query,capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
                    self.assertEqual(found.returncode,0,found.stdout[:400])
                    token = json.loads(found.stdout)["data"]["match"]["ref_id"]
                    self.assertEqual(user.GetForegroundWindow(),focus,("before scroll",window["id"]))
                    args = ["scroll-to",token,"--timeout-ms=3000"]
                    options: list[str] = []
                    if binary == Windows.binary and end == "bottom":
                        refused = subprocess.run([binary,*args],capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
                        self.assertEqual(refused.returncode,1,refused.stdout[:320])
                        error = json.loads(refused.stdout)["error"]
                        self.assertEqual(error["code"],"POLICY_DENIED")
                        self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})
                        self.assertEqual(wait_for("Ferro viewport ready")["id"],window["id"])
                        self.assertEqual(user.GetForegroundWindow(),focus)
                        options = ["--headed"]
                    result = subprocess.run([binary,*options,*args],capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
                    self.assertEqual(result.returncode,0,result.stdout[:400])
                    receipt = json.loads(result.stdout)["data"]
                    self.assertEqual(receipt["steps"][0]["label"],"ScrollPattern")
                    self.assertTrue(receipt["steps"][0]["verified"])
                    self.assertEqual(receipt["steps"][0]["outcome"],"succeeded")
                    self.assertEqual(receipt["disposition"],{"delivery":"delivered_verified","retry":"unsafe"})
                    self.assertEqual(wait_for("Ferro viewport "+end)["id"],window["id"])
                    # SetScrollPercent on WPF brings the scrolled window forward.
                    focus = int(window["id"][2:])
                    self.assertEqual(user.GetForegroundWindow(),focus,("after scroll",window["id"]))
                    after = wintypes.POINT()
                    self.assertTrue(user.GetCursorPos(ctypes.byref(after)))
                    self.assertEqual((before.x,before.y),(after.x,after.y))
            finally:
                if fixture.poll() is None: fixture.terminate()
                fixture.wait(timeout=6)


class Browser(unittest.TestCase):
    def test_edge_accessibility(self) -> None:
        edge = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
        self.assertTrue(edge.is_file())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            fixture = Path(profile)/"catalog.html"
            fixture.write_text(Path("tests/fixtures/firefox.html").read_text(encoding="utf-8")+"""
                <script>
                const start = document.createElement("button")
                start.textContent = "Start policy"
                document.getElementById("scroller").prepend(start)
                let reached = false
                const witness = new IntersectionObserver(entries => {
                  for (const entry of entries) {
                    if (!entry.isIntersecting || entry.intersectionRatio < .99) continue
                    if (entry.target.id === 'returns') {
                      reached = true
                      document.title = 'Policy visible'
                    } else if (reached) document.title = 'Policy start'
                  }
                }, {threshold:[0,.99]})
                witness.observe(document.getElementById("returns"))
                witness.observe(start)
                const field = document.querySelector('input[aria-label="First name"]')
                let previous = field.value
                setInterval(() => {
                  if (previous === field.value) return
                  previous = field.value
                  document.title = previous === '' ? 'Field empty' : 'Field ' + previous
                }, 20)
                </script>
            """,encoding="utf-8")
            page = fixture.resolve().as_uri()
            process = subprocess.Popen([edge,"--user-data-dir="+profile,"--no-first-run","--disable-sync",
                                        "--disable-background-networking","--disable-default-apps",
                                        "--force-renderer-accessibility","--app="+page])
            try:
                deadline = time.monotonic()+20
                window: Window | None = None
                while time.monotonic()<deadline:
                    rows: list[Window] = json.loads(subprocess.check_output(
                        [Windows.binary,"list-windows","--app",edge.name],timeout=6))["data"]
                    window = next((w for w in rows if w["pid"]==process.pid and "Catalog" in w["title"]),None)
                    if window:
                        break
                    time.sleep(.25)
                if window is None:
                    self.fail("Edge did not open the local Catalog fixture")
                scope = ["--app",edge.name,"--window-id",window["id"]]
                user = ctypes.WinDLL("user32")
                user.GetForegroundWindow.restype = ctypes.c_void_p
                focus = user.GetForegroundWindow()
                before = wintypes.POINT()
                self.assertTrue(user.GetCursorPos(ctypes.byref(before)))
                for binary in (Windows.pin,Windows.binary):
                    with self.subTest(driver=binary.name):
                        waited = subprocess.run([binary,"wait","--app",edge.name,"--window","Catalog","--timeout","3500"],capture_output=True,timeout=10)
                        self.assertEqual(waited.returncode,0,waited.stdout[:400])
                        self.assertEqual(json.loads(waited.stdout)["data"]["window"]["id"],window["id"])
                        raw = subprocess.run([binary,"snapshot",*scope,"--include-bounds","--max-depth","40"],
                                             capture_output=True,timeout=18)
                        self.assertNotIn(b"private-test-marker",raw.stdout)
                        self.assertEqual(raw.returncode,0,raw.stdout[:350])
                        tree: Node = json.loads(raw.stdout)["data"]["tree"]
                        def collect(node: Node) -> list[Node]:
                            return [node]+[child for item in node.get("children",[]) for child in collect(item)]
                        nodes = collect(tree)
                        for name,role in (("Open receipt","link"),("Save order","button"),("Send updates","checkbox")):
                            matches = [n for n in nodes if n.get("name")==name and n["role"]==role]
                            self.assertEqual(len(matches),1,(name,role))
                            if role == "link":
                                descendants = collect(matches[0])[1:]
                                self.assertEqual([n["role"] for n in descendants if n.get("name")==name],["statictext"])
                            self.assertGreater(matches[0]["bounds"]["width"],0)
                        self.assertTrue(any(n["role"]=="document" and n.get("name")=="Catalog" for n in nodes))
                        self.assertTrue(any("secure" in n.get("states",[]) for n in nodes))
                        self.assertTrue(any("disabled" in n.get("states",[]) for n in nodes if n.get("name")=="Locked"))
                        result = subprocess.run([binary,"find",*scope,"--name","Open receipt","--exact","--first"],
                                                capture_output=True,timeout=18)
                        self.assertEqual(result.returncode,0,result.stdout[:300])
                        self.assertNotIn(b"private-test-marker",result.stdout)
                        found = json.loads(result.stdout)["data"]["match"]
                        self.assertEqual(found["role"],"link")
                        self.assertTrue(found["interactive"])
                        token = found["ref_id"]
                        live = json.loads(subprocess.check_output([binary,"get",token,"--property","bounds"],timeout=15))["data"]
                        self.assertTrue(live["live"])
                        self.assertGreater(live["value"]["width"],0)
                        self.assertEqual(user.GetForegroundWindow(),focus)
                        after = wintypes.POINT()
                        self.assertTrue(user.GetCursorPos(ctypes.byref(after)))
                        self.assertEqual((before.x,before.y),(after.x,after.y))
                def verify_page(expected: str) -> None:
                    after = wintypes.POINT()
                    until = time.monotonic()+3
                    while True:
                        observed = json.loads(subprocess.check_output([Windows.binary,"list-windows","--app",edge.name],timeout=6))["data"]
                        title = next(w["title"] for w in observed if w["id"]==window["id"])
                        if expected in title or time.monotonic()>until:
                            break
                        time.sleep(.05)
                    self.assertIn(expected,title)
                    self.assertEqual(user.GetForegroundWindow(),focus)
                    self.assertTrue(user.GetCursorPos(ctypes.byref(after)))
                    self.assertEqual((before.x,before.y),(after.x,after.y))

                # Check actual change events via the title in the isolated app.
                for binary,start in ((Windows.pin,0),(Windows.binary,2)):
                    with self.subTest(browser_driver=binary.name):
                        query = [binary,"find",*scope,"--role","checkbox","--name","Send updates","--first"]
                        ref = json.loads(subprocess.check_output(query,timeout=18))["data"]["match"]["ref_id"]
                        for cmd,expected in (("check",f"Checked {start+1}"),("check",f"Checked {start+1}"),
                                             ("uncheck",f"Unchecked {start+2}")):
                            result = subprocess.run([binary,cmd,ref],capture_output=True,timeout=18)
                            self.assertEqual(result.returncode,0,result.stdout[:350])
                            verify_page(expected)
                for binary,start in ((Windows.pin,4),(Windows.binary,6)):
                    with self.subTest(click_driver=binary.name):
                        for name,expected in (("Save order",f"Saved {start+1}"),("Open receipt",f"Receipt {start+2}")):
                            query = [binary,"find",*scope,"--name",name,"--exact","--first"]
                            ref = json.loads(subprocess.check_output(query,timeout=18))["data"]["match"]["ref_id"]
                            result = subprocess.run([binary,"click",ref],capture_output=True,timeout=18)
                            self.assertEqual(result.returncode,0,result.stdout[:350])
                            self.assertEqual(json.loads(result.stdout)["data"]["disposition"]["retry"],"unsafe")
                            verify_page(expected)
                for binary,start in ((Windows.pin,0),(Windows.binary,2)):
                    with self.subTest(disclosure_driver=binary.name):
                        query = [binary,"find",*scope,"--name","Shipping options","--exact","--first"]
                        ref = json.loads(subprocess.check_output(query,timeout=18))["data"]["match"]["ref_id"]
                        for cmd,expected in (("collapse",f"Collapsed {start+1}"),("collapse",f"Collapsed {start+1}"),("expand",f"Expanded {start+2}")):
                            result = subprocess.run([binary,cmd,ref],capture_output=True,timeout=18)
                            self.assertEqual(result.returncode,0,result.stdout[:500])
                            verify_page(expected)
                for binary in (Windows.pin,Windows.binary):
                    with self.subTest(field_driver=binary.name):
                        query = [binary,"find",*scope,"--name","First name","--exact","--first"]
                        ref = json.loads(subprocess.check_output(query,timeout=18))["data"]["match"]["ref_id"]
                        for args,expected in ((["set-value",ref,"Ferro Δ"],"Field Ferro Δ"),(["clear",ref],"Field empty")):
                            result = subprocess.run([binary,*args],capture_output=True,timeout=18)
                            self.assertEqual(result.returncode,0,result.stdout[:350])
                            verify_page(expected)
                for binary in (Windows.pin,Windows.binary):
                    with self.subTest(scroll_driver=binary.name):
                        for name,expected in (("Return policy","Policy visible"),("Start policy","Policy start")):
                            prefix = [binary,"--session","edge-scroll"]
                            query = [*prefix,"find",*scope,"--name",name,"--exact","--first"]
                            ref = json.loads(subprocess.check_output(query,timeout=18))["data"]["match"]["ref_id"]
                            if binary == Windows.binary and name == "Return policy":
                                request = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                                    "params":{"name":"desktop_scroll_to","arguments":{"ref_id":ref,"timeout_ms":3000}}})
                                raw_reply = subprocess.check_output([*prefix,"mcp"],input=(request+"\n").encode(),timeout=16)
                                self.assertIn("result",json.loads(raw_reply),raw_reply[:240])
                                reply = json.loads(raw_reply)["result"]["structuredContent"]
                            else:
                                result = subprocess.run([*prefix,"scroll-to",ref,"--timeout-ms","3000"],capture_output=True,timeout=16)
                                self.assertEqual(result.returncode,0,result.stdout[:350])
                                reply = json.loads(result.stdout)
                            self.assertTrue(reply["ok"],reply)
                            self.assertEqual(reply["data"]["disposition"],{"delivery":"delivered_verified","retry":"unsafe"})
                            self.assertEqual(reply["data"]["steps"],[{"label":"ScrollItemPattern.ScrollIntoView",
                                "mechanism":"semantic_api","outcome":"succeeded","verified":True}])
                            verify_page(expected)
            finally:
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=10)

if __name__ == "__main__":
    if sys.argv[1:2]==["--fixture"]:
        rich = "--styles" in sys.argv
        plain_range = "--plain-range" in sys.argv
        if rich or plain_range:
            rich_library = ctypes.WinDLL("Msftedit.dll")
            class CharacterFormat(ctypes.Structure):
                _fields_ = [("size",wintypes.UINT),("mask",wintypes.DWORD),("effects",wintypes.DWORD),
                            ("height",wintypes.LONG),("offset",wintypes.LONG),("color",wintypes.DWORD),
                            ("charset",ctypes.c_ubyte),("pitch",ctypes.c_ubyte),("face",ctypes.c_wchar*32)]
        mixed: dict[bytes,int] = {}
        root = tk.Tk()
        second = tk.Toplevel(root)
        for index,item in enumerate((root,second)):
            item.title(sys.argv[2+index])
            item.geometry(f"270x462+{32+index*300}+50")
            item.update_idletasks()
            create = ctypes.WinDLL("user32").CreateWindowExW
            create.restype = wintypes.HWND
            create.argtypes = [wintypes.DWORD,wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.DWORD,
                               ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.HWND,
                               wintypes.HMENU,wintypes.HINSTANCE,ctypes.c_void_p]
            controls = [("BUTTON","Save order" if index==0 else "Other window",0),
                        ("BUTTON","Unavailable",0x08000000),("STATIC","Passive status",0),
                        ("EDIT","secret-fixture",0x20),("STATIC","First name",0),("EDIT","Initial",0),
                        ("EDIT","Disabled",0x08000000),("EDIT","Locked",0x800),
                        ("BUTTON","Subscribe",3),("BUTTON","Locked option",0x08000003),
                        ("BUTTON","Mixed option",6),("BUTTON","Other mixed",6),("BUTTON","Revert",3),
                        ("COMBOBOX","",3)]
            if plain_range and index == 0:
                controls[5] = ("RICHEDIT50W","Initial",0)
            if rich and index == 0:
                controls[5] = ("RICHEDIT50W","Alpha Beta",0x0004)
            for row,(kind,label,style) in enumerate(controls):
                hwnd = create(0,kind,label,0x50000000|style,5,4+row*32,180,128 if kind=="COMBOBOX" else 28,item.winfo_id(),100+row,None,None)
                if not hwnd:
                    raise ctypes.WinError()
                if row==13:
                    user = ctypes.WinDLL("user32")
                    for option in ("A","B","C"):
                        user.SendMessageW(wintypes.HWND(hwnd),0x143,0,wintypes.LPCWSTR(option))
                    user.SendMessageW(wintypes.HWND(hwnd),0x14E,0,0)
                    if index==0:
                        combo = hwnd
                if row==0 and index==0:
                    save = hwnd
                if row==5 and index==0:
                    field = hwnd
                    if rich:
                        send = ctypes.WinDLL("user32").SendMessageW
                        send.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
                        send.restype = ctypes.c_ssize_t
                        send(hwnd,0x00B1,6,10)  # EM_SETSEL
                        fmt = CharacterFormat(ctypes.sizeof(CharacterFormat),0xC0000003,3,280,0,0xAB3412)
                        if not send(hwnd,0x0444,1,ctypes.addressof(fmt)):  # EM_SETCHARFORMAT, SCF_SELECTION
                            raise RuntimeError("Failed to format the selected range")
                        send(hwnd,0x00B1,0,0)
                if row==8 and index==0:
                    checkbox = hwnd
                if row==12 and index==0:
                    revert = hwnd
                if row in (10,11) and index==0:
                    mixed[str(100+row).encode()] = hwnd
                    ctypes.WinDLL("user32").SendMessageW(wintypes.HWND(hwnd),0xF1,2,0)
        # Count BN_CLICKED notifications at the parent, independently of UIA.
        common = ctypes.WinDLL("comctl32")
        callback_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t,wintypes.HWND,wintypes.UINT,
                                          wintypes.WPARAM,wintypes.LPARAM,ctypes.c_size_t,ctypes.c_size_t)
        common.DefSubclassProc.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
        common.DefSubclassProc.restype = ctypes.c_ssize_t
        events: list[int] = []
        # Only the disposable hosted runner can arm the fixture window.
        def refresh_empty_clipboard(window: int) -> bool:
            if os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("RUNNER_ENVIRONMENT")!="github-hosted":
                return False
            if not ui.OpenClipboard(wintypes.HWND(window)):
                return False
            try:
                return ui.CountClipboardFormats()==0 and bool(ui.EmptyClipboard())
            finally:
                ui.CloseClipboard()

        class ClipboardProbe:
            remaining: int = 0
            samples: int = 0
            armed: bool = False

        probe = ClipboardProbe()
        def arm_clipboard(changes: int) -> None:
            probe.armed = False
            if not refresh_empty_clipboard(root.winfo_id()):
                print("unavailable",ui.CountClipboardFormats(),ui.IsWindow(wintypes.HWND(root.winfo_id())),
                      os.environ.get("RUNNER_ENVIRONMENT"),flush=True)
                return
            probe.remaining = changes
            probe.samples = 0
            probe.armed = True
            print("armed",flush=True)

        def report_clipboard() -> None:
            probe.armed = False
            print(probe.samples,flush=True)

        @callback_type
        def notify(window: int, message: int, param: int, child: int, ident: int, data: int) -> int:
            if message==0 and probe.armed:
                probe.samples += 1
                if probe.remaining and refresh_empty_clipboard(window):
                    probe.remaining -= 1
            if message==0x111 and param==100 and child==save:
                events.append(child)
            if message==0x111 and param==108 and child==checkbox:
                events.append(child)
            if message==0x111 and param==112 and child==revert:
                events.append(child)
                ctypes.WinDLL("user32").SendMessageW(wintypes.HWND(child),0xF1,0,0)
            return int(common.DefSubclassProc(window,message,param,child))
        if not common.SetWindowSubclass(wintypes.HWND(root.winfo_id()),notify,1,0):
            raise ctypes.WinError()

        def report_focus() -> None:
            user = ctypes.WinDLL("user32")
            user.GetFocus.restype = wintypes.HWND
            print(user.GetDlgCtrlID(wintypes.HWND(user.GetFocus())),flush=True)

        ui = ctypes.WinDLL("user32",use_last_error=True)
        ui.GetParent.restype = wintypes.HWND
        owner_hwnd = wintypes.HWND(ui.GetParent(wintypes.HWND(root.winfo_id())))
        def popup() -> None:
            ui.CreatePopupMenu.restype = wintypes.HMENU
            popup_menu = wintypes.HMENU(ui.CreatePopupMenu())
            ui.AppendMenuW(popup_menu,0,1,"Print")
            try:
                ui.TrackPopupMenu(popup_menu,0x180,70,90,0,owner_hwnd,None)
            finally:
                ui.DestroyMenu(popup_menu)
        def modal() -> None:
            ui.MessageBoxW(owner_hwnd,"Fixture only","Ferro test confirmation",1)
        def close_surface() -> None:
            ui.GetWindow.restype = wintypes.HWND
            dialog = ui.GetWindow(owner_hwnd,6)
            if dialog and dialog != owner_hwnd.value and ui.GetParent(wintypes.HWND(dialog)) == owner_hwnd.value:
                ui.PostMessageW(wintypes.HWND(dialog),0x10,0,0)
            ui.PostMessageW(owner_hwnd,0x1F,0,0)

        def shell_classes() -> None:
            # Register process-local classes and show fixture windows without activation.
            class WindowClass(ctypes.Structure):
                _fields_ = [("style",wintypes.UINT),("proc",ctypes.c_void_p),
                            ("class_extra",ctypes.c_int),("window_extra",ctypes.c_int),
                            ("instance",wintypes.HINSTANCE),("icon",wintypes.HANDLE),
                            ("cursor",wintypes.HANDLE),("brush",wintypes.HANDLE),
                            ("menu",wintypes.LPCWSTR),("name",wintypes.LPCWSTR)]
            module = ctypes.WinDLL("kernel32").GetModuleHandleW
            module.restype = wintypes.HINSTANCE
            instance = wintypes.HINSTANCE(module(None))
            handles: list[int] = []
            for name in ("WorkerWindow","wOrKeRw","shell_TRAYwnd","SHELL_secondaryTRAYwnd"):
                spec = WindowClass(proc=ctypes.cast(ui.DefWindowProcW,ctypes.c_void_p),
                                   instance=instance,name=name)
                if not ui.RegisterClassW(ctypes.byref(spec)):
                    break
                handle = create(0x08000000,name,"",0x80000000,30,30,160,100,None,None,instance,None)
                if not handle:
                    break
                ui.ShowWindow(wintypes.HWND(handle),4)  # SW_SHOWNOACTIVATE
                handles.append(handle)
            print(json.dumps(handles),flush=True)

        def change_label() -> None:
            for raw in sys.stdin.buffer:
                request = raw.strip()
                if request in (b"clipboard-1",b"clipboard-2"):
                    root.after(0,arm_clipboard,int(request[-1:]))
                elif request==b"clipboard-status":
                    root.after(0,report_clipboard)
                elif request==b"shell-classes":
                    root.after(0,shell_classes)
                elif request==b"menu":
                    root.after(0,popup)
                elif request==b"sheet":
                    root.after(0,modal)
                elif request==b"dismiss":
                    close_surface()
                elif request==b"dropdown":
                    print(ctypes.WinDLL("user32").SendMessageW(wintypes.HWND(combo),0x157,0,0),flush=True)
                elif request==b"focus":
                    root.after(0,report_focus)
                elif request==b"events":
                    print(len(events),flush=True)
                elif request==b"read":
                    value = ctypes.create_unicode_buffer(512)
                    ctypes.WinDLL("user32").GetWindowTextW(wintypes.HWND(field),value,len(value))
                    print(json.dumps(value.value),flush=True)
                elif request==b"checked" or request in mixed:
                    control = checkbox if request==b"checked" else mixed[request]
                    print(ctypes.WinDLL("user32").SendMessageW(wintypes.HWND(control),0xF0,0,0),flush=True)
                elif request==b"hide":
                    second.withdraw()
                    root.withdraw()
                    print("hide",flush=True)
                elif request==b"show":
                    root.deiconify()
                    print("show",flush=True)
                elif request in (b"blank",b"spaces",b"unicode",b"owned",b"minimized",b"hidden"):
                    target = wintypes.HWND(ui.GetParent(wintypes.HWND(second.winfo_id())))
                    tool = wintypes.HWND(ui.GetParent(wintypes.HWND(palette.winfo_id())))
                    ui.SetWindowTextW(tool,"")
                    ui.SetWindowTextW(target,{b"spaces":"   ",b"unicode":"\u2003\u00a0"}.get(request,""))
                    ui.SetWindowLongPtrW(target,-8,owner_hwnd if request==b"owned" else wintypes.HWND())
                    if request in (b"minimized",b"hidden"):
                        ui.ShowWindow(target,7 if request==b"minimized" else 0)
                    print(json.dumps([target.value,tool.value]),flush=True)
                elif request==b"rename-window":
                    second.title("Renamed")
                    print("renamed-window",flush=True)
                elif request==b"close":
                    second.destroy()
                    print("closed",flush=True)
                elif request==b"edit":
                    result = ctypes.WinDLL("user32").SetWindowTextW(wintypes.HWND(field),"Updated café")
                    print("edited" if result else "failed",flush=True)
                elif request==b"rename":
                    result = ctypes.WinDLL("user32").SetWindowTextW(wintypes.HWND(save),"Changed")
                    print("renamed" if result else "failed",flush=True)
                else:
                    print("unsupported",flush=True)
        threading.Thread(target=change_label,daemon=True).start()
        hidden = tk.Toplevel(root)
        hidden.title("Hidden fixture")
        hidden.withdraw()
        palette = tk.Toplevel(root)
        palette.title("Tool fixture")
        palette.attributes("-toolwindow",True)
        root.after(300,lambda: print("ready",flush=True))
        root.mainloop()
    else:
        unittest.main()
