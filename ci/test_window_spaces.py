"""Run window enumeration against synthetic display ownership and Space lists."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from build_library import BUILD, ROOT


class DisplaySpaces(unittest.TestCase):
    def test_membership(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            stage = Path(tmp)
            module = stage/"inventory.ll"
            subprocess.run([BUILD/"release/ferro","build","--plugger","plugger.lock","src",
                            "--emit-llvm",module,"-o",stage/"unused"],cwd=ROOT,check=True)
            raw = module.read_text()
            for symbol,fixture in (("CGWindowListCopyWindowInfo","fixtureWindowList"),("dlsym","fixtureLookup")):
                self.assertIn("@"+symbol+"(",raw)
                raw = raw.replace("@"+symbol+"(","@"+fixture+"(")
            module.write_text(raw)
            flags: list[str] = json.loads((ROOT/"plugger.lock").read_text())["targets"]["macos-arm64"]["link_flags"]
            binary = stage/"spaces"
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-fobjc-arc","-Wall","-Werror",
                            "-O2",module,ROOT/"tests/fixtures/WindowSpaces.m",*flags,"-o",binary],cwd=ROOT,check=True)
            for available in (True,False):
                env = {"HOME":tmp}
                if not available:
                    env["NO_SPACES"] = "1"
                raw = subprocess.check_output([binary,"call","list_windows",'{"pid":81}'],text=True,env=env,timeout=5)
                result = json.loads(raw)
                self.assertEqual(result["current_space_id"],1 if available else None)
                for mixed,multi in ((False,False),(True,False),(False,True)):
                    packed_env = {**env,"PACKED":"1"}
                    if multi:
                        packed_env["MULTI"]="1"
                    if mixed:
                        packed_env["MIXED"]="1"
                    call = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                                       "params":{"name":"apps","arguments":{}}})
                    reply = subprocess.check_output([binary,"mcp","--packed-mcp"],input=call+"\n",
                                                    text=True,env=packed_env,timeout=5)
                    message = json.loads(reply)["result"]["content"][0]["text"]
                    apps = json.JSONDecoder().raw_decode(message.split("first: ",1)[1])[0]
                    other = available and not mixed
                    self.assertEqual([app["pid"] for app in apps],[82,84] if other else [82])
                    self.assertEqual([w["window_id"] for w in apps[0]["windows"]],[1])
                    self.assertNotIn("other_space",apps[0])
                    if other:
                        self.assertIs(apps[1]["other_space"],True)
                        self.assertEqual(apps[1]["window_id"],None if multi else 3)
                        if multi:
                            self.assertEqual([w["front"] for w in apps[1]["windows"]],[None,None])
                unknown = (None,None,None)
                expected = [([1],1,True),([3,2],2,True),([1],2,False),([4],None,None),unknown,unknown,unknown]
                for row, values in zip(result["windows"],expected,strict=True):
                    self.assertEqual((row["space_ids"],row["current_space_id"],row["on_current_space"]),
                                     values if available else unknown)


if __name__ == "__main__":
    unittest.main()
