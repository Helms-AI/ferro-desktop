"""Run after staging both pinned reference binaries. Only discovery is exercised."""
from pathlib import Path
import subprocess
import sys
import unittest


class PinnedInventory(unittest.TestCase):
    def test_baselines_and_separate_surfaces(self) -> None:
        result = subprocess.run([sys.executable, "-B", "ci/inventory.py"], text=True, capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr[:600])
        for text in ("agent-desktop 1.3.1", "cua-driver 0.87.0", "agent-desktop trace export", "--timeout-ms",
                     "desktop_snapshot", "force_electron_a11y", "Cua packed MCP", "Cua legacy MCP",
                     "Cua portable SDK", "list_windows", "on_screen_only", "get_desktop_state", "window_id",
                     "Cua text-only MCP", "Ferro MCP", "desktop_check", "desktop_wait"):
            with self.subTest(text=text):
                self.assertIn(text, result.stdout, "Missing upstream contract")
        self.assertNotIn(str(Path.cwd()), result.stdout)
        self.assertEqual(result.stdout, Path("docs/surfaces.md").read_text())


if __name__ == "__main__":
    unittest.main()
