"""Only capture the explicitly identified, overlapping background test windows."""
import base64
import json
import os
from pathlib import Path
import select
import selectors
import stat
import subprocess
import tempfile
import time
from typing import TypedDict
import unittest

from fixture_app import Fixture, build_fixture
from test_interop import BINARY, run_driver


class Window(TypedDict):
    id: str
    pid: int
    title: str
    app_name: str
    process_instance: str
    bounds: dict[str, float]


APP = "FerroCaptureFixture"


def sample(bundle: Path, image: bytes) -> tuple[int, int, str]:
    values = subprocess.check_output([bundle / "Contents/MacOS" / APP, "--sample"],
                                     input=image, timeout=6).decode().split()
    red, green, blue = map(float, values[2:])
    color = "Red" if red > 0.8 and blue < 0.25 else "Blue" if blue > 0.8 and red < 0.25 else "Other"
    return int(values[0]), int(values[1]), color if green < 0.35 else "Other"


def windows(owner: Fixture) -> dict[str, Window]:
    rows: list[Window] = json.loads(run_driver("list-windows", "--app", APP))["data"]
    if len(rows) != 2 or any(row["pid"] != owner.pid for row in rows):
        raise AssertionError("Fixture process did not uniquely own both windows")
    return {row["title"]: row for row in rows}


def rpc(tool: str, args: dict[str, str | int], *flags: str) -> str:
    frame = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}
    return run_driver("mcp", *flags, stdin=json.dumps(frame) + "\n")


class Capture(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture(APP, "tests/fixtures/Capture.swift")

    def setUp(self) -> None:
        self.owner = Fixture(self.bundle)
        self.addCleanup(self.owner.close)
        self.assertEqual(self.owner.stdout.readline(), "ready active=false\n")
        self.rows = windows(self.owner)
        self.red = self.rows["Red"]["id"]
        temp = tempfile.TemporaryDirectory(dir=".build")
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name).resolve()

    def test_capture_inline(self) -> None:
        for title, row in self.rows.items():
            result = json.loads(run_driver("screenshot", "--app", APP, "--window-id", row["id"]))
            self.assertEqual(result["command"], "screenshot")
            data = result["data"]
            self.assertEqual(data["format"], "png")
            content = base64.b64decode(data["data"], validate=True)
            self.assertTrue(content.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(sample(self.bundle, content), (data["width"], data["height"], title))
            self.assertGreater(data["width"], row["bounds"]["width"] * data["scale_factor"])

    def test_capture_mcp(self) -> None:
        response = json.loads(rpc("desktop_screenshot", {"window_id": self.red}))
        self.assertIn("result", response)
        result = response["result"]
        self.assertFalse(result["isError"])
        text, image = result["content"]
        self.assertEqual(image["type"], "image")
        self.assertEqual(image["mimeType"], "image/png")
        meta = result["structuredContent"]
        self.assertEqual(json.loads(text["text"]), meta)
        self.assertNotIn("data", meta["data"])
        self.assertEqual(sample(self.bundle, base64.b64decode(image["data"], validate=True)),
                         (meta["data"]["width"], meta["data"]["height"], "Red"))

    def test_capture_files(self) -> None:
        path = self.directory / "new" / "test Ω.png"
        output = json.loads(run_driver("screenshot", str(path), "--window-id", self.red))["data"]
        self.assertEqual(output["path"], str(path))
        self.assertNotIn("data", output)
        self.assertEqual(sample(self.bundle, path.read_bytes())[2], "Red")
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        before = path.stat().st_ino
        reply = json.loads(rpc("desktop_screenshot", {"app": APP, "window_id": self.rows["Blue"]["id"],
                                                      "output_path": str(path)}))["result"]
        self.assertEqual(len(reply["content"]), 1)
        self.assertEqual(reply["structuredContent"]["data"]["path"], str(path))
        self.assertNotEqual(path.stat().st_ino, before)
        self.assertEqual(sample(self.bundle, path.read_bytes())[2], "Blue")
        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_capture_errors(self) -> None:
        dest = self.directory / "test.png"
        preserved = self.directory / "unchanged"
        preserved.write_bytes(b"keep")
        dest.symlink_to(preserved)
        for args, expected in [(("--window-id", self.red, str(dest)), "INVALID_ARGS"),
                               (("--app", APP), "AMBIGUOUS_TARGET"),
                               (("--app", APP, "--window-id", "w-0"), "WINDOW_NOT_FOUND"),
                               (("--app", "MissingFerroFixture", "--window-id", self.red), "APP_NOT_FOUND"),
                               (("--screen", "0", "--window-id", self.red), "INVALID_ARGS"),
                               (("--screen", "4294967295"), "INVALID_ARGS"),
                               (("--screen", "-1"), "INVALID_ARGS"),
                               (("--window-id", "invalid"), "INVALID_ARGS")]:
            proc = subprocess.run([BINARY, "screenshot", *args], capture_output=True, text=True, timeout=5)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stdout)["error"]["code"], expected)
            self.assertNotIn("iVBOR", proc.stdout)
        self.assertTrue(dest.is_symlink())
        self.assertEqual(preserved.read_bytes(), b"keep")
        for bad in ({"window_id": self.red, "screen": 0}, {"screen": "0"}, {"app": ""}, {"extra": "test"}):
            self.assertIn("error", json.loads(rpc("desktop_screenshot", bad)))

    def test_saved_image_limit(self) -> None:
        env = {"HOME": str(self.directory), "PATH": os.defpath}
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": "set_config", "arguments": {"max_image_dimension": 144}}}
        response = subprocess.check_output([BINARY, "mcp", "--legacy-mcp"], env=env, text=True,
                                           input=json.dumps(request) + "\n", timeout=8)
        self.assertEqual(json.loads(response)["result"]["structuredContent"]["max_image_dimension"], 144)
        for limit in (None, 192, None):
            args = {"pid": self.owner.pid, "window_id": int(self.red[2:]),
                    "include_accessibility_tree": False, "include_screenshot": True}
            if limit is not None:
                args["max_image_dimension"] = limit
            result = subprocess.check_output([BINARY, "call", "get_window_state", json.dumps(args)],
                                             env=env, timeout=8)
            image = base64.b64decode(json.loads(result)["screenshot_png_b64"], validate=True)
            width, height, color = sample(self.bundle, image)
            self.assertEqual((max(width, height), color), (limit or 144, "Red"))

    def test_session_image_limit(self) -> None:
        target={"pid":self.owner.pid,"window_id":int(self.red[2:]),
                "include_accessibility_tree":False,"include_screenshot":True}
        calls=[("set_config",{"session":"small","max_image_dimension":128}),
               ("get_window_state",{**target,"session":"small"}),
               ("get_window_state",{**target,"session":"small","max_image_dimension":160}),
               ("get_window_state",{**target,"session":"other"})]
        frames="".join(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
                "params":{"name":name,"arguments":args}})+"\n" for i,(name,args) in enumerate(calls))
        results=[json.loads(line)["result"] for line in run_driver("mcp","--legacy-mcp",stdin=frames).splitlines()]
        self.assertEqual(results[0]["structuredContent"]["max_image_dimension"],128)
        for row,expected in zip(results[1:],(128,160,None),strict=True):
            width,height,color=sample(self.bundle,base64.b64decode(row["content"][0]["data"],validate=True))
            self.assertEqual(color,"Red")
            self.assertEqual(row["structuredContent"]["screenshot_width"],width)
            if expected is None:
                self.assertGreater(width,160)
            else:
                self.assertEqual(max(width,height),expected)

    def monitor_children(self, pid: int) -> select.kqueue:
        # A packaged launcher runs uname and dirname before exec. Observe
        # the native process from before delivery through the capture.
        with BINARY.open("rb") as binary:
            launcher = binary.read(2) == b"#!"
        if launcher:
            deadline = time.monotonic()+3
            while time.monotonic() < deadline:
                command = subprocess.check_output(["ps","-p",str(pid),"-o","comm="],text=True,timeout=2)
                if Path(command.strip()).name == "ferro-desktop-macos-arm64":
                    break
                time.sleep(0.01)
            else:
                self.fail("Packaged launcher did not enter the native runtime")
        queue = select.kqueue()
        self.addCleanup(queue.close)
        event = select.kevent(pid,filter=select.KQ_FILTER_PROC,flags=select.KQ_EV_ADD,
                              fflags=select.KQ_NOTE_FORK)
        queue.control([event],0)
        return queue

    def test_in_process_capture(self) -> None:
        args = {"pid":self.owner.pid,"window_id":int(self.red[2:]),"include_accessibility_tree":False,
                "max_image_dimension":160,"screenshot_format":"jpeg"}
        env = {**os.environ,"CUA_DRIVER_DISABLE_SCREENCAPTURE":"1"}
        with subprocess.Popen([BINARY,"call","get_window_state"],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env=env) as proc:
            queue = self.monitor_children(proc.pid)
            output,_ = proc.communicate(json.dumps(args),timeout=5)
            self.assertEqual(proc.returncode,0)
            self.assertEqual(json.loads(output)["screenshot_mime_type"],"image/jpeg")
            self.assertFalse(any(e.fflags & select.KQ_NOTE_FORK for e in queue.control([],4,0)))

    def test_window_mcp_clients(self) -> None:
        args: dict[str,str | int] = {"pid":self.owner.pid,"window_id":int(self.red[2:]),
                                    "include_accessibility_tree":False,"max_image_dimension":160,
                                    "screenshot_format":"jpeg"}
        env = {**os.environ,"CUA_DRIVER_DISABLE_SCREENCAPTURE":"1"}
        with subprocess.Popen([BINARY,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env) as server:
            assert server.stdin and server.stdout
            try:
                queue = self.monitor_children(server.pid)
                message = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                    "name":"get_window_state","arguments":args}}
                server.stdin.write(json.dumps(message).encode()+b"\n")
                server.stdin.flush()
                with selectors.DefaultSelector() as selector:
                    selector.register(server.stdout,selectors.EVENT_READ)
                    self.assertTrue(selector.select(5))
                first = json.loads(server.stdout.readline())["result"]
                self.assertFalse(any(e.fflags & select.KQ_NOTE_FORK for e in queue.control([],4,0)))
                self.assertEqual(first["content"][0]["mimeType"],"image/jpeg")
                for flags in ((),("--legacy-mcp",)):
                    with self.subTest(flags=flags):
                        with subprocess.Popen([BINARY,"mcp",*flags],stdin=subprocess.PIPE,
                                              stdout=subprocess.PIPE,text=True) as client:
                            try:
                                output,_ = client.communicate(json.dumps(message)+"\n",timeout=5)
                            except subprocess.TimeoutExpired:
                                client.kill()
                                raise
                            self.assertEqual(client.returncode,0)
                            reply = json.loads(output)["result"]
                        root = Path(subprocess.check_output(["getconf","DARWIN_USER_TEMP_DIR"],text=True).strip())
                        self.assertFalse(list(root.glob(f"ferro-window-{client.pid}-*")))
                        self.assertFalse(reply.get("isError"))
                        image = reply["content"][0]
                        self.assertEqual(image["mimeType"],"image/jpeg")
                        self.assertEqual(sample(self.bundle,base64.b64decode(image["data"],validate=True))[2],"Red")
            finally:
                server.stdin.close()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    raise

    def test_window_concurrent(self) -> None:
        args: dict[str,str | int] = {"pid":self.owner.pid,"window_id":int(self.red[2:]),
                                    "include_accessibility_tree":False,"max_image_dimension":160,
                                    "screenshot_format":"jpeg"}
        env = {**os.environ,"CUA_DRIVER_DISABLE_SCREENCAPTURE":"1"}
        with subprocess.Popen([BINARY,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env) as server:
            assert server.stdin and server.stdout
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(server.stdout,selectors.EVENT_READ)
                    for index in (1,2):
                        request = {"jsonrpc":"2.0","id":index,"method":"tools/call","params":{
                            "name":"get_window_state","arguments":args}}
                        server.stdin.write(json.dumps(request).encode()+b"\n")
                        server.stdin.flush()
                        self.assertTrue(selector.select(5))
                        reply = json.loads(server.stdout.readline())
                        self.assertEqual(reply["id"],index)
                        self.assertEqual(reply["result"]["content"][0]["mimeType"],"image/jpeg")
                        if index == 1:
                            with subprocess.Popen([BINARY,"call","get_window_state",json.dumps(args)],
                                                  stdout=subprocess.PIPE,text=True) as client:
                                try:
                                    output,_ = client.communicate(timeout=5)
                                except subprocess.TimeoutExpired:
                                    client.kill()
                                    raise
                                self.assertEqual(client.returncode,0)
                                result = json.loads(output)
                            root = Path(subprocess.check_output(["getconf","DARWIN_USER_TEMP_DIR"],text=True).strip())
                            self.assertFalse(list(root.glob(f"ferro-window-{client.pid}-*")))
                            self.assertEqual(result["screenshot_mime_type"],"image/jpeg")
                            self.assertEqual(sample(self.bundle,base64.b64decode(
                                result["screenshot_png_b64"],validate=True))[2],"Red")
            finally:
                server.stdin.close()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    raise

    def test_window_jpeg(self) -> None:
        args: dict[str, str | int] = {"pid": self.owner.pid, "window_id": int(self.red[2:]),
                                      "include_accessibility_tree": False, "max_image_dimension": 160,
                                      "screenshot_format": "jpeg"}
        def quantization(image: bytes) -> bytes:
            self.assertTrue(image.startswith(b"\xff\xd8"))
            self.assertTrue(image.endswith(b"\xff\xd9"))
            start = image.index(b"\xff\xdb") + 2
            return image[start:start + int.from_bytes(image[start:start + 2], "big")]

        result = json.loads(run_driver("call", "get_window_state", json.dumps(args)))
        self.assertEqual(result["screenshot_mime_type"], "image/jpeg")
        self.assertNotIn("capture_id", result)
        default = base64.b64decode(result["screenshot_png_b64"], validate=True)
        width, height, color = sample(self.bundle, default)
        self.assertEqual((max(width, height), color), (160, "Red"))
        self.assertEqual((result["screenshot_width"], result["screenshot_height"]), (width, height))
        for flags in ((), ("--legacy-mcp",)):
            reply = json.loads(rpc("get_window_state", {"screenshot_quality": 85, **args}, *flags))["result"]
            image, _ = reply["content"]
            self.assertEqual(image["mimeType"], "image/jpeg")
            self.assertEqual(reply["structuredContent"]["screenshot_mime_type"], "image/jpeg")
            self.assertEqual(quantization(base64.b64decode(image["data"], validate=True)), quantization(default))
        path = self.directory / "window.jpg"
        reply = json.loads(rpc("get_window_state", {**args, "screenshot_quality": 15,
                               "screenshot_out_file": str(path), "include_screenshot": False}))["result"]
        self.assertEqual([item["type"] for item in reply["content"]], ["text"])
        self.assertEqual(reply["structuredContent"]["screenshot_file_path"], str(path))
        self.assertNotEqual(quantization(path.read_bytes()), quantization(default))
        self.assertEqual(sample(self.bundle, path.read_bytes())[2], "Red")

    def test_window_encoding_errors(self) -> None:
        path = self.directory / "rejected.jpg"
        for options in ({"screenshot_quality": 50}, {"screenshot_format": "png", "screenshot_quality": 85},
                        *({"screenshot_format": "jpeg", "screenshot_quality": q} for q in (0, 96, True, "85"))):
            result = json.loads(rpc("get_window_state", {**options, "pid": self.owner.pid,
                                "window_id": int(self.red[2:]), "screenshot_out_file": str(path)}))["result"]
            self.assertTrue(result["isError"])
            self.assertFalse(path.exists())

    def test_capture_cua_window(self) -> None:
        key = int(self.red[2:])
        args = {"pid": self.owner.pid, "window_id": key, "include_accessibility_tree": False,
                "include_screenshot": True, "screenshot_format": "png"}
        data = json.loads(run_driver("call", "get_window_state", json.dumps(args)))
        self.assertEqual((data["window_id"], data["pid"], data["window_title"]), (key, self.owner.pid, "Red"))
        self.assertEqual(data["coordinate_frame"], "window")
        self.assertEqual(data["window_bounds"], self.rows["Red"]["bounds"])
        self.assertTrue(data["screenshot_frame_valid"])
        w, h, color = sample(self.bundle, base64.b64decode(data["screenshot_png_b64"], validate=True))
        self.assertEqual(color, "Red")
        self.assertEqual(data["coordinate_space"], {"width": w, "height": h})
        self.assertEqual(w, data["window_bounds"]["width"] * data["screenshot_scale"])
        self.assertEqual(h, data["window_bounds"]["height"] * data["screenshot_scale"])
        for flags in ((), ("--legacy-mcp",)):
            result = json.loads(rpc("get_window_state", {**args, "max_image_dimension": 160}, *flags))["result"]
            image, text = result["content"]
            self.assertEqual(image["mimeType"], "image/png")
            meta = result["structuredContent"]
            self.assertNotIn("screenshot_png_b64", meta)
            self.assertEqual(meta["screenshot_original_width"], w)
            self.assertEqual(meta["screenshot_original_height"], h)
            self.assertAlmostEqual(meta["frame_scale"], 160 / w)
            self.assertEqual(meta["screenshot_width"], 160)
            self.assertEqual(sample(self.bundle, base64.b64decode(image["data"], validate=True)),
                             (160, round(160 * h / w), "Red"))
            self.assertIn(meta["capture_id"], text["text"])
            self.assertNotEqual(meta["capture_id"], data["capture_id"])

    def test_text_only_tree(self) -> None:
        base = {"pid":self.owner.pid,"window_id":int(self.red[2:])}
        for extra in ({},{"include_screenshot":True},{"include_screenshot":False}):
            reply = json.loads(rpc("get_window_state",{**base,**extra},"--text-only"))["result"]
            self.assertEqual([block["type"] for block in reply["content"]],["text"])
            meta = reply["structuredContent"]
            self.assertIn('AXWindow "Red"',meta["tree_markdown"])
            self.assertIn("snapshot_id",meta)
            self.assertNotIn("capture_id",meta)
            self.assertNotIn("screenshot_png_b64",meta)
        failed = json.loads(rpc("get_window_state",{**base,"include_screenshot":True,
                            "include_accessibility_tree":False},"--text-only"))["result"]
        self.assertTrue(failed["isError"])
        self.assertEqual([block["type"] for block in failed["content"]],["text"])

    def test_text_only_explicit_file(self) -> None:
        path = self.directory / "explicit.png"
        args = {"pid":self.owner.pid,"window_id":int(self.red[2:]),"include_screenshot":True,
                "include_accessibility_tree":False,"screenshot_out_file":str(path)}
        reply = json.loads(rpc("get_window_state",args,"--text-only"))["result"]
        self.assertEqual([block["type"] for block in reply["content"]],["text"])
        self.assertNotIn("screenshot_png_b64",reply["structuredContent"])
        self.assertFalse(reply.get("isError"),str(reply["content"])[:240])
        self.assertEqual(reply["structuredContent"]["screenshot_file_path"],str(path))
        self.assertEqual(sample(self.bundle,path.read_bytes())[2],"Red")

    def test_cua_tree_default(self) -> None:
        args = {"pid": self.owner.pid, "window_id": int(self.red[2:])}
        reply = json.loads(rpc("get_window_state", args, "--legacy-mcp"))["result"]
        self.assertFalse(reply.get("isError"), reply["content"][-1]["text"][:130])
        image, text = reply["content"]
        self.assertEqual(sample(self.bundle, base64.b64decode(image["data"], validate=True))[2], "Red")
        meta = reply["structuredContent"]
        self.assertIn('AXWindow "Red"', meta["tree_markdown"])
        self.assertNotIn("Blue", text["text"])
        for key in ("snapshot_id", "capture_id"):
            self.assertIn(meta[key], text["text"])

    def test_capture_cua_destination(self) -> None:
        args = {"pid": self.owner.pid, "window_id": int(self.red[2:]), "include_accessibility_tree": False}
        path = self.directory / "capture.png"
        result = json.loads(run_driver("call", "get_window_state", json.dumps(args), "--screenshot-out-file", str(path)))
        self.assertNotIn("screenshot_png_b64", result)
        self.assertEqual(sample(self.bundle, path.read_bytes())[2], "Red")
        reply = json.loads(rpc("get_window_state", {**args, "screenshot_out_file": str(path),
                                                    "include_screenshot": False}))["result"]
        self.assertEqual(reply["structuredContent"]["screenshot_file_path"], str(path))
        self.assertEqual([item["type"] for item in reply["content"]], ["text"])
        self.assertEqual(sample(self.bundle, path.read_bytes())[2], "Red")

    def test_capture_cua_rejects_wrong_process_and_options(self) -> None:
        args = {"pid": self.owner.pid, "window_id": int(self.red[2:]), "include_accessibility_tree": False}
        for overrides in ({"pid": 1}, {"pid": 0}, {"pid": True}, {"window_id": 0}, {"include_screenshot": False},
                          {"include_accessibility_tree": "true"}, {"tree_format": "bad"}, {"screenshot_format": "bad"}, {"extra": 1}):
            result = json.loads(rpc("get_window_state", {**args, **overrides}))["result"]
            self.assertTrue(result["isError"])
            self.assertNotIn("screenshot_width", result["structuredContent"])
            self.assertFalse(any(block["type"] == "image" for block in result["content"]))

    def test_capture_repeat_mcp(self) -> None:
        with subprocess.Popen([BINARY, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
            assert server.stdin and server.stdout
            def rss() -> int:
                return int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(server.pid)]))

            baseline = 0
            for i in range(44):
                server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {
                    "name": "desktop_screenshot", "arguments": {"window_id": self.red}}}) + "\n")
                server.stdin.flush()
                response = json.loads(server.stdout.readline())
                self.assertEqual(response["id"], i)
                self.assertEqual(response["result"]["content"][1]["mimeType"], "image/png")
                if i == 3:
                    baseline = rss()
            self.assertLess(rss() - baseline, 8192, "Repeated PNG frames retained too much memory")
