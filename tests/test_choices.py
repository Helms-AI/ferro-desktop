"""Native controls report each delivery independently of the driver."""
import json
import platform
import selectors
import subprocess
import unittest
from typing import TypedDict

from fixture_app import Fixture, build_fixture
from test_interop import BINARY, run_driver


class Choice(TypedDict):
    role: str
    name: str
    ref_id: str
    states: list[str]
    value: str
    available_actions: list[str]


@unittest.skipUnless(platform.system() == "Darwin", "Requires AppKit")
class Choices(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture("FerroChoiceFixture", "tests/fixtures/Choices.swift")

    def setUp(self) -> None:
        self.fixture = Fixture(self.bundle)
        self.addCleanup(self.fixture.close)
        self.event("ready")
        snap = json.loads(run_driver("snapshot", "--app", "FerroChoiceFixture"))
        self.rows: dict[str, Choice] = {row["name"]: row for row in snap["data"]["tree"]["children"]}

    def event(self, expected: str) -> None:
        with selectors.DefaultSelector() as events:
            events.register(self.fixture.stdout, selectors.EVENT_READ)
            if expected:
                self.assertTrue(events.select(2), expected)
                self.assertEqual(self.fixture.stdout.readline().strip(), expected)
            else:
                self.assertFalse(events.select(0.15), "Unexpected control delivery")

    def token(self, name: str) -> str:
        self.assertIn("ref_id", self.rows[name])
        return self.rows[name]["ref_id"]

    def test_choice_observations(self) -> None:
        for name, role, value, states in (("Subscribe", "checkbox", "0", []),
                                           ("Sync", "switch", "0", []),
                                           ("Disabled", "checkbox", "0", ["disabled"]),
                                           ("Partial", "checkbox", "2", ["indeterminate"])):
            with self.subTest(name=name):
                token = self.token(name)
                self.assertEqual(self.rows[name]["role"], role)
                self.assertEqual(self.rows[name]["value"], value)
                self.assertEqual(self.rows[name].get("states", []), states)
                actions = ["Click", "Toggle"] + ([] if name == "Disabled" else ["SetFocus"])
                self.assertEqual(self.rows[name]["available_actions"], actions)
                self.assertEqual(json.loads(run_driver("get", token, "--property", "states"))["data"]["value"], states)
                checked = json.loads(run_driver("is", token, "--property", "checked"))["data"]
                self.assertTrue(checked["applicable"])
                self.assertFalse(checked["result"])
        self.event("")

    def test_choice_idempotence(self) -> None:
        ref = self.token("Subscribe")
        for command, value, delivered in (("check", "1", True), ("check", "1", False),
                                          ("toggle", "0", True), ("uncheck", "0", False),
                                          ("toggle", "1", True), ("uncheck", "0", True)):
            data = json.loads(run_driver(command, ref))["data"]
            self.assertEqual(data["action"], command)
            self.assertEqual(data["details"]["verification_scope"], "element_state")
            self.assertEqual(data["post_state"]["value"], value)
            self.assertEqual(data["steps"][0]["label"], "AXPress" if delivered else "AlreadyInState")
            self.assertTrue(data["steps"][0]["verified"])
            self.assertEqual(data["disposition"], {"delivery": "delivered_verified", "retry": "unsafe"}
                             if delivered else {"delivery": "not_delivered", "retry": "safe"})
            self.event("Subscribe " + value + " active=false" if delivered else "")
            self.assertEqual(json.loads(run_driver("get", ref, "--property", "value"))["data"]["value"], value)
            self.assertEqual(json.loads(run_driver("is", ref, "--property", "checked"))["data"]["result"], value == "1")
            found = json.loads(run_driver("find", "--app", "FerroChoiceFixture", "--name", "Subscribe", "--first"))
            self.assertEqual(found["data"]["match"]["states"], ["checked"] if value == "1" else [])

    def test_choice_deadlines(self) -> None:
        disabled = self.token("Disabled")
        for action in ("check", "uncheck", "toggle"):
            for ms, code in (("0", "ACTION_FAILED"), ("90", "TIMEOUT")):
                result = subprocess.run([BINARY, action, disabled, "--timeout-ms="+ms],
                                        capture_output=True, text=True, timeout=3)
                self.assertEqual(result.returncode, 1)
                error = json.loads(result.stdout)["error"]
                self.assertEqual(error["code"], code)
                self.assertEqual(error["disposition"]["delivery"], "not_delivered")
                details = error["details"]
                if ms != "0":
                    self.assertEqual(error["recovery"],{"strategy":"inspect_state_then_retry_original",
                        "retryable":True,"requires_fresh_snapshot":True,"retry_after_ms":250})
                    self.assertEqual(details["timeout_ms"],int(ms or "5000"))
                    self.assertGreaterEqual(details["elapsed_ms"],details["timeout_ms"])
                    self.assertEqual(details["last_report"]["phase"],"preflight")
                    details = details["last_report"]["report"]
                self.assertFalse(details["actionable"])
                self.assertIn({"check":"enabled","reason":"live enabled state is false","status":"fail"},
                              details["checks"])
        self.event("")
        ref = self.token("Subscribe")
        for action, value in (("check", "1"), ("toggle", "0")):
            data = json.loads(run_driver(action, ref, "--timeout-ms", "500"))["data"]
            self.assertEqual(data["post_state"]["value"], value)
            self.event("Subscribe " + value + " active=false")
        self.event("")

    def test_choice_single_delivery(self) -> None:
        for name, code, delivery in (("Ordinary", "ACTION_NOT_SUPPORTED", "not_delivered"),
                                     ("Disabled", "TIMEOUT", "not_delivered"),
                                     ("Revert", "ACTION_FAILED", "delivered_unverified")):
            result = subprocess.run([BINARY, "check", self.token(name)], capture_output=True, text=True, timeout=8)
            self.assertEqual(result.returncode, 1)
            error = json.loads(result.stdout)["error"]
            self.assertEqual(error["code"], code)
            self.assertEqual(error["disposition"]["delivery"], delivery)
            if name == "Revert":
                self.assertEqual(error["disposition"]["retry"], "unsafe")
                self.event("Revert 0 active=false")
            self.event("")

    def test_choice_switch_and_mixed(self) -> None:
        for name in ("Sync", "Partial"):
            data = json.loads(run_driver("check", self.token(name)))["data"]
            self.assertEqual(data["post_state"]["states"], ["checked"])
            self.event(name + " 1 active=false")
            self.event("")

    def test_choice_two_clients_check_once(self) -> None:
        with subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as first, \
             subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as second:
            try:
                refs: list[str] = []
                for client in (first, second):
                    assert client.stdin and client.stdout
                    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                               "params": {"name": "desktop_find", "arguments": {
                                   "app": "FerroChoiceFixture", "name": "Delayed", "first": True}}}
                    client.stdin.write(json.dumps(request) + "\n")
                    client.stdin.flush()
                    refs.append(json.loads(client.stdout.readline())["result"]["structuredContent"]["data"]["match"]["ref_id"])
                for client, ref in zip((first, second), refs, strict=True):
                    assert client.stdin
                    client.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                       "params": {"name": "desktop_check", "arguments": {"ref_id": ref}}}) + "\n")
                    client.stdin.flush()
                labels: list[str] = []
                for client in (first, second):
                    assert client.stdout
                    with selectors.DefaultSelector() as events:
                        events.register(client.stdout, selectors.EVENT_READ)
                        self.assertTrue(events.select(5))
                    result = json.loads(client.stdout.readline())["result"]["structuredContent"]
                    self.assertTrue(result["ok"], result)
                    labels.append(result["data"]["steps"][0]["label"])
                self.assertCountEqual(labels, ["AXPress", "AlreadyInState"])
                self.event("Delayed 0 active=false")
                self.event("")
            finally:
                for client in (first, second):
                    assert client.stdin
                    client.stdin.close()

    def test_choice_busy_refuses_before_delivery(self) -> None:
        import contextlib
        import sqlite3
        from pathlib import Path
        cache = Path(subprocess.check_output(["getconf", "DARWIN_USER_CACHE_DIR"], text=True).strip())
        path = cache / "ferro-desktop-actions-v1.sqlite3"
        path.touch(mode=0o600, exist_ok=True)
        with contextlib.closing(sqlite3.connect(path)) as lease:
            lease.execute("BEGIN IMMEDIATE")
            token = self.token("Subscribe")
            self.assertEqual(json.loads(run_driver("get", token, "--property", "value"))["data"]["value"], "0")
            result = subprocess.run([BINARY, "check", token], capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 1)
            error = json.loads(result.stdout)["error"]
            self.assertEqual(error["code"], "TIMEOUT")
            self.assertEqual(error["disposition"]["delivery"], "not_delivered")
            self.event("")
        self.assertTrue(json.loads(run_driver("check", token))["ok"])
        self.event("Subscribe 1 active=false")
