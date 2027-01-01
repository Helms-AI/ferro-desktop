# Sessions

A session keeps one agent's references apart from another's.

```sh
ferro-desktop --session review find --app Chess --name e4 --exact --first
ferro-desktop --session review click "$REF"
```

Use the same name on both. Another session can't use that reference:

```json
{"ok":false,"command":"get","error":{"code":"SNAPSHOT_NOT_FOUND","message":"Take a fresh snapshot in this session","disposition":{"delivery":"not_delivered","retry":"safe"}}}
```

A name has 1 to 64 letters, digits, `_` or `-`. You can set it once as `FERRO_DESKTOP_SESSION`.

## How long references last

- A new snapshot or search replaces the old references. `find --count` doesn't.
- On the command line they expire after 15 minutes.
- An MCP connection with no session name keeps its own, until it closes.

## Share between the command line and an agent

Start the server with a session:

```sh
ferro-desktop --session review mcp
```

Now you can search in your terminal, and the agent can use what you found.
