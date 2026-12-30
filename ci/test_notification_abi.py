"""Read only synthetic notification rows in an isolated SDK build."""
import json
import os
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
            self.assertIn("@confstr(",source)
            source = source.replace("@confstr(","@fixtureCache(")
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
                self.assertNotIn("_confstr",imports)
                self.assertNotIn("AXUIElementCopyAttributeValue",imports)
                self.assertNotIn("AXUIElementPerformAction",imports)
            subprocess.run([client],timeout=10,cwd=stage,check=True)
            self.assertTrue((stage/"ferro-desktop-actions-v1.sqlite3").is_file())
            fixture = stage/"fixture.o"
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-Wall","-Wextra","-Werror","-c","-Dmain=fixtureClient","-I",ROOT/"embedded",
                            ROOT/"tests/fixtures/notification_recording.m","-o",fixture],check=True)
            desktop = stage/"desktop"
            subprocess.run(["clang","-target","arm64-apple-macosx15.0.0","-O2",module,fixture,*flags,
                            "-o",desktop],check=True,cwd=ROOT)
            imports = subprocess.check_output(["nm","-u",desktop],text=True)
            self.assertNotIn("AXUIElementCopyAttributeValue",imports)
            self.assertNotIn("AXUIElementPerformAction",imports)
            env = {"PATH":os.defpath,"HOME":str(stage),"AGENT_DESKTOP_HOME":str(stage)}
            output = subprocess.run([desktop,"list-notifications","--app","ail","--text","RÉV","--limit","1"],
                                    capture_output=True,text=True,timeout=10,cwd=stage,env=env)
            self.assertEqual(output.returncode,0,output.stdout[:200])
            expected = {"count":1,"notifications":[{"app_name":"Mail","index":2,"title":"Hello",
                        "body":"Réview today","actions":["Open"]}]}
            self.assertEqual(json.loads(output.stdout)["data"],expected)
            def invoke(*args: str) -> str:
                return subprocess.check_output([desktop,*args],env=env,cwd=stage,timeout=10,text=True)
            sid: str = json.loads(invoke("session","start"))["data"]["session_id"]
            invoke("--session",sid,"list-notifications","--text","Réview")
            trace = invoke("--session",sid,"trace","show")
            self.assertIn("list-notifications",trace)
            for private in ("Mail","Hello","Réview","today","Calendar","Meeting"):
                self.assertNotIn(private,trace)
            invoke("--session",sid,"session","end")
            ended = subprocess.run([desktop,"--session",sid,"list-notifications"],env=env,cwd=stage,
                                   capture_output=True,text=True,timeout=10)
            self.assertNotEqual(ended.returncode,0)
            self.assertNotIn("Meeting",ended.stdout)
            action=["notification-action","2","Open","--expected-app","Mail"]
            for args,code in [(action,"POLICY_DENIED"),(action[:3],"INVALID_ARGS"),
                              (["--headed",*action,"--expected-title","Wrong"],"NOTIFICATION_NOT_FOUND")]:
                denied=subprocess.run([desktop,*args],env=env,cwd=stage,timeout=10,capture_output=True,text=True)
                self.assertEqual(denied.returncode,1,denied.stdout[:180])
                self.assertEqual(json.loads(denied.stdout)["error"]["code"],code)
            delivered={"action":"Open","disposition":{"delivery":"delivered_unverified","retry":"unsafe"}}
            self.assertEqual(json.loads(invoke("--headed",*action))["data"],delivered)
            dismiss=["dismiss-notification","2","--expected-app","Mail","--expected-title","Hello"]
            for args,code in [(dismiss,"POLICY_DENIED"),(dismiss[:2],"INVALID_ARGS"),
                              (["--headed",*dismiss,"--app","Calendar"],"NOTIFICATION_NOT_FOUND"),
                              (["--headed",*dismiss[:-1],"Wrong"],"NOTIFICATION_NOT_FOUND")]:
                denied=subprocess.run([desktop,*args],env=env,cwd=stage,timeout=10,capture_output=True,text=True)
                self.assertEqual(denied.returncode,1)
                self.assertEqual(json.loads(denied.stdout)["error"]["code"],code)
            row=expected["notifications"][0]
            self.assertEqual(json.loads(invoke("--headed",*dismiss,"--app","ail"))["data"],{"dismissed":row})
            for strategy in ("remove","button"):
                env["FIXTURE_FALLBACK"]=strategy
                self.assertEqual(json.loads(invoke("--headed",*dismiss))["data"],{"dismissed":row})
            for strategy in ("uncertain","stale"):
                env["FIXTURE_FALLBACK"]=strategy
                stopped=subprocess.run([desktop,"--headed",*dismiss],env=env,cwd=stage,timeout=10,
                                       capture_output=True,text=True)
                self.assertEqual(stopped.returncode,1,stopped.stderr[:160])
                if strategy=="uncertain":
                    self.assertEqual(json.loads(stopped.stdout)["error"]["disposition"]["retry"],"unsafe")
            del env["FIXTURE_FALLBACK"]
            stalled=subprocess.run([desktop,"--headed",*dismiss],env={**env,"FIXTURE_NO_CHANGE":"1"},cwd=stage,
                                   capture_output=True,text=True,timeout=10)
            self.assertEqual(stalled.returncode,1)
            self.assertEqual(json.loads(stalled.stdout)["error"]["disposition"]["retry"],"unsafe")
            env["FIXTURE_WAIT"]="1"
            event=json.loads(invoke("wait","--notification","--app","Mail","--timeout","1200"))["data"]
            self.assertEqual(event["condition"],"notification")
            self.assertEqual(event["notification"]["index"],3)
            del env["FIXTURE_WAIT"]
            frames = [{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                       "capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}},
                      {"jsonrpc":"2.0","method":"notifications/initialized"}]
            for i,args in enumerate(({"app":"Mail"},{"limit":0},{"limit":-1},{"text":False},{"unknown":1}),2):
                frames.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{
                    "name":"desktop_list_notifications","arguments":args}})
            frames.append({"jsonrpc":"2.0","id":7,"method":"tools/call","params":{
                "name":"desktop_wait","arguments":{"notification":True,"text":"private secret","timeout":75}}})
            response = subprocess.run([desktop,"mcp"],input="".join(json.dumps(f)+"\n" for f in frames),
                                      capture_output=True,text=True,timeout=10,cwd=stage,env=env,check=True)
            replies = [json.loads(line) for line in response.stdout.splitlines()]
            self.assertEqual(replies[1]["result"]["structuredContent"]["data"],expected)
            self.assertEqual(replies[2]["result"]["structuredContent"]["data"],{"count":0,"notifications":[]})
            self.assertEqual([r["error"]["code"] for r in replies[3:6]],[-32602]*3)


            timeout=replies[6]["result"]["structuredContent"]["error"]
            self.assertEqual(timeout["code"],"TIMEOUT")
            self.assertEqual(timeout["details"]["text_chars"],14)
            self.assertNotIn("private secret",response.stdout)

            frames=frames[:2]+[{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
                "name":"desktop_notification_action","arguments":{"index":2,"action":"Open","expected_title":"Hello"}}}]
            for prefix in ([],["--headed"]):
                lines=subprocess.check_output([desktop,*prefix,"mcp"],input="".join(json.dumps(f)+"\n" for f in frames),
                                              text=True,timeout=10,cwd=stage,env=env)
                report=json.loads(lines.splitlines()[-1])["result"]["structuredContent"]
                if prefix:
                    self.assertEqual(report["data"],delivered)
                else:
                    self.assertEqual(report["error"]["code"],"POLICY_DENIED")

            frames=frames[:2]+[{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
                "name":"desktop_dismiss_notification","arguments":{"index":2,"app":"Mail","expected_title":"Hello"}}}]
            lines=subprocess.check_output([desktop,"--headed","mcp"],input="".join(json.dumps(f)+"\n" for f in frames),
                                          text=True,timeout=10,cwd=stage,env=env)
            self.assertEqual(json.loads(lines.splitlines()[-1])["result"]["structuredContent"]["data"],{"dismissed":row})

            env["FIXTURE_BULK"]="1"
            args=["dismiss-all-notifications","--app","Mail"]
            blocked=subprocess.run([desktop,*args],capture_output=True,env=env,cwd=stage,text=True,timeout=10)
            self.assertEqual(blocked.returncode,1)
            self.assertEqual(json.loads(blocked.stdout)["error"]["code"],"POLICY_DENIED")
            self.assertEqual(json.loads(invoke("--headed",*args))["data"],{"dismissed_count":2})
            self.assertEqual(json.loads(invoke("--headed","dismiss-all-notifications","--app","missing"))["data"],{"dismissed_count":0})
            env["FIXTURE_PARTIAL"]="1"
            partial=json.loads(invoke("--headed",*args))["data"]
            self.assertEqual((partial["dismissed_count"],partial["failed_count"]),(1,1))
            self.assertTrue(partial["failures"][0].startswith("#2"))
            del env["FIXTURE_PARTIAL"]
            frames=frames[:2]+[{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
                "name":"desktop_dismiss_all_notifications","arguments":{"app":"Mail"}}}]
            lines=subprocess.check_output([desktop,"--headed","mcp"],input="".join(json.dumps(f)+"\n" for f in frames),
                                          text=True,timeout=10,cwd=stage,env=env)
            self.assertEqual(json.loads(lines.splitlines()[-1])["result"]["structuredContent"]["data"],{"dismissed_count":2})

if __name__ == "__main__":
    unittest.main()
