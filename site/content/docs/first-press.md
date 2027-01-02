# Your first press

Work out 7 × 6 in Calculator without touching the mouse. This is the run on the front page.

This example is for a Mac. Open Calculator first, with nothing typed in.

## 1. Find the window

```sh
ferro-desktop list-windows --app Calculator
```

The reply has an `id` such as `w-1037523`. Use yours in place of it below.

## 2. Find a key by name

```sh
ferro-desktop --session calc find --app Calculator --window-id w-1037523 --role button --name 7 --exact --first
```

The reply has a `ref_id`. It names that one button, in that window, as it is now.

## 3. Press it

Quote the reference you were given:

```sh
ferro-desktop --session calc click "@s18h8sy0u9n0dp:e7"
```

```json
{"version":"2.6","ok":true,"command":"click","data":{"action":"click","disposition":{"delivery":"delivered_unverified","retry":"unsafe"},"steps":[{"label":"AXPress","mechanism":"semantic_api","outcome":"succeeded","verified":false}]}}
```

Calculator has accepted the press. [Delivery](delivery) explains why the reply says `delivered_unverified`.

## 4. Find the next key, then press that

Repeat steps 2 and 3 for `Multiply`, `6` and `Equals`. Search again each time. If you press with a reference from before the last press, you get this:

```json
{"version":"2.6","ok":false,"command":"click","error":{"code":"STALE_REF","message":"The window or control tree changed","disposition":{"delivery":"not_delivered","retry":"safe"}}}
```

Nothing was pressed. The window changed, so the old reference no longer proves which button you meant.

## 5. Read the answer

```sh
ferro-desktop --session calc snapshot --app Calculator --window-id w-1037523 --max-depth 30
```

Near the top of the tree is a text named `Edit field` with the value `42`.

![Calculator showing 7×6 and the answer 42](/images/calculator.avif)

Calculator can stay behind other windows for all of this.
