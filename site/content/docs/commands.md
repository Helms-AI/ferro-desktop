# Commands

Every command in version 0.220.0 on a Mac, from the program's own help.

Put `--session NAME` or `--headed` before the command. For the options and an example, run `ferro-desktop help COMMAND`.

## Start and check

| Command | What it does |
|---|---|
| `version` | Show version, target architecture and OS |
| `status` | Inspect session metadata and permissions without prompting or reading the UI tree |
| `permissions` | Check macOS permissions without prompting |
| `call check_permissions` | Read macOS grants and Secure Event Input |
| `call get_config` | Return the current driver configuration |

## Apps and windows

| Command | What it does |
|---|---|
| `list-apps` | List running applications |
| `list-windows` | List desktop windows, optionally filtered by application |
| `list-surfaces` | List open accessibility menus, alerts, sheets and popovers for one application |
| `list-displays` | List active display IDs, point bounds and backing scales |
| `move-window` | Move application window to new position using macOS Accessibility |
| `resize-window` | Resize application window using macOS Accessibility |
| `focus-window` | Bring a window to front and confirm OS focus |
| `minimize` | Minimize a window |
| `maximize` | Fit a window to its display |
| `restore` | Bring back a minimized window |
| `call list_windows` | List macOS windows with numeric IDs |
| `call list_apps` | List running and installed Mac applications, including bundle paths and active state |
| `call set_window_frame` | Move and resize one exact window using list_windows coordinates and verify the result |
| `call bring_to_front` | Leave a Mac window in front and verify focus |
| `call get_desktop_state` | Read main display dimensions or pointer coordinates in points without image capture |

## Read

| Command | What it does |
|---|---|
| `snapshot` | Read an application menu or window accessibility tree |
| `find` | Find controls and text in an application window or menu |
| `get` | Read a control from the current snapshot or named session |
| `is` | Read an accessibility state and its applicability |
| `wait` | Wait for a duration, text count, window title, new notification, menu state, lifecycle event or live element predicate without sending input |
| `screenshot` | Capture a window or display as PNG |
| `call get_window_state` | Observe a window with accessibility and optional PNG or JPEG |

## Act

| Command | What it does |
|---|---|
| `click` | Press a button or link using accessibility without physical input |
| `check` | Check a checkbox or switch if needed and verify its state |
| `uncheck` | Uncheck a checkbox or switch if needed and verify its state |
| `toggle` | Press a checkbox or switch once and verify the change |
| `expand` | Expand an accessible disclosure and verify its state |
| `collapse` | Collapse an accessible disclosure and verify its state |
| `scroll` | Scroll a referenced area up, down, left or right using accessibility |
| `scroll-to` | Reveal an accessible control and verify its visible bounds without wheel input |
| `focus` | Set accessibility focus and verify it |
| `set-value` | Set and verify a text field |
| `clear` | Clear and verify a text field |
| `call click` | Press a snapshot element using background accessibility |
| `call set_value` | Set and read back an editable field using an accessibility token |

## Real pointer

| Command | What it does |
|---|---|
| `hover` | Move to a screen point and verify pointer position |
| `mouse-move` | Glide the physical pointer with a visible screen glow |
| `mouse-click` | Click at a screen point with --headed |
| `mouse-wheel` | Scroll at a screen point with --headed |
| `drag` | Drag between two screen points with --headed |
| `highlight` | Point out visible controls for one second each with a gliding cursor and continuous session glow |

## Notifications

| Command | What it does |
|---|---|
| `list-notifications` | Read private notifications from an open Notification Center |
| `notification-action` | Press a named action on a visible notification after checking its identity |
| `dismiss-notification` | Dismiss a visible notification after checking its identity |
| `dismiss-all-notifications` | Dismiss the original matching alerts in an open Notification Center |

## Clipboard

| Command | What it does |
|---|---|
| `clipboard-get` | Read clipboard text, file references or PNG data |
| `clipboard-set` | Supply text, a PNG path or a list of existing absolute paths |
| `clipboard-clear` | Remove all system clipboard formats |
| `call clipboard_read` | List available formats |
| `call clipboard_write` | Write text, a PNG image or one file reference |

## Sessions and records

| Command | What it does |
|---|---|
| `session start` | Start a private macOS agent run |
| `session list` | List local agent runs |
| `session end` | End an agent run by ID or server binding |
| `session gc` | Collect ended agent sessions and their recorded events |
| `trace show` | Read recent agent events |
| `trace export` | Create a private HTML timeline |

## Serve

| Command | What it does |
|---|---|
| `call` | Run one of the Cua-style tools with a JSON object |
| `mcp` | Serve tools over JSON-RPC on stdio |

`key-down`, `key-up`, `mouse-down` and `mouse-up` exist but always refuse. A key or button held by one command could stay held. Use a whole click or drag.
