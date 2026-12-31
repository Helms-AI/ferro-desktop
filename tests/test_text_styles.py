"""Read mixed AppKit text without changing selection or opening a document."""
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
from typing import NotRequired, TypedDict
import unittest

from test_browser import Fixture, build_fixture, read_event, reference
from test_interop import BINARY


class Run(TypedDict):
    start: int
    end: int
    text: str
    font_family: NotRequired[str]
    font_size_pt: NotRequired[float]
    color_hex: NotRequired[str]
    bold: NotRequired[bool]
    italic: NotRequired[bool]
    underline: NotRequired[bool]
    alignment: NotRequired[str]


class StylePage(TypedDict):
    total_chars: int
    truncated: bool
    runs: list[Run]


@unittest.skipUnless(platform.system() == "Darwin", "Requires AppKit")
class FormattedText(unittest.TestCase):
    def test_mixed_runs(self) -> None:
        name = "FerroFormatted"
        fixture = Fixture(build_fixture(name, "tests/fixtures/Formatted.swift"))
        self.addCleanup(fixture.close)
        self.assertEqual(read_event(fixture), "ready")
        home = tempfile.TemporaryDirectory(dir=".build")
        self.addCleanup(home.cleanup)
        env = {"HOME": str(Path(home.name).resolve()), "PATH": os.defpath}

        def call(*args: str, session: str = "styles", stdin: str = "") -> str:
            return subprocess.run([BINARY, "--session", session, *args], input=stdin, env=env, capture_output=True,
                                  text=True, timeout=8).stdout

        tree = json.loads(call("snapshot", "--app", name))["data"]["tree"]
        field = reference(tree, "textfield", "Headline")
        button = reference(tree, "button", "Save")
        self.assertTrue(field)
        self.assertTrue(button)

        def page(*flags: str) -> StylePage:
            reply = json.loads(call("get", field, "--property", "text-styles", *flags))
            self.assertTrue(reply["ok"], reply.get("error"))
            self.assertEqual(reply["data"]["property"], "text-styles")
            self.assertEqual(reply["data"]["ref"], field)
            value: StylePage = reply["data"]["value"]
            return value

        full = page()
        self.assertEqual(full["total_chars"], 9)
        self.assertFalse(full["truncated"])
        self.assertEqual("".join(row["text"] for row in full["runs"]), "Go 🦊 now")
        self.assertEqual(full["runs"], [
            {"start": 0, "end": 6, "text": "Go 🦊 ", "alignment": "left", "font_family": "Helvetica",
             "font_size_pt": 15.0, "color_hex": "#FF0000", "bold": False, "italic": False},
            {"start": 6, "end": 9, "text": "now", "alignment": "left", "font_family": "Helvetica",
             "font_size_pt": 18.0, "color_hex": "#0000FF", "bold": True, "italic": False, "underline": True},
        ])
        request = json.dumps({"jsonrpc": "2.0", "method": "tools/call", "id": 1, "params": {
            "name": "desktop_get", "arguments": {"property": "text-styles", "ref_id": field}}}) + "\n"
        self.assertIn("SNAPSHOT_NOT_FOUND", call("mcp", session="other", stdin=request))
        result = json.loads(call("mcp", stdin=request))["result"]["structuredContent"]
        self.assertEqual(result["data"]["value"], full)
        prefix = page("--offset=1", "--limit=3")
        self.assertTrue(prefix["truncated"])
        self.assertEqual(prefix["runs"][-1]["end"], 3)
        self.assertEqual("".join(row["text"] for row in prefix["runs"]), "o ")
        emoji = page("--offset", "3", "--limit", "2")
        self.assertEqual("".join(row["text"] for row in emoji["runs"]), "🦊")
        self.assertEqual(page("--offset=9"), {"runs": [], "total_chars": 9, "truncated": False})
        no_style = json.loads(call("get", button, "--property=text-styles"))
        self.assertEqual(no_style["error"]["code"], "ACTION_NOT_SUPPORTED")
