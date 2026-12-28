"""Offline tests for the surface inventory generator."""
import unittest
from inventory import parse_help, read_tools


class Inventory(unittest.TestCase):
    def test_nested_help(self) -> None:
        entry = parse_help("""Usage: reference trace [OPTIONS] <COMMAND>

Commands:
  show     Show an event
  save-as  Export
  help     Help

Options:
  -v, --verbose      Verbose
      --session <ID>
          use --other in prose
  -h, --help         Help

Examples:
  reference trace show --example""")
        self.assertEqual(entry.commands, ("show", "save-as"))
        self.assertEqual(entry.usage, "reference trace [OPTIONS] <COMMAND>")
        self.assertEqual(entry.options, ("-v, --verbose", "--session <ID>", "-h, --help"))

    def test_tool_schema_and_drift(self) -> None:
        frame = '{"id":2,"result":{"tools":[{"name":"select","inputSchema":{"type":"object","properties":{"id":{"type":"integer"},"mode":{"enum":["a","b"]}},"required":["id"]},"risk":{"class":"r2"}}]}}'
        tools = read_tools('{"method":"notifications/message"}\n' + frame)
        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0].fields, ("id*", "mode"))
        self.assertEqual(tools[0].risk, "r2")
        self.assertNotEqual(tools[0].digest, read_tools(frame.replace("integer", "string"))[0].digest)

    def test_partial_or_invalid_discovery(self) -> None:
        for frame in ('{"id":2,"error":{"code":1}}','{"id":2,"result":{"tools":[]}}',
                      '{"id":2,"result":{"tools":[{"name":"x","inputSchema":{}}],"nextCursor":"p2"}}',
                      '{"id":2,"result":{"tools":[{"name":"x","inputSchema":{}},{"name":"x","inputSchema":{}}]}}'):
            with self.assertRaises(ValueError):
                read_tools(frame)


if __name__ == "__main__":
    unittest.main()
