"""Independent checks for the macOS provider. Never request permission."""
import ctypes
import json
import platform
import selectors
import subprocess
import unittest
from test_interop import run_driver
from fixture_app import Fixture, build_fixture


def preflight(symbol: str) -> str:
    framework = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
    check = framework[symbol]
    check.argtypes = []
    check.restype = ctypes.c_bool
    return "granted" if check() else "denied"


@unittest.skipUnless(platform.system() == "Darwin", "Requires macOS")
class MacOS(unittest.TestCase):
    def test_permissions(self) -> None:
        result = json.loads(run_driver("permissions"))
        self.assertTrue(result["ok"])
        self.assertEqual(result["command"], "permissions")
        data = result["data"]
        self.assertEqual(data["accessibility"]["state"], preflight("AXIsProcessTrusted"))
        self.assertEqual(data["screen_recording"]["state"], preflight("CGPreflightScreenCaptureAccess"))
        self.assertIn(data["automation"]["state"], ("granted", "denied", "unknown"))

    def test_mcp_permissions(self) -> None:
        messages = """{"jsonrpc":"2.0","id":1,"method":"tools/list"}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"desktop_permissions","arguments":{}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"desktop_permissions","arguments":{"request":true}}}
"""
        tools, call, refused = map(json.loads, run_driver("mcp", stdin=messages).splitlines())
        self.assertIn("desktop_permissions", [t["name"] for t in tools["result"]["tools"]])
        self.assertEqual(call["result"]["structuredContent"], json.loads(run_driver("permissions")))
        self.assertEqual(refused["error"]["code"], -32602)


@unittest.skipUnless(platform.system() == "Darwin", "Requires macOS")
class Windows(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture("FerroWindowFixture", "tests/fixtures/Windows.swift")

    def setUp(self) -> None:
        self.app = Fixture(self.bundle)
        self.addCleanup(self.app.close)
        assert self.app.stdout
        with selectors.DefaultSelector() as selector:
            selector.register(self.app.stdout, selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(self.app.stdout.readline(), "ready\n")

    def test_list_apps(self) -> None:
        result = json.loads(run_driver("list-apps", "--app", "ferrowindowfixture"))
        self.assertEqual(result["command"], "list-apps")
        apps = result["data"]["apps"]
        self.assertEqual(len(apps), 1)
        self.assertEqual(apps[0]["pid"], self.app.pid)
        self.assertEqual(apps[0]["name"], "FerroWindowFixture")
        self.assertEqual(apps[0]["presentation"], "background")
        self.assertRegex(apps[0]["process_instance"], r"^macos-proc-v1:[0-9]+:[0-9]+$")
        self.assertEqual(json.loads(run_driver("list-apps", "--app", "FerroWindowFixtureAbsent"))["data"]["apps"], [])
        message = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_list_apps","arguments":{"app":"FerroWindowFixt"}}}\n'
        self.assertEqual(json.loads(run_driver("mcp", stdin=message))["result"]["structuredContent"], result)

    def test_skip_prohibited_process(self) -> None:
        helper = Fixture(self.bundle, "--prohibited")
        self.addCleanup(helper.close)
        self.assertEqual(helper.stdout.readline(), "ready\n")
        apps = json.loads(run_driver("list-apps", "--app", "FerroWindowFixture"))["data"]["apps"]
        self.assertEqual([row["pid"] for row in apps], [self.app.pid])

    def test_escaped_app_filter(self) -> None:
        request = r'{"jsonrpc":"2.0","method":"tools/call","id":2,"params":{"name":"desktop_list_apps","arguments":{"app":"\u0046erroWindowFixture"}}}'
        apps = json.loads(run_driver("mcp", stdin=request + "\n"))["result"]["structuredContent"]["data"]["apps"]
        self.assertEqual([row["pid"] for row in apps], [self.app.pid])

    def test_native_window_titles(self) -> None:
        result = json.loads(run_driver("list-windows", "--app", "FerroWindowFixture"))
        self.assertEqual(result["command"], "list-windows")
        rows = result["data"]
        self.assertEqual(len(rows), 2)
        self.assertEqual({row["title"] for row in rows}, {'Ferro "One" • café', 'Ferro "Two" • café'})
        self.assertEqual(len({row["id"] for row in rows}), 2)
        for row in rows:
            self.assertRegex(row["id"], r"^w-[0-9]+$")
            self.assertEqual(row["pid"], self.app.pid)
            self.assertEqual(row["bounds"]["width"], 340)
            self.assertFalse(row["is_focused"])
            self.assertTrue(row["accessible"])
            self.assertTrue(row["visible"])
        message = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_list_windows","arguments":{"app":"FerroWindowFixture"}}}\n'
        self.assertEqual(json.loads(run_driver("mcp", stdin=message))["result"]["structuredContent"], result)

    def test_missing_window_owner(self) -> None:
        result = subprocess.run([".build/ferro-desktop", "list-windows", "--app", "FerroWindowFixtureAbsent"],
                                capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("APP_NOT_FOUND", result.stdout)
        message = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_list_windows","arguments":{"app":"FerroWindowFixtureAbsent"}}}\n'
        reply = json.loads(run_driver("mcp", stdin=message))["result"]
        self.assertTrue(reply["isError"])
        self.assertEqual(reply["structuredContent"], json.loads(result.stdout))

    def test_windows_schema_and_geometry(self) -> None:
        catalog = json.loads(run_driver("mcp", stdin='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'))
        schema = next(t["inputSchema"] for t in catalog["result"]["tools"] if t["name"] == "desktop_list_windows")
        self.assertEqual(schema.get("required"), ["app"])

    def test_coordinate_wire_type(self) -> None:
        for row in json.loads(run_driver("list-windows", "--app", "FerroWindowFixture"))["data"]:
            for value in row["bounds"].values():
                self.assertIsInstance(value, float)

    def fixture_window(self, label: str) -> str:
        inventory = json.loads(run_driver("list-windows", "--app", "FerroWindowFixture"))
        return str(next(row["id"] for row in inventory["data"] if label in row["title"]))

    def test_snapshot_selects_only_requested_window(self) -> None:
        for label, other in (("One", "Two"), ("Two", "One")):
            window = self.fixture_window(label)
            raw = run_driver("snapshot", "--app", "FerroWindowFixture", "--window-id", window)
            result = json.loads(raw)
            self.assertNotIn("Select " + other, raw)
            self.assertTrue(result["ok"])
            self.assertEqual(result["command"], "snapshot")
            data = result["data"]
            self.assertEqual(data["app"], "FerroWindowFixture")
            self.assertEqual(data["window"], {"id": window, "title": f'Ferro "{label}" • café'})
            self.assertTrue(data["complete"])
            self.assertRegex(data["snapshot_id"], r"^s[0-9a-z]{4,13}$")
            self.assertEqual(data["tree"]["role"], "window")
            self.assertEqual(data["tree"]["name"], data["window"]["title"])
            children = data["tree"]["children"]
            button = next(c for c in children if c.get("name") == "Select " + label)
            self.assertEqual(button["role"], "button")
            self.assertIn("Click", button["available_actions"])
            self.assertEqual(button["ref_id"], "@" + data["snapshot_id"] + ":e1")
            self.assertEqual(data["ref_count"], 4)
            self.assertIn("disabled", next(c for c in children if c.get("name") == "Zoom")["states"])
            for child in children:
                self.assertLessEqual(set(child.get("available_actions", [])), {"Click", "SetFocus", "SetValue"})

    def test_snapshot_mcp_depth(self) -> None:
        window = self.fixture_window("One")
        args = {"max_depth": 0, "window_id": window, "app": "FerroWindowFixture"}
        message = {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                   "params": {"name": "desktop_snapshot", "arguments": args}}
        reply = json.loads(run_driver("mcp", stdin=json.dumps(message) + "\n"))["result"]
        cli = json.loads(run_driver("snapshot", "--window-id", window, "--max-depth", "0",
                                    "--app", "FerroWindowFixture"))
        mcp = reply["structuredContent"]
        self.assertEqual(json.loads(reply["content"][0]["text"]), mcp)
        self.assertNotEqual(cli["data"].pop("snapshot_id"), mcp["data"].pop("snapshot_id"))
        self.assertEqual(cli, mcp)
        self.assertEqual(cli["data"]["ref_count"], 0)
        self.assertEqual(cli["data"]["tree"]["children_count"], 5)
        self.assertNotIn("children", cli["data"]["tree"])

    def test_snapshot_rejects_ambiguous_and_missing_targets(self) -> None:
        for options, code in (([], "AMBIGUOUS_TARGET"), (["--window-id", "w-4294967295"], "WINDOW_NOT_FOUND")):
            result = subprocess.run([".build/ferro-desktop", "snapshot", "--app", "FerroWindowFixture", *options],
                                    capture_output=True, text=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(code, result.stdout)
            self.assertNotIn("Select One", result.stdout)

    def test_snapshot_invalid_filters_fail_closed(self) -> None:
        for args in ('{"app":"FerroWindowFixture","app":"another"}',
                     '{"app":"FerroWindowFixture","max_depth":-1}',
                     '{"app":"FerroWindowFixture","window_id":null}',
                     '{"app":"FerroWindowFixture","headed":true}'):
            message = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_snapshot","arguments":' + args + '}}'
            packet = json.loads(run_driver("mcp", stdin=message + "\n"))
            self.assertEqual(packet["error"]["code"], -32602)
            self.assertNotEqual(packet["error"]["message"], "Unknown tool")

    def test_live_reference_round_trip(self) -> None:
        window = self.fixture_window("Two")
        with subprocess.Popen([".build/ferro-desktop", "mcp"], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as server:
            assert server.stdin and server.stdout and self.app.stdout
            with selectors.DefaultSelector() as selector:
                selector.register(server.stdout, selectors.EVENT_READ)
                def call(n: int, name: str, args: dict[str, str]) -> str:
                    assert server.stdin and server.stdout
                    request = {"jsonrpc": "2.0", "id": n, "method": "tools/call",
                               "params": {"name": name, "arguments": args}}
                    server.stdin.write(json.dumps(request) + "\n")
                    server.stdin.flush()
                    self.assertTrue(selector.select(5))
                    line = server.stdout.readline()
                    self.assertEqual(json.loads(line)["id"], n)
                    return line

                args = {"app": "FerroWindowFixture", "window_id": window}
                snap = json.loads(call(1, "desktop_snapshot", args))["result"]["structuredContent"]["data"]
                button = snap["tree"]["children"][0]
                ref = {"ref_id": button["ref_id"]}
                read = json.loads(call(2, "desktop_get", ref))
                self.assertIn("result", read)
                self.assertEqual(read["result"]["structuredContent"]["data"],
                                 {"property": "text", "ref": ref["ref_id"], "value": "Select Two"})
                foreign = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": "desktop_click", "arguments": ref}}
                self.assertIn("SNAPSHOT_NOT_FOUND", run_driver("mcp", stdin=json.dumps(foreign) + "\n"))
                disabled = next(c for c in snap["tree"]["children"] if c.get("name") == "Zoom")
                self.assertTrue(json.loads(call(3, "desktop_click", {"ref_id": disabled["ref_id"]}))["result"]["isError"])
                click = json.loads(call(4, "desktop_click", ref))["result"]
                self.assertFalse(click["isError"], click)
                self.assertEqual(click["structuredContent"]["data"]["disposition"],
                                 {"delivery": "delivered_unverified", "retry": "unsafe"})
                with selectors.DefaultSelector() as events:
                    events.register(self.app.stdout, selectors.EVENT_READ)
                    self.assertTrue(events.select(3))
                    self.assertEqual(self.app.stdout.readline(), "1 Select Two active=false\n")
                    self.assertIn("STALE_REF", call(5, "desktop_click", ref))
                    self.assertIn("Selected", call(6, "desktop_snapshot", args))
                    self.assertIn("SNAPSHOT_NOT_FOUND", call(7, "desktop_get", ref))
                    self.assertFalse(events.select(0.1))
                server.stdin.close()
                server.wait(timeout=3)
