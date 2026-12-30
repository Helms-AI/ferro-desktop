"""Exercise only a disposable background bundle with a unique identifier."""
from pathlib import Path
import json
import plistlib
import subprocess
import tempfile
import unittest
import uuid
from build_library import BUILD, ROOT


class Launch(unittest.TestCase):
    def test_packed_launch(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            stage = Path(directory)
            module = stage/"packed.ll"
            subprocess.run([BUILD/"release/ferro","build","--plugger","plugger.lock","src",
                            "--emit-llvm",module,"-o",stage/"unused"],cwd=ROOT,check=True)
            flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            probe = stage/"packed"
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-fobjc-arc","-Wall","-Werror",
                            "-O2",module,ROOT/"tests/fixtures/PackedLaunch.m",*flags,"-o",probe],cwd=ROOT,check=True)
            for windowless in (False,True):
                with self.subTest(windowless=windowless), tempfile.TemporaryDirectory(dir=stage) as home:
                    bundle = Path(home)/"FerroPackedTarget.app"
                    binary = bundle/"Contents/MacOS/FerroPackedTarget"
                    binary.parent.mkdir(parents=True)
                    identifier = "dev.ferro.tests."+uuid.uuid4().hex+(".windowless" if windowless else "")
                    (bundle/"Contents/Info.plist").write_bytes(plistlib.dumps({
                        "CFBundleExecutable":binary.name,"CFBundlePackageType":"APPL",
                        "CFBundleIdentifier":identifier,"LSUIElement":True}))
                    subprocess.run(["clang","-fobjc-arc","-Wall","-Werror","-framework","AppKit",
                                    ROOT/"tests/fixtures/LaunchTarget.m","-o",binary],check=True)
                    lease = Path(home)/"lease"
                    lease.touch()
                    env = {"HOME":home,"FIXTURE_ID":identifier,"FIXTURE_BUNDLE":str(bundle)}
                    frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                              "params":{"name":"apps","arguments":args}})
                              for i,args in enumerate(({"launch":identifier+".missing"},{"launch":identifier},{}))]
                    try:
                        output = subprocess.check_output([probe,"mcp","--packed-mcp"],input="\n".join(frames)+"\n",
                                                         text=True,timeout=15,env=env)
                        missing, launched, listing = [json.loads(line)["result"] for line in output.splitlines()]
                        self.assertTrue(missing["isError"])
                        self.assertFalse(launched.get("isError"),launched["content"][0]["text"])
                        text = launched["content"][0]["text"]
                        if windowless:
                            self.assertIn("No process to select yet",text)
                            self.assertTrue("Selected: none." in listing["content"][0]["text"])
                        else:
                            self.assertRegex(text,r"\(pid \d+\)")
                            pid = int(text.split("(pid ")[1].split(")")[0])
                            self.assertTrue(f"Selected: {pid}." in listing["content"][0]["text"])
                    finally:
                        lease.unlink(missing_ok=True)

    def test_exact_launch(self) -> None:
        pinned = ROOT / "deps/agent-desktop/crates/ffi/include"
        flags = ["clang", "-Wall", "-Wextra", "-Werror", "-fobjc-arc", "-framework", "AppKit"]
        for header, by_name, windowless in ((pinned,False,False), (ROOT / "embedded",False,False),
                                           (ROOT / "embedded",True,False), (ROOT / "embedded",False,True)):
            if header == pinned and not (header / "agent_desktop.h").is_file():
                continue
            with self.subTest(header=header.name,by_name=by_name,windowless=windowless), tempfile.TemporaryDirectory(dir=BUILD) as directory:
                stage = Path(directory)
                client = stage / "launch-client"
                subprocess.run([*flags, "-I", header, ROOT / "tests/fixtures/launch.m",
                                BUILD / "libferro_desktop.dylib", "-Wl,-rpath," + str(BUILD), "-o", client], check=True)
                bundle = stage / "FerroLaunchTarget.app"
                binary = bundle / "Contents/MacOS/FerroLaunchTarget"
                binary.parent.mkdir(parents=True)
                identifier = "dev.ferro.tests.launch." + uuid.uuid4().hex + (".windowless" if windowless else "")
                (bundle / "Contents/Info.plist").write_bytes(plistlib.dumps({
                    "CFBundleExecutable":binary.name,"CFBundlePackageType":"APPL",
                    "CFBundleIdentifier":identifier,"LSUIElement":True,
                }))
                subprocess.run([*flags, ROOT / "tests/fixtures/LaunchTarget.m", "-o", binary], check=True)
                lease = stage / "lease"
                lease.touch()
                try:
                    subprocess.run([client, bundle, identifier, binary.name if by_name else identifier], check=True, timeout=15)
                finally:
                    lease.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
