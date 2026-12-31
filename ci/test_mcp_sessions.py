"""Compare one private, overlay-free stdio transport per driver."""
import json
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
from typing import TypeAlias, TypedDict
import unittest
from inventory import BUILD, CUA, FERRO, pinned


SessionArguments: TypeAlias = dict[str, str | int | None | list[int] | dict[str, bool | int | None]]


class WindowDefaults(TypedDict):
    max_depth: int
    max_elements: int
    timeout_ms: int
    saved: dict[str,int | None]


class SessionRow(TypedDict, total=False):
    get_window_state: WindowDefaults
    cursor: dict[str,str]
    agent_cursor: dict[str,bool]
    version: str
    idle_seconds: int
    expires_in_seconds: int
    sessions: list["SessionRow"]
    accessibility: bool
    accessibility_scope: str
    screen_recording: bool
    input_monitoring: bool
    secure_event_input_enabled: bool
    direct_capture_status: str
    direct_capture_error: str | None
    screen_recording_capturable: bool | None


class DirectSessions(unittest.TestCase):
    def exchange(self, binary: Path, home: str, profile: str) -> list[str]:
        env = {"HOME":home,"CUA_HOME":home+"/.cua","PATH":os.defpath,"CUA_TELEMETRY":"0","DO_NOT_TRACK":"1"}
        options = ["--direct","--no-overlay"] if binary == CUA else []
        with subprocess.Popen([binary,"mcp",*options,profile],cwd=home,env=env,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as server:
            assert server.stdin and server.stdout
            def reply() -> str:
                assert server.stdout
                with selectors.DefaultSelector() as ready:
                    ready.register(server.stdout,selectors.EVENT_READ)
                    self.assertTrue(ready.select(8))
                return server.stdout.readline()

            try:
                init = {"jsonrpc":"2.0","method":"initialize","id":1,"params":{"protocolVersion":"2025-06-18",
                        "capabilities":{},"clientInfo":{"name":"ferro-test","version":"1.0.0"}}}
                server.stdin.write(json.dumps(init)+"\n")
                server.stdin.flush()
                self.assertEqual(json.loads(reply())["id"],1)
                server.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
                a: SessionArguments = {"session":"A 🌳"}
                b: SessionArguments = {"session":"beta"}
                cases: list[tuple[str,SessionArguments]] = [("start_session",{"session":"__cua_runtime_reserved"}),
                         ("get_session",{"session":"__cua_runtime_reserved"}),
                         ("list_sessions",{"session":"__cua_runtime_reserved"}),
                         ("end_session",{"session":"__cua_runtime_reserved"}),
                         ("get_session",a),("list_sessions",{}),("start_session",b),("start_session",a),
                         ("start_session",a),("get_session",{}),("get_session",a),("list_sessions",{"limit":1}),
                         ("list_sessions",{"cursor":"o:1"}),("list_sessions",{"cursor":"invalid"}),
                         ("list_sessions",{"limit":101}),("list_sessions",{"limit":-1}),
                         ("get_session",{"session":7}),("start_session",{"cursor_badge":"bad"}),
                         ("end_session",a),("set_window_frame",a),("get_window_state",a),("click",a),("get_session",a),("get_session",b),("start_session",a),
                         ("end_session",a),("end_session",b),("list_sessions",{})]
                # Exercise the first operation without supplying any valid frame or target.
                cases.extend([("set_window_frame",a),("get_session",a),("set_window_frame",{"session":"auto"}),
                              ("get_session",{"session":"auto"}),("list_sessions",{}),("end_session",{"session":"auto"})])
                frame = {"pid":2147483647,"window_id":42,"x":0,"y":-1,"width":8,"height":7}
                for missing in frame:
                    incomplete: SessionArguments = {k:v for k,v in frame.items() if k != missing}
                    cases.append(("set_window_frame",incomplete))
                for badge in ({},{"show_session_label":False},{"show_session_label":True},
                              {"show_session_label":None},{"wrong":True},{"show_session_label":1}):
                    cases.append(("start_session",{"session":"badge","cursor_badge":badge}))
                cases.extend([("start_session",{"session":"badge","unexpected":7}),
                              ("get_session",{"session":"badge"}),("end_session",{"session":"badge"})])
                cases.extend([("check_permissions",{}),
                              ("check_permissions",{"session":"fresh","prompt":False,"probe_direct_capture":False}),
                              ("get_session",{"session":"fresh"}),("end_session",{"session":"fresh"}),
                              ("check_permissions",{"session":"fresh"})])
                results: list[str] = []
                cases.extend([("list_windows",{"session":"inventory","pid":2147483647}),
                              ("get_session",{"session":"inventory"})])
                cases.extend([("get_config",{"session":"read"}),("get_session",{"session":"read"}),
                              ("end_session",{"session":"read"}),("get_config",{"session":"read"}),
                              ("get_config",{"session":"__cua_runtime_reserved"})])
                cases.extend([("set_config",{"session":"dim","max_image_dimension":160}),
                              ("get_config",{"session":"dim"}),("get_config",{"session":"other"}),
                              ("set_config",{"session":"dim","max_image_dimension":-1}),
                              ("set_config",{"session":"dim","max_image_dimension":None}),
                              ("set_config",{"session":"dim","max_image_dimension":"unused"}),
                              ("set_config",{"session":"dim","max_image_dimension":"0000000000160"}),
                              ("set_config",{"session":"dim","max_image_dimension":4294967296}),
                              ("get_config",{"session":"dim"}),("end_session",{"session":"dim"}),
                              ("set_config",{"session":"dim","max_image_dimension":0}),
                              ("start_session",{"session":"dim"}),("get_config",{"session":"dim"}),
                              ("set_config",{"session":"dim","max_image_dimension":0}),
                              ("get_config",{"session":"dim"})])
                cases.extend([("set_config", {"max_image_dimension": 719}),
                              ("set_config", {"session": "42", "max_image_dimension": 717}),
                              ("get_config", {"session": None}), ("get_config", {"session": 42}),
                              ("get_config", {"session": False}), ("get_config", {"session": {}}),
                              ("get_config", {"session": [42]}), ("get_config", {"session": "42"}),
                              ("get_config", {}), ("get_config", {"session": "new-default"}),
                              ("end_session", {"session": "42"}), ("start_session", {"session": "42"}),
                              ("get_config", {"session": "42"})])
                cases.extend([
                    ("set_config", {"get_window_state.max_depth": 3, "get_window_state.max_elements": 41,
                                    "get_window_state.timeout_ms": 1500}),
                    ("set_config", {"get_window_state.max_elements": 45, "get_window_state.timeout_ms": 120001}),
                    ("set_config", {"get_window_state.max_depth": 26}),
                    ("set_config", {"get_window_state.max_elements": -1}),
                    ("set_config", {"get_window_state.max_depth": "2"}),
                    ("set_config", {"get_window_state.timeout_ms": 99}),
                    ("set_config", {"get_window_state.max_elements": 0, "get_window_state.timeout_ms": None,
                                    "get_window_state.max_depth": "default"}),
                    ("get_config", {})])
                cases.extend([
                    ("set_config", {"max_image_dimension": 420, "get_window_state.max_depth": 3}),
                    ("set_config", {"session": "private", "max_image_dimension": 100, "get_window_state.max_depth": 4}),
                    ("get_config", {}), ("get_config", {"session": "private"}),
                    ("set_config", {"max_image_dimension": 4294967296, "get_window_state.max_depth": 5}),
                    ("set_config", {"max_image_dimension": 512, "get_window_state.max_depth": 26}),
                    ("get_config", {}),
                    ("set_config", {"get_window_state.max_depth": 7, "max_image_dimension": "bad"}),
                    ("set_config", {"get_window_state.max_depth": 0, "max_image_dimension": 0})])
                cases.extend([
                    ("set_config", {"cursor.badges": "verbose", "max_image_dimension": 501,
                                    "get_window_state.max_depth": 2}), ("get_config", {}),
                    ("set_config", {"cursor.badges": "OFF"}), ("get_config", {"session": "private"}),
                    ("set_config", {"cursor.badges": " verbose "}), ("get_config", {}),
                    ("set_config", {"cursor.badges": True}), ("set_config", {"cursor.badges": "other"}),
                    ("set_config", {"cursor.badges": None}), ("get_config", {}),
                    ("set_config", {"cursor.badges": "default"}), ("get_config", {})])
                cases.extend([
                    ("set_config", {"image.format": "jpeg", "image.quality": 67, "cursor.badges": "verbose",
                                    "max_image_dimension": 501, "get_window_state.max_depth": 3}),
                    ("get_config", {}), ("set_config", {"image.format": "PNG"}),
                    ("set_config", {"image.quality": " 095 ", "session": "img"}),
                    ("set_config", {"image.quality": 1}), ("set_config", {"image.quality": "+5"}),
                    ("set_config", {"image.quality": 0}), ("set_config", {"image.quality": 96}),
                    ("set_config", {"image.format": None}), ("set_config", {"image.quality": True}),
                    ("get_config", {}), ("set_config", {"image.format": "default", "image.quality": "default"}),
                    ("get_config", {})])
                for seq,(tool,args) in enumerate(cases,2):
                    request = {"jsonrpc":"2.0","method":"tools/call","id":seq,"params":{"name":tool,"arguments":args}}
                    server.stdin.write(json.dumps(request)+"\n")
                    server.stdin.flush()
                    response = json.loads(reply())
                    self.assertEqual(response["id"],seq)
                    data: SessionRow = response["result"]["structuredContent"]
                    if tool == "set_config" and "version" in data:
                        self.assertRegex(data.pop("version"),r"^0\.[0-9]+\.[0-9]+$")
                    if tool == "get_config" and "get_window_state" in data:
                        self.assertEqual(data["get_window_state"]["max_elements"],250)
                        self.assertEqual(data.pop("agent_cursor"),{"enabled":binary==CUA})
                        self.assertIn(data["cursor"]["badges"], ("minimal", "verbose", "off"))
                        self.assertRegex(data.pop("version"),r"^0\.[0-9]+\.[0-9]+$")
                    if tool == "list_windows" and args.get("session")=="inventory":
                        self.assertEqual(data.get("windows"),[],binary.name)
                        results.append(json.dumps(data,sort_keys=True))
                        continue
                    if tool == "check_permissions" and "accessibility" in data:
                        self.assertEqual(data["direct_capture_status"],"not_checked")
                        self.assertIsNone(data["direct_capture_error"])
                        self.assertIsNone(data["screen_recording_capturable"])
                        results.append(json.dumps([data["accessibility"],data["accessibility_scope"],
                            data["screen_recording"],data["input_monitoring"],data["secure_event_input_enabled"]]))
                        continue
                    for row in data.get("sessions",[data]):
                        if "idle_seconds" in row:
                            self.assertIn(row.pop("idle_seconds"),range(10))
                            self.assertIn(row.pop("expires_in_seconds"),range(290,301))
                    results.append(json.dumps(response,sort_keys=True))
                return results
            finally:
                server.stdin.close()
                try:
                    server.wait(5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()
                    raise

    def test_direct(self) -> None:
        pinned("deps/cuda-drivers")
        for profile in ("--legacy-mcp","--text-only"):
            with tempfile.TemporaryDirectory(dir=BUILD) as first, tempfile.TemporaryDirectory(dir=BUILD) as second:
                reference = self.exchange(CUA,first,profile)
                actual = self.exchange(FERRO,second,profile)
                for index,expected in enumerate(reference):
                    with self.subTest(profile=profile,step=index):
                        self.assertEqual(actual[index],expected)


if __name__ == "__main__":
    unittest.main()
