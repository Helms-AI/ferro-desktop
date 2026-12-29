"""Read-only health probes and session routing on a disposable target."""
import contextlib
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import unittest
import uuid

from fixture_app import Fixture, build_fixture
from test_browser import read_event
from test_interop import run_driver

STATUS = '{"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_status","arguments":{}}}\n'


class Status(unittest.TestCase):
    def test_health(self) -> None:
        name = uuid.uuid4().hex
        cli = json.loads(run_driver("status","--session",name))
        self.assertEqual(cli["command"],"status")
        data = cli["data"]
        self.assertEqual(data["permissions"], json.loads(run_driver("permissions"))["data"])
        self.assertEqual(data["version"], json.loads(run_driver("version"))["data"]["version"])
        self.assertEqual(data["platform"],"macos")
        self.assertEqual(data["session_id"],name)
        self.assertIsNone(data["snapshot_id"])
        self.assertIsNone(data["ref_count"])
        self.assertIs(data["tracing"], False)
        self.assertIn("window", data["supported_surfaces"])
        self.assertTrue(Path(data["state_root"]).is_absolute())
        self.assertEqual(json.loads(run_driver("--session",name,"mcp",stdin=STATUS))["result"]["structuredContent"],cli)
        invalid = STATUS.replace('"arguments":{}','"arguments":{"session":"other"}')
        self.assertEqual(json.loads(run_driver("mcp",stdin=invalid))["error"]["code"],-32602)
        self.assertEqual(json.loads(run_driver("mcp","--legacy-mcp",stdin=STATUS))["error"]["code"],-32602)
        help_row = json.loads(run_driver("help","status","--json"))["commands"][0]
        self.assertEqual(help_row["mcp_tool"],"desktop_status")
        for field in ("snapshot_id","ref_count","session_id","permissions"):
            self.assertIn(field,help_row["output"])

    def test_snapshot_scope(self) -> None:
        fixture = Fixture(build_fixture("FerroStatusFixture","tests/fixtures/Windows.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready")
        name = uuid.uuid4().hex
        window = json.loads(run_driver("list-windows","--app","FerroStatusFixture"))["data"][0]["id"]
        args = ["--app","FerroStatusFixture","--window-id",window]
        snap = json.loads(run_driver("--session",name,"snapshot",*args))["data"]
        self.assertGreater(snap["ref_count"],0)
        report = json.loads(run_driver("mcp","--session",name,stdin=STATUS))["result"]["structuredContent"]["data"]
        for key in ("snapshot_id","ref_count"):
            self.assertEqual(report[key],snap[key])
        self.assertIsNone(json.loads(run_driver("--session",name+"x","status"))["data"]["snapshot_id"])
        capture = json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
            "name":"desktop_snapshot","arguments":{"app":"FerroStatusFixture","window_id":window}}})+"\n"
        before, new, after = [json.loads(line)["result"]["structuredContent"]["data"]
                              for line in run_driver("mcp",stdin=STATUS+capture+STATUS).splitlines()]
        self.assertIsNone(before["session_id"])
        self.assertIsNone(before["snapshot_id"])
        self.assertEqual(after["snapshot_id"],new["snapshot_id"])
        self.assertEqual(after["ref_count"],new["ref_count"])
        self.assertIsNone(json.loads(run_driver("mcp",stdin=STATUS))["result"]["structuredContent"]["data"]["snapshot_id"])
        later = json.loads(run_driver("--session",name,"mcp",stdin=capture))["result"]["structuredContent"]["data"]
        self.assertNotEqual(later["snapshot_id"],snap["snapshot_id"])
        self.assertEqual(json.loads(run_driver("--session",name,"status"))["data"]["snapshot_id"],later["snapshot_id"])
        cache = Path(report["state_root"]) / "ferro-desktop-refs-v1.sqlite3"
        self.assertNotIn(name.encode(),cache.read_bytes())
        lookup = hashlib.sha256((name+":"+later["snapshot_id"]).encode()).hexdigest()
        with contextlib.closing(sqlite3.connect(cache)) as db:
            with db:
                self.assertEqual(db.execute("UPDATE snapshots SET expires=0 WHERE lookup=?",(lookup,)).rowcount,1)
        expired = json.loads(run_driver("--session",name,"status"))["data"]
        self.assertIsNone(expired["snapshot_id"])
        self.assertIsNone(expired["ref_count"])
        empty = json.loads(run_driver("--session",name,"snapshot",*args,"--max-depth","0"))["data"]
        status = json.loads(run_driver("--session",name,"status"))["data"]
        self.assertEqual(status["snapshot_id"],empty["snapshot_id"])
        self.assertEqual(status["ref_count"],0)
