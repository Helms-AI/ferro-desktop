"""Use a real C host and compare action responses with the pinned library."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
import uuid
from test_status import BUILD, ROOT, LIBRARY, PIN, REFERENCE, Fixture, build_fixture, read_event
from test_browser import reference
from test_scroll import ready_scroll, scroll_ref, area_snapshot, offsets
from test_disclosure import Node, disclosure


def client(stage: Path, header: Path, library: Path) -> Path:
    binary = stage / ("reference" if library == REFERENCE else "candidate")
    subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror","-I",header,
                    ROOT/"tests/fixtures/action_client.c",library,"-Wl,-rpath,"+str(library.parent),
                    "-o",binary], check=True)
    return binary


class ActionABI(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(dir=BUILD)
        self.addCleanup(tmp.cleanup)
        self.stage = Path(tmp.name)
        self.env = {"HOME":tmp.name, "PATH":os.defpath}
        self.session = uuid.uuid4().hex

    def test_arguments(self) -> None:
        for header, library in [(PIN, REFERENCE), (PIN, LIBRARY), (ROOT/"embedded", LIBRARY)]:
            if header == PIN and not (PIN.exists() and REFERENCE.exists()):
                continue
            with self.subTest(header=header.name, library=library.name):
                binary = client(self.stage, header, library)
                raw = subprocess.check_output([binary,self.session],env=self.env,text=True,timeout=10)
                rows = [json.loads(line) for line in raw.splitlines()]
                self.assertEqual(rows[0]["command"],"execute_by_ref")
                self.assertEqual(rows[0]["error"]["code"],"SNAPSHOT_NOT_FOUND")

    def test_form(self) -> None:
        self.check_form(False)

    def test_agent_run(self) -> None:
        self.env.update(AGENT_DESKTOP_HOME=str(self.stage),DO_NOT_TRACK="1")
        self.check_form(True)

    def check_form(self, managed: bool) -> None:
        app = "FerroActionForm"
        bundle = build_fixture(app,"tests/fixtures/Browser.swift")
        for header, library in [(PIN, REFERENCE), (ROOT/"embedded", LIBRARY)]:
            if not library.exists() or not header.exists():
                continue
            with self.subTest(library=library.name):
                binary = client(self.stage,header,library)
                fixture = Fixture(bundle)
                try:
                    self.assertEqual(read_event(fixture),"fixture://catalog/ active=false")
                    cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                    if managed:
                        self.session = json.loads(subprocess.check_output(
                            [cli,"session","start"],env=self.env,timeout=10))["data"]["session_id"]
                    prefix = [str(cli),"--session",self.session]
                    for _ in range(35):
                        snap = subprocess.check_output([*prefix,"snapshot","--app",app],env=self.env,timeout=10)
                        tree: Node = json.loads(snap)["data"]["tree"]
                        field = reference(tree,"textfield","Search catalog")
                        if field:
                            break
                        time.sleep(0.05)
                    submit = reference(tree,"button","Search")
                    self.assertTrue(field and submit)
                    for kind, value in [(5,""), (4,"café"), (18,""), (4,"Ferro"), (0,"")]:
                        ref = submit if kind==0 else field
                        raw = subprocess.check_output([binary,self.session,ref,str(kind),"default",value],
                                                      env=self.env,text=True,timeout=10)
                        self.assertTrue(json.loads(raw)["ok"],raw[:200])
                        if library==LIBRARY:
                            self.assertNotIn("fixture-only-sentinel",raw)
                            if value:
                                self.assertNotIn(value,raw)
                        if kind in (4,18):
                            observed = subprocess.check_output([*prefix,"get",field,"--property","value"],
                                                               env=self.env,timeout=10)
                            self.assertEqual(json.loads(observed)["data"]["value"],value)
                    self.assertEqual(read_event(fixture),"fixture://catalog/results?q=Ferro active=false")
                finally:
                    fixture.close()

    def test_directional_scroll(self) -> None:
        app="FerroDirectionABI"
        bundle=build_fixture(app,"tests/fixtures/Scroll.swift")
        for header,library in [(PIN,REFERENCE),(ROOT/"embedded",LIBRARY)]:
            if library==REFERENCE and not (PIN.exists() and REFERENCE.exists()):
                continue
            with self.subTest(library=library.name):
                binary = client(self.stage,header,library)
                cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                fixture=Fixture(bundle,"--offsets")
                try:
                    self.assertEqual(read_event(fixture),"Origin active=false")
                    token,_ = area_snapshot(cli,app,self.session,self.env)
                    for direction,position in [(1,(0,.4)),(3,(.4,.4)),(0,(.4,0)),(2,(0,0))]:
                        raw=subprocess.check_output([binary,self.session,token,"12","3000",str(direction),"4"],
                                                    env=self.env,text=True,timeout=10)
                        reply=json.loads(raw)
                        self.assertTrue(reply["ok"],reply)
                        self.assertEqual(reply["command"],"execute_by_ref")
                        self.assertEqual(reply["data"]["action"],"scroll")
                        self.assertEqual(reply["data"]["disposition"]["delivery"],"delivered_verified")
                        self.assertEqual(offsets(fixture),position)
                finally:
                    fixture.close()

    def test_scroll(self) -> None:
        app = "FerroScrollABI"
        bundle = build_fixture(app,"tests/fixtures/Browser.swift")
        for header,library in [(PIN,REFERENCE),(ROOT/"embedded",LIBRARY)]:
            if not library.exists() or not header.exists():
                continue
            with self.subTest(library=library.name):
                binary = client(self.stage,header,library)
                cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                fixture = Fixture(bundle,"--scroll")
                try:
                    ready_scroll(fixture)
                    for name,expected in (("Last record","last"),("First record","first")):
                        token = scroll_ref(cli,app,self.session,name,self.env)
                        raw = subprocess.run([binary,self.session,token,"13","3000"],env=self.env,
                                             text=True,capture_output=True,timeout=9)
                        self.assertEqual(raw.returncode,0,raw.stderr[:200])
                        reply = json.loads(raw.stdout)
                        self.assertTrue(reply["ok"],reply)
                        self.assertEqual(reply["command"],"execute_by_ref")
                        self.assertEqual(reply["data"]["action"],"scroll-to")
                        self.assertEqual(reply["data"]["disposition"]["delivery"],"delivered_verified")
                        self.assertEqual(read_event(fixture),expected+" active=false")
                finally:
                    fixture.close()

    def test_webkit(self) -> None:
        app = "FerroActionBrowser"
        fixture = Fixture(build_fixture(app,"tests/fixtures/Browser.swift"),"--disclosures")
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"fixture://catalog/disclosures active=false")
        for header, library in [(PIN, REFERENCE), (ROOT/"embedded", LIBRARY)]:
            if not library.exists() or not header.exists():
                continue
            with self.subTest(library=library.name):
                binary = client(self.stage,header,library)
                cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                for kind in (6,7,0):
                    for _ in range(35):
                        snap = subprocess.check_output([cli,"--session",self.session,"snapshot","--app",app],
                                                       env=self.env,timeout=10)
                        tree: Node = json.loads(snap)["data"]["tree"]
                        if disclosure(tree):
                            break
                        time.sleep(0.05)
                    self.assertEqual(bool(reference(tree,"link","Shipping guide")),kind==7)
                    if kind:
                        ref = disclosure(tree)["ref_id"]
                        wrong = subprocess.run([binary,uuid.uuid4().hex,ref,str(kind),"0"],env=self.env,
                                               capture_output=True,text=True,check=True,timeout=10)
                        self.assertEqual(wrong.stderr.strip(),"-13 1 1")
                        response = subprocess.check_output([binary,self.session,ref,str(kind),"2000"],env=self.env,timeout=10)
                        data = json.loads(response)["data"]
                        self.assertEqual(data["action"],"expand" if kind==6 else "collapse")
                        self.assertEqual(data["disposition"]["delivery"],"delivered_verified")
                        self.assertTrue(data["steps"][0]["verified"])
                        self.assertGreaterEqual(data["details"]["auto_wait"]["read_only_preflight_attempts"],1)

    def test_live(self) -> None:
        app = "FerroActionABI"
        fixture = Fixture(build_fixture(app,"tests/fixtures/Choices.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture),"ready")
        for header, library in [(PIN, REFERENCE), (ROOT/"embedded", LIBRARY)]:
            if not library.exists() or not header.exists():
                continue
            with self.subTest(library=library.name):
                binary = client(self.stage,header,library)
                cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                snap = subprocess.check_output([cli,"--session",self.session,"snapshot","--app",app],
                                               env=self.env,timeout=10)
                tree = json.loads(snap)["data"]["tree"]
                for name, kind, timeout in [("Subscribe",10,"default"),("Subscribe",10,"-1"),
                                            ("Subscribe",11,"0"),("Disabled",10,"0"),
                                            ("Disabled",10,"120"),("Revert",10,"default")]:
                    ref = reference(tree,"checkbox",name)
                    self.assertTrue(ref)
                    run = subprocess.run([binary,self.session,ref,str(kind),timeout],env=self.env,
                                         capture_output=True,text=True,check=True,timeout=10)
                    row = json.loads(run.stdout)
                    self.assertEqual(row["command"],"execute_by_ref")
                    if name=="Subscribe":
                        data = row["data"]
                        stats = data["details"]["auto_wait"]
                        self.assertEqual(stats["lease_contention_count"],0)
                        self.assertGreaterEqual(stats["lease_hold_ms"],0)
                        for key in ("read_only_resolve_attempts","read_only_preflight_attempts"):
                            self.assertEqual(stats[key]==0,timeout=="0")
                        self.assertEqual(data["action"],"check" if kind==10 else "uncheck")
                        self.assertEqual(data["post_state"]["value"],"1" if kind==10 else "0")
                        self.assertEqual(data["steps"][0]["label"],"AlreadyInState" if timeout=="-1" else "AXPress")
                        self.assertEqual(data["disposition"]["delivery"],"not_delivered" if timeout=="-1" else "delivered_verified")
                    else:
                        self.assertEqual(row["error"]["code"],"TIMEOUT" if timeout=="120" else "ACTION_FAILED")
                        self.assertEqual(run.stderr.strip(),"-4 3 2" if name=="Revert" else "-9 1 1" if timeout=="120" else "-4 1 1")
                        if name=="Revert":
                            self.assertFalse(row["error"]["details"]["postcondition_satisfied"])
                    if name=="Revert" or name=="Subscribe" and timeout!="-1":
                        event = name + (" 1" if name=="Subscribe" and kind==10 else " 0")
                        self.assertEqual(read_event(fixture),event+" active=false")

if __name__ == "__main__":
    unittest.main()
