"""Capture Quartz events in a disposable executable. Never post real input."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_library import BUILD, ROOT, link_exports


class PointerABI(unittest.TestCase):
    def test_recorded_input(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            stage = Path(tmp)
            module = stage/"pointer.ll"
            subprocess.run([BUILD/"release/ferro","build","--plugger","plugger.lock","src",
                            "--emit-llvm",module,"-o",stage/"unused"],cwd=ROOT,check=True)
            source = link_exports(module.read_text())
            self.assertIn("@confstr(",source)
            source = source.replace("@confstr(","@fixtureCache(")
            for name,fake in (("CGEventPost","fixturePost"),("CGEventGetLocation","fixtureLocation"),
                              ("AXIsProcessTrusted","fixtureTrusted"),("CGEventSourceButtonState","fixtureButton")):
                self.assertIn("@"+name+"(",source)
                source = source.replace("@"+name+"(","@"+fake+"(")
            self.assertNotIn("CGEventPost",source)
            module.write_text(source)
            lib = stage/"recording.dylib"
            flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-dynamiclib","-O2",module,
                            "-undefined","dynamic_lookup",*flags,"-o",lib],check=True,cwd=ROOT)
            client = stage/"record"
            subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror","-I",ROOT/"embedded",
                            ROOT/"tests/fixtures/pointer_recording.c",lib,"-framework","ApplicationServices",
                            "-Wl,-export_dynamic","-o",client],check=True)
            for path in (lib,client):
                imports = subprocess.check_output(["nm","-u",path],text=True)
                self.assertNotIn("_confstr",imports)
                self.assertNotIn("CGEventPost",imports)
            subprocess.run([client],timeout=10,cwd=stage,check=True)
            self.assertTrue((stage/"ferro-desktop-actions-v1.sqlite3").is_file())


if __name__ == "__main__":
    unittest.main()
