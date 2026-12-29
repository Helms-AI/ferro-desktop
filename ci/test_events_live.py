"""Compare structured lifecycle changes on the same inactive fixture instance."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
sys.path.insert(0,str(ROOT/"tests"))
from fixture_app import Fixture, build_fixture
from test_browser import read_event
from test_interop import BINARY

PIN = BUILD/"agent-pin/target/debug/agent-desktop"


class EventComparison(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir=BUILD)
        self.addCleanup(temp.cleanup)
        self.env = {"HOME":temp.name,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
        self.app = "FerroLiveEvents"

    @staticmethod
    def cleanup(p: subprocess.Popen[str]) -> None:
        if p.poll() is None:
            p.terminate()
        p.communicate(timeout=5)

    def watch(self, event: str, *args: str) -> list[subprocess.Popen[str]]:
        clients: list[subprocess.Popen[str]] = []
        for binary in (PIN,BINARY):
            proc = subprocess.Popen([binary,"wait","--event",event,"--app",self.app,"--timeout","7000",*args],
                                     env=self.env,text=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            self.addCleanup(self.cleanup,proc)
            clients.append(proc)
        time.sleep(0.85)
        for proc in clients:
            self.assertIsNone(proc.poll())
        return clients

    def compare(self, clients: list[subprocess.Popen[str]], pid: int, kind: str) -> None:
        changes: list[str] = []
        for client in clients:
            raw = client.communicate(timeout=9)[0]
            reply = json.loads(raw)
            self.assertTrue(reply["ok"],(Path(client.args[0]).name,reply))
            data = reply["data"]
            self.assertTrue(data["found"])
            self.assertEqual(data["event"]["pid"],pid)
            self.assertEqual(data["event"]["kind"],kind)
            changes.append(json.dumps(data["event"],sort_keys=True))
        self.assertEqual(changes[0],changes[1])

    def test_renaming_does_not_close(self) -> None:
        f = Fixture(build_fixture(self.app,"tests/fixtures/Outline.swift"),"--event-window","--rename-window")
        self.addCleanup(f.close)
        self.assertEqual(read_event(f),"ready active=false")
        Path(f.directory.name,"show").touch()
        self.assertEqual(read_event(f),"shown active=false")
        filtered = self.watch("window-closed","--window","New • café")
        unfiltered = self.watch("window-closed")
        opened = self.watch("window-opened","--window","Renamed")
        Path(f.directory.name,"rename").touch()
        self.assertEqual(read_event(f),"renamed")
        time.sleep(.55)
        for proc in opened+filtered+unfiltered:
            self.assertIsNone(proc.poll(),Path(proc.args[0]).name)
        Path(f.directory.name,"hide").touch()
        self.assertEqual(read_event(f),"hidden active=false")
        self.compare(filtered,f.pid,"window_closed")
        self.compare(unfiltered,f.pid,"window_closed")

    def test_window_seen_after_start(self) -> None:
        f = Fixture(build_fixture(self.app,"tests/fixtures/Outline.swift"),"--event-window")
        self.addCleanup(f.close)
        self.assertEqual(read_event(f),"ready active=false")
        end = self.watch("window-closed","--window","New • café")
        start = self.watch("window-opened","--window","New • café")
        Path(f.directory.name,"show").touch()
        self.assertEqual(read_event(f),"shown active=false")
        self.compare(start,f.pid,"window_opened")
        time.sleep(0.45)
        Path(f.directory.name,"hide").touch()
        self.assertEqual(read_event(f),"hidden active=false")
        self.compare(end,f.pid,"window_closed")

    def test_application(self) -> None:
        bundle = build_fixture(self.app,"tests/fixtures/Outline.swift")
        start = self.watch("app-launched")
        f = Fixture(bundle)
        try:
            self.assertEqual(read_event(f),"ready active=false")
            self.compare(start,f.pid,"app_launched")
            end = self.watch("app-terminated")
        finally:
            f.close()
        self.compare(end,f.pid,"app_terminated")

    def test_menu_transition(self) -> None:
        f = Fixture(build_fixture(self.app,"tests/fixtures/Surfaces.swift"),"--bar","--close-bar")
        self.addCleanup(f.close)
        self.assertEqual(read_event(f),"active=false")
        start = self.watch("surface-appeared")
        end = self.watch("surface-dismissed")
        Path(f.directory.name,"close").touch()
        self.assertEqual(read_event(f),"closed active=false")
        self.compare(end,f.pid,"surface_dismissed")
        self.compare(start,f.pid,"surface_appeared")


if __name__ == "__main__":
    unittest.main()
