"""Compare the CLI and both MCP profiles to CoreGraphics, without taking screenshots."""
import ctypes as c
import json
import subprocess
import unittest

from test_interop import BINARY, run_driver


class Point(c.Structure):
    _fields_ = [("x", c.c_double), ("y", c.c_double)]


class Size(c.Structure):
    _fields_ = [("width", c.c_double), ("height", c.c_double)]


class Bounds(c.Structure):
    _fields_ = [("origin", Point), ("size", Size)]


cg = c.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
cg.CGMainDisplayID.restype = c.c_uint32
cg.CGDisplayBounds.restype = Bounds
cg.CGDisplayBounds.argtypes = [c.c_uint32]
cg.CGDisplayCopyDisplayMode.argtypes = [c.c_uint32]
cg.CGDisplayCopyDisplayMode.restype = c.c_void_p
for fn in (cg.CGDisplayModeGetWidth, cg.CGDisplayModeGetPixelWidth):
    fn.argtypes = [c.c_void_p]
    fn.restype = c.c_size_t
cg.CGDisplayModeRelease.argtypes = [c.c_void_p]
cg.CGDisplayModeRelease.restype = None
cg.CGEventCreate.argtypes = [c.c_void_p]
cg.CGEventCreate.restype = c.c_void_p
cg.CGEventGetLocation.argtypes = [c.c_void_p]
cg.CGEventGetLocation.restype = Point
cg.CFRelease.argtypes = [c.c_void_p]
cg.CFRelease.restype = None


def cursor() -> tuple[int, int]:
    event = cg.CGEventCreate(None)
    if not event:
        raise RuntimeError("Missing pointer sample")
    try:
        point = cg.CGEventGetLocation(event)
        return int(point.x), int(point.y)
    finally:
        cg.CFRelease(event)


def call(name: str, args: dict[str, str], *flags: str) -> str:
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": name, "arguments": args}}
    return run_driver("mcp", *flags, stdin=json.dumps(message) + "\n")


class Displays(unittest.TestCase):
    def test_display_list(self) -> None:
        observed = json.loads(run_driver("list-displays"))
        self.assertEqual(observed["command"], "list-displays")
        ids = (c.c_uint32 * 128)()
        count = c.c_uint32()
        self.assertEqual(cg.CGGetActiveDisplayList(len(ids), ids, c.byref(count)), 0)
        primary = cg.CGMainDisplayID()
        expected = []
        for key in sorted(ids[:count.value], key=lambda i: (i != primary, i)):
            rect = cg.CGDisplayBounds(key)
            mode = cg.CGDisplayCopyDisplayMode(key)
            self.assertTrue(mode)
            try:
                scale = cg.CGDisplayModeGetPixelWidth(mode) / cg.CGDisplayModeGetWidth(mode)
            finally:
                cg.CGDisplayModeRelease(mode)
            expected.append({"id": str(key), "is_primary": key == primary, "scale": scale,
                             "bounds": {"x": rect.origin.x, "y": rect.origin.y,
                                        "width": rect.size.width, "height": rect.size.height}})
        self.assertTrue(expected)
        self.assertEqual(observed["data"], expected)
        reply = json.loads(call("desktop_list_displays", {}))["result"]
        self.assertEqual(reply["structuredContent"], observed)
        self.assertEqual(json.loads(reply["content"][0]["text"]), observed)
        self.assertIn("error", json.loads(call("desktop_list_displays", {"app": "test"})))

    def test_metadata_display(self) -> None:
        args = {"metadata_only": "display"}
        data = json.loads(run_driver("call", "get_desktop_state", json.dumps(args)))
        size = cg.CGDisplayBounds(cg.CGMainDisplayID()).size
        self.assertEqual((data["width"], data["height"]), (int(size.width), int(size.height)))
        self.assertGreater(data["scale_factor"], 0)
        text = run_driver("get_desktop_state", "--text", json.dumps(args)).strip()
        self.assertEqual(text, f"✅ Main display: {int(size.width)}x{int(size.height)} points @ {data['scale_factor']:g}x")
        for flags in ((), ("--legacy-mcp",)):
            result = json.loads(call("get_desktop_state", {**args, "session": "fixture"}, *flags))["result"]
            self.assertEqual(result["structuredContent"], data)
            self.assertEqual(result["content"], [{"type": "text", "text": text}])

    def test_metadata_pointer(self) -> None:
        for _ in range(10):
            before = cursor()
            result = json.loads(call("get_desktop_state", {"metadata_only": "pointer"}))
            after = cursor()
            self.assertIn("result", result)
            if before == after:
                x, y = after
                self.assertEqual(result["result"]["structuredContent"], {"x": x, "y": y})
                self.assertEqual(result["result"]["content"], [{"type": "text", "text": f"✅ Cursor at ({x}, {y})"}])
                return
        self.fail("No stationary pointer sample")

    def test_metadata_rejects_capture_options(self) -> None:
        for raw in ['{}', 'null', '{"metadata_only":"other"}', '{"metadata_only":1}',
                    '{"metadata_only":"display","screenshot_format":"png"}',
                    '{"metadata_only":"display","metadata_only":"pointer"}']:
            proc = subprocess.run([BINARY, "call", "get_desktop_state", raw], capture_output=True, text=True, timeout=5)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(proc.stdout, "")
            self.assertEqual(json.loads(proc.stderr)["code"], "invalid_arguments")
