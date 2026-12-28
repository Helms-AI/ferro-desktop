"""Compare image-free desktop metadata with the two pinned executables."""
import json
from pathlib import Path
import tempfile
from typing import Literal, TypedDict
import unittest
from inventory import AGENT, BUILD, CUA, FERRO, Probe, pinned


class Metadata(TypedDict):
    content: list[dict[str, str]]
    structuredContent: dict[str, float]


def metadata(probe: Probe, mode: Literal["display", "pointer"], *flags: str) -> Metadata:
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "geometry", "version": "1.0"}}}
    call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "get_desktop_state", "arguments": {"metadata_only": mode}}}
    frames = [json.dumps(init), '{"jsonrpc":"2.0","method":"notifications/initialized"}', json.dumps(call)]
    lines = probe.run("mcp", *flags, "--legacy-mcp", stdin="\n".join(frames) + "\n")
    for line in lines.splitlines():
        reply = json.loads(line)
        if reply.get("id") == 2:
            result: Metadata = reply["result"]
            if any(part["type"] != "text" for part in result["content"]):
                raise AssertionError("Unexpected non-text metadata")
            return result
    raise AssertionError("No metadata response")


class Geometry(unittest.TestCase):
    def test_agent_display_list(self) -> None:
        pinned("deps/agent-desktop")
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            expected = json.loads(Probe(AGENT, Path(directory)).run("list-displays"))
            self.assertEqual(json.loads(Probe(FERRO, Path(directory)).run("list-displays")), expected)

    def test_cua_metadata(self) -> None:
        pinned("deps/cuda-drivers")
        with tempfile.TemporaryDirectory(dir=BUILD) as directory:
            cua = Probe(CUA, Path(directory))
            ferro = Probe(FERRO, Path(directory))
            flags = ("--direct", "--no-overlay")
            self.assertEqual(metadata(ferro, "display"), metadata(cua, "display", *flags))
            for _ in range(8):
                before = metadata(cua, "pointer", *flags)
                actual = metadata(ferro, "pointer")
                if before == metadata(cua, "pointer", *flags):
                    self.assertTrue(before == actual, "Pointer coordinates or text differed")
                    return
            self.fail("No stationary sample during comparison")


if __name__ == "__main__":
    unittest.main()
