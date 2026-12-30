"""Compare pinned public C prototypes with the shipped Ferro header and image."""
from pathlib import Path
import subprocess
import sys
import unittest


class EmbeddedInventory(unittest.TestCase):
    def test_c_headers_and_exports(self) -> None:
        report = subprocess.run([sys.executable, "-B", "ci/abi_inventory.py"], capture_output=True, text=True)
        self.assertEqual(report.returncode, 0, report.stderr[:240])
        rows = [line for line in report.stdout.splitlines() if line.startswith("| `")]
        self.assertEqual(sum(line.startswith("| `ad_") for line in rows), 89)
        self.assertEqual(sum(line.startswith("| `cua_") for line in rows), 15)
        self.assertEqual(len({line.split("|")[1] for line in rows}), 104)
        for symbol in ("ad_focus_window_exact", "ad_window_op_exact", "ad_get_tree_exact", "ad_free_tree", "ad_find_exact", "ad_free_handle", "ad_get", "ad_is_exact", "ad_close_app", "ad_launch_app_exact", "ad_release_exact_window_fields", "ad_get_clipboard", "ad_set_clipboard", "ad_clear_clipboard",
                       "ad_list_displays", "ad_version", "ad_screenshot_window_exact", "ad_list_apps",
                       "ad_dismiss_notification", "ad_dismiss_all_notifications", "ad_dismiss_all_notifications_free",
                       "ad_list_notifications", "ad_notification_list_count", "ad_notification_list_get", "ad_notification_list_free",
                       "ad_action_size", "ad_drag_params_size", "ad_action_step_size", "ad_element_state_size",
                       "ad_execute_action", "ad_execute_action_with_policy", "ad_free_action_result",
                       "ad_action_result_size", "ad_execute_by_ref", "ad_execute_by_ref_timeout",
                       "ad_wait", "ad_wait_args_size", "ad_snapshot", "ad_list_surfaces_exact", "ad_exact_surface_list_count", "ad_exact_surface_list_get",
                       "ad_exact_surface_list_free", "ad_exact_surface_info_size", "ad_status", "ad_drag", "ad_mouse_wheel", "ad_mouse_event", "ad_mouse_event_with_modifiers", "ad_set_log_callback", "ad_trace_show", "ad_trace_export", "ad_check_permissions", "ad_display_info_size", "ad_exact_window_info_size",
                       "ad_last_error_suggestion", "ad_last_error_details", "ad_last_error_platform_detail",
                       "ad_last_error_delivery_semantics", "ad_list_windows_exact", "ad_init", "ad_abi_version", "cua_driver_invoke_v1",
                       "cua_driver_abi_is_compatible_v1", "cua_driver_session_create_v1",
                       "cua_driver_session_invoke_v1", "cua_driver_session_destroy_v1"):
            self.assertIn("exported", next(line for line in rows if line.startswith(f"| `{symbol}`")))
        self.assertIn("exported", next(line for line in rows if line.startswith("| `ad_notification_action`")))
        self.assertNotIn("| absent |", report.stdout)
        self.assertIn("uint16_t, uint16_t", report.stdout)
        self.assertNotIn(str(Path.cwd()), report.stdout)
        self.assertEqual(report.stdout, Path("docs/embedded-surfaces.md").read_text())


if __name__ == "__main__":
    unittest.main()
