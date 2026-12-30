"""Compare the packed apps contract using a private fixture and isolated homes."""
import json
import os
from pathlib import Path
import platform
import subprocess
import selectors
import shutil
import tempfile
import unittest
import uuid
from fixture_app import Fixture, build_fixture
from test_interop import BINARY

PIN = Path(".build/cua-pin/libs/cua-driver/rust/target/debug/cua-driver")


def exchange(binary: Path, pid: int, *, allow_focus: bool = False, launch: str = "", preselect: bool = False,
             applications_home: Path | None = None) -> list[str]:
    flags = ["--direct", "--no-overlay"] if binary.resolve() == PIN.resolve() else ["--packed-mcp"]
    args = [{"select":str(pid)}, {"select":pid,"launch":"Never launch this"},
            {"select":pid,"focus":True}, {"select":pid}, {"select":0}, {}]
    if allow_focus:
        flags.append("--allow-foreground")
        args = [{"focus":True},{"select":pid,"focus":True}]
    if launch:
        args = [{"select":pid} if preselect else {"launch":"  "},{"launch":launch},{"launch":launch,"focus":True},{}]
    frames = [json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
        "protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}}),
        json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"}),
        json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})]
    frames.append(json.dumps({"jsonrpc":"2.0","id":9,"method":"tools/call",
        "params":{"name":"apps","arguments":{}}}))
    frames.extend(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
        "params":{"name":"apps","arguments":a}}) for i,a in enumerate(args,3))
    with tempfile.TemporaryDirectory(dir=".build") as home:
        env = {"HOME":os.path.abspath(applications_home or home),"PATH":os.defpath,"CUA_HOME":os.path.abspath(home+"/.cua"),
               "CUA_TELEMETRY":"0","DO_NOT_TRACK":"1"}
        with subprocess.Popen([binary.resolve(),"mcp",*flags], stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, text=True, stderr=subprocess.DEVNULL, env=env, cwd=home) as proc:
            assert proc.stdin and proc.stdout
            responses: list[str] = []
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(proc.stdout, selectors.EVENT_READ)
                    for frame in frames:
                        proc.stdin.write(frame+"\n")
                        proc.stdin.flush()
                        if "id" not in json.loads(frame):
                            continue
                        if not selector.select(12):
                            raise AssertionError("packed MCP response timed out")
                        line = proc.stdout.readline()
                        if not line:
                            raise AssertionError(f"{binary.name} rejected packed MCP")
                        responses.append(line)
                proc.stdin.close()
                proc.wait(timeout=6)
                return responses
            finally:
                if proc.poll() is None:
                    proc.kill()


@unittest.skipUnless(platform.system()=="Darwin","macOS window fixture")
class PackedApps(unittest.TestCase):
    def test_select(self) -> None:
        app = Fixture(build_fixture("FerroWindowFixture","tests/fixtures/Windows.swift"))
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
        for binary in (PIN,BINARY):
            if binary == PIN and not PIN.exists():
                continue
            with self.subTest(driver=binary.name):
                replies = {json.loads(line)["id"]: json.loads(line) for line in exchange(binary,app.pid)
                           if "id" in json.loads(line)}
                self.assertIn("apps",[t["name"] for t in replies[2]["result"]["tools"]])
                self.assertEqual(replies[3]["error"]["code"],-32602)
                def message(index: int) -> str:
                    return str(replies[index]["result"]["content"][0]["text"])
                self.assertTrue("Selected: none." in message(9))
                rows = json.JSONDecoder().raw_decode(message(9).split("first: ",1)[1])[0]
                matching = [row for row in rows if row["pid"]==app.pid]
                self.assertEqual(len(matching),1)
                windows = matching[0]["windows"]
                self.assertGreaterEqual(len(windows),2)
                self.assertEqual([w["window_id"] for w in windows if w["front"]],[matching[0]["window_id"]])
                self.assertEqual(message(4),"use either select or launch")
                self.assertTrue(message(5).startswith("Window focus is disabled"))
                self.assertIn(f"(pid {app.pid})",message(6))
                self.assertTrue(replies[7]["result"]["isError"])
                self.assertTrue(f"Selected: {app.pid}." in message(8))
                if binary == BINARY:
                    self.assertEqual(len(replies[2]["result"]["tools"]),1)
                    initial = next(json.loads(line) for line in exchange(binary,app.pid) if json.loads(line).get("id")==9)
                    self.assertTrue("Selected: none." in initial["result"]["content"][0]["text"])

    def test_launch_existing(self) -> None:
        name = "FerroLaunch" + uuid.uuid4().hex[:12]
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"))
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
        for identity in (name, "dev.ferro.tests."+name.lower()):
            with self.subTest(identity=identity):
                replies = {json.loads(line)["id"]:json.loads(line) for line in exchange(BINARY,app.pid,launch=identity)}
                self.assertEqual(replies[3]["result"]["content"][0]["text"],"empty app name")
                self.assertIn(f"(pid {app.pid})",replies[4]["result"]["content"][0]["text"])
                self.assertTrue(replies[5]["result"]["isError"])
                self.assertTrue(f"Selected: {app.pid}." in replies[6]["result"]["content"][0]["text"])
                properties = replies[2]["result"]["tools"][0]["inputSchema"]["properties"]
                self.assertEqual(properties["launch"]["minLength"],1)

    def test_debugging_refusal_retains_selection(self) -> None:
        name = "FerroPolicy"+uuid.uuid4().hex[:12]
        bundle = build_fixture(name,"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        app = Fixture(bundle)
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            for switch in ("--REMOTE-DEBUGGING-PIPE","--remote-debugging-port=0"):
                with self.subTest(driver=driver.name,switch=switch):
                    lines = exchange(driver,app.pid,launch=name+" "+switch,preselect=True)
                    results = {json.loads(line)["id"]:json.loads(line)["result"] for line in lines
                               if "id" in json.loads(line)}
                    self.assertIn(f"(pid {app.pid})",results[3]["content"][0]["text"])
                    self.assertTrue(results[4]["isError"])
                    self.assertIn("remote-debugging",results[4]["content"][0]["text"].lower())
                    self.assertTrue(results[5]["isError"])
                    self.assertTrue(f"Selected: {app.pid}." in results[6]["content"][0]["text"])

    def test_duplicate_bundle(self) -> None:
        name = "FerroTwin"+uuid.uuid4().hex[:12]
        bundle = build_fixture(name,"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        pids: list[int] = []
        for _ in range(2):
            app = Fixture(bundle)
            self.addCleanup(app.close)
            with selectors.DefaultSelector() as selector:
                selector.register(app.stdout,selectors.EVENT_READ)
                self.assertTrue(selector.select(5))
                self.assertEqual(app.stdout.readline().strip(),"ready")
            pids.append(app.pid)
        self.assertNotEqual(pids[0],pids[1])
        for binary in (PIN,BINARY):
            if binary == PIN and not PIN.exists():
                continue
            for target in (name,"dev.ferro.tests."+name.lower()):
                with self.subTest(driver=binary.name,target=target):
                    replies = {json.loads(line)["id"]:json.loads(line)["result"] for line in
                               exchange(binary,pids[1],launch=target,preselect=True) if "id" in json.loads(line)}
                    self.assertIn(f"(pid {pids[1]})",replies[3]["content"][0]["text"])
                    result = replies[4]
                    if target == name:
                        self.assertTrue(result.get("isError"))
                        selected = pids[1]
                    else:
                        message = result["content"][0]["text"]
                        self.assertFalse(result.get("isError"),message[:140])
                        selected = int(message.split("(pid ")[1].split(")")[0])
                        self.assertIn(selected,pids)
                    self.assertTrue(replies[5]["isError"])
                    self.assertTrue(f"Selected: {selected}." in replies[6]["content"][0]["text"])

        # A third process at another path makes the bundle ID ambiguous again.
        with tempfile.TemporaryDirectory(dir=".build") as folder:
            copy = Path(folder).resolve()/bundle.name
            shutil.copytree(bundle,copy)
            third = Fixture(copy)
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(third.stdout,selectors.EVENT_READ)
                    self.assertTrue(selector.select(5))
                    self.assertEqual(third.stdout.readline().strip(),"ready")
                rows = exchange(BINARY,pids[1],launch="dev.ferro.tests."+name.lower(),preselect=True)
                results = {json.loads(line)["id"]:json.loads(line)["result"] for line in rows if "id" in json.loads(line)}
                self.assertTrue(results[4]["isError"])
                self.assertTrue(f"Selected: {pids[1]}." in results[6]["content"][0]["text"])
            finally:
                third.close()

    def test_focus_requires_selection(self) -> None:
        for binary in (PIN,BINARY):
            if binary == PIN and not PIN.exists():
                continue
            with self.subTest(driver=binary.name):
                replies = {json.loads(line)["id"]:json.loads(line) for line in exchange(binary,0,allow_focus=True)
                           if "id" in json.loads(line)}
                self.assertEqual(replies[3]["result"]["content"][0]["text"],"focus requires select or launch")
                self.assertTrue(replies[4]["result"]["isError"])

    def test_focus_grant_scope(self) -> None:
        for flags in (["--allow-foreground"],["--packed-mcp","--foreground"],
                      ["--packed-mcp","--allow-foreground","--headed"]):
            result = subprocess.run([BINARY,"mcp",*flags],input="",text=True,capture_output=True,timeout=5)
            self.assertNotEqual(result.returncode,0)
        for flags in ([],["--allow-foreground"]):
            frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                "name":"desktop_mouse_down","arguments":{}}})
            reply = subprocess.check_output([BINARY,"mcp","--packed-mcp",*flags],
                                            input=frame+"\n",text=True,timeout=5)
            self.assertEqual(json.loads(reply)["error"]["code"],-32602)

    def test_packed_refusals(self) -> None:
        invalid = ['{"select":1,"select":2}', '{"focus":0}', '{"extra":true}',
                   '{"select":4294967296}', '[]', '{"select":-1}', '{"select":1.2}']
        frames = ['{"jsonrpc":"2.0","id":%d,"method":"tools/call","params":{"name":"apps","arguments":%s}}' %
                  (index,args) for index,args in enumerate(invalid)]
        frames.append(json.dumps({"jsonrpc":"2.0","id":100,"method":"tools/call",
                                  "params":{"name":"desktop_list_apps","arguments":{}}}))
        result = subprocess.run([BINARY,"mcp","--packed-mcp"],text=True,input="\n".join(frames)+"\n",
                                capture_output=True,check=True,timeout=8)
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([reply["id"] for reply in replies],[*range(len(invalid)),100])
        self.assertEqual([reply["error"]["code"] for reply in replies],[-32602]*len(frames))
