"""Exercise explicit surface targeting across desktop transports."""
import json
import subprocess
import unittest
from pathlib import Path
from test_interop import BINARY, run_driver
from test_browser import read_event
from fixture_app import Fixture, build_fixture


class SnapshotSurfaceProtocol(unittest.TestCase):
    def test_find_selectors(self) -> None:
        for kind in ("window","focused","sheet","menu","menubar","alert","popover"):
            with self.subTest(kind=kind):
                name = "FerroMissingSurface94"
                proc = subprocess.run([BINARY,"find","--app",name,"--surface",kind,"--count"],
                                      capture_output=True,text=True,timeout=6)
                self.assertEqual(proc.returncode,1)
                payload = json.loads(proc.stdout)
                self.assertEqual(payload["command"],"find")
                self.assertEqual(payload["error"]["code"],"APP_NOT_FOUND")
                request = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_find",
                           "arguments":{"app":name,"surface":kind,"count":True}}}
                reply = json.loads(run_driver("mcp",stdin=json.dumps(request)+"\n"))
                self.assertEqual(reply["result"]["structuredContent"],payload)
        info = json.loads(run_driver("help","find","--json"))["commands"][0]
        self.assertIn("--surface",info["usage"])
        self.assertIn("menubar",info["input_schema"]["properties"]["surface"]["enum"])

    def test_selectors(self) -> None:
        info = json.loads(run_driver("help","snapshot","--json"))["commands"][0]
        self.assertIn("--surface",info["usage"])
        self.assertIn("menubar",info["input_schema"]["properties"]["surface"]["enum"])
        for flags in [("--app","NoSuchFixture","--surface","bad"),("--root","@s1234:e1","--surface","sheet"),
                      ("--app","NoSuchFixture","--surface","menu","--window-id","w-1")]:
            for command in ("snapshot","find"):
                reply = subprocess.run([BINARY,command,*flags],capture_output=True,timeout=5)
                self.assertEqual(json.loads(reply.stdout)["error"]["code"],"INVALID_ARGS")


class SnapshotSurfaces(unittest.TestCase):
    def test_native(self) -> None:
        app = "FerroSnapshotSurfaces"
        fixture = Fixture(build_fixture(app,"tests/fixtures/Surfaces.swift"),"--bar")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"active=false")
        for surface, name in [("window","Review • café"),("focused","Review • café"),("alert","Review • café"),
                              ("menu","File"),("menubar",""),("sheet","Save"),("popover","Preview")]:
            with self.subTest(surface=surface):
                cli = json.loads(run_driver("snapshot","--surface",surface,"--app",app))["data"]
                request = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_snapshot",
                           "arguments":{"app":app,"surface":surface}}}
                result = json.loads(run_driver("mcp",stdin=json.dumps(request)+"\n"))["result"]
                mcp = result["structuredContent"]["data"]
                self.assertEqual(cli["tree"].get("name",""),name)
                self.assertEqual("window" in cli,surface not in ("menu","menubar"))
                self.assertEqual(json.dumps(cli).replace(cli["snapshot_id"],"ID"),
                                 json.dumps(mcp).replace(mcp["snapshot_id"],"ID"))
                target = name or "File"
                counts = {"window":5,"focused":5,"alert":5,"menu":1,"menubar":3,"sheet":1,"popover":1}
                total = json.loads(run_driver("find","--app",app,"--surface",surface,"--count"))
                self.assertEqual(total["data"]["count"],counts[surface])
                search = json.loads(run_driver("find","--app",app,"--surface",surface,
                                               "--name",target,"--exact","--count"))
                self.assertEqual(search["command"],"find")
                self.assertEqual(search["data"]["count"],1)
                request["params"]["name"] = "desktop_find"
                request["params"]["arguments"].update(name=target,exact=True,count=True)
                reply = json.loads(run_driver("mcp",stdin=json.dumps(request)+"\n"))["result"]
                self.assertEqual(reply["structuredContent"]["data"],search["data"])
                if surface == "menubar":
                    token = cli["tree"]["children"][0]["ref_id"]
                    branch = json.loads(run_driver("snapshot","--root",token))["data"]
                    self.assertNotIn("window",branch)
                    self.assertEqual(branch["tree"]["children"][0]["name"],"File")

    def test_closed_bar(self) -> None:
        app = "FerroBarChange"
        fixture = Fixture(build_fixture(app,"tests/fixtures/Surfaces.swift"),"--bar","--close-bar")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"active=false")
        args = ("--session",f"bar-{fixture.pid}")
        bar = json.loads(run_driver(*args,"snapshot","--app",app,"--surface","menubar"))["data"]
        token = bar["tree"]["children"][0]["ref_id"]
        denied = subprocess.run([BINARY,*args,"click",token],capture_output=True,timeout=5)
        self.assertEqual(json.loads(denied.stdout)["error"]["code"],"ACTION_NOT_SUPPORTED")
        search = (*args,"find","--app",app,"--surface","menubar","--role","menuitem")
        match = json.loads(run_driver(*search,"--first"))["data"]["match"]
        token = match["ref_id"]
        self.assertEqual(json.loads(run_driver(*search,"--count"))["data"]["count"],1)
        root = json.loads(run_driver(*args,"snapshot","--root",token))["data"]
        self.assertEqual(root["tree"]["children"][0]["name"],"File")
        token = root["tree"]["ref_id"]
        Path(fixture.directory.name,"close").touch()
        self.assertEqual(read_event(fixture),"closed active=false")
        missing = subprocess.run([BINARY,*search,"--count"],capture_output=True,timeout=5)
        payload = json.loads(missing.stdout)
        self.assertEqual((payload["command"],payload["error"]["code"]),("find","ELEMENT_NOT_FOUND"))
        stale = subprocess.run([BINARY,*args,"snapshot","--root",token],capture_output=True,timeout=5)
        self.assertEqual(json.loads(stale.stdout)["error"]["code"],"STALE_REF")
