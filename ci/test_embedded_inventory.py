"""Exercise both app and window API families with independent C callers."""
import json
import os
import selectors
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
PIN = ROOT / "deps/agent-desktop/crates/ffi/include"
LIBRARY = BUILD / "libferro_desktop.dylib"
REFERENCE = BUILD / "agent-pin/target/debug/libagent_desktop_ffi.dylib"
sys.path.insert(0, str(ROOT / "tests"))
from fixture_app import Fixture, build_fixture
from test_browser import read_event


def compile_client(header: Path, library: Path, target: Path, source: str = "inventory.c") -> None:
    subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", header,
                    ROOT / "tests/fixtures" / source, library, "-Wl,-rpath," + str(library.parent),
                    "-o", target], check=True)


class EmbeddedInventory(unittest.TestCase):
    def test_notification_contract(self) -> None:
        for library,header in [(REFERENCE,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")]:
            with self.subTest(library=library.name,header=header.name), tempfile.TemporaryDirectory(dir=BUILD) as tmp:
                client = Path(tmp,"notification")
                compile_client(header,library,client,"notification_contract.c")
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                subprocess.run([client],check=True,cwd=tmp,env=env,timeout=12)

    def test_pointer_contract(self) -> None:
        for library,header in [(REFERENCE,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")]:
            with self.subTest(library=library.name,header=header.name), tempfile.TemporaryDirectory(dir=BUILD) as tmp:
                client = Path(tmp,"pointer")
                compile_client(header,library,client,"pointer_contract.c")
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                subprocess.run([client],check=True,cwd=tmp,env=env,timeout=12)

    def test_log_callback(self) -> None:
        for library,header in [(REFERENCE,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")]:
            with self.subTest(library=library.name,header=header.name), tempfile.TemporaryDirectory(dir=BUILD) as tmp:
                client = Path(tmp,"callback")
                compile_client(header,library,client,"log_callback.c")
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                args = [str(client)] if library==REFERENCE else [str(client),"nested"]
                result = subprocess.check_output(args,env=env,cwd=tmp,text=True,timeout=12)
                self.assertEqual(json.loads(result),{"compact":False,"interactive_only":True,
                                                     "max_depth":3,"message":"tree: snapshot"})

    def test_native_controls(self) -> None:
        cases = (
            ("Windows", "field", ()),
            ("Choices", "checkbox", ("Subscribe 1", "Subscribe 0", "Subscribe 1")),
            ("Choices", "revert", ("Revert 0",)),
            ("Disclosure", "disclosure", ("Details 1", "Details 0")),
        )
        for library, header in [(REFERENCE, PIN), (LIBRARY, PIN), (LIBRARY, ROOT / "embedded")]:
            with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
                client = Path(tmp, "controls")
                compile_client(header, library, client, "native_controls.c")
                for source, mode, events in cases:
                    name = "FerroNative" + source
                    with self.subTest(library=library.name, header=header.name, mode=mode):
                        bundle = build_fixture(name, f"tests/fixtures/{source}.swift")
                        fixture = Fixture(bundle, "--textfield")
                        try:
                            self.assertEqual(read_event(fixture), "ready")
                            subprocess.run([client, name, mode, str(fixture.pid)], check=True, cwd=tmp,
                                           env={"HOME":tmp, "PATH":os.defpath, "AGENT_DESKTOP_HOME":tmp,
                                                "DO_NOT_TRACK":"1"}, timeout=18)
                            with selectors.DefaultSelector() as selector:
                                selector.register(fixture.stdout, selectors.EVENT_READ)
                                observed = bytearray()
                                while selector.select(0.12):
                                    observed.extend(os.read(fixture.stdout.fileno(), 4096))
                                self.assertEqual([line.split(" active=")[0] for line in observed.decode().splitlines()],
                                                 list(events))
                        finally:
                            fixture.close()

    def test_native_actions(self) -> None:
        for library, header in [(REFERENCE, PIN), (LIBRARY, PIN), (LIBRARY, ROOT / "embedded")]:
            with self.subTest(library=library.name, header=header.name), tempfile.TemporaryDirectory(dir=BUILD) as tmp:
                client = Path(tmp, "actions")
                compile_client(header, library, client, "native_action.c")
                fixture = Fixture(build_fixture("FerroNativeAction", "tests/fixtures/Windows.swift"), "--textfield")
                try:
                    self.assertEqual(read_event(fixture), "ready")
                    args = [str(client), str(fixture.pid)]
                    if library == LIBRARY:
                        args.append("mutate-count")
                    subprocess.run(args, check=True, timeout=18, cwd=tmp,
                                   env={"HOME":tmp, "PATH":os.defpath, "AGENT_DESKTOP_HOME":tmp, "DO_NOT_TRACK":"1"})
                    self.assertRegex(read_event(fixture), r"^1 Select (One|Two) active=")
                finally:
                    fixture.close()

    def test_unreadable_clear(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            client = Path(tmp, "clear")
            compile_client(ROOT / "embedded", LIBRARY, client, "native_action.c")
            fixture = Fixture(build_fixture("FerroNativeAction", "tests/fixtures/Windows.swift"),
                              "--textfield", "--unreadable")
            self.addCleanup(fixture.close)
            self.assertEqual(read_event(fixture), "ready")
            subprocess.run([client, str(fixture.pid), "unreadable"], check=True, timeout=18, cwd=tmp)

    def test_arguments(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            for header in (PIN, ROOT / "embedded"):
                if not header.exists():
                    continue
                with self.subTest(header=header.name):
                    client = Path(tmp, "arguments")
                    compile_client(header, LIBRARY, client)
                    subprocess.run([client], check=True, timeout=10)

    def test_repeated_lists(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            client = Path(tmp, "heap")
            subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", ROOT / "embedded",
                            ROOT / "tests/fixtures/inventory_heap.c", LIBRARY, "-Wl,-rpath," + str(BUILD),
                            "-o", client], check=True)
            subprocess.run([client], check=True, timeout=30)

    def test_live(self) -> None:
        name = "FerroInventoryFixture"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Windows.swift"), "--textfield")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        items = json.loads(subprocess.check_output([BUILD / "ferro-desktop", "list-windows","--app",name]))["data"]
        expected = sorted("\t".join([item["id"],item["title"],item["process_instance"],
                           *(str(int(item["bounds"][key])) for key in ("x","y","width","height")),
                           str(int(item["is_focused"]))]) for item in items)
        self.assertEqual(len(expected),2)
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            baseline: list[str] | None = None
            for library, header in [(REFERENCE, PIN), (LIBRARY, PIN), (LIBRARY, ROOT / "embedded")]:
                if not header.exists() or (library == REFERENCE and not REFERENCE.exists()):
                    continue
                with self.subTest(library=library.name, header=header.name):
                    client = Path(tmp, "inventory")
                    compile_client(header,library,client)
                    args = [str(client), str(fixture.pid)]
                    if library == LIBRARY:
                        args.append("capture")
                    result = subprocess.check_output(args, text=True, timeout=20)
                    rows = sorted(result.splitlines())
                    nodes = [row for row in rows if row.startswith("node\t")]
                    self.assertEqual([row for row in rows if not row.startswith("node\t")],expected)
                    self.assertTrue(nodes)
                    if baseline is None:
                        baseline = nodes
                    else:
                        self.maxDiff = None
                        self.assertEqual(nodes,baseline)


if __name__ == "__main__":
    unittest.main()
