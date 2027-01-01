# Connect an agent over MCP

`ferro-desktop mcp` is a local server that gives an agent 65 tools on a Mac.

The [plugins](install) set this up for you. To add it by hand:

```json
{
  "mcpServers": {
    "ferro-desktop": {
      "type": "stdio",
      "command": "ferro-desktop",
      "args": ["mcp"]
    }
  }
}
```

It speaks JSON-RPC over standard input and output. It opens no network port.

## Names of the tools

Most tools are a command with `desktop_` in front: `desktop_find`, `desktop_click`, `desktop_set_value`. Arguments use underscores, such as `window_id` and `timeout_ms`.

A second, smaller set follows the Cua driver: `list_windows`, `get_window_state`, `click`, `set_value`. Use one set or the other for a task. Their window numbers differ.

## Choose what it may do

| Start it with | Result |
|---|---|
| `mcp` | Works in the background. No real pointer or keys |
| `--headed mcp` | May also use the [real pointer](pointer) |
| `--session NAME mcp` | Shares references with your terminal |
| `mcp --packed-mcp` | One app at a time, through a few combined tools |
| `mcp --text-only` | Sends no pictures in replies |

## A prompt that works well

> Use ferro-desktop to open the Display settings and tell me the resolution. Read the window before each action, and check the result before the next one. Don't change anything.

Name the app, say what it may change, and ask it to check.

## Learn the tools from the program

`ferro-desktop help --json` lists every command with its options, example, effects and MCP schema. It contacts no app.
