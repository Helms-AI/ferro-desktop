"""Capture only the named disposable fixture and compare decoded PNG and JPEG output."""
import base64
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from fixture_app import Fixture, build_fixture
from inventory import AGENT, BUILD, CUA, FERRO, ROOT, Probe, pinned
from test_capture import APP, sample, windows


class CaptureContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = build_fixture(APP, "tests/fixtures/Capture.swift")

    def setUp(self) -> None:
        owner = Fixture(self.bundle)
        self.addCleanup(owner.close)
        self.assertEqual(owner.stdout.readline(), "ready active=false\n")
        self.row = windows(owner)["Blue"]
        directory = tempfile.TemporaryDirectory(dir=BUILD)
        self.addCleanup(directory.cleanup)
        self.temp = Path(directory.name)

    def test_cli(self) -> None:
        pinned("deps/agent-desktop")
        args = ("screenshot", "--app", APP, "--window-id", self.row["id"])
        expected = json.loads(Probe(AGENT, self.temp).run(*args))
        actual = json.loads(Probe(FERRO, self.temp).run(*args))
        for response in (expected, actual):
            data = response["data"]
            image = base64.b64decode(data.pop("data"), validate=True)
            self.assertEqual(sample(self.bundle, image), (data["width"], data["height"], "Blue"))
        self.assertEqual(actual, expected)

    def test_cua(self) -> None:
        pinned("deps/cuda-drivers")
        init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                           "clientInfo": {"name": "fixture", "version": "1.0"}}}
        for limit, encoding, quality in ((0, "png", None), (160, "png", None),
                                         (0, "jpeg", None), (160, "jpeg", 1), (160, "jpeg", 95)):
            args: dict[str, str | int] = {"pid": self.row["pid"], "window_id": int(self.row["id"][2:]),
                    "include_accessibility_tree": False, "screenshot_format": encoding, "max_image_dimension": limit}
            if quality is not None:
                args["screenshot_quality"] = quality
            call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "get_window_state", "arguments": args}}
            frames = [json.dumps(init), '{"jsonrpc":"2.0","method":"notifications/initialized"}', json.dumps(call)]
            stream = "\n".join(frames) + "\n"
            fields = ("window_id", "pid", "app_name", "window_title", "window_bounds", "coordinate_frame",
                      "coordinate_space", "screenshot_width", "screenshot_height", "screenshot_scale",
                      "screenshot_frame_valid", "screenshot_mime_type", "screenshot_original_width",
                      "screenshot_original_height", "frame_scale")
            observations: list[list[object]] = []
            for binary, flags in ((CUA, ("--direct", "--no-overlay")), (FERRO, ())):
                raw = Probe(binary, self.temp).run("mcp", *flags, "--legacy-mcp", stdin=stream)
                response = next(m["result"] for m in map(json.loads, raw.splitlines()) if m.get("id") == 2)
                data = response["structuredContent"]
                self.assertEqual([block["type"] for block in response["content"]], ["image", "text"],
                                 (binary.name, encoding, quality, limit, data.get("code")))
                image, text = response["content"]
                self.assertEqual(image["mimeType"], f"image/{encoding}")
                self.assertEqual(sample(self.bundle, base64.b64decode(image["data"], validate=True)),
                                 (data["screenshot_width"], data["screenshot_height"], "Blue"))
                if encoding == "png":
                    self.assertIn(data["capture_id"], text["text"])
                else:
                    self.assertNotIn("capture_id", data)
                    self.assertNotIn("capture_id=", text["text"])
                observations.append([data.get(key) for key in fields])
            self.assertEqual(observations[0], observations[1])

    def test_client(self) -> None:
        client = self.temp / "test-capture"
        headers = [ROOT / "embedded", ROOT / "deps/agent-desktop/crates/ffi/include"]
        for header in headers:
            with self.subTest(header=header.name):
                subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", header,
                                ROOT / "tests/fixtures/capture.c", BUILD / "libferro_desktop.dylib",
                                "-Xlinker", "-rpath", "-Xlinker", BUILD, "-o", client], check=True)
                payload = subprocess.check_output([client, self.row["id"], self.row["title"], APP,
                                                   str(self.row["pid"]), self.row["process_instance"]], timeout=10)
                meta, image = payload.split(b"\n", 1)
                width, height, scale, length = meta.split()
                self.assertGreater(float(scale), 0)
                self.assertEqual(len(image), int(length))
                self.assertEqual(sample(self.bundle, image), (int(width), int(height), "Blue"))


if __name__ == "__main__":
    unittest.main()
