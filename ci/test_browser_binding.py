"""Exercise a private Chrome pipe. No user profiles or listening ports."""
import json
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import unittest

from build_library import BUILD, ROOT


class BrowserBinding(unittest.TestCase):
    driver: Path

    @classmethod
    def setUpClass(cls) -> None:
        scratch = tempfile.TemporaryDirectory(dir=BUILD)
        cls.addClassCleanup(scratch.cleanup)
        stage = Path(scratch.name)
        cls.driver = stage / "observe"
        source = shutil.copytree(ROOT / "src", stage / "src")
        state = source / "browser_state.ferro"
        state.write_text(state.read_text().replace("pub fn sole_browser_window(","pub fn real_browser_window("))
        entry = source / "main.ferro"
        entry.write_text(entry.read_text().replace("pub fn main()", "pub fn desktop_main()") + """
pub fn sole_browser_window(pid: i32, number: u64) -> Ptr {
    if pid != getpid() || number != 19u64 { return Ptr.null() }
    return CFRetain(new_map())
}

pub fn main() -> u8 {
    let pool: Ptr = objc_autoreleasePoolPush()
    let sessions: StdioSessions = open_stdio_sessions()
    let mode: str = std.sys.Env.raw_arg(1u64)
    let fd: i32 = decimal_digits(std.sys.Env.raw_arg(2u64)).to_i32()
    let writer: i32 = decimal_digits(std.sys.Env.raw_arg(3u64)).to_i32()
    let now: u64 = monotonic_ms()
    if !write_binding(sessions.db,"one",now,"first",true,"") { return 2u8 }
    if mode == "repeat" || mode == "navigated" || mode == "inspect" || mode == "multiple" || mode == "extension" || mode == "devtools" || mode == "changed" {
        let entry: Ptr = new_map()
        put(entry,"owner",ns_string("one"))
        put(entry,"generation",ns_string("first"))
        put(entry,"instance",ns_string(process_instance(getpid())))
        put(entry,"fd",pid_number(fd))
        let result: str = inspect_browser_entry(entry,sessions,getpid(),19u64,"{\\\"query\\\":\\\"Edition\\\"}")
        std.sys.Stdio.write_out(result)
        if mode == "repeat" {
            std.sys.Stdio.write_out("\\n")
            let next: str = inspect_browser_entry(entry,sessions,getpid(),19u64,"{\\\"include_snapshot\\\":true}")
            std.sys.Stdio.write_out(next)
            std.sys.Stdio.write_out("\\n")
            let id: str = quoted(browser_string(entry,"tab"))
            let selection: str = "{\\\"tab_id\\\":${id}}"
            std.sys.Stdio.write_out(inspect_browser_entry(entry,sessions,getpid(),19u64,selection))
        }
        let _ = sqlite3_close(sessions.db)
        objc_autoreleasePoolPop(pool)
        return 0u8
    }
    let channel: BrowserPipe = browser_pipe(fd,writer)
    let tab: BrowserTab = new_browser_tab(channel,sessions,"one","first",std.sys.Env.raw_arg(4u64),
        std.sys.Env.raw_arg(5u64),std.sys.Env.raw_arg(6u64))
    if mode == "replaced" {
        release_browser_pipe(mut channel)
        channel = browser_pipe(fd,writer)
    }
    let target: str = tab.target
    let selected: str = tab.id
    if mode == "raw" { selected = tab.page }
    if mode == "stale" { let _ = write_binding(sessions.db,"one",now,"second",true,"") }
    if mode == "ended" { let _ = write_binding(sessions.db,"one",now,"",false,"") }
    if mode == "foreign" { target = "bt-other" }
    let label: str = if mode == "other" { "two" } else { "one" }
    let result: BrowserObservation = observe_browser_tab(mut channel,sessions,label,tab,target,selected,"Edition",now+2000u64)
    if mode == "recover" && result.error == "browser_binding_stale" {
        result = observe_browser_tab(mut channel,sessions,label,tab,target,selected,"Edition",now+2000u64)
    }
    release_browser_pipe(mut channel)
    let _ = sqlite3_close(sessions.db)
    if result.error == "" { std.sys.Stdio.write_out(result.text) }
    else { std.sys.Stdio.write_out(result.error) }
    objc_autoreleasePoolPop(pool)
    0u8
}
""")
        subprocess.run([BUILD / "release/ferro", "build", "--plugger", "plugger.lock",
                        source, "-o", cls.driver], cwd=ROOT, check=True)

    def observe(self, mode: str) -> tuple[str, list[str]]:
        calls: list[str] = []
        host, child = socket.socketpair()
        with host, child:
            host.settimeout(5)
            fd = str(child.fileno())
            with subprocess.Popen([self.driver,mode,fd,fd,"page","private","42"],
                                  pass_fds=(child.fileno(),),stdout=subprocess.PIPE) as client:
                child.close()
                pending = b""
                while True:
                    chunk = host.recv(4096)
                    if not chunk:
                        break
                    pending += chunk
                    while b"\0" in pending:
                        packet, pending = pending.split(b"\0",1)
                        request = json.loads(packet)
                        method = request["method"]
                        calls.append(method)
                        if mode == "repeat":
                            self.assertEqual(request["id"],len(calls)+1)
                        if mode == "timeout":
                            continue
                        attached = method not in ("Browser.getWindowForTarget","Target.getTargets","Target.attachToTarget")
                        self.assertEqual(request.get("sessionId"),"private" if attached else None)
                        result: object
                        if method == "Target.getTargets":
                            page = {"type":"page","targetId":"page","title":"Edition",
                                    "url":"chrome-extension://private" if mode=="extension" else
                                          "devtools://inspect" if mode=="devtools" else "about:blank"}
                            if mode=="navigated" and calls.count(method)>1:
                                page["url"]="https://example.invalid/changed"
                            pages = [page]
                            if mode=="multiple" or (mode=="changed" and calls.count(method)>1):
                                pages.append(page|{"targetId":"other"})
                            result = {"targetInfos":pages}
                        elif method == "Target.attachToTarget":
                            self.assertEqual(request["params"],{"targetId":"page","flatten":True})
                            result = {"sessionId":"private"}
                        elif method == "Target.getTargetInfo":
                            result = {"targetInfo":{"type":"page","targetId":"page"}}
                        elif method == "Browser.getWindowForTarget":
                            self.assertEqual(request["params"]["targetId"],"page")
                            result = {"windowId":43 if mode == "moved" and calls.count(method)>1 else 42}
                        elif method == "Page.enable":
                            result = {}
                        elif method == "Page.getFrameTree":
                            changed = mode == "navigation" and calls.count(method)>1
                            result = {"frameTree":{"frame":{"id":"main","loaderId":"new" if changed else "original"}}}
                        elif method == "Accessibility.getFullAXTree":
                            result = {"nodes":[{"nodeId":"a","role":{"value":"generic"},
                                                "description":{"value":"Edition 12"}}]}
                        else:
                            self.fail(method)
                        reply: dict[str, object] = {"id":request["id"],"result":result}
                        if attached:
                            reply["sessionId"] = "incorrect" if mode=="wrong_session" else "private"
                        if mode=="closed":
                            reply = {"id":request["id"],"sessionId":"private",
                                     "error":{"code":-32001,"message":"Session with given id not found."}}
                        wire = json.dumps(reply).encode()+b"\0"
                        if method=="Accessibility.getFullAXTree" and (mode in ("event","dialog","other_event","loading") or (mode == "recover" and calls.count(method)==1)):
                            event = {"sessionId":"sibling" if mode=="other_event" else "private",
                                     "method":"Page.javascriptDialogOpening" if mode=="dialog" else "Page.navigatedWithinDocument"}
                            if mode=="loading":
                                event["method"]="Page.frameStartedLoading"
                            wire = json.dumps(event).encode()+b"\0"+wire
                        host.sendall(wire[:3])
                        host.sendall(wire[3:])
                output,_ = client.communicate(timeout=5)
                self.assertEqual(client.returncode,0)
                return output.decode(),calls

    def test_window_inspection(self) -> None:
        text,calls = self.observe("inspect")
        binding = json.loads(text)["structuredContent"]
        self.assertIn("Edition 12",binding["snapshot"])
        self.assertEqual(binding["tabs"][0]["tab_id"],binding["tab_id"])
        self.assertEqual(calls.count("Target.getTargets"),2)
        for mode in ("multiple","changed","extension","devtools","navigated"):
            with self.subTest(mode=mode):
                text,calls = self.observe(mode)
                denied = json.loads(text)["structuredContent"]
                self.assertNotIn("snapshot",denied)
                self.assertNotIn("tabs",denied)
                if mode not in ("changed","navigated"):
                    self.assertEqual(calls,["Target.getTargets"])

    def test_repeat_inspection(self) -> None:
        text,calls = self.observe("repeat")
        first,second,selection = [json.loads(line)["structuredContent"] for line in text.splitlines()]
        self.assertNotIn("snapshot",selection)
        self.assertEqual(selection["tab_id"],first["tab_id"])
        self.assertEqual(first["target_id"],second["target_id"])
        self.assertEqual(first["tab_id"],second["tab_id"])
        self.assertEqual(calls.count("Target.attachToTarget"),1)
        self.assertEqual(calls.count("Accessibility.getFullAXTree"),2)

    def test_bound_pipe(self) -> None:
        for mode in ("normal","other_event"):
            text,calls = self.observe(mode)
            self.assertEqual(text,'[0] generic "" description="Edition 12"')
            self.assertEqual(calls.count("Accessibility.getFullAXTree"),1)

    def test_ownership_before_read(self) -> None:
        for mode in ("foreign","stale","other","ended","raw","replaced"):
            with self.subTest(mode=mode):
                error,calls = self.observe(mode)
                self.assertEqual(calls,[])
                self.assertEqual(error,"browser_tab_not_found" if mode=="raw" else "browser_binding_stale")

    def test_discard_partial_result(self) -> None:
        for mode in ("navigation","moved","event","wrong_session","dialog","closed","loading"):
            with self.subTest(mode=mode):
                output,_ = self.observe(mode)
                self.assertEqual(output,"browser_action_unavailable" if mode=="dialog" else "browser_binding_stale")

    def test_recover_after_navigation(self) -> None:
        output,calls = self.observe("recover")
        self.assertEqual(output,'[0] generic "" description="Edition 12"')
        self.assertEqual(calls.count("Accessibility.getFullAXTree"),2)

    def test_timeout(self) -> None:
        self.assertEqual(self.observe("timeout")[0],"browser_action_unavailable")


if __name__ == "__main__":
    unittest.main()
