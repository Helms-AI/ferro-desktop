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
    @unittest.skipUnless(platform.system()=="Darwin","macOS CLI")
    def test_hover_policy(self) -> None:
        for args,expected in ((["--xy","20,30"],"POLICY_DENIED"),
                              (["--xy","20,30","--duration","1"],"INVALID_ARGS"),
                              (["--xy","20,30","--duration","0"],"POLICY_DENIED"),
                              (["@smissing:e1"],"POLICY_DENIED"),
                              (["--xy","20,30","--timeout-ms","0"],"POLICY_DENIED")):
            with self.subTest(args=args):
                result=subprocess.run([BINARY,"hover",*args],text=True,capture_output=True,timeout=3)
                self.assertEqual(result.returncode,1)
                self.assertEqual(json.loads(result.stdout)["error"]["code"],expected)

    @unittest.skipUnless(platform.system()=="Darwin","macOS CLI")
    def test_mouse_click_policy(self) -> None:
        for count in ("0","101","4294967295"):
            with self.subTest(count=count):
                response=subprocess.run([BINARY,"mouse-click","--xy","40,50","--count",count],
                                        capture_output=True,text=True,timeout=3)
                self.assertEqual(response.returncode,1)
                error=json.loads(response.stdout)["error"]
                self.assertEqual(error["code"],"POLICY_DENIED")
                self.assertEqual(error["disposition"]["delivery"],"not_delivered")

    @unittest.skipUnless(platform.system()=="Darwin","macOS shortcuts")
    def test_key_holds(self) -> None:
        for command in ("key-down","key-up"):
            tool="desktop_"+command.replace("-","_")
            for combo,force,code in (("shift",False,"ACTION_NOT_SUPPORTED"),
                                     ("ctrl+",False,"INVALID_ARGS"),
                                     ("other+v",True,"INVALID_ARGS"),
                                     ("cmd+q",False,"POLICY_DENIED"),
                                     ("shift + COMMAND + Backspace",False,"POLICY_DENIED"),
                                     ("option+win+control+escape",False,"POLICY_DENIED"),
                                     ("cmd+q",True,"ACTION_NOT_SUPPORTED"),
                                     ("ctrl+q",False,"ACTION_NOT_SUPPORTED")):
                with self.subTest(command=command,combo=combo,force=force):
                    result=subprocess.run([BINARY,command,combo,*(["--force"] if force else [])],
                                          text=True,capture_output=True,timeout=3)
                    self.assertEqual(result.returncode,1)
                    self.assertEqual(json.loads(result.stdout)["error"]["code"],code)
                    call={"jsonrpc":"2.0","method":"tools/call","id":1,"params":{
                        "name":tool,"arguments":{"combo":combo,"force":force}}}
                    error=json.loads(run_driver("mcp",stdin=json.dumps(call)+"\n"))["result"]["structuredContent"]["error"]
                    self.assertEqual(error["code"],code)
                    self.assertEqual(error,json.loads(result.stdout)["error"])
                    if code=="ACTION_NOT_SUPPORTED":
                        self.assertEqual(error["disposition"],{"delivery":"unknown","retry":"unknown"})
                        self.assertIn("press",error["suggestion"])
                    else:
                        self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})
                    if code=="POLICY_DENIED":
                        self.assertEqual(error["recovery"],{"retryable":True,"requires_fresh_snapshot":False,
                                         "strategy":"request_explicit_policy_then_retry_original"})
            for args in ({},{"combo":1},{"combo":"shift","force":"yes"},{"combo":"a","other":True}):
                call={"jsonrpc":"2.0","method":"tools/call","id":1,"params":{"name":tool,"arguments":args}}
                self.assertEqual(json.loads(run_driver("mcp",stdin=json.dumps(call)+"\n"))["error"]["code"],-32602)
            self.assertIn("Stateless",run_driver(command,"--help"))

    @staticmethod
    def delay_frame(identifier: int | str, duration: int) -> str:
        return json.dumps({"jsonrpc":"2.0","method":"tools/call","id":identifier,
                           "params":{"name":"desktop_wait","arguments":{"ms":duration}}})+"\n"

    def test_duration_queue(self) -> None:
        frames="".join(self.delay_frame(i,180) for i in range(9))
        frames+='{"jsonrpc":"2.0","method":"ping","id":10}\n'
        replies=[json.loads(line) for line in run_driver("mcp",stdin=frames).splitlines()]
        self.assertEqual(len(replies),10)
        self.assertEqual([item["id"] for item in replies[:2]],[8,10])
        self.assertEqual(replies[0]["result"],{"isError":True,"resultType":"complete","content":[
            {"type":"text","text":"8 tool calls are already running; retry when one finishes"}]})
        self.assertEqual({item["id"] for item in replies[2:]},set(range(8)))
        for reply in replies[2:]:
            self.assertEqual(reply["result"]["structuredContent"]["data"],{"waited_ms":180})

    def test_duration_cancel(self) -> None:
        frames=self.delay_frame("held",200)+self.delay_frame("held",30)+self.delay_frame(1,10)
        frames+='{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":"held"}}\n'
        replies=[json.loads(line) for line in run_driver("mcp",stdin=frames).splitlines()]
        self.assertEqual([item["id"] for item in replies],["held",1])
        self.assertEqual(replies[0]["error"]["code"],-32600)
        self.assertEqual(replies[1]["result"]["structuredContent"]["data"],{"waited_ms":10})

    def test_duration_identity(self) -> None:
        frames=self.delay_frame(1,60)+self.delay_frame("1",30)
        frames+='{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":1,"requestId":"1"}}\n'
        frames+='{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":"1"}}\n'
        frames+=self.delay_frame("later",10)
        results=[json.loads(line) for line in run_driver("mcp",stdin=frames).splitlines()]
        self.assertEqual([item["id"] for item in results],["later",1])

    def test_duration_open_pipe(self) -> None:
        with subprocess.Popen([BINARY,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as client:
            assert client.stdin and client.stdout
            with selectors.DefaultSelector() as ready:
                ready.register(client.stdout,selectors.EVENT_READ)
                for duration in (60,20):
                    client.stdin.write(self.delay_frame("reuse",duration).encode())
                    client.stdin.flush()
                    self.assertTrue(ready.select(3))
                    result=json.loads(client.stdout.readline())["result"]["structuredContent"]
                    self.assertEqual(result["data"]["waited_ms"],duration)
            client.stdin.close()
            self.assertEqual(client.wait(timeout=3),0)

    def test_message_boundaries(self) -> None:
        limit=4*1024*1024
        ping='{"jsonrpc":"2.0","method":"ping","id":7}'
        rejected={"jsonrpc":"2.0","id":None,"error":{"code":-32600,
                  "message":"Invalid Request: message exceeds 4194304 bytes"}}
        oversized=ping.ljust(limit+1)
        data="\t \r\n"+ping.ljust(limit)+"\n"+oversized+"\n"+ping+"\n"+oversized
        result=subprocess.run([BINARY,"mcp"],input=data,capture_output=True,text=True,timeout=18)
        self.assertEqual(result.returncode,0)
        expected={"jsonrpc":"2.0","id":7,"result":{}}
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()],
                         [expected,rejected,expected,rejected])

    def test_message_invalid_bytes(self) -> None:
        ping=b'{"jsonrpc":"2.0","method":"ping","id":9}'
        data=ping+b"\0junk\n"+ping.replace(b"9",b'"\xff"')+b"\n"+ping
        result=subprocess.run([BINARY,"mcp"],input=data,capture_output=True,timeout=5)
        self.assertEqual(result.returncode,0)
        replies=[json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([item["error"]["code"] for item in replies[:-1]],[-32700,-32700])
        self.assertEqual(replies[-1]["id"],9)

    def test_property_options(self) -> None:
        query = {"jsonrpc":"2.0","id":1,"method":"tools/list"}
        catalog = json.loads(run_driver("mcp",stdin=json.dumps(query)+"\n"))["result"]["tools"]
        for command,key in (("get","text"),("is","visible")):
            tool = next(t for t in catalog if t["name"]=="desktop_"+command)
            self.assertEqual(tool["inputSchema"]["properties"]["property"]["default"],key)
            for flags,code in ((["--property="+key,"@smissing:e1"],"SNAPSHOT_NOT_FOUND"),
                               (["--property",key,"@smissing:e1"],"SNAPSHOT_NOT_FOUND"),
                               (["@smissing:e1","--property=wrong"],"INVALID_ARGS")):
                result = subprocess.run([BINARY,command,*flags],capture_output=True,timeout=3)
                self.assertEqual(result.returncode,1)
                self.assertEqual(json.loads(result.stdout)["error"]["code"],code)
            for flags in (["--property",key,"--property="+key],["--property="],["--property"]):
                proc = subprocess.run([BINARY,command,"@smissing:e1",*flags],capture_output=True,timeout=3)
                self.assertEqual(proc.returncode,2)

    def test_inventory_deadlines(self) -> None:
        for timeout,code in ((0,"TIMEOUT"),(86400001,"INVALID_ARGS"),(2**64-1,"INVALID_ARGS")):
            result = subprocess.run([BINARY,"list-windows","--app","MissingFerroFixture",
                                     f"--timeout-ms={timeout}"],capture_output=True,text=True,timeout=5)
            self.assertEqual(result.returncode,1)
            failure = json.loads(result.stdout)["error"]
            self.assertEqual(failure["code"],code)
            self.assertEqual(failure["details"]["timeout_ms"],timeout)
            self.assertEqual(failure["disposition"],{"delivery":"not_delivered","retry":"safe"})
        for raw in ('{"timeout_ms":null}','{"timeout_ms":1.2}','{"timeout_ms":18446744073709551616}',
                    '{"timeout_ms":-1}','{"timeout_ms":0,"timeout_ms":5000}','{"app":""}','{"unexpected":1}'):
            frame = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_list_windows","arguments":'+raw+'}}'
            reply = json.loads(run_driver("mcp",stdin=frame+"\n"))
            self.assertEqual(reply["error"]["code"],-32602)

    def test_empty_window_scope(self) -> None:
        result = subprocess.run([BINARY, "list-windows", "--app", ""], stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, timeout=5)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"invalid arguments", result.stderr)

    def test_root_discovery(self) -> None:
        catalog = json.loads(run_driver("mcp", stdin='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'))
        schemas = {t["name"]: t["inputSchema"] for t in catalog["result"]["tools"]}
        for key in ("desktop_snapshot", "desktop_find"):
            self.assertIn("root", schemas[key]["properties"])
            self.assertEqual(schemas[key]["oneOf"], [{"required": ["app"]}, {"required": ["root"]}])

        self.assertEqual(schemas["desktop_snapshot"]["properties"]["include_bounds"], {"type": "boolean"})

    def test_version(self) -> None:
        expected = {
            "version": "2.6", "ok": True, "command": "version",
            "data": {
                "os": {"Darwin": "macos", "Linux": "linux", "Windows": "windows"}[platform.system()],
                "target": {"arm64": "aarch64", "AMD64": "x86_64"}.get(platform.machine(), platform.machine()),
                "version": Path("VERSION").read_text().strip(),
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
                             {"name": "ferro-desktop", "version": Path("VERSION").read_text().strip()})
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

    @unittest.skipUnless(platform.system() == "Darwin", "macOS text styles")
    def test_style_discovery(self) -> None:
        tools = json.loads(run_driver("mcp", stdin='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'))["result"]["tools"]
        get = next(tool for tool in tools if tool["name"] == "desktop_get")
        self.assertIn("text-styles", get["description"])
        for option in ("text-styles", "--offset", "--limit", "4096", "16384"):
            self.assertIn(option, run_driver("get", "--help"))

    @unittest.skipUnless(platform.system() == "Darwin", "macOS text styles")
    def test_text_style_options(self) -> None:
        ref = "@sneverhere:e1"
        for args in (["--property", "text-styles"], ["--limit=16384", "--property=text-styles", "--offset=0"],
                     ["--offset", "4", "--limit", "1", "--property=text-styles"]):
            with self.subTest(args=args):
                reply = subprocess.run([BINARY, "get", ref, *args], capture_output=True, timeout=3)
                self.assertIn(b"SNAPSHOT_NOT_FOUND", reply.stdout)
        for args in (["--limit=0"], ["--limit=16385"], ["--offset=-1"], ["--offset=0", "--offset=2"],
                     ["--limit=1", "--limit=2"], ["--offset=18446744073709551616"]):
            with self.subTest(args=args):
                reply = subprocess.run([BINARY, "get", ref, "--property=text-styles", *args],
                                       capture_output=True, timeout=3)
                self.assertIn(b"INVALID_ARGS", reply.stdout)
        for option in ("--offset=0", "--limit=10"):
            reply = subprocess.run([BINARY, "get", ref, "--property=url", option], capture_output=True, timeout=3)
            self.assertIn(b"INVALID_ARGS", reply.stdout)

    @unittest.skipUnless(platform.system() == "Darwin", "macOS reference deadlines")
    def test_get_deadline_options(self) -> None:
        for options in (["--timeout-ms=200"], ["--timeout-ms", "200"], ["--timeout-ms", "0"], ["--timeout-ms=86400000"]):
            result = subprocess.run([BINARY, "get", *options, "@sneverhere:e1", "--property", "url"],
                                    capture_output=True, timeout=3)
            self.assertIn(b"SNAPSHOT_NOT_FOUND", result.stdout, result.stderr)
        for options in (["--timeout-ms=-1"], ["--timeout-ms=1", "--timeout-ms", "2"], ["--timeout-ms="]):
            result = subprocess.run([BINARY, "get", "@sneverhere:e1", *options], capture_output=True, timeout=3)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"INVALID_ARGS", result.stdout)
        for ms in (86400001, 1000000000):
            result = subprocess.run([BINARY, "get", "@sneverhere:e1", f"--timeout-ms={ms}"],
                                    capture_output=True, timeout=3)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"INVALID_ARGS", result.stdout)
            self.assertEqual(json.loads(result.stdout)["error"]["details"],
                             {"timeout_ms": ms, "max_timeout_ms": 86400000})

    def test_link_property_discovery(self) -> None:
        request = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        tools = json.loads(run_driver("mcp", stdin=request))["result"]["tools"]
        get = next(tool for tool in tools if tool["name"] == "desktop_get")
        self.assertIn("url", get["description"])
        self.assertEqual(set(get["inputSchema"]["properties"]), {"ref_id", "property"})
        self.assertIn("url", run_driver("get", "--help"))

    def test_wait_duration_and_schema(self) -> None:
        import time
        start = time.monotonic()
        expected = {"version": "2.6", "ok": True, "command": "wait", "data": {"waited_ms": 60}}
        self.assertEqual(decode(run_driver("wait", "60")), expected)
        self.assertGreaterEqual(time.monotonic() - start, 0.058)
        stream = """{"jsonrpc":"2.0","id":1,"method":"tools/list"}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"desktop_wait","arguments":{"ms":60}}}
"""
        catalog, reply = [json.loads(line)["result"] for line in run_driver("mcp", stdin=stream).splitlines()]
        tool = next(t for t in catalog["tools"] if t["name"] == "desktop_wait")
        self.assertEqual(set(tool["inputSchema"]["properties"]), {"ms", "app", "window", "text", "count", "timeout", "element", "predicate", "value", "action", "menu", "menu_closed", "event", "window_id", "notification"})
        self.assertEqual(reply["structuredContent"], expected)

    def test_wait_invalid_combinations(self) -> None:
        for args in ([], ["-2"], ["--window", "a"], ["--app", "Test", "--text", "a", "--window", "b"],
                     ["1", "--count", "0"], ["--app", "Test", "--text", "a", "--timeout", "-1"]):
            invalid = subprocess.run([BINARY, "wait", *args], capture_output=True, text=True, timeout=2)
            self.assertIn("INVALID_ARGS", invalid.stdout)
        for args in ('{"ms":"5"}', '{"ms":1,"ms":2}', '{"ms":true}', '{"count":0}', '{"ms":2,"extra":1}'):
            frame = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"desktop_wait","arguments":' + args + '}}'
            error = json.loads(run_driver("mcp", stdin=frame+"\n"))["error"]
            self.assertEqual(error["code"], -32602)
            self.assertIn("wait", error["message"])

    def test_wait_missing_app_never_counts_as_zero(self) -> None:
        import time
        start = time.monotonic()
        result = subprocess.run([BINARY, "wait", "--app", "MissingFerroApp", "--text", "café", "--count", "0",
                                 "--timeout", "140"], capture_output=True, text=True, timeout=3)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("café", result.stdout)
        error = json.loads(result.stdout)["error"]
        self.assertEqual(error["code"], "TIMEOUT")
        self.assertEqual(error["details"]["last_error"]["code"], "APP_NOT_FOUND")
        self.assertEqual(error["details"]["text_chars"], 4)
        self.assertEqual(error["details"]["expected_count"], 0)
        self.assertGreaterEqual(time.monotonic() - start, 0.135)

    def test_choice_tools(self) -> None:
        stream = '{"jsonrpc":"2.0","method":"tools/list","id":1}\n'
        catalog = {t["name"]: t["inputSchema"] for t in json.loads(run_driver("mcp", stdin=stream))["result"]["tools"]}
        for name in ("desktop_check", "desktop_uncheck", "desktop_toggle"):
            self.assertIn(name, catalog)
            self.assertEqual(catalog[name]["required"], ["ref_id"])
            self.assertFalse(catalog[name]["additionalProperties"])

    def test_cua_window_discovery(self) -> None:
        frames = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        catalog = json.loads(run_driver("mcp", "--legacy-mcp", stdin=frames))["result"]
        self.assertEqual(catalog["schema_version"], "1")
        self.assertEqual(catalog["capability_version"], "1")
        self.assertEqual([t["name"] for t in catalog["tools"]], ["list_windows", "list_apps", "get_desktop_state", "get_window_state", "click", "set_value",
                         "clipboard_read", "clipboard_write", "set_window_frame", "bring_to_front", "start_session", "get_session", "list_sessions", "end_session", "check_permissions", "get_config", "set_config", "browser_prepare", "get_browser_state"])
        tool = catalog["tools"][0]
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(tool["capabilities"], ["window.list"])
        self.assertEqual(set(tool["inputSchema"]["properties"]), {"pid", "app", "on_screen_only", "session"})
        mixed = json.loads(run_driver("mcp",stdin=frames))["result"]["tools"]
        ordinary = next(entry for entry in mixed if entry["name"]=="list_windows")
        self.assertEqual(set(ordinary["inputSchema"]["properties"]), {"pid", "app", "on_screen_only"})
        self.assertEqual(tool["risk"]["class"], "r2")
        forbidden = '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"desktop_click","arguments":{}}}\n'
        self.assertIn("Unknown tool", run_driver("mcp", "--legacy-mcp", stdin=forbidden))

    def test_cua_verbose_walk(self) -> None:
        frames = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
        for flags in ((), ("--legacy-mcp",), ("--text-only",)):
            with self.subTest(flags=flags):
                tools = json.loads(run_driver("mcp", *flags, stdin=frames))["result"]["tools"]
                schema = next(t["inputSchema"] for t in tools if t["name"] == "get_window_state")
                self.assertEqual(schema["properties"]["verbose"]["type"], "boolean")
                self.assertNotIn("verbose", schema["required"])
        for value in ('"true"', 'null', '1', 'false,"verbose":true'):
            raw = '{"pid":1,"window_id":4294967294,"include_screenshot":false,"verbose":' + value + '}'
            with self.subTest(value=value):
                result = subprocess.run([BINARY, "call", "get_window_state", raw], capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(json.loads(result.stderr)["code"], "invalid_arguments")

    def test_cua_window_invalid_filters(self) -> None:
        for raw in ('{"pid":0}', '{"pid":-1}', '{"pid":4294967296}', '{"pid":"26"}', '{"pid":false}',
                    '{"pid":77,"pid":88}', '{"app":null}', '{"on_screen_only":"false"}', '{"extra":1}',
                    '{"session":"unsupported"}', '[]'):
            frame = '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"list_windows","arguments":' + raw + '}}\n'
            result = json.loads(run_driver("mcp", stdin=frame))["result"]
            self.assertTrue(result["isError"])
            self.assertEqual(result["structuredContent"]["code"], "invalid_arguments")
            self.assertNotIn("windows", result["structuredContent"])
        for raw in ('{"pid":-1}', '{"pid":42} trailing', 'null', '{"pid":'):
            result = subprocess.run([BINARY, "call", "list_windows", raw], capture_output=True, text=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("window_id", result.stdout)

    def test_cua_app_discovery(self) -> None:
        frames = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        tools = json.loads(run_driver("mcp", stdin=frames))["result"]["tools"]
        desc = next((t for t in tools if t["name"] == "list_apps"), None)
        self.assertIsNotNone(desc)
        assert desc
        self.assertEqual(desc["capabilities"], ["app.list"])
        self.assertEqual(desc["risk"]["class"], "r2")
        self.assertEqual(set(desc["inputSchema"]["properties"]), {"session"})
        for raw in ('{"pid":1}', '{"session":1}', '{"session":"a","session":"b"}', '[]', 'null', '{} trailing'):
            result = subprocess.run([BINARY, "call", "list_apps", raw], capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertEqual(json.loads(result.stderr)["code"], "invalid_arguments")

    def test_clipboard_discovery(self) -> None:
        frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/list"}) + "\n"
        tools = {item["name"]: item for item in json.loads(run_driver("mcp", stdin=frame))["result"]["tools"]}
        for name in ("desktop_clipboard_get", "desktop_clipboard_set", "desktop_clipboard_clear",
                     "clipboard_read", "clipboard_write"):
            self.assertIn(name, tools.keys())
            self.assertFalse(tools[name]["inputSchema"]["additionalProperties"])
        self.assertEqual(tools["clipboard_read"]["risk"]["class"], "r2")
        self.assertEqual(tools["clipboard_write"]["risk"]["class"], "r1")
        self.assertEqual(tools["clipboard_read"]["capabilities"], ["clipboard.read", "clipboard.types"])
        self.assertFalse(tools["clipboard_read"]["annotations"]["idempotentHint"])
        self.assertFalse(tools["clipboard_read"]["inputSchema"]["properties"]["include_text"]["default"])
        self.assertTrue(tools["clipboard_write"]["annotations"]["idempotentHint"])
        self.assertEqual(tools["clipboard_write"]["capabilities"], ["clipboard.write", "clipboard.write.text", "clipboard.write.image", "clipboard.write.file_url", "clipboard.types"])
        self.assertFalse(tools["clipboard_write"]["annotations"]["readOnlyHint"])
        self.assertEqual(tools["clipboard_write"]["inputSchema"]["oneOf"], [{"required":["text"]},{"required":["file_path"]},{"required":["image_path"]}])
        self.assertIn("image",tools["desktop_clipboard_set"]["inputSchema"]["properties"])
        self.assertIn("out",tools["desktop_clipboard_get"]["inputSchema"]["properties"])
        self.assertIn("auto",tools["desktop_clipboard_get"]["inputSchema"]["properties"]["format"]["enum"])
        self.assertIn("file-urls",tools["desktop_clipboard_get"]["inputSchema"]["properties"]["format"]["enum"])
        self.assertEqual(tools["desktop_clipboard_set"]["inputSchema"]["properties"]["file_url"]["items"], {"type":"string"})

    def test_display_discovery(self) -> None:
        frame = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        tools = {item["name"]: item for item in json.loads(run_driver("mcp", stdin=frame))["result"]["tools"]}
        self.assertIn("desktop_list_displays", tools)
        self.assertEqual(tools["desktop_list_displays"]["inputSchema"]["properties"], {})
        state = tools["get_desktop_state"]
        self.assertEqual(state["inputSchema"]["required"], ["metadata_only"])
        self.assertEqual(state["capabilities"], ["screen.dimensions", "screen.cursor.position"])
        self.assertEqual(state["risk"]["enforcement"], "metadata_only")

    def test_screenshot_discovery(self) -> None:
        frame = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        tools = {t["name"]: t for t in json.loads(run_driver("mcp", stdin=frame))["result"]["tools"]}
        self.assertIn("desktop_screenshot", tools.keys())
        fields = tools["desktop_screenshot"]["inputSchema"]["properties"]
        self.assertEqual(set(fields), {"app", "output_path", "screen", "window_id"})
        self.assertEqual(fields["screen"]["type"], "integer")
