"""Browser preparation through the macOS MCP transport."""
from contextlib import contextmanager
from collections.abc import Iterator
import json
import os
import selectors
from pathlib import Path
import subprocess
import unittest

BINARY = Path(os.environ.get("FERRO_TEST_RUNTIME",".build/ferro-desktop"))


class Client:
    def __init__(self, process: subprocess.Popen[str]) -> None:
        self.process = process
        self.serial = 0

    def request(self, method: str, **params: object) -> object:
        assert self.process.stdout and self.process.stdin
        self.serial += 1
        request = {"jsonrpc":"2.0","id":self.serial,"method":method,"params":params}
        self.process.stdin.write(json.dumps(request)+"\n")
        self.process.stdin.flush()
        with selectors.DefaultSelector() as selector:
            selector.register(self.process.stdout,selectors.EVENT_READ)
            if not selector.select(20):
                raise TimeoutError(method)
        reply: object = json.loads(self.process.stdout.readline())
        if not isinstance(reply,dict) or reply.get("id")!=self.serial or "result" not in reply:
            raise ValueError("Expected a matching MCP result")
        return reply["result"]

    def call(self, tool: str, **arguments: object) -> object:
        result = self.request("tools/call",name=tool,arguments=arguments)
        if not isinstance(result,dict) or not isinstance(result.get("structuredContent"),dict):
            raise ValueError("Missing structured tool result")
        return result["structuredContent"]


@contextmanager
def connection(*, text_only: bool = False) -> Iterator[Client]:
    with subprocess.Popen([BINARY,"mcp","--text-only" if text_only else "--legacy-mcp"],stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,text=True) as process:
        try:
            yield Client(process)
        finally:
            assert process.stdin
            process.stdin.close()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=5)
                raise


class BrowserPreparation(unittest.TestCase):
    def test_browser_state_requires_owned_window(self) -> None:
        with connection() as client:
            for fields in ({}, {"pid":-1,"window_id":42}, {"pid":True,"window_id":42},
                           {"pid":2,"window_id":0}, {"pid":2,"window_id":42,"endpoint":"foreign"},
                           {"pid":2,"window_id":42,"query":"\x00"},
                           {"pid":2,"window_id":42,"query":"a"*257},
                           {"pid":2,"window_id":42,"tab_id":"  "},
                           {"pid":2,"window_id":42,"refresh_target_id":"\t"},
                           {"pid":2,"window_id":42,"include_snapshot":1}):
                with self.subTest(fields=fields):
                    error = client.call("get_browser_state",session="private",**fields)
                    assert isinstance(error,dict)
                    self.assertEqual(error["code"],"invalid_arguments")
            blank = client.call("get_browser_state",session="private",pid=os.getpid(),window_id=42,query="")
            assert isinstance(blank,dict)
            self.assertEqual(blank["code"],"browser_wrong_target_refused")
            refused = client.call("get_browser_state",session="private",pid=os.getpid(),window_id=42)
            assert isinstance(refused,dict)
            self.assertEqual(refused["code"],"browser_wrong_target_refused")
            self.assertNotIn("tabs",refused)

    def test_discovery(self) -> None:
        with connection() as client:
            listing = client.request("tools/list")
            assert isinstance(listing,dict)
            state, = [item for item in listing["tools"] if item["name"]=="get_browser_state"]
            self.assertEqual(state["capabilities"],["browser.state"])
            self.assertEqual(state["risk"],{"class":"r2","enforcement":"active",
                                           "operation_sensitive":True,"version":"1"})
            self.assertEqual(state["annotations"],{"destructiveHint":False,"readOnlyHint":True,
                                                  "openWorldHint":False,"idempotentHint":True})
            tool, = [item for item in listing["tools"] if item["name"]=="browser_prepare"]
            self.assertEqual(tool["capabilities"],["browser.prepare"])
            self.assertEqual(tool["risk"]["class"],"r2")
            self.assertTrue(tool["annotations"]["destructiveHint"])
            self.assertFalse(tool["annotations"]["idempotentHint"])
            fields = tool["inputSchema"]["properties"]
            self.assertFalse(fields["allow_launch"]["default"])
            self.assertIn("isolated_new",fields["profile"]["properties"]["mode"]["enum"])

    def test_no_implicit_launch_or_profile_fallback(self) -> None:
        with connection() as client:
            for fields in ({},{"profile":{"mode":"isolated_new"}},{"allow_launch":True},
                           {"allow_launch":True,"profile":{"mode":"default"}},
                           {"allow_launch":True,"profile":{"mode":"isolated_named","name":"../private"}},
                           {"allow_launch":True,"profile":{"mode":"isolated_new","name":"existing"}},
                           {"allow_launch":True,"profile":{"mode":"isolated_new"},"strategy":{"kind":"existing_profile"}},
                           {"allow_launch":True,"profile":{"mode":"isolated_new"},"pid":-1}):
                with self.subTest(fields=fields):
                    failure = client.call("browser_prepare",session="private",**fields)
                    assert isinstance(failure,dict)
                    self.assertIn(failure["code"],("invalid_arguments","browser_requires_setup","browser_action_unavailable"))
                    self.assertNotIn("prepared_pid",failure)


if __name__ == "__main__":
    unittest.main()
