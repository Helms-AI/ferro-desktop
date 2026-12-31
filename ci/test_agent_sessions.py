"""Compare private session start, listing and repeatable end with the agent CLI."""
from pathlib import Path
import concurrent.futures
import json
import os
import select
import sqlite3
import subprocess
import tempfile
from typing import TypedDict
import unittest

class Activation(TypedDict):
    environment: str
    value: str

class Session(TypedDict, total=False):
    name: str | None
    session_id: str
    created_at: int
    ended_at: int | None
    trace: str
    artifacts: str
    activation: Activation
    sessions: list["Session"]
    removed: list[str]

class RunStatus(TypedDict):
    tracing: bool
    session_id: str
    artifacts: str

class TraceEvent(TypedDict, total=False):
    code: str
    event: str
    command: str
    session_id: str
    segment: str
    seq: int
    ok: bool

class Segment(TypedDict):
    event_count: int
    pid: int
    schema: int
    segment: str

class TracePage(TypedDict):
    events: list[TraceEvent]
    segments: list[Segment]
    returned_events: int
    matched_events: int
    total_events: int
    truncated: bool
    session_id: str
    trace: str

class Error(TypedDict):
    code: str

class Reply(TypedDict):
    command: str
    ok: bool
    data: Session
    error: Error

class TraceExport(TypedDict):
    path: str
    bytes: int
    total_events: int
    returned_events: int
    event_count: int
    truncated: bool
    screenshots_embedded: int
    screenshots_skipped: int

class McpData(TypedDict):
    session_id: str
    tracing: bool

class McpEnvelope(TypedDict):
    data: McpData
    error: Error
    ok: bool
    command: str

class AgentConnection(unittest.TestCase):
    def test_lifecycle_rejections(self) -> None:
        build = Path(".build").resolve()
        with tempfile.TemporaryDirectory(dir=build) as tmp:
            env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath}
            binary = build/"ferro-desktop"
            sid: str = json.loads(subprocess.check_output(
                [binary,"session","start"],cwd=tmp,env=env,timeout=10))["data"]["session_id"]
            cases = [
                ("session_start",'{"name":"two","name":"other"}'),
                ("session_start",'{"no_trace":true,"no_trace":false}'),
                ("session_start",'{"screenshots":true}'),
                ("session_end",'{"id":"bad/session"}'),
                ("session_end",'{"id":null}'),
                ("session_list",'{"session":"other"}'),
                ("trace_export",'{"out":"unsafe\\u0000file"}'),
                ("trace_show",'{"event":"a","event":"b"}'),
                ("trace_show",'{"limit":-1}'),
                ("trace_show",'{"limit":2147483648}'),
                ("trace_show",'{"limit":0.1}'),
                ("trace_show",'{"limit":"1"}'),
            ]
            lines = [f'{{"jsonrpc":"2.0","id":{i},"method":"tools/call","params":{{"name":"desktop_{name}","arguments":{args}}}}}'
                     for i,(name,args) in enumerate(cases)]
            raw = subprocess.check_output([binary,"--session",sid,"mcp"],cwd=tmp,env=env,timeout=10,
                                          text=True,input="\n".join(lines)+"\n")
            self.assertEqual(len(raw.splitlines()),len(cases))
            for row,(name,args) in zip(raw.splitlines(),cases,strict=True):
                with self.subTest(tool=name,args=args):
                    self.assertEqual(json.loads(row)["error"]["code"],-32602)
            self.assertFalse(Path(tmp,"unsafe").exists())
            listing: Session = json.loads(subprocess.check_output(
                [binary,"session","list"],cwd=tmp,env=env,timeout=10))["data"]
            self.assertEqual([(row["session_id"],row["ended_at"]) for row in listing["sessions"]],[(sid,None)])

    def test_mcp_lifecycle(self) -> None:
        build = Path(".build").resolve()
        for binary in (build/"agent-pin/target/debug/agent-desktop",build/"ferro-desktop"):
            with self.subTest(binary=binary.name), tempfile.TemporaryDirectory(dir=build) as tmp:
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                sid: str = json.loads(subprocess.check_output(
                    [binary,"session","start"],cwd=tmp,env=env,timeout=10))["data"]["session_id"]
                commands = [
                    ("session_start",{"name":"café","no_trace":True}),("session_list",{}),
                    ("trace_show",{"event":"command.","limit":1}),
                    ("trace_export",{"out":"report.html","limit":2}),
                    ("session_end",{}),("session_end",{}),("session_list",{}),
                ]
                messages = [
                    json.dumps({"id":1,"jsonrpc":"2.0","method":"initialize","params":{
                        "protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"test","version":"1"}}}),
                    '{"jsonrpc":"2.0","method":"notifications/initialized"}',
                    '{"jsonrpc":"2.0","method":"tools/list","id":2}',
                ]
                for index,(name,args) in enumerate(commands,3):
                    messages.append(json.dumps({"jsonrpc":"2.0","id":index,"method":"tools/call",
                                               "params":{"name":"desktop_"+name,"arguments":args}}))
                frames: dict[int,str] = {}
                with subprocess.Popen([binary,"--session",sid,"mcp"],cwd=tmp,env=env,text=True,
                                      stdin=subprocess.PIPE,stdout=subprocess.PIPE) as process:
                    assert process.stdin and process.stdout
                    try:
                        for message in messages:
                            process.stdin.write(message+"\n")
                            process.stdin.flush()
                            if "id" not in json.loads(message):
                                continue
                            self.assertTrue(select.select([process.stdout],[],[],6)[0])
                            reply = process.stdout.readline()
                            self.assertEqual(json.loads(reply)["id"],json.loads(message)["id"])
                            frames[json.loads(reply)["id"]] = reply
                    finally:
                        process.stdin.close()
                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=3)
                catalog = {t["name"] for t in json.loads(frames[2])["result"]["tools"]}
                self.assertFalse({"desktop_"+name for name,_ in commands}-catalog)
                def payload(index: int) -> str:
                    return json.dumps(json.loads(frames[index])["result"]["structuredContent"])
                start: Session = json.loads(payload(3))["data"]
                self.assertEqual((start["name"],start["trace"]),("café","off"))
                listing: Session = json.loads(payload(4))["data"]
                self.assertEqual({row["session_id"] for row in listing["sessions"]},{sid,start["session_id"]})
                page: TracePage = json.loads(payload(5))["data"]
                self.assertEqual(page["session_id"],sid)
                self.assertTrue(page["truncated"])
                self.assertEqual([e["command"] for e in page["events"]],["trace"])
                export: TraceExport = json.loads(payload(6))["data"]
                self.assertEqual(export["event_count"],2)
                self.assertEqual(Path(tmp,"report.html").stat().st_size,export["bytes"])
                end: Session = json.loads(payload(7))["data"]
                self.assertEqual(end["session_id"],sid)
                self.assertEqual(end,json.loads(payload(8))["data"])
                self.assertEqual(json.loads(payload(9))["error"]["code"],"INVALID_ARGS")

    def test_mcp_run(self) -> None:
        build = Path(".build").resolve()
        for binary in (build/"agent-pin/target/debug/agent-desktop",build/"ferro-desktop"):
            with self.subTest(binary=binary.name), tempfile.TemporaryDirectory(dir=build) as tmp:
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                def cli(*args: str) -> str:
                    return subprocess.check_output([binary,*args],cwd=tmp,env=env,timeout=10,text=True)
                sid: str = json.loads(cli("session","start"))["data"]["session_id"]
                with subprocess.Popen([binary,"--session",sid,"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                      env=env,cwd=tmp,text=True) as process:
                    def send(line: str) -> None:
                        assert process.stdin is not None
                        process.stdin.write(line+"\n")
                        process.stdin.flush()
                    def read() -> str:
                        assert process.stdout is not None
                        self.assertTrue(select.select([process.stdout],[],[],6)[0])
                        return process.stdout.readline()
                    def tool(index: int,name: str,token: str = "") -> McpEnvelope:
                        send(json.dumps({"jsonrpc":"2.0","id":index,"method":"tools/call",
                                         "params":{"name":name,"arguments":{"ref_id":token} if token else {}}}))
                        result: McpEnvelope = json.loads(read())["result"]["structuredContent"]
                        return result
                    try:
                        send(json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
                            "protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"test","version":"1"}}}))
                        self.assertIn("result",json.loads(read()))
                        send('{"jsonrpc":"2.0","method":"notifications/initialized"}')
                        active = tool(2,"desktop_status")
                        missing = tool(5,"desktop_get","@smissing:e1")
                        self.assertEqual(missing["error"]["code"],"SNAPSHOT_NOT_FOUND")
                        events: TracePage = json.loads(cli("--session",sid,"trace","show"))["data"]
                        cli("session","end",sid)
                        ended = tool(3,"desktop_status")
                        blocked = tool(4,"desktop_list_apps")
                        with self.subTest(stage="active"):
                            self.assertEqual(active["data"]["session_id"],sid)
                            self.assertTrue(active["data"]["tracing"])
                        with self.subTest(stage="trace"):
                            self.assertEqual([e["command"] for e in events["events"] if e["event"]=="command.end"],["status","get"])
                            failures = [e for e in events["events"] if e["event"]=="ref.resolve.error"]
                            self.assertEqual([e.get("code") for e in failures],["SNAPSHOT_NOT_FOUND"])
                        send(json.dumps({"jsonrpc":"2.0","id":6,"method":"tools/call",
                                         "params":{"name":"desktop_wait","arguments":{"ms":10}}}))
                        delayed: McpEnvelope = json.loads(read())["result"]["structuredContent"]
                        for row in (ended,blocked,delayed):
                            with self.subTest(command=row["command"]):
                                self.assertFalse(row["ok"])
                                self.assertEqual(row["error"]["code"],"INVALID_ARGS")
                    finally:
                        assert process.stdin is not None
                        process.stdin.close()
                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=3)

class TraceExports(unittest.TestCase):
    def test_default_directory_link(self) -> None:
        build = Path(".build").resolve()
        with tempfile.TemporaryDirectory(dir=build) as tmp:
            root = Path(tmp)
            target = root/"unrelated"
            target.mkdir(mode=0o700)
            (root/"sessions").symlink_to(target)
            env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath}
            binary = build/"ferro-desktop"
            sid: str = json.loads(subprocess.check_output(
                [binary,"session","start"],env=env,cwd=tmp,timeout=10))["data"]["session_id"]
            proc = subprocess.run([binary,"--session",sid,"trace","export"],env=env,cwd=tmp,
                                  capture_output=True,timeout=10)
            self.assertEqual(list(target.iterdir()),[])
            self.assertEqual(proc.returncode,1)

    def test_html(self) -> None:
        build = Path(".build").resolve()
        for binary in (build/"agent-pin/target/debug/agent-desktop",build/"ferro-desktop"):
            with self.subTest(binary=binary.name), tempfile.TemporaryDirectory(dir=build) as tmp:
                root = Path(tmp)
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                def call(*args: str, status: int = 0) -> str:
                    run = subprocess.run([binary,*args],env=env,cwd=tmp,text=True,capture_output=True,timeout=10)
                    self.assertEqual(run.returncode,status,run.stdout[:300])
                    return run.stdout
                sid: str = json.loads(call("session","start","--name","private-name"))["data"]["session_id"]
                env["AGENT_DESKTOP_SESSION"] = sid
                for index,(args,count) in enumerate([((),2),(("--limit","2","--out","nested/é.html"),2),
                                                     (("--out","complete.html","--limit","0"),8)]):
                    stats: TraceExport = json.loads(call("trace","export",*args))["data"]
                    file = root/stats["path"]
                    self.assertTrue(file.resolve().is_relative_to(root))
                    self.assertEqual(file.name,("trace-"+sid+".html","é.html","complete.html")[index])
                    self.assertEqual(file.stat().st_mode & 0o777,0o600)
                    self.assertEqual(file.stat().st_size,stats["bytes"])
                    self.assertEqual(stats["event_count"],count)
                    self.assertEqual(stats["returned_events"],count)
                    self.assertEqual(stats["total_events"],2+index*3)
                    self.assertEqual(stats["truncated"],index==1)
                    self.assertEqual((stats["screenshots_embedded"],stats["screenshots_skipped"]),(0,0))
                    html = file.read_text()
                    self.assertIn("<!DOCTYPE html>",html)
                    self.assertIn("command.start",html)
                    self.assertNotIn("private-name",html)
                if binary.name == "ferro-desktop":
                    self.assertNotIn("<script",html)
                    sentinel = root/"keep"
                    sentinel.write_text("preserve")
                    (root/"linked").symlink_to(sentinel)
                    for name in ["keep","linked"]:
                        call("trace","export","--out",name,status=1)
                        self.assertEqual(sentinel.read_text(),"preserve")
                    self.assertTrue((root/"linked").is_symlink())
                    with sqlite3.connect(root/"ferro-desktop-runs-v1.sqlite3") as db:
                        db.execute("UPDATE events SET payload=json_set(payload,'$.command',?) WHERE kind='command.start'",
                                   ("<script>alert(1)</script>",))
                    db.close()
                    call("trace","export","--out","escaped.html")
                    escaped = (root/"escaped.html").read_text()
                    self.assertNotIn("<script",escaped)
                    self.assertIn("&lt;script&gt;",escaped)
                    self.assertFalse(list(root.glob(".ferro-desktop-*")))

class AgentSessions(unittest.TestCase):
    def test_preserve_existing_database(self) -> None:
        binary = Path(".build/ferro-desktop").resolve()
        with tempfile.TemporaryDirectory(dir=Path(".build").resolve()) as tmp:
            root = Path(tmp)
            unrelated = root / "existing.sqlite3"
            with sqlite3.connect(unrelated) as db:
                db.execute("CREATE TABLE other_content(id INTEGER)")
            db.close()
            unrelated.chmod(0o600)
            original = unrelated.read_bytes()
            slot = root / "ferro-desktop-runs-v1.sqlite3"
            for link in (slot.symlink_to, slot.hardlink_to, lambda _: slot.write_bytes(original)):
                with self.subTest(link=link.__name__):
                    link(unrelated)
                    unrelated.write_bytes(original)
                    if not slot.is_symlink():
                        slot.chmod(0o600)
                    try:
                        proc = subprocess.run([binary,"session","start","--no-trace"],cwd=tmp,timeout=8,
                                              env={"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath},
                                              capture_output=True,text=True)
                        self.assertEqual(proc.returncode,1)
                        self.assertEqual(unrelated.read_bytes(),original)
                    finally:
                        slot.unlink()

    def test_isolated_roots(self) -> None:
        binary = Path(".build/ferro-desktop").resolve()
        with tempfile.TemporaryDirectory(dir=Path(".build").resolve()) as tmp:
            parent = Path(tmp)
            def call(root: Path, *args: str, status: int = 0) -> Reply:
                proc = subprocess.run([binary,"session",*args],cwd=tmp,text=True,capture_output=True,timeout=8,
                                      env={"HOME":tmp,"AGENT_DESKTOP_HOME":str(root),"PATH":os.defpath})
                self.assertEqual(proc.returncode,status,proc.stdout[:180])
                reply: Reply = json.loads(proc.stdout)
                return reply
            root = parent / "scope"
            root.mkdir(mode=0o700)
            alias = parent / "alias"
            alias.symlink_to(root)
            call(alias,"start","--no-trace",status=1)
            self.assertEqual(list(root.iterdir()),[])
            sid = call(root,"start","--name","private","--no-trace")["data"]["session_id"]
            self.assertEqual(call(parent,"list")["data"]["sessions"],[])
            call(parent,"end",sid,status=1)
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as workers:
                replies = list(workers.map(lambda _: call(root,"end",sid),range(8)))
            self.assertEqual(len({result["data"]["ended_at"] for result in replies}),1)
            self.assertTrue(all(item.stat().st_mode & 0o077 == 0 for item in root.iterdir()))

    def test_adapter_run(self) -> None:
        from test_embedded_inventory import BUILD, LIBRARY, PIN, REFERENCE, ROOT, compile_client
        for library, header in ((REFERENCE,PIN),(LIBRARY,ROOT/"embedded")):
            with self.subTest(library=library.name), tempfile.TemporaryDirectory(dir=BUILD) as tmp:
                binary = REFERENCE.parent/"agent-desktop" if library == REFERENCE else BUILD/"ferro-desktop"
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                def call(exe: Path,*args: str) -> str:
                    return subprocess.check_output([exe,*args],cwd=tmp,text=True,timeout=12,env=env)
                client = Path(tmp,"adapter")
                compile_client(header,library,client,"run_adapter.c")
                sid: str = json.loads(call(binary,"session","start"))["data"]["session_id"]
                rows = call(client,sid).splitlines()
                self.assertEqual([int(line.split()[0]) for line in rows],[0,0,-3,-13])
                active: TracePage = json.loads(call(binary,"--session",sid,"trace","show"))["data"]
                status = call(binary,"--session",sid,"status")
                call(binary,"session","end",sid)
                ended = call(client,sid).splitlines()
                with self.subTest(stage="ended"):
                    self.assertEqual(ended,["-10 null"]*4)
                for mode,raw in (("cli",status),("adapter",rows[0].split(" ",1)[1])):
                    with self.subTest(mode=mode):
                        info: RunStatus = json.loads(raw)["data"]
                        self.assertEqual(info["session_id"],sid)
                        self.assertTrue(info["tracing"])
                        self.assertEqual(info["artifacts"],"events")
                nested = [e for e in active["events"] if e["event"].startswith("ref.resolve.")]
                self.assertEqual([e["event"] for e in nested],["ref.resolve.start","ref.resolve.error"])
                self.assertEqual(nested[-1].get("code"),"SNAPSHOT_NOT_FOUND")
                completed = [e for e in active["events"] if e["event"]=="command.end"]
                self.assertEqual([e["command"] for e in completed],["status","wait","snapshot","execute_by_ref"])
                self.assertEqual([e.get("code") for e in completed],[None,None,"APP_NOT_FOUND","SNAPSHOT_NOT_FOUND"])

    def test_embedded_trace(self) -> None:
        from test_embedded_inventory import BUILD, LIBRARY, PIN, REFERENCE, ROOT, compile_client
        original = BUILD/"agent-pin/target/debug/agent-desktop"
        for library, header in ((REFERENCE,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")):
            with self.subTest(library=library.name,header=header.name), tempfile.TemporaryDirectory(dir=BUILD) as tmp:
                binary = original if library == REFERENCE else BUILD/"ferro-desktop"
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                def start(*options: str) -> str:
                    data: Session = json.loads(subprocess.check_output(
                        [binary,"session","start",*options],cwd=tmp,env=env,text=True,timeout=10))["data"]
                    return data["session_id"]
                client = Path(tmp,"reader")
                compile_client(header,library,client,"trace_reader.c")
                sid = start()
                off = start("--no-trace")
                subprocess.check_output([binary,"--session",sid,"session","list"],cwd=tmp,env=env,timeout=10)
                rows = subprocess.check_output([client,sid,off],cwd=tmp,env=env,text=True,timeout=12).splitlines()
                self.assertEqual(len(rows),5)
                for index,count in ((3,1),(4,11)):
                    report: TraceExport = json.loads(rows[index])["data"]
                    self.assertEqual(report["event_count"],count)
                    path = Path(tmp)/report["path"]
                    self.assertEqual(path.stat().st_size,report["bytes"])
                    self.assertIn("command.start",path.read_text())
                error: Reply = json.loads(rows[0])
                self.assertEqual(error["error"]["code"],"INVALID_ARGS")
                first: TracePage = json.loads(rows[1])["data"]
                last: TracePage = json.loads(rows[2])["data"]
                self.assertEqual(first["session_id"],sid)
                self.assertEqual([e["event"] for e in first["events"]],
                                 ["command.start","command.end","command.start"])
                self.assertEqual([item["event_count"] for item in last["segments"]],[3,4])
                self.assertEqual(last["events"][0]["seq"],3)
                self.assertEqual(last["matched_events"],3)
                self.assertEqual(last["events"][0]["command"],"trace")
                self.assertTrue(last["truncated"])

    def test_trace_migration(self) -> None:
        binary = Path(".build/ferro-desktop").resolve()
        with tempfile.TemporaryDirectory(dir=Path(".build").resolve()) as home:
            root = Path(home)
            store = root / "ferro-desktop-runs-v1.sqlite3"
            store.touch(mode=0o600)
            with sqlite3.connect(store) as db:
                db.executescript("PRAGMA application_id=1178882643;"
                    "CREATE TABLE runs(id TEXT PRIMARY KEY,label TEXT,created INTEGER NOT NULL,"
                    "ended INTEGER,scope TEXT NOT NULL UNIQUE);"
                    "INSERT INTO runs VALUES('run-slegacy','existing',1,NULL,lower(hex(randomblob(16))));")
            db.close()
            env = {"HOME":home,"AGENT_DESKTOP_HOME":home,"PATH":os.defpath}
            def run(*args: str) -> str:
                return subprocess.check_output([binary,*args],cwd=home,env=env,text=True,timeout=10)
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as workers:
                pages = list(workers.map(lambda _: run("--session","run-slegacy","session","list"),range(8)))
            for page in pages:
                row = json.loads(page)["data"]["sessions"][0]
                self.assertEqual((row["trace"],row["name"],row["created_at"]),("off","existing",1))
            active = json.loads(run("session","start"))["data"]["session_id"]
            env["AGENT_DESKTOP_SESSION"] = active
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as workers:
                list(workers.map(lambda _: run("session","list"),range(8)))
            trace: TracePage = json.loads(run("trace","show","--limit","0"))["data"]
            self.assertEqual(trace["total_events"],26)
            self.assertEqual(len(trace["segments"]),9)
            self.assertEqual({event["session_id"] for event in trace["events"]},{active})
            for segment in trace["segments"]:
                actual = [row["seq"] for row in trace["events"] if row["segment"]==segment["segment"]]
                self.assertEqual(actual,list(range(segment["event_count"])))

    def test_trace(self) -> None:
        for binary in (Path(".build/agent-pin/target/debug/agent-desktop").resolve(),
                       Path(".build/ferro-desktop").resolve()):
            with self.subTest(binary=binary.name), tempfile.TemporaryDirectory(dir=Path(".build").resolve()) as home:
                env={"HOME":home,"AGENT_DESKTOP_HOME":home,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                def run(*args: str, status: int=0) -> TracePage:
                    proc = subprocess.run([binary,*args],env=env,cwd=home,timeout=8,capture_output=True,text=True)
                    self.assertEqual(proc.returncode,status,proc.stdout[:160])
                    result = json.loads(proc.stdout)
                    self.assertEqual(result["ok"],status==0)
                    if args[0]=="trace":
                        self.assertNotIn("private display name",proc.stdout)
                    page: TracePage = result.get("data",{})
                    return page
                run("trace","show",status=1)
                disabled = run("session","start","--no-trace")["session_id"]
                run("--session",disabled,"trace","show",status=1)
                start = run("session","start","--name","private display name")
                self.assertEqual(start["trace"],"on")
                sid = start["session_id"]
                env["AGENT_DESKTOP_SESSION"] = sid
                run("session","list")
                page = run("trace","show","--limit","0")
                self.assertEqual(page["session_id"],sid)
                self.assertEqual([row["event"] for row in page["events"]],
                                 ["trace.meta","command.start","command.end","trace.meta","command.start"])
                self.assertEqual([row["seq"] for row in page["events"]],[0,1,2,0,1])
                self.assertTrue(page["events"][2]["ok"])
                self.assertEqual(page["events"][2]["command"],"session")
                self.assertEqual([seg["event_count"] for seg in page["segments"]],[3,2])
                self.assertEqual(page["returned_events"],5)
                self.assertEqual(page["total_events"],5)
                self.assertFalse(page["truncated"])
                selected = run("trace","show","--event","command.","--limit","2")
                self.assertEqual(selected["matched_events"],5)
                self.assertEqual(selected["total_events"],8)
                self.assertTrue(selected["truncated"])
                self.assertEqual([row["event"] for row in selected["events"]],["command.end","command.start"])
                run("get","@smissing:e1",status=1)
                failed = run("trace","show","--event","command.end","--limit","1")["events"][0]
                self.assertEqual(failed["command"],"get")
                self.assertFalse(failed["ok"])
                self.assertEqual(failed.get("code"),"SNAPSHOT_NOT_FOUND")
                run("click","@smissing:e1",status=1)
                errors = run("trace","show","--event","ref.resolve.")["events"]
                self.assertEqual([e["event"] for e in errors],["ref.resolve.start","ref.resolve.error"]*2)
                self.assertEqual([e.get("code") for e in errors[1::2]],["SNAPSHOT_NOT_FOUND"]*2)
                if binary.name == "ferro-desktop":
                    self.assertNotIn("smissing",json.dumps(errors))
                self.assertEqual(run("trace","show","--event","unknown")["events"],[])
                run("session","end")
                run("trace","show",status=1)

    def test_active_collection(self) -> None:
        build = Path(".build").resolve()
        for binary in (build/"agent-pin/target/debug/agent-desktop",build/"ferro-desktop"):
            for tracing in [True,False]:
                with self.subTest(binary=binary.name,tracing=tracing), tempfile.TemporaryDirectory(dir=build) as tmp:
                    env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                    def run(*args: str) -> Session:
                        result: Reply = json.loads(subprocess.check_output(
                            [binary,*args],cwd=tmp,env=env,timeout=10,text=True))
                        return result["data"]
                    options = [] if tracing else ["--no-trace"]
                    sid = run("session","start",*options)["session_id"]
                    with subprocess.Popen([binary,"--session",sid,"wait","12000"],cwd=tmp,env=env,
                                          stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                        try:
                            assert proc.stdout is not None
                            self.assertFalse(select.select([proc.stdout],[],[],0.4)[0])
                            run("session","end",sid)
                            removed = run("session","gc","--ended")["removed"]
                            self.assertIsNone(proc.poll())
                            self.assertEqual(removed,[])
                        finally:
                            if proc.poll() is None:
                                proc.kill()
                            proc.wait(timeout=3)
                    self.assertEqual(run("session","gc","--ended")["removed"],[sid])

    def test_collection_race(self) -> None:
        build = Path(".build").resolve()
        binary = build/"ferro-desktop"
        with tempfile.TemporaryDirectory(dir=build) as tmp:
            env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath}
            def call(*args: str) -> str:
                return subprocess.check_output([binary,*args],cwd=tmp,env=env,timeout=10,text=True)
            sid: str = json.loads(call("session","start"))["data"]["session_id"]
            report: TraceExport = json.loads(call("--session",sid,"trace","export"))["data"]
            path = Path(report["path"])
            previous = path.read_bytes()
            call("session","end",sid)
            def collect(_: int) -> list[str]:
                reply: Reply = json.loads(call("session","gc","--ended"))
                return reply["data"]["removed"]
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as workers:
                removed = [item for group in workers.map(collect,range(8)) for item in group]
            self.assertEqual(removed,[sid])
            self.assertEqual(path.read_bytes(),previous)
            self.assertEqual(json.loads(call("session","list"))["data"]["sessions"],[])

    def test_collection(self) -> None:
        build = Path(".build").resolve()
        for binary in (build/"agent-pin/target/debug/agent-desktop",build/"ferro-desktop"):
            with self.subTest(binary=binary.name), tempfile.TemporaryDirectory(dir=build) as tmp:
                env = {"HOME":tmp,"AGENT_DESKTOP_HOME":tmp,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                def run(*args: str) -> Session:
                    result = subprocess.run([binary,*args],env=env,cwd=tmp,timeout=10,text=True,capture_output=True)
                    self.assertEqual(result.returncode,0,result.stdout[:160])
                    response: Reply = json.loads(result.stdout)
                    return response["data"]
                active = run("session","start")["session_id"]
                recent = run("session","start")["session_id"]
                quiet = run("session","start","--no-trace")["session_id"]
                for sid in [recent,quiet]:
                    run("--session",sid,"session","list")
                    run("session","end",sid)
                for args in [("--older-than","1h"),("--older-than","-1"),("--ended","--ended")]:
                    failure = subprocess.run([binary,"session","gc",*args],env=env,cwd=tmp,timeout=10,
                                             text=True,capture_output=True)
                    self.assertNotEqual(failure.returncode,0)
                self.assertEqual(run("session","gc","--older-than","3600")["removed"],[])
                self.assertEqual(run("session","gc")["removed"],[quiet])
                self.assertEqual(run("session","gc","--ended")["removed"],[recent])
                self.assertEqual(run("session","gc","--ended")["removed"],[])
                self.assertEqual(run("session","gc","--older-than","0")["removed"],[])
                other = run("session","start","--no-trace")["session_id"]
                run("session","end",other)
                frames = [
                    {"id":1,"jsonrpc":"2.0","method":"initialize","params":{
                        "protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"test","version":"1"}}},
                    {"jsonrpc":"2.0","method":"notifications/initialized"},
                    {"id":2,"jsonrpc":"2.0","method":"tools/call","params":{
                        "name":"desktop_session_gc","arguments":{"ended":True,"older_than":0}}},
                ]
                raw = subprocess.check_output([binary,"mcp"],env=env,cwd=tmp,text=True,timeout=15,
                                              input="".join(json.dumps(frame)+"\n" for frame in frames))
                response = next(json.loads(row) for row in raw.splitlines() if json.loads(row).get("id")==2)
                self.assertEqual(response["result"]["structuredContent"]["data"]["removed"],[other])
                self.assertEqual([r["session_id"] for r in run("session","list")["sessions"]],[active])
                if binary.name=="ferro-desktop":
                    with sqlite3.connect(Path(tmp,"ferro-desktop-runs-v1.sqlite3")) as db:
                        self.assertEqual(db.execute("SELECT count(*) FROM events WHERE run=?",(recent,)).fetchone(),(0,))
                    db.close()
                    refused = subprocess.run([binary,"--session",recent,"status"],env=env,cwd=tmp,
                                             timeout=10,text=True,capture_output=True)
                    self.assertEqual(json.loads(refused.stdout)["error"]["code"],"INVALID_ARGS")

    def test_lifecycle(self) -> None:
        for binary in (Path(".build/agent-pin/target/debug/agent-desktop").resolve(),
                       Path(".build/ferro-desktop").resolve()):
            with self.subTest(binary=binary.name), tempfile.TemporaryDirectory(dir=Path(".build").resolve()) as home:
                env={"HOME":home,"AGENT_DESKTOP_HOME":home,"PATH":os.defpath,"DO_NOT_TRACK":"1"}
                def call(*args: str, rejected: bool=False) -> Session:
                    proc=subprocess.run([binary,"session",*args],cwd=home,env=env,timeout=10,text=True,capture_output=True)
                    self.assertEqual(proc.returncode,1 if rejected else 0,proc.stdout[:255])
                    reply: Reply=json.loads(proc.stdout)
                    self.assertEqual(reply["command"],"session")
                    self.assertEqual(reply["ok"],not rejected)
                    if rejected:
                        self.assertEqual(reply["error"]["code"],"INVALID_ARGS")
                        return {}
                    return reply["data"]
                call("end",rejected=True)
                for invalid in ("","bad\nname","x"*129,"α"*65,"c1\u0081"):
                    call("start","--no-trace","--name",invalid,rejected=True)
                call("start","--no-trace","--screenshots",rejected=True)
                self.assertEqual(call("list")["sessions"],[])
                first=call("start","--name","α name","--no-trace")
                self.assertEqual(first["trace"],"off")
                self.assertEqual(first["artifacts"],"events")
                sid=first["session_id"]
                self.assertEqual(first["activation"],{"environment":"AGENT_DESKTOP_SESSION","value":sid})
                second=call("start","--name","α name","--no-trace")
                self.assertNotEqual(second["session_id"],sid)
                call("end","α-name",rejected=True)
                env["AGENT_DESKTOP_SESSION"]=sid
                end=call("end")
                self.assertEqual(end["session_id"],sid)
                self.assertEqual(call("end",sid),end)
                for prefix, code in (([], "INVALID_ARGS"), (["--session","other"], "SNAPSHOT_NOT_FOUND")):
                    proc = subprocess.run([binary,*prefix,"get","@smissing:e1"],cwd=home,env=env,
                                          timeout=8,capture_output=True,text=True)
                    self.assertEqual(proc.returncode,1)
                    self.assertEqual(json.loads(proc.stdout)["error"]["code"],code)
                call("list",rejected=True)
                call("start","--no-trace",rejected=True)
                del env["AGENT_DESKTOP_SESSION"]
                rows={row["session_id"]:row for row in call("list")["sessions"]}
                self.assertEqual(set(rows),{sid,second["session_id"]})
                self.assertEqual(rows[sid]["name"],"α name")
                self.assertEqual(rows[sid]["ended_at"],end["ended_at"])
                self.assertIsNone(rows[second["session_id"]]["ended_at"])
                call("end",second["session_id"])
                for label in ("  ","田"*42+"α",'quote " and slash /'):
                    row=call("start","--name",label,"--no-trace")
                    self.assertEqual(row["name"],label)
                    call("end",row["session_id"])

if __name__=="__main__":
    unittest.main()
