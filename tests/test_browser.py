"""WebKit fixture navigation via macOS accessibility, with no browser debugging."""
import json
import platform
import selectors
import subprocess
import time
import unittest
from test_interop import BINARY, run_driver
from fixture_app import Fixture, build_fixture


def reference(tree: object, role: str, name: str) -> str:
    if not isinstance(tree, dict):
        return ""
    if tree.get("role") == role and tree.get("name", "") == name:
        return str(tree.get("ref_id", ""))
    for child in tree.get("children", []):
        token = reference(child, role, name)
        if token:
            return token
    return ""


def read_event(process: subprocess.Popen[str] | Fixture, timeout: float = 5) -> str:
    assert process.stdout
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        if not selector.select(timeout):
            raise AssertionError("Timed out awaiting fixture or server response")
    return process.stdout.readline().strip()


@unittest.skipUnless(platform.system() == "Darwin", "Requires WebKit")
class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture("FerroBrowserFixture", "tests/fixtures/Browser.swift")

    def setUp(self) -> None:
        large = self._testMethodName == "test_cua_default_budget"
        self.browser = Fixture(self.bundle,"--large") if large else Fixture(self.bundle)
        self.addCleanup(self.browser.close)
        self.assertEqual(read_event(self.browser), "fixture://catalog/large active=false" if large else "fixture://catalog/ active=false")
        self.server = subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, self.server)
        self.sequence = 0

    @staticmethod
    def stop(process: subprocess.Popen[str]) -> None:
        if process.stdin:
            process.stdin.close()
        else:
            process.terminate()
        process.wait(timeout=5)
        if process.stdout:
            process.stdout.close()

    def call(self, tool: str, **args: str | int | list[str]) -> str:
        self.sequence += 1
        assert self.server.stdin
        req = {"jsonrpc": "2.0", "id": self.sequence, "method": "tools/call",
               "params": {"name": tool, "arguments": args}}
        self.server.stdin.write(json.dumps(req) + "\n")
        self.server.stdin.flush()
        reply = json.loads(read_event(self.server))
        self.assertEqual(reply["id"], self.sequence)
        self.assertIn("result", reply)
        self.assertFalse(reply["result"]["isError"], reply)
        return str(reply["result"]["content"][0]["text"])

    def observe(self, expected: str) -> str:
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            raw = self.call("desktop_snapshot", app="FerroBrowserFixture")
            if expected in raw:
                return raw
            time.sleep(0.05)
        self.fail("Expected accessible content: " + expected)

    def test_cua_tree_navigation(self) -> None:
        window = json.loads(self.observe("Search catalog"))["data"]["window"]
        args: dict[str, str | int] = {"pid": self.browser.pid, "window_id": int(window["id"][2:]),
                "include_screenshot": False, "tree_format": "both"}
        assert self.server.stdin
        self.sequence += 1
        self.server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.sequence, "method": "tools/call",
            "params": {"name": "get_window_state", "arguments": args}}) + "\n")
        self.server.stdin.flush()
        raw = read_event(self.server)
        self.assertNotIn("fixture-only-sentinel", raw)
        result = json.loads(raw)["result"]
        self.assertFalse(result.get("isError"), result["content"][-1]["text"][:150])
        self.assertEqual([item["type"] for item in result["content"]], ["text"])
        data = result["structuredContent"]
        self.assertNotIn("capture_id", data)
        self.assertNotIn("screenshot_width", data)
        self.assertIn(data["tree_markdown"], result["content"][0]["text"])
        self.assertIn('AXGroup "Current"', data["tree_markdown"])
        rows = data["elements"]
        self.assertEqual(data["element_count"], len(rows))
        self.assertTrue(data["elements_complete"])
        for i, row in enumerate(rows):
            self.assertEqual(row["element_token"], f'{data["snapshot_id"]}:{i}')
            self.assertEqual(row["element_index"], i)
            if i:
                self.assertLess(row["parent_index"], i)
        private = next(row for row in rows if row.get("label") == "Private field" and row["role"] == "AXTextField")
        self.assertNotIn("value", private)
        self.assertNotIn("ref_id", private)
        field = next(row for row in rows if row.get("label") == "Search catalog" and row["role"] == "AXTextField")
        self.assertTrue(field["in_web_content"])
        self.assertEqual(rows[field["parent_index"]]["role"], "AXWebArea")
        self.assertGreater(field["frame"]["w"], 0)
        button = next(row for row in rows if row.get("label") == "Search" and row["role"] == "AXButton")
        self.assertIn("AXPress", button["actions"])
        self.call("desktop_focus", ref_id=field["ref_id"])
        self.call("desktop_set_value", ref_id=field["ref_id"], value="Interop")
        self.call("desktop_click", ref_id=button["ref_id"])
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q=Interop active=false")

    def test_cua_default_budget(self) -> None:
        window = json.loads(self.observe("Record 1"))["data"]["window"]
        args = {"pid": self.browser.pid,"window_id":int(window["id"][2:]),
                "include_screenshot":False,"timeout_ms":10000,"tree_format":"both"}
        limited=json.loads(run_driver("call","get_window_state",json.dumps(args)))
        self.assertTrue(limited["truncated"])
        self.assertIn("max_elements=250",limited["truncation_hint"])
        self.assertNotIn("Record 275",limited["tree_markdown"])
        expanded=json.loads(run_driver("call","get_window_state",json.dumps({**args,"max_elements":2000})))
        self.assertIn("Record 275",expanded["tree_markdown"])
        late = json.loads(run_driver("call", "get_window_state", json.dumps({**args, "query": "Record 275"})))
        self.assertIn("Record 275", late["tree_markdown"])
        single = {**args, "query": "Record 275", "max_elements": 1}
        result = json.loads(run_driver("call", "get_window_state", json.dumps(single)))
        self.assertIn("Record 275", result["tree_markdown"])
        self.assertEqual(result["tree_markdown"], late["tree_markdown"])
        self.assertEqual(result["elements"][-1]["element_index"], late["elements"][-1]["element_index"])
        ref = result["elements"][-1]["ref_id"]
        readback = json.loads(run_driver("get", ref, "--property", "role"))
        self.assertEqual(readback["data"]["value"], "button")
        first_two = {**args, "query": "Record 27", "max_elements": 2}
        matches = json.loads(run_driver("call", "get_window_state", json.dumps(first_two)))
        self.assertTrue(matches["truncated"])
        self.assertIn("max_elements=2", matches["truncation_hint"])
        self.assertEqual([e["label"] for e in matches["elements"] if e["role"] == "AXButton"],
                         ["Record 27", "Record 270"])
        blank = json.loads(run_driver("call", "get_window_state", json.dumps({**args, "query": "  "})))
        self.assertTrue(blank["truncated"])
        self.assertIn("max_elements=250", blank["truncation_hint"])
        whole = {k: v for k, v in args.items() if k != "tree_format"}
        whole["full_output"] = True
        full = json.loads(run_driver("call", "get_window_state", json.dumps(whole)))
        self.assertNotIn("tree_format", full)
        self.assertEqual(full["tree_markdown"], expanded["tree_markdown"])
        self.assertEqual(len(full["elements"]), len(expanded["elements"]))
        reduced = {**whole, "tree_format": "elements", "max_elements": 1}
        single_row = json.loads(run_driver("call", "get_window_state", json.dumps(reduced)))
        self.assertEqual(len(single_row["elements"]), 1)
        self.assertTrue(single_row["truncated"])
        self.assertIn("tree_markdown", single_row)
        self.assertNotIn("tree_format", single_row)
        ordinary = json.loads(run_driver("call", "get_window_state", json.dumps({**whole, "full_output": False})))
        self.assertEqual(ordinary["tree_format"], "markdown")
        self.assertNotIn("elements", ordinary)
        self.assertIn("max_elements=250", ordinary["truncation_hint"])

    def test_cua_full_formats(self) -> None:
        window = json.loads(self.observe("Search catalog"))["data"]["window"]
        args = {"pid": self.browser.pid, "window_id": int(window["id"][2:]), "include_screenshot": False,
                "full_output": True, "max_elements": 1, "timeout_ms": 10000}
        for requested in ("elements", "markdown", "both"):
            with self.subTest(requested=requested):
                raw = run_driver("call", "get_window_state", json.dumps({**args, "tree_format": requested}))
                tree = json.loads(raw)
                self.assertNotIn("tree_format", tree)
                self.assertIn("AXWindow", tree["tree_markdown"])
                self.assertEqual([item["role"] for item in tree["elements"]], ["AXWindow"])
                self.assertTrue(tree["truncated"])

    def test_cua_tree_limits(self) -> None:
        window = json.loads(self.observe("Search catalog"))["data"]["window"]
        args = {"pid": self.browser.pid, "window_id": int(window["id"][2:]), "include_screenshot": False,
                "max_elements": 1, "timeout_ms": 2000, "tree_format": "both"}
        proc = subprocess.run([BINARY, "call", "get_window_state", json.dumps(args)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertTrue(result["truncated"])
        self.assertFalse(result["elements_complete"])
        self.assertEqual(result["timeout_ms"], 2000)
        self.assertEqual(result["element_count"], 1)
        self.assertIn("max_elements=1", result["truncation_hint"])
        self.assertNotIn("Search catalog", proc.stdout)
        for invalid in ({"max_depth": False}, {"max_elements": -3}, {"timeout_ms": "1000"}):
            proc = subprocess.run([BINARY, "call", "get_window_state", json.dumps({**args, **invalid})],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("invalid_arguments", proc.stderr)

    def test_cua_tree_partial_reference(self) -> None:
        window = json.loads(self.observe("Search catalog"))["data"]["window"]
        args = {"pid": self.browser.pid, "window_id": int(window["id"][2:]), "include_screenshot": False,
                "max_elements": 15, "tree_format": "elements"}
        cmd = ("--session", "bounded-browser")
        partial = json.loads(run_driver(*cmd, "call", "get_window_state", json.dumps(args)))
        self.assertTrue(partial["truncated"])
        self.assertEqual(partial["truncation_reason"], "node_budget")
        self.assertEqual([e["role"] for e in partial["elements"]],
                         ["AXWindow", "AXWebArea", "AXHeading", "AXStaticText"])
        # At 15 nodes the pinned walker reserves the field's share for a native sibling.
        # A 22-node read remains partial and also includes the editable field.
        args["max_elements"] = 22
        data = json.loads(run_driver(*cmd, "call", "get_window_state", json.dumps(args)))
        self.assertTrue(data["truncated"])
        field = next(row for row in data["elements"] if row["role"] == "AXTextField")
        ref = field["ref_id"]
        result = subprocess.run([BINARY, *cmd, "get", ref, "--property", "role"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(json.loads(result.stdout)["data"]["value"], "textfield")
        other = subprocess.run([BINARY, "--session", "unrelated-browser", "get", ref], capture_output=True, text=True)
        self.assertEqual(json.loads(other.stdout)["error"]["code"], "SNAPSHOT_NOT_FOUND")

    def test_cua_tree_cli(self) -> None:
        window = json.loads(self.observe("Search catalog"))["data"]["window"]
        args: dict[str, str | int] = {"pid": self.browser.pid, "window_id": int(window["id"][2:]), "include_screenshot": False}
        proc = subprocess.run([BINARY, "call", "get_window_state", json.dumps(args)], text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["tree_format"], "markdown")
        self.assertNotIn("elements", data)
        self.assertIn('AXButton "Search"', data["tree_markdown"])
        self.assertNotIn("screenshot_png_b64", data)
        args.update({"include_accessibility_tree": True, "tree_format": "elements", "query": "Search"})
        raw = run_driver("--session", "tree-interoperability", "call", "get_window_state", json.dumps(args))
        data = json.loads(raw)
        self.assertNotIn("tree_markdown", data)
        self.assertEqual([row["element_index"] for row in data["elements"]], [0, 1, 4, 6, 8])
        field = next(e for e in data["elements"] if e.get("label") == "Search catalog" and e["role"] == "AXTextField")
        value = run_driver("--session", "tree-interoperability", "get", field["ref_id"], "--property", "role")
        self.assertEqual(json.loads(value)["data"]["value"], "textfield")

    def test_search_and_navigate(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        field = reference(tree, "textfield", "Search catalog")
        submit = reference(tree, "button", "Search")
        self.assertTrue(field, tree)
        self.assertTrue(submit, tree)
        self.call("desktop_focus", ref_id=field, timeout_ms=120)
        self.call("desktop_set_value", ref_id=field, value="Ferro")
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field))["data"]["value"], "Ferro")
        self.call("desktop_click", ref_id=submit)
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q=Ferro active=false")
        self.sequence += 1
        stale = {"jsonrpc": "2.0", "id": self.sequence, "method": "tools/call",
                 "params": {"name": "desktop_click", "arguments": {"ref_id": submit}}}
        assert self.server.stdin
        self.server.stdin.write(json.dumps(stale) + "\n")
        self.server.stdin.flush()
        self.assertIn("STALE_REF", read_event(self.server))
        results = json.loads(self.observe("Read guide"))["data"]["tree"]
        link = reference(results, "link", "Read guide")
        self.assertTrue(link, results)
        self.call("desktop_click", ref_id=link)
        self.assertEqual(read_event(self.browser), "fixture://catalog/detail active=false")
        self.assertIn('"role":"heading","name":"Desktop guide"', self.observe("Desktop guide"))

    def test_secure_field(self) -> None:
        raw = self.observe("Private field")
        self.assertNotIn("fixture-only-sentinel", raw)
        tree = json.loads(raw)["data"]["tree"]
        self.assertEqual(reference(tree, "textfield", "Private field"), "")

    def test_unfocused_field_delivery(self) -> None:
        self.observe("Search catalog")
        snap = json.loads(run_driver("snapshot","--app","FerroBrowserFixture"))
        field = reference(snap["data"]["tree"],"textfield","Search catalog")
        self.assertTrue(field)
        self.assertFalse(json.loads(run_driver("is",field,"--property","focused"))["data"]["result"])
        failed = subprocess.run([BINARY,"set-value",field,"--timeout-ms=500","--stdin"],
                                input="private-query Δ",text=True,capture_output=True,timeout=5)
        self.assertNotEqual(failed.returncode,0)
        self.assertNotIn("private-query",failed.stdout+failed.stderr)
        error = json.loads(failed.stdout)["error"]
        self.assertEqual(error["code"],"ACTION_FAILED")
        self.assertEqual(json.loads(run_driver("get",field,"--property","value"))["data"]["value"],"")
        self.assertEqual(error["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})

    def test_link_destination(self) -> None:
        tree = json.loads(self.observe("Open edition"))["data"]["tree"]

        def editions(node: object) -> list[str]:
            if not isinstance(node, dict):
                return []
            if node.get("role") == "link" and node.get("name") == "Open edition":
                return [str(node["ref_id"])]
            return [ref for child in node.get("children", []) for ref in editions(child)]

        old, new = editions(tree)
        self.assertNotEqual(old, new)
        button = reference(tree, "button", "Search")
        self.assertTrue(button)
        for token, expected in ((old, "fixture://catalog/old"), (new, "fixture://catalog/new"), (button, None)):
            data = json.loads(self.call("desktop_get", ref_id=token, property="url"))["data"]
            self.assertEqual(data, {"ref": token, "property": "url", "value": expected})

        snap = json.loads(run_driver("snapshot", "--app", "FerroBrowserFixture"))
        _, current = editions(snap["data"]["tree"])
        result = json.loads(run_driver("get", current, "--property", "url"))
        self.assertEqual(result["data"]["value"], "fixture://catalog/new")
        self.assertEqual(len(editions(json.loads(self.observe("Open edition"))["data"]["tree"])), 2)
        assert self.browser.stdout
        with selectors.DefaultSelector() as events:
            events.register(self.browser.stdout, selectors.EVENT_READ)
            self.assertFalse(events.select(0.1), "Reading a destination navigated the fixture")

    def test_readable_field_text(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        field = reference(tree,"textfield","Search catalog")
        self.assertTrue(field)
        self.call("desktop_focus",ref_id=field)
        for value in ("", "   ", "  Δ  "):
            with self.subTest(value=value):
                self.call("desktop_set_value",ref_id=field,value=value)
                literal = json.loads(self.call("desktop_get",ref_id=field,property="value"))["data"]
                readable = json.loads(self.call("desktop_get",ref_id=field))["data"]
                self.assertEqual(literal["value"],value)
                self.assertEqual(readable["value"],value if value.strip() else "Search catalog")

    def test_field_stdin(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        self.assertTrue(reference(tree, "textfield", "Search catalog"))
        snap = json.loads(run_driver("snapshot", "--app", "FerroBrowserFixture"))
        field = reference(snap["data"]["tree"], "textfield", "Search catalog")
        self.assertTrue(field)
        run_driver("focus", field)
        for value in ("private-query Δ", "", "--timeout-ms=10"):
            result = run_driver("set-value", field, "--timeout-ms=500", "--stdin", stdin=value)
            self.assertNotIn("private-query", result)
            self.assertEqual(json.loads(run_driver("get", field, "--property", "value"))["data"]["value"], value)
        run_driver("set-value", field, "--", "--stdin")
        self.assertEqual(json.loads(run_driver("get", field))["data"]["value"], "--stdin")

    def test_cli_search(self) -> None:
        deadline = time.monotonic() + 5
        field = ""
        while not field and time.monotonic() < deadline:
            snap = json.loads(run_driver("snapshot", "--app", "FerroBrowserFixture"))
            field = reference(snap["data"]["tree"], "textfield", "Search catalog")
        self.assertTrue(field)
        submit = reference(snap["data"]["tree"], "button", "Search")
        run_driver("focus", field, "--timeout-ms=0")
        run_driver("set-value", field, "Ferro")
        self.assertEqual(json.loads(run_driver("get", field))["data"]["value"], "Ferro")
        run_driver("click", submit)
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q=Ferro active=false")

    def test_clear_and_verify_field(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        field = reference(tree, "textfield", "Search catalog")
        self.call("desktop_focus", ref_id=field)
        self.call("desktop_set_value", ref_id=field, value="café")
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field, property="value"))["data"]["value"], "café")
        self.assertTrue(json.loads(self.call("desktop_is", ref_id=field, property="focused"))["data"]["result"])
        self.call("desktop_clear", ref_id=field)
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field, property="value"))["data"]["value"], "")
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field))["data"]["value"], "Search catalog")

        self.call("desktop_set_value", timeout_ms=500, ref_id=field, value="--timeout-ms=10")
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field))["data"]["value"], "--timeout-ms=10")
        self.call("desktop_clear", ref_id=field, timeout_ms=90)
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field, property="value"))["data"]["value"], "")
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field))["data"]["value"], "Search catalog")

    def test_wait_for_text_and_window(self) -> None:
        app = "FerroBrowserFixture"
        window = json.loads(run_driver("wait", "--app", app, "--window", "local browser", "--timeout", "2000"))["data"]
        self.assertEqual(window["window"]["title"], "Ferro local browser")
        self.assertTrue(window["found"])
        self.assertEqual(window["window"]["pid"], self.browser.pid)
        missing = subprocess.run([BINARY, "wait", "--app", app, "--window", "LOCAL browser", "--timeout", "180"],
                                 capture_output=True, text=True, timeout=3)
        self.assertEqual(json.loads(missing.stdout)["error"]["code"], "TIMEOUT")
        text = json.loads(run_driver("wait", "--app", app, "--text", "search\u200e   CATALOG", "--timeout", "2000"))["data"]
        self.assertEqual(text["role"], "statictext")
        self.assertIsNone(text["ref"])
        self.assertTrue(text["found"])
        zero = json.loads(run_driver("wait", "--app", app, "--text", "fixture-only-sentinel",
                                     "--count", "0", "--timeout", "2000"))["data"]
        self.assertEqual(zero["count"], 0)
        self.assertIsNone(zero["role"])

    def test_wait_navigation_and_act(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        self.call("desktop_click", ref_id=reference(tree, "button", "Search"))
        result = json.loads(self.call("desktop_wait", app="FerroBrowserFixture", text="Read guide", timeout=3000))
        data = result["data"]
        self.assertEqual(data["role"], "link")
        self.assertTrue(data["ref"].startswith("@" + data["snapshot_id"] + ":e"))
        self.assertLess(data["elapsed_ms"], 3000)
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q= active=false")
        self.call("desktop_click", ref_id=data["ref"])
        self.assertEqual(read_event(self.browser), "fixture://catalog/detail active=false")
        self.assertTrue(json.loads(self.call("desktop_wait", app="FerroBrowserFixture", text="Desktop guide",
                                             timeout=3000))["data"]["found"])

    def test_wait_delayed_link_cross_process(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        with subprocess.Popen([BINARY, "--session", "delay", "wait", "--app", "FerroBrowserFixture",
                               "--text", "Read guide", "--count", "2", "--timeout", "3000"],
                              stdout=subprocess.PIPE, text=True) as waiter:
            time.sleep(0.25)
            self.assertIsNone(waiter.poll())
            self.call("desktop_click", ref_id=reference(tree, "button", "Search"))
            self.assertEqual(read_event(self.browser), "fixture://catalog/results?q= active=false")
            out, _ = waiter.communicate(timeout=4)
        result = json.loads(out)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["data"]["count"], 2)
        ref = result["data"]["ref"]
        frame = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": "desktop_get", "arguments": {"ref_id": ref}}}
        response = json.loads(run_driver("--session", "delay", "mcp", stdin=json.dumps(frame)+"\n"))
        self.assertEqual(response["result"]["structuredContent"]["data"]["value"], "Read guide")

    def test_wait_timeout_preserves_live_refs(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        field = reference(tree, "textfield", "Search catalog")
        self.sequence += 1
        frame = {"jsonrpc": "2.0", "id": self.sequence, "method": "tools/call",
                 "params": {"name": "desktop_wait", "arguments": {
                     "app": "FerroBrowserFixture", "text": "Search catalog", "count": 0, "timeout": 180}}}
        assert self.server.stdin
        self.server.stdin.write(json.dumps(frame) + "\n")
        self.server.stdin.flush()
        failed = json.loads(read_event(self.server))["result"]
        self.assertTrue(failed["isError"])
        self.assertEqual(failed["structuredContent"]["error"]["code"], "TIMEOUT")
        self.assertNotIn("Search catalog", failed["content"][0]["text"])
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=field, property="role"))["data"]["value"], "textfield")

    def test_find_preserves_sibling_paths(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        paths: dict[str, list[str]] = {}

        def index(node: object, path: list[str]) -> None:
            if isinstance(node, dict):
                if node["role"] == "textfield":
                    paths[node["name"]] = path
                for child in node.get("children", []):
                    index(child, [*path, str(node["role"])])

        index(tree, [])
        matches = json.loads(self.call("desktop_find", app="FerroBrowserFixture", role="textfield"))["data"]["matches"]
        self.assertEqual([match["name"] for match in matches], ["Search catalog", "Private field"])
        for match in matches:
            self.assertEqual(match["path"], paths[match["name"]])
        self.assertIsNone(matches[1]["ref_id"])
        self.assertIsNone(matches[1]["value"])

    def test_find_checkbox_states(self) -> None:
        # The first read must discover the checkbox without client polling.
        app = "FerroBrowserFixture"
        first = self.call("desktop_snapshot",app=app)
        self.assertIn("Include archived",first)
        for states,count in ((["checked"],0),(["disabled=false","checked=0"],1),
                             (["checked=false","checked=1"],0),(["focused=0"],1)):
            args = [part for flag in states for part in ("--state",flag)]
            cli = json.loads(run_driver("find","--app",app,"--role","checkbox","--count",*args))
            self.assertEqual(cli["data"],{"count":count})
            mcp = json.loads(self.call("desktop_find",app=app,role="checkbox",count=True,states=states))
            self.assertEqual(mcp,cli)
        match = json.loads(self.call("desktop_find",app=app,role="checkbox",first=True,
                                     states=["checked=false","disabled=0"]))["data"]["match"]
        self.assertEqual(match["name"],"Include archived")
        self.call("desktop_check",ref_id=match["ref_id"])
        fresh = json.loads(self.call("desktop_find",app=app,role="checkbox",count=True,states=["checked"]))
        self.assertEqual(fresh["data"]["count"],1)
        self.call("desktop_uncheck",ref_id=match["ref_id"])
        cleared = json.loads(self.call("desktop_find",app=app,role="checkbox",count=True,states=["checked"]))
        self.assertEqual(cleared["data"]["count"],0)

    def test_choice_web_form(self) -> None:
        tree = json.loads(self.observe("Include archived"))["data"]["tree"]
        option = reference(tree, "checkbox", "Include archived")
        self.assertTrue(option)
        for action, expected in (("check", True), ("toggle", False), ("uncheck", False), ("check", True)):
            outcome = json.loads(self.call("desktop_" + action, ref_id=option))
            self.assertEqual(outcome["command"], action)
            state = json.loads(self.call("desktop_is", ref_id=option, property="checked"))
            self.assertEqual(state["data"]["result"], expected)
        self.call("desktop_click", ref_id=reference(tree, "button", "Search"))
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q=&archive=yes active=false")

    def test_root_group_actions(self) -> None:
        self.observe("Current")
        group = json.loads(self.call("desktop_find", app="FerroBrowserFixture", role="group",
                                     name="Current", first=True))["data"]["match"]
        self.assertFalse(group["interactive"])
        self.assertTrue(group["ref_id"])
        assert self.server.stdin
        for command in ("click", "focus"):
            frame = {"jsonrpc": "2.0", "id": 40, "method": "tools/call",
                     "params": {"name": "desktop_" + command, "arguments": {"ref_id": group["ref_id"]}}}
            self.server.stdin.write(json.dumps(frame) + "\n")
            self.server.stdin.flush()
            error = json.loads(read_event(self.server))["result"]["structuredContent"]["error"]
            self.assertEqual(error["code"], "ACTION_NOT_SUPPORTED")

    def test_root_find_and_count(self) -> None:
        tree = json.loads(self.observe("Current"))["data"]["tree"]
        token = reference(tree, "group", "Current")
        count = json.loads(self.call("desktop_find", root=token, role="link", count=True))
        self.assertEqual(count["data"], {"count": 1})
        matches = json.loads(self.call("desktop_find", root=token, role="link", name="Open edition"))["data"]
        self.assertEqual(matches["total_matches"], 1)
        link = matches["matches"][0]
        self.assertEqual(link["path"], ["group"])
        self.call("desktop_click", ref_id=link["ref_id"])
        self.assertEqual(read_event(self.browser), "fixture://catalog/new active=false")

    def test_root_cli_session(self) -> None:
        self.observe("Open edition")
        session = ("--session", "sections")
        groups = json.loads(run_driver(*session, "find", "--app", "FerroBrowserFixture",
                                       "--role", "group", "--name", "Previous"))
        token = groups["data"]["matches"][0]["ref_id"]
        self.assertTrue(token)
        for args, code in [(("snapshot", "--root", token), "SNAPSHOT_NOT_FOUND"),
                           ((*session, "snapshot", "--root", token, "--app", "FerroBrowserFixture"), "INVALID_ARGS"),
                           ((*session, "find", "--root", token, "--window-id", "w-1"), "INVALID_ARGS")]:
            failed = subprocess.run([BINARY, *args], capture_output=True, text=True, timeout=5)
            self.assertEqual(json.loads(failed.stdout)["error"]["code"], code)
        scoped = json.loads(run_driver(*session, "snapshot", "--root", token, "--max-depth", "0"))["data"]
        self.assertEqual(scoped["ref_count"], 1)
        self.assertEqual(scoped["tree"]["children_count"], 1)
        self.assertEqual(scoped["tree"]["available_actions"], [])
        self.assertEqual(scoped["tree"]["name"], "Previous")
        found = json.loads(run_driver(*session, "find", "--root", scoped["tree"]["ref_id"], "--role", "link"))
        self.assertEqual(found["data"]["total_matches"], 1)
        link = found["data"]["matches"][0]["ref_id"]
        run_driver(*session, "click", link)
        self.assertEqual(read_event(self.browser), "fixture://catalog/old active=false")
        failed = subprocess.run([BINARY, *session, "snapshot", "--root", link], capture_output=True, text=True)
        self.assertEqual(json.loads(failed.stdout)["error"]["code"], "STALE_REF")

    def test_root_leaf(self) -> None:
        token = reference(json.loads(self.observe("Search catalog"))["data"]["tree"], "button", "Search")
        scoped = json.loads(self.call("desktop_snapshot", root=token, max_depth=0))["data"]
        self.assertEqual(scoped["tree"]["name"], "Search")
        self.assertEqual(scoped["ref_count"], 1)
        self.assertNotIn("Private field", str(scoped))
        self.call("desktop_click", ref_id=scoped["tree"]["ref_id"])
        self.assertEqual(read_event(self.browser), "fixture://catalog/results?q= active=false")

    def test_root_bounds_cli(self) -> None:
        self.observe("Current")
        data = json.loads(run_driver("snapshot", "--app", "FerroBrowserFixture", "--include-bounds"))["data"]
        self.assertGreater(data["tree"]["bounds"]["width"], 0)
        token = reference(data["tree"], "button", "Search")
        scoped = json.loads(run_driver("snapshot", "--root", token, "--include-bounds"))["data"]
        actual = json.loads(run_driver("get", token, "--property", "bounds"))["data"]["value"]
        self.assertEqual(scoped["tree"]["bounds"], actual)
        self.assertGreater(actual["height"], 0)

    def test_root_bounds_mcp(self) -> None:
        plain = json.loads(self.observe("Current"))["data"]["tree"]
        self.assertNotIn("bounds", plain)
        group = reference(plain, "group", "Current")
        node = json.loads(self.call("desktop_snapshot", root=group, include_bounds=True))["data"]["tree"]
        self.assertGreater(node["children"][0]["bounds"]["width"], 0)
        raw = self.call("desktop_snapshot", root=node["ref_id"], include_bounds=False)
        self.assertNotIn('"bounds"', raw)

    def test_skeleton_web_drill(self) -> None:
        self.observe("Search catalog")
        raw = self.call("desktop_snapshot", app="FerroBrowserFixture", skeleton=True, interactive_only=True)
        self.assertNotIn("Open edition", raw)
        tree = json.loads(raw)["data"]["tree"]
        self.assertFalse(reference(tree, "textfield", "Private field"))
        group = reference(tree, "group", "Current")
        self.assertTrue(group)
        subtree = json.loads(self.call("desktop_snapshot", root=group, skeleton=True))["data"]["tree"]
        self.assertEqual(subtree["name"], "Current")
        link = reference(subtree, "link", "Open edition")
        self.assertEqual(json.loads(self.call("desktop_get", ref_id=link, property="role"))["data"]["value"], "link")

    def test_skeleton_passive_anchors(self) -> None:
        self.observe("Search catalog")
        session = ("--session", f"passive-{self.browser.pid}")
        data = json.loads(run_driver(*session, "snapshot", "--app", "FerroBrowserFixture", "--skeleton"))["data"]
        self.assertEqual(data["ref_count"], 5)
        tree = data["tree"]
        for role, name in [("heading", "Fixture catalog"), ("form", ""), ("statictext", "Private field")]:
            with self.subTest(role=role):
                token = reference(tree, role, name)
                self.assertTrue(token)
                for command in ("click", "focus"):
                    result = subprocess.run([BINARY, *session, command, token], capture_output=True, timeout=5)
                    self.assertEqual(json.loads(result.stdout)["error"]["code"], "ACTION_NOT_SUPPORTED")
                branch = json.loads(run_driver(*session, "snapshot", "--root", token))["data"]["tree"]
                self.assertEqual(branch["role"], role)
                self.assertTrue(branch["children"])

    def test_element_waits(self) -> None:
        tree = json.loads(self.observe("Search catalog"))["data"]["tree"]
        ref = reference(tree,"textfield","Search catalog")
        for predicate in ("exists","visible","enabled"):
            data = json.loads(self.call("desktop_wait",element=ref,predicate=predicate,timeout=3000))["data"]
            self.assertEqual(data["ref"],ref)
            self.assertTrue(data["observed"][predicate])
        blank = self.call("desktop_wait",element=ref,predicate="value",value="",timeout=3000)
        self.assertTrue(json.loads(blank)["data"]["observed"]["matched"])
        for action in ("clear","set-value","type"):
            result = self.call("desktop_wait",element=ref,predicate="actionable",action=action,timeout=3000)
            self.assertTrue(json.loads(result)["data"]["observed"]["actionable"])
        self.call("desktop_focus",ref_id=ref)
        self.call("desktop_set_value",ref_id=ref,value="café")
        raw = self.call("desktop_wait",element=ref,predicate="value",value="café",timeout=3000)
        self.assertNotIn("café",raw)
        self.assertEqual(json.loads(raw)["data"]["observed"],
                         {"expected_chars":4,"value_chars":4,"matched":True,"value_present":True})
        assert self.server.stdin
        for predicate, options, code in [("value",{"value":"do-not-echo"},"TIMEOUT"),
                                         ("actionable",{"action":"set-value"},"ACTION_NOT_SUPPORTED")]:
            token = ref if predicate == "value" else reference(tree,"button","Search")
            request = {"jsonrpc":"2.0","method":"tools/call","id":81,"params":{"name":"desktop_wait",
                       "arguments":{"element":token,"predicate":predicate,"timeout":500,**options}}}
            self.server.stdin.write(json.dumps(request)+"\n")
            self.server.stdin.flush()
            reply = read_event(self.server)
            for private in ("do-not-echo","café"):
                self.assertNotIn(private,reply)
            self.assertEqual(json.loads(reply)["result"]["structuredContent"]["error"]["code"],code)
        self.assertEqual(json.loads(self.call("desktop_get",ref_id=ref,property="value"))["data"]["value"],"café")
