"""Compare two stdio endpoints against the same disposable window owner."""
import json
from pathlib import Path
import selectors
import shutil
import tempfile
import unittest
from typing import TypedDict

from fixture_app import Fixture, build_fixture
from test_apps import Inventory, launcher
from inventory import BUILD, CUA, FERRO, Probe, pinned


class WindowPayload(TypedDict):
    windows: list[dict[str, object]]
    current_space_id: int | None


class WindowResult(TypedDict):
    content: list[dict[str, str]]
    structuredContent: WindowPayload


class WindowResponse(TypedDict):
    id: int
    result: WindowResult


def observe(probe: Probe, owner: Fixture, *flags: str) -> list[WindowResult]:
    filters = [{}, {"on_screen_only": True}, {"app": "windowfixture"}, {"app": "NoSuchFerroFixture"}]
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "ferro-fixture", "version": "1.0.0"}}}
    calls = [json.dumps(init), '{"jsonrpc":"2.0","method":"notifications/initialized"}']
    for i, query in enumerate(filters, 2):
        calls.append(json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                                 "params": {"name": "list_windows", "arguments": {**query, "pid": owner.pid}}}))
    lines = probe.run("mcp", *flags, "--legacy-mcp", stdin="\n".join(calls) + "\n").splitlines()
    replies: list[WindowResponse] = [json.loads(line) for line in lines]
    results = {reply["id"]: reply["result"] for reply in replies if reply.get("id", 0) > 1}
    return [results[i] for i in range(2, 2 + len(filters))]


class AppResult(TypedDict):
    content: list[dict[str, str]]
    structuredContent: Inventory


def applications(probe: Probe, *flags: str) -> AppResult:
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "ferro-fixture", "version": "1.0.0"}}}
    call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "list_apps", "arguments": {}}}
    frames = [json.dumps(init), '{"jsonrpc":"2.0","method":"notifications/initialized"}', json.dumps(call)]
    lines = probe.run("mcp", *flags, "--legacy-mcp", stdin="\n".join(frames) + "\n")
    for line in lines.splitlines():
        reply = json.loads(line)
        if reply.get("id") == 2:
            result: AppResult = reply["result"]
            return result
    raise AssertionError("Missing app inventory")


class AppContract(unittest.TestCase):
    def test_installed_and_running(self) -> None:
        pinned("deps/cuda-drivers")
        bundle = build_fixture("FerroAppFixture", "tests/fixtures/Windows.swift")
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            home = Path(directory)
            destination = home / "Applications" / bundle.name
            shutil.copytree(bundle, destination)
            launcher(home, "FerroDuplicate", "dev.ferro.tests.ferroappfixture")
            launcher(home, "FerroStandalone", "dev.ferro.fixture.standalone", '  Label "Ω"  ')
            owner = Fixture(destination)
            try:
                self.assertEqual(owner.stdout.readline(), "ready\n")
                reference = applications(Probe(CUA, home), "--direct", "--no-overlay")
                actual = applications(Probe(FERRO, home))
                for result in [reference, actual]:
                    data = result["structuredContent"]
                    own = [row for row in data["apps"] if row["launch_path"].startswith(directory + "/")]
                    self.assertEqual(len(own), 3)
                    self.assertEqual([row["pid"] for row in own if row["running"]], [owner.pid])
                    self.assertTrue({"pid": owner.pid, "name": "FerroAppFixture"} in data["processes"])
                    self.assertTrue(f"- FerroAppFixture (pid {owner.pid}) [dev.ferro.tests.ferroappfixture]"
                                    in result["content"][0]["text"].splitlines())
                # Keep unrelated application names and paths out of diagnostics.
                self.assertEqual([r for r in reference["structuredContent"]["apps"] if r["launch_path"].startswith(directory + "/")],
                                 [r for r in actual["structuredContent"]["apps"] if r["launch_path"].startswith(directory + "/")])
            finally:
                owner.close()


class WindowContract(unittest.TestCase):
    def test_visible_fixture_records_and_text(self) -> None:
        pinned("deps/cuda-drivers")
        owner = Fixture(build_fixture("FerroWindowFixture", "tests/fixtures/Windows.swift"))
        self.addCleanup(owner.close)
        with selectors.DefaultSelector() as events:
            events.register(owner.stdout, selectors.EVENT_READ)
            self.assertTrue(events.select(5))
            self.assertEqual(owner.stdout.readline(), "ready\n")
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            reference = observe(Probe(CUA, Path(directory)), owner, "--direct", "--no-overlay")
            local = observe(Probe(FERRO, Path(directory)), owner)
        for expected, actual, count in zip(reference, local, [2, 2, 2, 0], strict=True):
            self.assertEqual(len(expected["structuredContent"]["windows"]), count)
            self.assertEqual(actual["content"], expected["content"])
            self.assertEqual(actual["structuredContent"]["current_space_id"],expected["structuredContent"]["current_space_id"])
            self.assertEqual(len(actual["structuredContent"]["windows"]), count)
            for original, candidate in zip(expected["structuredContent"]["windows"],
                                           actual["structuredContent"]["windows"], strict=True):
                self.assertEqual(original["pid"], owner.pid)
                for key in ("pid", "window_id", "app_name", "bounds", "title", "layer", "is_on_screen", "z_index",
                            "space_ids","current_space_id","on_current_space"):
                    self.assertEqual(candidate[key], original[key], key)


if __name__ == "__main__":
    unittest.main()
