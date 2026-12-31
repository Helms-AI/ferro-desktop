"""Compare the packed apps contract using a private fixture and isolated homes."""
from collections.abc import Callable, Mapping, Sequence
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

Control: TypeAlias = int | str | dict[str,int | str]
RowAction: TypeAlias = dict[str,Control | list[Control]]
Turn: TypeAlias = tuple[str,Mapping[str,str | int | bool | list[RowAction]]]

PIN = Path(".build/cua-pin/libs/cua-driver/rust/target/debug/cua-driver")


def exchange(binary: Path, pid: int, *, allow_focus: bool = False, launch: str = "", preselect: bool = False,
             applications_home: Path | None = None,
             tokens: Mapping[int,str | int | float] | None = None,
             after_reply: Callable[[int],None] | None = None,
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
                        request = json.loads(frame)
                        if tokens and request.get("id") in tokens:
                            request["params"]["_meta"] = {"progressToken":tokens[request["id"]]}
                            frame = json.dumps(request)
                        started = time.monotonic()
                        proc.stdin.write(frame+"\n")
                        proc.stdin.flush()
                        if "id" not in request:
                            continue
                        # A single read may contain both progress and the final reply.
                        pending = bytearray()
                        while True:
                            if b"\n" not in pending:
                                remaining = started+12-time.monotonic()
                                if remaining<=0 or not selector.select(remaining):
                                    raise AssertionError("packed MCP response timed out")
                                chunk = os.read(proc.stdout.fileno(),65536)
                                if not chunk:
                                    raise AssertionError(f"{binary.name} rejected packed MCP")
                                pending.extend(chunk)
                                continue
                            line,_,pending = pending.partition(b"\n")
                            responses.append(line.decode()+"\n")
                            reply = json.loads(line)
                            if reply.get("method")=="notifications/progress":
                                continue
                            if reply.get("id")!=request["id"] or pending:
                                raise AssertionError("Unexpected packed response order")
                            if after_reply is not None:
                                after_reply(request["id"])
                            if elapsed is not None:
                                elapsed[request["id"]] = time.monotonic()-started
                            break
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

    def test_connection_image_defaults(self) -> None:
        bundle = build_fixture("FerroDefaults"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift")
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
            with self.subTest(driver=driver.name), tempfile.TemporaryDirectory(dir=".build") as folder:
                home = Path(folder).resolve()
                def save(encoding: str, quality: int) -> None:
                    frames = [
                        {"id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
                         "capabilities":{},"clientInfo":{"name":"fixture","version":"1"}}},
                        {"method":"notifications/initialized"},
                        {"id":2,"method":"tools/call","params":{"name":"set_config",
                         "arguments":{"image.format":encoding,"image.quality":quality}}}]
                    flags = ["--direct","--no-overlay"] if driver == PIN else []
                    env = {"HOME":str(home),"CUA_HOME":str(home/".cua"),"PATH":os.defpath,
                           "CUA_TELEMETRY":"0","DO_NOT_TRACK":"1"}
                    data = "".join(json.dumps({"jsonrpc":"2.0",**frame})+"\n" for frame in frames)
                    out = subprocess.check_output([driver.resolve(),"mcp",*flags,"--legacy-mcp"],
                                                  cwd=home,env=env,input=data,text=True,timeout=8)
                    reply, = [r["result"] for r in map(json.loads,out.splitlines()) if r.get("id")==2]
                    self.assertFalse(reply.get("isError"))

                def switch(index: int) -> None:
                    if index == 11:
                        save("png",91)

                def table(lines: list[str], index: int, mime: str, width: int) -> bytes:
                    result, = [r["result"] for r in map(json.loads,lines) if r.get("id")==index]
                    self.assertFalse(result.get("isError"))
                    image, = [part for part in result["content"] if part["type"]=="image"]
                    self.assertEqual(image["mimeType"],mime,index)
                    pixels = base64.b64decode(image["data"],validate=True)
                    if mime == "image/png":
                        self.assertTrue(pixels.startswith(b"\x89PNG\r\n\x1a\n"))
                        self.assertEqual(int.from_bytes(pixels[16:20],"big"),width)
                        return b""
                    self.assertTrue(pixels.startswith(b"\xff\xd8") and pixels.endswith(b"\xff\xd9"))
                    header = pixels.index(b"\xff\xc0")
                    self.assertEqual(int.from_bytes(pixels[header+7:header+9],"big"),width)
                    start = pixels.index(b"\xff\xdb")+5
                    self.assertEqual(len(pixels[start:start+64]),64)
                    return pixels[start:start+64]

                save("jpeg",37)
                turns: list[Turn] = [
                    ("apps",{"select":app.pid}),
                    ("computer",{"image_only":True,"max_width":150}),
                    ("computer",{"max_width":150}),
                    ("computer",{"format":"png","max_width":175}),
                    ("computer",{"format":"jpeg","quality":91,"max_width":150}),
                    ("computer",{"max_width":150}),
                    ("computer",{"stop":True}),("apps",{"select":app.pid}),
                    ("computer",{"max_width":150})]
                current = exchange(driver,app.pid,applications_home=home,turns=turns,after_reply=switch)
                original = table(current,11,"image/jpeg",150)
                self.assertEqual(table(current,12,"image/jpeg",150),original)
                table(current,13,"image/png",175)
                override = table(current,14,"image/jpeg",150)
                self.assertNotEqual(override,original)
                self.assertEqual(table(current,15,"image/jpeg",150),original)
                self.assertEqual(table(current,18,"image/jpeg",150),original)
                fresh: list[Turn] = [*turns[:2],("computer",{"format":"jpeg","max_width":150}),
                                     ("computer",{"max_width":150})]
                later = exchange(driver,app.pid,applications_home=home,turns=fresh)
                table(later,11,"image/png",150)
                self.assertEqual(table(later,12,"image/jpeg",150),override)
                table(later,13,"image/png",150)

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

    def test_named_schema(self) -> None:
        frame = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        reply = subprocess.check_output([BINARY,"mcp","--packed-mcp"],input=frame,text=True,timeout=6)
        catalog = json.loads(reply)["result"]["tools"]
        computer, = [tool for tool in catalog if tool["name"] == "computer"]
        variants = computer["inputSchema"]["properties"]["actions"]["items"]["oneOf"]
        for action in ("click","set"):
            variants_for_action = [v["properties"][action] for v in variants if action in v["properties"]]
            expected = ["name","value"] if action == "set" else ["name"]
            named = [v for v in variants_for_action if v["required"] == expected]
            self.assertEqual(len(named),1,action)
            self.assertFalse(named[0]["additionalProperties"])
            self.assertEqual(named[0]["properties"]["name"]["type"],"string")

    def test_computer_argument_refusals(self) -> None:
        invalid = ['{"stop":true,"stop":false}','{"format":1}','{"window":-1}','{"image_only":0}',
                   '{"max_width":"1"}','{"pid":1}','{"actions":[{"click":[0,0]}]}','[]']
        click = '{"click":{"row":1}}'
        invalid.extend('{"view":1,"actions":['+click+','+step+']}' for step in [
            '{"click":{"name":"Save","row":1}}','{"click":{"name":false}}','{"click":{"name":"a","name":"b"}}',
            '{"set":{"name":"Save","row":1,"value":"x"}}','{"set":{"name":"a","value":42}}',
            '{"expect":false}','{"set":{"row":2}}','{"click":{"row":1,"row":1}}','{"click":{"row":1,"pid":1}}',
            '{"set":{"row":1,"value":false}}','{"click":{"row":1},"click":{"row":2}}'])
        invalid.extend(['{"wait_for":"paint"}','{"wait_for":true}','{"wait_ms":-1}',
                        '{"wait_for":"change","wait_for":"window"}','{"wait_ms":1.5}'])
        invalid.append('{"view":1,"actions":['+','.join([click]*13)+']}')
        frames = ['{"jsonrpc":"2.0","id":%d,"method":"tools/call","params":{"name":"computer","arguments":%s}}' %
                  (index,args) for index,args in enumerate(invalid)]
        result = subprocess.check_output([BINARY,"mcp","--packed-mcp"],input="\n".join(frames)+"\n",text=True,timeout=6)
        self.assertEqual([json.loads(line)["error"]["code"] for line in result.splitlines()],[-32602]*len(frames))

    def test_control_shorthand(self) -> None:
        valid = ['{"click":1}', '{"click":0}', '{"click":"Review"}','{"set":["Title","new"]}',
                 '{"set":[2,""]}', '{"set":[{"row":2},"new"]}', '{"set":[{"name":"3"},"new"]}']
        invalid = ['{"click":4294967296}', '{"click":{"row":4294967296}}','{"click":-1}',
                   '{"set":[2]}','{"set":[2,0]}','{"set":[2,"x","y"]}','{"set":[true,"x"]}',
                   '{"set":[{"row":2,"name":"a"},"x"]}', '{"set":[{"name":"a","name":"b"},"x"]}']
        frames = ['{"jsonrpc":"2.0","id":%d,"method":"tools/call","params":{"name":"computer",'
                  '"arguments":{"view":1,"actions":[%s]}}}' % (i,step)
                  for i,step in enumerate(valid+invalid)]
        raw = subprocess.check_output([BINARY,"mcp","--packed-mcp"],
            input="\n".join(frames)+"\n",text=True,timeout=6)
        replies = [json.loads(line) for line in raw.splitlines()]
        self.assertEqual(len(replies),len(frames))
        for step,reply in zip(valid+invalid,replies,strict=True):
            if step in valid:
                self.assertIn("result",reply,step)
                self.assertIn("No app selected",reply["result"]["content"][0]["text"])
            else:
                self.assertEqual(reply.get("error",{}).get("code"),-32602,step)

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

    def test_expect(self) -> None:
        bundle = build_fixture("FerroExpect"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                app = Fixture(bundle,"--paint-on-press")
                try:
                    with selectors.DefaultSelector() as selector:
                        selector.register(app.stdout,selectors.EVENT_READ)
                        self.assertTrue(selector.select(5))
                        self.assertEqual(app.stdout.readline().strip(),"ready")
                        click: RowAction = {"click":{"row":1}}
                        painted: RowAction = {"expect":"  PAINTED  "}
                        turns: list[Turn] = [
                            ("apps",{"select":app.pid}),("computer",{}),
                            ("computer",{"view":1,"actions":[{"expect":" select "},click,painted]}),
                            ("computer",{"view":2,"actions":[{"expect":"Painted|Missing"},click]}),
                            ("computer",{"view":3,"actions":[click,{"expect":"  "}]}),
                            ("computer",{"image_only":True}),
                            ("computer",{"view":5,"actions":[painted]}),
                            ("computer",{"view":5,"actions":[painted]})]
                        rows = {r["id"]:r for r in map(json.loads,exchange(driver,app.pid,turns=turns)) if "id" in r}
                        for i,counts in ((12,(3,3)),(13,(1,0)),(14,(0,0)),(16,(1,1)),(17,(0,0))):
                            self.assertIn("result",rows[i])
                            result = rows[i]["result"]
                            receipt = result["_meta"]["ai.cua/live"]
                            self.assertEqual((receipt["attempted"],receipt["completed"]),counts,i)
                            self.assertEqual(result["isError"],i not in (12,16))
                            self.assertNotIn("Painted|Missing",json.dumps(receipt))
                        self.assertTrue(selector.select(3))
                        event = app.stdout.readline().strip()
                        self.assertRegex(event,r"^1 Select (One|Two) active=(true|false)$")
                        self.assertIn(event[2:].split(" active=")[0],json.dumps(rows[11]["result"]["content"]))
                        if driver == BINARY:
                            self.assertTrue(event.endswith("active=false"))
                        self.assertFalse(selector.select(0.2))
                finally:
                    app.close()

    def test_subtle_repaint(self) -> None:
        bundle = build_fixture("FerroSubtle"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                app = Fixture(bundle,"--subtle")
                try:
                    with selectors.DefaultSelector() as selector:
                        selector.register(app.stdout,selectors.EVENT_READ)
                        self.assertTrue(selector.select(5))
                        self.assertEqual(app.stdout.readline().strip(),"ready")
                    turns: list[Turn] = [
                        ("apps",{"select":app.pid}),
                        ("computer",{"image_only":True,"format":"jpeg","quality":1,"max_width":170}),
                        ("computer",{"wait_for":"change","wait_ms":2000,"image_only":True,
                                     "format":"jpeg","quality":1,"max_width":170}),
                        ("computer",{"wait_for":"change","wait_ms":1450,"image_only":True,
                                     "format":"jpeg","quality":1,"max_width":170})]
                    def repaint(index: int) -> None:
                        if index == 11:
                            app.lease.with_suffix(".paint").touch()
                    rows = {r["id"]:r["result"] for r in map(json.loads,exchange(
                        driver,app.pid,turns=turns,after_reply=repaint)) if "id" in r}
                    first = rows[11]["content"][-1]
                    last = rows[12]["content"][-1]
                    self.assertEqual(first["mimeType"],"image/jpeg")
                    def scan(encoded: str) -> bytes:
                        jpeg = base64.b64decode(encoded,validate=True)
                        return jpeg[jpeg.index(b"\xff\xda"):]
                    self.assertTrue(scan(first["data"]) == scan(last["data"]),"JPEG pixel data changed")
                    history = rows[12]["_meta"]["ai.cua/live"]["timeline"]["history"]
                    self.assertGreater(history["new_frames"],0)
                    stable = rows[13]["_meta"]["ai.cua/live"]["timeline"]["history"]
                    self.assertEqual(stable["new_frames"],0)
                finally:
                    app.close()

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
                            history = result["_meta"]["ai.cua/live"]["timeline"]["history"]
                            self.assertGreater(history["samples"],0)
                            self.assertGreater(history["new_frames"],0)
                            self.assertGreater(len(history["frames"]),0)
                            self.assertEqual(set(history["frames"][-1]),{"sequence","read_ms"})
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
                    timeline = rows[12]["result"]["_meta"]["ai.cua/live"]["timeline"]
                    self.assertIsInstance(timeline["window_change_ms"],int)
                    self.assertLessEqual(timeline["window_change_ms"],timeline["duration_ms"])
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
                ("computer",{"view":3,"actions":[click]}),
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
                    for i in (14,15):
                        receipt = rows[i]["result"]["_meta"]["ai.cua/live"]
                        self.assertEqual(receipt["unattempted"],1)
                        self.assertEqual(receipt["timeline"]["steps"],[])
                    self.assertIsNone(rows[14]["result"]["_meta"]["ai.cua/live"]["view"])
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
            failed = rows[15]["result"]["_meta"]["ai.cua/live"]
            self.assertIsNone(failed["view"])
            self.assertIsNone(failed["window"])
            self.assertEqual(failed["unattempted"],1)
            self.assertEqual(failed["timeline"]["steps"][0]["ok"],True)
            self.assertIn("Check effects",rows[15]["result"]["content"][0]["text"])
            self.assertTrue(selector.select(3))
            self.assertIn("active=false",app.stdout.readline())
            self.assertFalse(selector.select(0.2))

    def test_ambiguous_progress_token(self) -> None:
        frame = ('{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"computer",'
                 '"_meta":{"progressToken":"one","progressToken":2},"arguments":{"stop":true}}}')
        raw = subprocess.check_output([BINARY,"mcp","--packed-mcp"],input=frame+"\n",text=True,timeout=6)
        self.assertEqual(json.loads(raw)["error"]["code"],-32602)

    def test_multiple_progress(self) -> None:
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                app = Fixture(build_fixture("FerroSteps"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift"),"--textfield")
                self.addCleanup(app.close)
                with selectors.DefaultSelector() as selector:
                    selector.register(app.stdout,selectors.EVENT_READ)
                    self.assertTrue(selector.select(5))
                    self.assertEqual(app.stdout.readline().strip(),"ready")
                    steps: list[RowAction] = [{"set":{"row":2,"value":"Private fixture"}},{"click":{"row":1}}]
                    turns: list[Turn] = [("apps",{"select":app.pid}),("computer",{}),
                        ("computer",{"view":1,"actions":steps}),("computer",{"stop":True})]
                    rows = [json.loads(line) for line in exchange(driver,app.pid,turns=turns,tokens={12:0})]
                    reply = next(i for i,row in enumerate(rows) if row.get("id")==12)
                    self.assertEqual(rows[reply]["result"]["_meta"]["ai.cua/live"]["completed"],2)
                    for i in (1,2):
                        event = rows[reply-3+i]
                        self.assertEqual(event,{"jsonrpc":"2.0","method":"notifications/progress","params":{
                            "progressToken":0,"progress":i,"total":2,"message":"Step returned OK"}})
                    self.assertTrue(selector.select(3))
                    self.assertIn("1 Select",app.stdout.readline())
                    self.assertFalse(selector.select(0.2))

    def test_action_progress(self) -> None:
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                app = Fixture(build_fixture("FerroProgress"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift"))
                self.addCleanup(app.close)
                with selectors.DefaultSelector() as selector:
                    selector.register(app.stdout,selectors.EVENT_READ)
                    self.assertTrue(selector.select(5))
                    self.assertEqual(app.stdout.readline().strip(),"ready")
                    click: RowAction = {"click":{"row":1}}
                    missing: RowAction = {"click":{"row":9999}}
                    turns: list[Turn] = [
                        ("apps",{"select":app.pid}),("computer",{}),
                        ("computer",{"view":1,"actions":[click,missing]}),
                        ("computer",{"view":1,"actions":[click]}),
                        ("computer",{"view":3,"actions":[missing]}),
                        ("computer",{"view":4,"actions":[missing]}),
                        ("computer",{"view":5,"actions":[missing]}),
                        ("computer",{"stop":True})]
                    label = 'step "café"\n'
                    tokens: dict[int,str | int | float] = {11:1,12:label,13:"stale",14:-12,15:1.5}
                    rows = [json.loads(line) for line in exchange(driver,app.pid,turns=turns,tokens=tokens)]
                    events = [(row["params"],rows[i+1]["id"]) for i,row in enumerate(rows)
                              if row.get("method")=="notifications/progress"]
                    self.assertEqual(events,[
                        ({"progressToken":label,"progress":1,"total":2,"message":"Step returned OK"},12),
                        ({"progressToken":-12,"progress":1,"total":1,"message":"Step failed"},14)])
                    self.assertTrue(selector.select(2))
                    self.assertIn("1 Select",app.stdout.readline())
                    self.assertFalse(selector.select(0.2))

    def test_modern_receipt(self) -> None:
        meta = {"io.modelcontextprotocol/protocolVersion":"2026-07-28"}
        frame = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                 "params":{"_meta":meta,"name":"computer","arguments":{"stop":True}}}
        raw = subprocess.check_output([BINARY,"mcp","--packed-mcp"],input=json.dumps(frame)+"\n",
                                      text=True,timeout=6)
        self.assertEqual(raw.count('"_meta":'),1)
        result = json.loads(raw)["result"]
        self.assertEqual(result["resultType"],"complete")
        self.assertEqual(result["_meta"]["io.modelcontextprotocol/serverInfo"]["name"],"ferro-desktop")
        self.assertIsNone(result["_meta"]["ai.cua/live"]["view"])

    def test_stopped_receipt(self) -> None:
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                turns: list[Turn] = [("computer",{"stop":True}),("computer",{}),
                    ("computer",{"view":42,"actions":[{"click":{"row":1}}]})]
                for line in exchange(driver,0,turns=turns):
                    row = json.loads(line)
                    if row.get("id",0)<10:
                        continue
                    result = row["result"]
                    self.assertEqual(result["isError"],row["id"]!=10)
                    info = result["_meta"]["ai.cua/live"]
                    for key in ("view","window","source"):
                        self.assertIsNone(info[key])
                    self.assertEqual(info["requested"],int(row["id"]==12))
                    self.assertEqual(info["unattempted"],info["requested"])
                    self.assertEqual(info["attempted"],0)
                    self.assertEqual(info["completed"],0)
                    self.assertFalse(info["missing_receipt"])
                    self.assertEqual(info["timeline"]["steps"],[])
                    self.assertIsNone(info["timeline"]["history"])
                    self.assertIsNone(info["timeline"]["window_change_ms"])
                    self.assertGreaterEqual(info["timeline"]["duration_ms"],0)

    def test_shorthand_delivery(self) -> None:
        bundle = build_fixture("FerroShort"+uuid.uuid4().hex[:12],"tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree,bundle)
        for driver in (PIN,BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                app = Fixture(bundle,"--textfield","--named-controls")
                try:
                    with selectors.DefaultSelector() as selector:
                        selector.register(app.stdout,selectors.EVENT_READ)
                        self.assertTrue(selector.select(5))
                        self.assertEqual(app.stdout.readline().strip(),"ready")
                        row: RowAction = {"click":1}
                        named: RowAction = {"click":"Review"}
                        turns: list[Turn] = [
                            ("apps",{"select":app.pid}),("computer",{}),
                            ("computer",{"view":1,"actions":[row,{"click":"  [1] "}]}),
                            ("computer",{"view":2,"actions":[row,{"set":["2","hidden"]}]}),
                            ("computer",{"view":3,"actions":[{"set":[5,"Row edit"]},named]}),
                            ("computer",{"view":4,"actions":[{"set":["Résumé privé","Name edit"]},row]}),
                            ("computer",{"stop":True})]
                        replies = {json.loads(line)["id"]:json.loads(line) for line in
                                   exchange(driver,app.pid,turns=turns) if "id" in json.loads(line)}
                        for index,done in ((12,0),(13,0),(14,2),(15,2)):
                            self.assertIn("result",replies[index],index)
                            result = replies[index]["result"]
                            info = result["_meta"]["ai.cua/live"]
                            self.assertEqual((info["requested"],info["attempted"],info["completed"]),
                                             (2,done,done),index)
                            self.assertEqual(result["isError"],done == 0)
                            self.assertNotIn("edit",json.dumps(info))
                        def view_text(index: int) -> str:
                            return "\n".join(part["text"] for part in replies[index]["result"]["content"]
                                             if part["type"] == "text")
                        self.assertIn("[5] AXTextField",view_text(13))
                        self.assertIn("Row edit",view_text(14))
                        self.assertIn("Name edit",view_text(15))
                        events = b""
                        while events.count(b"\n") < 2:
                            self.assertTrue(selector.select(2))
                            events += os.read(app.stdout.fileno(),1024)
                        first,second = events.decode().splitlines()
                        self.assertRegex(first,r"^1 Review active=")
                        self.assertRegex(second,r"^2 Select (One|Two) active=")
                        self.assertFalse(selector.select(0.2))
                finally:
                    app.close()

    def test_named_controls(self) -> None:
        bundle = build_fixture("FerroNames"+uuid.uuid4().hex[:12], "tests/fixtures/Windows.swift")
        self.addCleanup(shutil.rmtree, bundle)
        for driver in (PIN, BINARY):
            if driver == PIN and not PIN.exists():
                continue
            with self.subTest(driver=driver.name):
                app = Fixture(bundle, "--textfield", "--named-controls")
                try:
                    with selectors.DefaultSelector() as selector:
                        selector.register(app.stdout, selectors.EVENT_READ)
                        self.assertTrue(selector.select(5))
                        self.assertEqual(app.stdout.readline().strip(), "ready")
                        edit: RowAction = {"set":{"name":"  PRIVÉ  ", "value":"Private value"}}
                        exact: RowAction = {"click":{"name":"REVIEW"}}
                        blank: RowAction = {"click":{"name":"  "}}
                        ambiguous: RowAction = {"click":{"name":"rev"}}
                        absent: RowAction = {"click":{"name":"elect"}}
                        row: RowAction = {"click":{"row":1}}
                        turns: list[Turn] = [
                            ("apps",{"select":app.pid}), ("computer",{}),
                            ("computer",{"view":1,"actions":[edit, row]}),
                            ("computer",{"view":2,"actions":[ambiguous, exact]}),
                            ("computer",{"view":3,"actions":[absent]}),
                            ("computer",{"view":4,"actions":[exact]}),
                            ("computer",{"view":4,"actions":[row]}),
                            ("computer",{"view":6,"actions":[row,blank]}),
                            ("computer",{"stop":True})]
                        elapsed: dict[int,float] = {}
                        replies = {json.loads(line)["id"]: json.loads(line) for line in
                                   exchange(driver,app.pid,turns=turns,elapsed=elapsed) if "id" in json.loads(line)}
                        for i, requested, attempted, count in ((12,2,2,2),(13,2,1,0),(14,1,1,0),
                                                                (15,1,1,1),(16,1,0,0),(17,2,0,0)):
                            self.assertIn("result", replies[i], str(replies[i])[:140])
                            result = replies[i]["result"]
                            info = result["_meta"]["ai.cua/live"]
                            self.assertEqual(info["completed"],count,(i,str(result["content"][0])[:140]))
                            self.assertEqual((info["requested"],info["attempted"],info["unattempted"]),
                                             (requested,attempted,requested-attempted),i)
                            self.assertEqual(len(info["timeline"]["steps"]),attempted,i)
                            self.assertEqual(result["isError"],count == 0)
                            self.assertNotIn("Private value",json.dumps(info))
                            self.assertNotIn("PRIVÉ",json.dumps(info,ensure_ascii=False))
                        self.assertIn("Private value",str(replies[12]["result"]["content"]))
                        self.assertGreater(elapsed[14],2.0)
                        events = b""
                        while events.count(b"\n") < 2:
                            self.assertTrue(selector.select(2))
                            events += os.read(app.stdout.fileno(), 1024)
                        first, second = events.decode().splitlines()
                        self.assertRegex(first,r"^1 Select (One|Two) active=")
                        self.assertRegex(second,r"^2 Review active=")
                        self.assertFalse(selector.select(0.2))
                finally:
                    app.close()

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
                        for i in range(10,18):
                            info = rows[i]["result"]["_meta"]["ai.cua/live"]
                            self.assertNotIn("Ferro privé",json.dumps(info,ensure_ascii=False))
                            self.assertNotIn("Select One",json.dumps(info))
                            self.assertEqual(info["unattempted"],info["requested"]-info["attempted"])
                            self.assertIs(info["missing_receipt"],False)
                            timeline = info["timeline"]
                            steps = timeline["steps"]
                            self.assertEqual(len(steps),info["attempted"])
                            self.assertEqual(sum(step["ok"] for step in steps),info["completed"])
                            for step in steps:
                                self.assertEqual(set(step),{"action","start_ms","end_ms","ok"})
                                self.assertEqual(step["action"],"set" if i==12 else "click")
                                self.assertLessEqual(0,step["start_ms"])
                                self.assertLessEqual(step["start_ms"],step["end_ms"])
                                self.assertLessEqual(step["end_ms"],timeline["duration_ms"])
                            if i in (10,17):
                                self.assertIsNone(info["view"])
                                self.assertIsNone(info["window"])
                                continue
                            self.assertEqual(info["view"],i-10)
                            self.assertIn(f"window {info['window']}",text_at(i))
                            self.assertEqual(info["source"],"sampled")
                            if i>11:
                                self.assertEqual(timeline["history"]["window"],info["window"])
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
