"""Black-box protocol checks against the built Ferro executable."""
import json
import platform
import selectors
import subprocess
import unittest
from pathlib import Path

BINARY = Path(".build/ferro-desktop")


def run_driver(*args: str, stdin: str = "") -> str:
    result = subprocess.run(
        [BINARY, *args], input=stdin, capture_output=True, text=True, timeout=5
    )
    if result.returncode:
        raise AssertionError((result.returncode, result.stdout, result.stderr))
    return result.stdout


def decode(line: str) -> object:
    value: object = json.loads(line)
    return value


class Interop(unittest.TestCase):
    def test_version(self) -> None:
        expected = {
            "version": "2.6", "ok": True, "command": "version",
            "data": {
                "os": {"Darwin": "macos", "Linux": "linux", "Windows": "windows"}[platform.system()],
                "target": {"arm64": "aarch64", "AMD64": "x86_64"}.get(platform.machine(), platform.machine()),
                "version": "0.1.0",
            },
        }
        self.assertEqual(decode(run_driver("version")), expected)

    def test_stdio_handshake_discovery_and_call(self) -> None:
        messages = r'''{"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":1,"method":"tools/list"}
{"params":{"arguments":{},"name":"desktop_version"},"method":"tools/call","id":"r\"1","jsonrpc":"2.0"}
'''
        lines = run_driver("mcp", stdin=messages).splitlines()
        self.assertEqual(len(lines), 3)
        init, catalog, reply = (json.loads(line) for line in lines)
        for packet, request_id in zip((init, catalog, reply), (0, 1, 'r"1'), strict=True):
            self.assertEqual(packet["jsonrpc"], "2.0")
            self.assertEqual(packet["id"], request_id)
        self.assertEqual(init["result"]["protocolVersion"], "2025-11-25")
        self.assertIn("tools", init["result"]["capabilities"])
        self.assertEqual(init["result"]["serverInfo"]["name"], "ferro-desktop")
        tool = next(t for t in catalog["result"]["tools"] if t["name"] == "desktop_version")
        self.assertEqual(tool["inputSchema"], {"type": "object", "properties": {}, "additionalProperties": False})
        result = reply["result"]
        self.assertIs(result["isError"], False)
        expected = decode(run_driver("version"))
        self.assertEqual(result["structuredContent"], expected)
        self.assertEqual(decode(result["content"][0]["text"]), expected)

    def test_reject_bad_requests_and_recover(self) -> None:
        messages = '''{broken}
{"jsonrpc":"2.0","id":1,"method":"missing","params":{"method":"tools/list"}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"missing"}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"desktop_version","arguments":{"headed":true}}}
{"jsonrpc":"2.0","id":4,"method":"ping"}
'''
        replies = [json.loads(line) for line in run_driver("mcp", stdin=messages).splitlines()]
        self.assertEqual([r["id"] for r in replies], [None, 1, 2, 3, 4])
        self.assertEqual([r["error"]["code"] for r in replies[:-1]], [-32700, -32601, -32602, -32602])
        self.assertEqual(replies[-1]["result"], {})

    def test_modern_discovery_before_eof(self) -> None:
        with subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as server:
            assert server.stdin and server.stdout
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(server.stdout, selectors.EVENT_READ)
                    for request_id, version in enumerate(("future", "2026-07-28")):
                        request = {"id": request_id, "jsonrpc": "2.0", "method": "server/discover",
                                   "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": version}}}
                        server.stdin.write(json.dumps(request) + "\n")
                        server.stdin.flush()
                        self.assertTrue(selector.select(2), "No live response before EOF")
                        packet = json.loads(server.stdout.readline())
                        self.assertEqual(packet["id"], request_id)
                        if request_id == 0:
                            self.assertEqual(packet["error"]["code"], -32022)
                            self.assertEqual(packet["error"]["data"]["requested"], version)
                        else:
                            result = packet["result"]
                            self.assertEqual(result["resultType"], "complete")
                            self.assertEqual(result["_meta"]["io.modelcontextprotocol/serverInfo"]["name"], "ferro-desktop")
                            self.assertIn(version, result["supportedVersions"])
                            self.assertIn("tools", result["capabilities"])
            finally:
                server.stdin.close()
                server.wait(timeout=3)

    def test_modern_list_and_call(self) -> None:
        metadata = {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}
        requests = [
            {"id": 1, "jsonrpc": "2.0", "method": "tools/list", "params": {"_meta": metadata}},
            {"id": 2, "jsonrpc": "2.0", "method": "tools/call",
             "params": {"_meta": metadata, "name": "desktop_version"}},
        ]
        stream = "".join(json.dumps(r) + "\n" for r in requests)
        lines = run_driver("mcp", stdin=stream).splitlines()
        self.assertEqual(len(lines), 2)
        for i, line in enumerate(lines, 1):
            packet = json.loads(line)
            self.assertEqual(packet["id"], i)
            result = packet["result"]
            self.assertEqual(result.get("resultType"), "complete")
            self.assertEqual(result["_meta"]["io.modelcontextprotocol/serverInfo"],
                             {"name": "ferro-desktop", "version": "0.1.0"})
            if i == 2:
                self.assertEqual(result["structuredContent"], decode(run_driver("version")))

    def test_duplicate_routing_keys_are_rejected_before_dispatch(self) -> None:
        frames = r'''{"jsonrpc":"2.0","id":1,"method":"tools/call","method":"ping","params":{"name":"desktop_version"}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"desktop_version","name":"desktop_click"}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"desktop_version","arguments":{},"arguments":{"ref_id":"@s0000:e1"}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"desktop_version","\u006eame":"desktop_click"}}
'''
        packets = [json.loads(line) for line in run_driver("mcp", stdin=frames).splitlines()]
        self.assertEqual(len(packets), 4)
        for packet in packets:
            self.assertIn("error", packet)

    def test_invalid_session_never_uses_default_namespace(self) -> None:
        for name in ("", "x" * 65, "two words", "../escape", "é"):
            with self.subTest(name=name):
                result = subprocess.run([BINARY, "--session", name, "version"], capture_output=True,
                                        text=True, timeout=3)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("INVALID_ARGS", result.stdout)
