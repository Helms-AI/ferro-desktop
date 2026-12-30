"""Create temporary RandR monitors only in the isolated paired Xvfb runner."""
import ctypes as c
import json
import os
import subprocess
import unittest


class MonitorInfo(c.Structure):
    _fields_ = [
        ("name", c.c_ulong), ("primary", c.c_int), ("automatic", c.c_int),
        ("output_count", c.c_int), ("x", c.c_int), ("y", c.c_int),
        ("width", c.c_int), ("height", c.c_int), ("mm_width", c.c_int),
        ("mm_height", c.c_int), ("outputs", c.POINTER(c.c_ulong)),
    ]


def read_monitors(binary: str) -> str:
    return subprocess.check_output([binary, "list-displays"], text=True, timeout=8)


@unittest.skipUnless(os.environ.get("FERRO_PRIVATE_XVFB") == "1", "Private Xvfb only")
class MonitorContract(unittest.TestCase):
    def test_primary_then_id(self) -> None:
        x = c.CDLL("libX11.so.6")
        randr = c.CDLL("libXrandr.so.2")
        x.XOpenDisplay.argtypes = [c.c_char_p]
        x.XOpenDisplay.restype = c.c_void_p
        x.XDefaultRootWindow.argtypes = [c.c_void_p]
        x.XDefaultRootWindow.restype = c.c_ulong
        x.XInternAtom.argtypes = [c.c_void_p, c.c_char_p, c.c_int]
        x.XInternAtom.restype = c.c_ulong
        x.XSync.argtypes = [c.c_void_p, c.c_int]
        x.XCloseDisplay.argtypes = [c.c_void_p]
        randr.XRRSetMonitor.argtypes = [c.c_void_p, c.c_ulong, c.POINTER(MonitorInfo)]
        randr.XRRSetMonitor.restype = None
        display = x.XOpenDisplay(None)
        self.assertTrue(display)
        self.addCleanup(x.XCloseDisplay, display)
        root = x.XDefaultRootWindow(display)
        for label, left, primary in [(b"Zulu", -300, 0), (b"Alpha", 300, 0), (b"Prime", 0, 1)]:
            atom = x.XInternAtom(display, label, 0)
            monitor = MonitorInfo(atom, primary, 0, 0, left, -100, 300, 300, 80, 80, None)
            randr.XRRSetMonitor(display, root, c.byref(monitor))
        x.XSync(display, 0)
        expected = json.loads(read_monitors(os.environ["AGENT_DESKTOP_LINUX"]))
        rows = expected["data"]
        self.assertEqual([row["id"] for row in rows], ["Prime", "Alpha", "Zulu", "screen"])
        self.assertEqual(rows[1]["bounds"]["y"], -100)
        self.assertEqual(rows[2]["bounds"]["x"], -300)
        self.assertEqual(json.loads(read_monitors(os.environ["FERRO_TEST_RUNTIME"])), expected)
        for args in ([],["--screen","0"],["--screen","2"]):
            blocked = subprocess.run([os.environ["FERRO_TEST_RUNTIME"],"screenshot",*args],
                                     capture_output=True,timeout=6)
            self.assertEqual(blocked.returncode,1)
            self.assertNotIn("data",json.loads(blocked.stdout))
            self.assertNotIn(b"iVBOR",blocked.stdout)


if __name__ == "__main__":
    unittest.main()
