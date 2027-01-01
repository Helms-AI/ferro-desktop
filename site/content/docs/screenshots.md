# Screenshots

Take a picture of one window, even when other windows cover it.

```sh
ferro-desktop screenshot --app Calculator --window-id w-1037518 calculator.png
```

```json
{"ok":true,"command":"screenshot","data":{"format":"png","width":552,"height":908,"scale_factor":2.0,"path":"calculator.png"}}
```

The size is in pixels. Divide by `scale_factor` for the size on screen.

![The saved picture of Calculator](/images/calculator.avif)

On a Mac this needs the Screen Recording permission.

> Always name the app or window. With neither, FerroDesktop takes the whole main display, with everything on it.

`screenshot --screen N` takes one display on purpose.

## When to use one

Read the [tree](snapshot) to find and press things. Take a picture to judge how something looks, or when an app describes itself badly.
