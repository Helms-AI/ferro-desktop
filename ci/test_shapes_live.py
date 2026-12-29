"""Compare AppKit snapshots and exercise compact mode without native geometry."""
import json
from typing import NamedTuple, TypedDict
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_surface_inventory import BUILD, ROOT, Fixture, build_fixture, read_event

APP = "FerroShapeComparison"
DRIVER = BUILD / "ferro-desktop"
PIN = BUILD / "agent-pin/target/debug/agent-desktop"


def snapshot(binary: Path, home: Path, *flags: str) -> str:
    reply = subprocess.run([binary, "snapshot", "--app", APP, *flags], capture_output=True,
                           env={"HOME":str(home), "PATH":"/usr/bin:/bin"}, timeout=10, check=True)
    return str(json.dumps(json.loads(reply.stdout)["data"]["tree"], sort_keys=True))


class Node(TypedDict, total=False):
    role: str
    name: str
    children_count: int
    children: list["Node"]
    ref_id: str


class Shape(NamedTuple):
    role: str
    name: str
    hidden: int
    anchor: bool
    children: list["Shape"]


def shape(node: Node, skeleton: bool) -> Shape:
    return Shape(node["role"], node.get("name", ""), node.get("children_count", 0),
                 skeleton and bool(node.get("ref_id")), [shape(c, skeleton) for c in node.get("children", [])])


class Shapes(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture(APP, "tests/fixtures/Outline.swift")

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(dir=BUILD)
        self.addCleanup(self.temp.cleanup)
        self.stage = Path(self.temp.name)
        fixture = Fixture(self.bundle)
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready active=false")

    def test_pinned_shapes(self) -> None:
        for flags in [("-i",), ("--interactive-only", "--compact"), ("--max-depth", "1"),
                      ("--skeleton",), ("--skeleton", "-i", "--compact"), ("--skeleton", "--max-depth", "1")]:
            with self.subTest(flags=flags):
                expected = shape(json.loads(snapshot(PIN, self.stage, *flags)), "--skeleton" in flags)
                actual = shape(json.loads(snapshot(DRIVER, self.stage, *flags)), "--skeleton" in flags)
                self.assertEqual(actual, expected)

    def test_compact_without_bounds(self) -> None:
        module = self.stage/"probe.ll"
        subprocess.run([BUILD/"release/ferro","build","--plugger","plugger.lock","src","--emit-llvm",
                        module,"-o",self.stage/"unused"],cwd=ROOT,check=True)
        code = module.read_text()
        self.assertIn("@AXUIElementCopyAttributeValue(", code)
        module.write_text(code.replace("@AXUIElementCopyAttributeValue(","@fixtureShapeRead("))
        flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
        binary = self.stage/"probe"
        subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-O2",module,
                        ROOT/"tests/fixtures/shape_geometry.c",*flags,"-o",binary],cwd=ROOT,check=True)
        normal = json.loads(snapshot(binary, self.stage))["children"][0]
        self.assertNotIn("name", normal)
        compact = json.loads(snapshot(binary, self.stage, "--compact", "-i"))["children"][0]
        self.assertEqual(compact["name"], "Sections")
        ref = compact["children"][0]["children"][0]["children"][0]["ref_id"]
        result = subprocess.check_output([binary, "get", ref, "--property", "role"],
                                         env={"HOME":str(self.stage),"PATH":"/usr/bin:/bin"},timeout=10)
        self.assertEqual(json.loads(result)["data"]["value"], "button")


if __name__ == "__main__":
    unittest.main()
