"""Read AppKit and WebKit viewport changes independently of accessibility action receipts."""
import json
from pathlib import Path
import subprocess
import time
import unittest
import uuid

from fixture_app import Fixture, build_fixture
from test_browser import read_event, reference
from test_interop import BINARY
from test_displays import cursor
from test_disclosure import Node


def ready_scroll(browser: Fixture) -> None:
    events = {read_event(browser), read_event(browser)}
    if events != {"fixture://catalog/scroll active=false", "first active=false"}:
        raise AssertionError(events)


def scroll_ref(cli: Path, app: str, session: str, label: str, env: dict[str,str] | None = None) -> str:
    for _ in range(30):
        response = subprocess.check_output([cli,"--session",session,"snapshot","--app",app,"--include-bounds"],
                                           env=env,timeout=8)
        ref = reference(json.loads(response)["data"]["tree"],"button",label)
        if ref:
            return ref
        time.sleep(.05)
    raise AssertionError("No reference for "+label)


def area_snapshot(cli: Path, app: str, session: str, env: dict[str,str] | None = None) -> tuple[str,str]:
    output = subprocess.check_output([cli,"--session",session,"snapshot","--app",app],env=env,timeout=10)
    tree: Node = json.loads(output)["data"]["tree"]
    def scrollable(node: Node) -> str:
        if node.get("role")=="scrollarea" and "Scroll" in node.get("available_actions",[]):
            return node.get("ref_id","")
        for child in node.get("children",[]):
            token = scrollable(child)
            if token:
                return token
        return ""
    area = scrollable(tree)
    if not area:
        raise AssertionError("Expected scrollarea with Scroll and a qualified ref")
    return area,reference(tree,"button","Origin")


def offsets(window: Fixture) -> tuple[float,float]:
    x,y,state = read_event(window).split()
    if state!="active=false":
        raise AssertionError(state)
    return round(float(x),2),round(float(y),2)


class Scroll(unittest.TestCase):
    def check_directions(self, cli: Path) -> None:
        app = "FerroDirection"
        native = Fixture(build_fixture(app,"tests/fixtures/Scroll.swift"),"--offsets")
        self.addCleanup(native.close)
        self.assertEqual(read_event(native),"Origin active=false")
        session = uuid.uuid4().hex
        prefix = [cli,"--session",session]
        area,button = area_snapshot(cli,app,session)
        for token,opts,code in [(button,[],"ACTION_NOT_SUPPORTED"),(area,["--amount=0"],"INVALID_ARGS"),
                                (area,["--amount","1001"],"INVALID_ARGS"),(area,["--direction=UP"],"INVALID_ARGS")]:
            proc = subprocess.run([*prefix,"scroll",token,*opts],capture_output=True,timeout=8)
            self.assertEqual(proc.returncode,1)
            error = json.loads(proc.stdout)["error"]
            self.assertEqual(error["code"],code)
            self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})
        for args,position in [([],(0,.3)),(["--direction","up","--amount=1"],(0,.2)),
                              (["--direction=right","--amount=10"],(1,.2)),
                              (["--direction","left","--amount","10","--timeout-ms=0"],(0,.2))]:
            data = json.loads(subprocess.check_output([*prefix,"scroll",area,*args],timeout=9))["data"]
            self.assertEqual(data["action"],"scroll")
            self.assertEqual(data["disposition"],{"delivery":"delivered_verified","retry":"unsafe"})
            self.assertEqual(data["steps"],[{"label":"Scroll","mechanism":"semantic_api","outcome":"succeeded","verified":True}])
            self.assertEqual(data["details"]["auto_wait"]["read_only_resolve_attempts"],0 if "--timeout-ms=0" in args else 1)
            self.assertEqual(offsets(native),position)
        request = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
            "name":"desktop_scroll","arguments":{"ref_id":area,"amount":1000,"direction":"down","timeout_ms":3500}}})
        for verified in (True,False):
            msg = json.loads(subprocess.check_output([*prefix,"mcp"],input=request+"\n",text=True,timeout=9))
            result = msg["result"]
            reply = result.get("structuredContent") or json.loads(result["content"][0]["text"])
            self.assertTrue(reply["ok"],reply)
            self.assertEqual(reply["data"]["steps"][0]["verified"],verified)
            self.assertEqual(reply["data"]["disposition"]["delivery"],"delivered_verified" if verified else "delivered_unverified")
            if verified:
                self.assertEqual(offsets(native),(0,1))

    def test_directional(self) -> None:
        self.check_directions(BINARY)

    def test_directional_syntax(self) -> None:
        for extra in (["--amount=-1"],["--direction"],["--amount=3","--amount","2"],["--timeout-ms=no"],["--other"]):
            self.assertEqual(subprocess.run([BINARY,"scroll","@s1234:e1",*extra],capture_output=True).returncode,2)
        for extra in ({"amount":"3"},{"timeout_ms":True},{"direction":0},{"amount":2.5},{"other":False}):
            frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                "name":"desktop_scroll","arguments":{"ref_id":"@s1234:e1",**extra}}})
            output = subprocess.check_output([BINARY,"mcp"],input=frame+"\n",text=True,timeout=5)
            self.assertEqual(json.loads(output)["error"]["code"],-32602)

    app = "FerroScrollBrowser"

    def test_webkit(self) -> None:
        browser = Fixture(build_fixture(self.app,"tests/fixtures/Browser.swift"),"--scroll")
        self.addCleanup(browser.close)
        ready_scroll(browser)
        session = uuid.uuid4().hex
        prefix = [BINARY,"--session",session]
        for label,event in (("Last record","last"),("First record","first")):
            ref = scroll_ref(BINARY,self.app,session,label)
            before = cursor()
            if event == "last":
                proc = subprocess.run([*prefix,"scroll-to",ref,"--timeout-ms=3000"],capture_output=True,timeout=10)
                self.assertEqual(proc.returncode,0,(proc.stderr[:150],proc.stdout[:300]))
                reply = json.loads(proc.stdout)
            else:
                request = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                    "params":{"name":"desktop_scroll_to","arguments":{"ref_id":ref,"timeout_ms":3000}}})
                response = subprocess.check_output([*prefix,"mcp"],input=request+"\n",text=True,timeout=10)
                reply = json.loads(response)["result"]["structuredContent"]
            self.assertTrue(reply["ok"],reply)
            self.assertEqual(reply["command"],"scroll-to")
            self.assertEqual(reply["data"]["action"],"scroll-to")
            self.assertEqual(reply["data"]["disposition"],{"delivery":"delivered_verified","retry":"unsafe"})
            self.assertEqual(reply["data"]["steps"],[{"label":"scroll_to_visible_verified","mechanism":"semantic_api",
                                                       "outcome":"succeeded","verified":True}])
            self.assertGreater(reply["data"]["details"]["auto_wait"]["read_only_resolve_attempts"],0)
            self.assertEqual(cursor(),before)
            self.assertEqual(read_event(browser),event+" active=false")

    def test_arguments(self) -> None:
        for args in (["--timeout-ms=-1"],["--timeout-ms","1","--timeout-ms=2"],["--other"]):
            self.assertEqual(subprocess.run([BINARY,"scroll-to","@s1234:e1",*args],capture_output=True).returncode,2)
        for params in ({"timeout_ms":-1},{"timeout_ms":"10"},{"extra":1}):
            request = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                "params":{"name":"desktop_scroll_to","arguments":{"ref_id":"@s1234:e1",**params}}})
            reply = subprocess.check_output([BINARY,"mcp"],text=True,input=request+"\n",timeout=6)
            self.assertEqual(json.loads(reply)["error"]["code"],-32602)

    def test_appkit(self) -> None:
        app = "FerroScrollNative"
        native = Fixture(build_fixture(app,"tests/fixtures/Scroll.swift"))
        self.addCleanup(native.close)
        self.assertEqual(read_event(native),"Origin active=false")
        session = uuid.uuid4().hex
        for name in ("Below","Across","Origin"):
            token = scroll_ref(BINARY,app,session,name)
            before = cursor()
            result = subprocess.run([BINARY,"--session",session,"scroll-to",token],capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stdout[:400])
            self.assertEqual(json.loads(result.stdout)["data"]["disposition"]["delivery"],"delivered_verified")
            self.assertEqual(read_event(native),name+" active=false")
            self.assertEqual(cursor(),before)
