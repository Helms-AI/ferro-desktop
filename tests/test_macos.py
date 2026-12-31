"""Independent checks for the macOS provider. Never request permission."""
import contextlib
import hashlib
import os
import tempfile
import sqlite3
from pathlib import Path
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
        self.assertNotIn("required",schema)
        self.assertEqual(set(schema["properties"]),{"app","timeout_ms"})
        self.assertFalse(schema["additionalProperties"])

    def test_busy_traversal_preserves_references(self) -> None:
        scope = ["--app","FerroWindowFixture","--window-id",self.fixture_window("One")]
        prefix = ["--session","fixture-deadline"]
        snap = json.loads(run_driver(*prefix,"snapshot",*scope))
        token = snap["data"]["tree"]["children"][0]["ref_id"]
        self.app.lease.with_suffix(".busy").touch()
        with selectors.DefaultSelector() as events:
            events.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(events.select(3))
            self.assertEqual(self.app.stdout.readline(),"busy\n")
            for command in ("snapshot","find"):
                proc = subprocess.run([".build/ferro-desktop",*prefix,command,*scope,"--timeout-ms","150"],
                                      capture_output=True,text=True,timeout=.9)
                self.assertEqual(proc.returncode,1)
                payload = json.loads(proc.stdout)
                self.assertEqual(payload["error"]["code"],"TIMEOUT")
                self.assertNotIn("data",payload)
            self.assertTrue(events.select(3))
            self.assertEqual(self.app.stdout.readline(),"available\n")
        self.assertEqual(json.loads(run_driver(*prefix,"get",token))["data"]["value"],"Select One")
        found = json.loads(run_driver(*prefix,"find",*scope,"--role","button","--name","Select One","--exact","--count","--timeout-ms","5000"))
        self.assertEqual(found["data"]["count"],1)

    def test_inventory_timeout_recovery(self) -> None:
        self.app.lease.with_suffix(".busy").touch()
        with selectors.DefaultSelector() as events:
            events.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(events.select(3))
            self.assertEqual(self.app.stdout.readline(),"busy\n")
            result = subprocess.run([".build/ferro-desktop","list-windows","--app","FerroWindowFixture",
                                     "--timeout-ms","175"],capture_output=True,text=True,timeout=1.5)
            self.assertEqual(result.returncode,1)
            response = json.loads(result.stdout)
            self.assertNotIn("data",response)
            self.assertEqual(response["error"]["code"],"TIMEOUT")
            self.assertTrue(events.select(3))
            self.assertEqual(self.app.stdout.readline(),"available\n")
        recovered = json.loads(run_driver("list-windows","--app","FerroWindowFixture","--timeout-ms","5000"))
        self.assertEqual(len(recovered["data"]),2)
        self.assertTrue(all(row["pid"]==self.app.pid and row["accessible"] for row in recovered["data"]))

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
                def call(n: int, name: str, args: dict[str, str] | dict[str, str | bool] | dict[str, str | int]) -> str:
                    assert server.stdin and server.stdout
                    request = {"jsonrpc": "2.0", "id": n, "method": "tools/call",
                               "params": {"name": name, "arguments": args}}
                    server.stdin.write(json.dumps(request) + "\n")
                    server.stdin.flush()
                    # Allow transport time after the five-second enablement deadline.
                    self.assertTrue(selector.select(9))
                    line = server.stdout.readline()
                    self.assertEqual(json.loads(line)["id"], n)
                    return line

                args = {"app": "FerroWindowFixture", "window_id": window}
                snap = json.loads(call(1, "desktop_snapshot", args))["result"]["structuredContent"]["data"]
                button = snap["tree"]["children"][0]
                ref = {"ref_id": button["ref_id"]}
                count = json.loads(call(100, "desktop_find", {**args, "role": "button", "count": True}))
                self.assertEqual(count["result"]["structuredContent"]["data"], {"count": 4})
                read = json.loads(call(2, "desktop_get", ref))
                self.assertIn("result", read)
                self.assertIn("data", read["result"]["structuredContent"], read["result"])
                self.assertEqual(read["result"]["structuredContent"]["data"],
                                 {"property": "text", "ref": ref["ref_id"], "value": "Select Two"})
                foreign = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": "desktop_click", "arguments": ref}}
                self.assertIn("SNAPSHOT_NOT_FOUND", run_driver("mcp", stdin=json.dumps(foreign) + "\n"))
                disabled = next(c for c in snap["tree"]["children"] if c.get("name") == "Zoom")
                default = json.loads(call(3, "desktop_click", {"ref_id": disabled["ref_id"]}))["result"]
                self.assertTrue(default["isError"])
                failure = default["structuredContent"]["error"]
                self.assertEqual(failure["code"], "TIMEOUT")
                self.assertEqual(failure["disposition"]["delivery"], "not_delivered")
                for ms, code in ((0, "ACTION_FAILED"), (90, "TIMEOUT")):
                    timed = json.loads(call(200+ms, "desktop_click", {"ref_id": disabled["ref_id"], "timeout_ms": ms}))
                    error = timed["result"]["structuredContent"]["error"]
                    self.assertEqual(error["code"], code)
                    self.assertEqual(error["disposition"]["delivery"], "not_delivered")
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

    def test_cli_reference_across_processes(self) -> None:
        window = self.fixture_window("One")
        snap = json.loads(run_driver("snapshot", "--app", "FerroWindowFixture", "--window-id", window))
        button = snap["data"]["tree"]["children"][0]
        ref = button["ref_id"]
        self.assertEqual(json.loads(run_driver("get", ref))["data"]["value"], "Select One")
        click = json.loads(run_driver("click", ref))
        self.assertEqual(click["data"]["disposition"]["retry"], "unsafe")
        with selectors.DefaultSelector() as events:
            events.register(self.app.stdout, selectors.EVENT_READ)
            self.assertTrue(events.select(3))
            self.assertEqual(self.app.stdout.readline(), "1 Select One active=false\n")
            stale = subprocess.run([".build/ferro-desktop", "click", ref],
                                   capture_output=True, text=True, timeout=5)
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("STALE_REF", stale.stdout)
            self.assertFalse(events.select(0.1))

    def test_agent_run_scope(self) -> None:
        with tempfile.TemporaryDirectory(dir=Path(".build").resolve()) as root:
            env = {"HOME":root, "PATH":os.defpath, "AGENT_DESKTOP_HOME":root}
            def cli(*args: str) -> str:
                return subprocess.run([".build/ferro-desktop",*args],env=env,capture_output=True,
                                      text=True,timeout=8).stdout
            sid = json.loads(cli("session","start","--no-trace"))["data"]["session_id"]
            env["AGENT_DESKTOP_SESSION"] = sid
            snap = json.loads(cli("snapshot","--app","FerroWindowFixture","--window-id",self.fixture_window("Two")))
            ref = snap["data"]["tree"]["children"][0]["ref_id"]
            self.assertEqual(json.loads(cli("--session",sid,"get",ref))["data"]["value"],"Select Two")
            self.assertIn("SNAPSHOT_NOT_FOUND",cli("--session","other","get",ref))
            with tempfile.TemporaryDirectory(dir=Path(".build").resolve()) as other:
                env["AGENT_DESKTOP_HOME"] = other
                self.assertIn("SNAPSHOT_NOT_FOUND",cli("--session",sid,"get",ref))
            env["AGENT_DESKTOP_HOME"] = root
            self.assertIn("ended_at",cli("session","end"))
            self.assertIn("INVALID_ARGS",cli("get",ref))
            del env["AGENT_DESKTOP_SESSION"]
            self.assertIn("INVALID_ARGS",cli("--session",sid,"get",ref))
            self.assertIn("SNAPSHOT_NOT_FOUND",cli("get",ref))

    def test_cli_session_isolation(self) -> None:
        window = self.fixture_window("Two")
        snap = json.loads(run_driver("--session", "observer", "snapshot", "--app",
                                     "FerroWindowFixture", "--window-id", window))
        ref = snap["data"]["tree"]["children"][0]["ref_id"]
        for prefix in ([], ["--session", "other"]):
            call = subprocess.run([".build/ferro-desktop", *prefix, "click", ref],
                                  capture_output=True, text=True, timeout=5)
            self.assertIn("SNAPSHOT_NOT_FOUND", call.stdout)
        self.assertEqual(json.loads(run_driver("--session", "observer", "get", ref))["data"]["value"], "Select Two")
        self.assertEqual(json.loads(run_driver("get", ref, "--session", "observer"))["data"]["value"], "Select Two")
        with selectors.DefaultSelector() as events:
            events.register(self.app.stdout, selectors.EVENT_READ)
            self.assertFalse(events.select(0.1))

    def test_cli_cache_is_private_and_expires(self) -> None:
        window = self.fixture_window("One")
        snap = json.loads(run_driver("snapshot", "--app", "FerroWindowFixture", "--window-id", window))
        ref = snap["data"]["tree"]["children"][0]["ref_id"]
        cache = Path(subprocess.check_output(["getconf", "DARWIN_USER_CACHE_DIR"], text=True).strip())
        database = cache / "ferro-desktop-refs-v1.sqlite3"
        self.assertTrue(database.exists())
        self.assertEqual(database.stat().st_mode & 0o077, 0)
        for content in (b"Select One", b"FerroWindowFixture", 'Ferro "One" • café'.encode(), ref.encode()):
            self.assertFalse(content in database.read_bytes(), "Unexpected plaintext in reference cache")
        lookup = hashlib.sha256((":" + snap["data"]["snapshot_id"]).encode()).hexdigest()
        with contextlib.closing(sqlite3.connect(database)) as db:
            columns = [row[1] for row in db.execute("PRAGMA table_info(snapshots)")]
            self.assertEqual(columns, ["lookup", "pid", "window", "depth", "fingerprint", "expires"])
            row = db.execute("SELECT fingerprint FROM snapshots WHERE lookup = ?", (lookup,)).fetchone()
            self.assertRegex(row[0], r"^[a-f0-9]{64}$")
            with db:
                updated = db.execute("UPDATE snapshots SET expires = 0 WHERE lookup = ?", (lookup,))
                self.assertEqual(updated.rowcount, 1)
        result = subprocess.run([".build/ferro-desktop", "click", ref],
                                capture_output=True, text=True, timeout=5)
        self.assertIn("SNAPSHOT_NOT_FOUND", result.stdout)

    def test_cli_rejects_replaced_identical_button(self) -> None:
        window = self.fixture_window("One")
        snap = json.loads(run_driver("snapshot", "--app", "FerroWindowFixture", "--window-id", window))
        ref = snap["data"]["tree"]["children"][0]["ref_id"]
        self.app.lease.with_suffix(".replace").touch()
        with selectors.DefaultSelector() as events:
            events.register(self.app.stdout, selectors.EVENT_READ)
            self.assertTrue(events.select(3))
            self.assertEqual(self.app.stdout.readline(), "replaced\n")
            result = subprocess.run([".build/ferro-desktop", "click", ref],
                                    capture_output=True, text=True, timeout=5)
            self.assertIn("STALE_REF", result.stdout)
            self.assertFalse(events.select(0.1))

    def test_cli_rejects_dead_process(self) -> None:
        window = self.fixture_window("One")
        snap = json.loads(run_driver("snapshot", "--app", "FerroWindowFixture", "--window-id", window))
        ref = snap["data"]["tree"]["children"][0]["ref_id"]
        self.app.lease.unlink()
        self.app.launch.wait(timeout=5)
        result = subprocess.run([".build/ferro-desktop", "get", ref],
                                capture_output=True, text=True, timeout=5)
        self.assertIn("STALE_REF", result.stdout)

    def test_cli_to_mcp_named_session(self) -> None:
        window = self.fixture_window("Two")
        snapshot = json.loads(run_driver("--session", "shared", "snapshot", "--app",
                                         "FerroWindowFixture", "--window-id", window))
        ref = snapshot["data"]["tree"]["children"][0]["ref_id"]
        request = {"jsonrpc": "2.0", "id": 8, "method": "tools/call",
                   "params": {"name": "desktop_get", "arguments": {"ref_id": ref}}}
        message = json.dumps(request) + "\n"
        self.assertIn("SNAPSHOT_NOT_FOUND", run_driver("mcp", stdin=message))
        self.assertIn("SNAPSHOT_NOT_FOUND", run_driver("mcp", "--session", "other", stdin=message))
        response = json.loads(run_driver("mcp", "--session", "shared", stdin=message))
        self.assertEqual(response["result"]["structuredContent"]["data"]["value"], "Select Two")

    def test_mcp_to_cli_named_session(self) -> None:
        window = self.fixture_window("One")
        request = {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                   "params": {"name": "desktop_snapshot",
                              "arguments": {"app": "FerroWindowFixture", "window_id": window}}}
        reply = json.loads(run_driver("--session", "bridge", "mcp", stdin=json.dumps(request) + "\n"))
        ref = reply["result"]["structuredContent"]["data"]["tree"]["children"][0]["ref_id"]
        self.assertEqual(json.loads(run_driver("get", ref, "--session", "bridge"))["data"]["value"], "Select One")

    def test_cli_and_mcp_properties(self) -> None:
        window = self.fixture_window("One")
        snap = json.loads(run_driver("--session", "props", "snapshot", "--app",
                                     "FerroWindowFixture", "--window-id", window))
        children = snap["data"]["tree"]["children"]
        button = children[0]["ref_id"]
        zoom = next(row["ref_id"] for row in children if row.get("name") == "Zoom")
        cases = [("get", button, "title", "Select One"), ("get", button, "role", "button"),
                 ("get", button, "value", None), ("get", button, "states", []),
                 ("get", zoom, "states", ["disabled"]), ("is", button, "enabled", True),
                 ("is", zoom, "enabled", False), ("is", button, "checked", False),
                 ("is", button, "focused", False), ("is", button, "visible", True)]
        frames = []
        for n, (command, ref, prop, expected) in enumerate(cases):
            request = {"jsonrpc": "2.0", "method": "tools/call", "id": n,
                       "params": {"name": "desktop_" + command, "arguments": {"property": prop, "ref_id": ref}}}
            frames.append(json.dumps(request))
        responses = run_driver("mcp", "--session", "props", stdin="\n".join(frames) + "\n").splitlines()
        for (command, ref, prop, expected), line in zip(cases, responses, strict=True):
            result = json.loads(run_driver("--session", "props", command, ref, "--property", prop))
            self.assertEqual(json.loads(line)["result"]["structuredContent"], result)
            data = result["data"]
            self.assertEqual(data["property"], prop)
            self.assertEqual(data["ref"], ref)
            self.assertEqual(data["result" if command == "is" else "value"], expected)
            if command == "is":
                self.assertIs(data["applicable"], prop != "checked")

    def test_live_element_bounds(self) -> None:
        window = self.fixture_window("Two")
        snap = json.loads(run_driver("snapshot", "--app", "FerroWindowFixture", "--window-id", window))
        ref = snap["data"]["tree"]["children"][0]["ref_id"]
        data = json.loads(run_driver("get", ref, "--property", "bounds"))["data"]
        self.assertTrue(data["live"])
        bounds = data["value"]
        self.assertAlmostEqual(bounds["width"], 180.0, delta=4)
        self.assertAlmostEqual(bounds["height"], 40.0, delta=4)
        self.assertAlmostEqual(bounds["x"], 500.0, delta=4)
        self.assertIsInstance(bounds["y"], float)

    def test_find_scoped_match_and_ref(self) -> None:
        window = self.fixture_window("Two")
        args = ["find", "--app", "FerroWindowFixture", "--window-id", window]
        result = json.loads(run_driver(*args, "--role", "button", "--name", "select"))["data"]
        self.assertEqual(result["total_matches"], 1)
        self.assertFalse(result["truncated"])
        match = result["matches"][0]
        self.assertEqual(match["name"], "Select Two")
        self.assertEqual(match["role"], "button")
        self.assertEqual(match["states"], [])
        self.assertTrue(match["interactive"])
        self.assertIsNone(match["value"])
        self.assertEqual(match["ref_id"], "@" + result["snapshot_id"] + ":e1")
        self.assertEqual(json.loads(run_driver("get", match["ref_id"]))["data"]["value"], "Select Two")
        self.assertEqual(json.loads(run_driver(*args, "--role", "button", "--count"))["data"], {"count": 4})
        self.assertEqual(json.loads(run_driver(*args, "--name", "select", "--exact"))["data"]["matches"], [])
        self.assertEqual(json.loads(run_driver(*args, "--text", "SELECT TWO", "--first"))["data"]["match"]["name"], "Select Two")
        self.assertEqual(json.loads(run_driver(*args, "--value", "café"))["data"]["matches"][0]["role"], "statictext")

    def test_mcp_find_and_use_reference(self) -> None:
        args = {"app": "FerroWindowFixture", "window_id": self.fixture_window("One"),
                "role": "button", "name": "select one", "exact": True}
        message = {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                   "params": {"name": "desktop_find", "arguments": args}}
        reply = json.loads(run_driver("--session", "finder", "mcp", stdin=json.dumps(message) + "\n"))
        self.assertIn("result", reply)
        result = reply["result"]["structuredContent"]
        self.assertEqual(result["command"], "find")
        match = result["data"]["matches"][0]
        self.assertEqual(match["name"], "Select One")
        self.assertEqual(json.loads(run_driver("--session", "finder", "get", match["ref_id"]))["data"]["value"], "Select One")

    def test_find_result_selection(self) -> None:
        args = ["find", "--app", "FerroWindowFixture", "--window-id", self.fixture_window("Two"), "--role", "button"]
        limited = json.loads(run_driver(*args, "--limit", "2"))["data"]
        self.assertEqual(limited["total_matches"], 4)
        self.assertTrue(limited["truncated"])
        self.assertEqual(len(limited["matches"]), 2)
        self.assertEqual(json.loads(run_driver(*args, "--nth", "1"))["data"]["match"]["name"], "Close")
        self.assertEqual(json.loads(run_driver(*args, "--last"))["data"]["match"]["name"], "Minimize")
        self.assertIsNone(json.loads(run_driver(*args, "--nth", "15"))["data"]["match"])
        bad = subprocess.run([".build/ferro-desktop", *args, "--first", "--last"],
                             capture_output=True, text=True, timeout=5)
        self.assertIn("INVALID_ARGS", bad.stdout)
        self.assertEqual(json.loads(bad.stdout)["command"], "find")

    def test_find_error_identity(self) -> None:
        for app, code in [("FerroWindowFixture", "AMBIGUOUS_TARGET"), ("MissingFerroFixture", "APP_NOT_FOUND")]:
            with self.subTest(app=app):
                response = subprocess.run([".build/ferro-desktop", "find", "--app", app],
                                          capture_output=True, text=True, timeout=5)
                self.assertNotEqual(response.returncode, 0)
                failure = json.loads(response.stdout)
                self.assertEqual(failure["error"]["code"], code)
                self.assertEqual(failure["command"], "find")

    def test_wait_scoped_window_diagnostics(self) -> None:
        args = [".build/ferro-desktop", "wait", "--app", "FerroWindowFixture", "--timeout", "500"]
        ambiguity = subprocess.run([*args, "--text", "Select"], capture_output=True, text=True, timeout=3)
        self.assertEqual(json.loads(ambiguity.stdout)["error"]["code"], "AMBIGUOUS_TARGET")
        missing = subprocess.run([*args, "--window", "absent"], capture_output=True, text=True, timeout=3)
        error = json.loads(missing.stdout)["error"]
        self.assertEqual(error["code"], "TIMEOUT")
        observation = error["details"]["last_observed"]
        self.assertEqual(observation["count"], 2)
        self.assertFalse(observation["truncated"])
        self.assertEqual(sorted(observation["titles"]), ['Ferro "One" • café', 'Ferro "Two" • café'])

    def test_cua_windows(self) -> None:
        pid = self.app.pid
        expected = json.loads(run_driver("list-windows", "--app", "FerroWindowFixture"))["data"]
        query = json.dumps({"pid": pid, "on_screen_only": True})
        actual = json.loads(run_driver("call", "list_windows", query))
        self.assertEqual(len(actual["windows"]), 2)
        self.assertIn("current_space_id", actual)
        # agent-desktop uses the full window inventory. Cua on_screen_only
        # follows the visible stack, so compare records by stable native ID.
        by_id = {int(row["id"][2:]):row for row in expected}
        self.assertEqual(len(expected),2)
        self.assertEqual(set(by_id),{row["window_id"] for row in actual["windows"]})
        self.assertEqual([row["title"] for row in actual["windows"]],
                         ['Ferro "One" • café', 'Ferro "Two" • café'])
        for idx, window in enumerate(actual["windows"]):
            prior = by_id[window["window_id"]]
            self.assertEqual(window["pid"], pid)
            self.assertEqual(window["app_name"], "FerroWindowFixture")
            self.assertEqual(window["window_id"], int(prior["id"][2:]))
            self.assertEqual(window["title"], prior["title"])
            self.assertEqual(window["bounds"], prior["bounds"])
            self.assertEqual(window["is_on_screen"], True)
            self.assertEqual(window["layer"], 0)
            self.assertEqual(window["z_index"], 1 - idx)
        self.assertEqual(json.loads(run_driver("list_windows", query)), actual)
        self.assertEqual(json.loads(run_driver("call", "list_windows", stdin=query + "\n")), actual)
        text = run_driver("call", "--text", "list_windows", query)
        self.assertTrue(text.startswith("Found 2 window(s).\n"))
        self.assertIn(f'- FerroWindowFixture (pid {pid}) "Ferro "Two" • café"', text)
        self.assertIn("340x172+460+", text)
        for prefix in (["mcp"], ["mcp", "--legacy-mcp"]):
            frame = {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                     "params": {"name": "list_windows", "arguments": json.loads(query)}}
            reply = json.loads(run_driver(*prefix, stdin=json.dumps(frame) + "\n"))["result"]
            self.assertFalse(reply.get("isError", False))
            self.assertEqual(reply["structuredContent"], actual)
            self.assertEqual(reply["content"], [{"type": "text", "text": text.rstrip()}])

    def test_cua_window_filter_intersection(self) -> None:
        params = {"pid": self.app.pid}
        full = json.loads(run_driver("call", "list_windows", json.dumps(params)))["windows"]
        self.assertEqual(len(full), 2)
        for name in ("WINDOWfixture", "dev.ferro.tests.ferrowindowfixture", " FerroWindowFixture "):
            filtered = json.loads(run_driver("call", "list_windows", json.dumps({**params, "app": name})))
            self.assertEqual(filtered["windows"], full)
        excluded = json.loads(run_driver("call", "list_windows", json.dumps({**params, "app": "OtherFerroApp"})))
        self.assertEqual(excluded["windows"], [])

    def test_cua_off_screen_windows(self) -> None:
        hidden = int(self.fixture_window("One")[2:])
        self.app.lease.with_suffix(".hide").touch()
        with selectors.DefaultSelector() as events:
            events.register(self.app.stdout, selectors.EVENT_READ)
            self.assertTrue(events.select(3))
            self.assertEqual(self.app.stdout.readline(), "hidden\n")
        args = {"pid": self.app.pid}
        visible = json.loads(run_driver("list_windows", json.dumps({**args, "on_screen_only": True})))
        self.assertEqual(len(visible["windows"]), 1)
        self.assertEqual(visible["windows"][0]["z_index"], 0)
        self.assertNotEqual(visible["windows"][0]["window_id"], hidden)
        all_windows = json.loads(run_driver("list_windows", json.dumps(args)))["windows"]
        row = next(window for window in all_windows if window["window_id"] == hidden)
        self.assertFalse(row["is_on_screen"])
        self.assertIsNone(row["z_index"])
        self.assertIn(" [off-screen]", run_driver("list_windows", "--text", json.dumps(args)))
