"""Check filtered trees and the native paths behind their public references."""
import json
import platform
import selectors
import subprocess
import unittest
from test_browser import read_event, reference
from test_interop import BINARY, run_driver
from fixture_app import Fixture, build_fixture


class ShapeProtocol(unittest.TestCase):
    def test_discovery(self) -> None:
        catalog = json.loads(run_driver("mcp", stdin='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'))
        props = next(tool["inputSchema"]["properties"] for tool in catalog["result"]["tools"]
                     if tool["name"] == "desktop_snapshot")
        help_text = run_driver("snapshot", "--help")
        for key in ("interactive_only", "compact", "skeleton"):
            self.assertEqual(props[key]["type"], "boolean")
            self.assertIn("--" + key.replace("_", "-"), help_text)

    def test_invalid_switches(self) -> None:
        for args in [("-i", "--interactive-only"), ("--skeleton", "--skeleton"), ("--compact", "--compact")]:
            reply = subprocess.run([BINARY, "snapshot", "--app", "MissingFixture", *args],
                                   capture_output=True, timeout=5)
            self.assertEqual(json.loads(reply.stdout)["error"]["code"], "INVALID_ARGS")
        for key in ("interactive_only", "compact", "skeleton"):
            request = {"jsonrpc":"2.0", "method":"tools/call", "id":1,
                       "params":{"name":"desktop_snapshot", "arguments":{"app":"MissingFixture", key:"true"}}}
            self.assertEqual(json.loads(run_driver("mcp", stdin=json.dumps(request)+"\n"))["error"]["code"], -32602)


@unittest.skipUnless(platform.system() == "Darwin", "Requires AppKit")
class Shape(unittest.TestCase):
    app = "FerroOutlineFixture"

    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture(cls.app, "tests/fixtures/Outline.swift")

    def setUp(self) -> None:
        fixture = Fixture(self.bundle)
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready active=false")
        self.session = ("--session", f"outline-{fixture.pid}")

    def snapshot(self, *opts: str) -> str:
        return run_driver(*self.session, "snapshot", "--app", self.app, *opts)

    def test_interactive(self) -> None:
        for flag in ("-i", "--interactive-only"):
            data = json.loads(self.snapshot(flag))["data"]
            self.assertNotIn("statictext", str(data["tree"]))
            self.assertIn("Archived", str(data["tree"]))
            ref = reference(data["tree"], "button", "Open manual")
            self.assertEqual(json.loads(run_driver(*self.session, "get", ref, "--property", "role"))["data"]["value"], "button")

    def test_compact_preserves_bounds(self) -> None:
        for opts in ([], ["--include-bounds"]):
            first = json.loads(self.snapshot("--compact", *opts))["data"]["tree"]["children"][0]
            self.assertEqual(first["role"], "group")
            self.assertNotIn("name", first)
            self.assertEqual("bounds" in first, bool(opts))
            self.assertEqual(first["children"][0]["name"], "Sections")

    def test_skeleton(self) -> None:
        for depth, name in [(24, "Manuals"), (1, "Sections")]:
            data = json.loads(self.snapshot("--skeleton", "-i", "--max-depth", str(depth)))["data"]
            self.assertEqual(data["ref_count"], 1)
            self.assertNotIn("statictext", str(data["tree"]))
            self.assertNotIn("Open manual", str(data["tree"]))
            ref = reference(data["tree"], "group", name)
            self.assertTrue(ref)
            denied = subprocess.run([BINARY, "snapshot", "--root", ref], capture_output=True, timeout=5)
            self.assertEqual(json.loads(denied.stdout)["error"]["code"], "SNAPSHOT_NOT_FOUND")
            drill = json.loads(run_driver(*self.session, "snapshot", "--root", ref, "--skeleton"))["data"]["tree"]
            self.assertEqual(drill["name"], name)
            self.assertTrue(reference(drill, "button", "Open manual"))

    def test_depth_boundary(self) -> None:
        self.assertIn("Open manual", self.snapshot("--max-depth", "50"))
        result = subprocess.run([BINARY,"snapshot","--app",self.app,"--max-depth","51"],capture_output=True,timeout=5)
        self.assertEqual(json.loads(result.stdout)["error"]["code"],"INVALID_ARGS")

    def test_logical_depth(self) -> None:
        tree = json.loads(self.snapshot("--max-depth", "1"))["data"]["tree"]
        section = tree["children"][0]["children"][0]
        self.assertEqual((section["name"], section["children_count"]), ("Sections", 1))

    def test_mcp(self) -> None:
        for enabled in (True, False):
            args = {"app":self.app, "skeleton":enabled, "interactive_only":enabled, "compact":enabled}
            req = {"jsonrpc":"2.0", "method":"tools/call", "id":1,
                   "params":{"name":"desktop_snapshot", "arguments":args}}
            reply = json.loads(run_driver("mcp", stdin=json.dumps(req)+"\n"))["result"]
            self.assertFalse(reply["isError"], reply)
            body = reply["content"][0]["text"]
            self.assertEqual("Open manual" in body, not enabled)
            self.assertEqual("Reading progress" in body, not enabled)
            self.assertIn("Manuals", body)


@unittest.skipUnless(platform.system() == "Darwin", "Requires AppKit")
class WindowReadiness(unittest.TestCase):
    def test_compact_after_deferred_window(self) -> None:
        name = "FerroDeferredOutline"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Outline.swift"), "--defer-window")
        self.addCleanup(fixture.close)
        with selectors.DefaultSelector() as events:
            events.register(fixture.stdout, selectors.EVENT_READ)
            self.assertFalse(events.select(0.25), "Fixture signaled readiness with no visible window")
        fixture.lease.with_name("show").touch()
        self.assertEqual(read_event(fixture), "ready active=false")
        result = json.loads(run_driver("--session", f"deferred-{fixture.pid}", "snapshot",
                                       "--app", name, "--compact", "--include-bounds"))
        group = result["data"]["tree"]["children"][0]
        self.assertIn("bounds", group)
        self.assertEqual(group["children"][0]["name"], "Sections")


class ShapeBudget(unittest.TestCase):
    def test_raw_depth_exhaustion(self) -> None:
        name = "FerroDeepOutline"
        fixture = Fixture(build_fixture(name,"tests/fixtures/Outline.swift"),"--deep")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready active=false")
        data = json.loads(run_driver("snapshot","--app",name,"--max-depth","50"))["data"]
        self.assertFalse(data["complete"])
        self.assertTrue(data["truncated"])
        node = data["tree"]
        for _ in range(50):
            node = node["children"][0]
        self.assertTrue(node["subtree_truncated"])
        self.assertEqual(node["children_count"],1)
        self.assertEqual(data["nodes_observed"],53)
