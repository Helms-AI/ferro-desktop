"""Exercise only a disposable background bundle with a unique identifier."""
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
import uuid
from build_library import BUILD, ROOT


class Launch(unittest.TestCase):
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
