"""Exercise Firefox ESR with an offline profile inside ci/test-firefox.sh."""
import json
from pathlib import Path
import subprocess
import time
import unittest
from typing import TypedDict

class Bounds(TypedDict):
    x: float
    y: float
    width: float
    height: float

class Element(TypedDict, total=False):
    bounds: Bounds
    role: str
    name: str
    ref_id: str
    available_actions: list[str]
    children: list["Element"]

def named(node: Element, name: str) -> Element:
    if node.get("name") == name:
        return node
    for child in node.get("children", []):
        found = named(child, name)
        if found:
            return found
    return {}

def any_page_control(node: Element, ref: str, page: bool = False) -> bool:
    page = page or (node.get("role") == "webarea" and node.get("name") == "Catalog")
    if node.get("ref_id") == ref:
        return page
    return any(any_page_control(child,ref,page) for child in node.get("children",[]))

def x11(*args: str) -> str:
    return subprocess.check_output(["xdotool", *args], text=True, timeout=4).strip()

class Firefox(unittest.TestCase):
    def launch(self, *args: str) -> None:
        process = subprocess.Popen(args, stdout=subprocess.DEVNULL)
        self.addCleanup(process.wait, timeout=6)
        self.addCleanup(process.terminate)

    def wait_title(self, title: str) -> None:
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            windows = subprocess.run(["xdotool","search","--onlyvisible","--name","^"+title+" — Mozilla Firefox$"],capture_output=True,timeout=3)
            if windows.returncode == 0 and windows.stdout.strip():
                return
            time.sleep(.1)
        self.fail("missing Firefox title " + title)

    def exercise(self, binary: str, name: str, role: str, title: str) -> None:
        self.launch("firefox-esr","--no-remote","--profile","/tmp/profile",
                    Path("tests/fixtures/firefox.html").resolve().as_uri())
        self.wait_title("Catalog")
        self.launch("xmessage","-title","Focus witness","-geometry","160x80+800+600","Keep focus")
        guard = x11("search","--sync","--onlyvisible","--name","^Focus witness$")
        x11("windowactivate","--sync",guard)
        pointer = x11("getmouselocation","--shell")
        prefix = [binary,"--session","catalog"]
        listing = json.loads(subprocess.check_output([*prefix,"list-windows","--app","firefox-esr"],timeout=10))
        browser, = [row for row in listing["data"] if row["title"].startswith("Catalog")]
        self.assertFalse(browser["is_focused"])
        self.assertTrue(browser["visible"])
        scope = ["--app","firefox-esr","--window-id",browser["id"]]
        if role == "link":
            waited = subprocess.run([*prefix,"wait","--app","firefox-esr","--text",name,"--timeout","3500"],capture_output=True,timeout=10)
            self.assertEqual(waited.returncode,0,waited.stdout[:400])
            result = json.loads(waited.stdout)["data"]
            self.assertTrue(result["found"])
            self.assertEqual(result["role"],role)
            self.assertTrue(result["ref"].startswith("@"+result["snapshot_id"]+":e"))
            ready = subprocess.run([*prefix,"wait","--element",result["ref"],"--predicate","visible","--timeout","3500"],capture_output=True,timeout=10)
            self.assertEqual(ready.returncode,0,ready.stdout[:400])
            self.assertTrue(json.loads(ready.stdout)["data"]["observed"]["visible"])
        # Text can be exposed before Firefox publishes component extents.
        # Refresh observations only. Never retry an action.
        layout_deadline = time.monotonic() + 4
        while True:
            raw = subprocess.check_output([*prefix,"snapshot",*scope,"--include-bounds"],text=True,timeout=12)
            self.assertEqual(json.loads(raw)["data"]["window"]["id"],browser["id"])
            self.assertNotIn("private-test-marker",raw)
            root: Element = json.loads(raw)["data"]["tree"]
            control = named(root,name)
            self.assertEqual(control.get("role"),role)
            if "bounds" in control:
                break
            if time.monotonic() >= layout_deadline:
                self.fail(f"Firefox did not publish bounds for {role} {name}")
            time.sleep(.1)
        self.assertGreater(control["bounds"]["width"],0)
        self.assertGreater(control["bounds"]["height"],0)
        if role == "checkbox":
            self.assertIn("ref_id",control)
        else:
            self.assertIn("Click",control.get("available_actions",[]))
        self.assertTrue(any_page_control(root,ref=control["ref_id"]))
        ref = control["ref_id"]
        if role == "button":
            disclosure = named(root,"Shipping options")["ref_id"]
            expanded = json.loads(subprocess.check_output([*prefix,"is",disclosure,"--property","expanded"],timeout=10))["data"]
            self.assertEqual(expanded,{"ref":disclosure,"property":"expanded","applicable":True,"result":True})
            states = json.loads(subprocess.check_output([*prefix,"get",disclosure,"--property","states"],timeout=10))["data"]
            self.assertIn("expanded",states["value"])
            for action,expected in (("collapse","Collapsed 1"),("collapse","Collapsed 1"),("expand","Expanded 2")):
                result = subprocess.run([*prefix,action,disclosure],capture_output=True,timeout=10)
                self.assertEqual(result.returncode,0,result.stdout[:500])
                self.wait_title(expected)
                self.assertEqual(x11("getwindowfocus"),guard)
                self.assertEqual(x11("getmouselocation","--shell"),pointer)
        locked = named(root,"Locked")
        self.assertIn("ref_id",locked)
        started = time.monotonic()
        denied = subprocess.run([*prefix,"click",locked["ref_id"]],stdout=subprocess.PIPE,timeout=10)
        self.assertEqual(denied.returncode,1)
        error = json.loads(denied.stdout)["error"]
        self.assertEqual(error["code"],"TIMEOUT")
        self.assertEqual(error["disposition"]["delivery"],"not_delivered")
        self.assertGreaterEqual(time.monotonic()-started,4.8)
        if role == "link":
            search = subprocess.run([*prefix,"find",*scope,"--role","link","--name",name,"--exact","--first"],capture_output=True,timeout=12)
            self.assertEqual(search.returncode,0,search.stdout[:240])
            self.assertNotIn(b"private-test-marker",search.stdout)
            match = json.loads(search.stdout)["data"]["match"]
            self.assertEqual(match["name"],name)
            self.assertIn("webarea:Catalog",match["path"])
            ref = match["ref_id"]
        rect = json.loads(subprocess.check_output([*prefix,"get",ref,"--property","bounds"],timeout=12))["data"]
        self.assertEqual(rect,{"ref":ref,"property":"bounds","live":True,"value":control["bounds"]})
        listing = json.loads(subprocess.check_output([*prefix,"list-surfaces","--app","firefox-esr"],timeout=12))["data"]
        self.assertEqual(listing["pid"],browser["pid"])
        self.assertIn(browser["id"],[row["id"] for row in listing["surfaces"] if row["type"]=="window"])
        read = subprocess.run([*prefix,"get",ref,"--property","role"],capture_output=True,timeout=10)
        self.assertEqual(read.returncode,0,read.stdout[:360])
        self.assertEqual(json.loads(read.stdout)["data"]["value"],role)
        rename = None
        if role == "link" and binary == "./ferro-desktop":
            rename = subprocess.Popen([*prefix,"wait","--event","window-opened","--app","firefox-esr","--window","Receipt 1 — Mozilla Firefox","--timeout","2000"],stdout=subprocess.PIPE)
            self.addCleanup(rename.communicate,timeout=5)
            self.addCleanup(rename.terminate)
            time.sleep(.4)
            self.assertIsNone(rename.poll())
        if role == "checkbox":
            receipt = json.loads(subprocess.check_output([*prefix,"check",ref],timeout=10))["data"]
            self.assertEqual(receipt["disposition"]["delivery"],"delivered_verified")
        elif role == "button" and binary == "./ferro-desktop":
            request = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
                "params":{"name":"desktop_click","arguments":{"ref_id":ref}}})
            response = subprocess.check_output([*prefix,"mcp"],input=request+"\n",text=True,timeout=10)
            self.assertTrue(json.loads(response)["result"]["structuredContent"]["ok"],response[:240])
        else:
            response = subprocess.check_output([*prefix,"click",ref],text=True,timeout=10)
            self.assertTrue(json.loads(response)["ok"])
        self.wait_title(title+" 1")
        if rename is not None:
            self.assertIsNone(rename.poll())
            raw,_ = rename.communicate(timeout=5)
            self.assertEqual(rename.returncode,1,raw[:400])
            self.assertEqual(json.loads(raw)["error"]["code"],"TIMEOUT")
            self.assertEqual(x11("getactivewindow"),guard)
            xwindow = x11("search","--onlyvisible","--name","^Receipt 1 — Mozilla Firefox$")
            with subprocess.Popen([*prefix,"wait","--event","focus-changed","--app","firefox-esr","--window-id",browser["id"],"--timeout","4500"],stdout=subprocess.PIPE) as pending:
                time.sleep(.5)
                self.assertIsNone(pending.poll())
                x11("windowactivate","--sync",xwindow)
                raw,_ = pending.communicate(timeout=7)
                self.assertEqual(pending.returncode,0,raw[:400])
                event = json.loads(raw)["data"]["event"]
                self.assertEqual((event["kind"],event["window_id"],event["title"]),("focus_changed_window",browser["id"],"Receipt 1 — Mozilla Firefox"))
                self.assertEqual(x11("getactivewindow"),xwindow)
                x11("windowactivate","--sync",guard)
        self.assertEqual(x11("getactivewindow"),guard)
        self.assertEqual(x11("getmouselocation","--shell"),pointer)

    def setUp(self) -> None:
        import tempfile
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        profile = Path("profile")
        profile.symlink_to(directory.name)
        self.addCleanup(profile.unlink)
        (profile/"user.js").write_text('user_pref("accessibility.force_disabled", -1);\n'
            'user_pref("browser.shell.checkDefaultBrowser", false);\n'
            'user_pref("browser.aboutwelcome.enabled", false);\n'
            'user_pref("startup.homepage_welcome_url", "");\n'
            'user_pref("startup.homepage_welcome_url.additional", "");\n'
            'user_pref("browser.newtab.preload", false);\n'
            'user_pref("browser.newtabpage.enabled", false);\n'
            'user_pref("browser.startup.firstrunSkipsHomepage", true);\n'
            'user_pref("browser.startup.homepage_override.mstone", "ignore");\n')

    def scroll_page(self, binary: str) -> None:
        self.launch("firefox-esr","--no-remote","--width","750","--height","630","--profile","/tmp/profile",
                    Path("tests/fixtures/firefox.html").resolve().as_uri()+"?scroll")
        self.wait_title("Catalog")
        self.launch("xmessage","-title","Focus witness","-geometry","160x80+800+600","Keep focus")
        guard = x11("search","--sync","--onlyvisible","--name","^Focus witness$")
        x11("windowactivate","--sync",guard)
        pointer = x11("getmouselocation","--shell").split("WINDOW=")[0]
        prefix = [binary,"--session","scroll"]
        deadline = time.monotonic()+5
        while True:
            tree: Element = json.loads(subprocess.check_output(
                [*prefix,"snapshot","--app","firefox-esr","--include-bounds"],timeout=12))["data"]["tree"]
            target = named(tree,"Return policy")
            if "bounds" in target or time.monotonic() >= deadline: break
            time.sleep(.12)
        self.assertIn("ref_id",target,target)
        self.assertGreater(target["bounds"]["y"],2500)
        window = x11("search","--onlyvisible","--name","^Catalog — Mozilla Firefox$")
        x11("windowmove","--sync",window,"950","150")
        clipped = subprocess.run([*prefix,"scroll-to",target["ref_id"],"--timeout-ms","2500"],capture_output=True,timeout=9)
        self.assertEqual(clipped.returncode,1,clipped.stdout[:400])
        error = json.loads(clipped.stdout)["error"]
        self.assertEqual(error["code"],"ACTION_FAILED")
        self.assertIn("not contained on one display",error["message"])
        self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})
        self.assertEqual(x11("getwindowfocus"),guard)
        self.assertEqual(x11("getmouselocation","--shell").split("WINDOW=")[0],pointer)
        x11("windowmove","--sync",window,"30","40")
        for index,control in enumerate((named(tree,"Save order"),target,target)):
            expected = "succeeded" if index == 1 else "skipped"
            ref = control["ref_id"]
            if binary == "./ferro-desktop" and index == 1:
                request = json.dumps({"jsonrpc":"2.0","id":10,"method":"tools/call",
                    "params":{"name":"desktop_scroll_to","arguments":{"ref_id":ref,"timeout_ms":3000}}})
                response = subprocess.check_output([*prefix,"mcp"],input=request+"\n",text=True,timeout=10)
                self.assertIn("result",json.loads(response),response[:400])
                reply = json.loads(response)["result"]["structuredContent"]
            else:
                proc = subprocess.run([*prefix,"scroll-to",ref,"--timeout-ms","3000"],capture_output=True,timeout=9)
                self.assertEqual(proc.returncode,0,(proc.stdout[:500],proc.stderr[:120]))
                reply = json.loads(proc.stdout)
            self.assertTrue(reply["ok"],reply)
            self.assertEqual(reply["command"],"scroll-to")
            self.assertEqual(reply["data"]["action"],"scroll-to")
            self.assertEqual(reply["data"]["steps"],[{"label":"Component.ScrollTo","mechanism":"semantic_api","outcome":expected,"verified":True}])
            self.assertEqual(reply["data"]["disposition"],{"delivery":"delivered_verified","retry":"unsafe"} if index == 1 else {"delivery":"not_delivered","retry":"safe"})
            self.assertEqual(x11("getwindowfocus"),guard)
            self.assertEqual(x11("getmouselocation","--shell").split("WINDOW=")[0],pointer)
            if control is target: self.wait_title("Policy visible")

    def wheel_page(self, binary: str) -> None:
        self.launch("firefox-esr","--no-remote","--width","750","--height","630","--profile","/tmp/profile",
                    Path("tests/fixtures/firefox.html").resolve().as_uri()+"?scroll")
        self.wait_title("Catalog")
        window = x11("search","--onlyvisible","--name","^Catalog — Mozilla Firefox$")
        x11("windowactivate","--sync",window)
        time.sleep(.4)
        prefix = [binary,"--session","wheel-page"]
        until = time.monotonic()+5
        while True:
            result = json.loads(subprocess.check_output([*prefix,"find","--app","firefox-esr","--role","webarea",
                                                        "--name","Catalog","--first"],timeout=12))
            match = result["data"].get("match")
            if match or time.monotonic()>=until: break
            time.sleep(.15)
        self.assertTrue(match and match.get("ref_id"),result)
        pointer = x11("getmouselocation","--shell")
        run = subprocess.run([*prefix,"--headed","scroll",match["ref_id"],"--direction","down","--amount","2"],
                             timeout=12,capture_output=True)
        # Firefox ESR under Openbox exposes the webarea but neither driver
        # can prove the X11 receiver at its center. Check the refusal and a
        # separately requested AT-SPI action against the actual page.
        self.assertEqual(run.returncode,1,run.stdout[:480])
        error = json.loads(run.stdout)["error"]
        self.assertEqual(error["code"],"ACTION_FAILED",error)
        self.assertEqual(error["disposition"],{"delivery":"not_delivered","retry":"safe"})
        self.assertIs(error["details"]["physical_delivery_started"],False)
        self.assertEqual(error["details"]["delivered_clicks"],0)
        self.assertEqual(x11("getmouselocation","--shell"),pointer)
        found = json.loads(subprocess.check_output([*prefix,"find","--app","firefox-esr","--role","button",
                                                    "--name","Return policy","--first"],timeout=12))
        link = found["data"]["match"]["ref_id"]
        result = subprocess.run([*prefix,"scroll-to",link],capture_output=True,timeout=12)
        self.assertEqual(result.returncode,0,result.stdout[:420])
        self.wait_title("Policy visible")
        self.assertEqual(x11("getmouselocation","--shell"),pointer)
        self.assertEqual(x11("getwindowfocus"),window)

    def test_wheel(self) -> None:
        self.wheel_page("./ferro-desktop")

    @unittest.skipUnless(Path("agent-desktop").exists(),"requires pinned agent-desktop")
    def test_reference_wheel(self) -> None:
        self.wheel_page("./agent-desktop")

    def test_scroll(self) -> None:
        self.scroll_page("./ferro-desktop")

    @unittest.skipUnless(Path("agent-desktop").exists(),"requires pinned agent-desktop")
    def test_reference_scroll(self) -> None:
        self.scroll_page("./agent-desktop")

    def test_checkbox(self) -> None:
        self.exercise("./ferro-desktop","Send updates","checkbox","Checked")

    @unittest.skipUnless(Path("agent-desktop").exists(),"requires pinned agent-desktop")
    def test_reference_checkbox(self) -> None:
        self.exercise("./agent-desktop","Send updates","checkbox","Checked")

    def test_link(self) -> None:
        self.exercise("./ferro-desktop","Open receipt","link","Receipt")

    def test_button(self) -> None:
        self.exercise("./ferro-desktop","Save order","button","Saved")

    @unittest.skipUnless(Path("agent-desktop").exists(),"requires pinned agent-desktop")
    def test_reference_link(self) -> None:
        self.exercise("./agent-desktop","Open receipt","link","Receipt")

    @unittest.skipUnless(Path("agent-desktop").exists(),"requires pinned agent-desktop")
    def test_reference_button(self) -> None:
        self.exercise("./agent-desktop","Save order","button","Saved")

if __name__ == "__main__":
    unittest.main()
