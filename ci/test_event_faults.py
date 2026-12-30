"""Observe real GTK transitions with a test-only, interrupted AT-SPI reader."""
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


class InterruptedEvents(unittest.TestCase):
    app: subprocess.Popen[str]
    driver: Path

    @classmethod
    def setUpClass(cls) -> None:
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name)
        cls.driver = root/"probe"
        obj = root/"probe.o"
        subprocess.run(["ferro","build","--target","linux-aarch64","--plugger","plugger.lock",
                        "providers/linux","-o",obj],check=True,timeout=45)
        subprocess.run(["clang","-std=c11","-Wall","-Wextra","-Werror",obj,
                        "tests/fixtures/event_read_failure.c","-Wl,--wrap=atspi_accessible_get_role_name",
                        "-latspi","-l:libxcb.so.1","-l:libXrandr.so.2","-l:libX11.so.6","-l:libXtst.so.6","-l:libXext.so.6","-lgobject-2.0","-lglib-2.0",
                        "-o",cls.driver],check=True,timeout=20)

    def setUp(self) -> None:
        exe = self.driver.parent/"FerroFaultFixture"
        shutil.copy(sys.executable,exe)
        self.app = subprocess.Popen([exe,"tests/fixtures/atspi_app.py","--surface"],
                                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        self.addCleanup(self.app.communicate,timeout=5)
        self.addCleanup(self.app.terminate)
        assert self.app.stdout
        with selectors.DefaultSelector() as selector:
            selector.register(self.app.stdout,selectors.EVENT_READ)
            self.assertTrue(selector.select(5))
        self.assertEqual(self.app.stdout.readline().strip(),"ready")
        self.scope = ["--event","surface-appeared","--app",exe.name]

    def test_recovers(self) -> None:
        for mode in ("initial","later"):
            with self.subTest(mode=mode):
                with subprocess.Popen([self.driver,"wait",*self.scope,"--timeout","3000"],
                                      stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                                      env={**os.environ,"FIXTURE_READ_ERROR":mode}) as proc:
                    time.sleep(.55)
                    assert self.app.stdin
                    self.app.stdin.write("sheet\n")
                    self.app.stdin.flush()
                    raw,log = proc.communicate(timeout=6)
                    self.assertEqual(proc.returncode,0,(raw[:350],log[:110]))
                    self.assertIn("sample 3",log)
                    event = json.loads(raw)["data"]["event"]
                    self.assertEqual((event["kind"],event["surface"],event["pid"]),
                                     ("surface_appeared","sheet",self.app.pid))
                self.app.stdin.write("hide\n")
                self.app.stdin.flush()
                time.sleep(.2)

    def test_timeout(self) -> None:
        for mode in ("always","initial","later"):
            with self.subTest(mode=mode):
                started = time.monotonic()
                result = subprocess.run([self.driver,"wait",*self.scope,"--timeout","650"],
                                        capture_output=True,text=True,timeout=4,
                                        env={**os.environ,"FIXTURE_READ_ERROR":mode})
                elapsed = time.monotonic()-started
                self.assertEqual(result.returncode,1)
                error = json.loads(result.stdout)["error"]
                self.assertEqual(error["code"],"TIMEOUT",result.stdout[:360])
                self.assertGreaterEqual(elapsed,.60)
                self.assertLess(elapsed,2.5)
                self.assertGreaterEqual(result.stderr.count("sample "),3)
                self.assertLess(result.stderr.count("sample "),25)
                details = error["details"]
                self.assertEqual(details["timeout_ms"],650)
                self.assertEqual(details["last_error"],{"code":"APP_UNRESPONSIVE","details":None,
                                 "message":"Unable to observe or retain the requested accessibility tree"})
                if mode=="always":
                    self.assertIsNone(details["baseline_counts"])
                else:
                    self.assertEqual(details["baseline_counts"]["apps"],1)


if __name__=="__main__":
    unittest.main()
