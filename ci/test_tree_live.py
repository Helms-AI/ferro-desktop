"""Compare Cua tree output on private native and WebKit fixtures."""
import json
from pathlib import Path
import re
import tempfile
from typing import NotRequired, TypedDict
import unittest
from fixture_app import Fixture, build_fixture
from inventory import BUILD, CUA, FERRO, Probe, pinned
from test_browser import read_event
from test_interop import run_driver


class Tree(TypedDict):
    tree_format: NotRequired[str]
    nodes_visited: NotRequired[int]
    nodes_pending: NotRequired[int]
    walk_elapsed_ms: NotRequired[int]
    truncation_reason: NotRequired[str]
    truncated: bool
    timeout_ms: int
    elements_complete: bool
    observations: list[dict[str, object]]
    returned_element_count: int
    element_count: int
    elements: list[dict[str, object]]
    tree_markdown: str
    snapshot_id: str


def tree(probe: Probe, pid: int, window: int, *flags: str, query: str = "",
         full_output: bool | None = None, verbose: bool | None = None, **bounds: int) -> Tree:
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "fixture", "version": "1.0"}}}
    args: dict[str, str | int] = {**bounds, "pid": pid, "window_id": window, "include_screenshot": False, "tree_format": "both"}
    if full_output is not None:
        del args["tree_format"]
        args["full_output"] = full_output
    if verbose is not None:
        args["verbose"] = verbose
    if query:
        args["query"] = query
    call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "get_window_state", "arguments": args}}
    frames = [json.dumps(init), '{"jsonrpc":"2.0","method":"notifications/initialized"}', json.dumps(call)]
    lines = probe.run("mcp", *flags, "--legacy-mcp", stdin="\n".join(frames) + "\n")
    for line in lines.splitlines():
        reply = json.loads(line)
        if reply.get("id") == 2:
            data: Tree = reply["result"]["structuredContent"]
            return data
    raise AssertionError("Missing window state")


class TreeContract(unittest.TestCase):
    def check_verbose(self, directory: Path, pid: int, key: int, limit: int) -> None:
        for verbose in (False, True):
            with self.subTest(verbose=verbose):
                reference = tree(Probe(CUA, directory), pid, key, "--direct", "--no-overlay",
                                 verbose=verbose, full_output=False, max_elements=limit, timeout_ms=10000)
                tested = tree(Probe(FERRO, directory), pid, key, verbose=verbose,
                              full_output=False, max_elements=limit, timeout_ms=10000)
                for result in (reference, tested):
                    self.assertEqual(result["tree_format"], "markdown")
                    self.assertNotIn("elements", result)
                    self.assertEqual("walk_elapsed_ms" in result, verbose)
                    self.assertEqual("nodes_pending" in result, verbose)
                    self.assertEqual("nodes_visited" in result, verbose)
                    self.assertEqual(result["truncation_reason"], "node_budget")
                self.assertEqual(tested.get("nodes_visited"), reference.get("nodes_visited"))
                self.assertEqual(tested.get("nodes_pending"), reference.get("nodes_pending"))

    def compare_verbose_fixture(self, name: str, source: str, ready: str, limit: int) -> None:
        pinned("deps/cuda-drivers")
        fixture = Fixture(build_fixture(name, source))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), ready)
        rows = json.loads(run_driver("list-windows", "--app", name))["data"]
        key = next(int(w["id"][2:]) for w in rows if w["pid"] == fixture.pid)
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            self.check_verbose(Path(directory), fixture.pid, key, limit)

    def test_saved_limits(self) -> None:
        pinned("deps/cuda-drivers")
        name = "FerroSavedLimits"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Windows.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        rows = json.loads(run_driver("list-windows", "--app", name))["data"]
        key = next(int(w["id"][2:]) for w in rows if w["pid"] == fixture.pid)
        init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                           "clientInfo": {"name": "limits", "version": "1.0"}}}
        ready = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        with tempfile.TemporaryDirectory(dir=BUILD) as first, tempfile.TemporaryDirectory(dir=BUILD) as second:
            pin = Probe(CUA, Path(first))
            local = Probe(FERRO, Path(second))
            # AppKit creates title bar descendants lazily on the first full walk.
            tree(pin, fixture.pid, key, "--direct", "--no-overlay", full_output=True, timeout_ms=4500)
            for depth in (25, 1):
                config = {"get_window_state.max_elements": 1, "get_window_state.max_depth": depth,
                          "get_window_state.timeout_ms": 4500}
                set_limits = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                              "params": {"name": "set_config", "arguments": config}}
                frames = "".join(json.dumps(frame) + "\n" for frame in (init, ready, set_limits))
                for probe, flags in [(pin, ("--direct", "--no-overlay")), (local, ())]:
                    probe.run("mcp", *flags, "--legacy-mcp", stdin=frames)
                for full, query, limit in [(False, "", 0), (True, "", 0), (False, "AXWindow", 0),
                                           (False, "", 3), (False, "", 50), (True, "", 50)]:
                    with self.subTest(depth=depth, full=full, query=query, limit=limit):
                        bounds = {"max_elements": limit, "timeout_ms": 7100} if limit else {}
                        if full and limit:
                            bounds["max_depth"] = 1
                        expected = tree(pin, fixture.pid, key, "--direct", "--no-overlay",
                                        verbose=True, full_output=full, query=query, **bounds)
                        actual = tree(local, fixture.pid, key, verbose=True, full_output=full, query=query, **bounds)
                        for field in ("nodes_visited", "nodes_pending", "element_count", "returned_element_count",
                                      "truncation_reason", "timeout_ms"):
                            self.assertEqual(actual.get(field), expected.get(field), field)
                        if full:
                            for field in ("subrole", "label", "enabled", "actions", "depth"):
                                self.assertEqual([e.get(field) for e in actual["elements"]],
                                                 [e.get(field) for e in expected["elements"]], field)
                        self.assertEqual(actual["timeout_ms"], 7100 if limit else 4500)

    def test_verbose_native(self) -> None:
        self.compare_verbose_fixture("FerroWalkDiagnostics", "tests/fixtures/Windows.swift", "ready", 1)

    def test_verbose_browser(self) -> None:
        self.compare_verbose_fixture("FerroVerboseWeb", "tests/fixtures/Browser.swift",
                                     "fixture://catalog/ active=false", 3)

    def test_browser(self) -> None:
        pinned("deps/cuda-drivers")
        app = "FerroBrowserFixture"
        browser = Fixture(build_fixture(app, "tests/fixtures/Browser.swift"))
        self.addCleanup(browser.close)
        self.assertEqual(read_event(browser), "fixture://catalog/ active=false")
        run_driver("wait", "--app", app, "--text", "Search catalog", "--timeout", "4000")
        row = json.loads(run_driver("list-windows", "--app", app))["data"][0]
        self.assertEqual(row["pid"], browser.pid)
        key = int(row["id"][2:])
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            expected = tree(Probe(CUA, Path(directory)), browser.pid, key, "--direct", "--no-overlay")
            actual = tree(Probe(FERRO, Path(directory)), browser.pid, key)
            for full in (False, True):
                with self.subTest(full_output=full):
                    reference = tree(Probe(CUA, Path(directory)), browser.pid, key, "--direct", "--no-overlay",
                                     full_output=full, timeout_ms=10000)
                    tested = tree(Probe(FERRO, Path(directory)), browser.pid, key, full_output=full, timeout_ms=10000)
                    self.assertEqual(tested.get("tree_format"), reference.get("tree_format"))
                    self.assertEqual("elements" in tested, "elements" in reference)
                    self.assertEqual(tested["tree_markdown"], re.sub(' = "•+"', '', reference["tree_markdown"]))
                    self.assertEqual(tested["element_count"], reference["element_count"])
            for maximum in (1, 3, 8, 15, 16, 22, 25, 50):
                with self.subTest(max_elements=maximum, full_output=True):
                    reference = tree(Probe(CUA, Path(directory)), browser.pid, key, "--direct", "--no-overlay",
                                     full_output=True, max_elements=maximum, timeout_ms=10000)
                    tested = tree(Probe(FERRO, Path(directory)), browser.pid, key, full_output=True,
                                  max_elements=maximum, timeout_ms=10000)
                    self.assertEqual([e["role"] for e in tested["elements"]],
                                     [e["role"] for e in reference["elements"]])
                    self.assertEqual(tested["nodes_visited"], reference["nodes_visited"])
                    self.assertEqual(tested["nodes_pending"], reference["nodes_pending"])
                    self.assertEqual(tested.get("truncation_reason"), reference.get("truncation_reason"))
                    self.assertGreaterEqual(tested["walk_elapsed_ms"], 0)
                    self.assertEqual(tested["truncated"], reference["truncated"])
            for compact in (expected, actual):
                self.assertNotIn("nodes_visited", compact)
                self.assertNotIn("nodes_pending", compact)
                self.assertNotIn("walk_elapsed_ms", compact)
            limits: list[dict[str, int]] = [{"max_depth": 1}, {"max_depth": 2}, {"max_elements": 1},
                                             {"max_elements": 3}, {"timeout_ms": 3000}]
            for bounds in limits:
                with self.subTest(bounds=bounds):
                    reference = tree(Probe(CUA, Path(directory)), browser.pid, key, "--direct", "--no-overlay", **bounds)
                    tested = tree(Probe(FERRO, Path(directory)), browser.pid, key, **bounds)
                    self.assertEqual(tested["timeout_ms"], reference["timeout_ms"])
                    self.assertEqual(tested["truncated"], reference["truncated"])
                    self.assertEqual(tested["elements_complete"], reference["elements_complete"])
                    self.assertEqual([e["role"] for e in tested["elements"]], [e["role"] for e in reference["elements"]])
            for term, limit in (("AXButton", 1), ("AXButton", 2), ("edition", 1), ("missing-button", 1)):
                with self.subTest(term=term, limit=limit):
                    reference = tree(Probe(CUA, Path(directory)), browser.pid, key, "--direct", "--no-overlay",
                                     query=term, max_elements=limit, timeout_ms=10000)
                    tested = tree(Probe(FERRO, Path(directory)), browser.pid, key, query=term, max_elements=limit, timeout_ms=10000)
                    self.assertEqual(tested["tree_markdown"], reference["tree_markdown"])
                    self.assertEqual([e["element_index"] for e in tested["elements"]],
                                     [e["element_index"] for e in reference["elements"]])
                    self.assertEqual(tested["truncated"], reference["truncated"])
                    self.assertEqual(tested["element_count"], reference["element_count"])
                    self.assertEqual(tested["returned_element_count"], reference["returned_element_count"])
            for q in ("search | CURRENT", "edition", "no such fixture", "AXButton", "|||"):
                with self.subTest(query=q):
                    left_tree = tree(Probe(FERRO, Path(directory)), browser.pid, key, query=q)
                    right_tree = tree(Probe(CUA, Path(directory)), browser.pid, key, "--direct", "--no-overlay", query=q)
                    for result in [left_tree, right_tree]:
                        self.assertEqual(result["returned_element_count"], len(result["elements"]))
                        self.assertEqual(result["element_count"], expected["element_count"])
                    self.assertEqual([e["element_index"] for e in left_tree["elements"]],
                                     [e["element_index"] for e in right_tree["elements"]])
                    self.assertEqual(left_tree["observations"], right_tree["observations"])
                    self.assertEqual(left_tree["tree_markdown"], right_tree["tree_markdown"])
        self.assertEqual(actual["observations"], expected["observations"])
        self.assertGreaterEqual(expected["element_count"], 16)
        self.assertEqual(actual["element_count"], expected["element_count"])
        self.assertEqual(len(actual["elements"]), len(expected["elements"]))
        for i, (left, right) in enumerate(zip(actual["elements"], expected["elements"])):
            for field in ("role", "label", "depth", "parent_index", "element_index", "frame", "actions",
                          "enabled", "selected", "in_web_content", "url", "title", "description", "subrole"):
                with self.subTest(index=i, field=field):
                    self.assertEqual(left.get(field), right.get(field))
            for result in [expected, actual]:
                self.assertEqual(result["elements"][i]["element_token"], f'{result["snapshot_id"]}:{i}')
        self.assertEqual(actual["tree_markdown"], re.sub(' = "•+"', '', expected["tree_markdown"]))


if __name__ == "__main__":
    unittest.main()
