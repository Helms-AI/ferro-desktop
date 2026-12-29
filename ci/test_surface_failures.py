"""Exercise native surface re-acquisition and failure paths on a background fixture."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_library import link_exports
from test_surface_inventory import APP, BUILD, ROOT, Fixture, build_fixture, read_event, expected


class Interrupted(unittest.TestCase):
    def test_recovery(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            stage = Path(tmp)
            module = stage/"probe.ll"
            subprocess.run([BUILD/"release/ferro","build","--plugger","plugger.lock","src","--emit-llvm",
                            module,"-o",stage/"unused"],cwd=ROOT,check=True)
            code = module.read_text()
            self.assertTrue("@AXUIElementCopyAttributeValue(" in code)
            module.write_text(code.replace("@AXUIElementCopyAttributeValue(","@fixtureSurfaceRead("))
            flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            binary = stage/"probe"
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-O2",module,
                ROOT/"tests/fixtures/surface_failure.c",*flags,"-o",binary],cwd=ROOT,check=True)
            library = stage/"interrupted.dylib"
            module.write_text(link_exports(module.read_text()))
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-O2","-dynamiclib",module,
                ROOT/"tests/fixtures/surface_failure.c",*flags,"-o",library],cwd=ROOT,check=True)
            client = stage/"client"
            subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror","-I",ROOT/"embedded",
                ROOT/"tests/fixtures/surface_error_client.c",library,"-o",client],check=True)
            fixture = Fixture(build_fixture(APP,"tests/fixtures/Surfaces.swift"),"--bar")
            self.addCleanup(fixture.close)
            self.assertEqual(read_event(fixture),"active=false")
            for mode, code_name, attempts in (("once","",2),("busy","",2),("invalid","APP_UNRESPONSIVE",2),
                                               ("disabled","PERM_DENIED",1)):
                with self.subTest(mode=mode):
                    run = subprocess.run([binary,"list-surfaces","--app",APP],text=True,timeout=10,
                        capture_output=True,env={**os.environ,"FIXTURE_FAILURE":mode})
                    self.assertEqual(run.stderr.count("attempt "),attempts)
                    envelope = json.loads(run.stdout)
                    embedded = subprocess.run([client,str(fixture.pid)],text=True,timeout=10,
                        capture_output=True,env={**os.environ,"FIXTURE_FAILURE":mode})
                    self.assertEqual(embedded.returncode,0,embedded.stderr)
                    self.assertEqual(embedded.stderr.count("attempt "),attempts)
                    self.assertEqual(json.loads(embedded.stdout),envelope.get("error",{}).get("details"))
                    if code_name:
                        self.assertEqual(run.returncode,1)
                        self.assertNotIn("data",envelope)
                        self.assertEqual(envelope["error"]["code"],code_name)
                        details = envelope["error"]["details"]
                        self.assertEqual(details["attribute"],"AXFocusedWindow")
                        self.assertIs(details["complete"],False)
                        self.assertIs(details["retryable"],False)
                        if mode=="invalid":
                            self.assertTrue(details["menu_root_reacquired"])
                    else:
                        self.assertEqual(run.returncode,0)
                        self.assertEqual(json.dumps(envelope,sort_keys=True),expected(fixture.pid,True))


            for mode in ("disabled","invalid","initial","later","always"):
                with self.subTest(wait=mode):
                    run = subprocess.run([binary,"wait","--app",APP,"--event","surface-dismissed",
                                          "--timeout","2500"],text=True,timeout=9,capture_output=True,
                                         env={**os.environ,"FIXTURE_FAILURE":mode})
                    envelope = json.loads(run.stdout)
                    self.assertEqual(run.returncode,1,envelope)
                    self.assertEqual(envelope["command"],"wait")
                    error = envelope["error"]
                    attempts = run.stderr.count("attempt ")
                    if mode in ("disabled","invalid"):
                        self.assertEqual(error["code"],"PERM_DENIED" if mode=="disabled" else "APP_UNRESPONSIVE")
                        self.assertEqual(attempts,1 if mode=="disabled" else 2)
                        self.assertIs(error["details"]["retryable"],False)
                    else:
                        self.assertEqual(error["code"],"TIMEOUT",error)
                        self.assertGreater(attempts,2)
                        details = error["details"]
                        self.assertEqual(details["last_error"]["code"],"APP_UNRESPONSIVE")
                        if mode=="always":
                            self.assertIsNone(details["baseline_counts"])
                        else:
                            self.assertEqual(details["baseline_counts"]["surfaces"],len(json.loads(expected(fixture.pid,True))["data"]["surfaces"]))


if __name__ == "__main__":
    unittest.main()
