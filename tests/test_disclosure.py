"""Read back disclosure changes from a separate, inactive WebKit process."""
import json
import subprocess
import time
import unittest
from pathlib import Path
from typing import TypedDict
from fixture_app import Fixture, build_fixture
from test_browser import read_event, reference
from test_interop import BINARY, run_driver


class Node(TypedDict, total=False):
    role: str
    ref_id: str
    name: str
    states: list[str]
    available_actions: list[str]
    children: list["Node"]


def disclosure(tree: Node) -> Node:
    if any(child.get("name") == "Shipping policy" for child in tree.get("children", [])):
        return tree
    for child in tree.get("children", []):
        found = disclosure(child)
        if found:
            return found
    return {}


class Disclosures(unittest.TestCase):
    bundle: Path
    app = "FerroDisclosureFixture"

    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture(cls.app, "tests/fixtures/Browser.swift")

    def setUp(self) -> None:
        fixture = Fixture(self.bundle, "--disclosures")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "fixture://catalog/disclosures active=false")
        self.fixture = fixture

    def observe(self) -> Node:
        for _ in range(35):
            tree: Node = json.loads(run_driver("snapshot", "--app", self.app))["data"]["tree"]
            if disclosure(tree):
                return tree
            time.sleep(0.05)
        self.fail("WebKit did not publish the disclosure")

    def test_disclosure_cli(self) -> None:
        for command, before, after in [("expand", False, True), ("expand", True, True),
                                       ("collapse", True, False), ("collapse", False, False)]:
            tree = self.observe()
            group = disclosure(tree)
            self.assertEqual(group["role"], "group")
            self.assertIn("Expand", group.get("available_actions", []))
            self.assertIn("Collapse", group["available_actions"])
            self.assertEqual("expanded" in group.get("states", []), before)
            self.assertEqual(bool(reference(tree, "link", "Shipping guide")), before)
            token = group["ref_id"]
            state = json.loads(run_driver("is", token, "--property", "expanded"))["data"]
            self.assertTrue(state["applicable"])
            self.assertEqual(state["result"], before)
            data = json.loads(run_driver(command, token))["data"]
            self.assertEqual(data["disposition"], {"delivery":"delivered_verified","retry":"unsafe"}
                             if before != after else {"delivery":"not_delivered","retry":"safe"})
            self.assertEqual(data["details"]["verification_scope"], "element_state")
            self.assertEqual(data["steps"], [{"label":command+"_verified","mechanism":"semantic_api",
                              "outcome":"succeeded" if before != after else "skipped","verified":True}])
            self.assertEqual("expanded" in data["post_state"].get("states", []), after)
        self.assertFalse(reference(self.observe(), "link", "Shipping guide"))

    def test_disclosure_mcp(self) -> None:
        self.observe()
        with subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
            def call(name: str, **args: str | int) -> str:
                assert server.stdin
                server.stdin.write(json.dumps({"jsonrpc":"2.0","method":"tools/call","id":1,
                    "params":{"name":name,"arguments":args}}) + "\n")
                server.stdin.flush()
                response = json.loads(read_event(server))
                self.assertIn("result", response)
                return str(response["result"]["content"][0]["text"])
            tree = json.loads(call("desktop_snapshot", app=self.app))["data"]["tree"]
            token = disclosure(tree).get("ref_id")
            self.assertTrue(token)
            assert token
            for command in ("expand", "collapse"):
                result = json.loads(call("desktop_" + command, ref_id=token, timeout_ms=500))
                self.assertTrue(result["ok"], result)
                states = json.loads(call("desktop_get", ref_id=token, property="states"))["data"]["value"]
                self.assertEqual("expanded" in states, command == "expand")
                self.assertEqual(bool(reference(self.observe(), "link", "Shipping guide")), command == "expand")

    def test_disclosure_rejections(self) -> None:
        tree = self.observe()
        for name, code in (("Ordinary", "ACTION_NOT_SUPPORTED"), ("Disabled accordion", "ACTION_NOT_SUPPORTED"),
                           ("Unresponsive accordion", "ACTION_NOT_SUPPORTED")):
            ref = reference(tree, "button", name)
            self.assertTrue(ref)
            p = subprocess.run([BINARY, "expand", ref], capture_output=True, text=True, timeout=5)
            self.assertEqual(p.returncode, 1)
            error = json.loads(p.stdout)["error"]
            self.assertEqual(error["code"], code)
            self.assertEqual(error["disposition"]["delivery"], "not_delivered")


class DisclosureProtocol(unittest.TestCase):
    def test_field_stdin_preflight(self) -> None:
        for raw in (b"private-marker\xff", b"private-marker\x00", b"x"*131073):
            result = subprocess.run([BINARY,"set-value","@smissing:e1","--stdin"],input=raw,capture_output=True,timeout=4)
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stdout)["error"]["code"],"INVALID_ARGS")
            self.assertNotIn(b"private-marker",result.stdout+result.stderr)
        for raw in (b"", b"x"*131072, b"line\r\n"):
            result = subprocess.run([BINARY,"set-value","@smissing:e1","--stdin"],input=raw,capture_output=True,timeout=4)
            self.assertEqual(json.loads(result.stdout)["error"]["code"],"SNAPSHOT_NOT_FOUND")
        for args in (["--stdin","other"],["other","--stdin"],["--stdin","--stdin"]):
            result = subprocess.run([BINARY,"set-value","@smissing:e1",*args],input=b"",capture_output=True,timeout=4)
            self.assertEqual(result.returncode,2)

    def test_field_arguments(self) -> None:
        token = "@smissing:e1"
        for args in (["--timeout-ms=10"], ["hello","--timeout-ms=10","--timeout-ms=20"],
                     ["hello","--timeout-ms=-1"], ["hello","trailing"]):
            self.assertEqual(subprocess.run([BINARY,"set-value",token,*args],capture_output=True).returncode,2)
        literal = subprocess.run([BINARY,"set-value",token,"--","--timeout-ms=10"],capture_output=True)
        self.assertEqual(literal.returncode,1)
        self.assertEqual(json.loads(literal.stdout)["command"],"set-value")

    def test_disclosure_timeout_schema(self) -> None:
        response = run_driver("mcp", stdin=json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/list"})+"\n")
        for name in ("desktop_expand","desktop_collapse","desktop_focus","desktop_check","desktop_uncheck","desktop_toggle","desktop_click","desktop_clear","desktop_set_value"):
            tool = next(t for t in json.loads(response)["result"]["tools"] if t["name"] == name)
            self.assertEqual(tool["inputSchema"]["properties"]["timeout_ms"]["default"], 5000)
            for bad in (-1, True, 1.2, "50", None):
                frame = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                         "params":{"name":name,"arguments":{"ref_id":"@sx:e1","timeout_ms":bad}}}
                result = json.loads(run_driver("mcp", stdin=json.dumps(frame)+"\n"))
                self.assertEqual(result["error"]["code"], -32602)


class NativeDisclosure(unittest.TestCase):
    def test_native_triangle(self) -> None:
        app = "FerroInspectorFixture"
        fixture = Fixture(build_fixture(app, "tests/fixtures/Disclosure.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        tree = json.loads(run_driver("snapshot", "--app", app))["data"]["tree"]
        item = next(node for node in tree["children"] if node.get("name") == "Details")
        self.assertEqual(item["role"], "disclosure")
        self.assertEqual(item["available_actions"], ["Click", "Expand", "Collapse"])
        self.assertEqual(item["value"], "0")
        token = item["ref_id"]
        for cmd, expected in (("expand", "1"), ("collapse", "0")):
            result = json.loads(run_driver(cmd, token, "--timeout-ms", "0"))["data"]
            self.assertEqual(result["disposition"]["delivery"], "delivered_verified")
            self.assertEqual(result["post_state"]["value"], expected)
            self.assertEqual(read_event(fixture), "Details " + expected + " active=false")
            self.assertEqual(json.loads(run_driver("get", token, "--property", "value"))["data"]["value"], expected)
            state = json.loads(run_driver("is", token, "--property", "expanded"))["data"]
            self.assertTrue(state["applicable"])
            self.assertEqual(state["result"], expected == "1")

    def test_native_timeout_and_contradiction(self) -> None:
        app = "FerroInspectorFixture"
        fixture = Fixture(build_fixture(app, "tests/fixtures/Disclosure.swift"), "--refusals")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        tree = json.loads(run_driver("snapshot", "--app", app))["data"]["tree"]
        ref = reference(tree, "disclosure", "Details")
        self.assertTrue(ref)
        for ms in ("0","90"):
            start = time.monotonic()
            p = subprocess.run([BINARY,"expand","--timeout-ms",ms,ref],capture_output=True,text=True,timeout=4)
            self.assertEqual(p.returncode,1)
            error = json.loads(p.stdout)["error"]
            self.assertEqual(error["code"],"ACTION_FAILED" if ms=="0" else "TIMEOUT")
            details = error["details"]
            if ms!="0":
                self.assertEqual(details["kind"],"actionability_timeout")
                self.assertGreaterEqual(details["elapsed_ms"],int(ms))
                self.assertTrue(error["recovery"]["requires_fresh_snapshot"])
                details = details["last_report"]["report"]
            self.assertIn({"check":"enabled","status":"fail","reason":"live enabled state is false"},
                          details["checks"])
            self.assertEqual(error["disposition"]["delivery"],"not_delivered")
            self.assertGreaterEqual(time.monotonic()-start, int(ms)/1000)
        revert = reference(tree, "disclosure", "Revert")
        self.assertTrue(revert)
        p = subprocess.run([BINARY,"expand",revert],capture_output=True,text=True,timeout=4)
        self.assertEqual(p.returncode,1)
        error = json.loads(p.stdout)["error"]
        self.assertEqual(error["code"],"ACTION_FAILED")
        self.assertEqual(error["details"]["kind"],"post_action_verification")
        self.assertEqual(error["disposition"]["retry"],"unsafe")
        self.assertEqual(read_event(fixture), "Details 0 active=false")
