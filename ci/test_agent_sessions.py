"""Compare private session start, listing and repeatable end with the agent CLI."""
from pathlib import Path
import concurrent.futures
import json
import os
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

class TraceEvent(TypedDict, total=False):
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
                self.assertEqual(len(rows),3)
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
                self.assertEqual(run("trace","show","--event","unknown")["events"],[])
                run("session","end")
                run("trace","show",status=1)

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
