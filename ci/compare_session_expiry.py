"""Long-running comparison against the macOS source pin, without UI actions."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
import time
import unittest
from inventory import BUILD, CUA, FERRO, pinned


class SessionExpiry(unittest.TestCase):
    def response(self, stream: subprocess.Popen[str], index: int) -> str:
        assert stream.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(stream.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(8))
            reply = json.loads(stream.stdout.readline())
        self.assertEqual(reply["id"],index)
        return json.dumps(reply["result"])

    def connect(self, stack: ExitStack, binary: Path) -> subprocess.Popen[str]:
        home = stack.enter_context(tempfile.TemporaryDirectory(dir=BUILD))
        options = ["--direct","--no-overlay"] if binary==CUA else []
        stream = stack.enter_context(subprocess.Popen([binary,"mcp",*options,"--legacy-mcp"],
            text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,cwd=home,
            env={"HOME":home,"CUA_HOME":home+"/.cua","PATH":os.defpath,"CUA_TELEMETRY":"0","DO_NOT_TRACK":"1"}))
        def close() -> None:
            try:
                stream.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                stream.kill()
                stream.communicate()
                raise
        stack.callback(close)
        assert stream.stdin
        init = {"jsonrpc":"2.0","method":"initialize","id":1,"params":{"protocolVersion":"2025-06-18",
                "capabilities":{},"clientInfo":{"name":"ferro-expiry","version":"1"}}}
        stream.stdin.write(json.dumps(init)+"\n")
        stream.stdin.flush()
        self.response(stream,1)
        stream.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        return stream

    def call(self, stream: subprocess.Popen[str], index: int, name: str, label: str) -> str:
        args: dict[str,str|int] = {"session":label} if label else {}
        if name=="list_windows":
            args["pid"] = 2147483647
        assert stream.stdin
        frame = {"jsonrpc":"2.0","id":index,"method":"tools/call","params":{"name":name,"arguments":args}}
        stream.stdin.write(json.dumps(frame)+"\n")
        stream.stdin.flush()
        return json.dumps(json.loads(self.response(stream,index))["structuredContent"])

    def test_reopen(self) -> None:
        pinned("deps/cuda-drivers")
        with ExitStack() as stack:
            clients = [self.connect(stack,binary) for binary in (CUA,FERRO)]
            for client in clients:
                for index,label in enumerate(("idle","closed"),2):
                    self.assertTrue(json.loads(self.call(client,index,"start_session",label))["active"])
                self.assertFalse(json.loads(self.call(client,4,"end_session","closed"))["active"])
            time.sleep(305)
            for client in clients:
                with self.subTest(driver=client.args[0]):
                    self.assertEqual(json.loads(self.call(client,5,"list_sessions",""))["sessions"],[])
                    self.assertEqual(json.loads(self.call(client,6,"get_session","idle"))["code"],"session_not_started")
                    self.assertEqual(json.loads(self.call(client,7,"list_windows","closed"))["refusal"]["code"],"session_ended")
                    self.assertEqual(json.loads(self.call(client,8,"list_windows","idle"))["windows"],[])
                    self.assertEqual(json.loads(self.call(client,9,"get_session","idle"))["state"],"active")
                    self.assertFalse(json.loads(self.call(client,10,"start_session","idle"))["revived"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
