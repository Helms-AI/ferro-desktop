"""Exercise only a disposable background bundle with a unique identifier."""
from pathlib import Path
from contextlib import ExitStack
import selectors
import json
import plistlib
import subprocess
import sys
import tempfile
import unittest
import uuid
from build_library import BUILD, ROOT
from inventory import CUA, FERRO
sys.path.insert(0,str(ROOT/"tests"))
from test_packed_apps import exchange


class Launch(unittest.TestCase):
    def test_path_refusals(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as home:
            root = Path(home)
            invalid = root/"NotAnApp.app"
            (invalid/"Contents/MacOS").mkdir(parents=True)
            (invalid/"Contents/Info.plist").write_bytes(plistlib.dumps({
                "CFBundlePackageType":123,"CFBundleExecutable":"Invalid",
                "CFBundleIdentifier":"dev.ferro.tests.invalid."+uuid.uuid4().hex}))
            (invalid/"Contents/MacOS/Invalid").touch()
            file = root/"File.app"
            file.touch()
            paths = [str(invalid),str(file),str(root),str(root/"Missing.app"),"relative/Example.app",
                     "file:///unavailable.app","//invalid/Example.app",str(root/"bad\nname.app")]
            frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                      "params":{"name":"apps","arguments":{"launch":path}}}) for i,path in enumerate(paths)]
            reply = subprocess.run([FERRO,"mcp","--packed-mcp"],input="\n".join(frames)+"\n",
                                   capture_output=True,text=True,env={"HOME":home},timeout=10)
            self.assertEqual(reply.returncode,0)
            self.assertEqual([json.loads(line)["result"]["isError"] for line in reply.stdout.splitlines()],
                             [True]*len(paths))

    def test_absolute_path(self) -> None:
        self.check_bundle(False)

    def test_running_delayed_window(self) -> None:
        self.check_bundle(True)

    def check_bundle(self, delayed: bool) -> None:
        for driver in (CUA,FERRO):
            if driver == CUA and not driver.exists():
                continue
            with self.subTest(driver=driver.name), tempfile.TemporaryDirectory(dir=BUILD) as home:
                bundle = Path(home)/"Private launch.app"
                binary = bundle/"Contents/MacOS/PrivateLaunch"
                binary.parent.mkdir(parents=True)
                identifier = "dev.ferro.tests.path."+uuid.uuid4().hex+(".delayed" if delayed else "")
                (bundle/"Contents/Info.plist").write_bytes(plistlib.dumps({
                    "CFBundleExecutable":binary.name,"CFBundlePackageType":"APPL",
                    "CFBundleIdentifier":identifier,"LSUIElement":True}))
                subprocess.run(["clang","-fobjc-arc","-Wall","-Werror","-framework","AppKit",
                                ROOT/"tests/fixtures/LaunchTarget.m","-o",binary],check=True)
                lease = Path(home)/"lease"
                lease.touch()
                with ExitStack() as stack:
                    target = str(bundle)+"/"
                    expected_pid: int | None = None
                    if delayed:
                        app = stack.enter_context(subprocess.Popen([binary], stdout=subprocess.PIPE, text=True))
                        stack.callback(lease.unlink,missing_ok=True)
                        assert app.stdout
                        with selectors.DefaultSelector() as selector:
                            selector.register(app.stdout,selectors.EVENT_READ)
                            self.assertTrue(selector.select(5))
                            self.assertEqual(app.stdout.readline().strip(),"ready")
                        expected_pid = app.pid
                        target = identifier
                    else:
                        stack.callback(lease.unlink,missing_ok=True)
                    replies = {json.loads(line)["id"]:json.loads(line) for line in
                               exchange(driver,0,launch=target) if "id" in json.loads(line)}
                    result = replies[4]["result"]
                    self.assertFalse(result.get("isError"),result["content"][0]["text"][:140])
                    text = result["content"][0]["text"]
                    self.assertRegex(text,r"\(pid \d+\)")
                    pid = int(text.split("(pid ")[1].split(")")[0])
                    self.assertTrue(f"Selected: {pid}." in replies[6]["result"]["content"][0]["text"])
                    self.assertTrue(replies[5]["result"]["isError"])
                    if expected_pid is not None:
                        self.assertEqual(pid,expected_pid)

    def test_localized_apps(self) -> None:
        for driver in (CUA,FERRO):
            if driver == CUA and not driver.exists():
                continue
            with tempfile.TemporaryDirectory(dir=BUILD) as directory:
                home = Path(directory)
                folder = home/"Applications"/"Suite"
                token = "Ferro"+uuid.uuid4().hex[:12]
                for index in range(2):
                    name = token+str(index)
                    contents = folder/(name+".app")/"Contents"
                    binary = contents/"MacOS"/name
                    binary.parent.mkdir(parents=True)
                    (contents/"Info.plist").write_bytes(plistlib.dumps({
                        "CFBundleExecutable":name,"CFBundlePackageType":"APPL",
                        "CFBundleIdentifier":"dev.ferro.tests."+name.lower()+".localized",
                        "CFBundleName":name,"LSUIElement":True}))
                    resources = contents/"Resources"
                    strings = resources/"fr.lproj"/"InfoPlist.strings"
                    strings.parent.mkdir(parents=True)
                    strings.write_bytes(plistlib.dumps({"CFBundleDisplayName":token+" Édition"+str(index),
                                                       "CFBundleName":token+" Commun"}))
                    table = {"tr":{"CFBundleName":token+" Seçenek"+str(index)+" Uzun",
                                   "CFBundleDisplayName":"Hidden "+token+" Shared"}}
                    (resources/"InfoPlist.loctable").write_bytes(plistlib.dumps(table,fmt=plistlib.FMT_BINARY))
                    subprocess.run(["clang","-fobjc-arc","-Wall","-Werror","-framework","AppKit",
                                    ROOT/"tests/fixtures/LaunchTarget.m","-o",binary],check=True)
                lease = folder/"lease"
                lease.touch()
                try:
                    for suffix, expected in ((" Commun",None),(" Édi",None),(" Edition0",None),
                                             (" Shared",None),(" E\u0301DITION0.app",0),(" Seçenek1",1)):
                        with self.subTest(driver=driver.name,query=suffix):
                            replies = {json.loads(line)["id"]:json.loads(line)["result"] for line in
                                       exchange(driver,0,launch=token+suffix,applications_home=home)
                                       if "id" in json.loads(line)}
                            message = replies[4]["content"][0]["text"]
                            listing = replies[6]["content"][0]["text"]
                            if expected is not None:
                                self.assertFalse(replies[4].get("isError"),message[:160])
                                pid = int(message.split("(pid ")[1].split(")")[0])
                                witness = folder/("dev.ferro.tests."+token.lower()+str(expected)+".localized")
                                self.assertEqual(int(witness.read_text()),pid)
                                self.assertTrue(f"Selected: {pid}." in listing)
                            else:
                                self.assertTrue(replies[4].get("isError"),message[:160])
                                self.assertTrue("Selected: none." in listing)
                                self.assertFalse(list(folder.glob("*.localized")))
                                if suffix != " Edition0":
                                    self.assertIn(token+"0",message)
                                    self.assertIn(token+"1",message)
                finally:
                    lease.unlink(missing_ok=True)

    def check_preferred_language(self, probe: Path, stage: Path) -> None:
        with tempfile.TemporaryDirectory(dir=stage) as home:
            folder = Path(home)/"Applications"
            token = "Ferro"+uuid.uuid4().hex[:12]
            target = token+" Préféré"
            for index,language in enumerate(("Base","French")):
                name = token+str(index)
                contents = folder/(name+".app")/"Contents"
                binary = contents/"MacOS"/name
                binary.parent.mkdir(parents=True)
                (contents/"Info.plist").write_bytes(plistlib.dumps({
                    "CFBundleExecutable":name,"CFBundlePackageType":"APPL",
                    "CFBundleIdentifier":"dev.ferro.tests."+name.lower()+".localized",
                    "CFBundleName":name,"LSUIElement":True}))
                strings = contents/"Resources"/(language+".lproj")/"InfoPlist.strings"
                strings.parent.mkdir(parents=True)
                strings.write_bytes(plistlib.dumps({"CFBundleDisplayName":target}))
                subprocess.run(["clang","-fobjc-arc","-Wall","-Werror","-framework","AppKit",
                                ROOT/"tests/fixtures/LaunchTarget.m","-o",binary],check=True)
            lease = folder/"lease"
            lease.touch()
            try:
                replies = {json.loads(line)["id"]:json.loads(line)["result"] for line in
                           exchange(probe,0,launch=target,applications_home=Path(home)) if "id" in json.loads(line)}
                message = replies[4]["content"][0]["text"]
                self.assertFalse(replies[4].get("isError"),message[:140])
                witness = folder/("dev.ferro.tests."+token.lower()+"1.localized")
                self.assertIn(f"(pid {int(witness.read_text())})",message)
                self.assertEqual(list(folder.glob("*.localized")),[witness])
            finally:
                lease.unlink(missing_ok=True)

    def build_probe(self, stage: Path) -> Path:
        module = stage/"packed.ll"
        subprocess.run([BUILD/"release/ferro","build","--plugger","plugger.lock","src",
                        "--emit-llvm",module,"-o",stage/"unused"],cwd=ROOT,check=True)
        flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
        probe = stage/"packed"
        subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-fobjc-arc","-Wall","-Werror",
                        "-O2",module,ROOT/"tests/fixtures/PackedLaunch.m",*flags,"-o",probe],cwd=ROOT,check=True)
        return probe

    def test_launch_guards(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            stage = Path(directory)
            probe = self.build_probe(stage)
            marker = stage/"attempt"
            token = "FerroGuard"+uuid.uuid4().hex[:12]
            regular = "dev.ferro.tests."+token.lower()
            cases = [(regular," control",""),(regular," --REMOTE-DEBUGGING-PIPE","remote-debugging"),
                     (regular," --remote-debugging-port=0","remote-debugging"),
                     ("com.trycua.driver"," host","protected host"),
                     ("com.trycua.driver.local"," local","protected host")]
            for identifier, suffix, expected in cases:
                with self.subTest(case=suffix):
                    bundle = stage/"Applications"/(token+suffix+".app")
                    binary = bundle/"Contents/MacOS/Inert"
                    binary.parent.mkdir(parents=True)
                    binary.touch(mode=0o700)
                    (bundle/"Contents/Info.plist").write_bytes(plistlib.dumps({
                        "CFBundleExecutable":binary.name,"CFBundlePackageType":"APPL",
                        "CFBundleIdentifier":identifier,"CFBundleDisplayName":bundle.stem}))
                    marker.unlink(missing_ok=True)
                    targets = [str(bundle),bundle.stem]
                    if expected == "protected host":
                        targets.append(identifier.upper())
                    frames = [json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                              "params":{"name":"apps","arguments":{"launch":target}}})
                              for i,target in enumerate(targets)]
                    env = {"HOME":directory,"FIXTURE_ATTEMPT":str(marker)}
                    output = subprocess.check_output([probe,"mcp","--packed-mcp"],env=env,text=True,
                                                     input="\n".join(frames)+"\n",timeout=15)
                    results = [json.loads(line)["result"] for line in output.splitlines()]
                    self.assertEqual(len(results),len(targets))
                    self.assertEqual(marker.exists(),not expected)
                    for result in results:
                        self.assertTrue(result["isError"])
                        if expected:
                            self.assertIn(expected,result["content"][0]["text"])

    def test_packed_launch(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            stage = Path(directory)
            probe = self.build_probe(stage)
            self.check_preferred_language(probe,stage)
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
