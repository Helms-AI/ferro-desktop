"""Read deadlines apply before window resolution and reference replacement."""
import json
import subprocess
import unittest
from test_interop import BINARY,run_driver


class Traversal(unittest.TestCase):
    def test_deadlines(self) -> None:
        for command in ("find","snapshot"):
            for timeout,code in ((0,"TIMEOUT"),(86400001,"INVALID_ARGS"),(2**64-1,"INVALID_ARGS")):
                with self.subTest(command=command,timeout=timeout):
                    proc = subprocess.run([BINARY,command,"--app","MissingFerroTraversal",f"--timeout-ms={timeout}"],
                                          text=True,capture_output=True,timeout=6)
                    self.assertEqual(proc.returncode,1)
                    output = json.loads(proc.stdout)
                    self.assertNotIn("data",output)
                    error = output["error"]
                    self.assertEqual(error["code"],code)
                    self.assertEqual(error["details"]["timeout_ms"],timeout)
                    if timeout==0 and command=="find":
                        self.assertIn("--root",error["suggestion"])
                    frame = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_"+command,
                             "arguments":{"app":"MissingFerroTraversal","timeout_ms":timeout}}}
                    reply = json.loads(run_driver("mcp",stdin=json.dumps(frame)+"\n"))
                    self.assertEqual(reply["result"]["structuredContent"],output)

    def test_deadline_contract(self) -> None:
        frame = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        tools = json.loads(run_driver("mcp",stdin=frame))["result"]["tools"]
        for command in ("find","snapshot"):
            self.assertIn("--timeout-ms",run_driver(command,"--help"))
            schema = next(t["inputSchema"] for t in tools if t["name"]=="desktop_"+command)
            self.assertEqual(schema["properties"]["timeout_ms"]["type"],"integer")
            for value in ('"1"',"-1","false","1.5","18446744073709551616"):
                args = '{"app":"MissingFerroTraversal","timeout_ms":'+value+'}'
                request = '{"jsonrpc":"2.0","method":"tools/call","id":2,"params":{"name":"desktop_'+command+'","arguments":'+args+'}}'
                self.assertEqual(json.loads(run_driver("mcp",stdin=request+"\n"))["error"]["code"],-32602)
