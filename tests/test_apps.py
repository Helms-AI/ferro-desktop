"""Exercise Cua inventories against disposable launchers and independent process events."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile
from typing import TypedDict
import unittest
from fixture_app import Fixture, build_fixture
from test_interop import BINARY


class Application(TypedDict):
    name: str
    bundle_id: str
    pid: int
    active: bool
    running: bool
    launch_path: str
    kind: str
    last_used: str | None


class Process(TypedDict):
    pid: int
    name: str


class Inventory(TypedDict):
    apps: list[Application]
    processes: list[Process]


def launcher(home: Path, title: str, identifier: str, display: str = "") -> Path:
    bundle = home / "Applications" / (title + ".app")
    contents = bundle / "Contents"
    contents.mkdir(parents=True)
    (contents / "Info.plist").write_bytes(plistlib.dumps({
        "CFBundleIdentifier": identifier, "CFBundleDisplayName": display,
    }))
    os.utime(bundle, (1700000000, 1700000000.9999))
    return bundle


def frame(seq: int) -> str:
    return json.dumps({"jsonrpc": "2.0", "id": seq, "method": "tools/call",
                       "params": {"name": "list_apps", "arguments": {"session": "fixture"}}}) + "\n"


class AppInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture("FerroAppFixture", "tests/fixtures/Windows.swift")

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory(dir=".build")
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name).resolve()
        self.env = {"HOME": str(self.home), "PATH": os.defpath}

    def invoke(self, *args: str, stdin: str = "") -> str:
        result = subprocess.run([BINARY, *args], text=True, capture_output=True,
                                env=self.env, input=stdin, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr[:140])
        return result.stdout

    def test_cua_installed(self) -> None:
        bid = "dev.ferro.fixture.launcher"
        bundle = launcher(self.home, "First", bid, '  Demo "Ω"  ')
        launcher(self.home, "Second", bid)
        launcher(self.home, "Broken", " ")
        data: Inventory = json.loads(self.invoke("call", "list_apps", stdin="{}"))
        own = {row["name"]: row for row in data["apps"] if row["bundle_id"] == bid}
        self.assertEqual(set(own), {'Demo "Ω"', "Second"})
        mtime = datetime.fromtimestamp(bundle.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertEqual(own['Demo "Ω"'], {"name": 'Demo "Ω"', "pid": 0, "running": False,
                         "active": False, "bundle_id": bid, "launch_path": str(bundle),
                         "kind": "desktop", "last_used": mtime})
        self.assertFalse(any(row["name"] == "Broken" and row["launch_path"].startswith(str(self.home))
                             for row in data["apps"]))
        self.assertTrue(self.invoke("list_apps", "--text").startswith("✅ Found "))

    def test_cua_running_and_protocol(self) -> None:
        app = self.home / "Applications" / self.bundle.name
        shutil.copytree(self.bundle, app)
        fixture = Fixture(app)
        self.addCleanup(fixture.close)
        self.assertEqual(fixture.stdout.readline(), "ready\n")
        launcher(self.home, "Second copy", "dev.ferro.tests.ferroappfixture")
        for args in (("mcp",), ("mcp", "--legacy-mcp")):
            reply = json.loads(self.invoke(*args, stdin=frame(1)))
            result = reply["result"]
            data: Inventory = result["structuredContent"]
            own = [row for row in data["apps"] if row["bundle_id"] == "dev.ferro.tests.ferroappfixture"]
            self.assertEqual(len(own), 2)
            self.assertEqual({row["launch_path"]: row["pid"] for row in own},
                             {str(app): fixture.pid, str(app.with_name("Second copy.app")): 0})
            self.assertFalse(any(row["active"] for row in own))
            running = [row for row in data["apps"] if row["running"]]
            self.assertTrue(data["processes"] == [{"pid": row["pid"], "name": row["name"]} for row in running])
            lines = result["content"][0]["text"].splitlines()
            self.assertEqual(lines[0], f"✅ Found {len(data['apps'])} app(s): {len(running)} running, "
                             f"{len(data['apps']) - len(running)} installed-not-running.")
            self.assertTrue(f"- FerroAppFixture (pid {fixture.pid}) [dev.ferro.tests.ferroappfixture]" in lines)

    def test_cua_fresh_process_table(self) -> None:
        app = self.home / "Applications" / self.bundle.name
        shutil.copytree(self.bundle, app)
        with subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              env=self.env, text=True) as server:
            def live(seq: int) -> list[int]:
                assert server.stdin and server.stdout
                server.stdin.write(frame(seq))
                server.stdin.flush()
                data: Inventory = json.loads(server.stdout.readline())["result"]["structuredContent"]
                return [row["pid"] for row in data["apps"] if row["launch_path"] == str(app)]

            self.assertEqual(live(1), [0])
            fixture = Fixture(app)
            try:
                self.assertEqual(fixture.stdout.readline(), "ready\n")
                self.assertEqual(live(2), [fixture.pid])
            finally:
                fixture.close()
            self.assertEqual(live(3), [0])
            launcher(self.home, "New", "dev.ferro.fixture.new")
            app = app.with_name("New.app")
            self.assertEqual(live(4), [0])

    def test_cua_symlinked_installation(self) -> None:
        other = self.home / "origin"
        original = launcher(other, "Real", "dev.ferro.fixture.symlink")
        target = self.home / "Applications" / "Alias.app"
        target.parent.mkdir()
        target.symlink_to(original, target_is_directory=True)
        data: Inventory = json.loads(self.invoke("call", "list_apps", "{}"))
        rows = [row for row in data["apps"] if row["bundle_id"] == "dev.ferro.fixture.symlink"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["launch_path"], str(target))
        self.assertEqual(rows[0]["last_used"], "2023-11-14T22:13:20Z")

    def test_cua_accessory_first_live_instance(self) -> None:
        app = self.home / "Applications" / self.bundle.name
        shutil.copytree(self.bundle, app)
        first = Fixture(app)
        self.addCleanup(first.close)
        self.assertEqual(first.stdout.readline(), "ready\n")
        second = Fixture(app)
        self.addCleanup(second.close)
        self.assertEqual(second.stdout.readline(), "ready\n")
        data: Inventory = json.loads(self.invoke("call", "list_apps", "{}"))
        self.assertEqual([r["pid"] for r in data["apps"] if r["launch_path"] == str(app)], [first.pid])

    def test_cua_accessory_helper_is_not_an_application(self) -> None:
        bundle = launcher(self.home, "HelperOnly", "dev.ferro.fixture.helper")
        contents = bundle / "Contents"
        plist = contents / "Info.plist"
        plist.write_bytes(plistlib.dumps({"CFBundleIdentifier": "dev.ferro.fixture.helper",
                                          "LSUIElement": True, "CFBundleExecutable": "Main"}))
        sleeper = contents / "MacOS" / "Other"
        sleeper.parent.mkdir()
        # A copied platform executable may be killed before it starts. Build an
        # independent helper and hold its stdin open for the full observation.
        subprocess.run(["swiftc", "-strict-concurrency=complete", "-warnings-as-errors",
                        "-", "-o", sleeper], input="import Darwin\n_ = write(1, \"!\", 1)\n_ = readLine()\n",
                       text=True, check=True)
        with subprocess.Popen([sleeper], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as helper:
            assert helper.stdout
            self.assertEqual(helper.stdout.read(1), b"!")
            data: Inventory = json.loads(self.invoke("call", "list_apps", "{}"))
            self.assertIsNone(helper.poll())
            self.assertEqual([r["pid"] for r in data["apps"] if r["launch_path"] == str(bundle)], [0])

    def test_agent_mcp_refresh(self) -> None:
        with subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              env=self.env, text=True) as server:
            def instances(seq: int) -> list[int]:
                assert server.stdin and server.stdout
                server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": seq, "method": "tools/call",
                                   "params": {"name": "desktop_list_apps",
                                              "arguments": {"app": "dev.ferro.tests.ferroappfixture"}}}) + "\n")
                server.stdin.flush()
                rows = json.loads(server.stdout.readline())["result"]["structuredContent"]["data"]["apps"]
                return sorted(int(row["pid"]) for row in rows)

            self.assertEqual(instances(1), [])
            fixture = Fixture(self.bundle)
            try:
                self.assertEqual(fixture.stdout.readline(), "ready\n")
                self.assertEqual(instances(2), [fixture.pid])
            finally:
                fixture.close()
            self.assertEqual(instances(3), [])

    def test_window_mcp_refresh(self) -> None:
        with subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              env=self.env, text=True) as server:
            def owners(seq: int) -> set[int]:
                assert server.stdin and server.stdout
                server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": seq, "method": "tools/call",
                                   "params": {"name": "desktop_list_windows",
                                              "arguments": {"app": "FerroAppFixture"}}}) + "\n")
                server.stdin.flush()
                result = json.loads(server.stdout.readline())["result"]["structuredContent"]
                if not result["ok"]:
                    self.assertEqual(result["error"]["code"], "APP_NOT_FOUND")
                    return set()
                return {int(row["pid"]) for row in result["data"]}

            self.assertEqual(owners(1), set())
            fixture = Fixture(self.bundle)
            try:
                self.assertEqual(fixture.stdout.readline(), "ready\n")
                self.assertEqual(owners(2), {fixture.pid})
            finally:
                fixture.close()
            self.assertEqual(owners(3), set())
