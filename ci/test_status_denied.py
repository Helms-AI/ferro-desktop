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
            raw = module.read_text()
            code = link_exports(raw)
            for name, fake in (("AXIsProcessTrusted","fixtureAXIsProcessTrusted"),("umask","fixture_umask")):
                self.assertTrue("@"+name+"(" in code, name)
                code = code.replace("@"+name+"(","@"+fake+"(")
            module.write_text(code)
            lib = stage / "denied.dylib"
            flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            for symbol in ("AXIsProcessTrusted","AXIsProcessTrustedWithOptions","CGPreflightListenEventAccess",
                           "CGPreflightScreenCaptureAccess","IsSecureEventInputEnabled"):
                self.assertIn("@"+symbol+"(",raw)
                raw = raw.replace("@"+symbol+"(","@fixture"+symbol+"(")
            for name in ("SLSGetActiveSpace","CGSGetActiveSpace"):
                self.assertIn(name,raw)
                raw = raw.replace(name,"X"+name[1:])
            executable = stage/"permissions"
            denied = stage/"permissions.ll"
            denied.write_text(raw)
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-O2",denied,
                            ROOT/"tests/fixtures/status_denied.c",*flags,"-o",executable],check=True)
            frame = {"jsonrpc":"2.0","method":"tools/call","id":1,
                     "params":{"name":"check_permissions","arguments":{}}}
            output = subprocess.check_output([executable,"mcp","--legacy-mcp"],input=json.dumps(frame)+"\n",
                                             timeout=10,text=True)
            state = json.loads(output)["result"]["structuredContent"]
            self.assertEqual(state["accessibility_scope"],"none")
            for key in ("accessibility","screen_recording","input_monitoring"):
                self.assertIs(state[key],False)
            self.assertIs(state["secure_event_input_enabled"],True)
            query = json.dumps({"pid":2147483647})
            inventory = json.loads(subprocess.check_output([executable,"call","list_windows",query],
                                                            text=True,timeout=5))
            self.assertEqual(inventory["windows"],[])
            self.assertIsNone(inventory["current_space_id"])
            self.assertEqual(state["direct_capture_status"],"not_checked")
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
