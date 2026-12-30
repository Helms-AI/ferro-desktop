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
                    self.assertEqual(set(names),{"list_apps","list_windows","get_desktop_state","set_window_frame"})
                    frame = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
                    result = json.loads(subprocess.check_output([BUILD/"ferro-desktop","mcp","--legacy-mcp"],
                                                                 input=frame,text=True))["result"]
                    self.assertEqual(listing["tools"],[t for t in result["tools"] if t["name"] in names])


if __name__ == "__main__":
    unittest.main()
