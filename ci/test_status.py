"""Compare host permission probes, status and diagnostics across both ABIs."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
PIN = ROOT / "deps/agent-desktop/crates/ffi/include"
LIBRARY = BUILD / "libferro_desktop.dylib"
REFERENCE = BUILD / "agent-pin/target/debug/libagent_desktop_ffi.dylib"


sys.path.insert(0,str(ROOT/"tests"))
from fixture_app import Fixture, build_fixture
from test_browser import read_event


def compile_probe(binary: Path, header: Path, library: Path) -> None:
    subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror","-I",header,
        ROOT/"tests/fixtures/status.c",library,"-Wl,-rpath,"+str(library.parent),
        "-o",binary],check=True)


class HostStatus(unittest.TestCase):
    def test_snapshot(self) -> None:
        name = "FerroStatusFixture"
        fixture = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready")
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            env = {"HOME":tmp,"PATH":os.defpath}
            for library, header in [(REFERENCE,PIN),(LIBRARY,ROOT/"embedded")]:
                if not library.exists() or not header.exists():
                    continue
                with self.subTest(library=library.name):
                    cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                    session = uuid.uuid4().hex
                    binary = Path(tmp,"client")
                    compile_probe(binary,header,library)
                    window = json.loads(subprocess.check_output([cli,"list-windows","--app",name],env=env))["data"][0]
                    snap = json.loads(subprocess.check_output([cli,"--session",session,"snapshot","--app",name,
                        "--window-id",window["id"]],env=env,timeout=15))["data"]
                    lines = subprocess.check_output([binary,session],env=env,text=True,timeout=12).splitlines()
                    for index in (5,7):
                        data = json.loads(lines[index])["data"]
                        self.assertEqual(data["snapshot_id"],snap["snapshot_id"])
                        self.assertEqual(data["ref_count"],snap["ref_count"])
                        self.assertGreater(data["ref_count"],0)

    def test_client(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            session = uuid.uuid4().hex
            env = {"HOME":tmp,"PATH":os.defpath}
            for library, header in [(REFERENCE,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")]:
                if not header.exists() or (library == REFERENCE and not REFERENCE.exists()):
                    continue
                with self.subTest(library=library.name,header=header.name):
                    binary = Path(tmp,"client")
                    compile_probe(binary,header,library)
                    lines = subprocess.check_output([binary,session],env=env,text=True,timeout=12).splitlines()
                    self.assertEqual(len(lines),9)
                    self.assertEqual(lines[:3],["0 0 0","-10 0 0","-10 0 0"])
                    self.assertEqual(lines[4::2],["0 0 0","-10 0 0","-10 0 0"])
                    cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                    status = json.loads(subprocess.check_output([cli,"--session",session,"status"],text=True,env=env))
                    self.assertEqual(json.loads(lines[5]),status)
                    self.assertEqual(json.loads(lines[7]),status)
                    self.assertEqual(status["data"]["session_id"],session)
                    access = status["data"]["permissions"]["accessibility"]["state"]
                    self.assertEqual(int(lines[3]),0 if access=="granted" else -1)


if __name__ == "__main__":
    unittest.main()
