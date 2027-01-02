# Wait for a result

Wait for something you can see, not for a number of seconds.

```sh
ferro-desktop wait --app Calculator --text 42 --timeout 1000
```

A search that succeeds says how long it took:

```json
{"version":"2.6","ok":true,"command":"wait","data":{"found":true,"text":"Ferro","role":"window","ref":null,"snapshot_id":"sdf13qto8gq0d","elapsed_ms":114}}
```

One that runs out of time says so, and says what to do:

```json
{"code":"TIMEOUT","message":"Text (5 chars) did not match within 600ms","recovery":{"strategy":"inspect_state_then_retry_original","retryable":true,"requires_fresh_snapshot":true,"retry_after_ms":250}}
```

## What you can wait for

| Command | Waits until |
|---|---|
| `wait --app A --text T` | The text appears |
| `wait --app A --text T --count 0` | The text is gone |
| `wait --app A --window T` | A window has this in its title |
| `wait --element REF --predicate enabled` | A control is ready |
| `wait --element REF --predicate value --value V` | A field holds exactly this |
| `wait --menu` | A menu opens |
| `wait --event window-opened` | The event happens |
| `wait 500` | Half a second has passed |

Choose one condition for each call. The limit for a condition is 30 seconds unless you set `--timeout`, in milliseconds.

The events are `app-launched`, `app-terminated`, `window-opened`, `window-closed`, `focus-changed`, `surface-appeared` and `surface-dismissed`.
