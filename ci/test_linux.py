"""Run only in a private D-Bus and Xvfb session with no host desktop mounts."""
from pathlib import Path
import json
import os
import selectors
import shutil
import subprocess
import sys
import tempfile
import unittest

class LinuxDesktop(unittest.TestCase):
    bin: Path
    fixture: Path
    app: subprocess.Popen[str]

    @classmethod
    def setUpClass(cls) -> None:
        stage = tempfile.TemporaryDirectory()
        cls.addClassCleanup(stage.cleanup)
        cls.bin = Path(stage.name)/"ferro-desktop"
        cls.fixture = Path(stage.name)/"FerroLinuxFixture"
        shutil.copy(sys.executable,cls.fixture)
        installed = os.environ.get("FERRO_TEST_RUNTIME")
        if installed:
            cls.bin = Path(installed).resolve()
        else:
            subprocess.run(["sh","ci/build-linux.sh",cls.bin],check=True,timeout=40)

    def setUp(self) -> None:
        self.app = subprocess.Popen([self.fixture,"tests/fixtures/atspi_app.py"],stdout=subprocess.PIPE,text=True)
        self.addCleanup(self.app.communicate, timeout=5)
        self.addCleanup(self.app.terminate)
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(5))
        self.assertEqual(self.app.stdout.readline().strip(),"ready")

    def cli(self,*args: str) -> str:
        return subprocess.check_output([self.bin,*args],text=True,timeout=8)

    def test_offline_help(self) -> None:
        env = {"PATH":"/usr/bin:/bin"}
        raw = subprocess.check_output([self.bin,"help","--json"],env=env,text=True,timeout=3)
        catalog = json.loads(raw)
        self.assertEqual(catalog["platform"],"linux-aarch64")
        self.assertNotIn("macOS",raw)
        self.assertNotIn("Cua",raw)
        self.assertIn("AT-SPI",self.cli("--help"))
        self.assertEqual(self.cli("version"),self.cli("--version"))
        request = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        reply = subprocess.check_output([self.bin,"mcp"],input=request,text=True,env=env,timeout=3)
        live = {t["name"]:t["inputSchema"] for t in json.loads(reply)["result"]["tools"]}
        pages = {p["mcp_tool"]:p for p in catalog["commands"] if p["mcp_tool"]}
        self.assertEqual({k:v["input_schema"] for k,v in pages.items()},live)
        self.assertTrue(pages["desktop_click"]["mutates_ui"])
        self.assertFalse(pages["desktop_snapshot"]["mutates_ui"])
        self.assertFalse(any(p["may_capture_pixels"] for p in catalog["commands"]))
        self.assertIn("AT-SPI",self.cli("snapshot","--help"))
        self.assertIn("MCP only",pages["desktop_click"]["usage"])
        self.assertIn("unsafe",catalog["retry"])

    def test_no_bus(self) -> None:
        env = {"PATH":"/usr/bin:/bin","DBUS_SESSION_BUS_ADDRESS":"unix:path=/missing-session",
               "AT_SPI_BUS_ADDRESS":"unix:path=/missing-accessibility"}
        result = subprocess.run([self.bin,"list-apps"],capture_output=True,text=True,env=env,timeout=5)
        self.assertEqual(result.returncode,1,result.stderr[:200])
        self.assertEqual(json.loads(result.stdout)["error"]["code"],"PERM_DENIED")

    def test_invalid(self) -> None:
        for args in (["snapshot","--app",""],["list-apps","--app",""],["click","@e1"]):
            result = subprocess.run([self.bin,*args],capture_output=True,text=True,timeout=5)
            self.assertEqual(result.returncode,2)
            self.assertIn("--help",result.stderr)
        frames = [json.dumps({"jsonrpc":"2.0","method":"tools/call","id":1,
            "params":{"name":"desktop_click","arguments":bad}}) for bad in [None,True,[],{},{"ref_id":2},{"ref_id":"@e1","extra":""}]]
        response = subprocess.check_output([self.bin,"mcp"],input="\n".join(frames)+"\n",text=True,timeout=5)
        self.assertEqual([json.loads(line)["error"]["code"] for line in response.splitlines()],[-32602]*len(frames))

    def test_inventory(self) -> None:
        version = json.loads(self.cli("version"))["data"]
        self.assertEqual((version["os"],version["target"]),("linux","aarch64"))
        apps = json.loads(self.cli("list-apps","--app","ferrolinux"))
        item, = apps["data"]["apps"]
        self.assertEqual(item["name"],"FerroLinuxFixture")
        self.assertEqual(item["pid"],self.app.pid)
        boot = Path("/proc/sys/kernel/random/boot_id").read_text()[:8]
        start = Path(f"/proc/{self.app.pid}/stat").read_text().rsplit(")",1)[1].split()[19]
        self.assertEqual(item["process_instance"],f"{boot}:{start}")
        self.assertEqual(item["presentation"],"foreground")
        self.assertEqual(json.loads(self.cli("list-apps","--app","AbsentFixture"))["data"]["apps"],[])
        frames = ['{"jsonrpc":"2.0","id":1,"method":"tools/list"}',
                  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"desktop_list_apps","arguments":{"app":"FerroLinuxFixture"}}}']
        raw = subprocess.check_output([self.bin,"mcp"],input="\n".join(frames)+"\n",text=True,timeout=8)
        catalog, result = map(json.loads,raw.splitlines())
        self.assertIn("desktop_list_apps",[t["name"] for t in catalog["result"]["tools"]])
        self.assertEqual(result["result"]["structuredContent"],apps)

    def test_click(self) -> None:
        client = subprocess.Popen([self.bin,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        self.addCleanup(client.communicate,timeout=5)
        self.addCleanup(client.terminate)
        def send(name: str,key: str,value: str) -> str:
            assert client.stdin and client.stdout
            client.stdin.write(json.dumps({"jsonrpc":"2.0","id":3,"method":"tools/call",
                "params":{"name":name,"arguments":{key:value}}})+"\n")
            client.stdin.flush()
            with selectors.DefaultSelector() as ready:
                ready.register(client.stdout,selectors.EVENT_READ)
                self.assertTrue(ready.select(5))
            line = client.stdout.readline()
            self.assertNotIn("never-return-this",line)
            self.assertIn("structuredContent",line)
            return line
        def snap() -> str:
            data = json.loads(send("desktop_snapshot","app","FerroLinuxFixture"))["result"]["structuredContent"]["data"]
            return "@"+data["snapshot_id"]+":e"
        old = snap()
        current = snap()
        self.assertNotEqual(old,current)
        for token,code in [(old+"1","SNAPSHOT_NOT_FOUND"),(current+"2","ELEMENT_DISABLED"),(current+"3","STALE_REF")]:
            result = json.loads(send("desktop_click","ref_id",token))["result"]
            self.assertTrue(result["isError"])
            self.assertEqual(result["structuredContent"]["error"]["code"],code)
        result = json.loads(send("desktop_click","ref_id",current+"1"))["result"]
        self.assertFalse(result["isError"])
        self.assertEqual(result["structuredContent"]["data"]["disposition"]["retry"],"unsafe")
        assert self.app.stdout
        with selectors.DefaultSelector() as ready:
            ready.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(ready.select(3))
            self.assertEqual(self.app.stdout.readline().strip(),"Search café")
            self.assertFalse(ready.select(0.15))
        changed = json.loads(send("desktop_click","ref_id",current+"1"))["result"]
        self.assertTrue(changed["isError"])
        self.assertEqual(changed["structuredContent"]["error"]["code"],"STALE_REF")

    @unittest.skipUnless(os.environ.get("AGENT_DESKTOP_LINUX"),"Requires the pinned Linux binary and an X11 window manager")
    def test_pinned(self) -> None:
        pin = os.environ["AGENT_DESKTOP_LINUX"]
        args = ["--app","FerroLinuxFixture"]
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ,"AGENT_DESKTOP_HOME":home,"DO_NOT_TRACK":"1"}
            for command in ("list-apps","snapshot"):
                upstream = subprocess.check_output([pin,command,*args],text=True,env=env,timeout=8)
                expected = json.loads(upstream)["data"]
                actual = json.loads(self.cli(command,*args))["data"]
                if command=="list-apps":
                    self.assertEqual(actual,expected)
                    continue
                for key in ("app","window","complete"):
                    self.assertEqual(actual[key],expected[key])
                queue = [(actual["tree"],expected["tree"])]
                while queue:
                    node,other = queue.pop()
                    for key in ("role","name","states"):
                        self.assertEqual(node.get(key),other.get(key))
                    if other["role"]=="button":
                        self.assertIn("Click",other["available_actions"])
                        self.assertIn("Click",node["available_actions"])
                        self.assertEqual(node["ref_id"].split(":")[1],other["ref_id"].split(":")[1])
                    queue.extend(zip(node.get("children",[]),other.get("children",[]),strict=True))

    def test_tree(self) -> None:
        raw = self.cli("snapshot","--app","FerroLinuxFixture")
        self.assertNotIn("never-return-this",raw)
        data = json.loads(raw)["data"]
        self.assertEqual(data["app"],"FerroLinuxFixture")
        self.assertEqual(data["window"]["title"],'Catalog "A" • café')
        self.assertRegex(data["window"]["id"],r"^w-\d+\.\d+-org-a11y-atspi-accessible-\d+$")
        self.assertTrue(data["complete"])
        self.assertEqual(data["tree"]["role"],"window")
        queue = [data["tree"]]
        while queue:
            node = queue.pop()
            queue.extend(node.get("children",[]))
            if node.get("name")=="Search café":
                self.assertEqual(node["role"],"button")
                self.assertIn("Click",node["available_actions"])
                self.assertEqual(node["ref_id"],"@"+data["snapshot_id"]+":e1")
            elif node.get("name")=="Unavailable":
                self.assertIn("disabled",node["states"])
            elif node.get("name")=="Private field":
                self.assertNotIn("ref_id",node)
                self.assertEqual(node["role"],"textfield")
                self.assertIn("secure",node["states"])
        self.assertIn("Private field",raw)
        self.assertIn("Search café",raw)
        self.assertIn("Unavailable",raw)
        self.assertEqual(data["ref_count"],2)
        missing = subprocess.run([self.bin,"snapshot","--app","AbsentFixture"],capture_output=True,text=True,timeout=8)
        self.assertEqual(missing.returncode,1)
        self.assertEqual(json.loads(missing.stdout)["error"]["code"],"APP_NOT_FOUND")

if __name__ == "__main__":
    unittest.main()
