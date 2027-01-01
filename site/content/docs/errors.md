# Errors

Each error has a code, a plain message, and whether it is safe to try again.

```json
{
  "ok": false,
  "command": "get",
  "error": {
    "code": "SNAPSHOT_NOT_FOUND",
    "message": "Take a fresh snapshot in this session",
    "disposition": { "delivery": "not_delivered", "retry": "safe" }
  }
}
```

## Codes

| Code | Meaning | What to do |
|---|---|---|
| `INVALID_ARGS` | The command isn't complete or contradicts itself | Read `help COMMAND` |
| `STALE_REF` | The window changed after you read it | Read it again |
| `SNAPSHOT_NOT_FOUND` | This session has no such reading, or it expired | Read it in this session |
| `ELEMENT_NOT_FOUND` | The control is gone | Search again |
| `ELEMENT_DISABLED` | The control can't be used now | Wait for `enabled` |
| `ACTION_NOT_SUPPORTED` | The control can't do that | Check its actions |
| `ACTION_FAILED` | The app refused or the check failed | Look at the app first |
| `AMBIGUOUS_TARGET` | More than one thing matches | Add `--window-id` or narrow the search |
| `APP_NOT_FOUND` | The app isn't running under that name | Use `list-apps` |
| `WINDOW_NOT_FOUND` | The window has closed | Use `list-windows` |
| `APP_UNRESPONSIVE` | The app doesn't answer | Wait, then look again |
| `TIMEOUT` | The time you allowed ran out | Look, then decide |
| `PERM_DENIED` | The system permission is missing | See [install](install#give-it-permission-on-a-mac) |
| `POLICY_DENIED` | It needs `--headed` | Ask the person |
| `PLATFORM_NOT_SUPPORTED` | This system can't do it | See [platforms](platforms) |
| `NOTIFICATION_NOT_FOUND` | The notification has gone | List them again |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | It worked |
| 1 | The operation failed |
| 2 | The command was written wrongly |

Replies go to standard output as JSON, errors included.
