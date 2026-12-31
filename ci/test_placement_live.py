"""Compare placement on one disposable macOS window in two legacy servers."""
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from typing import TypedDict

from inventory import AGENT, BUILD, CUA, FERRO, Probe, Tool, pinned
sys.path.insert(0,str(BUILD.parent / "tests"))
from fixture_app import Fixture, build_fixture
from test_browser import read_event
from test_interop import run_driver
from test_packed_apps import exchange


class Bounds(TypedDict):
    x: float
    y: float
    width: float
    height: float


class Window(TypedDict):
    window_id: int
    pid: int
    title: str
    bounds: Bounds


def windows(pid: int) -> dict[int,Bounds]:
    rows: list[Window] = json.loads(run_driver("call","list_windows",json.dumps({"pid":pid})))["windows"]
    return {row["window_id"]:row["bounds"] for row in rows if row["pid"]==pid and row["title"].startswith("Ferro ")}


def invoke(probe: Probe, pid: int, window: int, frame: Bounds, *flags: str) -> str:
    init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
            "capabilities":{},"clientInfo":{"name":"ferro-fixture","version":"1.0.0"}}}
    call = {"jsonrpc":"2.0","method":"tools/call","id":2,"params":{"name":"set_window_frame",
            "arguments":{"pid":pid,"window_id":window,**frame}}}
    lines = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
    replies = probe.run("mcp",*flags,"--legacy-mcp",stdin="\n".join(lines)+"\n")
    for line in replies.splitlines():
        reply = json.loads(line)
        if reply.get("id")==2:
            return json.dumps(reply["result"]["structuredContent"],sort_keys=True)
    raise AssertionError("No placement reply")


class LivePlacement(unittest.TestCase):
    def test_packed_focus(self) -> None:
        name = "FerroPackedFocus"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        ids = windows(app.pid)
        self.assertEqual(len(ids),2)
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            witness = Probe(AGENT,Path(directory))
            for binary in (CUA,FERRO):
                with self.subTest(driver=binary.name):
                    replies = {json.loads(line)["id"]:json.loads(line) for line in exchange(binary,app.pid,allow_focus=True)
                               if "id" in json.loads(line)}
                    text = replies[9]["result"]["content"][0]["text"]
                    apps = json.JSONDecoder().raw_decode(text.split("first: ",1)[1])[0]
                    target = next(row["window_id"] for row in apps if row["pid"]==app.pid)
                    self.assertIn(target,ids)
                    result = replies[4]["result"]
                    self.assertFalse(result.get("isError"),result["content"][0]["text"][:110])
                    rows = json.loads(witness.run("list-windows","--app",name))["data"]
                    self.assertEqual([w["id"] for w in rows if w["is_focused"]],[f"w-{target}"])

    def test_bring_to_front(self) -> None:
        pinned("deps/cuda-drivers")
        name = "FerroFrontScoped"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        first,second = sorted(windows(app.pid))
        init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                "capabilities":{},"clientInfo":{"name":"ferro-fixture","version":"1.0.0"}}}
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            home = Path(directory)
            witness = Probe(AGENT,home)
            for binary,flags in ((CUA,("--direct","--no-overlay")),(FERRO,())):
                for index,target in enumerate((first,first,second,None)):
                    with self.subTest(binary=binary.name,index=index):
                        args = {"pid":app.pid}
                        if target is not None:
                            args["window_id"] = target
                        call = {"jsonrpc":"2.0","method":"tools/call","id":2,"params":{
                                "name":"bring_to_front","arguments":args}}
                        lines = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
                        frames = Probe(binary,home).run("mcp",*flags,"--legacy-mcp",stdin="\n".join(lines)+"\n")
                        reply = next(json.loads(row) for row in frames.splitlines() if json.loads(row).get("id")==2)
                        data = reply["result"]["structuredContent"]
                        if target is None:
                            self.assertTrue(reply["result"]["isError"])
                            self.assertEqual(data["code"],"ambiguous_window_target")
                            self.assertEqual({w["window_id"] for w in data["candidates"]},{first,second})
                        else:
                            self.assertTrue(data["activated"])
                            self.assertTrue(data["exact_window_effect"]["verified"])
                            self.assertEqual(data["front_window_id"],target)
                            self.assertEqual(data["pid"],app.pid)
                            if index==1:
                                self.assertEqual(data["path"],"already_front")
                        rows = json.loads(witness.run("list-windows","--app",name))["data"]
                        self.assertEqual([w["id"] for w in rows if w["is_focused"]],[f"w-{target or second}"])
            probe = Probe(FERRO,home)
            wrong = json.dumps({"pid":os.getpid(),"window_id":first})
            denied = subprocess.run([FERRO,"call","bring_to_front",wrong],env={"PATH":os.defpath,"HOME":directory},
                                    cwd=home,capture_output=True,timeout=6)
            self.assertEqual(denied.returncode,1)
            self.assertEqual(json.loads(denied.stderr)["refusal"]["code"],"window_pid_mismatch")
            rows = json.loads(witness.run("list-windows","--app",name))["data"]
            self.assertEqual([w["id"] for w in rows if w["is_focused"]],[f"w-{second}"])
            probe.run("minimize","--app",name,"--window-id",f"w-{first}")
            data = json.loads(probe.run("call","bring_to_front",json.dumps({"pid":app.pid,"window_id":first})))
            self.assertTrue(data["unminimized"])
            self.assertEqual(data["front_window_id"],first)
            self.assertEqual(set(windows(app.pid)),{first,second})

    def test_focus_window(self) -> None:
        pinned("deps/agent-desktop")
        name = "FerroFocusComparison"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                "capabilities":{},"clientInfo":{"name":"ferro-fixture","version":"1.0.0"}}}
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            home = Path(directory)
            pin = Probe(AGENT,home)
            rows = json.loads(pin.run("list-windows","--app",name))["data"]
            self.assertEqual(len(rows),2)
            one = next(row["id"] for row in rows if "One" in row["title"])
            two = next(row["id"] for row in rows if "Two" in row["title"])
            ambiguity: list[str] = []
            for binary in (AGENT,FERRO):
                result = subprocess.run([binary,"focus-window","--app",name],cwd=home,
                    env={"PATH":os.defpath,"HOME":directory,"DO_NOT_TRACK":"1"},
                    capture_output=True,text=True,timeout=10)
                self.assertEqual(result.returncode,1)
                problem = json.loads(result.stdout)
                self.assertEqual(problem["error"]["code"],"AMBIGUOUS_TARGET")
                ambiguity.append(json.dumps(problem,sort_keys=True))
            self.assertEqual(ambiguity[0],ambiguity[1])
            baseline: list[str] = []
            for binary in (AGENT,FERRO):
                probe = Probe(binary,home)
                replies: list[str] = []
                for use_mcp in (False,True):
                    for args,expected in (({"app":name,"title":"One"},one),
                                          ({"window_id":two,"title":"One"},two),
                                          ({"app":name},two)):
                        if use_mcp:
                            call = {"jsonrpc":"2.0","method":"tools/call","id":2,"params":{
                                "name":"desktop_focus_window","arguments":args}}
                            lines = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
                            frames = probe.run("mcp",stdin="\n".join(lines)+"\n")
                            payload = next(json.loads(row) for row in frames.splitlines() if json.loads(row).get("id")==2)
                            response = payload["result"]["structuredContent"]
                        else:
                            flags = [part for key,value in args.items() for part in ("--"+key.replace("_","-"),value)]
                            response = json.loads(probe.run("focus-window",*flags))
                        self.assertEqual(response["data"]["focused"]["id"],expected)
                        current = json.loads(pin.run("list-windows","--app",name))["data"]
                        self.assertEqual([row["id"] for row in current if row["is_focused"]],[expected])
                        replies.append(json.dumps(response,sort_keys=True))
                if binary == AGENT:
                    baseline = replies
                else:
                    self.assertEqual(replies,baseline)

    def test_agent_commands(self) -> None:
        pinned("deps/agent-desktop")
        name = "FerroAgentPlacement"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        start = windows(app.pid)
        self.assertEqual(len(start),2)
        target, sibling = sorted(start)
        window = f"w-{target}"
        frame = start[target]
        init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                "capabilities":{},"clientInfo":{"name":"ferro-fixture","version":"1.0.0"}}}
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            for command,keys in (("move-window",("x","y")),("resize-window",("width","height"))):
                baseline: list[str] = []
                for binary in (AGENT,FERRO):
                    probe = Probe(binary,Path(directory))
                    updated = frame.copy()
                    if command=="move-window":
                        updated["x"] += 8
                        updated["y"] += 12
                    else:
                        updated["width"] += 6
                        updated["height"] += 9
                    values = {key:float(frame[key]) for key in keys}
                    flags = [f"--{key}={updated[key]}" for key in keys]
                    result = json.loads(probe.run(command,"--app",name,"--window-id",window,*flags))
                    self.assertTrue(result["ok"])
                    self.assertEqual(windows(app.pid),{target:updated,sibling:start[sibling]})
                    call = {"jsonrpc":"2.0","method":"tools/call","id":2,"params":{
                        "name":"desktop_"+command.replace("-","_"),"arguments":{"window_id":window,**values}}}
                    lines = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
                    replies = probe.run("mcp",stdin="\n".join(lines)+"\n")
                    reply = next(json.loads(row) for row in replies.splitlines() if json.loads(row).get("id")==2)
                    self.assertEqual(windows(app.pid),start)
                    pair = [json.dumps(item,sort_keys=True) for item in (result,reply["result"]["structuredContent"])]
                    if binary==AGENT:
                        baseline = pair
                    else:
                        self.assertEqual(pair,baseline)

    def test_agent_window_state(self) -> None:
        pinned("deps/agent-desktop")
        name = "FerroAgentState"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        start = windows(app.pid)
        target,sibling = sorted(start)
        window = f"w-{target}"
        init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                "capabilities":{},"clientInfo":{"name":"ferro-fixture","version":"1.0.0"}}}
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            baseline: list[str] = []
            for binary in (AGENT,FERRO):
                probe = Probe(binary,Path(directory))
                results: list[str] = []
                for mcp in (False,True):
                    for command in ("minimize","restore","maximize"):
                        if mcp:
                            call = {"jsonrpc":"2.0","method":"tools/call","id":2,"params":{
                                "name":"desktop_"+command,"arguments":{"window_id":window}}}
                            lines = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
                            replies = probe.run("mcp",stdin="\n".join(lines)+"\n")
                            reply = next(json.loads(row) for row in replies.splitlines() if json.loads(row).get("id")==2)
                            result = reply["result"]["structuredContent"]
                        else:
                            result = json.loads(probe.run(command,"--app",name,"--window-id",window))
                        self.assertTrue(result["ok"],result)
                        self.assertEqual(result["data"]["target"]["id"],window)
                        results.append(json.dumps(result,sort_keys=True))
                        if binary==FERRO and command=="minimize":
                            with self.assertRaises(RuntimeError):
                                probe.run("restore","--app","NoSuchFerroApp","--window-id",window)
                            self.assertEqual(windows(app.pid)[sibling],start[sibling])
                        self.assertEqual(windows(app.pid)[sibling],start[sibling])
                    enlarged = windows(app.pid)[target]
                    self.assertGreater(enlarged["width"],start[target]["width"])
                    self.assertGreater(enlarged["height"],start[target]["height"])
                    results.append(json.dumps(enlarged,sort_keys=True))
                    for op,keys in (("move-window",("x","y")),("resize-window",("width","height"))):
                        probe.run(op,"--app",name,"--window-id",window,*[f"--{k}={start[target][k]}" for k in keys])
                    self.assertEqual(windows(app.pid),start)
                if binary==AGENT:
                    baseline = results
                else:
                    self.assertEqual(results,baseline)

    def test_agent_minimized_inventory(self) -> None:
        pinned("deps/agent-desktop")
        name = "FerroScopedInventory"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        target,sibling = sorted(windows(app.pid))
        window = f"w-{target}"
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            reference = Probe(AGENT,Path(directory))
            local = Probe(FERRO,Path(directory))

            def check_rows() -> None:
                expected = json.loads(reference.run("list-windows","--app",name))["data"]
                self.assertEqual({item["pid"] for item in expected},{app.pid})
                actual = json.loads(local.run("list-windows","--app",name))["data"]
                self.assertEqual(actual,expected)
                call = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                        "params":{"name":"desktop_list_windows","arguments":{"app":name}}}
                reply = json.loads(local.run("mcp",stdin=json.dumps(call)+"\n"))
                self.assertEqual(reply["result"]["structuredContent"]["data"],expected)

            check_rows()
            reference.run("minimize","--app",name,"--window-id",window)
            try:
                check_rows()
            finally:
                reference.run("restore","--app",name,"--window-id",window)
            check_rows()
            app.lease.with_suffix(".hide").touch()
            self.assertEqual(read_event(app),"hidden")
            check_rows()

    def test_embedded_activation(self) -> None:
        from test_cua_sdk import LIBRARY, PIN, ROOT, UPSTREAM, client
        pinned("deps/cuda-drivers")
        name = "FerroSdkForeground"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        first,second = sorted(windows(app.pid))
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            witness = Probe(AGENT,Path(directory))
            def focused() -> list[str]:
                rows = json.loads(witness.run("list-windows","--app",name))["data"]
                return [str(w["id"]) for w in rows if w["is_focused"]]
            for library,header in ((UPSTREAM,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")):
                for mode,target,other in (("direct",first,second),("session",second,first)):
                    with self.subTest(mode=mode,library=library.name,header=header.name):
                        args = {"pid":app.pid,"window_id":target}
                        wrong = {"pid":app.pid,"window_id":other}
                        requests = ("activate",mode,json.dumps(args),json.dumps({**wrong,"session":"wrong"}),
                                    json.dumps({**wrong,"session":"frame-test"}))
                        live,substitution,bare = map(json.loads,client("cua_frame.c",header,library,requests))
                        self.assertFalse(live.get("isError",False),live)
                        facts = live["structuredContent"]
                        self.assertTrue(facts["activated"])
                        self.assertEqual(facts["front_window_id"],target)
                        self.assertTrue(facts["exact_window_effect"]["verified"])
                        for refusal in (substitution,bare):
                            self.assertEqual(refusal["structuredContent"]["refusal"]["code"],"permission_denied")
                        self.assertEqual(focused(),[f"w-{target}"])
            restricted = json.dumps({"pid":app.pid,"window_id":first})
            denied, = client("cua_frame.c",ROOT/"embedded",LIBRARY,("activate","restricted",restricted),bounded=True)
            self.assertEqual(json.loads(denied)["structuredContent"]["refusal"]["code"],"permission_denied")
            self.assertEqual(focused(),[f"w-{second}"])

    def test_embedded_frame(self) -> None:
        from test_cua_sdk import LIBRARY, PIN, ROOT, UPSTREAM, client
        pinned("deps/cuda-drivers")
        app = Fixture(build_fixture("FerroSdkPlacement","tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        start = windows(app.pid)
        target,sibling = sorted(start)
        restricted = json.dumps({"pid":app.pid,"window_id":target,**start[target],"x":start[target]["x"]+11})
        denied, = client("cua_frame.c",ROOT/"embedded",LIBRARY,("restricted",restricted),bounded=True)
        self.assertEqual(json.loads(denied)["structuredContent"]["refusal"]["code"],"permission_denied")
        self.assertEqual(windows(app.pid),start)
        for mode in ("direct","session"):
            expected: list[str] = []
            for library,header in ((UPSTREAM,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")):
                with self.subTest(mode=mode,library=library.name,header=header.name):
                    before = windows(app.pid)
                    wanted = before[target].copy()
                    wanted["x"] += 9
                    wanted["width"] += 7
                    request = {"pid":app.pid,"window_id":target,**wanted}
                    denied = {"pid":app.pid,"window_id":target,**before[target]}
                    args = (mode,json.dumps(request),json.dumps({**denied,"session":"wrong"}),
                            json.dumps({**denied,"pid":app.pid+1}))
                    results = client("cua_frame.c",header,library,args)
                    self.assertEqual(len(results),3)
                    move,substitution,wrong_pid = map(json.loads,results)
                    self.assertFalse(move.get("isError",False),move)
                    self.assertEqual(move["structuredContent"]["effect"],"confirmed")
                    self.assertEqual(substitution["structuredContent"]["refusal"]["code"],"permission_denied")
                    self.assertTrue(wrong_pid["isError"],wrong_pid)
                    self.assertEqual(windows(app.pid),{target:wanted,sibling:start[sibling]})
                    observed = [json.dumps(reply,sort_keys=True) for reply in (move,substitution,wrong_pid)]
                    if library==UPSTREAM:
                        expected = observed
                    else:
                        self.assertEqual(observed,expected)

    def test_window_inventory_deadline(self) -> None:
        pinned("deps/agent-desktop")
        name = "FerroInventoryDeadline"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        self.compare_deadlines(name,"list-windows")

    def test_app_inventory_deadline(self) -> None:
        pinned("deps/agent-desktop")
        self.compare_deadlines("FerroMissingInventoryFixture89","list-apps")
        name = "FerroAppsDeadline"
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        self.compare_deadlines(name,"list-apps",app.pid)

    def test_traversal_deadline(self) -> None:
        pinned("deps/agent-desktop")
        for command in ("snapshot","find"):
            self.compare_deadlines("AbsentTraversalFixture",command)

    def compare_deadlines(self, name: str, command: str, pid: int | None = None) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            pin = Probe(AGENT,Path(directory))
            local = Probe(FERRO,Path(directory))
            limits = (0,86400001) if command in ("snapshot","find") else (5000,0,86400001)
            for limit in limits:
                flags = [command,"--app",name,"--timeout-ms",str(limit)]
                expected: list[str] = []
                for probe in (pin,local):
                    env = {"PATH":os.defpath,"HOME":directory,"DO_NOT_TRACK":"1","NO_COLOR":"1"}
                    result = subprocess.run([probe.binary,*flags],cwd=directory,env=env,
                                            capture_output=True,text=True,timeout=8)
                    self.assertEqual(result.returncode,0 if limit==5000 else 1,result.stderr[:170])
                    payload = json.loads(result.stdout)
                    if command=="list-apps" and limit==5000:
                        self.assertEqual([row["pid"] for row in payload["data"]["apps"]],[] if pid is None else [pid])
                    call = {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"desktop_"+command.replace("-","_"),
                            "arguments":{"app":name,"timeout_ms":limit}}}
                    init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                            "capabilities":{},"clientInfo":{"name":"ferro-fixture","version":"1"}}}
                    lines = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
                    replies = probe.run("mcp",stdin="\n".join(lines)+"\n")
                    reply = next(json.loads(row) for row in replies.splitlines() if json.loads(row).get("id")==2)
                    self.assertIn("result",reply,reply)
                    pair = [json.dumps(item,sort_keys=True) for item in (payload,reply["result"]["structuredContent"])]
                    if probe==pin:
                        expected = pair
                    else:
                        self.assertEqual(pair,expected)

    def test_global_fixture_inventory(self) -> None:
        pinned("deps/agent-desktop")
        app = Fixture(build_fixture("FerroGlobalInventory","tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        target,sibling = sorted(windows(app.pid))
        # Keep only the two owned rows. Never log or persist the desktop list.
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            def owned(binary: Path) -> list[str]:
                result = subprocess.run([binary,"list-windows"],cwd=directory,
                    env={"HOME":directory,"PATH":os.defpath,"DO_NOT_TRACK":"1"},stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,timeout=10)
                self.assertEqual(result.returncode,0,binary.name)
                items = json.loads(result.stdout)["data"]
                return [json.dumps(item,sort_keys=True) for item in items if item["pid"]==app.pid]

            expected = owned(AGENT)
            self.assertEqual({json.loads(item)["id"] for item in expected},{f"w-{target}",f"w-{sibling}"})
            self.assertEqual(owned(FERRO),expected)
            init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                    "capabilities":{},"clientInfo":{"name":"ferro-fixture","version":"1"}}}
            call = {"jsonrpc":"2.0","id":2,"method":"tools/call",
                    "params":{"name":"desktop_list_windows","arguments":{}}}
            lines = [json.dumps(init),'{"jsonrpc":"2.0","method":"notifications/initialized"}',json.dumps(call)]
            for binary in (AGENT,FERRO):
                replies = Probe(binary,Path(directory)).run("mcp",stdin="\n".join(lines)+"\n")
                reply = next(json.loads(row) for row in replies.splitlines() if json.loads(row).get("id")==2)
                items = reply["result"]["structuredContent"]["data"]
                self.assertEqual([json.dumps(item,sort_keys=True) for item in items if item["pid"]==app.pid],expected)

    def test_schema(self) -> None:
        pinned("deps/cuda-drivers")
        def placement(tools: tuple[Tool,...]) -> Tool:
            return next(tool for tool in tools if tool.name=="set_window_frame")
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            reference = Probe(CUA,Path(directory))
            local = Probe(FERRO,Path(directory))
            expected = placement(reference.discover("--direct","--no-overlay","--legacy-mcp"))
            self.assertEqual(placement(local.discover()),expected)
            self.assertEqual(placement(local.discover("--legacy-mcp")),expected)

    def test_placement(self) -> None:
        pinned("deps/cuda-drivers")
        app = Fixture(build_fixture("FerroPlacementComparison","tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(app.close)
        self.assertEqual(read_event(app),"ready")
        start = windows(app.pid)
        self.assertEqual(len(start),2)
        target, sibling = sorted(start)
        changed = start[target].copy()
        changed["width"] += 18
        changed["x"] += 14
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            reference = Probe(CUA,Path(directory))
            local = Probe(FERRO,Path(directory))
            near = start[target].copy()
            near["x"] += 1
            near["width"] += 1
            expected_near = invoke(reference,app.pid,target,near,"--direct","--no-overlay")
            after_near = windows(app.pid)
            invoke(reference,app.pid,target,start[target],"--direct","--no-overlay")
            self.assertEqual(windows(app.pid),start)
            actual_near = invoke(local,app.pid,target,near)
            self.assertEqual(windows(app.pid),after_near)
            self.assertEqual(actual_near,expected_near)
            for frame in (changed, start[target]):
                baseline = windows(app.pid)
                expected = invoke(reference,app.pid,target,frame,"--direct","--no-overlay")
                self.assertEqual(windows(app.pid),{target:frame,sibling:start[sibling]})
                invoke(reference,app.pid,target,baseline[target],"--direct","--no-overlay")
                self.assertEqual(windows(app.pid),baseline)
                actual = invoke(local,app.pid,target,frame)
                self.assertEqual(windows(app.pid),{target:frame,sibling:start[sibling]})
                self.assertEqual(actual,expected)


if __name__=="__main__":
    unittest.main()
