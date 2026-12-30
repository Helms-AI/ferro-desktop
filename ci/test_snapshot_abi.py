"""Exercise snapshot ownership and persistent reference exchange in a foreign process."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_status import BUILD, ROOT, LIBRARY, PIN, REFERENCE, Fixture, build_fixture, read_event

APP = "FerroSnapshotABI"


def client(stage: Path, header: Path, library: Path) -> Path:
    binary = stage / ("reference" if library == REFERENCE else "candidate")
    subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror","-I",header,
                    ROOT/"tests/fixtures/snapshot_client.c",library,"-Wl,-rpath,"+str(library.parent),
                    "-o",binary], check=True)
    return binary


class SnapshotABI(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(dir=BUILD)
        self.addCleanup(tmp.cleanup)
        self.stage = Path(tmp.name)
        self.env = {"HOME":tmp.name, "PATH":os.defpath}

    def test_arguments(self) -> None:
        for header, library in [(PIN, REFERENCE), (PIN, LIBRARY), (ROOT/"embedded", LIBRARY)]:
            if header == PIN and not (PIN.exists() and REFERENCE.exists()):
                continue
            with self.subTest(header=header.name, library=library.name):
                binary = client(self.stage, header, library)
                subprocess.run([binary,"args"], check=True, env=self.env, timeout=10)

    session: str = "exchange"

    def observe(self, binary: Path, name: str, surface: int, depth: int = 8, minimal: int = 0) -> str:
        result = subprocess.run([binary,self.session,name,str(surface),str(depth),str(minimal),str(minimal)],
                                capture_output=True,text=True,env=self.env,timeout=15,check=True)
        raw, summary = result.stdout.splitlines()
        envelope = json.loads(raw)
        self.assertEqual((envelope["command"],envelope["version"]),("snapshot","2.6"))
        if envelope["ok"]:
            data = envelope["data"]
            self.assertEqual(data["app"],name)
            self.assertTrue(data["complete"])
            for key in ("snapshot_id","ref_count"):
                self.assertEqual(json.loads(summary)["data"][key],data[key])
            self.assertEqual("window" in data, surface not in (2,3))
        else:
            error = envelope["error"]
            if error["code"] == "APP_NOT_FOUND":
                self.assertEqual(result.stderr.strip(),"-3 1 1")
                self.assertIn(name,error["message"])
            elif depth > 50:
                self.assertEqual(error["code"],"INVALID_ARGS")
                self.assertEqual(result.stderr.strip(),"-10 0 0")
            else:
                self.assertEqual(error["code"],"ELEMENT_NOT_FOUND")
                self.assertEqual(result.stderr.strip(),"-2 0 0")
        return raw

    def clients(self) -> list[Path]:
        binaries: list[Path] = []
        if PIN.exists() and REFERENCE.exists():
            binaries.append(client(self.stage, PIN, REFERENCE))
        binaries.append(client(self.stage, ROOT/"embedded", LIBRARY))
        return binaries

    def test_outline(self) -> None:
        self.check_outline(False)

    def test_agent_run(self) -> None:
        self.env.update(AGENT_DESKTOP_HOME=str(self.stage),DO_NOT_TRACK="1")
        self.check_outline(True)

    def check_outline(self, managed: bool) -> None:
        f = Fixture(build_fixture(APP,"tests/fixtures/Outline.swift"))
        self.addCleanup(f.close)
        self.assertEqual(read_event(f),"ready active=false")
        trees: dict[int,str] = {}
        for binary in self.clients():
            with self.subTest(binary=binary.name):
                if managed:
                    launcher = BUILD/"ferro-desktop" if binary.name == "candidate" else REFERENCE.parent/"agent-desktop"
                    self.session = json.loads(subprocess.check_output(
                        [launcher,"session","start"],env=self.env,timeout=10))["data"]["session_id"]
                self.assertIn("APP_NOT_FOUND",self.observe(binary,"FerroMissingFixture",0))
                for s in range(2,7):
                    self.assertIn("ELEMENT_NOT_FOUND",self.observe(binary,APP,s))
                self.assertIn("INVALID_ARGS",self.observe(binary,APP,0,51))
                zero = json.loads(self.observe(binary,APP,0,0))["data"]
                self.assertEqual(zero["tree"]["children_count"],3)
                self.assertEqual(zero["ref_count"],0)
                for minimal in (0,1):
                    data = json.loads(self.observe(binary,APP,0,50,minimal))["data"]
                    self.assertEqual("Reading progress" in str(data["tree"]),not minimal)
                    self.assertEqual(data["ref_count"],1)
                    normalized = json.dumps(data,sort_keys=True).replace(data["snapshot_id"],"ID")
                    if binary.name == "reference":
                        trees[minimal] = normalized
                    elif trees:
                        self.assertEqual(normalized,trees[minimal])
                    ref = "@"+data["snapshot_id"]+":e1"
                    self.assertIn(ref,str(data["tree"]))
                    cli = BUILD/"ferro-desktop" if binary.name == "candidate" else REFERENCE.parent/"agent-desktop"
                    args = [cli,"--session",self.session,"get",ref,"--property","role"]
                    reply = subprocess.check_output(args,env=self.env,timeout=15)
                    self.assertEqual(json.loads(reply)["data"]["value"],"button")
                    if binary.name == "candidate":
                        wrong = subprocess.run([cli,"get",ref,"--property","role"],env=self.env,
                                               capture_output=True,timeout=10)
                        self.assertEqual(json.loads(wrong.stdout)["error"]["code"],"SNAPSHOT_NOT_FOUND")

    def test_surfaces(self) -> None:
        f = Fixture(build_fixture(APP,"tests/fixtures/Surfaces.swift"),"--bar")
        self.addCleanup(f.close)
        self.assertEqual(read_event(f),"active=false")
        pinned: dict[int,str] = {}
        for binary in self.clients():
            for surface, role, label, count in [(0,"dialog","Review • café",1),(1,"dialog","Review • café",1),
                    (2,"menu","File",0),(3,"menu","",1),(4,"sheet","Save",0),(5,"popover","Preview",0),
                    (6,"dialog","Review • café",1)]:
                with self.subTest(binary=binary.name,surface=surface):
                    data = json.loads(self.observe(binary,APP,surface))["data"]
                    self.assertEqual((data["tree"]["role"],data["tree"].get("name",""),data["ref_count"]),
                                     (role,label,count))
                    normalized = json.dumps(data,sort_keys=True).replace(data["snapshot_id"],"ID")
                    if binary.name == "reference":
                        pinned[surface] = normalized
                    elif pinned:
                        self.assertEqual(normalized,pinned[surface])


if __name__ == "__main__":
    unittest.main()
