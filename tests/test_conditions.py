"""Observation-only waits on session references and transient native menus."""
import json
from pathlib import Path
import subprocess
import time
import contextlib
import sqlite3
import unittest
from fixture_app import Fixture, build_fixture
from test_browser import read_event, reference
from test_interop import BINARY, run_driver


class WaitProtocol(unittest.TestCase):
    def test_conditions(self) -> None:
        info = json.loads(run_driver("help","wait","--json"))["commands"][0]
        for flag in ("--element","--predicate","--value","--action","--menu","--menu-closed"):
            self.assertIn(flag,info["usage"]+info["options"])
        for args in [{"element":"@e2"},{"element":"@sabcd:e1","predicate":"value"},
                     {"element":"@sabcd:e1","predicate":"enabled","action":"click"},
                     {"element":"@sabcd:e1","predicate":"actionable","action":"unknown"},
                     {"app":"Fake","menu":True,"menu_closed":True},{"app":"Fake","menu":"true"},
                     {"app":"Fake","menu":True,"text":"invalid"}]:
            req = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_wait","arguments":args}}
            reply = json.loads(run_driver("mcp",stdin=json.dumps(req)+"\n"))
            self.assertEqual(reply["error"]["code"],-32602,args)


class WaitConditions(unittest.TestCase):
    def test_menu(self) -> None:
        for bar in (True,False):
            app = "FerroMenuWait"
            fixture = Fixture(build_fixture(app,"tests/fixtures/Surfaces.swift"),*(["--bar"] if bar else []))
            try:
                self.assertEqual(read_event(fixture),"active=false")
                self.assertTrue(json.loads(run_driver("wait","--menu","--app",app,"--timeout","3000"))["data"]["found"])
                failed = subprocess.run([BINARY,"wait","--app",app,"--menu-closed","--timeout","80"],
                                        capture_output=True,timeout=5)
                self.assertEqual(json.loads(failed.stdout)["error"]["details"]["predicate"],"menu")
            finally:
                fixture.close()
        fixture = Fixture(build_fixture(app,"tests/fixtures/Outline.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready active=false")
        req = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_wait",
               "arguments":{"app":app,"menu":False,"menu_closed":True,"timeout":3000}}}
        reply = json.loads(run_driver("mcp",stdin=json.dumps(req)+"\n"))
        self.assertTrue(reply["result"]["structuredContent"]["data"]["found"])

    def test_focus_disabled(self) -> None:
        app = "FerroFocusWait"
        fixture = Fixture(build_fixture(app,"tests/fixtures/Outline.swift"),"--enable-later")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready active=false")
        session = ("--session",f"disabled-{fixture.pid}")
        tree = json.loads(run_driver(*session,"snapshot","--app",app))["data"]["tree"]
        token = reference(tree,"button","Open manual")
        self.assertTrue(token)
        cache = Path(subprocess.check_output(["getconf","DARWIN_USER_CACHE_DIR"],text=True).strip())
        path = cache / "ferro-desktop-actions-v1.sqlite3"
        path.touch(mode=0o600,exist_ok=True)
        with contextlib.closing(sqlite3.connect(path)) as lease:
            lease.execute("BEGIN IMMEDIATE")
            for budget in (0,90):
                start = time.monotonic()
                result = subprocess.run([BINARY,*session,"focus",token,f"--timeout-ms={budget}"],capture_output=True,timeout=4)
                elapsed = time.monotonic()-start
                self.assertEqual(result.returncode,1)
                error = json.loads(result.stdout)["error"]
                self.assertEqual(error["code"],"TIMEOUT")
                self.assertEqual(error["disposition"]["delivery"],"not_delivered")
                self.assertGreaterEqual(elapsed,budget/1000)
                self.assertLess(elapsed,1.3)
        blocked = subprocess.run([BINARY,*session,"focus",token,"--timeout-ms=90"],capture_output=True,timeout=4)
        self.assertEqual(blocked.returncode,1)
        self.assertEqual(json.loads(blocked.stdout)["error"]["code"],"ACTION_NOT_SUPPORTED")
        req = {"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_focus",
               "arguments":{"ref_id":token,"timeout_ms":0}}}
        reply = json.loads(run_driver(*session,"mcp",stdin=json.dumps(req)+"\n"))
        failure = reply["result"]["structuredContent"]["error"]
        self.assertEqual(failure["code"],"ACTION_NOT_SUPPORTED")
        self.assertEqual(failure["disposition"],{"delivery":"not_delivered","retry":"safe"})

    def test_late_enable(self) -> None:
        app = "FerroEnabledWait"
        fixture = Fixture(build_fixture(app,"tests/fixtures/Outline.swift"),"--enable-later")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready active=false")
        session = ("--session",f"enabled-{fixture.pid}")
        tree = json.loads(run_driver(*session,"snapshot","--app",app))["data"]["tree"]
        token = reference(tree,"button","Open manual")
        self.assertTrue(token)
        args = ("wait","--element",token,"--predicate","enabled")
        blocked = subprocess.run([BINARY,*session,*args,"--timeout","250"],capture_output=True,timeout=5)
        error = json.loads(blocked.stdout)["error"]
        self.assertEqual(error["code"],"TIMEOUT")
        self.assertFalse(error["details"]["last_observed"]["enabled"])
        pending = subprocess.Popen([BINARY,*session,*args,"--timeout","3000"],stdout=subprocess.PIPE,text=True)
        Path(fixture.directory.name,"enable").touch()
        text, _ = pending.communicate(timeout=5)
        self.assertEqual(read_event(fixture),"enabled active=false")
        self.assertEqual(json.loads(text)["data"]["observed"],{"enabled":True,"applicable":True})
        denied = subprocess.run([BINARY,*args,"--timeout","100"],capture_output=True,timeout=5)
        self.assertEqual(json.loads(denied.stdout)["error"]["code"],"SNAPSHOT_NOT_FOUND")
