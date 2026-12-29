"""Compare snapshot-bound refusals against Cua on an isolated native button."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import TypedDict
import unittest
from fixture_app import Fixture, build_fixture
from inventory import BUILD, CUA, FERRO, pinned
from test_browser import read_event
from test_interop import run_driver
from test_tokens import Reply, State


class Outcome(TypedDict):
    status: str
    code: str


class Client:
    def __init__(self, home: Path, binary: Path, *options: str) -> None:
        env = {"PATH": os.defpath, "HOME": str(home), "CUA_HOME": str(home / ".cua"),
               "DO_NOT_TRACK": "1", "CUA_TELEMETRY": "0"}
        self.server = subprocess.Popen([binary, "mcp", "--legacy-mcp", *options], cwd=home,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                       env=env, text=True)
        self.sequence = 0

    def close(self) -> None:
        assert self.server.stdin and self.server.stdout
        self.server.stdin.close()
        self.server.wait(timeout=6)
        self.server.stdout.close()

    def initialize(self) -> None:
        assert self.server.stdin
        self.server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "fixture", "version": "1.0"}}}) + "\n")
        self.server.stdin.flush()
        if "result" not in json.loads(read_event(self.server)):
            raise AssertionError("MCP initialization failed")
        self.server.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')

    def call(self, name: str, **args: str | int) -> Reply:
        assert self.server.stdin
        self.sequence += 1
        frame = {"jsonrpc": "2.0", "id": self.sequence, "method": "tools/call",
                 "params": {"name": name, "arguments": args}}
        self.server.stdin.write(json.dumps(frame) + "\n")
        self.server.stdin.flush()
        while True:
            reply = json.loads(read_event(self.server))
            if reply.get("id") == self.sequence:
                result: Reply = reply["result"]
                return result


class TokenContract(unittest.TestCase):
    def test_revisions_and_delivery(self) -> None:
        pinned("deps/cuda-drivers")
        app = "FerroWindowFixture"
        owner = Fixture(build_fixture(app, "tests/fixtures/Windows.swift"))
        self.addCleanup(owner.close)
        self.assertEqual(read_event(owner), "ready")
        rows = json.loads(run_driver("list-windows", "--app", app))["data"]
        row = next(r for r in rows if r["pid"] == owner.pid and '"Two"' in r["title"])
        key = int(row["id"][2:])
        directory = tempfile.TemporaryDirectory(dir=BUILD)
        self.addCleanup(directory.cleanup)
        pairs: list[list[Outcome]] = []
        for binary, flags in ((CUA, ("--direct", "--no-overlay")), (FERRO, ())):
            client = Client(Path(directory.name), binary, *flags)
            self.addCleanup(client.close)
            client.initialize()
            state: State = client.call("get_window_state", pid=owner.pid, window_id=key,
                                       tree_format="elements", include_screenshot=False)["structuredContent"]
            button = next(e for e in state["elements"] if e.get("label") == "Select Two")
            token = button["element_token"]
            outcomes: list[Outcome] = []
            for handle, revision in ((token, 1), ("sffffffff:997", state["ui_tree_revision"])):
                result = client.call("click", pid=owner.pid, window_id=key, element_token=handle,
                                     ui_tree_revision=revision, post_action_wait="none")
                self.assertTrue(result.get("isError"), result)
                data = result["structuredContent"]
                outcomes.append({"status": data["status"], "code": data["refusal"]["code"]})
                if revision == 1:
                    self.assertEqual(data["refusal"]["current"], state["ui_tree_revision"])
                    self.assertEqual(data["refusal"]["expected"], 1)
            pairs.append(outcomes)
            if binary == FERRO:
                result = client.call("click", element_token=token, ui_tree_revision=state["ui_tree_revision"])
                self.assertFalse(result.get("isError"), result)
                self.assertEqual(read_event(owner), "1 Select Two active=false")
                self.assertTrue(client.call("click", element_token=token).get("isError"))
        self.assertEqual(pairs[0], pairs[1])
        self.assertEqual([r["code"] for r in pairs[0]], ["stale_revision", "stale_element_token"])


if __name__ == "__main__":
    unittest.main()
