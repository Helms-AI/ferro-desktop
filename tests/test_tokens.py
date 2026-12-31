"""Check action routing with an independent WebKit URL observer."""
import json
import platform
import subprocess
import time
import unittest
from typing import TypedDict
from fixture_app import Fixture, build_fixture
from test_browser import read_event
from test_interop import BINARY, run_driver


class Element(TypedDict, total=False):
    role: str
    label: str
    element_token: str
    url: str
    ref_id: str


class State(TypedDict):
    elements: list[Element]
    pid: int
    window_id: int
    snapshot_id: str
    ui_tree_revision: int


class Refusal(TypedDict):
    code: str
    current: int
    expected: int


class Action(State, total=False):
    refusal: Refusal
    route: str
    delivery: dict[str, str]
    effect: str
    status: str
    summary: str


class Reply(TypedDict, total=False):
    isError: bool
    structuredContent: Action
    content: list[dict[str, str]]


def link(tree: State) -> str:
    return next(e["element_token"] for e in tree["elements"] if e.get("url") == "fixture://catalog/new")


@unittest.skipUnless(platform.system() == "Darwin", "Requires WebKit")
class Tokens(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture("FerroBrowserFixture", "tests/fixtures/Browser.swift")

    def setUp(self) -> None:
        self.browser = Fixture(self.bundle)
        self.addCleanup(self.browser.close)
        self.assertEqual(read_event(self.browser), "fixture://catalog/ active=false")
        started = time.monotonic()
        ready = subprocess.run([BINARY, "wait", "--app", "FerroBrowserFixture", "--text", "Open edition",
                                "--timeout", "10000"], capture_output=True, text=True, timeout=15)
        if ready.returncode:
            self.fail(f"Browser wait exited {ready.returncode} after {time.monotonic()-started:.3f}s "
                      f"with {ready.stdout or ready.stderr}")
        window = json.loads(run_driver("list-windows", "--app", "FerroBrowserFixture"))["data"][0]
        self.assertEqual(window["pid"], self.browser.pid)
        self.args: dict[str, str | int] = {"pid": self.browser.pid, "window_id": int(window["id"][2:]),
                                           "include_screenshot": False, "tree_format": "both", "timeout_ms": 10000}
        self.sequence = 0
        self.start("--legacy-mcp")

    def start(self, *flags: str) -> None:
        self.server = subprocess.Popen([BINARY, "mcp", *flags], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, self.server)

    @staticmethod
    def stop(server: subprocess.Popen[str]) -> None:
        assert server.stdin and server.stdout
        server.stdin.close()
        server.wait(timeout=4)
        server.stdout.close()

    def request(self, name: str, **args: str | int | dict[str, str | int]) -> Reply:
        assert self.server.stdin
        self.sequence += 1
        packet = {"jsonrpc": "2.0", "id": self.sequence, "method": "tools/call",
                  "params": {"name": name, "arguments": args}}
        self.server.stdin.write(json.dumps(packet) + "\n")
        self.server.stdin.flush()
        raw = json.loads(read_event(self.server))
        self.assertEqual(raw["id"], self.sequence)
        self.assertIn("result", raw)
        response: Reply = raw["result"]
        return response

    def test_cua_token_filtered_click(self) -> None:
        tree = self.request("get_window_state", **self.args, query="edition")["structuredContent"]
        token = link(tree)
        self.assertRegex(token, r"^s[0-9a-f]{8}:14$")
        result = self.request("click", element_token=token, post_action_wait="none", action="press",
                              delivery_mode="background", ui_tree_revision=tree["ui_tree_revision"],
                              target={"kind": "window", "pid": tree["pid"], "window_id": tree["window_id"]})
        self.assertFalse(result.get("isError"), result)
        info = result["structuredContent"]
        self.assertEqual(info["route"], "accessibility")
        self.assertEqual(info["effect"], "unverifiable")
        self.assertEqual(info["delivery"], {"mode": "background"})
        self.assertEqual(result["content"][0]["text"], info["summary"])
        self.assertEqual(read_event(self.browser), "fixture://catalog/new active=false")
        self.assertTrue(self.request("click", element_token=token)["isError"])

    def test_cua_token_refusals(self) -> None:
        state = self.request("get_window_state", **self.args)["structuredContent"]
        token = link(state)
        args: list[dict[str, str | int]] = [
            {"pid": 1}, {"window_id": 1}, {"action": "unsupported"}, {"delivery_mode": "foreground"},
            {"button": "right"}, {"count": 2}, {"x": 1}, {"ui_tree_revision": "bad"}, {"extra": True}]
        for options in args:
            result = self.request("click", element_token=token, **options)
            self.assertTrue(result.get("isError"), options)
        stale = self.request("click", element_token=token, ui_tree_revision=1)["structuredContent"]
        self.assertEqual(stale["status"], "refused")
        self.assertEqual(stale["refusal"]["code"], "stale_revision")
        self.assertEqual(stale["refusal"]["current"], state["ui_tree_revision"])
        self.assertEqual(stale["refusal"]["expected"], 1)
        protected = next(e for e in state["elements"] if e.get("label") == "Private field" and e["role"] == "AXTextField")
        refused = self.request("set_value", element_token=protected["element_token"], value="do-not-echo")
        self.assertTrue(refused["isError"])
        self.assertNotIn("do-not-echo", str(refused))
        fresh = self.request("get_window_state", **self.args)["structuredContent"]
        stale = self.request("click", element_token=token)["structuredContent"]
        self.assertEqual(stale["refusal"]["code"], "stale_element_token")
        self.assertFalse(self.request("click", element_token=link(fresh)).get("isError"))
        self.assertEqual(read_event(self.browser), "fixture://catalog/new active=false")

    def test_cua_token_edit_submit(self) -> None:
        self.start()
        tree = self.request("get_window_state", **self.args)["structuredContent"]
        field = next(e for e in tree["elements"] if e.get("label") == "Search catalog" and e["role"] == "AXTextField")
        button = next(e for e in tree["elements"] if e["role"] == "AXButton")
        self.assertFalse(self.request("desktop_focus", ref_id=field["ref_id"])["isError"])
        result = self.request("set_value", element_token=field["element_token"], value="Ferro42",
                              pid=tree["pid"], window_id=tree["window_id"], post_action_wait="none")
        self.assertFalse(result.get("isError"), result)
        self.assertNotIn("Ferro42", str(result))
        self.assertEqual(result["structuredContent"]["route"], "accessibility")
        self.assertFalse(self.request("click", element_token=button["element_token"]).get("isError"))
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q=Ferro42 active=false")

    def test_cua_token_cross_session(self) -> None:
        cli = ("--session", "cua-test", "call")
        state: State = json.loads(run_driver(*cli, "get_window_state", json.dumps(self.args)))
        options = json.dumps({"element_token": link(state), "ui_tree_revision": state["ui_tree_revision"]})
        self.assertTrue(self.request("click", element_token=link(state))["isError"])
        other = subprocess.run([BINARY, "--session", "other", "call", "click", options], capture_output=True, text=True)
        self.assertEqual(other.returncode, 1)
        self.assertEqual(json.loads(other.stderr)["refusal"]["code"], "stale_element_token")
        result = json.loads(run_driver(*cli, "click", options))
        self.assertEqual(result["route"], "accessibility")
        self.assertEqual(read_event(self.browser), "fixture://catalog/new active=false")

    def test_cua_token_retired_across_clients(self) -> None:
        self.start("--session", "cua-refresh")
        old = self.request("get_window_state", **self.args)["structuredContent"]
        cli = ("--session", "cua-refresh", "call")
        fresh: State = json.loads(run_driver(*cli, "get_window_state", json.dumps(self.args)))
        self.assertNotEqual(old["snapshot_id"], fresh["snapshot_id"])
        refused = self.request("click", element_token=link(old))
        self.assertTrue(refused.get("isError"), refused)
        self.assertEqual(refused["structuredContent"]["refusal"]["code"], "stale_element_token")
        result = self.request("click", element_token=link(fresh))
        self.assertFalse(result.get("isError"), result)
        self.assertEqual(read_event(self.browser), "fixture://catalog/new active=false")

    def test_text_only_token_click(self) -> None:
        self.start("--text-only")
        self.assertFalse(self.request("start_session",session="text").get("isError"))
        args = {**self.args,"include_screenshot":True}
        result = self.request("get_window_state",**args,session="text")
        self.assertEqual([block["type"] for block in result["content"]],["text"])
        token = link(result["structuredContent"])
        denied = self.request("click",session="sibling",element_token=token)
        self.assertEqual(denied["structuredContent"]["refusal"]["code"],"stale_element_token")
        self.assertFalse(self.request("click",session="text",element_token=token).get("isError"))
        self.assertEqual(read_event(self.browser),"fixture://catalog/new active=false")

    def test_private_session_preserves_cli_handoff(self) -> None:
        self.start("--legacy-mcp","--session","cua-local")
        self.assertFalse(self.request("start_session",session="private").get("isError"))
        private = self.request("get_window_state",**self.args,session="private")["structuredContent"]
        self.assertFalse(self.request("end_session",session="private").get("isError"))
        denied = self.request("click",session="private",element_token=link(private))
        self.assertEqual(denied["structuredContent"]["refusal"]["code"],"session_ended")
        cli = ("--session","cua-local","call")
        shared: State = json.loads(run_driver(*cli,"get_window_state",json.dumps(self.args)))
        result = self.request("click",element_token=link(shared))
        self.assertFalse(result.get("isError"),result)
        self.assertEqual(read_event(self.browser),"fixture://catalog/new active=false")

    def test_cua_session_end_retires_only_its_tokens(self) -> None:
        for label in ("first","second"):
            self.assertFalse(self.request("start_session",session=label).get("isError"))
        first = self.request("get_window_state",**self.args,session="first")["structuredContent"]
        second = self.request("get_window_state",**self.args,session="second")["structuredContent"]
        self.assertFalse(self.request("end_session",session="first").get("isError"))
        self.assertFalse(self.request("start_session",session="first").get("isError"))
        stale = self.request("click",session="first",element_token=link(first))
        self.assertEqual(stale["structuredContent"]["refusal"]["code"],"stale_element_token")
        self.assertFalse(self.request("click",session="second",element_token=link(second)).get("isError"))
        self.assertEqual(read_event(self.browser),"fixture://catalog/new active=false")

    def test_cua_token_labels_are_isolated(self) -> None:
        state = self.request("get_window_state", **self.args, session="first")["structuredContent"]
        wrong = self.request("click", element_token=link(state), session="second")
        self.assertTrue(wrong.get("isError"), wrong)
        self.assertEqual(wrong["structuredContent"]["refusal"]["code"], "stale_element_token")
        probe = self.request("click", element_token=link(state), session="second", ui_tree_revision=1)
        self.assertEqual(probe["structuredContent"]["refusal"]["code"], "stale_element_token")
        self.assertNotIn("current", probe["structuredContent"]["refusal"])
        self.assertTrue(self.request("click", element_token=link(state)).get("isError"))
        self.assertFalse(self.request("click", element_token=link(state), session="first").get("isError"))
        self.assertEqual(read_event(self.browser), "fixture://catalog/new active=false")

    def test_cua_token_another_label_does_not_retire(self) -> None:
        state = self.request("get_window_state", **self.args, session="first")["structuredContent"]
        self.request("get_window_state", **self.args, session="second")
        result = self.request("click", element_token=link(state), session="first")
        self.assertFalse(result.get("isError"), result)
        self.assertEqual(read_event(self.browser), "fixture://catalog/new active=false")

    def test_cua_token_label_cli(self) -> None:
        cli = ("--session", "token-label", "call")
        state: State = json.loads(run_driver(*cli, "get_window_state", json.dumps({**self.args, "session": "one"})))
        bad = subprocess.run([BINARY, *cli, "click", json.dumps({"element_token": link(state), "session": "two"})],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1, bad.stdout)
        self.assertEqual(json.loads(bad.stderr)["refusal"]["code"], "stale_element_token")
        result = json.loads(run_driver(*cli, "click", json.dumps({"element_token": link(state), "session": "one"})))
        self.assertEqual(result["route"], "accessibility")
        self.assertEqual(read_event(self.browser), "fixture://catalog/new active=false")
