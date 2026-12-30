"""Check Cua window placement without sending input to other applications."""
import contextlib
import json
from pathlib import Path
import sqlite3
import subprocess
import unittest

from fixture_app import Fixture, build_fixture
from test_browser import read_event
from test_interop import BINARY, run_driver


class Placement(unittest.TestCase):
    def test_focus_window_protocol(self) -> None:
        app = "FerroNoSuchWindow97"
        request = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_focus_window"}}
        for args,code in (({"app":app},"APP_NOT_FOUND"),({"window_id":"w-4294967294"},"WINDOW_NOT_FOUND"),
                          ({"app":app,"title":"Example"},"APP_NOT_FOUND"),({},"INVALID_ARGS")):
            with self.subTest(args=args):
                flags = [part for key,value in args.items() for part in ("--"+key.replace("_","-"),value)]
                proc = subprocess.run([BINARY,"focus-window",*flags],capture_output=True,text=True,timeout=10)
                self.assertEqual(proc.returncode,1)
                cli = json.loads(proc.stdout)
                self.assertEqual(cli["command"],"focus-window")
                self.assertEqual(cli["error"]["code"],code)
                request["params"]["arguments"] = args
                reply = json.loads(run_driver("mcp",stdin=json.dumps(request)+"\n"))["result"]
                self.assertEqual(reply["structuredContent"],cli)
        for params in ({"app":app,"title":42},{"app":app,"window_id":""},{"app":app,"pid":1}):
            request["params"]["arguments"] = params
            answer = json.loads(run_driver("mcp",stdin=json.dumps(request)+"\n"))["result"]["structuredContent"]
            self.assertEqual(answer["error"]["code"],"INVALID_ARGS")
        duplicate = subprocess.run([BINARY,"focus-window","--app",app,"--app",app],capture_output=True,timeout=10)
        self.assertEqual(json.loads(duplicate.stdout)["error"]["code"],"INVALID_ARGS")
        page = json.loads(run_driver("help","focus-window","--json"))["commands"][0]
        self.assertIn("--title",page["usage"])
        self.assertEqual(set(page["input_schema"]["properties"]),{"app","window_id","title"})

    def test_agent_catalog(self) -> None:
        request = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/list"})
        tools = json.loads(run_driver("mcp",stdin=request+"\n"))["result"]["tools"]
        for name, fields in (("desktop_move_window",["x","y"]),("desktop_resize_window",["width","height"])):
            rows = [row["inputSchema"] for row in tools if row["name"]==name]
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["required"],fields)
            self.assertEqual(set(rows[0]["properties"]),{"app","window_id",*fields})
            self.assertFalse(rows[0]["additionalProperties"])

        for action in ("minimize","maximize","restore"):
            schema, = [t["inputSchema"] for t in tools if t["name"]=="desktop_"+action]
            self.assertEqual(set(schema["properties"]),{"app","window_id"})
            self.assertFalse(schema["additionalProperties"])
            self.assertFalse(schema.get("required"))

    def test_agent_geometry(self) -> None:
        name = "FerroAgentWindowFixture"
        fixture = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready")

        def frames() -> dict[str,dict[str,float]]:
            rows = json.loads(run_driver("list-windows","--app",name))["data"]
            return {r["id"]:r["bounds"] for r in rows if r["pid"]==fixture.pid}
        start = frames()
        self.assertEqual(len(start),2)
        target, other = sorted(start)
        before = start[target]
        move = {"x":before["x"]+12,"y":before["y"]+7}
        size = {"width":before["width"]+9,"height":before["height"]+13}
        for args in (["minimize","--app",name],
                     ["minimize","--app",name,"--window-id",target,"--width=900"],
                     ["restore","--app","NoSuchFerroApp","--window-id",target],
                     ["maximize","--app",name,"--window-id",target,"--window-id",other],
                     ["move-window","--window-id",target,"--x=12","--x=14","--y=0"],
                     ["resize-window","--app",name,"--window-id",target,"--width=0","--height=1"],
                     ["move-window","--app","NoSuchFerroApp","--window-id",target,"--x=0","--y=0"]):
            rejected = subprocess.run([BINARY,*args],capture_output=True,timeout=5)
            self.assertNotEqual(rejected.returncode,0)
        self.assertEqual(frames(),start)
        for command, change in (("move-window",move),("resize-window",size)):
            opts = [f"--{key}={value}" for key,value in change.items()]
            response = json.loads(run_driver(command,"--app",name,"--window-id",target,*opts))
            self.assertTrue(response["ok"])
            self.assertEqual(response["command"],command)
            self.assertEqual(frames(),{target:{**before,**change},other:start[other]})
            restore = {key:before[key] for key in change}
            body = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{
                "name":"desktop_"+command.replace("-","_"),"arguments":{"window_id":target,**restore}}}
            result = json.loads(run_driver("mcp",stdin=json.dumps(body)+"\n"))["result"]
            self.assertFalse(result.get("isError",False),result)
            self.assertEqual(frames(),start)

    def test_activation_contract(self) -> None:
        for flags in ((),("--legacy-mcp",),("--text-only",)):
            request = json.dumps({"jsonrpc":"2.0","method":"tools/list","id":1})
            tools = json.loads(run_driver("mcp",*flags,stdin=request+"\n"))["result"]["tools"]
            matches = [tool for tool in tools if tool["name"]=="bring_to_front"]
            self.assertEqual(len(matches),1)
            tool = matches[0]
            self.assertEqual(tool["capabilities"],["window.activate"])
            self.assertFalse(tool["annotations"]["readOnlyHint"])
            self.assertEqual(tool["inputSchema"]["required"],["pid"])
            self.assertEqual(set(tool["inputSchema"]["properties"]),{"pid","window_id","session"})
        for raw in ('{}','{"pid":0}','{"pid":1,"window_id":0}','{"pid":1,"pid":2}',
                    '{"pid":1,"window_id":4294967296}','{"pid":1,"session":3}','{"pid":1,"force":true}'):
            result = subprocess.run([BINARY,"call","bring_to_front",raw],capture_output=True,timeout=4)
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stderr)["refusal"]["code"],"invalid_arguments")

    def test_catalog(self) -> None:
        for flags in ((),("--legacy-mcp",)):
            request = json.dumps({"jsonrpc":"2.0","method":"tools/list","id":1})
            tools = json.loads(run_driver("mcp",*flags,stdin=request+"\n"))["result"]["tools"]
            rows = [tool for tool in tools if tool["name"]=="set_window_frame"]
            self.assertEqual(len(rows),1)
            tool = rows[0]
            self.assertEqual(tool["capabilities"],["window.frame.set"])
            self.assertEqual(tool["annotations"],{"readOnlyHint":False,"destructiveHint":False,
                                                  "idempotentHint":True,"openWorldHint":False})
            schema = tool["inputSchema"]
            self.assertFalse(schema["additionalProperties"])
            self.assertEqual(schema["required"],["pid","window_id","x","y","width","height"])
            self.assertEqual(set(schema["properties"]),set(schema["required"])|{"session"})

    def test_invalid(self) -> None:
        # All cases lack a usable window ID or valid geometry.
        for raw in ('{}','{"pid":1,"window_id":0,"x":0,"y":1,"width":1,"height":1}',
                    '{"pid":1,"window_id":1,"x":0,"y":1,"width":0,"height":1}'):
            result = subprocess.run([BINARY,"call","set_window_frame",raw],capture_output=True,timeout=5)
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stderr)["refusal"]["code"],"invalid_arguments")

    def test_frame(self) -> None:
        fixture = Fixture(build_fixture("FerroPlacementFixture","tests/fixtures/Windows.swift"),"--window-ops")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready")

        def bounds() -> dict[int,dict[str,float]]:
            rows = json.loads(run_driver("call","list_windows",json.dumps({"pid":fixture.pid})))["windows"]
            return {r["window_id"]:r["bounds"] for r in rows if r["title"].startswith("Ferro ")}
        initial = bounds()
        self.assertEqual(len(initial),2)
        target, sibling = sorted(initial)
        frame = initial[target].copy()
        frame["width"] += 10
        frame["x"] += 5
        args = {"pid":fixture.pid,"window_id":target,**frame}
        raw = json.dumps(args)
        for bad in (raw[:-1]+',"x":9}',raw[:-1]+',"z":1}',json.dumps({**args,"x":1.5}).replace('"x": 1.5','"x": 1e999')):
            result = subprocess.run([BINARY,"call","set_window_frame",bad],capture_output=True,timeout=5)
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stderr)["refusal"]["code"],"invalid_arguments")
        wrong = {**args,"pid":fixture.pid+1}
        refused = subprocess.run([BINARY,"call","set_window_frame",json.dumps(wrong)],capture_output=True,timeout=5)
        self.assertEqual(refused.returncode,1)
        denial = json.loads(refused.stderr)
        self.assertEqual(denial["refusal"]["code"],"window_pid_mismatch")
        self.assertEqual(denial["effect"],"refused")
        self.assertEqual((denial["pid"],denial["window_id"]),(fixture.pid+1,target))
        self.assertEqual(bounds(),initial)
        cache = Path(subprocess.check_output(["getconf","DARWIN_USER_CACHE_DIR"],text=True).strip())
        path = cache / "ferro-desktop-actions-v1.sqlite3"
        path.touch(mode=0o600,exist_ok=True)
        with contextlib.closing(sqlite3.connect(path)) as lease:
            lease.execute("BEGIN IMMEDIATE")
            busy = subprocess.run([BINARY,"call","set_window_frame",raw],capture_output=True,timeout=5)
            self.assertEqual(busy.returncode,1)
            self.assertEqual(json.loads(busy.stderr)["refusal"]["code"],"timeout")
        self.assertEqual(bounds(),initial)
        result = json.loads(run_driver("call","set_window_frame",raw))
        self.assertEqual(result["effect"],"confirmed")
        self.assertEqual(bounds(),{target:frame,sibling:initial[sibling]})
        call = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"set_window_frame",
                "arguments":{"pid":fixture.pid,"window_id":target,**initial[target]}}}
        reply = json.loads(run_driver("mcp",stdin=json.dumps(call)+"\n"))["result"]
        self.assertFalse(reply.get("isError",False),reply)
        self.assertEqual(reply["structuredContent"]["effect"],"confirmed")
        self.assertEqual(bounds(),initial)


if __name__=="__main__":
    unittest.main()
