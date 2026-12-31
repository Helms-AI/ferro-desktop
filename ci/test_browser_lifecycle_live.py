"""Opt-in live check for disposable Chrome sessions on macOS."""
import os
from pathlib import Path
import subprocess
import time
import unittest

from test_browser_prepare import Client, connection


def launch(client: Client) -> int:
    result = client.call("browser_prepare",session="isolated",allow_launch=True,profile={"mode":"isolated_new"})
    assert isinstance(result,dict) and result.get("action")=="launched_isolated_browser",result
    assert result["side_effects"]=={"launched_browser":True,"created_profile":True}
    assert result["lifecycle"]["process_ends_with_session"] is True
    assert result["lifecycle"]["profile_persists_after_session"] is False
    pid = result["prepared_pid"]
    assert type(pid) is int and pid>1
    os.kill(pid,0)
    return pid


def profile_path(pid: int) -> Path:
    args = subprocess.check_output(["ps","-p",str(pid),"-o","command="],text=True)
    assert "--remote-debugging-pipe" in args and "--remote-debugging-port" not in args
    path = Path(args.split("--user-data-dir=",1)[1].split(" ",1)[0])
    assert path.name.startswith("ferro-browser-") and path.is_dir()
    return path


class BrowserLifecycle(unittest.TestCase):
    def test_idle_expiry_without_traffic(self) -> None:
        with connection() as client:
            start = time.monotonic()
            pid = launch(client)
            profile = profile_path(pid)
            # No MCP traffic during the real five-minute idle period.
            while profile.exists() and time.monotonic()-start < 320:
                time.sleep(1)
            self.assertGreaterEqual(time.monotonic()-start,299)
            self.assertFalse(profile.exists())
            with self.assertRaises(ProcessLookupError):
                os.kill(pid,0)
            state = client.call("get_session",session="isolated")
            assert isinstance(state,dict)
            self.assertEqual(state["code"],"session_not_started")

    def test_owned_process(self) -> None:
        with connection() as owner:
            pid = launch(owner)
            path = profile_path(pid)
            with connection() as other:
                other.call("end_session",session="isolated")
            owner.call("end_session",session="different")
            os.kill(pid,0)
            owner.call("end_session",session="isolated")
            with self.assertRaises(ProcessLookupError):
                os.kill(pid,0)
            self.assertFalse(path.exists())
            owner.call("start_session",session="isolated")
            next_pid = launch(owner)
            next_path = profile_path(next_pid)
            self.assertNotEqual(path,next_path)
        with self.assertRaises(ProcessLookupError):
            os.kill(next_pid,0)
        self.assertFalse(next_path.exists())


if __name__ == "__main__":
    unittest.main()
