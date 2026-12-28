"""WebKit fixture navigation via macOS accessibility, with no browser debugging."""
import json
import platform
import selectors
import subprocess
import time
import unittest
from test_interop import BINARY, run_driver
from fixture_app import Fixture, build_fixture


def reference(tree: object, role: str, name: str) -> str:
    if not isinstance(tree, dict):
        return ""
    if tree.get("role") == role and tree.get("name") == name:
        return str(tree.get("ref_id", ""))
    for child in tree.get("children", []):
        token = reference(child, role, name)
        if token:
            return token
    return ""


def read_event(process: subprocess.Popen[str] | Fixture) -> str:
    assert process.stdout
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        if not selector.select(5):
            raise AssertionError("Timed out awaiting fixture or server response")
    return process.stdout.readline().strip()


@unittest.skipUnless(platform.system() == "Darwin", "Requires WebKit")
class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture("FerroBrowserFixture", "tests/fixtures/Browser.swift")

    def setUp(self) -> None:
        self.browser = Fixture(self.bundle)
        self.addCleanup(self.browser.close)
        self.assertEqual(read_event(self.browser), "fixture://catalog/ active=false")
        self.server = subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, self.server)
        self.sequence = 0

    @staticmethod
    def stop(process: subprocess.Popen[str]) -> None:
        if process.stdin:
            process.stdin.close()
        else:
            process.terminate()
        process.wait(timeout=5)
        if process.stdout:
            process.stdout.close()

    def call(self, name: str, **args: str) -> str:
        self.sequence += 1
        assert self.server.stdin
        req = {"jsonrpc": "2.0", "id": self.sequence, "method": "tools/call",
               "params": {"name": name, "arguments": args}}
        self.server.stdin.write(json.dumps(req) + "\n")
        self.server.stdin.flush()
        reply = json.loads(read_event(self.server))
        self.assertEqual(reply["id"], self.sequence)
        self.assertIn("result", reply)
        self.assertFalse(reply["result"]["isError"], reply)
        return str(reply["result"]["content"][0]["text"])

    def observe(self, expected: str) -> str:
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            raw = self.call("desktop_snapshot", app="FerroBrowserFixture")
            if expected in raw:
                return raw
            time.sleep(0.05)
        self.fail("Expected accessible content: " + expected)

    def test_search_and_navigate(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        field = reference(tree, "textfield", "Search catalog")
        submit = reference(tree, "button", "Search")
        self.assertTrue(field, tree)
        self.assertTrue(submit, tree)
        self.call("desktop_focus", ref_id=field)
        self.call("desktop_set_value", ref_id=field, value="Ferro")
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field))["data"]["value"], "Ferro")
        self.call("desktop_click", ref_id=submit)
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q=Ferro active=false")
        self.sequence += 1
        stale = {"jsonrpc": "2.0", "id": self.sequence, "method": "tools/call",
                 "params": {"name": "desktop_click", "arguments": {"ref_id": submit}}}
        assert self.server.stdin
        self.server.stdin.write(json.dumps(stale) + "\n")
        self.server.stdin.flush()
        self.assertIn("STALE_REF", read_event(self.server))
        results = json.loads(self.observe("Read guide"))["data"]["tree"]
        link = reference(results, "link", "Read guide")
        self.assertTrue(link, results)
        self.call("desktop_click", ref_id=link)
        self.assertEqual(read_event(self.browser), "fixture://catalog/detail active=false")
        self.assertIn('"role":"heading","name":"Desktop guide"', self.observe("Desktop guide"))

    def test_secure_field(self) -> None:
        raw = self.observe("Private field")
        self.assertNotIn("fixture-only-sentinel", raw)
        tree = json.loads(raw)["data"]["tree"]
        self.assertEqual(reference(tree, "textfield", "Private field"), "")

    def test_cli_search(self) -> None:
        deadline = time.monotonic() + 5
        field = ""
        while not field and time.monotonic() < deadline:
            snap = json.loads(run_driver("snapshot", "--app", "FerroBrowserFixture"))
            field = reference(snap["data"]["tree"], "textfield", "Search catalog")
        self.assertTrue(field)
        submit = reference(snap["data"]["tree"], "button", "Search")
        run_driver("focus", field)
        run_driver("set-value", field, "Ferro")
        self.assertEqual(json.loads(run_driver("get", field))["data"]["value"], "Ferro")
        run_driver("click", submit)
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q=Ferro active=false")

    def test_clear_and_verify_field(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        field = reference(tree, "textfield", "Search catalog")
        self.call("desktop_focus", ref_id=field)
        self.call("desktop_set_value", ref_id=field, value="café")
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field, property="value"))["data"]["value"], "café")
        self.assertTrue(json.loads(self.call("desktop_is", ref_id=field, property="focused"))["data"]["result"])
        self.call("desktop_clear", ref_id=field)
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field))["data"]["value"], "")
