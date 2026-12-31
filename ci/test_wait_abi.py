"""Use a real C host and compare wait responses with the pinned library."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid
from test_status import BUILD, ROOT, LIBRARY, PIN, REFERENCE, Fixture, build_fixture, read_event
from test_browser import reference


def client(stage: Path, header: Path, library: Path) -> Path:
    binary = stage / ("reference" if library == REFERENCE else "candidate")
    subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror","-I",header,
                    ROOT/"tests/fixtures/wait_client.c",library,"-Wl,-rpath,"+str(library.parent),
                    "-o",binary], check=True)
    return binary


class WaitABI(unittest.TestCase):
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
                self.assertEqual([row["error"]["code"] for row in rows[:2]],["INVALID_ARGS"]*2)
                self.assertEqual([row["data"]["waited_ms"] for row in rows[2:]],[0,400])

    def test_live(self) -> None:
        self.check_live(False)

    def test_agent_run(self) -> None:
        self.env.update(AGENT_DESKTOP_HOME=str(self.stage),DO_NOT_TRACK="1")
        self.check_live(True)

    def check_live(self, managed: bool) -> None:
        for bar in (False,True):
            app = "FerroWaitBar" if bar else "FerroWaitABI"
            source = "Surfaces" if bar else "Outline"
            fixture = Fixture(build_fixture(app,f"tests/fixtures/{source}.swift"),*(["--bar"] if bar else []))
            self.addCleanup(fixture.close)
            self.assertIn("active=false",read_event(fixture))
            expected: list[str] = []
            for header, library in [(PIN, REFERENCE), (ROOT/"embedded", LIBRARY)]:
                if not library.exists() or not header.exists():
                    continue
                with self.subTest(bar=bar,library=library.name):
                    binary = client(self.stage,header,library)
                    cli = REFERENCE.parent/"agent-desktop" if library==REFERENCE else BUILD/"ferro-desktop"
                    if managed:
                        self.session = json.loads(subprocess.check_output(
                            [cli,"session","start"],env=self.env,timeout=10))["data"]["session_id"]
                    args = [str(binary),self.session,app]
                    if not bar:
                        snap = subprocess.check_output([cli,"--session",self.session,"snapshot","--app",app],
                                                       env=self.env,timeout=10)
                        ref = reference(json.loads(snap)["data"]["tree"],"button","Open manual")
                        self.assertTrue(ref)
                        args.append(ref)
                    raw = subprocess.check_output(args,env=self.env,text=True,timeout=20)
                    self.assertNotIn("never-print-me",raw)
                    rows = [json.loads(line) for line in raw.splitlines()]
                    self.assertTrue(all(row["command"]=="wait" for row in rows))
                    if bar:
                        self.assertTrue(rows[0]["data"]["found"])
                        continue
                    self.assertEqual(rows[0]["data"]["window"]["pid"],fixture.pid)
                    self.assertTrue(rows[1]["data"]["found"])
                    self.assertEqual(rows[2]["data"]["count"],1)
                    self.assertEqual(rows[2]["data"]["role"],"button")
                    self.assertEqual(rows[-1]["error"]["details"]["predicate"],"value")
                    evidence: list[str] = []
                    for row in rows[3:7]:
                        self.assertEqual(row["data"]["ref"],ref)
                        evidence.append(json.dumps(row["data"]["observed"],sort_keys=True))
                    if library == REFERENCE:
                        expected = evidence
                    elif expected:
                        self.assertEqual(evidence,expected)
                    else:
                        self.assertEqual(len(evidence),4)
                    get = subprocess.check_output([cli,"--session",self.session,"get",rows[2]["data"]["ref"],
                                                  "--property","role"],env=self.env,timeout=10)
                    self.assertEqual(json.loads(get)["data"]["value"],"button")


if __name__ == "__main__":
    unittest.main()
