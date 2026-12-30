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
        for name in ("desktop_get","desktop_is","desktop_mouse_wheel","desktop_mouse_click","desktop_mouse_down","desktop_mouse_up","desktop_key_down","desktop_key_up"):
            row = next(line for line in result.stdout.splitlines() if line.startswith("| `"+name+"` |"))
            self.assertIn("same schema",row)
        legacy = result.stdout.split("## Cua legacy MCP",1)[1].split("## Cua text-only MCP",1)[0]
        for name in ("start_session","list_sessions","get_session","end_session","get_config"):
            row = next(line for line in legacy.splitlines() if line.startswith("| `"+name+"` |"))
            self.assertIn("same schema",row)
        self.assertIn("## Ferro packed MCP",result.stdout)
        self.assertIn("## Ferro legacy MCP",result.stdout)
        self.assertIn("## Ferro text-only MCP",result.stdout)
        text = result.stdout.split("## Cua text-only MCP",1)[1].split("## Ferro MCP",1)[0]
        for name in ("start_session","list_sessions","get_session","end_session","get_config"):
            row = next(line for line in text.splitlines() if line.startswith("| `"+name+"` |"))
            self.assertIn("same schema",row)
        own = result.stdout.split("## Ferro MCP",1)[1]
        self.assertFalse("same schema" in own,"Local discovery must not report a self-match")
        for profile in (legacy,text):
            windows = next(line for line in profile.splitlines() if line.startswith("| `list_windows` |"))
            self.assertIn("same schema",windows)
        self.assertNotIn(str(Path.cwd()), result.stdout)
        self.assertEqual(result.stdout, Path("docs/surfaces.md").read_text())


if __name__ == "__main__":
    unittest.main()
