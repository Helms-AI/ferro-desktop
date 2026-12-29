"""Observe an inactive app with deterministic AppKit accessibility elements."""
import json
from pathlib import Path
import subprocess
import unittest

from test_interop import BINARY, run_driver
from test_browser import read_event
from fixture_app import Fixture, build_fixture

APP = "FerroSurfacesFixture"


def expected(pid: int, bar: bool) -> str:
    menu = ({"id":"app/menubar/children/0/children/0","type":"menu","title":"File","item_count":0}
            if bar else {"id":"app/focused-element/children/3","type":"context_menu","title":"Options","item_count":0})
    return json.dumps({"version":"2.6","ok":True,"command":"list-surfaces","data":{"pid":pid,"surfaces":[menu,
        {"id":"focused-window","type":"alert","title":"Review • café"},
        {"id":"focused-window/children/1","type":"sheet","title":"Save"},
        {"id":"focused-window/children/2","type":"popover","title":"Preview"}]}},sort_keys=True)


class SurfaceProtocol(unittest.TestCase):
    def test_contract(self) -> None:
        detail = json.loads(run_driver("help","list-surfaces","--json"))["commands"][0]
        self.assertEqual(detail["mcp_tool"],"desktop_list_surfaces")
        self.assertFalse(detail["mutates_ui"] or detail["may_capture_pixels"])
        self.assertEqual(detail["input_schema"],{"additionalProperties":False,"type":"object",
            "properties":{"app":{"description":"Filter to application by name","type":"string"}}})
        self.assertIn("--app",detail["usage"])
        self.assertIn("focused",detail["options"])
        query = json.dumps({"jsonrpc":"2.0","method":"tools/call","id":2,
                             "params":{"name":"desktop_list_surfaces","arguments":{"pid":5}}})+"\n"
        self.assertEqual(json.loads(run_driver("mcp",stdin=query))["error"]["code"],-32602)
        for name in ("FerroMissingFixture",'FerroMissing"Fixture'):
            result = subprocess.run([BINARY,"list-surfaces","--app",name],text=True,capture_output=True,timeout=5)
            self.assertEqual(result.returncode,1)
            error = json.loads(result.stdout)["error"]
            self.assertEqual(error["code"],"APP_NOT_FOUND")
            self.assertIn(name,error["message"])
            self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})


class Surfaces(unittest.TestCase):
    bundle: Path

    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture(APP,"tests/fixtures/Surfaces.swift")

    def start(self,*args: str) -> Fixture:
        fixture = Fixture(self.bundle,*args)
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"active=false")
        return fixture

    def test_observe(self) -> None:
        fixture = self.start()
        for label in (APP,APP.lower(),"dev.ferro.tests."+APP.lower()):
            response = json.loads(run_driver("list-surfaces","--app",label))
            self.assertEqual(json.dumps(response,sort_keys=True),expected(fixture.pid,False))
        self.assertEqual(subprocess.run([BINARY,"list-surfaces","--app","FerroSurf"],
            capture_output=True,timeout=5).returncode,1)
        message = json.dumps({"jsonrpc":"2.0","method":"tools/call","id":3,"params":{
            "name":"desktop_list_surfaces","arguments":{"app":APP}}})+"\n"
        for reply in run_driver("mcp",stdin=message*2).splitlines():
            data = json.loads(reply)["result"]["structuredContent"]
            self.assertEqual(json.dumps(data,sort_keys=True),expected(fixture.pid,False))
        second = self.start()
        conflict = json.loads(run_driver("mcp",stdin=message))["result"]["structuredContent"]["error"]
        self.assertEqual(conflict["code"],"AMBIGUOUS_TARGET")
        self.assertEqual(set(conflict["details"]["candidate_pids"]),{fixture.pid,second.pid})

    def test_menu_precedence(self) -> None:
        fixture = self.start("--bar")
        data = json.loads(run_driver("list-surfaces","--app="+APP))
        self.assertEqual(json.dumps(data,sort_keys=True),expected(fixture.pid,True))
