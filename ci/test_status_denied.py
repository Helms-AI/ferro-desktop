"""Build a disposable C library with denied accessibility and no permitted umask changes."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_library import BUILD, ROOT, link_exports


class Denied(unittest.TestCase):
    def test_read_only(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            stage = Path(tmp)
            module = stage / "status.ll"
            subprocess.run([BUILD / "release/ferro","build","--plugger","plugger.lock","src",
                            "--emit-llvm",module,"-o",stage/"unused"],cwd=ROOT,check=True)
            code = link_exports(module.read_text())
            for name, fake in (("AXIsProcessTrusted","fixtureAXIsProcessTrusted"),("umask","fixture_umask")):
                self.assertTrue("@"+name+"(" in code, name)
                code = code.replace("@"+name+"(","@"+fake+"(")
            module.write_text(code)
            lib = stage / "denied.dylib"
            flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-dynamiclib","-O2",module,
                ROOT/"tests/fixtures/status_denied.c",*flags,"-o",lib],check=True)
            probe = stage / "client"
            subprocess.run(["clang","-std=c11","-Werror","-Wall","-Wextra","-I",ROOT/"embedded",
                ROOT/"tests/fixtures/status.c",lib,"-o",probe],check=True)
            lines = subprocess.check_output([probe,"denied"],timeout=12,text=True).splitlines()
            self.assertEqual(lines[3],"-1")
            subprocess.run(["clang","-std=c11","-Werror","-Wall","-Wextra","-I",ROOT/"embedded",
                ROOT/"tests/fixtures/snapshot_client.c",lib,"-o",stage/"snapshot"],check=True)
            for surface in ("0","2","3","4","5","6"):
                run = subprocess.run([stage/"snapshot","denied","FerroDeniedFixture",surface,"10","1","0"],
                                     text=True,capture_output=True,check=True,timeout=10)
                self.assertEqual(run.stderr.strip(),"-1 1 1")
                self.assertEqual(json.loads(run.stdout.splitlines()[0])["error"]["code"],"PERM_DENIED")
            for index in (5,7):
                access = json.loads(lines[index])["data"]["permissions"]["accessibility"]
                self.assertEqual(access["state"],"denied")
                self.assertIn("Accessibility",access["suggestion"])


if __name__ == "__main__":
    unittest.main()
