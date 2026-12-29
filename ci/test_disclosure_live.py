"""Compare postconditions and delivery on the same disposable WebKit content."""
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile
import time
import unittest

from fixture_app import Fixture, build_fixture
from inventory import AGENT, BUILD, FERRO, Probe
from test_browser import read_event, reference
from test_disclosure import Node, disclosure


@dataclass(frozen=True)
class Outcome:
    action: str
    delivery: str
    retry: str
    label: str
    mechanism: str
    outcome: str
    verified: bool
    scope: str
    expanded: bool
    link_visible: bool


def observe(probe: Probe) -> Node:
    for _ in range(30):
        data: Node = json.loads(probe.run("snapshot", "--app", "FerroDisclosureFixture"))["data"]["tree"]
        if disclosure(data):
            return data
        time.sleep(0.05)
    raise AssertionError("No WebKit disclosure")


def sequence(probe: Probe) -> list[Outcome]:
    reports: list[Outcome] = []
    tree = observe(probe)
    for cmd in ("expand", "expand", "collapse", "collapse"):
        ref = disclosure(tree)["ref_id"]
        result = json.loads(probe.run(cmd, ref))["data"]
        step, = result["steps"]
        tree = observe(probe)
        reports.append(Outcome(result["action"], result["disposition"]["delivery"],
                               result["disposition"]["retry"], step["label"], step["mechanism"],
                               step["outcome"], step["verified"], result["details"]["verification_scope"],
                               "expanded" in result["post_state"].get("states", []),
                               bool(reference(tree, "link", "Shipping guide"))))
    return reports


class Compare(unittest.TestCase):
    def test_disclosure(self) -> None:
        fixture = Fixture(build_fixture("FerroDisclosureFixture", "tests/fixtures/Browser.swift"), "--disclosures")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "fixture://catalog/disclosures active=false")
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            baseline = sequence(Probe(AGENT, Path(tmp)))
            self.assertEqual([item.link_visible for item in baseline], [True, True, False, False])
            self.assertEqual(sequence(Probe(FERRO, Path(tmp))), baseline)


if __name__ == "__main__":
    unittest.main()
