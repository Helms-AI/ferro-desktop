# Windows

Find out which apps and windows are open, and move them if you need to.

## List them

```sh
ferro-desktop list-apps
ferro-desktop list-windows --app Chess
```

Each window has an `id`, a title, its `bounds`, and whether it is `visible`, `minimized` or focused. Pass the `id` as `--window-id` to other commands. It settles which window you mean when an app has several.

If the app isn't running, the reply is `APP_NOT_FOUND`.

## Menus, sheets and alerts

```sh
ferro-desktop list-surfaces --app Chess
```

This lists what an app has open on top of its windows. Read one with `snapshot --surface sheet`. The kinds are `window`, `focused`, `sheet`, `popover`, `alert`, `menu` and `menubar`.

## Move and size

```sh
ferro-desktop move-window --app Chess --x 100 --y 80
ferro-desktop resize-window --app Chess --width 900 --height 700
ferro-desktop minimize --app Chess
ferro-desktop restore --app Chess
```

Write a negative position as `--x=-100`. `maximize` fits the window to its display. Note the old bounds first if you want to put it back.

## Bring one forward

```sh
ferro-desktop focus-window --app Chess
```

This takes the keyboard away from the app in front. Most work doesn't need it.

## Displays

`ferro-desktop list-displays` gives each display's position, size and scale.
