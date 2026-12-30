"""Observe changes to disposable, inactive applications and windows."""
import json
from pathlib import Path
import subprocess
import time
import unittest
from fixture_app import Fixture, build_fixture
from test_interop import BINARY, run_driver
from test_browser import read_event

APP = "FerroEventFixture"


class EventProtocol(unittest.TestCase):
    def test_filters(self) -> None:
        info = json.loads(run_driver("help","wait","--json"))["commands"][0]
        self.assertIn("--event",info["usage"])
        self.assertIn("--window-id",info["options"]+info["usage"])
        for extra in (["--event","bogus"],["--event","app-launched","--window","Foo"],
                      ["--event","surface-dismissed"],["--window-id","w-123"],
                      ["--event","window-opened","--menu"],["--event","app-launched","--text","Foo"]):
            p = subprocess.run([BINARY,"wait",*extra,"--timeout","0"],capture_output=True,timeout=4)
            self.assertEqual(json.loads(p.stdout)["error"]["code"],"INVALID_ARGS")
        reply = subprocess.run([BINARY,"wait","--event","app-launched","--app","FerroAbsentFixture","--timeout","0"],
                               capture_output=True,timeout=5)
        details = json.loads(reply.stdout)["error"]["details"]
        self.assertEqual((details["predicate"],details["event"],details["baseline_counts"]),("event","app-launched",None))
        for kind in ("app-terminated","window-closed","surface-dismissed"):
            missing = json.loads(run_driver("wait","--event",kind,"--app","FerroAbsentFixture","--timeout","2000"))
            self.assertTrue(missing["data"]["target_unresolved"])
            self.assertEqual(missing["data"]["event"]["kind"],kind.replace("-","_"))


class Events(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture(APP,"tests/fixtures/Outline.swift")

    def watch(self, event: str, *args: str, app: str = APP) -> subprocess.Popen[str]:
        p = subprocess.Popen([BINARY,"wait","--event",event,"--app",app,"--timeout","5000",*args],
                             stdout=subprocess.PIPE,text=True)
        self.addCleanup(self.stop,p)
        time.sleep(0.45)
        self.assertIsNone(p.poll(),event)
        return p

    @staticmethod
    def stop(p: subprocess.Popen[str]) -> None:
        if p.poll() is None:
            p.terminate()
        p.communicate(timeout=5)

    def check(self, process: subprocess.Popen[str], kind: str, pid: int, app: str = APP) -> str:
        reply = json.loads(process.communicate(timeout=7)[0])
        if not reply["ok"]:
            error = reply["error"]
            counts = error.get("details", {}).get("baseline_counts")
            self.fail(f"{kind} failed with {error['code']} and baseline {counts}")
        data = reply["data"]
        self.assertTrue(data["found"])
        self.assertNotIn("target_unresolved",data)
        event = data["event"]
        self.assertEqual((event["kind"],event["app"],event["pid"]),(kind,app,pid))
        return str(json.dumps(event))

    def test_app(self) -> None:
        launch = self.watch("app-launched")
        f = Fixture(self.bundle)
        try:
            self.assertEqual(read_event(f),"ready active=false")
            self.check(launch,"app_launched",f.pid)
            end = self.watch("app-terminated")
        finally:
            f.close()
        self.check(end,"app_terminated",f.pid)

    def test_window(self) -> None:
        f = Fixture(self.bundle,"--event-window")
        self.addCleanup(f.close)
        self.assertEqual(read_event(f),"ready active=false")
        existing = subprocess.run([BINARY,"wait","--event","window-opened","--app",APP,
                                   "--window","Reading list","--timeout","500"],capture_output=True,timeout=5)
        details = json.loads(existing.stdout)["error"]["details"]
        self.assertEqual(details["baseline_counts"]["windows"],1)
        self.assertEqual(details["baseline_counts"]["apps"],1)
        launch = self.watch("window-opened","--window","New • café")
        Path(f.directory.name,"show").touch()
        self.assertEqual(read_event(f),"shown active=false")
        event = json.loads(self.check(launch,"window_opened",f.pid))
        self.assertEqual(event["title"],"New • café")
        end = self.watch("window-closed","--window-id",event["window_id"])
        Path(f.directory.name,"hide").touch()
        self.assertEqual(read_event(f),"hidden active=false")
        closed = json.loads(self.check(end,"window_closed",f.pid))
        self.assertEqual(closed["window_id"],event["window_id"])

    def test_surface(self) -> None:
        name = "FerroEventSurface"
        f = Fixture(build_fixture(name,"tests/fixtures/Surfaces.swift"),"--bar","--close-bar","--signal-menu-poll")
        self.addCleanup(f.close)
        self.assertEqual(read_event(f),"active=false")
        close = self.watch("surface-dismissed",app=name)
        # Trigger the transition only once the watcher has polled the open menu.
        self.assertEqual(read_event(f), "polled active=false")
        self.assertIsNone(close.poll())
        Path(f.directory.name,"close").touch()
        self.assertEqual(read_event(f),"closed active=false")
        event = json.loads(self.check(close,"surface_dismissed",f.pid,name))
        self.assertEqual((event["surface"],event["title"]),("menu","File"))

    def test_focus_baseline_mcp(self) -> None:
        f = Fixture(self.bundle)
        self.addCleanup(f.close)
        self.assertEqual(read_event(f),"ready active=false")
        window = json.loads(run_driver("list-windows","--app",APP))["data"][0]
        req = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_wait",
               "arguments":{"event":"focus-changed","app":APP,"window_id":window["id"],"timeout":500}}}
        reply = json.loads(run_driver("mcp",stdin=json.dumps(req)+"\n"))
        error = reply["result"]["structuredContent"]["error"]
        self.assertEqual(error["details"]["event"],"focus-changed")
        self.assertEqual(error["code"],"TIMEOUT")
        self.assertFalse(json.loads(run_driver("list-windows","--app",APP))["data"][0]["is_focused"])
