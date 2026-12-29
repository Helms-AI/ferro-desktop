"""Run on a disposable Windows x64 runner with a locally owned Tk fixture."""
import ctypes
import json
from ctypes import wintypes
from pathlib import Path
import subprocess
import sys
import tkinter as tk
import unittest
from typing import TypedDict

class Rectangle(TypedDict):
    x: int
    y: int
    width: int
    height: int

class Window(TypedDict):
    id: str
    app_name: str
    process_instance: str
    title: str
    bounds: Rectangle
    pid: int
    visible: bool
    minimized: bool
    is_focused: bool

class App(TypedDict):
    pid: int
    name: str
    process_instance: str

class Inventory(TypedDict):
    apps: list[App]
    windows: list[Window]

class Windows(unittest.TestCase):
    binary = Path("plugin/runtime/ferro-desktop-windows-x86_64.exe").resolve()
    pin = Path(".build/pin/agent-desktop.exe").resolve()
    app = Path(sys.executable).name

    def cli(self, binary: Path, *args: str) -> str:
        proc = subprocess.run([binary,*args],capture_output=True,timeout=12)
        self.assertEqual(proc.returncode,0,(proc.stderr[:200],proc.stdout[:350]))
        return proc.stdout.decode("utf-8")

    def inventory(self, binary: Path) -> Inventory:
        def rows(cmd: str) -> str:
            return self.cli(binary,cmd,"--app",self.app)
        windows: list[Window] = json.loads(rows("list-windows"))["data"]
        apps: list[App] = json.loads(rows("list-apps"))["data"]["apps"]
        owned = [w for w in windows if w["pid"] == self.fixture.pid]
        self.assertEqual({w["title"] for w in owned},set(self.names))
        self.assertEqual(len(owned),2)
        process, = [a for a in apps if a["pid"] == self.fixture.pid]
        self.assertEqual(process["name"],self.app)
        for window in owned:
            self.assertRegex(window["id"],r"^w-[1-9][0-9]*$")
            self.assertTrue(window["visible"])
            self.assertFalse(window["minimized"])
            self.assertEqual(window["process_instance"],process["process_instance"])
            self.assertGreater(window["bounds"]["width"],100)
        return {"apps":[process],"windows":sorted(owned,key=lambda w:w["title"])}

    def pointer_position(self) -> tuple[int,int]:
        point = wintypes.POINT()
        self.assertTrue(self.user.GetCursorPos(ctypes.byref(point)))
        return point.x,point.y

    def setUp(self) -> None:
        self.names = ['Ferro "Catalog" café 🚀','Ferro Δεύτερο']
        self.fixture = subprocess.Popen([sys.executable,__file__,"--fixture",*self.names],stdout=subprocess.PIPE)
        self.addCleanup(self.fixture.wait,timeout=5)
        self.addCleanup(self.fixture.terminate)
        assert self.fixture.stdout
        self.assertEqual(self.fixture.stdout.readline().strip(),b"ready")
        self.user = ctypes.WinDLL("user32")
        self.user.GetForegroundWindow.restype = ctypes.c_void_p
        self.foreground = self.user.GetForegroundWindow()
        self.pointer = self.pointer_position()

    def tearDown(self) -> None:
        self.assertEqual(self.pointer,self.pointer_position())
        self.assertEqual(self.foreground,self.user.GetForegroundWindow())

    def test_inventory(self) -> None:
        expected = self.inventory(self.pin)
        self.assertEqual(self.inventory(self.binary), expected)
        alias = Path(self.app).stem.upper()
        for binary in (self.pin,self.binary):
            rows: list[Window] = json.loads(self.cli(binary,"list-windows","--app",alias))["data"]
            selected = [w for w in rows if w["pid"] == self.fixture.pid]
            self.assertEqual(sorted(selected,key=lambda w:w["title"]),expected["windows"])
        self.assertEqual(json.loads(self.cli(self.binary,"list-windows","--app","NoSuchFerroWindow.exe"))["data"],[])
        self.assertEqual(subprocess.run([self.binary,"list-apps","--unknown"],timeout=8).returncode,2)

    def test_mcp(self) -> None:
        version = json.loads(self.cli(self.binary,"version"))["data"]
        self.assertEqual(version,{"os":"windows","target":"x86_64","version":"0.29.0"})
        manual = json.loads(self.cli(self.binary,"help","--json"))
        self.assertEqual(manual["platform"],"windows-x86_64")
        self.assertIn("--app",self.cli(self.binary,"list-windows","--help"))
        config = json.loads(Path("plugin/mcp.windows.json").read_text())["mcpServers"]["ferro-desktop"]
        command = (Path("plugin")/config["command"]).resolve()
        self.assertEqual(command,self.binary)
        self.assertEqual(config["args"],["mcp"])
        with subprocess.Popen([command,*config["args"]],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
            assert proc.stdin and proc.stdout
            def call(method: str, params: str = "{}") -> bytes:
                assert proc.stdin and proc.stdout
                msg = {"jsonrpc":"2.0","id":"α","method":method,"params":json.loads(params)}
                proc.stdin.write(json.dumps(msg,ensure_ascii=False).encode()+b"\n")
                proc.stdin.flush()
                line = proc.stdout.readline()
                self.assertEqual(json.loads(line)["id"],"α")
                return line
            try:
                self.assertEqual(json.loads(call("initialize"))["result"]["serverInfo"]["version"],version["version"])
                tools = json.loads(call("tools/list"))["result"]["tools"]
                self.assertEqual({t["name"] for t in tools},{"desktop_version","desktop_list_windows","desktop_list_apps"})
                for command in ("list-apps","list-windows"):
                    name = "desktop_"+command.replace("-","_")
                    query = json.dumps({"name":name,"arguments":{"app":self.app}})
                    result = json.loads(call("tools/call",query))["result"]
                    self.assertFalse(result["isError"])
                    self.assertEqual(result["structuredContent"],json.loads(self.cli(self.binary,command,"--app",self.app)))
                for bad in ('{"app":42}','{"extra":true}','{"app":""}'):
                    params = '{"name":"desktop_list_windows","arguments":'+bad+'}'
                    self.assertEqual(json.loads(call("tools/call",params))["error"]["code"],-32602)
            finally:
                proc.stdin.close()
                proc.wait(timeout=6)
        self.assertEqual(proc.returncode,0)

if __name__ == "__main__":
    if sys.argv[1:2]==["--fixture"]:
        root = tk.Tk()
        for index,item in enumerate((root,tk.Toplevel(root))):
            item.title(sys.argv[2+index])
            item.geometry(f"270x140+{32+index*300}+50")
        hidden = tk.Toplevel(root)
        hidden.title("Hidden fixture")
        hidden.withdraw()
        palette = tk.Toplevel(root)
        palette.title("Tool fixture")
        palette.attributes("-toolwindow",True)
        root.after(300,lambda: print("ready",flush=True))
        root.mainloop()
    else:
        unittest.main()
