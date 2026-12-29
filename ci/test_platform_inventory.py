"""Audit native implementation locations at the submodule gitlinks."""
from pathlib import Path
import subprocess
import sys
import unittest


class PlatformInventory(unittest.TestCase):
    def test_inventory(self) -> None:
        report = subprocess.check_output([sys.executable,"-B","ci/platform_inventory.py"],text=True)
        self.assertEqual(report,Path("docs/native-methods.md").read_text())
        for repo in ("agent-desktop","cuda-drivers"):
            pin = subprocess.check_output(["git","rev-parse",f"HEAD:deps/{repo}"],text=True).strip()
            self.assertIn("/blob/"+pin+"/",report)
        for name in ("ObservationOps.observe_tree","SystemOps.acquire_interaction_lease","ActionOps.execute_action","Os.walk_tree",
                     "Os.capture_window","BrowserPlatform.process_fingerprint"):
            row, = [line for line in report.splitlines() if line.startswith("| `"+name+"` |")]
            self.assertEqual(row.count("#L"),3,row)
        self.assertNotIn(str(Path.cwd()),report)
        self.assertNotIn("_tests.rs",report)

if __name__ == "__main__":
    unittest.main()
