# Find a control

Search a window by role, name or text. You get back a reference you can use.

![A Chess board after one move each, e4 and e5](/images/chess-after.avif)

To FerroDesktop, the Chess app is 64 buttons. An occupied square is named for its piece, such as `white pawn, e2`. An empty one is named for its place, such as `e4`.

```sh
ferro-desktop --session chess find --app Chess --role button --name "white pawn, e2" --exact --first
```

```json
{"role":"button","name":"white pawn, e2","value":null,"ref_id":"@s3bc14jn0u0krl:e13","interactive":true,"path":["window","group"],"states":[]}
```

Press that reference, then find and press `e4`. The pawn moves, and the computer answers.

## Say what you want

| Option | Matches |
|---|---|
| `--role ROLE` | The exact kind, such as `button`, `link` or `checkbox` |
| `--name TEXT` | Part of the name |
| `--value TEXT` | Part of the value |
| `--text TEXT` | Part of the name, value or description |
| `--state checked` | Controls in that state. Add `=false` for those that are not |
| `--exact` | The whole name, value or description |

Use the role and the name together. A link and the text inside it often share a name.

## Say how many

| Option | Reply |
|---|---|
| none | Up to 50 matches |
| `--first`, `--last`, `--nth N` | One match. `N` starts at 0 |
| `--limit N` | Up to `N` matches. 0 removes the limit |
| `--count` | Only the number. Your references stay valid |

No match is not an error. The reply is `"match":null`, so check for that before you go on.

## Look in one place

Find a section first, then pass its reference as `--root`. The search stays inside it.
