# Keep a record

Start a recorded run to see afterwards what an agent did, and how long each step took.

```sh
ferro-desktop session start --name demo
```

The reply has a `session_id` such as `run-sngr7hk4emj0f`. Use it as the session for every command in the run.

```sh
ferro-desktop --session "$ID" trace show --limit 20
ferro-desktop --session "$ID" trace export --out timeline.html
ferro-desktop session end "$ID"
```

`trace export` writes one web page with every step in order. Our Chess move made 22 events.

## What is recorded

An event has the command, its start and end, how long it took, and whether it worked:

```json
{"event":"command.end","command":"find","duration_ms":127,"ok":true}
```

The record stays on your computer. Start with `--no-trace` if you want none.

## Tidy up

`session list` shows your runs. `session gc --ended` removes the finished ones and their events.
