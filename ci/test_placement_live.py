"""Compare placement on one disposable macOS window in two legacy servers."""
import json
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
