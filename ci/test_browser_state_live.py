"""Opt-in binding checks using only an isolated Chrome launched by this test."""
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

from build_library import BUILD
from test_browser_lifecycle_live import launch, profile_path
from test_browser_prepare import connection


class BrowserState(unittest.TestCase):
    def test_owned_binding(self) -> None:
        for text_only in (False,True):
            with self.subTest(text_only=text_only):
                self.check_binding(text_only)

    def test_background_tab_does_not_take_focus(self) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as fixture, connection() as client:
            pid = launch(client)
            profile = profile_path(pid)
            urls: list[str] = []
            for name in ("Alpha","Beta"):
                page = Path(fixture)/f"{name}.html"
                page.write_text(
                    f'<title>Duplicate</title><p><span title="Edition {name}">Yesterday</span></p>'
                    '<button id="edition" style="position:fixed;left:16px;top:80px;width:120px;height:32px">Edition action</button>'
                    '<button id="edge" style="position:fixed;left:-20px;top:120px;width:100px;height:30px">Edition edge</button>'
                    '<button id="outside" style="position:fixed;left:-200px;top:10px;width:100px">Edition outside</button>'
                    '<div style="opacity:0"><button id="ghost">Edition hidden</button></div>'
                    '<label for="city">Edition City</label><input id="city">'
                    '<span id="place">Edition Place</span><input aria-labelledby="place" id="location">'
                    '<div id="panel"><template shadowrootmode="open">'
                    '<button id="nested" style="position:fixed;left:2px;top:170px;width:100px;height:24px">Edition nested</button>'
                    '</template></div>'
                    '<button id="outer">Edition shared</button>'
                    '<iframe id="child" style="position:fixed;left:30px;top:210px;width:200px;height:100px" '
                    'srcdoc="<button id=inside>Edition shared</button>"></iframe>'
                    '<button id="first">Edition twin</button><button id="second">Edition twin</button>'
                )
                urls.append(page.resolve().as_uri())
            # Chrome forwards these files to its own existing private profile.
            # Never issue a profile-free launch or address the user's browser.
            executable = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            subprocess.run([executable,"--user-data-dir="+str(profile),"--no-first-run",
                            "--disable-sync","--disable-background-networking",*urls],
                           check=True,timeout=15,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            deadline = time.monotonic()+10
            while True:
                listing = client.call("list_windows",session="isolated",pid=pid,on_screen_only=True)
                assert isinstance(listing,dict)
                normal = [w for w in listing["windows"] if w["pid"]==pid and w["layer"]==0]
                if len(normal)==1 and "Duplicate" in normal[0]["title"]:
                    break
                if time.monotonic()>=deadline:
                    self.fail("The disposable window never displayed the local page")
                time.sleep(0.1)
            args = {"pid":pid,"window_id":normal[0]["window_id"]}
            first = client.call("get_browser_state",session="isolated",**args)
            assert isinstance(first,dict)
            self.assertEqual(first.get("binding_quality"),"exact",first)
            twins = [t for t in first["tabs"] if t["title"]=="Duplicate"]
            self.assertEqual(len(twins),2)
            active, = [t for t in twins if t["active"] is True]
            background, = [t for t in twins if t["active"] is False]
            self.assertNotEqual(active["tab_id"],background["tab_id"])
            for tab in (background,active):
                result = client.call("get_browser_state",session="isolated",**args,
                                     refresh_target_id=first["target_id"],tab_id=tab["tab_id"],query="Edition")
                assert isinstance(result,dict)
                self.assertEqual(result.get("tab_id"),tab["tab_id"],result)
                expected = ("Alpha","Beta")[urls.index(tab["url"])]
                self.assertIn("Edition "+expected,result["snapshot"])
                self.assertIn("Yesterday",result["snapshot"])
                self.assertIn('button "Edition action"',result["snapshot"])
                self.assertIn('bounds=[16,80,120,32] ref="#edition"',result["snapshot"])
                self.assertIn('bounds=[0,120,80,30] ref="#edge"',result["snapshot"])
                for key in ("city","location"):
                    with self.subTest(control=key):
                        self.assertIn(f'ref="#{key}"',result["snapshot"])
                with self.subTest(control="nested"):
                    self.assertIn('bounds=[2,170,100,24] ref="#panel >>> #nested"',result["snapshot"])
                self.assertNotIn('ref="#outer"',result["snapshot"])
                self.assertNotIn('ref="#ghost"',result["snapshot"])
                self.assertNotIn('ref="#outside"',result["snapshot"])
                self.assertNotIn('ref="#first"',result["snapshot"])
                self.assertNotIn('ref="#second"',result["snapshot"])
                self.assertEqual([t["tab_id"] for t in result["tabs"] if t["active"]],[active["tab_id"]])

    def check_binding(self, text_only: bool) -> None:
        with connection(text_only=text_only) as client:
            pid = launch(client)
            deadline = time.monotonic()+10
            while True:
                listing = client.call("list_windows",session="isolated",pid=pid)
                assert isinstance(listing,dict)
                ids = [w["window_id"] for w in listing["windows"] if w["pid"]==pid and w["layer"]==0 and w["is_on_screen"]]
                if len(ids)==1 or time.monotonic()>=deadline:
                    break
                time.sleep(0.2)
            self.assertEqual(len(ids),1,'Expected exactly one visible Chrome window after startup')
            window, = ids
            args = {"pid":pid,"window_id":window}
            for helper in listing["windows"]:
                if helper["pid"]==pid and helper["layer"]==0 and not helper["is_on_screen"]:
                    refusal = client.call("get_browser_state",session="isolated",pid=pid,
                                          window_id=helper["window_id"])
                    assert isinstance(refusal,dict)
                    self.assertEqual(refusal["code"],"browser_wrong_target_refused")
                    break
            result = client.call("get_browser_state",session="isolated",**args)
            assert isinstance(result,dict)
            self.assertEqual(result.get("binding_quality"),"exact",result)
            tab, = result["tabs"]
            self.assertTrue(tab["active"])
            self.assertNotIn("target",tab)
            self.assertNotIn("snapshot",result)
            target = result["target_id"]
            for invalid, code in (({"window_id":window+1},"browser_wrong_target_refused"),
                                  ({"tab_id":"foreign"},"browser_tab_not_found"),
                                  ({"refresh_target_id":"expired"},"browser_binding_stale")):
                denied = client.call("get_browser_state",session="isolated",**(args|invalid))
                assert isinstance(denied,dict)
                self.assertEqual(denied["code"],code)
            with connection() as other:
                for caller, label in ((other,"isolated"),(client,"different")):
                    denied = caller.call("get_browser_state",session=label,**args)
                    assert isinstance(denied,dict)
                    self.assertEqual(denied["code"],"browser_wrong_target_refused")
            refresh = client.call("get_browser_state",session="isolated",refresh_target_id=target,
                                  tab_id=tab["tab_id"],include_snapshot=True,**args)
            assert isinstance(refresh,dict)
            self.assertEqual(refresh.get("target_id"),target,refresh)
            self.assertEqual(refresh["tab_id"],tab["tab_id"])
            self.assertIn("snapshot",refresh)
            selected = client.call("get_browser_state",session="isolated",tab_id=tab["tab_id"],**args)
            assert isinstance(selected,dict)
            self.assertEqual(selected["tab_id"],tab["tab_id"])
            self.assertNotIn("snapshot",selected)
            client.call("end_session",session="isolated")
            client.call("start_session",session="isolated")
            stale = client.call("get_browser_state",session="isolated",**args)
            assert isinstance(stale,dict)
            self.assertEqual(stale["code"],"browser_wrong_target_refused")


if __name__ == "__main__":
    unittest.main()
