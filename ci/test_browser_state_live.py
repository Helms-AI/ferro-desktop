"""Opt-in binding checks using only an isolated Chrome launched by this test."""
import time
import unittest

from test_browser_lifecycle_live import launch
from test_browser_prepare import connection


class BrowserState(unittest.TestCase):
    def test_owned_binding(self) -> None:
        for text_only in (False,True):
            with self.subTest(text_only=text_only):
                self.check_binding(text_only)

    def check_binding(self, text_only: bool) -> None:
        with connection(text_only=text_only) as client:
            pid = launch(client)
            deadline = time.monotonic()+10
            while True:
                listing = client.call("list_windows",session="isolated",pid=pid)
                assert isinstance(listing,dict)
                ids = [w["window_id"] for w in listing["windows"] if w["pid"]==pid and w["layer"]==0 and w["is_on_screen"]]
                if ids or time.monotonic()>=deadline:
                    break
                time.sleep(0.2)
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
