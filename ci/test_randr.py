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
    def monitor_connection(self) -> tuple[c.CDLL,c.CDLL,int,int]:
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
        return x,randr,display,root

    def test_primary_then_id(self) -> None:
        x,randr,display,root = self.monitor_connection()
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


    def test_screen_by_index(self) -> None:
        import base64
        import tempfile
        import gi
        gi.require_version("GdkPixbuf","2.0")
        from gi.repository import GdkPixbuf
        x,randr,display,root = self.monitor_connection()
        x.XCreateSimpleWindow.argtypes = [c.c_void_p,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_uint,c.c_ulong,c.c_ulong]
        x.XCreateSimpleWindow.restype = c.c_ulong
        x.XMapWindow.argtypes = [c.c_void_p,c.c_ulong]
        for label,left,width,primary,color in [(b"Right",300,120,1,0xee4422),(b"Left",10,160,0,0x1155bb)]:
            atom = x.XInternAtom(display,label,0)
            monitor = MonitorInfo(atom,primary,0,0,left,30,width,100,50,40,None)
            randr.XRRSetMonitor(display,root,c.byref(monitor))
            window = x.XCreateSimpleWindow(display,root,left,30,width,100,0,0,color)
            x.XMapWindow(display,window)
        x.XSync(display,0)
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            for binary in (os.environ["AGENT_DESKTOP_LINUX"],os.environ["FERRO_TEST_RUNTIME"]):
                rows = json.loads(read_monitors(binary))["data"]
                self.assertEqual([m["id"] for m in rows],["Right","Left","screen"])
                for flags,width,color in [([],120,"ee4422"),(["--screen","0"],120,"ee4422"),(["--screen","1"],160,"1155bb")]:
                    with self.subTest(binary=binary,flags=flags):
                        raw = subprocess.check_output([binary,"screenshot",*flags],env=env,timeout=8)
                        data = json.loads(raw)["data"]
                        self.assertEqual((data["width"],data["height"]),(width,100))
                        loader = GdkPixbuf.PixbufLoader.new_with_type("png")
                        loader.write(base64.b64decode(data["data"],validate=True))
                        loader.close()
                        image = loader.get_pixbuf()
                        self.assertEqual((image.get_width(),image.get_height()),(width,100))
                        self.assertTrue(bytes(image.get_pixels())==bytes.fromhex(color)*width*100)

if __name__ == "__main__":
    unittest.main()
