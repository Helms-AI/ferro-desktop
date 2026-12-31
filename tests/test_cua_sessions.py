"""Public stdio lifecycle checks. Every invocation owns a separate transport."""
import json
import os
import sqlite3
from pathlib import Path
import tempfile
import unittest
import subprocess
from typing import TypedDict
from test_interop import BINARY, run_driver


class Summary(TypedDict):
    session: str | None
    implicit: bool
    expires_in_seconds: int
    idle_seconds: int
    client_kind: str
    transport: str


class WalkSettings(TypedDict):
    max_elements: int
    max_depth: int
    timeout_ms: int
    saved: dict[str, int | None]


class CursorSettings(TypedDict):
    badges: str


class ImageSettings(TypedDict):
    format: str
    quality: int


class SessionData(TypedDict, total=False):
    image: ImageSettings
    cursor: CursorSettings
    get_window_state: WalkSettings
    max_image_dimension: int
    accessibility: bool
    accessibility_scope: str
    screen_recording: bool
    secure_event_input_enabled: bool
    input_monitoring: bool
    direct_capture_status: str
    screen_recording_capturable: bool | None
    refusal: dict[str,str]
    sessions: list[Summary]
    session: str | None
    code: str
    detail: str
    active: bool
    revived: bool
    next_cursor: str | None
    implicit: bool


class Lifecycle(unittest.TestCase):
    def calls(self,*cases: tuple[str,dict[str,str|int|None]]) -> list[SessionData]:
        request = "".join(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
            "params":{"name":name,"arguments":args}})+"\n" for i,(name,args) in enumerate(cases))
        lines = run_driver("mcp","--legacy-mcp",stdin=request).splitlines()
        self.assertEqual(len(lines),len(cases))
        results: list[SessionData] = []
        for i,line in enumerate(lines):
            frame = json.loads(line)
            self.assertEqual(frame["id"],i)
            self.assertIn("result",frame)
            data: SessionData = frame["result"]["structuredContent"]
            self.assertEqual("code" in data or "refusal" in data,frame["result"].get("isError",False))
            results.append(data)
        return results

    def config_exchange(self, home: Path, *cases: tuple[str, dict[str, str | int]]) -> list[SessionData]:
        frames = "".join(json.dumps({"jsonrpc": "2.0", "id": index, "method": "tools/call",
                         "params": {"name": name, "arguments": args}}) + "\n"
                         for index, (name, args) in enumerate(cases))
        env = {"HOME": str(home), "PATH": os.defpath}
        lines = subprocess.check_output([BINARY, "mcp", "--legacy-mcp"], input=frames, env=env,
                                        timeout=8, text=True).splitlines()
        self.assertEqual(len(lines), len(cases))
        return [json.loads(line)["result"]["structuredContent"] for line in lines]

    def test_image_defaults(self) -> None:
        with tempfile.TemporaryDirectory(dir=".build") as root:
            home = Path(root).resolve()
            read: tuple[str, dict[str, str | int]] = ("get_config", {})
            self.config_exchange(home, ("set_config", {"session": "one", "image.format": "jpeg", "image.quality": 67}))
            rows = self.config_exchange(home, read,
                ("set_config", {"image.format": "png", "image.quality": 96, "max_image_dimension": 90}), read)
            self.assertEqual(rows[0]["image"], {"format": "jpeg", "quality": 67})
            self.assertEqual(rows[1]["code"], "tool_invocation_failed")
            self.assertEqual(rows[2]["image"], rows[0]["image"])
            self.assertEqual(rows[2]["max_image_dimension"], 1366)
            self.config_exchange(home, ("set_config", {"image.format": "default", "image.quality": "default"}))
            self.assertEqual(self.config_exchange(home, read)[0]["image"], {"format": "png", "quality": 85})

    def test_badge_defaults(self) -> None:
        with tempfile.TemporaryDirectory(dir=".build") as root:
            home = Path(root).resolve()
            read: tuple[str, dict[str, str | int]] = ("get_config", {})
            self.assertEqual(self.config_exchange(home, read)[0]["cursor"]["badges"], "minimal")
            self.config_exchange(home, ("set_config", {"cursor.badges": "verbose", "session": "one"}))
            rows = self.config_exchange(home, ("get_config", {"session": "two"}),
                ("set_config", {"cursor.badges": "bad", "max_image_dimension": 321}), read)
            self.assertEqual(rows[0]["cursor"]["badges"], "verbose")
            self.assertEqual(rows[1]["code"], "tool_invocation_failed")
            self.assertEqual(rows[2]["cursor"]["badges"], "verbose")
            self.assertEqual(rows[2]["max_image_dimension"], 1366)
            self.config_exchange(home, ("set_config", {"cursor.badges": "default"}))
            self.assertEqual(self.config_exchange(home, read)[0]["cursor"]["badges"], "minimal")

    def test_mixed_settings(self) -> None:
        with tempfile.TemporaryDirectory(dir=".build") as root:
            home = Path(root).resolve()
            read: tuple[str, dict[str, str | int]] = ("get_config", {})
            rows = self.config_exchange(home,
                ("set_config", {"max_image_dimension": 420, "get_window_state.max_depth": 3}),
                ("set_config", {"session": "private", "max_image_dimension": 100, "get_window_state.max_depth": 4}),
                ("set_config", {"session": "private", "max_image_dimension": 222, "get_window_state.max_depth": 26}),
                ("get_config", {"session": "private"}), read)
            self.assertEqual(rows[0].get("max_image_dimension"), 420)
            self.assertEqual(rows[1]["max_image_dimension"], 100)
            self.assertEqual(rows[2]["code"], "tool_invocation_failed")
            self.assertEqual(rows[3]["max_image_dimension"], 100)
            self.assertEqual(rows[4]["max_image_dimension"], 420)
            for row in rows[3:]:
                self.assertEqual(row["get_window_state"]["saved"]["max_depth"], 4)
            fresh = self.config_exchange(home,
                ("set_config", {"max_image_dimension": 4294967296, "get_window_state.max_depth": 5}), read)
            self.assertEqual(fresh[0]["code"], "tool_invocation_failed")
            self.assertEqual(fresh[1]["max_image_dimension"], 420)
            self.assertEqual(fresh[1]["get_window_state"]["max_depth"], 4)

    def test_saved_walk(self) -> None:
        with tempfile.TemporaryDirectory(dir=".build") as root:
            home = Path(root).resolve()
            read: tuple[str, dict[str, str | int]] = ("get_config", {})
            self.config_exchange(home, ("set_config", {"max_image_dimension": 501}))
            initial = self.config_exchange(home, ("set_config", {"get_window_state.max_depth": 25,
                "get_window_state.max_elements": 1, "get_window_state.timeout_ms": 4500}), read)
            saved = {"max_depth": 25, "max_elements": 1, "timeout_ms": 4500}
            self.assertEqual(initial[1]["get_window_state"]["saved"], saved)
            rows = self.config_exchange(home, ("set_config", {"get_window_state.max_elements": 17,
                                              "get_window_state.timeout_ms": 99}), read)
            self.assertEqual(rows[0]["code"], "tool_invocation_failed")
            self.assertEqual(rows[1]["get_window_state"]["saved"], saved)
            self.assertEqual(rows[1]["max_image_dimension"], 501)
            invalid = self.config_exchange(home, ("set_config", {"get_window_state.max_depth": "default\x00x"}), read)
            self.assertEqual(invalid[0]["code"], "tool_invocation_failed")
            self.assertEqual(invalid[1]["get_window_state"]["saved"], saved)
            self.config_exchange(home, ("set_config", {"session": "test", "get_window_state.max_elements": 0,
                                      "get_window_state.timeout_ms": "default", "get_window_state.max_depth": 0}))
            final = self.config_exchange(home, read)[0]
            self.assertEqual(final["get_window_state"], {"max_depth": 25, "max_elements": 250, "timeout_ms": 1000,
                                                        "saved": dict.fromkeys(saved)})
            self.assertEqual(final["max_image_dimension"], 501)

    def test_saved_dimension(self) -> None:
        with tempfile.TemporaryDirectory(dir=".build") as root:
            home = Path(root).resolve()
            read: tuple[str, dict[str, str | int]] = ("get_config", {})
            self.assertEqual(self.config_exchange(home, read)[0]["max_image_dimension"], 1366)
            self.assertFalse((home / ".ferro-desktop").exists())
            rows = self.config_exchange(home, ("set_config", {"session": "one", "max_image_dimension": 808}),
                                        ("set_config", {"max_image_dimension": 640}),
                                        ("get_config", {"session": "one"}), ("get_config", {"session": "other"}),
                                        ("end_session", {"session": "one"}), ("start_session", {"session": "one"}),
                                        ("get_config", {"session": "one"}))
            self.assertEqual([rows[i]["max_image_dimension"] for i in (0, 1, 2, 3, 6)], [808, 640, 808, 640, 640])
            reopened = self.config_exchange(home, read, ("get_config", {"session": "one"}),
                                            ("set_config", {"max_image_dimension": 0}))
            self.assertEqual([item["max_image_dimension"] for item in reopened], [640, 640, 0])
            self.assertEqual(self.config_exchange(home, read)[0]["max_image_dimension"], 0)
            path = home / ".ferro-desktop" / "settings.sqlite3"
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
            with tempfile.TemporaryDirectory(dir=".build") as other:
                isolated = Path(other).resolve()
                self.assertEqual(self.config_exchange(isolated, read)[0]["max_image_dimension"], 1366)
                self.config_exchange(isolated, ("set_config", {"session": "one", "max_image_dimension": 312}))
                self.assertFalse((isolated / ".ferro-desktop").exists())
            self.config_exchange(home, ("set_config", {"max_image_dimension": 4294967295}))
            self.assertEqual(self.config_exchange(home, read)[0]["max_image_dimension"], 4294967295)
            self.config_exchange(home, ("set_config", {"max_image_dimension": 4294967296}))
            saved = subprocess.check_output([BINARY, "call", "get_config", "{}"],
                                            env={"HOME": str(home), "PATH": os.defpath}, timeout=8)
            self.assertEqual(json.loads(saved)["max_image_dimension"], 4294967295)

    def test_private_settings(self) -> None:
        with tempfile.TemporaryDirectory(dir=".build") as root:
            home = Path(root).resolve()
            store = home / ".ferro-desktop"
            store.mkdir(mode=0o700)
            target = home / "unrelated"
            target.write_text("keep")
            (store / "settings.sqlite3").symlink_to(target)
            reply = self.config_exchange(home, ("set_config", {"max_image_dimension": 731}), ("get_config", {}))
            self.assertEqual(reply[0].get("code"), "tool_invocation_failed")
            self.assertEqual(reply[1]["max_image_dimension"], 1366)
            mixed = self.config_exchange(home,
                ("set_config", {"session": "one", "max_image_dimension": 220}),
                ("set_config", {"session": "one", "max_image_dimension": 221, "get_window_state.max_depth": 2}),
                ("get_config", {"session": "one"}))
            self.assertEqual(mixed[1].get("code"), "tool_invocation_failed")
            self.assertEqual(mixed[2]["max_image_dimension"], 220)
            self.assertEqual(mixed[2]["get_window_state"]["max_depth"], 25)
            self.assertEqual(target.read_text(), "keep")

    def test_unowned_settings(self) -> None:
        for kind in ("foreign", "bad_mode", "hardlink", "corrupt", "directory_link"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(dir=".build") as root:
                home = Path(root).resolve()
                store = home / ".ferro-desktop"
                if kind == "directory_link":
                    alternate = home / "alternate"
                    alternate.mkdir(mode=0o700)
                    store.symlink_to(alternate)
                else:
                    store.mkdir(mode=0o700)
                path = store / "settings.sqlite3"
                if kind == "corrupt":
                    path.write_bytes(b"unrecognized")
                elif kind == "foreign":
                    connection = sqlite3.connect(path)
                    try:
                        connection.execute("CREATE TABLE existing (label TEXT)")
                        connection.commit()
                    finally:
                        connection.close()
                elif kind != "directory_link":
                    path.touch()
                if path.exists():
                    path.chmod(0o644 if kind == "bad_mode" else 0o600)
                if kind == "hardlink":
                    (home / "copy").hardlink_to(path)
                before = path.read_bytes() if path.exists() else None
                replies = self.config_exchange(home, ("set_config", {"max_image_dimension": 300}),
                                               ("get_config", {}))
                self.assertEqual(replies[0].get("code"), "tool_invocation_failed")
                self.assertEqual(replies[1]["max_image_dimension"], 1366)
                self.assertEqual(path.read_bytes() if path.exists() else None, before)

    def test_session_dimensions(self) -> None:
        label={"session":"one"}
        rows=self.calls(("set_config",{**label,"max_image_dimension":128}),
                        ("start_session",label),("get_config",label),
                        ("get_config",{"session":"two"}),("get_config",{}),
                        ("set_config",{**label,"max_image_dimension":4294967296}),
                        ("get_config",label),("end_session",label),
                        ("set_config",{**label,"max_image_dimension":22}),
                        ("start_session",label),("get_config",label),
                        ("set_config",{**label,"max_image_dimension":0}),("get_config",label))
        self.assertEqual([rows[i]["max_image_dimension"] for i in (0,2,3,4,6,10,11,12)],
                         [128,128,1366,1366,128,1366,0,0])
        self.assertEqual(rows[5]["code"],"tool_invocation_failed")
        self.assertEqual(rows[8]["refusal"]["code"],"session_ended")
        self.assertEqual(self.calls(("get_config",label))[0]["max_image_dimension"],1366)

    def test_config_label_types(self) -> None:
        for value in ("null", "42", "false", "{}", "[42]"):
            raw = '{"session":' + value + '}'
            with self.subTest(value=value):
                data = json.loads(run_driver("call", "get_config", raw))
                self.assertEqual(data["max_image_dimension"], 1366)
        rows = self.calls(("set_config", {"session": "42", "max_image_dimension": 717}),
                          ("get_config", {"session": 42}), ("get_config", {"session": "42"}),
                          ("set_config", {"session": 42, "max_image_dimension": 1}), ("get_config", {}))
        self.assertEqual([rows[i].get("max_image_dimension") for i in (1, 2, 4)], [1366, 717, 1366])
        self.assertEqual(rows[3]["code"], "invalid_arguments")
        ended = self.calls(("get_config", {}), ("end_session", {}), ("get_config", {"session": 42}),
                           ("get_config", {"session": "42"}))
        self.assertEqual(ended[2]["refusal"]["code"], "session_ended")
        self.assertEqual(ended[3]["max_image_dimension"], 1366)
        self.assertEqual(self.calls(("get_config", {"session": 42}))[0]["max_image_dimension"], 1366)
        for raw in ('{"session":42,"session":"42"}', '{"session":{},"unknown":true}'):
            proc = subprocess.run([BINARY, "call", "get_config", raw], capture_output=True, timeout=5)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stderr)["code"], "invalid_arguments")

    def test_config_read(self) -> None:
        config=json.loads(run_driver("call","get_config","{}"))
        self.assertEqual(config["schema_version"],1)
        self.assertEqual(config["platform"],"macos")
        self.assertEqual(config["version"],json.loads(run_driver("version"))["data"]["version"])
        self.assertEqual(config["max_image_dimension"],1366)
        self.assertEqual(config["get_window_state"],{"max_depth":25,"max_elements":250,"timeout_ms":1000,
                         "saved":{"max_depth":None,"max_elements":None,"timeout_ms":None}})
        self.assertEqual(config["image"]["format"],"png")
        self.assertFalse(config["agent_cursor"]["enabled"])
        self.assertEqual(run_driver("call","get_config","{}","--text").strip(),"Driver configuration")
        for flags in ([],["--legacy-mcp"],["--text-only"]):
            request={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_config","arguments":{}}}
            raw=run_driver("mcp",*flags,stdin=json.dumps(request)+"\n")
            self.assertEqual(json.loads(raw)["result"]["structuredContent"],config)
        self.assertEqual(self.calls(("get_config",{"session":"__cua_runtime_reserved"}))[0]["code"],"invalid_arguments")
        self.assertEqual(self.calls(("get_config",{"unknown":1}))[0]["code"],"invalid_arguments")
        ended=self.calls(("start_session",{"session":"r"}),("end_session",{"session":"r"}),("get_config",{"session":"r"}))
        self.assertEqual(ended[-1]["refusal"]["code"],"session_ended")

    def test_permission_call(self) -> None:
        state = json.loads(run_driver("call","check_permissions","{}"))
        piped = json.loads(run_driver("call","check_permissions",stdin=' {"prompt": false}\n'))
        frame = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_permissions","arguments":{}}}
        default = json.loads(run_driver("mcp",stdin=json.dumps(frame)+"\n"))["result"]["structuredContent"]
        for key in ("accessibility","screen_recording","input_monitoring","accessibility_scope","direct_capture_status"):
            self.assertEqual(state[key],piped[key])
            self.assertEqual(state[key],default[key])
        self.assertIn("Direct capture",run_driver("call","check_permissions","--text"))
        for raw in ('[]','{} {}','{"prompt":true}','{"prompt":true,"prompt":false}','{"session":42}','{"unexpected":1}'):
            proc = subprocess.run([BINARY,"call","check_permissions",raw],capture_output=True,timeout=3)
            self.assertEqual(proc.returncode,1)
            self.assertFalse(proc.stdout)
            data = json.loads(proc.stderr)
            self.assertTrue("code" in data or "refusal" in data)

    def test_check_permissions(self) -> None:
        name = "check_permissions"
        state,live,denied,invalid,closed,late = self.calls(
            (name,{"session":"probe","prompt":False,"probe_direct_capture":False}),
            ("get_session",{"session":"probe"}),(name,{"session":"probe","prompt":True}),
            (name,{"session":"probe","prompt":"yes"}),("end_session",{"session":"probe"}),
            (name,{"session":"probe"}))
        for key in ("accessibility","screen_recording","input_monitoring","secure_event_input_enabled"):
            self.assertIs(type(state[key]),bool)
        self.assertEqual(state["direct_capture_status"],"not_checked")
        self.assertIsNone(state["screen_recording_capturable"])
        self.assertIn(state["accessibility_scope"],("none","all_apps","per_app"))
        self.assertEqual(live["session"],"probe")
        self.assertEqual(denied["refusal"]["code"],"policy_denied")
        self.assertEqual(invalid["code"],"invalid_arguments")
        self.assertFalse(closed["active"])
        self.assertEqual(late["refusal"]["code"],"session_ended")

    def test_ownership(self) -> None:
        alpha: dict[str,str|int|None] = {"session":"A 🌳"}
        beta: dict[str,str|int|None] = {"session":"beta"}
        rows = self.calls(("get_session",alpha),("start_session",beta),("start_session",alpha),
            ("start_session",alpha),("get_session",{}),("list_sessions",{"limit":1}),
            ("list_sessions",{"cursor":"o:1"}),("end_session",alpha),("get_session",alpha),
            ("get_session",beta),("start_session",alpha),("list_sessions",{}))
        self.assertEqual(rows[0]["code"],"session_not_started")
        self.assertEqual(rows[2],dict(alpha,active=True,revived=False))
        self.assertEqual(rows[3],rows[2])
        self.assertEqual(rows[4]["code"],"session_not_started")
        self.assertEqual(rows[5]["next_cursor"],"o:1")
        self.assertIsNone(rows[6]["next_cursor"])
        self.assertEqual(rows[7],dict(alpha,active=False))
        self.assertEqual(rows[8]["code"],"session_not_started")
        self.assertEqual(rows[9]["session"],"beta")
        self.assertTrue(rows[10]["revived"])
        for row,label in zip(rows[5:7],("A 🌳","beta")):
            item, = row["sessions"]
            self.assertEqual(item["session"],label)
            self.assertFalse(item["implicit"])
            self.assertEqual((item["client_kind"],item["transport"]),("mcp","mcp_stdio"))
            self.assertTrue(0 <= item["idle_seconds"] < 10)
            self.assertTrue(289 <= item["expires_in_seconds"] <= 300)
        self.assertEqual(len(rows[11]["sessions"]),2)
        self.assertEqual(self.calls(("list_sessions",{})),[{"sessions":[],"next_cursor":None}])

    def test_text_only_profile(self) -> None:
        listing = '{"jsonrpc":"2.0","method":"tools/list","id":1}\n'
        def tools(flag: str) -> set[str]:
            result = json.loads(run_driver("mcp",flag,stdin=listing))["result"]
            return {tool["name"] for tool in result["tools"]}
        self.assertEqual(tools("--text-only"),tools("--legacy-mcp"))
        self.assertNotIn("desktop_screenshot",tools("--text-only"))

    def test_text_only_refuses_implicit_capture(self) -> None:
        frame = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_window_state",
                 "arguments":{"pid":2147483647,"window_id":33,"include_accessibility_tree":False,"include_screenshot":True}}}
        reply = json.loads(run_driver("mcp","--text-only",stdin=json.dumps(frame)+"\n"))["result"]
        self.assertEqual(reply["structuredContent"]["code"],"invalid_arguments")
        self.assertEqual([block["type"] for block in reply["content"]],["text"])

    def test_reserved(self) -> None:
        for tool in ("start_session","get_session","list_sessions","end_session","get_window_state","bring_to_front"):
            bad,listing = self.calls((tool,{"session":"__cua_runtime_reserved"}),("list_sessions",{}))
            self.assertEqual(bad,{"code":"invalid_arguments"})
            self.assertFalse(listing["sessions"])

    def test_ended_session_refuses_before_dispatch(self) -> None:
        name: dict[str,str|int|None] = {"session":"closed"}
        started,ended,refusal,activation = self.calls(("start_session",name),("end_session",name),
                                                       ("set_window_frame",name),("bring_to_front",name))
        self.assertEqual(activation["refusal"]["code"],"session_ended")
        self.assertTrue(started["active"])
        self.assertFalse(ended["active"])
        self.assertEqual(refusal["refusal"]["code"],"session_ended")

    def test_first_operation_creates_session(self) -> None:
        named: dict[str,str|int|None] = {"session":"first"}
        missing,active,implicit,listing,ended,refused,restarted = self.calls(
            ("set_window_frame",named),("get_session",named),("set_window_frame",{}),
            ("list_sessions",{}),("end_session",named),("set_window_frame",named),("start_session",named))
        self.assertEqual(missing["code"],"invalid_arguments")
        self.assertEqual(missing["detail"],"missing field `pid`")
        self.assertEqual(active["session"],"first")
        self.assertEqual(implicit["code"],"invalid_arguments")
        self.assertEqual({s["session"] for s in listing["sessions"]},{None,"first"})
        self.assertFalse(ended["active"])
        self.assertEqual(refused["refusal"]["code"],"session_ended")
        self.assertTrue(restarted["revived"])

    def test_reject_ambiguous_session(self) -> None:
        payload = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_window_state","arguments":{"session":"a","session":"b"}}}'
        listing = '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"list_sessions","arguments":{}}}'
        rejected,page = run_driver("mcp","--legacy-mcp",stdin=payload+"\n"+listing+"\n").splitlines()
        self.assertTrue(json.loads(rejected)["result"]["isError"])
        self.assertFalse(json.loads(page)["result"]["structuredContent"]["sessions"])

    def test_unknown_tool_has_no_session(self) -> None:
        frames = "".join(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                    "params":{"name":tool,"arguments":args}})+"\n" for i,(tool,args) in enumerate([
                    ("desktop_version",{"session":"unused"}),("list_sessions",{})]))
        rejected,listing = run_driver("mcp","--legacy-mcp",stdin=frames).splitlines()
        self.assertEqual(json.loads(rejected)["error"]["code"],-32602)
        self.assertFalse(json.loads(listing)["result"]["structuredContent"]["sessions"])

    def test_implicit(self) -> None:
        rows = self.calls(("start_session",{}),("get_session",{}),("end_session",{}),
                          ("get_session",{}),("start_session",{}))
        self.assertEqual(rows[0],{"active":True,"revived":False,"session":""})
        self.assertIsNone(rows[1]["session"])
        self.assertTrue(rows[1]["implicit"])
        self.assertFalse(rows[2]["active"])
        self.assertEqual(rows[3]["code"],"session_not_started")
        self.assertTrue(rows[4]["revived"])

    def test_validation(self) -> None:
        rows = self.calls(("list_sessions",{"limit":0}),("list_sessions",{"limit":101}),
            ("list_sessions",{"limit":-1}),("list_sessions",{"cursor":"o:18446744073709551616"}),
            ("start_session",{"session":12}),("start_session",{"cursor_badge":"x"}),("list_sessions",{}))
        self.assertEqual([r["code"] for r in rows[:-1]],["invalid_limit","invalid_limit",
            "invalid_arguments","invalid_cursor","invalid_arguments","invalid_arguments"])
        self.assertEqual(rows[-1]["sessions"],[])
