"""Compare fresh tree reads with the scalar fallback on a private window."""
import json
from pathlib import Path
import re
import subprocess
import tempfile
from typing import NamedTuple
import unittest

from test_surface_inventory import BUILD, ROOT, Fixture, build_fixture, read_event
from test_browser import reference


class Observation(NamedTuple):
    tree: str
    scalars: int
    batches: int
    focus_reads: int


class SnapshotReads(unittest.TestCase):
    stage: Path
    binary: Path

    @classmethod
    def setUpClass(cls) -> None:
        temp = tempfile.TemporaryDirectory(dir=BUILD)
        cls.addClassCleanup(temp.cleanup)
        cls.stage = Path(temp.name)
        module = cls.stage / "snapshot.ll"
        subprocess.run([BUILD / "release/ferro", "build", "--plugger", "plugger.lock", "src",
                        "--emit-llvm", module, "-o", cls.stage / "unused"], cwd=ROOT, check=True)
        code = module.read_text()
        for symbol, replacement in (("AXUIElementPerformAction", "fixtureAction"),
                                    ("AXUIElementSetAttributeValue", "fixtureSet"),
                                    ("AXUIElementCopyAttributeValue", "fixtureScalar"),
                                    ("AXUIElementCopyParameterizedAttributeValue", "fixtureAttributed"),
                                    ("AXUIElementCopyMultipleAttributeValues", "fixtureBatch")):
            if f"@{symbol}(" not in code:
                raise RuntimeError(f"Missing provider call {symbol}")
            code = code.replace(f"@{symbol}(", f"@{replacement}(")
        module.write_text(code)
        flags: list[str] = json.loads((ROOT / "plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
        cls.binary = cls.stage / "probe"
        subprocess.run(["clang", "-target", "arm64-apple-macosx15.0.0", "-O2", module,
                        ROOT / "tests/fixtures/snapshot_reads.c", *flags, "-o", cls.binary], check=True)

    def observe(self, name: str, mode: str) -> Observation:
        result = subprocess.run([self.binary, "snapshot", "--app", name], capture_output=True, text=True,
                                env={"HOME": str(self.stage), "PATH": "/usr/bin:/bin", "FIXTURE_READS": mode},
                                timeout=10, check=False)
        if result.returncode:
            code: str = json.loads(result.stdout)["error"]["code"]
            self.fail(f"{name} snapshot ({mode}) failed with {code}")
        self.assertNotIn("fixture-only-sentinel", result.stdout)
        self.assertNotIn("unguarded value", result.stderr)
        tree = json.dumps(json.loads(result.stdout)["data"]["tree"], sort_keys=True)
        return Observation(re.sub(r"@s[a-z0-9]+:", "@snapshot:", tree),
                           result.stderr.count("scalar\n"), result.stderr.count("batch\n"), result.stderr.count("focused\n"))

    def compare(self, name: str, source: str, ready: str, label: str) -> None:
        fixture = Fixture(build_fixture(name, source))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), ready)
        # WKNavigationDelegate reports navigation before the AX subtree exists.
        # Compare the three transports only after the same label is visible.
        if source.endswith("Browser.swift"):
            subprocess.run([self.binary, "wait", "--app", name, "--text", label, "--timeout", "4000"],
                           env={"HOME": str(self.stage), "PATH": "/usr/bin:/bin"},
                           capture_output=True, check=True, timeout=5)
        normal = self.observe(name, "native")
        self.assertGreater(normal.batches, 0)
        self.assertIn(label, normal.tree)
        fallback = self.observe(name, "scalar")
        self.assertEqual(normal.tree, fallback.tree)
        self.assertGreater(fallback.focus_reads, 0)
        self.assertEqual(normal.focus_reads, 0, "Fresh snapshots read focus separately for each control")
        self.assertEqual(normal.tree, self.observe(name, "short").tree)
        self.assertLess(normal.scalars + normal.batches, fallback.scalars)
        print(name, normal.scalars, "scalar +", normal.batches, "batch vs", fallback.scalars, "scalar")

    def test_choice_recovery(self) -> None:
        name = "FerroChoiceRead"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Choices.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        env = {"HOME":str(self.stage),"PATH":"/usr/bin:/bin"}
        snap = subprocess.check_output([self.binary,"snapshot","--app",name],env=env,text=True,timeout=5)
        token = reference(json.loads(snap)["data"]["tree"],"checkbox","Subscribe")
        self.assertTrue(token)
        for mode, reads in (("choice-invalid",1),("choice-busy",2),("choice-once",3)):
            with self.subTest(mode=mode):
                result = subprocess.run([self.binary,"check",token],env={**env,"FIXTURE_READS":mode},
                                        capture_output=True,text=True,timeout=5)
                reply = json.loads(result.stdout)
                if mode == "choice-once":
                    self.assertTrue(reply["ok"],reply)
                    self.assertEqual(read_event(fixture),"Subscribe 1 active=false")
                else:
                    self.assertEqual(reply["error"]["disposition"]["delivery"],"not_delivered")
                self.assertEqual(result.stderr.count("press attempt\n"),int(mode == "choice-once"))
                self.assertEqual(result.stderr.count("choice read\n"),reads)

    def test_parent_recovery(self) -> None:
        name = "FerroParentRead"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Disclosure.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        env = {"HOME": str(self.stage), "PATH": "/usr/bin:/bin"}
        snap = subprocess.run([self.binary, "snapshot", "--app", name], env=env, capture_output=True,
                              text=True, check=True, timeout=5)
        token = reference(json.loads(snap.stdout)["data"]["tree"], "disclosure", "Details")
        self.assertTrue(token)
        for mode, count in (("parent-invalid", 1), ("parent-busy", 2), ("parent-changed", 2), ("parent-once", 2)):
            with self.subTest(mode=mode):
                result = subprocess.run([self.binary, "get", token, "--property", "role"],
                                        env={**env, "FIXTURE_READS": mode}, capture_output=True, text=True, timeout=5)
                reply = json.loads(result.stdout)
                if mode == "parent-once":
                    self.assertTrue(reply["ok"], reply)
                    self.assertEqual(reply["data"]["value"], "disclosure")
                else:
                    self.assertEqual(reply["error"]["code"], "STALE_REF")
                self.assertEqual(result.stderr.count("parent read\n"), count)

    def test_reference_attributes(self) -> None:
        name = "FerroReferenceAttributes"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Disclosure.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        env = {"HOME": str(self.stage), "PATH": "/usr/bin:/bin"}
        snap = subprocess.run([self.binary, "snapshot", "--app", name], env=env, capture_output=True,
                              text=True, check=True, timeout=5)
        token = reference(json.loads(snap.stdout)["data"]["tree"], "disclosure", "Details")
        self.assertTrue(token)
        self.assertGreater(snap.stderr.count("reference attributes\n"), 0)
        for mode in ("native", "unsupported", "short", "malformed", "changed"):
            with self.subTest(mode=mode):
                result = subprocess.run([self.binary, "get", token, "--property", "role"],
                                        env={**env, "FIXTURE_READS": "reference-" + mode},
                                        capture_output=True, text=True, timeout=5)
                self.assertNotIn("fixture-only-sentinel", result.stdout + result.stderr)
                self.assertNotIn("unguarded value", result.stderr)
                self.assertIn("reference attributes", result.stderr)
                reply = json.loads(result.stdout)
                if mode == "changed":
                    self.assertEqual(reply["error"]["code"], "STALE_REF")
                else:
                    self.assertEqual(reply["data"]["value"], "disclosure")
                if mode in ("unsupported", "short", "malformed"):
                    self.assertIn("individual identifier", result.stderr)
                elif mode == "native":
                    self.assertNotIn("individual identifier", result.stderr)

    def test_destination_attributes(self) -> None:
        name = "FerroDestinationAttributes"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Disclosure.swift"), "--refusals")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        env = {"HOME": str(self.stage), "PATH": "/usr/bin:/bin"}
        snap = subprocess.run([self.binary, "snapshot", "--app", name], env=env, capture_output=True,
                              text=True, check=True, timeout=5)
        token = reference(json.loads(snap.stdout)["data"]["tree"], "disclosure", "Details")
        self.assertTrue(token)
        values: dict[str, str | None] = {"relative": "fixture://catalog/new", "string": 'fixture://catalog/Δ?q="new"',
                                        "empty": None, "missing": None, "unsupported": None,
                                        "null": None, "nul": "a\x00b", "boundary": "Δ" * 32768}
        errors = {"type": "ACTION_FAILED", "large": "ACTION_FAILED", "denied": "PERM_DENIED",
                  "stale": "STALE_REF", "timeout": "TIMEOUT"}
        native_codes = {"type": -2147483648, "large": -2147483647, "denied": -25211,
                        "stale": -25202, "timeout": -25204}
        for mode in [*values, *errors]:
            with self.subTest(mode=mode):
                result = subprocess.run([self.binary, "get", token, "--property", "url"],
                                        env={**env, "FIXTURE_READS": "url-" + mode},
                                        capture_output=True, text=True, timeout=5)
                self.assertNotIn("fixture-only-sentinel", result.stdout + result.stderr)
                self.assertNotIn("press attempt", result.stderr)
                reply = json.loads(result.stdout)
                if mode in errors:
                    self.assertEqual(reply["error"]["code"], errors[mode])
                    self.assertEqual(reply["error"]["details"], {
                        "attribute": "AXURL", "kind": "surface_read", "complete": False,
                        "ax_error": native_codes[mode], "retryable": mode == "timeout"})
                else:
                    self.assertEqual(reply["data"]["value"], values[mode])
                self.assertEqual(result.stderr.count("read destination"), 1)

        self.assertGreaterEqual(snap.stderr.count("reference attributes"), 2)
        stale = subprocess.run([self.binary, "get", token, "--property=url"],
                               env={**env, "FIXTURE_READS": "reference-changed"},
                               capture_output=True, text=True, timeout=5)
        self.assertEqual(json.loads(stale.stdout)["error"]["code"], "STALE_REF")
        self.assertNotIn("read destination", stale.stderr)
        self.assertNotIn("fixture-only-sentinel", stale.stdout + stale.stderr)
        with self.subTest(deadline="permission"):
            denied = subprocess.run([self.binary, "get", token, "--property=url", "--timeout-ms=1000"],
                                    env={**env, "FIXTURE_READS": "url-denied-late"},
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(json.loads(denied.stdout)["error"]["code"], "PERM_DENIED")
        for stage in ("window", "identity"):
            with self.subTest(deadline=stage):
                delayed = subprocess.run([self.binary, "get", token, "--property=url", "--timeout-ms=1000"],
                                         env={**env, "FIXTURE_READS": f"url-{stage}-late"},
                                         capture_output=True, text=True, timeout=5)
                self.assertIn("late response", delayed.stderr)
                self.assertEqual(json.loads(delayed.stdout)["error"]["code"], "TIMEOUT")
                self.assertNotIn("read after expiry", delayed.stderr)
                self.assertNotIn("read destination", delayed.stderr)
        with self.subTest(deadline="lookup"):
            lookup = subprocess.run([self.binary, "get", token, "--property=url", "--timeout-ms=1000"],
                                    env={**env, "FIXTURE_READS": "url-lookup-late"},
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(json.loads(lookup.stdout)["error"]["code"], "TIMEOUT")
            self.assertEqual(lookup.stderr.count("reference attributes"), 1)
            self.assertNotIn("read destination", lookup.stderr)
        with self.subTest(deadline="native"):
            late = subprocess.run([self.binary, "get", token, "--property=url", "--timeout-ms=1000"],
                                  env={**env, "FIXTURE_READS": "url-late"},
                                  capture_output=True, text=True, timeout=5)
            self.assertIn("read destination", late.stderr)
            self.assertNotIn("fixture-only-sentinel", late.stdout + late.stderr)
            self.assertEqual(json.loads(late.stdout)["error"]["code"], "TIMEOUT")
        with self.subTest(deadline="expired"):
            expired = subprocess.run([self.binary, "get", "--timeout-ms", "0", token, "--property=url"],
                                     env={**env, "FIXTURE_READS": "url-string"},
                                     capture_output=True, text=True, timeout=5)
            self.assertNotIn("read destination", expired.stderr)
            self.assertEqual(json.loads(expired.stdout)["error"]["code"], "TIMEOUT")

    def test_style_reads(self) -> None:
        name = "FerroStyleAttributes"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Disclosure.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        env = {"HOME": str(self.stage), "PATH": "/usr/bin:/bin"}
        snap = subprocess.run([self.binary, "snapshot", "--app", name], env=env, capture_output=True,
                              text=True, check=True, timeout=5)
        token = reference(json.loads(snap.stdout)["data"]["tree"], "disclosure", "Details")
        self.assertTrue(token)
        errors = {"count-missing": "ACTION_NOT_SUPPORTED", "count-denied": "PERM_DENIED",
                  "unsupported": "ACTION_NOT_SUPPORTED", "denied": "PERM_DENIED", "stale": "STALE_REF",
                  "timeout": "TIMEOUT", "wrong": "ACTION_NOT_SUPPORTED", "long": "ACTION_NOT_SUPPORTED"}
        for mode in ["empty", "plain", *errors]:
            with self.subTest(mode=mode):
                result = subprocess.run([self.binary, "get", token, "--property", "text-styles",
                                         "--offset=2", "--limit=3"],
                                        env={**env, "FIXTURE_READS": "style-" + mode},
                                        capture_output=True, text=True, timeout=5)
                self.assertNotIn("fixture-only-sentinel", result.stdout + result.stderr)
                self.assertNotIn("press attempt", result.stderr)
                if mode == "empty" or mode.startswith("count-"):
                    self.assertNotIn("range ", result.stderr)
                else:
                    self.assertEqual(result.stderr.count("range 2 3"), 1)
                reply = json.loads(result.stdout)
                if mode in errors:
                    self.assertEqual(reply["error"]["code"], errors[mode])
                elif mode == "empty":
                    self.assertEqual(reply["data"]["value"], {"runs": [], "total_chars": 0, "truncated": False})
                else:
                    self.assertEqual(reply["data"]["value"], {"runs": [{"start": 2, "end": 5, "text": "abc"}],
                                                              "total_chars": 7, "truncated": True})

    def test_partial_tree(self) -> None:
        name = "FerroBatchPartial"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Browser.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "fixture://catalog/ active=false")
        env = {"HOME": str(self.stage), "PATH": "/usr/bin:/bin"}
        subprocess.run([self.binary, "wait", "--app", name, "--text", "Search catalog", "--timeout", "4000"],
                       env=env, capture_output=True, check=True, timeout=5)
        listing = subprocess.run([self.binary, "list-windows", "--app", name], capture_output=True,
                                 text=True, timeout=5, env=env, check=True)
        window, = json.loads(listing.stdout)["data"]
        self.assertEqual(window["pid"], fixture.pid)
        args = {"pid": fixture.pid, "window_id": int(window["id"][2:]), "include_screenshot": False,
                "max_elements": 22, "tree_format": "elements", "verbose": True}
        counts: list[int] = []
        roles: list[list[str]] = []
        metadata: list[str] = []
        requests: list[int] = []
        for mode in ("native", "scalar", "short", "metadata-unsupported", "metadata-malformed", "metadata-separate"):
            result = subprocess.run([self.binary, "call", "get_window_state", json.dumps(args)], timeout=5,
                                    env={**env, "FIXTURE_READS": mode}, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)
            self.assertNotIn("fixture-only-sentinel", result.stdout)
            self.assertNotIn("unguarded value", result.stderr)
            self.assertIn("batch\n", result.stderr)
            self.assertEqual(data["truncation_reason"], "node_budget", (mode, data["nodes_visited"], data["walk_elapsed_ms"]))
            rows = data["elements"]
            self.assertTrue(any("frame" in row for row in rows))
            metadata.append(json.dumps([[row.get(key) for key in ("role", "enabled", "selected", "frame")]
                                        for row in rows], sort_keys=True))
            requests.append(result.stderr.count("individual metadata\n"))
            if mode == "native":
                self.assertEqual(result.stderr.count("combined row\n"), data["nodes_visited"])
                self.assertNotIn("grouped metadata", result.stderr)
            if mode == "metadata-separate":
                self.assertEqual(result.stderr.count("grouped metadata\n"), len(rows))
            roles.append([row["role"] for row in data["elements"]])
            self.assertIn("AXTextField", roles[-1])
            counts.append(result.stderr.count("scalar\n") + (result.stderr.count("batch\n") if mode == "native" else 0))
        self.assertEqual(roles[0], roles[1])
        self.assertEqual(roles[0], roles[2])
        self.assertLess(counts[0], counts[1])
        for mode_index in range(1, len(metadata)):
            self.assertEqual(metadata[0], metadata[mode_index])
        self.assertLess(requests[0], requests[3])
        self.assertEqual(requests[3], requests[4])
        self.assertEqual(requests[0], requests[5])
        print(name, counts, "individual metadata calls", requests)
        for output in ("both", "markdown", "full"):
            with self.subTest(output=output):
                options = {**args, "full_output": True} if output == "full" else {**args, "tree_format": output}
                result = subprocess.run([self.binary, "call", "get_window_state", json.dumps(options)],
                                        timeout=5, env=env, capture_output=True, text=True, check=True)
                reply = json.loads(result.stdout)
                self.assertEqual(reply["truncation_reason"], "node_budget")
                self.assertIn("tree_markdown", reply)
                expected = 0 if output == "markdown" else reply["nodes_visited"]
                self.assertEqual(result.stderr.count("combined row\n"), expected)
                self.assertNotIn("grouped metadata", result.stderr)

    def test_wait(self) -> None:
        name = "FerroBatchWait"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Outline.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready active=false")
        result = subprocess.run([self.binary, "wait", "--app", name, "--text", "Sections", "--timeout", "4000"],
                                env={"HOME": str(self.stage), "PATH": "/usr/bin:/bin"},
                                capture_output=True, check=True, text=True, timeout=5)
        self.assertTrue(json.loads(result.stdout)["data"]["found"])
        self.assertIn("batch\n", result.stderr)
        self.assertNotIn("expanded\n", result.stderr)
        self.assertNotIn("unguarded value", result.stderr)

    def test_expired_wait(self) -> None:
        name = "FerroBatchDeadline"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Outline.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready active=false")
        result = subprocess.run([self.binary, "wait", "--app", name, "--text", "Sections", "--timeout", "2000"],
                                env={"HOME": str(self.stage), "PATH": "/usr/bin:/bin", "FIXTURE_READS": "slow"},
                                capture_output=True, text=True, timeout=6)
        self.assertNotEqual(result.returncode, 0, "An expired read returned a late match")
        self.assertEqual(json.loads(result.stdout)["error"]["code"], "TIMEOUT")
        self.assertEqual(result.stderr.count("batch\n"), 1)

    def test_wait_stops_fallback_at_deadline(self) -> None:
        name = "FerroWaitReadDeadline"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Outline.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready active=false")
        env = {"HOME":str(self.stage),"PATH":"/usr/bin:/bin"}
        command = [self.binary,"wait","--app",name,"--text","Sections","--timeout","2000"]
        for mode in ("wait-batch","wait-scalar"):
            with self.subTest(mode=mode):
                result = subprocess.run(command, env={**env,"FIXTURE_READS":mode},
                                        capture_output=True, text=True, timeout=6)
                self.assertEqual(result.returncode,1)
                self.assertEqual(json.loads(result.stdout)["error"]["code"],"TIMEOUT")
                self.assertIn("batch\n",result.stderr)
                self.assertEqual(result.stderr.count("late response\n"),1)
                self.assertNotIn("read after expiry",result.stderr)
        for mode in ("scalar","native"):
            with self.subTest(recovery=mode):
                recovered = subprocess.check_output(command,env={**env,"FIXTURE_READS":mode},stderr=subprocess.PIPE,timeout=6)
                self.assertTrue(json.loads(recovered)["data"]["found"])

    def test_disclosure_deadline(self) -> None:
        name = "FerroTimedDisclosure"
        fixture = Fixture(build_fixture(name,"tests/fixtures/Disclosure.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready")
        env = {"HOME":str(self.stage),"PATH":"/usr/bin:/bin"}
        raw = subprocess.check_output([self.binary,"snapshot","--app",name],env=env,timeout=5)
        token = reference(json.loads(raw)["data"]["tree"],"disclosure","Details")
        self.assertTrue(token)
        command = [self.binary,"expand",token,"--timeout-ms=500"]
        for phase, code, delivery, presses in (
            ("enabled","TIMEOUT","not_delivered",0),
            ("delivery","TIMEOUT","delivered_unverified",1),
            ("uncertain","ACTION_FAILED","unknown",1),
        ):
            with self.subTest(phase=phase):
                result = subprocess.run(command,env={**env,"FIXTURE_READS":"disclosure-"+phase},
                                        capture_output=True,text=True,timeout=5)
                if phase == "enabled":
                    self.assertIn("slow enablement",result.stderr)
                self.assertEqual(result.stderr.count("press attempt\n"),presses)
                self.assertEqual(result.returncode,1)
                error = json.loads(result.stdout)["error"]
                self.assertEqual(error["code"],code)
                self.assertEqual(error["disposition"],{"delivery":delivery,"retry":"unsafe" if presses else "safe"})
        recovered = subprocess.check_output(command,env=env,stderr=subprocess.PIPE,timeout=5)
        self.assertEqual(json.loads(recovered)["data"]["disposition"]["delivery"],"delivered_verified")
        self.assertEqual(read_event(fixture),"Details 1 active=false")

    def test_edit_enablement(self) -> None:
        name = "FerroEnableEditor"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Browser.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "fixture://catalog/ active=false")
        env = {"HOME": str(self.stage), "PATH": "/usr/bin:/bin"}
        subprocess.run([self.binary, "wait", "--app", name, "--text", "Search catalog", "--timeout", "4000"],
                       env=env, capture_output=True, check=True, timeout=5)
        snap = subprocess.run([self.binary, "snapshot", "--app", name], env=env, capture_output=True,
                              text=True, check=True, timeout=5)
        field = reference(json.loads(snap.stdout)["data"]["tree"], "textfield", "Search catalog")
        self.assertTrue(field)
        # WebKit accepts AXValue writes only after the field has focus.
        subprocess.run([self.binary, "focus", field], env=env, capture_output=True, check=True, timeout=5)
        for mode, reads in (("once", 2), ("busy", 2), ("invalid", 1), ("moved", 1), ("secure", 1),
                            ("zero", 1), ("clear", 2), ("late", 0), ("long", 0)):
            with self.subTest(mode=mode):
                args = ["clear", field] if mode == "clear" else ["set-value", field, "--stdin"]
                if mode == "zero":
                    args.append("--timeout-ms=0")
                if mode == "late":
                    args.append("--timeout-ms=500")
                if mode == "long":
                    args.append("--timeout-ms=600000")
                result = subprocess.run([self.binary, *args],
                                        env={**env, "FIXTURE_READS": "edit-late" if mode == "long" else "edit-" + mode},
                                        input=None if mode == "clear" else "fixture-edit", capture_output=True, text=True, timeout=5)
                reply = json.loads(result.stdout)
                self.assertNotIn("fixture-edit", result.stdout + result.stderr)
                delivered = mode in ("once", "clear", "late", "long")
                if mode in ("late", "long"):
                    self.assertGreater(result.stderr.count("edit readback\n"), 1)
                    self.assertLessEqual(result.stderr.count("edit readback\n"), 25)
                self.assertEqual(result.stderr.count("edit attempt\n"), int(delivered))
                self.assertEqual(result.stderr.count("edit enabled\n"), reads)
                if delivered:
                    self.assertTrue(reply["ok"], reply)
                    self.assertEqual(reply["data"]["disposition"]["delivery"], "delivered_verified")
                else:
                    self.assertEqual(reply["error"]["code"], "STALE_REF")
                if mode == "moved":
                    self.assertIn("changed window", result.stderr)
                if mode == "secure":
                    self.assertIn("changed identity", result.stderr)

    def test_delegated_focus(self) -> None:
        name = "FerroFocusEditor"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Browser.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "fixture://catalog/ active=false")
        env = {"HOME": str(self.stage), "PATH": "/usr/bin:/bin"}
        subprocess.run([self.binary, "wait", "--app", name, "--text", "Search catalog", "--timeout", "4000"],
                       env=env, capture_output=True, check=True, timeout=5)
        snap = subprocess.run([self.binary, "snapshot", "--app", name], env=env, capture_output=True,
                              text=True, check=True, timeout=5)
        field = reference(json.loads(snap.stdout)["data"]["tree"], "textfield", "Search catalog")
        self.assertTrue(field)
        for mode in ("secure","renamed"):
            with self.subTest(mode=mode):
                result = subprocess.run([self.binary,"focus",field,"--timeout-ms=500"],
                                        env={**env,"FIXTURE_READS":"focus-"+mode},
                                        capture_output=True,text=True,timeout=5)
                self.assertEqual(result.stderr.count("bound identity\n"),1)
                self.assertNotIn("focus attempt",result.stderr)
                self.assertNotIn("unguarded value",result.stderr)
                self.assertEqual(json.loads(result.stdout)["error"]["code"],"STALE_REF")
        for mode,verified in (("feedback",True),("delayed",True),("short",True),("child",True),("grandchild",True),("uncertain",True),
                              ("missing",False),("invalid",False),("deep",False),("late",False),("zero",True)):
            with self.subTest(mode=mode):
                result = subprocess.run([self.binary,"focus",field,"--timeout-ms=0" if mode == "zero" else "--timeout-ms=500"],env={**env,"FIXTURE_READS":"focus-"+mode},
                                        capture_output=True,text=True,timeout=5)
                reply = json.loads(result.stdout)
                self.assertEqual(result.stderr.count("focus attempt\n"),1)
                self.assertEqual(reply["ok"],verified)
                receipt = reply["data" if verified else "error"]["disposition"]
                self.assertEqual(receipt["retry"],"unsafe")
                self.assertEqual(receipt["delivery"],"delivered_verified" if verified else "unknown")
                if mode == "feedback":
                    self.assertIn("feedback geometry",result.stderr)
                    self.assertLess(result.stderr.index("focus attempt"),result.stderr.index("feedback geometry"))
                if mode in ("delayed","short"):
                    self.assertEqual(result.stderr.count("bound identity\n"),1)
                    self.assertEqual(result.stderr.count("scalar identity\n"),int(mode == "short"))
                    self.assertNotIn("unguarded value",result.stderr)
                if mode == "invalid":
                    self.assertNotIn("focus witness",result.stderr)
                if mode == "late":
                    self.assertNotIn("focus parent",result.stderr)
                self.assertLessEqual(result.stderr.count("focus parent\n"),2)

    def test_unverified_write_budget(self) -> None:
        name = "FerroBatchEditor"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Browser.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "fixture://catalog/ active=false")
        env = {"HOME": str(self.stage), "PATH": "/usr/bin:/bin", "FIXTURE_READS": "write"}
        subprocess.run([self.binary, "wait", "--app", name, "--text", "Search catalog", "--timeout", "4000"],
                       env=env, capture_output=True, check=True, timeout=5)
        snap = subprocess.run([self.binary, "snapshot", "--app", name], env=env, capture_output=True,
                              text=True, check=True, timeout=5)
        field = reference(json.loads(snap.stdout)["data"]["tree"], "textfield", "Search catalog")
        self.assertTrue(field)
        result = subprocess.run([self.binary, "set-value", field, "--timeout-ms=500", "--stdin"],
                                env=env, capture_output=True, input="fixture-write-only", text=True, timeout=10)
        self.assertNotIn("fixture-write-only", result.stdout + result.stderr)
        self.assertNotEqual(result.returncode, 0)
        error = json.loads(result.stdout)["error"]
        self.assertEqual(error["code"], "ACTION_FAILED")
        self.assertEqual(error["disposition"], {"delivery": "delivered_unverified", "retry": "unsafe"})
        self.assertEqual(result.stderr.count("write attempt\n"), 1)
        reads = result.stderr.count("verification\n")
        self.assertGreater(reads, 0)
        self.assertLessEqual(reads, 3, "Verification continued after the 500 ms budget")

    def test_filtered_search(self) -> None:
        name = "FerroBatchFind"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Outline.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready active=false")
        command = [self.binary, "find", "--app", name, "--role", "checkbox", "--count", "--state", "checked"]
        for mode in ("native", "scalar", "short"):
            result = subprocess.run(command, capture_output=True, check=True, text=True, timeout=5,
                                    env={"HOME": str(self.stage), "PATH": "/usr/bin:/bin", "FIXTURE_READS": mode})
            self.assertEqual(json.loads(result.stdout)["data"], {"count": 0})
            self.assertIn("batch\n", result.stderr)
            self.assertNotIn("unguarded value", result.stderr)

    def test_native(self) -> None:
        self.compare("FerroBatchOutline", "tests/fixtures/Outline.swift", "ready active=false", "Sections")

    def test_webkit(self) -> None:
        self.compare("FerroBatchWeb", "tests/fixtures/Browser.swift", "fixture://catalog/ active=false", "Search catalog")


if __name__ == "__main__":
    unittest.main()
