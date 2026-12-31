"""Compare the packed apps contract using a private fixture and isolated homes."""
from collections.abc import Mapping, Sequence
from typing import TypeAlias
import base64
import json
import os
from pathlib import Path
import platform
import subprocess
import selectors
import shutil
import tempfile
import time
import unittest
import uuid
from fixture_app import Fixture, build_fixture
from test_interop import BINARY

RowAction: TypeAlias = dict[str,dict[str,int | str]]
Turn: TypeAlias = tuple[str,Mapping[str,str | int | bool | list[RowAction]]]

PIN = Path(".build/cua-pin/libs/cua-driver/rust/target/debug/cua-driver")


def exchange(binary: Path, pid: int, *, allow_focus: bool = False, launch: str = "", preselect: bool = False,
             applications_home: Path | None = None,
             elapsed: dict[int,float] | None = None,
             turns: Sequence[Turn] | None = None) -> list[str]:
    flags = ["--direct", "--no-overlay"] if binary.resolve() == PIN.resolve() else ["--packed-mcp"]
    args = [{"select":str(pid)}, {"select":pid,"launch":"Never launch this"},
            {"select":pid,"focus":True}, {"select":pid}, {"select":0}, {}]
    if allow_focus:
        flags.append("--allow-foreground")
        args = [{"focus":True},{"select":pid,"focus":True}]
    if launch:
        args = [{"select":pid} if preselect else {"launch":"  "},{"launch":launch},{"launch":launch,"focus":True},{}]
    frames = [json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
        "protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}}),
        json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"}),
        json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})]
    frames.append(json.dumps({"jsonrpc":"2.0","id":9,"method":"tools/call",
        "params":{"name":"apps","arguments":{}}}))
    if turns is None:
        frames.extend(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
            "params":{"name":"apps","arguments":a}}) for i,a in enumerate(args,3))
    else:
        frames.extend(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call",
            "params":{"name":name,"arguments":arguments}}) for i,(name,arguments) in enumerate(turns,10))
    with tempfile.TemporaryDirectory(dir=".build") as home:
        env = {"HOME":os.path.abspath(applications_home or home),"PATH":os.defpath,"CUA_HOME":os.path.abspath(home+"/.cua"),
               "CUA_TELEMETRY":"0","DO_NOT_TRACK":"1"}
        with subprocess.Popen([binary.resolve(),"mcp",*flags], stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, text=True, stderr=subprocess.DEVNULL, env=env, cwd=home) as proc:
            assert proc.stdin and proc.stdout
            responses: list[str] = []
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(proc.stdout, selectors.EVENT_READ)
                    for frame in frames:
                        started = time.monotonic()
                        proc.stdin.write(frame+"\n")
                        proc.stdin.flush()
                        if "id" not in json.loads(frame):
                            continue
                        if not selector.select(12):
                            raise AssertionError("packed MCP response timed out")
                        line = proc.stdout.readline()
                        if not line:
                            raise AssertionError(f"{binary.name} rejected packed MCP")
                        if elapsed is not None:
                            elapsed[json.loads(frame)["id"]] = time.monotonic()-started
                        responses.append(line)
                proc.stdin.close()
                proc.wait(timeout=6)
                return responses
            finally:
                if proc.poll() is None:
                    proc.kill()


@unittest.skipUnless(platform.system()=="Darwin","macOS window fixture")
class PackedApps(unittest.TestCase):
    def test_computer_observation(self) -> None:
        bundle = build_fixture("FerroView"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        owners: list[Fixture] = []
        for _ in range(2):
            app = Fixture(bundle)
            owners.append(app)
            self.addCleanup(app.close)
            with selectors.DefaultSelector() as selector:
                selector.register(app.stdout,selectors.EVENT_READ)
                self.assertTrue(selector.select(5))
                self.assertEqual(app.stdout.readline().strip(),"ready")
        target,other = owners
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                initial = {json.loads(line)["id"]:json.loads(line)["result"]
                           for line in exchange(driver,target.pid,turns=[]) if "id" in json.loads(line)}
                self.assertIn("computer",[tool["name"] for tool in initial[2]["tools"]])
                text = initial[9]["content"][0]["text"]
                rows = json.JSONDecoder().raw_decode(text.split("first: ",1)[1])[0]
                own = next(row for row in rows if row["pid"] == target.pid)
                foreign = next(row["window_id"] for row in rows if row["pid"] == other.pid)
                front = own["window_id"]
                back = next(w["window_id"] for w in own["windows"] if w["window_id"] != front)
                turns: list[tuple[str,dict[str,str | int | bool]]] = [
                    ("computer",{}),("apps",{"select":target.pid}),("computer",{}),
                    ("computer",{"window":back,"format":"jpeg","quality":75,"max_width":150,"image_only":True}),
                    ("computer",{"window":foreign}),("computer",{}),
                    ("computer",{"window":front,"query":"Select","max_width":180}),
                    ("computer",{"quality":60}),("computer",{"query":"Select","image_only":True}),
                    ("computer",{"stop":True}),("computer",{}),("apps",{}),
                    ("apps",{"select":target.pid}),("computer",{"window":back}),
                    ("apps",{"select":other.pid}),("computer",{"window":front}),
                    ("computer",{"window":foreign}),("computer",{"stop":True})]
                replies = {json.loads(line)["id"]:json.loads(line) for line in
                           exchange(driver,target.pid,turns=turns) if "id" in json.loads(line)}
                def message(index: int) -> str:
                    return "\n".join(part["text"] for part in replies[index]["result"]["content"] if part["type"]=="text")
                def pixels(index: int, mime: str) -> bytes:
                    image, = [part for part in replies[index]["result"]["content"] if part["type"]=="image"]
                    self.assertEqual(image["mimeType"],mime)
                    return base64.b64decode(image["data"],validate=True)
                for i in (10,14,17,18,20):
                    self.assertTrue(replies[i]["result"].get("isError"),i)
                    self.assertTrue(all(p["type"]=="text" for p in replies[i]["result"]["content"]))
                self.assertIn("No app selected",message(10))
                self.assertIn(f"Current view 1 · window {front}",message(12))
                self.assertIn("Select ",message(12))
                self.assertIn("[0]",message(12))
                self.assertNotIn(str(foreign)+chr(34)+":",message(12))
                self.assertTrue(pixels(12,"image/png").startswith(b"\x89PNG\r\n\x1a\n"))
                self.assertIn(f"Current view 2 · window {back}",message(13))
                self.assertIn("Image only",message(13))
                self.assertNotIn("AXButton",message(13))
                self.assertTrue(pixels(13,"image/jpeg").startswith(b"\xff\xd8"))
                self.assertIn("window outside authorized app",message(14))
                self.assertIn("Choose one listed window",message(15))
                self.assertIn(f"Current view 3 · window {front}",message(16))
                self.assertIn("Select ",message(16))
                self.assertEqual(int.from_bytes(pixels(16,"image/png")[16:20],"big"),180)
                self.assertIn("quality",message(17))
                self.assertIn("query needs accessibility",message(18))
                self.assertIn("Stopped.",message(19))
                self.assertIn("No app selected",message(20))
                self.assertTrue("Selected: none." in message(21))
                self.assertIn(f"window {back}",message(23))
                self.assertIn(f"(pid {other.pid})",message(24))
                self.assertTrue(replies[25]["result"]["isError"])
                self.assertIn("window outside authorized app",message(25))
                self.assertIn(f"window {foreign}",message(26))
                self.assertIn("Stopped.",message(27))

    def test_observation_options(self) -> None:
        bundle = build_fixture("FerroImage"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        app = Fixture(bundle)
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
        with tempfile.TemporaryDirectory(dir=".build") as folder:
            home = Path(folder).resolve()
            frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                "name":"set_config","arguments":{"image.format":"jpeg","image.quality":37}}})
            result = subprocess.check_output([BINARY,"mcp","--legacy-mcp"],input=frame+"\n",text=True,
                                             env={"HOME":str(home),"PATH":os.defpath},timeout=8)
            self.assertFalse(json.loads(result)["result"].get("isError"))
            turns: list[tuple[str,dict[str,str | int | bool]]] = [
                ("apps",{"select":app.pid}),("computer",{"image_only":True,"max_width":150}),
                ("computer",{"format":"png","image_only":True}),("computer",{"quality":90,"max_width":150}),
                ("computer",{"max_width":150}),("computer",{"format":"gif"}),
                ("computer",{"max_width":0}),("computer",{"quality":96}),
                ("computer",{"query":" | "}),("computer",{"query":"a"*257})]
            replies = {json.loads(line)["id"]:json.loads(line)["result"] for line in
                       exchange(BINARY,app.pid,applications_home=home,turns=turns) if "id" in json.loads(line)}
            def jpeg_tables(index: int) -> bytes:
                image, = [part for part in replies[index]["content"] if part["type"]=="image"]
                self.assertEqual(image["mimeType"],"image/jpeg")
                jpeg = base64.b64decode(image["data"],validate=True)
                offset = jpeg.index(b"\xff\xc0")
                self.assertEqual(int.from_bytes(jpeg[offset+7:offset+9],"big"),150)
                table = jpeg.index(b"\xff\xdb")
                return jpeg[table+5:table+69]
            self.assertEqual(replies[12]["content"][-1]["mimeType"],"image/png")
            self.assertNotEqual(jpeg_tables(11),jpeg_tables(13))
            self.assertEqual(jpeg_tables(11),jpeg_tables(14))
            for index in range(15,20):
                self.assertTrue(replies[index]["isError"])
                self.assertTrue(all(part["type"]=="text" for part in replies[index]["content"]))

    def test_computer_argument_refusals(self) -> None:
        invalid = ['{"stop":true,"stop":false}','{"format":1}','{"window":-1}','{"image_only":0}',
                   '{"max_width":"1"}','{"pid":1}','{"actions":[{"click":[0,0]}]}','[]']
        click = '{"click":{"row":1}}'
        invalid.extend('{"view":1,"actions":['+click+','+step+']}' for step in [
            '{"set":{"row":2}}','{"click":{"row":1,"row":1}}','{"click":{"row":1,"pid":1}}',
            '{"set":{"row":1,"value":false}}','{"click":{"row":1},"click":{"row":2}}'])
        invalid.extend(['{"wait_for":"paint"}','{"wait_for":true}','{"wait_ms":-1}',
                        '{"wait_for":"change","wait_for":"window"}','{"wait_ms":1.5}'])
        invalid.append('{"view":1,"actions":['+','.join([click]*13)+']}')
        frames = ['{"jsonrpc":"2.0","id":%d,"method":"tools/call","params":{"name":"computer","arguments":%s}}' %
                  (index,args) for index,args in enumerate(invalid)]
        result = subprocess.check_output([BINARY,"mcp","--packed-mcp"],input="\n".join(frames)+"\n",text=True,timeout=6)
        self.assertEqual([json.loads(line)["error"]["code"] for line in result.splitlines()],[-32602]*len(frames))

    def test_change_contract(self) -> None:
        frames = [
            {"jsonrpc":"2.0","id":1,"method":"tools/list"},
            {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
                "name":"computer","arguments":{"wait_for":"change","wait_ms":300}}}]
        raw = subprocess.check_output([BINARY,"mcp","--packed-mcp"],
            input="".join(json.dumps(frame)+"\n" for frame in frames),text=True,timeout=6)
        catalog,reply = map(json.loads,raw.splitlines())
        tool, = [t for t in catalog["result"]["tools"] if t["name"]=="computer"]
        self.assertCountEqual(tool["inputSchema"]["properties"]["wait_for"]["enum"],["change","window"])
        self.assertIn("No app selected",reply["result"]["content"][0]["text"])

    def test_change_wait(self) -> None:
        bundle = build_fixture("FerroPaint"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            for implicit in (False,True):
                with self.subTest(driver=driver.name,implicit=implicit):
                    app = Fixture(bundle,"--paint-on-press")
                    try:
                        with selectors.DefaultSelector() as selector:
                            selector.register(app.stdout,selectors.EVENT_READ)
                            self.assertTrue(selector.select(5))
                            self.assertEqual(app.stdout.readline().strip(),"ready")
                            click: RowAction = {"click":{"row":1}}
                            action: dict[str,str | int | bool | list[RowAction]] = {
                                "view":2,"actions":[click],"wait_ms":3000}
                            if not implicit:
                                action["wait_for"] = "change"
                            turns: list[Turn] = [
                                ("apps",{"select":app.pid}),
                                ("computer",{"image_only":True,"format":"jpeg","max_width":170,"quality":41}),
                                ("computer",{"wait_for":"change","wait_ms":350,"format":"png"}),
                                ("computer",action),("computer",{"stop":True})]
                            elapsed: dict[int,float] = {}
                            rows = {json.loads(line)["id"]:json.loads(line) for line in
                                    exchange(driver,app.pid,turns=turns,elapsed=elapsed) if "id" in json.loads(line)}
                            self.assertIn("result",rows[12])
                            self.assertGreaterEqual(elapsed[12],0.35)
                            self.assertEqual(rows[12]["result"]["content"][-1]["mimeType"],"image/png")
                            result = rows[13]["result"]
                            self.assertFalse(result["isError"])
                            self.assertIn("Painted"," ".join(p["text"] for p in result["content"] if p["type"]=="text"))
                            self.assertLess(elapsed[13],3)
                            self.assertEqual(result["_meta"]["ai.cua/live"]["completed"],1)
                            self.assertTrue(selector.select(2))
                            self.assertIn("1 Select",app.stdout.readline())
                            self.assertFalse(selector.select(0.2))
                    finally:
                        app.close()

    def test_window_move_wait(self) -> None:
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                app = Fixture(build_fixture("FerroMove"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift"),"--move-on-press")
                self.addCleanup(app.close)
                with selectors.DefaultSelector() as selector:
                    selector.register(app.stdout,selectors.EVENT_READ)
                    self.assertTrue(selector.select(5))
                    self.assertEqual(app.stdout.readline().strip(),"ready")
                    click: RowAction = {"click":{"row":1}}
                    turns: list[Turn] = [
                        ("apps",{"select":app.pid}),("computer",{}),
                        ("computer",{"view":1,"actions":[click],"wait_for":"window","wait_ms":3000}),
                        ("computer",{"stop":True})]
                    elapsed: dict[int,float] = {}
                    rows = {json.loads(line)["id"]:json.loads(line) for line in
                            exchange(driver,app.pid,turns=turns,elapsed=elapsed) if "id" in json.loads(line)}
                    self.assertTrue(selector.select(2))
                    self.assertIn("1 Select",app.stdout.readline())
                    if driver == BINARY:
                        self.assertLess(elapsed[12],3)
                    def listing(index: int) -> str:
                        return " ".join(part["text"] for part in rows[index]["result"]["content"] if part["type"]=="text")
                    self.assertIn("Current view 2",listing(12))
                    self.assertIn("Windows:",listing(12),listing(12)[:350])
                    self.assertNotEqual(listing(11).split("Windows:")[1].splitlines()[0],
                                        listing(12).split("Windows:")[1].splitlines()[0])

    def test_window_wait(self) -> None:
        app = Fixture(build_fixture("FerroWait"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift"))
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
            click: RowAction = {"click":{"row":1}}
            turns: list[Turn] = [
                ("apps",{"select":app.pid}),("computer",{}),
                ("computer",{"wait_for":"window","wait_ms":350}),
                ("computer",{"wait_for":"window"}),
                ("computer",{"view":3,"actions":[click],"wait_ms":3001}),
                ("computer",{"stop":True})]
            for driver in (PIN,BINARY):
                if driver == PIN and not PIN.exists():
                    continue
                with self.subTest(driver=driver.name):
                    elapsed: dict[int,float] = {}
                    rows = {json.loads(line)["id"]:json.loads(line) for line in
                            exchange(driver,app.pid,turns=turns,elapsed=elapsed) if "id" in json.loads(line)}
                    for index,deadline in ((12,0.35),(13,1.5)):
                        self.assertIn("result",rows[index])
                        result = rows[index]["result"]
                        self.assertFalse(result.get("isError",False))
                        self.assertIn(f"Current view {index-10} ·",result["content"][0]["text"])
                        self.assertGreaterEqual(elapsed[index],deadline)
                    self.assertTrue(rows[14]["result"]["isError"])
                    self.assertIn("3000"," ".join(part["text"] for part in rows[14]["result"]["content"] if part["type"]=="text"))
                    self.assertFalse(selector.select(0.2))

    def test_lost_view_receipt(self) -> None:
        app = Fixture(build_fixture("FerroHide"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift"),"--hide-on-press")
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
            click: RowAction = {"click":{"row":1}}
            turns: list[Turn] = [
                ("apps",{"select":app.pid}),("computer",{"image_only":True}),
                ("computer",{"view":1,"actions":[click]}),
                ("computer",{"view":2,"actions":[click,{"set":{"row":1}}]}),
                ("computer",{"view":2,"actions":[click],"window":1}),
                ("computer",{"view":2,"actions":[click,click]}),
                ("computer",{"view":2,"actions":[click]})]
            rows = {json.loads(line)["id"]:json.loads(line) for line in
                    exchange(BINARY,app.pid,turns=turns) if "id" in json.loads(line)}
            for i in (13,14):
                self.assertEqual(rows[i]["error"]["code"],-32602)
            for i,completed in ((12,0),(15,1),(16,0)):
                result = rows[i]["result"]
                self.assertTrue(result["isError"])
                self.assertEqual(result["_meta"]["ai.cua/live"]["completed"],completed)
            self.assertIn("Check effects",rows[15]["result"]["content"][0]["text"])
            self.assertTrue(selector.select(3))
            self.assertIn("active=false",app.stdout.readline())
            self.assertFalse(selector.select(0.2))

    def test_row_delivery(self) -> None:
        bundle = build_fixture("FerroAction"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                app = Fixture(bundle,"--textfield")
                try:
                    with selectors.DefaultSelector() as selector:
                        selector.register(app.stdout,selectors.EVENT_READ)
                        self.assertTrue(selector.select(5))
                        self.assertEqual(app.stdout.readline().strip(),"ready")
                        click: RowAction = {"click":{"row":1}}
                        missing: RowAction = {"click":{"row":9999}}
                        edit: RowAction = {"set":{"row":2,"value":"Ferro privé"}}
                        turns: list[Turn] = [
                            ("apps",{"select":app.pid}),("computer",{}),
                            ("computer",{"view":1,"actions":[edit]}),
                            ("computer",{"view":1,"actions":[click]}),
                            ("computer",{"view":3,"actions":[click,missing]}),
                            ("computer",{"view":3,"actions":[click]}),
                            ("computer",{"view":5,"actions":[missing,click]}),
                            ("computer",{"stop":True})]
                        rows = {json.loads(line)["id"]:json.loads(line) for line in
                                exchange(driver,app.pid,turns=turns) if "id" in json.loads(line)}
                        def text_at(i: int) -> str:
                            return "\n".join(p["text"] for p in rows[i]["result"]["content"] if p["type"]=="text")
                        self.assertIn("[1] AXButton",text_at(11))
                        self.assertIn("[2] AXTextField",text_at(11))
                        self.assertIn("result",rows[12])
                        self.assertFalse(rows[12]["result"]["isError"],text_at(12)[:125])
                        self.assertIn("Ferro privé",text_at(12))
                        for i,counts in ((12,(1,1,1)),(13,(1,0,0)),(14,(2,1,1)),(15,(1,0,0)),(16,(2,1,0))):
                            result = rows[i]["result"]
                            receipt = result["_meta"]["ai.cua/live"]
                            self.assertEqual(tuple(receipt[k] for k in ("requested","attempted","completed")),counts,i)
                            self.assertEqual(result["isError"],i!=12)
                            self.assertIn(f"Current view {i-10} ·",text_at(i))
                        self.assertIn("stale or missing view",text_at(13))
                        self.assertIn("Selected",text_at(14))
                        self.assertIn("stale or missing view",text_at(15))
                        self.assertTrue(selector.select(3))
                        event = app.stdout.readline().strip()
                        self.assertRegex(event,r"^1 Select (One|Two) active=(true|false)$")
                        if driver == BINARY:
                            self.assertTrue(event.endswith("active=false"))
                        self.assertFalse(selector.select(0.2))
                finally:
                    app.close()

    def test_select(self) -> None:
        app = Fixture(build_fixture("FerroWindowFixture","tests/fixtures/Windows.swift"))
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
        for binary in (PIN,BINARY):
            if binary == PIN and not PIN.exists():
                continue
            with self.subTest(driver=binary.name):
                replies = {json.loads(line)["id"]: json.loads(line) for line in exchange(binary,app.pid)
                           if "id" in json.loads(line)}
                self.assertIn("apps",[t["name"] for t in replies[2]["result"]["tools"]])
                self.assertEqual(replies[3]["error"]["code"],-32602)
                def message(index: int) -> str:
                    return str(replies[index]["result"]["content"][0]["text"])
                self.assertTrue("Selected: none." in message(9))
                rows = json.JSONDecoder().raw_decode(message(9).split("first: ",1)[1])[0]
                matching = [row for row in rows if row["pid"]==app.pid]
                self.assertEqual(len(matching),1)
                windows = matching[0]["windows"]
                self.assertGreaterEqual(len(windows),2)
                self.assertEqual([w["window_id"] for w in windows if w["front"]],[matching[0]["window_id"]])
                self.assertEqual(message(4),"use either select or launch")
                self.assertTrue(message(5).startswith("Window focus is disabled"))
                self.assertIn(f"(pid {app.pid})",message(6))
                self.assertTrue(replies[7]["result"]["isError"])
                self.assertTrue(f"Selected: {app.pid}." in message(8))
                if binary == BINARY:
                    self.assertEqual([tool["name"] for tool in replies[2]["result"]["tools"]],["apps","computer"])
                    initial = next(json.loads(line) for line in exchange(binary,app.pid) if json.loads(line).get("id")==9)
                    self.assertTrue("Selected: none." in initial["result"]["content"][0]["text"])

    def test_launch_existing(self) -> None:
        name = "FerroLaunch" + uuid.uuid4().hex[:12]
        app = Fixture(build_fixture(name,"tests/fixtures/Windows.swift"))
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
        for identity in (name, "dev.ferro.tests."+name.lower()):
            with self.subTest(identity=identity):
                replies = {json.loads(line)["id"]:json.loads(line) for line in exchange(BINARY,app.pid,launch=identity)}
                self.assertEqual(replies[3]["result"]["content"][0]["text"],"empty app name")
                self.assertIn(f"(pid {app.pid})",replies[4]["result"]["content"][0]["text"])
                self.assertTrue(replies[5]["result"]["isError"])
                self.assertTrue(f"Selected: {app.pid}." in replies[6]["result"]["content"][0]["text"])
                properties = replies[2]["result"]["tools"][0]["inputSchema"]["properties"]
                self.assertEqual(properties["launch"]["minLength"],1)

    def test_debugging_refusal_retains_selection(self) -> None:
        name = "FerroPolicy"+uuid.uuid4().hex[:12]
        bundle = build_fixture(name,"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        app = Fixture(bundle)
        self.addCleanup(app.close)
        with selectors.DefaultSelector() as selector:
            selector.register(app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
            self.assertEqual(app.stdout.readline().strip(),"ready")
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            for switch in ("--REMOTE-DEBUGGING-PIPE","--remote-debugging-port=0"):
                with self.subTest(driver=driver.name,switch=switch):
                    lines = exchange(driver,app.pid,launch=name+" "+switch,preselect=True)
                    results = {json.loads(line)["id"]:json.loads(line)["result"] for line in lines
                               if "id" in json.loads(line)}
                    self.assertIn(f"(pid {app.pid})",results[3]["content"][0]["text"])
                    self.assertTrue(results[4]["isError"])
                    self.assertIn("remote-debugging",results[4]["content"][0]["text"].lower())
                    self.assertTrue(results[5]["isError"])
                    self.assertTrue(f"Selected: {app.pid}." in results[6]["content"][0]["text"])

    def test_duplicate_bundle(self) -> None:
        name = "FerroTwin"+uuid.uuid4().hex[:12]
        bundle = build_fixture(name,"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        pids: list[int] = []
        for _ in range(2):
            app = Fixture(bundle)
            self.addCleanup(app.close)
            with selectors.DefaultSelector() as selector:
                selector.register(app.stdout,selectors.EVENT_READ)
                self.assertTrue(selector.select(5))
                self.assertEqual(app.stdout.readline().strip(),"ready")
            pids.append(app.pid)
        self.assertNotEqual(pids[0],pids[1])
        for binary in (PIN,BINARY):
            if binary == PIN and not PIN.exists():
                continue
            for target in (name,"dev.ferro.tests."+name.lower()):
                with self.subTest(driver=binary.name,target=target):
                    replies = {json.loads(line)["id"]:json.loads(line)["result"] for line in
                               exchange(binary,pids[1],launch=target,preselect=True) if "id" in json.loads(line)}
                    self.assertIn(f"(pid {pids[1]})",replies[3]["content"][0]["text"])
                    result = replies[4]
                    if target == name:
                        self.assertTrue(result.get("isError"))
                        selected = pids[1]
                    else:
                        message = result["content"][0]["text"]
                        self.assertFalse(result.get("isError"),message[:140])
                        selected = int(message.split("(pid ")[1].split(")")[0])
                        self.assertIn(selected,pids)
                    self.assertTrue(replies[5]["isError"])
                    self.assertTrue(f"Selected: {selected}." in replies[6]["content"][0]["text"])

        # A third process at another path makes the bundle ID ambiguous again.
        with tempfile.TemporaryDirectory(dir=".build") as folder:
            copy = Path(folder).resolve()/bundle.name
            shutil.copytree(bundle,copy)
            third = Fixture(copy)
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(third.stdout,selectors.EVENT_READ)
                    self.assertTrue(selector.select(5))
                    self.assertEqual(third.stdout.readline().strip(),"ready")
                rows = exchange(BINARY,pids[1],launch="dev.ferro.tests."+name.lower(),preselect=True)
                results = {json.loads(line)["id"]:json.loads(line)["result"] for line in rows if "id" in json.loads(line)}
                self.assertTrue(results[4]["isError"])
                self.assertTrue(f"Selected: {pids[1]}." in results[6]["content"][0]["text"])
            finally:
                third.close()

    def test_focus_requires_selection(self) -> None:
        for binary in (PIN,BINARY):
            if binary == PIN and not PIN.exists():
                continue
            with self.subTest(driver=binary.name):
                replies = {json.loads(line)["id"]:json.loads(line) for line in exchange(binary,0,allow_focus=True)
                           if "id" in json.loads(line)}
                self.assertEqual(replies[3]["result"]["content"][0]["text"],"focus requires select or launch")
                self.assertTrue(replies[4]["result"]["isError"])

    def test_focus_grant_scope(self) -> None:
        for flags in (["--allow-foreground"],["--packed-mcp","--foreground"],
                      ["--packed-mcp","--allow-foreground","--headed"]):
            result = subprocess.run([BINARY,"mcp",*flags],input="",text=True,capture_output=True,timeout=5)
            self.assertNotEqual(result.returncode,0)
        for flags in ([],["--allow-foreground"]):
            frame = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                "name":"desktop_mouse_down","arguments":{}}})
            reply = subprocess.check_output([BINARY,"mcp","--packed-mcp",*flags],
                                            input=frame+"\n",text=True,timeout=5)
            self.assertEqual(json.loads(reply)["error"]["code"],-32602)

    def test_packed_refusals(self) -> None:
        invalid = ['{"select":1,"select":2}', '{"focus":0}', '{"extra":true}',
                   '{"select":4294967296}', '[]', '{"select":-1}', '{"select":1.2}']
        frames = ['{"jsonrpc":"2.0","id":%d,"method":"tools/call","params":{"name":"apps","arguments":%s}}' %
                  (index,args) for index,args in enumerate(invalid)]
        frames.append(json.dumps({"jsonrpc":"2.0","id":100,"method":"tools/call",
                                  "params":{"name":"desktop_list_apps","arguments":{}}}))
        result = subprocess.run([BINARY,"mcp","--packed-mcp"],text=True,input="\n".join(frames)+"\n",
                                capture_output=True,check=True,timeout=8)
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([reply["id"] for reply in replies],[*range(len(invalid)),100])
        self.assertEqual([reply["error"]["code"] for reply in replies],[-32602]*len(frames))
