"""Exercise the packaged Cua ABI with both vendor and public reference headers."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
PIN = ROOT / "deps/cuda-drivers/libs/cua-driver/rust/include"
UPSTREAM = BUILD / "cua-pin/libs/cua-driver/rust/target/debug/libcua_driver_sdk.dylib"
LIBRARY = BUILD / "libferro_desktop.dylib"


def client(source: str, include: Path, library: Path, args: tuple[str, ...] = (), *, bounded: bool = False) -> list[str]:
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        binary = Path(tmp, "caller")
        subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", include,
                        ROOT / "tests/fixtures" / source, library, "-Wl,-rpath," + str(library.parent),
                        "-o", binary], check=True)
        env = {"HOME":tmp,"CUA_HOME":tmp,"PATH":os.defpath,"CUA_TELEMETRY":"0","DO_NOT_TRACK":"1"}
        if bounded:
            env["CUA_DRIVER_PERMISSION_MODE"] = "bounded"
        return subprocess.check_output([binary,*args], text=True, cwd=tmp, env=env, timeout=30).splitlines()


class Sdk(unittest.TestCase):
    def test_listing(self) -> None:
        self.check_listing("list_sessions")

    def test_get_session(self) -> None:
        self.check_listing("get_session")

    def check_listing(self, name: str) -> None:
        listing = name == "list_sessions"
        direct = "transport_lease_required" if listing else "session_not_started"
        cases = (("invalid_limit","invalid_limit","invalid_cursor","invalid_arguments","invalid_arguments")
                 if listing else ("second","second","second","first","second"))
        reference: list[str] = []
        for library, header in [(UPSTREAM, PIN), (LIBRARY, PIN), (LIBRARY, ROOT/"embedded")]:
            if not header.exists() or (library == UPSTREAM and not UPSTREAM.exists()):
                continue
            with self.subTest(library=library.name,header=header.name):
                rows = client("cua_listing.c", header, library,(name,))
                self.assertEqual(len(rows),16)
                normalized: list[str] = []
                pages = ("first","empty","empty","invalid_cursor") if listing else ("first",)*4
                for index, expected in enumerate((direct,"first","second","refused",*cases,"first",direct,
                                                   direct if listing else "invalid_arguments",*pages)):
                    self.assertNotIn("private-",rows[index])
                    result = json.loads(rows[index])
                    data = result["structuredContent"]
                    if expected == "empty":
                        self.assertEqual(data,{"sessions":[],"next_cursor":None})
                    elif expected in ("first","second"):
                        if listing:
                            self.assertIsNone(data["next_cursor"])
                            session, = data["sessions"]
                        else:
                            session = data
                        remaining = session.pop("expires_in_seconds")
                        self.assertTrue(0 < remaining <= 30)
                        self.assertEqual(session,{"client_kind":"direct","cursor_visible":False,
                            "idle_seconds":0,"implicit":False,"recording_active":False,
                            "session":expected,"state":"active","transport":"daemon"})
                    else:
                        self.assertTrue(result["isError"])
                        self.assertEqual(data.get("code",data.get("status")),expected)
                    normalized.append(json.dumps(result,sort_keys=True))
                if library == UPSTREAM:
                    reference = normalized
                elif reference:
                    self.assertEqual(normalized,reference)

    def test_session(self) -> None:
        def refusal(message: str) -> str:
            return json.dumps({"content":[{"type":"text","text":message}],"isError":True,
                "structuredContent":{"status":"refused","refusal":{"code":"permission_denied","message":message}}},
                sort_keys=True)
        denied = refusal("public session substitution is forbidden")
        expired = refusal("session authorization expired or revoked")
        frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
            "name":"get_desktop_state","arguments":{"metadata_only":"display"}}}) + "\n"
        result = json.loads(subprocess.check_output([BUILD/"ferro-desktop","mcp","--legacy-mcp"],
                                                     input=frame,text=True))["result"]
        display = json.dumps(result,sort_keys=True)
        for library, header in [(UPSTREAM, PIN), (LIBRARY, PIN), (LIBRARY, ROOT/"embedded")]:
            if not header.exists() or (library == UPSTREAM and not UPSTREAM.exists()):
                continue
            with self.subTest(library=library.name, header=header.name):
                lines = client("cua_session.c", header, library)
                self.assertEqual([json.dumps(json.loads(line),sort_keys=True) for line in lines],
                                 [display,denied,display,display,display,denied,expired,expired,display,"null"])

    def test_async(self) -> None:
        frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
            "name":"get_desktop_state","arguments":{"metadata_only":"display"}}}) + "\n"
        result = json.loads(subprocess.check_output([BUILD/"ferro-desktop","mcp","--legacy-mcp"],
                                                     input=frame,text=True))["result"]
        for library, header in [(UPSTREAM, PIN), (LIBRARY, PIN), (LIBRARY, ROOT/"embedded")]:
            if not header.exists() or (library == UPSTREAM and not UPSTREAM.exists()):
                continue
            with self.subTest(library=library.name, header=header.name):
                lines = client("cua_async.c", header, library)
                self.assertIn(len(lines), (2,3))
                self.assertIsNone(json.loads(lines[-1]))
                for line in lines[:-1]:
                    self.assertEqual(json.loads(line), result)

    def test_window_bindings(self) -> None:
        for library, header in [(UPSTREAM,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")]:
            if not header.exists() or (library == UPSTREAM and not UPSTREAM.exists()):
                continue
            with self.subTest(library=library.name,header=header.name):
                lines = client("cua_listing.c",header,library,("list_windows",))
                self.assertEqual(len(lines),6)
                for index,line in enumerate(lines):
                    result = json.loads(line)
                    content = result["structuredContent"]
                    if index in (2,5):
                        self.assertTrue(result["isError"])
                        self.assertEqual(content["refusal"]["code"],"permission_denied")
                        self.assertEqual(content["refusal"]["message"],"session requires its original handle"
                                         if index==2 else "public session substitution is forbidden")
                    else:
                        self.assertFalse(result.get("isError",False))
                        self.assertEqual(content["windows"],[])

    def test_activation_refusals(self) -> None:
        window = {"pid":2147483647,"window_id":4294967294}
        message = "the process is not running."
        missing = {"content":[{"type":"text","text":message}],"isError":True,
                   "structuredContent":{**window,"code":"operation_failed","effect":"none",
                   "reason":"process_not_found","refusal":{"code":"operation_failed","message":message},
                   "status":"failed"}}
        for library,header in ((UPSTREAM,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")):
            if not header.exists() or (library==UPSTREAM and not library.exists()):
                continue
            for mode in ("direct","session"):
                with self.subTest(library=library.name,header=header.name,mode=mode):
                    args = ("activate",mode,json.dumps(window),json.dumps({**window,"session":"wrong"}),
                            json.dumps({**window,"session":"frame-test"}))
                    absent,wrong,bare = map(json.loads,client("cua_frame.c",header,library,args))
                    self.assertEqual(absent,missing)
                    for denied,reason in ((wrong,"public session substitution is forbidden"),
                                          (bare,"session requires its original handle")):
                        self.assertTrue(denied["isError"])
                        self.assertEqual(denied["structuredContent"]["refusal"],
                                         {"code":"permission_denied","message":reason})
        restricted, = client("cua_frame.c",ROOT/"embedded",LIBRARY,
                             ("activate","restricted",json.dumps(window)),bounded=True)
        self.assertEqual(json.loads(restricted)["structuredContent"]["refusal"]["code"],"permission_denied")

    def test_driver(self) -> None:
        version = json.loads(subprocess.check_output([BUILD/"ferro-desktop","version"]))["data"]["version"]
        for library, header in [(UPSTREAM, PIN), (LIBRARY, PIN), (LIBRARY, ROOT/"embedded")]:
            if not header.exists() or (library == UPSTREAM and not UPSTREAM.exists()):
                continue
            with self.subTest(library=library.name,header=header.name):
                pid, meta, catalog = client("cua_sdk.c", header, library)
                self.assertEqual(json.loads(meta), {
                    "driver_version":"0.87.0" if library==UPSTREAM else version,
                    "contract_version":"0.12.0", "tools_list_schema_version":"1", "capability_version":"1",
                    "mcp_protocol_version":"2025-06-18","pid":int(pid),"embedded":True,"host_bundle_id":None})
                listing = json.loads(catalog)
                self.assertEqual(listing["schema_version"],"1")
                self.assertEqual(listing["capability_version"],"1")
                names = [item["name"] for item in listing["tools"]]
                self.assertEqual(len(names),len(set(names)))
                self.assertIn("list_windows",names)
                if library == LIBRARY:
                    self.assertEqual(set(names),{"list_apps","list_windows","get_desktop_state","set_window_frame","bring_to_front","list_sessions","get_session"})
                    frame = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
                    result = json.loads(subprocess.check_output([BUILD/"ferro-desktop","mcp","--legacy-mcp"],
                                                                 input=frame,text=True))["result"]
                    shared = [t for t in result["tools"] if t["name"] in names]
                    self.assertCountEqual(listing["tools"],shared)
                    listing_tool, = (t for t in listing["tools"] if t["name"] == "list_sessions")
                    self.assertEqual(listing_tool["capabilities"],["session.lifecycle.list"])
                    self.assertEqual(set(listing_tool["inputSchema"]["properties"]),{"cursor","limit"})


if __name__ == "__main__":
    unittest.main()
