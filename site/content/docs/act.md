# Use a control

Press, tick, open and scroll, each through the app's own actions.

Every command here takes a reference from [`find`](find) or [`snapshot`](snapshot).

## Press

```sh
ferro-desktop --session demo click "$REF"
```

For buttons and links. Look at the app afterwards to see what happened.

## Tick a box

```sh
ferro-desktop --session demo check "$REF"
ferro-desktop --session demo uncheck "$REF"
```

These say the state you want. If the box is already that way, nothing is sent. Prefer them to `toggle`, which flips the box once, whatever it was.

On something that can't be ticked, you get this:

```json
{"version":"2.6","ok":false,"command":"toggle","error":{"code":"ACTION_NOT_SUPPORTED","message":"This control has no checked state","disposition":{"delivery":"not_delivered","retry":"safe"}}}
```

## Open and close a section

```sh
ferro-desktop --session demo expand "$REF"
ferro-desktop --session demo collapse "$REF"
```

## Scroll

```sh
ferro-desktop --session demo scroll-to "$REF"
ferro-desktop --session demo scroll "$AREA" --direction down --amount 3
```

`scroll-to` brings a control into view and checks that it is there. `scroll` moves an area that lists `Scroll` among its actions. Give it 1 to 1,000 steps.

## Waiting for a control to be ready

An action waits up to 5 seconds for its control to be enabled. Change that with `--timeout-ms`. 0 checks once.
