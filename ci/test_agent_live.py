"""Compare scoped observations on one background WebKit page."""
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile
from typing import TypedDict
import unittest

from fixture_app import Fixture, build_fixture
from inventory import AGENT, BUILD, FERRO, Probe, pinned
from test_browser import read_event, reference


class Bounds(TypedDict):
    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True)
class ScopedButton:
    window: str
    role: str
    name: str
    bounds: Bounds
    matches: int
    path: tuple[str, ...]


def observe(probe: Probe) -> ScopedButton:
    full = json.loads(probe.run("snapshot", "--app", "FerroBrowserFixture"))["data"]
    token = reference(full["tree"], "button", "Search")
    if not token:
        raise AssertionError("No Search button in WebKit")
    scoped = json.loads(probe.run("snapshot", "--root", token, "--include-bounds"))["data"]
    button = scoped["tree"]
    result = json.loads(probe.run("find", "--root", button["ref_id"], "--role", "button"))["data"]
    match = result["matches"][0]
    if (match["name"], match["role"]) != (button["name"], button["role"]):
        raise AssertionError("Scoped search and snapshot disagree")
    return ScopedButton(scoped["window"]["id"], button["role"], button["name"], button["bounds"],
                        result["total_matches"], tuple(match["path"]))


class AgentContract(unittest.TestCase):
    def test_scoped_button(self) -> None:
        pinned("deps/agent-desktop")
        fixture = Fixture(build_fixture("FerroBrowserFixture", "tests/fixtures/Browser.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "fixture://catalog/ active=false")
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            expected = observe(Probe(AGENT, Path(directory)))
            actual = observe(Probe(FERRO, Path(directory)))
        self.assertEqual((expected.role, expected.name, expected.matches, expected.path), ("button", "Search", 1, ()))
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
