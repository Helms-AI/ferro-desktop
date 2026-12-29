"""Run independent CLI and C probes against the same fixture instance."""
from pathlib import Path
import json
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
from test_surfaces import APP, expected
from fixture_app import Fixture, build_fixture
from test_browser import read_event


class SurfaceInventory(unittest.TestCase):
    def check_clients(self, pid: int, bar: bool) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            for library, header in [(REFERENCE,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")]:
                if not header.exists() or (library==REFERENCE and not REFERENCE.exists()):
                    continue
                with self.subTest(library=library.name,header=header.name,bar=bar):
                    binary = Path(tmp,"client")
                    subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror","-I",header,
                        ROOT/"tests/fixtures/surfaces.c",library,"-Wl,-rpath,"+str(library.parent),
                        "-o",binary],check=True)
                    lines = subprocess.check_output([binary,*([str(pid)] if pid else [])],text=True,timeout=12).splitlines()
                    if pid:
                        cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                        envelope = json.loads(subprocess.check_output([cli,"list-surfaces","--app",APP],timeout=12))
                        self.assertEqual(json.dumps(envelope,sort_keys=True),expected(pid,bar))
                        self.assertEqual(lines,["\t".join([r["id"],r["type"],r["title"],str(r.get("item_count",-1))])
                                                for r in envelope["data"]["surfaces"]])

    def test_arguments(self) -> None:
        self.check_clients(0,False)

    def test_live(self) -> None:
        app = build_fixture(APP,"tests/fixtures/Surfaces.swift")
        for bar in (False,True):
            fixture = Fixture(app,*(['--bar'] if bar else []))
            try:
                self.assertEqual(read_event(fixture),"active=false")
                self.check_clients(fixture.pid,bar)
            finally:
                fixture.close()


if __name__ == "__main__":
    unittest.main()
