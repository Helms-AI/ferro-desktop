"""Public CLI discovery must run without a desktop, a session or stdin."""
import json
import os
import shlex
import subprocess
import unittest
from test_interop import BINARY, run_driver


class Help(unittest.TestCase):
    def invoke(self, *args: str) -> str:
        p = subprocess.run([BINARY, *args], capture_output=True, text=True, timeout=4,
                           env={**os.environ, "FERRO_DESKTOP_SESSION": "bad/session"}, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 0, p.stderr[:180])
        self.assertEqual(p.stderr, "")
        self.assertNotIn("\x1b", p.stdout)
        return p.stdout

    def test_continuous_feedback_help(self) -> None:
        for command in ("mouse-move", "highlight"):
            text = self.invoke("help",command)
            self.assertIn("idle",text)
            self.assertIn("glide",text)
        self.assertIn("interrupted",self.invoke("help","mouse-move"))

    def test_headed_browser_help(self) -> None:
        for command in ("click","focus","set-value","scroll","scroll-to"):
            with self.subTest(command=command):
                text = self.invoke("help",command)
                self.assertIn("--headed",text)
                self.assertIn("glow",text)
                self.assertIn("cursor",text)

    def test_help_root(self) -> None:
        text = self.invoke("--help")
        for args in [("-h",), ("help",), ("--session", "a", "help")]:
            self.assertEqual(text, self.invoke(*args))
        for key in ("ferro-desktop", "Usage", "--session", "FERRO_DESKTOP_SESSION", "permissions",
                    "list-windows", "snapshot", "find", "get_window_state", "set_value", "mcp", "help --json",
                    "ref_id", "element_token", "Screen Recording", "Accessibility", "stderr", "Exit", "retry"):
            self.assertIn(key, text)
        self.assertEqual(self.invoke("--version"), run_driver("version"))

    def test_help_machine_catalog(self) -> None:
        text = self.invoke("help", "--json")
        self.assertEqual(text, self.invoke("--help", "--json"))
        catalog = json.loads(text)
        self.assertEqual(catalog["schema_version"], 1)
        self.assertEqual(catalog["version"], json.loads(run_driver("version"))["data"]["version"])
        self.assertEqual(set(catalog["exit_codes"]), {"0", "1", "2"})
        self.assertIn("FERRO_DESKTOP_SESSION", catalog["session"])
        self.assertIn("unsafe", catalog["retry"])
        frame = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'
        advertised = json.loads(run_driver("mcp", stdin=frame))["result"]["tools"]
        routes = catalog["commands"]
        self.assertEqual(len({r["path"] for r in routes}), len(routes))
        self.assertEqual({r["mcp_tool"] for r in routes if r["mcp_tool"]}, {t["name"] for t in advertised})
        self.assertEqual({row["path"] for row in routes if not row["mcp_tool"]}, {"call", "mcp", "session", "trace"})
        self.assertEqual(len(routes), len(advertised) + 4)
        for row in routes:
            for k in ("usage", "description", "options", "example", "output", "effects"):
                self.assertTrue(row[k], (row["path"], k))
            self.assertEqual(row["example_argv"], shlex.split(row["example"]))
            self.assertIsInstance(row["mutates_ui"], bool)
            self.assertIsInstance(row["may_capture_pixels"], bool)
            if row["mcp_tool"]:
                tool = next(t for t in advertised if t["name"] == row["mcp_tool"])
                self.assertEqual(row["input_schema"], tool["inputSchema"])
            with self.subTest(command=row["path"]):
                args = row["path"].split()
                detail = json.loads(self.invoke("help", *args, "--json"))
                self.assertEqual(detail["commands"], [row])
                plain = self.invoke(*args, "--help")
                for k in ("usage", "example", "effects", "output"):
                    self.assertIn(row[k], plain)

    def test_help_agent_examples(self) -> None:
        root = json.loads(self.invoke("--help", "--json"))
        self.assertIn("placeholder", root["example_policy"])
        entries = {row["path"]: row for row in root["commands"]}
        self.assertEqual({k for k, row in entries.items() if row["may_capture_pixels"]},
                         {"screenshot", "call get_window_state", "mcp", "call"})
        self.assertEqual({k for k, row in entries.items() if row["mutates_ui"]},
                         {"dismiss-all-notifications", "dismiss-notification", "notification-action", "highlight", "scroll", "scroll-to", "expand", "collapse", "mouse-move", "hover", "drag", "mouse-wheel", "mouse-click", "click", "focus", "clear", "set-value", "toggle", "check", "uncheck",
                          "clipboard-set", "clipboard-clear", "call clipboard_write",
                          "call click", "call set_value", "call set_window_frame", "call bring_to_front", "focus-window", "move-window", "resize-window", "minimize", "maximize", "restore", "call", "mcp"})
        self.assertEqual(json.loads(entries["call get_window_state"]["example_argv"][-1])["include_screenshot"], False)
        self.assertEqual(entries["set-value"]["example_argv"][-1], "Example query")
        self.assertEqual(entries["call click"]["mcp_tool"], "click")
        self.assertEqual(entries["click"]["mcp_tool"], "desktop_click")
        self.assertEqual(self.invoke(), self.invoke("--help"))
        self.assertEqual(self.invoke("help", "find"), self.invoke("--help", "find"))

    def test_help_guidance(self) -> None:
        for topic, expected in {
            "find": ("--state", "--text", "--value", "--role", "--exact", "--description", "--native-id", "--root",
                     "--count", "--nth", "zero-based", "--first", "--last", "--limit", "50"),
            "snapshot": ("--max-depth", "--include-bounds", "2048", "10", "24"),
            "screenshot": ("--screen", "primary display", "--window-id", "PNG", "overwrite"),
            "wait": ("--count", "--window", "--timeout", "30000"),
            "is": ("visible", "checked", "expanded", "selected", "enabled", "focused"),
            "call": ("--text", "stdin", "--screenshot-out-file", "set_value", "click"),
            "call click": ("ui_tree_revision", "element_token", "stale_element_token", "background"),
            "call get_window_state": ("include_screenshot", "tree_format", "query", "timeout_ms", "max_depth"),
            "mcp": ("--legacy-mcp", "JSON-RPC", "stdio", "start_session", "end_session", "--text-only", "screenshot_out_file"),
            "set-value": ("focus", "secure", "verify"),
        }.items():
            detail = self.invoke("help", *topic.split())
            for value in expected:
                self.assertIn(value, detail, topic)
        self.assertEqual(self.invoke("get_window_state", "-h"), self.invoke("call", "get_window_state", "--help"))
        self.assertIn("stale_element_token", self.invoke("help", "--all"))

    def test_help_never_consumes_action_values(self) -> None:
        p = subprocess.run([BINARY, "set-value", "invalid", "--help"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout)["command"], "set-value")
        for args in [("help", "oops"), ("oops", "--help"), ("call", "oops", "--help")]:
            bad = subprocess.run([BINARY, *args], capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, "")
            self.assertIn("ferro-desktop --help", bad.stderr)
