"""Compare two stdio endpoints against the same disposable window owner."""
import json
from pathlib import Path
import selectors
import tempfile
import unittest
from typing import TypedDict

from fixture_app import Fixture, build_fixture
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
            self.assertEqual(len(actual["structuredContent"]["windows"]), count)
            for original, candidate in zip(expected["structuredContent"]["windows"],
                                           actual["structuredContent"]["windows"], strict=True):
                self.assertEqual(original["pid"], owner.pid)
                for key in ("pid", "window_id", "app_name", "bounds", "title", "layer", "is_on_screen", "z_index"):
                    self.assertEqual(candidate[key], original[key], key)


if __name__ == "__main__":
    unittest.main()
