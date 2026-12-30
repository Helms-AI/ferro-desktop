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
