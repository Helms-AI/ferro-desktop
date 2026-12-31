"""Optional macOS Chrome observation on a disposable profile and private sockets."""
from dataclasses import dataclass
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest

from build_library import BUILD
import test_browser_binding


@dataclass(frozen=True)
class Tab:
    page: str
    attachment: str
    window: str


def field(value: object, *keys: str) -> object:
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            raise ValueError(key)
        value = value[key]
    return value


def identifier(value: object, *keys: str) -> str:
    result = field(value,*keys)
    if not isinstance(result, str) or not result:
        raise ValueError(keys)
    return result


class Chrome:
    def __init__(self, reader: socket.socket, writer: socket.socket) -> None:
        self.reader = reader
        self.writer = writer
        self.pending = b""
        self.serial = 500

    def send(self, method: str, attachment: str = "", **params: str | bool) -> object:
        self.serial += 1
        message: dict[str, object] = {"id":self.serial,"method":method,"params":params}
        if attachment:
            message["sessionId"] = attachment
        self.writer.sendall(json.dumps(message).encode()+b"\0")
        while True:
            while b"\0" not in self.pending:
                chunk = self.reader.recv(65536)
                if not chunk:
                    raise EOFError(method)
                self.pending += chunk
            packet,self.pending = self.pending.split(b"\0",1)
            response: object = json.loads(packet)
            if isinstance(response,dict) and response.get("id")==self.serial:
                return field(response,"result")

    def tab(self, edition: str) -> Tab:
        page = identifier(self.send("Target.createTarget",url="about:blank"),"targetId")
        session = identifier(self.send("Target.attachToTarget",targetId=page,flatten=True),"sessionId")
        frame = identifier(self.send("Page.getFrameTree",session),"frameTree","frame","id")
        html = f'<title>Duplicate</title><p><span title="Edition {edition}">Yesterday</span></p>'
        self.send("Page.setDocumentContent",session,frameId=frame,html=html)
        window = field(self.send("Browser.getWindowForTarget",targetId=page),"windowId")
        if type(window) is not int:
            raise ValueError("windowId")
        return Tab(page,session,str(window))

    def observe(self, tab: Tab) -> str:
        descriptors = (self.reader.fileno(),self.writer.fileno())
        return subprocess.check_output([test_browser_binding.BrowserBinding.driver,"normal",
                                        *map(str,descriptors),tab.page,tab.attachment,tab.window],
                                       pass_fds=descriptors,text=True,timeout=8)


class LiveBrowser(unittest.TestCase):
    def test_duplicate_titles_and_closure(self) -> None:
        driver = test_browser_binding.BrowserBinding
        self.addCleanup(driver.doClassCleanups)
        driver.setUpClass()
        executable = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        writer,command = socket.socketpair()
        reader,response = socket.socketpair()
        with reader,writer,command,response,tempfile.TemporaryDirectory(dir=BUILD) as profile:
            # Duplicate both first in case an inherited end is already fd 3 or 4.
            launch = """import os,sys
r,w=os.dup(int(sys.argv[1])),os.dup(int(sys.argv[2]))
os.dup2(r,3)
os.dup2(w,4)
os.set_inheritable(3,True)
os.set_inheritable(4,True)
os.execv(sys.argv[3],sys.argv[3:])"""
            fds = (command.fileno(),response.fileno())
            browser = subprocess.Popen([sys.executable,"-c",launch,*map(str,fds),executable,
                                        "--user-data-dir="+str(Path(profile).resolve()),
                                        "--headless","--disable-background-networking","--disable-sync",
                                        "--no-first-run","--remote-debugging-pipe","about:blank"],
                                       pass_fds=fds,stderr=subprocess.DEVNULL)
            try:
                command.close()
                response.close()
                reader.settimeout(10)
                chrome = Chrome(reader,writer)
                first,second = chrome.tab("Alpha"),chrome.tab("Beta")
                self.assertEqual(first.window,second.window)
                self.assertNotEqual(first.page,second.page)
                for tab,expected in ((first,"Alpha"),(second,"Beta")):
                    text = chrome.observe(tab)
                    self.assertIn(f'description="Edition {expected}"',text)
                    self.assertIn('StaticText "Yesterday"',text)
                chrome.send("Target.closeTarget",targetId=first.page)
                for _ in range(100):
                    pages = field(chrome.send("Target.getTargets"),"targetInfos")
                    if isinstance(pages,list) and all(identifier(t,"targetId")!=first.page for t in pages):
                        break
                else:
                    self.fail("Chrome did not close the private tab")
                self.assertEqual(chrome.observe(first),"browser_binding_stale")
                self.assertIn("Edition Beta",chrome.observe(second))
            finally:
                browser.terminate()
                try:
                    browser.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    browser.kill()
                    browser.wait()
                    raise


if __name__ == "__main__":
    unittest.main()
