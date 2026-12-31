"""Optional macOS Chrome observation on a disposable profile and private sockets."""
from dataclasses import dataclass
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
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
    def test_active_tab_with_duplicate_titles(self) -> None:
        # Only the native window lookup is simulated. Use the same duplex
        # socket layout as a browser prepared by the MCP session.
        driver = test_browser_binding.BrowserBinding
        self.addCleanup(driver.doClassCleanups)
        driver.setUpClass()
        host,child = socket.socketpair()
        launch = """import os,sys
fd=os.dup(int(sys.argv[1]))
for target in (3,4):
    os.dup2(fd,target)
    os.set_inheritable(target,True)
os.execv(sys.argv[2],sys.argv[2:])"""
        executable = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        with host,child,tempfile.TemporaryDirectory(dir=BUILD) as profile:
            browser = subprocess.Popen([sys.executable,"-c",launch,str(child.fileno()),executable,
                                        "--user-data-dir="+str(Path(profile).resolve()),
                                        "--headless","--disable-background-networking","--disable-sync",
                                        "--no-first-run","--remote-debugging-pipe","about:blank"],
                                       pass_fds=(child.fileno(),),stderr=subprocess.DEVNULL)
            try:
                child.close()
                host.settimeout(10)
                chrome = Chrome(host,host)
                initial = field(chrome.send("Target.getTargets"),"targetInfos")
                assert isinstance(initial,list)
                blank, = [identifier(t,"targetId") for t in initial if field(t,"type")=="page"]
                alpha,beta = chrome.tab("Alpha"),chrome.tab("Beta")
                self.assertEqual(alpha.window,beta.window)
                chrome.send("Target.closeTarget",targetId=blank)
                until = time.monotonic()+5
                while time.monotonic()<until:
                    time.sleep(0.05)
                    targets = field(chrome.send("Target.getTargets"),"targetInfos")
                    assert isinstance(targets,list)
                    pages = [t for t in targets if field(t,"type")=="page"]
                    if len(pages)==2 and all(field(t,"title")=="Duplicate" for t in pages):
                        break
                else:
                    self.fail("Two pages with the fixture title were expected")
                fd = host.fileno()
                text = subprocess.check_output([driver.driver,"repeat",str(fd),str(fd)],
                                               text=True,pass_fds=(fd,),timeout=15)
                first,second,selected = [field(json.loads(line),"structuredContent") for line in text.splitlines()]
                tabs = field(first,"tabs")
                assert isinstance(tabs,list)
                self.assertEqual(len(tabs),2)
                self.assertEqual(len({identifier(t,"tab_id") for t in tabs}),2)
                active, = [identifier(t,"tab_id") for t in tabs if field(t,"active") is True]
                for read in (first,second,selected):
                    self.assertEqual(read.get("status") if isinstance(read,dict) else None,"ok",read)
                    self.assertEqual(identifier(read,"tab_id"),active)
                    self.assertEqual(identifier(read,"target_id"),identifier(first,"target_id"))
                self.assertIn("Edition Beta",identifier(first,"snapshot"))
                self.assertIn("Edition Beta",identifier(second,"snapshot"))
                self.assertNotIn(alpha.page,text)
                self.assertNotIn(beta.page,text)
            finally:
                browser.terminate()
                try:
                    browser.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    browser.kill()
                    browser.wait()
                    raise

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
                until = time.monotonic()+5
                while time.monotonic()<until:
                    time.sleep(0.05)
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
