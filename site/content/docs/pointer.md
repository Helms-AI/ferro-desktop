# The real pointer

Off unless you allow it. Turn it on with `--headed` when an app gives you no other way.

Without permission, the answer is no:

```json
{"version":"2.6","ok":false,"command":"mouse-click","error":{"code":"POLICY_DENIED","message":"Physical input requires --headed","disposition":{"delivery":"not_delivered","retry":"safe"}}}
```

`--headed` goes before the command. A person sets it when they start the program. A tool call from an agent can't turn it on.

```sh
ferro-desktop --headed mouse-click --xy 640,360
ferro-desktop --headed hover --xy 640,360
ferro-desktop --headed drag --from-xy 200,200 --to-xy 500,200
ferro-desktop --headed mouse-wheel --x 640 --y 360 --dy -3
```

Positions are points on the whole desktop. Get a control's place with `get REF --property bounds`.

If the person moves the mouse during a `mouse-move` or a drag, FerroDesktop stops and leaves the pointer to them.

## Show someone what is happening

```sh
ferro-desktop --session tour --headed highlight "$FIRST" "$SECOND"
```

This points out controls one by one, with a glow around the screen. It presses nothing and leaves your real pointer alone. Use it to explain a screen to somebody.
