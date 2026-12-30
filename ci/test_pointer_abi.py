"""Capture Quartz events in a disposable executable. Never post real input."""
import json
import os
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

            fixture=stage/"fixture.o"
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-Wall","-Wextra","-Werror",
                            "-c","-Dmain=fixtureClient","-I",ROOT/"embedded",
                            ROOT/"tests/fixtures/pointer_recording.c","-o",fixture],check=True)
            desktop=stage/"desktop"
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-O2",module,fixture,*flags,
                            "-o",desktop],check=True,cwd=ROOT)
            self.assertNotIn("_CGEventPost",subprocess.check_output(["nm","-u",desktop],text=True))
            env={"HOME":str(stage),"AGENT_DESKTOP_HOME":str(stage),"PATH":os.defpath,"DO_NOT_TRACK":"1"}
            pin=BUILD/"agent-pin/target/debug/agent-desktop"
            for command in ("mouse-down","mouse-up"):
                for options,code in [(["--xy=-12, 34","--button","middle","--modifiers","cmd"],"POLICY_DENIED"),
                                   (["--xy","40,50","--modifiers","meta","--modifiers","cmd"],"INVALID_ARGS"),
                                   (["--xy","4,5","--button","bad"],"INVALID_ARGS"),
                                   (["--xy","1e999,5"],"INVALID_ARGS"),
                                   (["--xy","NaN,5"],"INVALID_ARGS")]:
                    for binary in (pin,desktop):
                        result=subprocess.run([binary,command,*options],capture_output=True,text=True,cwd=stage,env=env,timeout=10)
                        self.assertEqual(result.returncode,1,(binary.name,result.stdout[:130]))
                        self.assertEqual(json.loads(result.stdout)["error"]["code"],code)
                held=subprocess.run([desktop,"--headed",command,"--xy","40,50"],env=env,cwd=stage,
                                    capture_output=True,text=True,timeout=10)
                self.assertEqual(held.returncode,1)
                self.assertEqual(json.loads(held.stdout)["error"]["code"],"ACTION_NOT_SUPPORTED")
                rpc={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                    "name":"desktop_"+command.replace("-","_"),"arguments":{"xy":"40,50","modifiers":["ALT","shift"]}}}
                for prefix in ([],["--headed"]):
                    lines=subprocess.check_output([desktop,*prefix,"mcp"],input=json.dumps(rpc)+"\n",
                                                  env=env,cwd=stage,timeout=10,text=True)
                    error=json.loads(lines)["result"]["structuredContent"]["error"]
                    self.assertEqual(error["code"],"ACTION_NOT_SUPPORTED" if prefix else "POLICY_DENIED")
                    self.assertEqual(error["disposition"]["delivery"],"not_delivered")

            hover_env={**env,"CHECK_HOVER":"1"}
            result=subprocess.run([desktop,"--headed","hover","--xy","20,30"],cwd=stage,env=hover_env,
                                  capture_output=True,timeout=10,text=True)
            self.assertEqual(result.returncode,0,result.stdout[:140])
            hovered=json.loads(result.stdout)
            self.assertEqual(hovered["command"],"hover")
            self.assertEqual(hovered["data"]["disposition"]["delivery"],"delivered_verified")
            self.assertEqual(hovered["data"]["details"]["verification_scope"],"pointer_position")
            rpc_hover={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_hover",
                       "arguments":{"xy":"20,30","duration":0}}}
            reply=subprocess.check_output([desktop,"--headed","mcp"],cwd=stage,env=hover_env,timeout=10,
                                          input=json.dumps(rpc_hover)+"\n",text=True)
            self.assertEqual(json.loads(reply)["result"]["structuredContent"],hovered)
            drag=["drag","--from-xy","20,30","--to-xy","80,50","--duration","32","--drop-delay","16"]
            for binary in (pin,desktop):
                denied=subprocess.run([binary,*drag],cwd=stage,env=env,timeout=10,text=True,capture_output=True)
                self.assertEqual(denied.returncode,1)
                self.assertEqual(json.loads(denied.stdout)["error"]["code"],"POLICY_DENIED")
            driven={**env,"CHECK_DRAG":"1"}
            result=subprocess.check_output([desktop,"--headed",*drag],cwd=stage,env=driven,timeout=10,text=True)
            data=json.loads(result)["data"]
            self.assertEqual(data["from"],{"x":20,"y":30})
            self.assertEqual(data["to"],{"x":80,"y":50})
            self.assertEqual(data["drop_delay_ms"],16)
            self.assertEqual(data["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
            rpc_drag={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_drag",
                      "arguments":{"from_xy":"20,30","to_xy":"80,50","duration":32,"drop_delay":16}}}
            reply=subprocess.check_output([desktop,"--headed","mcp"],cwd=stage,env=driven,timeout=10,
                                          input=json.dumps(rpc_drag)+"\n",text=True)
            self.assertEqual(json.loads(reply)["result"]["structuredContent"]["data"],data)
            interrupted=subprocess.run([desktop,"--headed",*drag],cwd=stage,env={**env,"INTERRUPT_DRAG":"1"},
                                       timeout=10,text=True,capture_output=True)
            self.assertEqual(interrupted.returncode,1)
            fault=json.loads(interrupted.stdout)["error"]
            self.assertEqual(fault["code"],"ACTION_FAILED")
            self.assertEqual(fault["disposition"],{"delivery":"unknown","retry":"unsafe"})
            for timeout,code in [(48,"INVALID_ARGS"),(100,"TIMEOUT")]:
                failed=subprocess.run([desktop,"--headed",*drag,"--timeout-ms",str(timeout)],
                                      cwd=stage,env=env,timeout=10,text=True,capture_output=True)
                self.assertEqual(json.loads(failed.stdout)["error"]["code"],code)

            wheel=["mouse-wheel","--x","90","--y","50"]
            for binary in (pin,desktop):
                denied=subprocess.run([binary,*wheel],cwd=stage,env=env,timeout=10,text=True,capture_output=True)
                self.assertEqual(denied.returncode,1)
                self.assertEqual(json.loads(denied.stdout)["error"]["code"],"POLICY_DENIED")
            for dx,dy,key in [(0,-3,"default"),(11.5,0,"horizontal")]:
                options=["--dx","11.5","--modifiers","cmd"] if dx else []
                inputs={"dx":11.5,"modifiers":["meta"]} if dx else {}
                driven={**env,"CHECK_WHEEL":key}
                result=subprocess.check_output([desktop,"--headed",*wheel,*options],cwd=stage,env=driven,timeout=10,text=True)
                data=json.loads(result)["data"]
                self.assertEqual((data["dx"],data["dy"]),(dx,dy))
                self.assertEqual(data["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
                rpc_wheel={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_mouse_wheel",
                           "arguments":{"x":90,"y":50,**inputs}}}
                reply=subprocess.check_output([desktop,"--headed","mcp"],cwd=stage,env=driven,timeout=10,
                                              input=json.dumps(rpc_wheel)+"\n",text=True)
                self.assertEqual(json.loads(reply)["result"]["structuredContent"]["data"],data)
            for delta in ("0","1000.5","NaN"):
                failed=subprocess.run([desktop,"--headed",*wheel,"--dy",delta],
                                      cwd=stage,env=env,timeout=10,text=True,capture_output=True)
                self.assertEqual(json.loads(failed.stdout)["error"]["code"],"INVALID_ARGS")

            click=["mouse-click","--xy","40,50","--button","right","--count","2","--modifiers","shift"]
            for binary in (pin,desktop):
                denied=subprocess.run([binary,*click],cwd=stage,env=env,timeout=10,text=True,capture_output=True)
                self.assertEqual(denied.returncode,1)
                self.assertEqual(json.loads(denied.stdout)["error"]["code"],"POLICY_DENIED")
            driven={**env,"CHECK_DOUBLE_CLICK":"1"}
            result=subprocess.check_output([desktop,"--headed",*click],cwd=stage,env=driven,timeout=10,text=True)
            data=json.loads(result)["data"]
            self.assertEqual((data["x"],data["y"],data["count"]),(40,50,2))
            self.assertEqual(data["disposition"],{"delivery":"delivered_unverified","retry":"unsafe"})
            rpc_click={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_mouse_click",
                       "arguments":{"xy":"40,50","button":"right","count":2,"modifiers":["shift"]}}}
            reply=subprocess.check_output([desktop,"--headed","mcp"],cwd=stage,env=driven,timeout=10,
                                          input=json.dumps(rpc_click)+"\n",text=True)
            self.assertEqual(json.loads(reply)["result"]["structuredContent"]["data"],data)
            for count in ("0","101"):
                failed=subprocess.run([desktop,"--headed","mouse-click","--xy","40,50","--count",count],
                                      cwd=stage,env=env,timeout=10,text=True,capture_output=True)
                self.assertEqual(json.loads(failed.stdout)["error"]["code"],"INVALID_ARGS")


if __name__ == "__main__":
    unittest.main()
