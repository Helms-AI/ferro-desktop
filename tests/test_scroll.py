"""Read WebKit viewport changes independently of accessibility action receipts."""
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


class Scroll(unittest.TestCase):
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
