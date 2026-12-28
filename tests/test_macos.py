"""Independent checks for the macOS provider. Never request permission."""
import ctypes
import json
import platform
import selectors
import subprocess
import unittest
from test_interop import run_driver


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
        subprocess.run(["swiftc", "-parse-as-library", "-strict-concurrency=complete",
                        "-warnings-as-errors", "tests/fixtures/Windows.swift",
                        "-o", ".build/FerroWindowFixture"], check=True)

    def setUp(self) -> None:
        self.app = subprocess.Popen([".build/FerroWindowFixture"], stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop_fixture)
        assert self.app.stdout
        with selectors.DefaultSelector() as selector:
            selector.register(self.app.stdout, selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(self.app.stdout.readline(), "ready\n")

    def stop_fixture(self) -> None:
        self.app.terminate()
        self.app.wait(timeout=5)
        if self.app.stdout:
            self.app.stdout.close()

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
        with subprocess.Popen([".build/FerroWindowFixture", "--prohibited"], stdout=subprocess.PIPE) as helper:
            try:
                assert helper.stdout
                self.assertEqual(helper.stdout.readline(), b"ready\n")
                apps = json.loads(run_driver("list-apps", "--app", "FerroWindowFixture"))["data"]["apps"]
                self.assertEqual([row["pid"] for row in apps], [self.app.pid])
            finally:
                helper.terminate()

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
