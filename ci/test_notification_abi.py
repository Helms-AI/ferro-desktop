"""Read only synthetic notification rows in an isolated SDK build."""
import json
import re
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_library import BUILD, ROOT, link_exports


class NotificationABI(unittest.TestCase):
    def test_notification_rows(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            stage = Path(tmp)
            module = stage/"notification.ll"
            subprocess.run([BUILD/"release/ferro","build","--plugger","plugger.lock","src",
                            "--emit-llvm",module,"-o",stage/"unused"],cwd=ROOT,check=True)
            source = link_exports(module.read_text())
            source,count = re.subn(r"call ptr @fn_\d+_notification_windows\(", "call ptr @fixtureWindows(",source)
            self.assertGreater(count,0)
            source += "\ndeclare ptr @fixtureWindows(i64)\ndeclare i32 @fixtureTimeout(ptr, double)\n"
            source = source.replace("call i32 @fd_ax_timeout(", "call i32 @fixtureTimeout(")
            source = source.replace("@AXUIElementCopyAttributeValue(","@fixtureRead(")
            self.assertNotIn("AXUIElementCopyAttributeValue",source)
            source = source.replace("@AXUIElementPerformAction(","@fixturePress(")
            self.assertNotIn("AXUIElementPerformAction",source)
            module.write_text(source)
            lib = stage/"recording.dylib"
            flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-dynamiclib","-O2",module,
                            "-undefined","dynamic_lookup",*flags,"-o",lib],check=True,cwd=ROOT)
            client = stage/"record"
            subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror","-I",ROOT/"embedded",
                            ROOT/"tests/fixtures/notification_recording.m",lib,"-framework","Foundation",
                            "-Wl,-export_dynamic","-o",client],check=True)
            for path in (lib,client):
                imports = subprocess.check_output(["nm","-u",path],text=True)
                self.assertNotIn("AXUIElementCopyAttributeValue",imports)
                self.assertNotIn("AXUIElementPerformAction",imports)
            subprocess.run([client],timeout=10,cwd=stage,check=True)


if __name__ == "__main__":
    unittest.main()
