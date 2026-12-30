"""Validate find predicates before inspecting an application."""
import json
import subprocess
import unittest
from test_interop import BINARY, run_driver


class FindStates(unittest.TestCase):
    def test_flag_errors(self) -> None:
        for flag,message in (("enabled","Unknown state token 'enabled'"),
                             ("checked=yes","Invalid state flag value 'yes' in 'checked=yes'"),
                             ("bad\"token","Unknown state token 'bad\"token'")):
            proc = subprocess.run([BINARY,"find","--app","AbsentStateApp","--state",flag,"--count"],
                                  text=True,capture_output=True,timeout=5)
            self.assertEqual(proc.returncode,1)
            error = json.loads(proc.stdout)["error"]
            self.assertEqual(error["code"],"INVALID_ARGS")
            self.assertEqual(error["message"],message)
            self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})
            self.assertIn("suggestion",error)

    def test_state_spellings(self) -> None:
        for flag in ("--state=enabled","--state=checked=yes"):
            result = subprocess.run([BINARY,"find","--app","AbsentStateApp",flag],
                                    text=True,capture_output=True,timeout=5)
            self.assertEqual(result.returncode,1)
            self.assertIn(flag.split("=",1)[1],json.loads(result.stdout)["error"]["message"])
        for raw,token in (('"enabled"',"enabled"),("[false]","false")):
            args = '{"app":"AbsentStateApp","states":'+raw+'}'
            line = '{"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_find","arguments":'+args+'}}'
            error = json.loads(run_driver("mcp",stdin=line+"\n"))["result"]["structuredContent"]["error"]
            self.assertEqual(error["code"],"INVALID_ARGS")
            self.assertEqual(error["message"],f"Unknown state token '{token}'")

    def test_mcp_arguments(self) -> None:
        for raw in ('[null]','{}','[["disabled"]]'):
            args = '{"app":"AbsentStateApp","states":'+raw+'}'
            line = '{"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":"desktop_find","arguments":'+args+'}}'
            self.assertEqual(json.loads(run_driver("mcp",stdin=line+"\n"))["error"]["code"],-32602)
        frame = {"jsonrpc":"2.0","method":"tools/call","id":1,
                 "params":{"name":"desktop_find","arguments":{"app":"AbsentStateApp","states":["checked=0","disabled=false"]}}}
        reply = json.loads(run_driver("mcp",stdin=json.dumps(frame)+"\n"))
        self.assertEqual(reply["result"]["structuredContent"]["error"]["code"],"APP_NOT_FOUND")
