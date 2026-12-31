# ferro-desktop

A desktop automation engine written in [Ferro](https://github.com/Helms-AI/ferro). The goal is to let agents operate native apps and browse the web through the operating system's accessibility APIs, with verifiable results and explicit control over whose keyboard, pointer and windows may be affected.

**Apple Silicon, experimental Linux ARM64 and Windows x64 support.** On macOS the CLI and stdio MCP server share accessibility search and actions on selected controls. Named sessions let one client find a control and another use it. See the [implementation strategy](docs/strategy.md) and [parity inventory](docs/parity.md). Compare the [pinned CLI and MCP surfaces](docs/surfaces.md) with the current tool catalog.

## Universal plugin

Install `ferro-desktop@ferro` from [Helms-AI/ferro-marketplace](https://github.com/Helms-AI/ferro-marketplace). The [plugin](plugin/README.md) includes Agent Plugins, Claude Code, Codex, Cursor and Antigravity manifests. The bundled launcher selects a native runtime for Apple Silicon or Linux ARM64.

~~~sh
codex plugin marketplace add Helms-AI/ferro-marketplace
codex plugin add ferro-desktop@ferro
~~~

For Claude Code, use `/plugin marketplace add Helms-AI/ferro-marketplace` followed by `/plugin install ferro-desktop@ferro`. To assemble all three runtimes on Apple Silicon with Docker running, first download the tested Windows artifact from the matching commit with `gh run download RUN_ID -n windows-x86_64 -D .build/windows-artifact`. Then run `sh ci/build-plugin.sh` and `python3 -B ci/test_plugin.py`. A local build without the Windows artifact still produces macOS and Linux binaries. Universal packaging requires the artifact. The build verifies the released compiler archive before extraction.

Pushes to main verify a clean package and call the marketplace vendor workflow with the approved publisher credential. The workflow opens a marketplace PR for a new plugin version. Keep the version in the five manifests and the CLI synchronized and bump it for every payload change. Desktop interaction tests require a logged-in authorized test machine and run separately from the hosted packaging checks.

## Windows x64

On Windows x64, use the bundled native executable from the plugin directory.

~~~powershell
.\runtime\ferro-desktop-windows-x86_64.exe help --json
.\runtime\ferro-desktop-windows-x86_64.exe list-apps
.\runtime\ferro-desktop-windows-x86_64.exe list-windows --app notepad.exe
~~~

For a native Windows MCP client, use `mcp.windows.json` with the plugin
directory as the working directory. If your client uses a different working
directory, set the command to the absolute path of the executable with
`mcp` as its single argument. The default shell launchers target macOS and
Linux. On Windows, start with `desktop_list_apps` and `desktop_list_windows`.
Confirm the executable name, PID, process instance, title and window ID.
Pass `app` and `window_id` to `desktop_snapshot` or `desktop_find`.

Use repeated `--state` flags to narrow a search. For example,
`--role checkbox --state checked --state disabled=false` finds checked
boxes without the disabled flag. In MCP pass
`"states": ["checked", "disabled=false"]`. All conditions must match.
Use `--count` to check how many match without replacing current references.
A negative condition tests whether a flag is absent. A provider that
omits a state cannot confirm its opposite.

Use `--timeout-ms` on `snapshot` or `find`, or pass `timeout_ms`
to their MCP tools. The defaults are 3000 ms for snapshots and 5000 ms
for searches. Zero requests an immediate timeout. The maximum is
86400000 ms. A timeout discards the candidate tree. An outstanding
accessibility call can delay the response.

~~~powershell
$driver = ".\runtime\ferro-desktop-windows-x86_64.exe"
& $driver snapshot --app msedge.exe --window-id $windowId --include-bounds --max-depth 40
& $driver find --app msedge.exe --window-id $windowId --role link --name "Open receipt" --exact --first
~~~

Set `$windowId` to the verified ID before running these examples. UI Automation
reads accessible controls in one window. Inspect `data.complete` and increase
the depth if the tree stops before the page. Prefer role and name together
when a link and its text have the same name. Use `--count` to disambiguate
matches. Searching can read non-password field contents.

Use the same session for CLI and MCP reads. For example, after checking
the window ID, read the live rectangle of the review link.

~~~powershell
$reply = & $driver --session review find --app msedge.exe --window-id $windowId --role link --name "Open receipt" --exact --first | ConvertFrom-Json
if ($reply.ok -and $reply.data.match.ref_id) {
    $target = $reply.data.match.ref_id
    & $driver --session review get $target --property bounds
    & $driver --session review is $target --property enabled
}
~~~

Pass `--session review mcp` to the server for interoperability, or set
`FERRO_DESKTOP_SESSION`. Use `desktop_get` and `desktop_is` with `ref_id` and
`property`. Check `data.live` for bounds and `data.applicable` for states.
An unnamed server keeps its own references in memory. The CLI default
and named sessions save identity digests and window, process and snapshot
metadata under the volatile current-user registry key
`HKCU\Software\FerroDesktopSessions`. No field contents are saved.
Use `get REF` for text and `is REF` for visibility. Both commands accept
`--property` before or after the reference, including `get --property=role REF`.
Check applicability before interpreting a state result.

References expire after 15 minutes. A complete snapshot or non-count
search replaces the previous record for that session. Refresh on
`STALE_REF` or `SNAPSHOT_NOT_FOUND`. For a confirmed, writable text field in
that session, use `set-value REF VALUE` or `clear REF`. The MCP equivalents
are `desktop_set_value` with `ref_id` and `value`, and `desktop_clear` with
`ref_id` alone. Use test data and keep secrets out of arguments. The
provider can focus the field. No typing or clipboard fallback is used.
Field edits wait up to 5000 ms for enablement by default. Override this
with `--timeout-ms 500` or MCP `timeout_ms`. Zero checks once.
If macOS temporarily cannot read the enabled state, Ferro rechecks window
ownership and field identity before trying that read once more within the
remaining budget. It never repeats a write to recover from a failed read.
After delivery, Ferro checks the value up to 25 times within the verification
deadline. A delivered but unverified edit may already have changed the field.
Use `set-value REF -- --timeout-ms=10` to enter the literal text
`--timeout-ms=10`. Clearing always writes an empty string.

For CLI input from a pipe or redirected file, use `set-value REF --stdin`.
Send up to 128 KiB of UTF-8 without NUL bytes. Empty input clears the field.
The driver reads through EOF before attempting the edit. Use
`set-value REF -- --stdin` to enter the flag itself.

Check `data.disposition.delivery` and verify the application outcome
separately. A matching field value cannot confirm that the app saved
the change. If delivery is uncertain, inspect the field before deciding
whether another action is appropriate. For a visible, enabled checkbox, inspect
`is REF --property checked` and confirm `data.applicable`. Choose
`check REF` or `uncheck REF` for an explicit target. Use `toggle REF`
only when inversion is intended. MCP accepts `ref_id` on `desktop_check`,
`desktop_uncheck` and `desktop_toggle`. Use the same session throughout.
Pass `--timeout-ms 1500` or MCP `timeout_ms` to wait for a disabled
checkbox to become enabled. Zero checks once. The default wait is
5000 ms. Only a confirmed pre-delivery disabled
state permits another attempt.

Read `data.post_state`, `data.steps` and `data.disposition`. An already
satisfied request skips delivery. Three-state controls can produce two
application events. Refresh state after a failure and never replay an
uncertain toggle.

On Windows and Linux, check `is REF --property expanded` first.
When `data.applicable` is true, use `expand REF` or `collapse REF`.
The MCP tools `desktop_expand` and `desktop_collapse` take `ref_id` and
optional `timeout_ms`. The CLI accepts `--timeout-ms 500`. The default
enablement wait is 5000 ms. A disabled disclosure returns ACTION_FAILED
when checked once at zero and TIMEOUT when a positive wait expires.
After loading a saved reference, macOS uses one positive timeout for
live target validation, enablement, the interaction lock, delivery and
verification. If a press was sent and
acknowledged but verification timed out, the error reports
`delivered_unverified`. Inspect the control before deciding what to do next.
A popup can take focus. Read `data.post_state` and `data.disposition`. An already satisfied
request skips delivery. Never replay a request with uncertain delivery.

Use `click REF` or `desktop_click` with `ref_id` on an enabled, visible
button or link. This requests a semantic action without moving the pointer.
To wait for enablement, pass `--timeout-ms 1500` or MCP `timeout_ms`.
Zero checks once. The default wait for enablement is 5000 ms.
If a control stays disabled, inspect the failed check under
`error.details.last_report.report.checks` and refresh the snapshot
before retrying. With a zero budget, read `error.details.checks` directly.
A click can navigate or open a window. A successful call reports
`delivered_unverified`. Check the resulting title or take a new snapshot
before continuing. Never automatically replay the action.

Keyboard focus can bring another window forward. With the user's permission,
run `--session review --headed focus REF` or start the server with
`--session review --headed mcp` and call `desktop_focus` with `ref_id`.
The default server denies focus changes. A tool call cannot override the
process policy. Inspect `data.steps` for verified focus. Windows physical
pointer input, typing, screen capture and embedded libraries remain open.

## Linux ARM64

Use a logged-in Linux desktop with a session bus, AT-SPI 2, GLib, GObject, libX11, libxcb, libXrandr, libXtst, libXext, libsqlite3.so.0, Cairo and zlib. Tests use Ubuntu 24.04 for GTK and Debian 13 for Firefox ESR. The CLI and MCP server include verified text edits. Use `ferro-desktop help --json` for the schemas available on this platform.

1. Run `ferro-desktop list-apps --app NAME` to search registered applications by substring.
2. Use `ferro-desktop list-windows --app NAME` with the exact app name. Verify the title and PID, then run `ferro-desktop snapshot --app NAME --window-id ID`. Without an ID, snapshot and find use the sole or uniquely focused window.
3. Confirm the window and target, then pass a complete snapshot's `ref_id` to `get`, `is`, `set-value`, `clear` or `click`. Use `--headed focus REF` only when an application focus change is authorized. Text replacement works through AT-SPI without moving keyboard focus.
4. Use `--session NAME` or `FERRO_DESKTOP_SESSION` on both clients to share references between CLI and MCP. The newest complete snapshot replaces previous references. Without a name, CLI uses its own cache and each MCP connection is isolated.

On Windows, use `ferro-desktop call list_windows '{"pid":123}'` or MCP
`list_windows` to inspect one process. Replace 123 with the target PID.
A PID query also includes visible, unowned top-level app windows with
empty or whitespace-only titles. Global and app-only queries omit them.
Titled tool palettes and minimized windows remain in the result. Use
`on_screen_only` to exclude minimized and cloaked windows. Without a
filter this discloses desktop titles. Higher z_index means nearer the
front. Use `list-windows` for the accessibility IDs used by snapshot.

On Windows and X11, `clipboard-get --format auto` or MCP
`{"format":"auto"}` selects file references first, then images, then
text. Windows refuses images. X11 exports PNG files.
Request text explicitly if that is the only content you need.

On Windows, use `ferro-desktop call clipboard_read '{}'` or the MCP tool
`clipboard_read` to list formats. Only request `{"include_text":true}`
when authorized. The structured response then includes available text.
The MCP summary omits it. More than 256 formats returns unavailable.

On Windows, request shared clipboard contents only with permission. Use
`clipboard-get` or `desktop_clipboard_get` with the default text format.
Missing Unicode text returns `found: false`. The limit is one million
UTF-16 units. Use `--format file-urls` or MCP `{"format":"file_urls"}`
to read up to 1,024 Windows file paths without opening them. Paths can
reveal private names. Sessions share the clipboard. If its contents
change during a read, the reader retries once. A second change returns
`TIMEOUT`. A delayed owner may
block the read. Images, writes and clearing remain unavailable.

On Windows x64, run `list-displays` or call `desktop_list_displays`
without arguments. Inspect `data[]` for monitor IDs, primary status,
physical pixel bounds and scale (effective DPI divided by 96). Origins
can be negative. Refresh the list after a monitor or scale change.
The command reads geometry without capturing the screen.

To scroll by an amount on macOS, choose a `scrollarea` reference that
advertises `Scroll`. Run `scroll REF --direction down --amount 3` or call
`desktop_scroll` with `ref_id` and optional `direction`, `amount` and
`timeout_ms`. Directions are up, down, left and right. Defaults are down,
three units and 5000 ms of preflight. Use 1 to 1000 units. The embedded
action is `AD_ACTION_KIND_SCROLL` with `scroll.direction` and `scroll.amount`.
At a viewport edge the action may be accepted without observed movement.
If delivery is unverified, inspect fresh bounds before deciding to retry.

On macOS, use `scroll-to REF --timeout-ms 3000` or call
`desktop_scroll_to` with `ref_id` and optional `timeout_ms` in the same
session as the snapshot. The preflight budget defaults to 5000 ms.
Zero checks immediately. The embedded action is `AD_ACTION_KIND_SCROLL_TO`.
Accessibility must already be available. Ferro uses AXScrollToVisible
or the enclosing scroll area's accessible scrollbars and page actions.
It checks live clipping bounds without moving the pointer or clicking.
Look for `scroll_to_visible_verified` in `data.steps`. If verification
fails after delivery, refresh the snapshot before deciding whether to retry.

On Windows, choose the viewport whose snapshot advertises `Scroll`. Run
`scroll REF --direction down --amount 3` or call `desktop_scroll` with
`ref_id` in the same session. Directions are up, down, left and right.
Each unit is a small UI Automation step. The defaults are down, three steps
and a 5000 ms timeout. Use 1 to 1000 steps and set `--timeout-ms` or
`timeout_ms` to bound new attempts. A native call in progress can finish later.

A background WPF viewport can take focus. Use `--headed` before the command
or `mcp` only when activation is allowed. Check `data.steps[0].verified` for
a changed scroll percentage or bounds. At an edge, delivery may have no
visible effect. On partial delivery check `error.details.completed_steps`
and refresh the viewport before deciding whether to continue.

On Windows, use `scroll-to REF --timeout-ms 3000` or call
`desktop_scroll_to` with `ref_id` and optional `timeout_ms`. Use the same
named session as the original snapshot or search. Check `data.steps` and
`data.disposition`. The driver prefers UI Automation ScrollIntoView.
If the control lacks that pattern, it looks for a scrolling ancestor
in the same process and adjusts its scroll percentage. A fully visible
target can skip that adjustment. WPF can activate the window during
a scroll. If the window is in the background, use `--headed scroll-to`
or start `--headed mcp` only with permission to activate it. Refresh
bounds after scrolling and inspect the page before retrying an uncertain
delivery.

On Linux X11, start `--headed mcp` with permission to show the blue
screen rim throughout the session, including idle time. For authorized
physical movement, call `desktop_mouse_move` with `xy` as a string or run
`--headed mouse-move --xy 420,300`. Use X11 root pixels. The pointer and
halo glide together. Check the verified whole-pixel position at `data.x`
and `data.y`. A button press, unexpected motion or a modifier can interrupt
the glide. Do not automatically retry interrupted input. The CLI holds
the glow for at least five seconds. Requires XTEST and Shape 1.1 with
24-bit color. Wayland physical input is unsupported.

On Linux X11, prefer `scroll-to` to reveal a specific control through AT-SPI.
For physical wheel input, confirm that the intended viewport is active,
uncovered and advertises `Scroll`. Use the same session to find a
`scrollarea` and run `--headed scroll REF --direction down --amount 3`.
For MCP, start `--headed mcp` and call `desktop_scroll` with `ref_id`.
The optional arguments are `direction` (up, down, left or right), `amount`
(1 to 1000 notches) and `timeout_ms` (default 5000).

This moves the system pointer to the center and can change focus. Only
enable headed input with permission. XTEST and Shape 1.1 with 24-bit color
are required. The blue pointer halo and screen border remain for at least
five seconds. Allow time for that feedback in addition to the input budget.
A successful delivery is unverified. Inspect the viewport before continuing.
If interrupted, check `error.details.physical_delivery_started` and
`delivered_clicks`. Do not replay a partially delivered request.
Wayland sessions do not offer this physical route.

On Linux, reveal a control with `scroll-to REF --timeout-ms 2500` or call
`desktop_scroll_to` with `ref_id` and optional `timeout_ms`. Obtain a
qualified reference from `snapshot` or `find`. Use the same named session
to switch between CLI and MCP. Already visible targets return `skipped`.
The driver uses AT-SPI without clicking, moving the pointer or requesting
keyboard focus. If a viewport crosses the edge of a display, bring it
fully on-screen before retrying. Check fresh bounds after scrolling.
If delivery is uncertain, inspect the page before sending another action.

On Linux X11 with RandR 1.5, use `list-displays` or call
`desktop_list_displays` without arguments. Read `data[]` for monitor IDs,
primary status and pixel bounds. The scale field defaults to 1. Verify
scaling separately before converting coordinates. Native Wayland display
inventory is unavailable. Listing monitors does not capture pixels.

On Windows and Linux, run `list-surfaces [--app NAME]` or call
`desktop_list_surfaces` with an optional `app`. Omit it for the focused app.
Check the PID before acting. A sheet can share its window ID. Windows also
reports focus, and Linux associates open menus with the owning window.
Treat `unclassified` as unknown. Listing preserves existing references.
Refresh the snapshot after navigation before choosing a new target.

On Windows and Linux, use `wait 200` for a fixed delay or
`wait --app NAME --text Ready --timeout 5000` to poll accessible content.
Add `--count 0` to wait for absence. Use `--window TITLE` instead of
`--text` for a title substring. In MCP use `desktop_wait` with `ms` or
with `app`, one of `text` and `window`, optional `timeout` and an optional
exact `count` for text. A successful text wait replaces session references,
even for zero matches. Use a non-null `data.ref` from the new snapshot.
Timeout leaves the previous snapshot in place.

To check current state, use `wait --app NAME --menu --timeout 3000`
or `--menu-closed`. In MCP pass `menu: true` or `menu_closed: true` to
`desktop_wait`. Prefer an explicit app to avoid ambiguity about focus.
To observe a change, start `wait --app NAME --event surface-appeared`
or `--event surface-dismissed` before the action. Inspect
`data.event.surface` for `menu` or `sheet`. An existing dialog does
not count as a new appearance. A closed menu does not imply a closed dialog.

Start an event wait before the change. For example, run
`wait --event window-opened --app NAME --window "Export" --timeout 5000`.
Other shared events are `app-launched`, `app-terminated`, `window-opened`,
`window-closed` and `focus-changed`. In MCP pass `event`, optional `app`
and `timeout` to `desktop_wait`. Window and focus events also accept
`window_id` and an exact `window` title. Check `data.target_unresolved`
before claiming a close or exit. It means the app was already absent.
A rename alone does not open or close a window. For `window-closed`,
the title filter and reported title use the first observation of that
window during the wait, including windows that appear after the wait starts.
Event waits retry temporary read failures within the original deadline.
A failed read cannot establish a baseline or prove a dismissal. Check
`error.details.last_error` on timeout for the last transient failure.
Permission denials and explicit retry refusals stop the wait. No action is replayed.
Polling may miss brief transitions. A timeout cannot prove nothing happened.

Use `wait --element "$REF" --predicate enabled --timeout 3000` in the
same session to observe a control without sending input. MCP accepts
`element`, `predicate` and `timeout`. The default predicate is `exists`.
Use `visible` for visibility, `value` with `--value TEXT` for exact field
contents, or `actionable` with `--action click|set-value|clear` for a
read-only capability check. A successful probe does not guarantee later
delivery. Windows and Linux cannot deliver `type`. Value replies omit
contents, but the caller's command line and logs can expose the argument.
Keep secrets out of wait requests. Refresh stale references before retrying.

Refresh Linux references created before 0.35.0. A page title change
alone no longer invalidates a reference. The process instance, window
and target accessibility paths, position in the reference list, role
and name must still match. Take a new snapshot after navigation.

For a targeted search, run
`ferro-desktop --session web find --app firefox-esr --role link --name Receipt --first`.
Check the match's ancestor path and role before using its reference. CLI and
MCP (`desktop_find`) share the same filters. Use `--count` to preserve the
current session's references. Other complete searches replace them. Search
results may contain editable text, so treat them as private.

For a visible, enabled checkbox with a definite state, use `is REF --property checked`.
Prefer `check REF` or `uncheck REF` for a known target. They skip delivery when
the control already has that state. Use `toggle REF` only to invert the state.
Inspect the disposition before further actions. A changed state confirms the
element value only, not an application save.

To inspect a Linux reference after layout changes, run `get REF --property bounds`.
Use the screen rectangle only when `data.live` is true. Read current flags with
`get REF --property states`. For a specific condition, use `is REF --property expanded`
or `is REF --property selected`. Check `data.applicable` before using `data.result`.
In MCP, pass the same property and `ref_id` to `desktop_get` or `desktop_is`.

On macOS, `get --timeout-ms 5000 REF` shares the default five seconds
between reference lookup and the live read. Adjust the CLI budget from
0 to 86,400,000 milliseconds. A late response is discarded.

On macOS, `get REF --property url` reads the current accessibility URL
without opening it. In MCP, pass `property="url"` to `desktop_get`.
An absent or empty URL returns null. A malformed URL attribute or a
value larger than 65,536 UTF-8 bytes fails with `ACTION_FAILED`.
Windows and Linux return `PLATFORM_NOT_SUPPORTED` for this property.

Use `get REF --property text-styles --offset 0 --limit 4096`
to read formatted text from an accessible control. Each run has a start,
an exclusive end, its text and the formatting the app reports. Offsets count
UTF-16 code units on macOS, Unicode code points on Linux and the provider’s
UI Automation character units on Windows. If `truncated` is true, pass the last run’s end as the
next offset. The CLI accepts 1 to 16,384 units per page and returns at most
256 runs. In MCP, `desktop_get` with `property="text-styles"` reads the
first page. Controls without formatting return `ACTION_NOT_SUPPORTED`.

On Linux and Windows, a timeout after at least one completed run returns
the completed prefix with `truncated` set. Resume at its last end offset.
A timeout before the first run fails. If the control disappears during
the read, refresh the snapshot before retrying.

On macOS, `get REF` returns readable text. A blank text field falls
back to its accessible name, or null if it has no name. Use
`get REF --property value` to verify the exact contents after editing,
including empty strings and spaces. If the system accepts a write
but the contents do not match, Ferro reports `delivered_unverified`.
Inspect the current state before deciding what to do. Never replay
that write automatically.

For a shorter Linux tree, try `snapshot --app NAME --max-depth 2 --include-bounds`.
The window is level 0. Unnamed layout groups can share a level with their children.
A node with `children_count` has more content. Increase the depth to inspect it.
Use `--skeleton` to cap depth at 3, `--interactive-only` or `-i` to omit passive
leaves and `--compact` to collapse redundant layout groups. Screen bounds may
be absent. Check `available_actions` before acting. A collapsed group can have
a read-only reference. For `desktop_snapshot`, pass an integer `max_depth`
(0–50) and booleans `include_bounds`, `interactive_only`, `compact` and `skeleton`.

For Firefox ESR, run `ferro-desktop --session web snapshot --app firefox-esr`.
Check the window title, then locate the intended `webarea` in the tree. Confirm
the link or button offers `Click` and use its reference with
`ferro-desktop --session web click "$REF"` or `desktop_click` in the same session.
Read the page again to verify the result before continuing. A changing page
or browser toolbar can invalidate the tree. Never automatically replay a click.

The Linux cache uses a private `ferro-desktop` directory under the GLib user cache. Each file holds a process ID, snapshot ID, AT-SPI window ID, depth, timestamp and identity digests for the window and each reference. A changed window, target address, index, label or role requires a fresh search. A sibling label change alone leaves other targets usable. Take a new snapshot after updating from 0.25.0 or earlier. Entries expire logically after 15 minutes and are overwritten on the next complete snapshot for that session. The cache stores no field values or labels. Do not pass sensitive values as process arguments.

On Linux, use `desktop_list_apps` for accessibility targets. The
`list_apps` tool and `ferro-desktop call list_apps '{}'` also disclose
visible process names, window titles and installed launcher metadata.
Use them only with permission. Class matches are discovery hints and
cannot establish identity or authorize a launch. No desktop entry is
executed. The last_used field reflects launcher modification time.

On Windows and X11, add `--text` after `get_desktop_state` for a
readable display size or cursor position. MCP returns this summary
alongside structured values.

On Windows, call `get_desktop_state` with `{"metadata_only":"display"}`
for primary screen dimensions in physical pixels and the system scale
factor. Use `{"metadata_only":"pointer"}` for signed cursor coordinates.
These CLI and MCP requests never capture pixels or move the cursor.

On X11, run `ferro-desktop call get_desktop_state '{"metadata_only":"display"}'`
to read the default screen dimensions and scale. Choose `pointer` for
the current root coordinates in pixels. The MCP tool accepts the same
arguments. Both modes read metadata only. Use the separate screenshot command for pixels. Native
Wayland and independent X screens remain unsupported.

Use accessibility first. With permission to capture the selected X11
display, choose its zero-based index from `list-displays` and pass
`screenshot --screen INDEX` or the MCP tool `desktop_screenshot` with
`screen`. Omitting the index selects the primary display. The monitor
must fit inside the root. Pass a new absolute path as the
CLI argument or as `output_path`. Otherwise the CLI returns base64 and
MCP returns an image. Only 24-bit TrueColor displays up to 8,388,608
pixels are supported. App and window selectors are refused.

On X11 with a compatible window manager, use `list_windows` over MCP or
`ferro-desktop call list_windows '{"pid":123,"on_screen_only":true}'`
to inspect native client IDs, client bounds and stacking order. Replace
123 with the target PID. Add an `app` substring to filter by X11 class
without regard to case. A blank or omitted name matches all applications
within the other filters. Higher z_index values are nearer the front.
A null z_index means ordering is unavailable. Filter by PID to limit
title disclosure. The PID is client-reported and cannot authorize actions.
Use `desktop_list_windows` or `list-windows` for the accessibility IDs
accepted by snapshot and find.

On X11, use `clipboard-get --format image --out /absolute/path.png`
or `desktop_clipboard_get` with `format` set to `image`. Omit `out` to
create a new file in a private directory under the user cache. Named
sessions use separate directories. An unnamed session uses the shared
temporary directory for this account. Remove exports when finished.
For a chosen path, use a new absolute filename. Ferro validates PNG chunks and compressed
scanline length before publishing a private file. It refuses path
symlinks and existing destinations. The directory must support unnamed
temporary files. With `auto`, a text or file result leaves the path unused.

On X11, `clipboard-get` and `desktop_clipboard_get` read shared
UTF-8 or Latin-1 STRING text from the CLIPBOARD selection. A missing owner returns
`found: false`. Empty text returns an empty string. The read waits up
to five seconds for the owner across the entire transfer and accepts
up to 64 MiB, including incremental replies. Choose `--format file-urls`
or MCP `{"format":"file_urls"}` for paths from URI lists or GNOME copied
files. This skips remote hosts and returns local paths without opening them.
A malformed local escape fails the entire read. Setting text and
Wayland clipboard access remain unsupported. With permission, use
`clipboard-clear` or `desktop_clipboard_clear` to remove all CLIPBOARD
formats. PRIMARY remains separate. Check the selection before retrying.

On X11, `ferro-desktop call clipboard_read '{}'` lists available formats
without requesting their contents. Use `{"include_text":true}` only when
authorized. The MCP summary omits text even when the structured result
includes it. Session labels do not create private clipboard selections.

The Linux embedded API remains open. The commands below describe macOS unless stated otherwise.

For a native build put Ferro 0.2.0 and Clang on PATH, install the libatspi2.0 and GLib development packages and run `sh ci/build-linux.sh`. For isolated verification use `sh ci/linux-package.sh` with an ARM64 Docker engine. This downloads a checksum-pinned compiler and starts a temporary GTK desktop with no host display or network access during tests. Run `sh ci/test-firefox.sh` next for an isolated Firefox ESR profile with a local test page.

## Clipboard on macOS

Run `ferro-desktop call clipboard_read '{}'` to list formats without
returning text. Set `include_text` to true only when the caller needs the
contents. The agent-desktop command `ferro-desktop clipboard-get` reads
text by default. Empty text and missing text are distinct results.

Use `clipboard-set --stdin` to keep text out of process arguments. The
limit is 128 KiB of UTF-8, including any trailing newline. Invalid UTF-8
and NUL bytes are rejected before a write. `clipboard-set` without an
argument writes empty text. `clipboard-clear` removes all formats.

Use `clipboard-set --file-url PATH` for an existing absolute path.
Repeat the flag to preserve order and duplicates. The equivalent MCP
argument is `file_url`, an array of paths. Read them with
`clipboard-get --format file-urls`. These references expose paths and
do not copy file contents. Cua `clipboard_write` accepts text, a PNG image
or one `file_path` pointing to a regular file and resolves symlinks.

Use `clipboard-set --image PATH` to copy a PNG. The MCP argument is
`image` for `desktop_clipboard_set` or an absolute `image_path` for
`clipboard_write`. Use `clipboard-get --format image` to export a PNG.
Automatic selection (`--format auto`) prefers file references, then
PNG, then text. Plain text remains the default.

Image reads write to a private file. Named sessions use separate cache
directories. Use `--out PATH` or the MCP `out` argument to choose a
destination. An existing regular file there will be replaced. Delete
exports when finished. Automatic cleanup is pending.

The MCP names are `desktop_clipboard_get`, `desktop_clipboard_set`,
`desktop_clipboard_clear`, `clipboard_read` and `clipboard_write`.
Only connect trusted clients. Sessions share the system pasteboard.
A write replaces existing formats, including non-text data. Inspect the
clipboard before retrying a failed mutation.

## CLI discovery for agents

Help works offline without a running desktop or any permission checks. Run the following with `ferro-desktop` on PATH, or substitute `.build/ferro-desktop` after a local build.

~~~sh
ferro-desktop --help
ferro-desktop find --help
ferro-desktop help call get_window_state --json
ferro-desktop help --json
ferro-desktop help --all
~~~

Use the single-topic JSON form when you know the operation. Schema version 1 returns `commands[]` with CLI usage, defaults, an example, an argument array, expected output, side effects and the corresponding MCP tool and input schema. The two entry points `call` and `mcp` have no direct tool schema. `mutates_ui` and `may_capture_pixels` identify possible effects, including effects delegated through those entry points. A read-only command can still expose sensitive data.

Use `example_argv` as a template. Replace placeholders, example IDs and tokens with verified targets before passing individual arguments to a process. Avoid shell evaluation. The MCP input schema describes a JSON object, while CLI flags and positional arguments follow `usage`. For instance, `help click` describes a qualified reference, and `help call click` describes a JSON element token. Run `permissions` in the exact launch context that will operate the desktop.

## Browser demonstration

The [WebKit test](tests/test_browser.py) launches a background window with a nonpersistent data store and JavaScript disabled. It uses accessibility to find a labelled field, focus it, enter a query, submit the form, follow a result and read the destination heading. A local URL handler independently confirms the requested URLs. This exercises an embedded web view. Separate Chrome and Safari tests and independent monitoring of cursor and editor state are still needed.

## Reference sources

| Path | Baseline | Purpose |
| --- | --- | --- |
| [deps/agent-desktop](https://github.com/vercel-labs/agent-desktop/tree/b0b7277bea09b770ef9d1fb45aad667bc432cd57) | v1.3.1 · Apache-2.0 | Semantic operations, waits, error handling, sessions and automation |
| [deps/cuda-drivers](https://github.com/trycua/cua/tree/529243667397abaec5f178035920cc041aed98c6/libs/cua-driver) | 52924366 · MIT core | Cua Driver background input, delivery evidence and platform behavior |

The local name `cuda-drivers` refers to Cua Driver. Git submodules point to whole repositories, so its source lives under `deps/cuda-drivers/libs/cua-driver`.

Ordinary development should work without initializing either reference. To inspect the pinned revisions locally, run the following from the repository root.

```sh
git submodule update --init --depth 1 --filter=blob:none
git submodule status
```

Keep references read-only. Implement behavior independently in Ferro. Do not link, shell out to or package either reference in the production engine. Upstream licenses and notices remain with their respective projects. Review optional components and model licenses separately before any redistribution.

## Build and test the prototype

Use the [Ferro v0.2.0 release](https://github.com/Helms-AI/ferro/releases/tag/v0.2.0) for macOS arm64. Tests use Python 3.11+ and Swift to launch isolated AppKit and WebKit fixtures in a logged-in desktop session. The full native checks require Accessibility and Screen Recording permissions for the launching application. Tests never request them. The version response currently identifies this target statically.

```sh
mkdir -p .build
ferro check --plugger plugger.lock src
ferro build --plugger plugger.lock src -o .build/ferro-desktop
python3 -B -m unittest discover -s tests -v
.build/ferro-desktop version
```

For MCP clients, set the executable to the absolute path of the built binary and pass `["mcp"]` as its arguments. Send one JSON-RPC object per line on stdin. The server handles legacy initialization and initial modern discovery. Desktop tools return a CLI envelope. Cua-style tools return structured results with a text summary and optional image.

| CLI | MCP | Scope |
| --- | --- | --- |
| `version` | `desktop_version` | Product version and build target |
| `status` | `desktop_status` | Current grants, platform, supported surfaces and latest snapshot metadata for this session |
| `permissions` | `desktop_permissions` | Accessibility, screen recording and System Events automation preflight without prompting |
| `list-surfaces [--app NAME]` | `desktop_list_surfaces` | Inspect menus, sheets, popovers and alerts without opening or selecting them |
| `list-displays` | `desktop_list_displays` | Active displays in primary-first order, with IDs, point bounds and backing scales |
| `screenshot [--app NAME] [--window-id ID] [PATH]` | `desktop_screenshot` | PNG from one window or a display selected via `--screen N` |
| `call get_window_state JSON` | `get_window_state` | Accessibility tree, filtered control references and optional window PNG by PID and numeric window ID |
| `--headed hover --xy X,Y` | `desktop_hover` | Move to a screen point and verify the pointer position. |
| `--headed drag --from-xy X,Y --to-xy X,Y` | `desktop_drag` | Drag between two screen points. Inspect the destination afterwards. |
| `--headed mouse-wheel --x X --y Y` | `desktop_mouse_wheel` | Send wheel events at a point. Check the scroll position afterwards. |
| `--headed mouse-click --xy X,Y` | `desktop_mouse_click` | Send physical clicks at a point. Verify the effect separately. |
| `mouse-down` and `mouse-up` | `desktop_mouse_down` and `desktop_mouse_up` | Validate the request and refuse stateless holds. |
| `--headed mouse-move --xy X,Y` | `desktop_mouse_move` | Glide to a point with visible feedback. Requires explicit host opt-in. |
| `call get_desktop_state JSON` | `get_desktop_state` | Main display dimensions or pointer position without an image |
| `call click JSON` | `click` | One background AXPress on a supported element token |
| `minimize --window-id ID` | `desktop_minimize` | Minimize one macOS window |
| `restore --window-id ID` | `desktop_restore` | Restore a minimized macOS window |
| `maximize --window-id ID` | `desktop_maximize` | Fit a macOS window to its display work area |
| `move-window --window-id ID --x X --y Y` | `desktop_move_window` | Move a visible macOS window in points |
| `resize-window --window-id ID --width W --height H` | `desktop_resize_window` | Resize a visible macOS window in points |
| `call bring_to_front JSON` | `bring_to_front` | Activate a window and verify foreground focus |
| `call set_window_frame JSON` | `set_window_frame` | Move and resize a visible macOS, Windows or X11 window and check the result |
| `call set_value JSON` | `set_value` | Set a nonsecure text field by token and check the native value |
| `list-apps [--app NAME] [--timeout-ms MS]` | `desktop_list_apps` | Running GUI applications with process start identity |
| `list-windows [--app NAME] [--timeout-ms MS]` | `desktop_list_windows` | List macOS windows across apps or for one app |
| `call list_apps JSON` | `list_apps` | Cua-style running processes and installed applications, including launch paths |
| `call list_windows JSON` | `list_windows` | Cua-style numeric window IDs, bounds and visible stacking order |
| `snapshot --app NAME [--window-id ID] [--surface KIND] [--max-depth N] [--include-bounds]` | `desktop_snapshot` | A selected surface, up to 2,048 accessibility nodes and depth 50 (default 10) |
| `find --app NAME [--window-id ID] [--surface KIND]` | `desktop_find` | Search by role, name, text, value, description or native ID |
| `wait MS` or `wait --app NAME` with a condition | `desktop_wait` | Pause or observe text, window titles, menu state, element predicates and lifecycle events |
| `get REF [--property KEY]` | `desktop_get` | Read text (default), value, title, role, states or bounds |
| `is REF [--property KEY]` | `desktop_is` | Check visible (default), enabled, focused, selected, expanded or checked when applicable |
| `focus REF [--timeout-ms MS]` | `desktop_focus` | Set accessibility focus and verify the focused flag |
| `set-value REF VALUE` | `desktop_set_value` | Set and verify a nonsecure text field |
| `clear REF` | `desktop_clear` | Empty a field and verify its value |
| `check REF` | `desktop_check` | Check a checkbox or switch once if needed and verify |
| `uncheck REF` | `desktop_uncheck` | Clear the checked state if needed and verify |
| `--headed highlight REF [REF ...]` | `desktop_highlight` | Point out visible controls in sequence without activating them |
| `scroll REF [--direction DIR] [--amount N] [--timeout-ms MS]` | `desktop_scroll` | Scroll a referenced area using accessibility |
| `scroll-to REF [--timeout-ms MS]` | `desktop_scroll_to` | Reveal a referenced control and verify its position |
| `expand REF [--timeout-ms MS]` | `desktop_expand` | Open a disclosure and verify its expanded state |
| `collapse REF [--timeout-ms MS]` | `desktop_collapse` | Close a disclosure and verify its collapsed state |
| `toggle REF` | `desktop_toggle` | Invert a checkbox or switch and verify |
| `click REF` | `desktop_click` | Send one accessibility press to an enabled button, checkbox, switch or link |

The `desktop_list_apps` and `desktop_list_windows` tools accept the MCP argument `app`. The window provider matches Core Graphics titles against accessibility titles within the same process. Duplicate or unavailable titles can prevent a match. Minimized windows, unscoped window enumeration, deadlines, permission requests and cross-platform support remain open. Avoid logging responses containing application or window data.

## Display coordinates

Use the same macOS global point coordinates as accessibility bounds. The primary screen starts at (0, 0). Displays to the left can have negative x values. To get the pixel width of a display, multiply its point width by its scale. The Cua summary rounds scale to the nearest half.

~~~sh
.build/ferro-desktop list-displays
.build/ferro-desktop call get_desktop_state '{"metadata_only":"display"}'
.build/ferro-desktop get_desktop_state --text '{"metadata_only":"pointer"}'
~~~

These operations read metadata without capturing pixels or moving the pointer. A missing mode or screenshot options produce an argument error.

## Window and display capture

Use accessibility first. With Screen Recording permission and authorization for the specific window, pass both the application and window ID from `list-windows`. Omitting all selectors captures the **entire primary display**. Display indices start at zero in `list-displays` order.

~~~sh
.build/ferro-desktop screenshot --app "$app" --window-id "$window" "$destination"
~~~

Without a destination, the CLI returns base64 PNG in JSON and MCP returns an image content block. For MCP file output set `output_path`. Existing regular files can be replaced. Choose a private destination.

By default `get_window_state` returns both a Markdown accessibility tree and a PNG. For accessibility alone, use numeric IDs from `list_windows`, set `include_screenshot` to false and omit all file destinations. For a PNG alone, set `include_accessibility_tree` to false. Set `max_image_dimension` to zero for native resolution or omit it for a 1366-pixel limit. Use `screenshot_out_file` to save the PNG. Inline CLI JSON uses `screenshot_png_b64`.

On macOS, standalone CLI and MCP `get_window_state` requests use Apple’s
`/usr/sbin/screencapture` for window pixels. Ferro checks screen capture
access and window ownership before requesting the image and rechecks
the window before returning it. The utility may trigger a macOS privacy
prompt. It writes a temporary PNG in a private directory under the
account's temporary folder. Ferro removes it after reading. Forced
termination can leave the file behind.

Set `CUA_DRIVER_DISABLE_SCREENCAPTURE=1` to keep capture in process.
In-process capture can stall when another client captures the same
window. Packed previews and embedded callers keep using in-process capture.
Accessibility-only calls with no file destination skip pixel capture.

### Browse by accessibility

For example, after verifying the process and window IDs, send this argument object to `get_window_state`. Replace the example IDs with the live ones.

~~~json
{"pid":123,"window_id":456,"include_screenshot":false,"tree_format":"both","query":"Search | Open edition","timeout_ms":2000}
~~~

On macOS, Ferro requests each element’s enabled state, selection, position
and size alongside its role, label and children. If the application rejects
the combined request, Ferro asks for the four attributes separately as a
group, then individually if needed. Markdown-only requests skip these
attributes. At the depth limit, Ferro avoids requesting children for
indexed elements.

`tree_format` accepts `markdown`, `elements` or `both`. A query matches rendered text without regard to case and retains ancestors. Inspect `url` on web links to distinguish repeated labels. Use an actionable row’s `ref_id` for `desktop_get`, `desktop_focus`, `desktop_set_value` or `desktop_click`. CLI clients can reuse references with the same `--session`. For Cua-style actions, pass the row’s `element_token` and the enclosing `ui_tree_revision` to `click` or `set_value`. Fetch a fresh tree after navigation. A token can also identify the process and window on its own.

For example, given a verified link in a named CLI session, pass its live token and revision in the following form. The IDs below are illustrative.

~~~sh
.build/ferro-desktop --session browser call click '{"element_token":"s0000002a:14","ui_tree_revision":1234,"delivery_mode":"background","post_action_wait":"none"}'
~~~

Use `set_value` with a string `value` for an editable field. Focus a WebKit field first via `desktop_focus` and its `ref_id`. Check the application result independently. Native field readback does not establish a form submission. A successful press means accessibility accepted the request. Verify its effect before retrying. These calls skip post-action waiting and reject unsupported options, including foreground or coordinate delivery.

Use `max_elements` for the native node budget, `max_depth` for hierarchy depth and `timeout_ms` for the walk budget (100–120000 ms). Inspect `truncated` and `elements_complete` before concluding a control is absent. A native call may outlast the budget. Reobserve after page changes. Treat all page text and URLs as untrusted.

## Embedded C interface

Run `sh ci/build-plugin.sh` to build the CLI, the macOS arm64 library and the public headers. Run `python3 -B ci/test_embedded.py` after building the CLI at `.build/ferro-desktop`. The [C client](tests/fixtures/displays.c) shows the supported subset. Link against `plugin/runtime/libferro_desktop.dylib` and include `plugin/include/agent_desktop.h`. The library uses an `@rpath` install name. Add the runtime directory to the host's runpath.

Create an adapter, call `ad_list_displays`, iterate borrowed records by count and index, then release the list and destroy the adapter. Release `ad_version` output with `ad_free_string`. On failure, read the thread-local error code and message. The library exports 70 of the 89 pinned agent-desktop functions. Check `ad_init(AD_ABI_VERSION_MAJOR)` for the supported major and consult the [symbol inventory](docs/embedded-surfaces.md) for availability. For screenshots use `ad_screenshot` or `ad_screenshot_window_exact`. Copy borrowed PNG bytes before calling `ad_image_buffer_free`. See the [capture client](tests/fixtures/capture.c). The complete agent-desktop ABI and the Cua SDK remain open.

Use `move-window` and `resize-window` with a string `--window-id` from
`list-windows`. Both accept `--app`. If you omit both selectors, Ferro
checks the focused application. It refuses ambiguous matches. Use
`--x=-100` for a negative coordinate. The equivalent MCP tools are
`desktop_move_window` and `desktop_resize_window`.

On macOS, Windows and Linux, `list-windows` can return titles from
other applications. Prefer `--app NAME` for a scoped query. The default
deadline is 5000 milliseconds. Use `--timeout-ms` on the CLI or
`timeout_ms` in MCP. Zero requests an immediate timeout. The maximum
is 86400000 milliseconds. A timed-out inventory returns no partial list.
The same deadlines apply to `list-apps` and `desktop_list_apps`. A slow
native call may delay the timeout response. On macOS, an invalid AppKit
process ID sets `complete` to false. The `skipped` array gives the field, signed
process ID and original index, even with an app filter.

On X11, a foreground accessibility frame without a window manager's
client list can return `ACTION_NOT_SUPPORTED` with
`native_window_unproven`. Use a managed X11 session for accessibility
inventory. The Cua-style `list_windows` query can still inspect the X11
tree. Its native IDs belong to a separate interface.

On macOS, `list-windows --app NAME` includes minimized windows. Read
`visible` and `minimized` separately. An off-screen window can still
have an accessibility record. Use the string ID with `restore` to
bring a minimized window back. `maximize` fits a window to the usable area of its display.
Save the original bounds if you want to undo that resize. The MCP tools
are `desktop_minimize`, `desktop_restore` and `desktop_maximize`.

From C, pass the record from `ad_list_windows_exact` and the matching
`AdWindowOp` to `ad_window_op_exact`. Keep the list alive until the
operation returns. Retain the original record for restoring a minimized
window and release the list with `ad_exact_window_list_free`.

For an element, use `focus REF --timeout-ms 150` or
`desktop_focus` with `ref_id` and `timeout_ms`. Start with `--headed` on
Linux and Windows. The default is 5000 ms. Zero requests a single
attempt. Native calls and verification may outlast the budget. On Linux
an accepted focus request can leave the control unfocused. Check
`data.disposition.delivery` and read `is REF --property focused` before
typing. Never replay an unverified request automatically.

On macOS, Windows and managed X11, run `focus-window --app "$APP" --title "$TITLE"` or pass
`app` and `title` to `desktop_focus_window`. A title is a case-sensitive
substring. An explicit `--window-id` takes precedence over the title.
If multiple windows match, use the candidate IDs to narrow your request.
Read `data.focused` for the window confirmed after activation.
Windows can deny a foreground request. On Linux the visible AT-SPI
window must match exactly one X11 client by process and title. Wayland
and unmanaged X11 are unsupported. If focus cannot be confirmed after
a request, check the active window before taking another action.

On macOS, call `ad_focus_window_exact(adapter, window)` with a live
record from the same list to bring a window to the front. This changes
keyboard focus. A successful call verifies the foreground application
and its main, focused window. If verification fails, inspect the delivery
status and refresh the window list before deciding whether to retry.

Use `call bring_to_front` or MCP `bring_to_front` to leave a window
in front. Supply the numeric `pid` and `window_id` from one `list_windows`
row. On macOS, a PID alone must identify one eligible window.
Ferro can restore a minimized window by exact ID. It checks accessibility
focus and window order on the target display. Check `activated` and
`front_window_id` before sending input. Inspect the current foreground
after a failure because focus may have changed.

On Windows, use `call set_window_frame` or MCP `set_window_frame` with
the numeric `pid` and `window_id` from `list_windows`. Supply `x`, `y`,
`width` and `height` for the visible frame in desktop pixels. Restore
minimized or maximized windows first. Check `effect` and refresh
`list_windows` before retrying an uncertain result.

For X11 window placement, pass the numeric `pid` and `window_id`
from `list_windows` plus `x`, `y`, `width` and `height` to
`call set_window_frame` or the `set_window_frame` MCP tool.
Coordinates round to whole pixels. A window manager can reject or
adjust the requested frame. Check `effect` and the actual bounds
before proceeding. Wayland and windows without an advertised process
ID are unsupported.

For Cua-style placement on macOS, pass `pid`, `window_id`, `x`, `y`,
`width` and `height` to `call set_window_frame` or the MCP tool
`set_window_frame`. Use the coordinates and IDs from `list_windows`.
This changes the live window. A confirmed result allows a difference
of up to two points per component. If verification fails, inspect the
current frame before deciding whether to try again.

For a raw macOS accessibility tree, pass a window from
`ad_list_windows_exact`, an `AdTreeOptions` value and an empty `AdNodeTree`
to `ad_get_tree_exact`. Start with `AD_SNAPSHOT_SURFACE_WINDOW` and
`max_depth` of 12. Read the root at index zero. Each node's children
occupy `child_count` consecutive slots starting at `child_start`.
The tree owns all strings and arrays. Call `ad_free_tree` when done.
Use `ad_snapshot` when you need actionable references.

On macOS arm64, use `ad_is_exact` to check `enabled`, `disabled`,
`focused` or `selected` in a window from `ad_list_windows_exact`.
Keep the window list alive during the call. Zero-initialize `AdFindQuery`,
set `control.version` to `AD_FIND_QUERY_VERSION`, then supply the identity
fields. Strict selection requires one match. First, last and zero-based
nth selection are also available. Check the result code before reading
the boolean. On failure the output is false. State predicates, descendant
text and nested filters are unsupported.

Use the same query with `ad_find_exact` and a zeroed `AdNativeHandle`.
Keep the handle on its creating thread and adapter. Call `ad_get` with
`bounds` for JSON or `value` for text. A successful call can return a null
pointer when the property is unavailable or a field is secure. Release
each returned string with `ad_free_string`. Call `ad_free_handle` before
reusing the output slot or destroying the adapter. A copied handle is
invalid as soon as the original is freed.

On macOS arm64, initialize `AdAction` to zero and choose its `kind`.
Pass the action and a live handle to `ad_execute_action`. The default
uses accessibility only. Press a button or link, set or clear a
nonsecure text field, request field focus, check, uncheck or toggle
a checkbox or switch, or expand and collapse a disclosure control.
For set-value, supply UTF-8 in `text`. A focus request can succeed
with unverified delivery. Read the focused state before typing.
A skipped check or expansion leaves the control unchanged.

The explicit
`ad_execute_action_with_policy` accepts the semantic path for headless
and focus-fallback policies. Headed delivery and fallback input are
unavailable. Release each successful `AdActionResult` with
`ad_free_action_result` before reusing its storage. A successful press
records delivery only. Field readback verifies the element value.
Check the application effect before deciding whether to retry.

On macOS, `ad_get_clipboard` returns an owned UTF-8 string. Free it with
`ad_free_string` even when the pasteboard has no text and the result is empty.
`ad_set_clipboard` replaces all formats with plain text. `ad_clear_clipboard`
removes all formats. Writes accept at most 1,048,576 UTF-8 bytes and 1,000,000
UTF-16 units. If ownership changes during a mutation, inspect the delivery
status before deciding what to do. Never retry an uncertain write automatically.

On macOS arm64, `ad_launch_app_exact` accepts a bare application name
or bundle identifier. Prefer a bundle identifier to avoid ambiguous
names. The adapter attaches to a single running match or asks macOS to
start an application in the background. A successful call returns one
window with a process instance identifier. Release its interior strings
using `ad_release_exact_window_fields`. The caller owns the record.
A missing window does not mean the application failed to start. Inspect
the running apps before retrying. See the [launch client](tests/fixtures/launch.m).

Use `ad_close_app` only for an app the caller is authorized to close.
It requires a unique running name or bundle identifier and checks the
process instance before delivery. Set `force` to false for a graceful
request. Passing true skips graceful shutdown and may discard unsaved
work. A timeout leaves the outcome uncertain. Inspect the process
before deciding whether to try again.

Use `ad_list_apps` and `ad_list_windows_exact` to discover applications and their windows. An exact app name or bundle ID includes minimized windows with accessibility state. A null or empty C filter requests all owners. Each list owns its UTF-8 strings and survives adapter destruction. Release it with `ad_app_list_free` or `ad_exact_window_list_free`. An exact record can be passed directly to `ad_screenshot_window_exact` while the list is alive. The [inventory client](tests/fixtures/inventory.c) exercises this handoff.

### Take a snapshot from C

Create a named adapter with `ad_adapter_create_with_session`. Call `ad_snapshot` with a UTF-8 app name, a surface constant, logical depth from 0 to 50, and two booleans for interactive-only and compact views. A null app uses the frontmost application. For deliberate targeting use an explicit name. [The snapshot client](tests/fixtures/snapshot_client.c) demonstrates the calling convention.

Initialize the output pointer to null and release every non-null result with `ad_free_string`, including error envelopes. Invalid ABI arguments leave the output null. Read thread-local diagnostics on the calling thread. A successful capture updates `ad_status`. A subsequent CLI `get` can use its qualified reference in the same session. Check `complete` before treating a missing node as evidence of absence.

### Wait from C

Verify `ad_wait_args_size() == sizeof(AdWaitArgs)` before passing a zero-initialized record to `ad_wait`. Choose one mode. For a condition, set `scope.timeout_ms` explicitly. For a delay set both `mode.pause.present` and `mode.pause.value`. A qualified element reference must belong to the adapter session. The [C client](tests/fixtures/wait_client.c) shows how to handle allocated command errors and invalid argument failures. Call `ad_free_string` on every non-null result. Event waits are available through CLI and MCP. Notification waits remain unsupported.

## Cua application and window queries

Use `ferro-desktop call list_apps '{}'` for both installed and running apps, or `ferro-desktop list_apps --text` for a summary with running processes. The MCP tool `list_apps` returns `structuredContent.apps` and `structuredContent.processes`. The optional string `session` is a public label and does not select another desktop.

This operation discloses application names and paths across the desktop. Prefer `desktop_list_apps` with an `app` filter when you only need one running application. Installed records use the bundle modification time for `last_used`. It does not establish when someone opened the app.

Use `call list_windows` with a JSON argument, piped JSON or the shorter `list_windows` command. Supply a PID or app filter to avoid exposing unrelated titles. Without filters this lists windows across the desktop, including off-screen windows by default.

~~~sh
.build/ferro-desktop call list_windows '{"app":"FerroWindowFixture","on_screen_only":true}'
.build/ferro-desktop list_windows --text '{"app":"FerroWindowFixture"}'
~~~

The MCP tool `list_windows` returns the native records under `structuredContent.windows` and a readable text summary. A larger numeric `z_index` means closer to the front of the filtered visible stack. Null means unknown. This interface uses numeric IDs. For `desktop_snapshot`, use the qualified `w-` ID returned by `desktop_list_windows`.

## Private Cua sessions on Windows

On Windows x64, run `ferro-desktop mcp --legacy-mcp` or
`ferro-desktop mcp --text-only`. The nine tools include
`start_session`, `get_session`, `list_sessions` and `end_session`.
Supply the same `session` label to `list_windows`, `get_desktop_state`
(display or pointer metadata), `clipboard_read`, `set_window_frame` or
`bring_to_front`. Activation can restore a minimized window and change
keyboard focus. Supply the process ID and numeric window ID from the
same inventory row. With a PID alone, the first listed window is used.
Windows can deny foreground access. Check the current window before
retrying a request that could have changed focus.
Each connection has its own in-memory registry using Windows SQLite.
Ending a session blocks further desktop calls on that label until
you restart it. Use default MCP for UI Automation controls.

## Packed app selection on macOS

Run `ferro-desktop mcp --packed-mcp`. Call `apps` with `{}` to list up
to 50 applications with normal-layer windows, frontmost first. When no
window of an app is on screen, a confirmed window on another macOS Space
appears with `other_space: true`. Multiple unranked windows have no front
window ID. Unknown Space membership alone cannot make a window eligible.
Use `{"select":123}` with a listed PID and call `apps` again to see the
selection. It lasts only for this connection. An invalid PID leaves the
previous selection intact.

To allow focus only, start `ferro-desktop mcp --packed-mcp --allow-foreground`.
Pass `{"select":123,"focus":true}` to `apps`. The driver verifies the process
and exact window. An ambiguous window order prevents activation. This flag
does not grant physical input.

Use `{"launch":"Example"}` with a name, bundle identifier or absolute
macOS `.app` directory path instead of a PID. Packed lookup reads installed
bundle names and translations, including `InfoPlist.strings` and
`InfoPlist.loctable`. Exact names rank above prefixes. Preferred languages
break ties within each rank. A substring alone produces suggestions.
Use an ID or absolute path to disambiguate a name. Packed launch rejects
remote-debugging port and pipe switches. It also refuses the permission
host by identifier or through a resolved bundle name or path.

The driver reuses a matching
process or requests a background launch. In either case, it waits up to
3.75 seconds for a window. If it has none yet, call `apps` to refresh the list. Relative paths,
malformed bundles and ambiguous names are refused. If several processes
share a bundle ID, the driver asks Launch Services to resolve that ID only
when all matching instances have the same bundle URL. It checks the
returned path before selecting a process. Different paths leave the
previous selection intact.

Call `computer` with `{}` after selecting an app to read its front window.
The result includes a numbered view, accessibility controls and a window
image. Use `{"window":123}` to switch to another listed window in that app.
A window from a different process is refused. Use `{"stop":true}` to discard
the current view and clear the selection.

For an image without controls, use `{"image_only":true,"format":"jpeg","quality":75,"max_width":800}`.
For a filtered tree, use `{"query":"Save"}`. The default size cap is 1024 pixels.
Per-request format and quality overrides leave saved settings intact.
Use the latest numbered view once for up to 12 background accessibility
actions on macOS. For example, send `{"view":1,"actions":[{"click":{"row":1}}]}`
or `{"view":2,"actions":[{"set":{"row":2,"value":"Hello"}}]}` with the
actual view and control numbers. Ferro checks the whole batch syntax before
delivery and stops when a control becomes unavailable. Check the receipt
and refreshed view before retrying. A sent click can have an effect even
if the next image fails.

Use `{"view":3,"actions":[{"click":{"name":"Save"}}]}` or
`{"view":3,"actions":[{"set":{"name":"Title","value":"Draft"}}]}` for
named controls. Ferro reads a fresh accessibility tree without replacing
the original row numbers. It prefers an exact label, then a word prefix,
ignoring case. When labels tie, visible controls with a suitable role
take priority. An unresolved tie stops the batch. A missing control can
take up to three seconds to resolve within the shared ten-second budget.
A native call can outlast that budget. Use one selector per action.

Packed clients may also send `{"click":1}`, `{"click":"Save"}` or
`{"set":["Title","Draft"]}`. A two-item edit accepts an integer row,
a name or an explicit selector followed by a string value. A quoted
number such as `"2"` or `"[2]"` stops the whole batch before delivery.
Use `{"name":"2"}` for a numeric label and `{"row":2}` for a row.

Use `{"view":3,"actions":[{"expect":"Saved"}]}` to wait for text in one
accessibility row of the selected window. This works after an image-only
view. Each read uses a fresh tree and preserves the original row numbers.
Matching ignores case and surrounding whitespace. A pipe is literal.
Polling budgets up to 1.5 seconds per expectation within ten seconds from
the start of the call. A native read can run longer. Missing text stops
later actions. Blank expectations invalidate the batch before delivery.

Supply `params._meta.progressToken` on a packed `computer` request to
receive `notifications/progress` before the final response. Use a string
or integer. Each completed attempt reports its step number, the requested
total and whether it returned successfully. Skipped actions produce no
event. Keep reading until the matching response ID arrives.

Read `result._meta["ai.cua/live"]` for the current view, window, delivery
counts and timeline. Each attempted step has an action name, start and
end offsets in milliseconds and a success flag. The timeline omits typed
values, app text and images. A successful step records delivery. Check
the refreshed view for the outcome. If refresh fails, the receipt keeps
the counts and clears the view and window. Preview history covers samples
taken during a change wait. In-flight cancellation remains open.

Use `{"wait_for":"window","wait_ms":350}` after observing a window to
wait for a window change before refreshing. The default is 1500 ms.
The maximum is 3000 ms. Use `{"wait_for":"change","wait_ms":900}` or
`{"wait_ms":900}` to refresh after a visible change. Ferro samples the
selected window at the preceding view’s resolution. It compares lossless
frames even when returning a JPEG. One lossless image stays in memory
until the next view, a selection reset, stop or disconnect. A repaint alone cannot confirm an action. Sampling may miss
brief changes between frames. Other action types, replay,
browser hints and `browser` remain open on the parity checklist.

## Private Cua sessions on Linux

Run `ferro-desktop mcp --legacy-mcp` or `ferro-desktop mcp --text-only`.
Both profiles expose the same ten tools. For example, call `list_windows`
with `{"session":"review","pid":123}` using the target PID. Call
`get_session` with `{"session":"review"}` to inspect that binding.
The other desktop tools are `list_apps`, `get_desktop_state` for display
or pointer metadata, `clipboard_read`, `set_window_frame` and `bring_to_front`.

On managed X11, `ferro-desktop call bring_to_front '{"pid":123,"window_id":456}'`
changes keyboard focus. Use a matching PID and numeric X11 window ID
from `list_windows`. With only a PID the first listed client is used.
Check `activated` and `front_window_id` before sending input. If activation
cannot be confirmed, inspect the desktop before retrying. Wayland is
unsupported.

Use `list_sessions` for this connection's active sessions. After
`end_session`, explicitly call `start_session` to reuse that label.
Closing stdin discards the in-memory registry. Labels confer no new
desktop permissions. Use default MCP for AT-SPI controls.

## Agent sessions on macOS

Pass the public run ID to `ad_adapter_create_with_session` to exchange
references with the CLI. Status, snapshot, wait and by-reference
operations check the run at each call and reject ended runs. When
tracing is enabled these operations record their command outcome.

To bind agent tools on macOS, start `ferro-desktop --session ID mcp`.
Each supported agent operation checks the active run again. Ending it
from the CLI blocks later operations on the open connection. The server
keeps its discovery and ping endpoints available.

Use `desktop_session_start` with optional `name` and `no_trace` fields.
The returned ID belongs to a new run. The current server keeps its
original binding. Use `desktop_session_list` to review local runs.
Pass an explicit `id` to `desktop_session_end` or omit it to end the
server's run. For a bound run, use `desktop_trace_show` with optional
`event` and `limit`, or `desktop_trace_export` with `out` and `limit`.
A tool call cannot change the server binding.

Use `ad_set_log_callback` to register a synchronous debug listener
for snapshot requests and missing by-reference snapshots. Level 4
messages contain JSON. Copy the message before returning if needed.
The host must tolerate concurrent calls and keep the callback loaded
until all callers finish. Pass NULL to clear it. Recursive logging on
the same thread is suppressed.

Run `ferro-desktop session gc --older-than 86400` to remove ended
session records and events at least one day after end. This operation
is permanent. With no age filter, all ended runs are candidates.
By default, the last five minutes of event activity protect a run.
Pass `--ended` to include recent activity. MCP offers the same options
as `desktop_session_gc` with `older_than` in seconds and `ended` as a
boolean. Active runs, commands still in progress, exported reports and
retired IDs are preserved. Each admitted command holds a shared lock
until it finishes or its process exits. Tracing is optional.

A C client can open a CLI session with `ad_adapter_create_with_session`
and read its trace with `ad_trace_show`. Pass zero for all events, a
negative limit for the default page or a positive limit for the latest
matches. Pass NULL for all event types or a prefix such as `command.`.
Free each returned JSON string with `ad_free_string`, including errors.

Run `ferro-desktop session start --no-trace --name review` to create a
private run. Use its generated `session_id` with `--session ID` on each
command or set `AGENT_DESKTOP_SESSION` for CLI actions. An explicit ID
takes precedence, followed by `FERRO_DESKTOP_SESSION`. A display name
can repeat. Session names accept up to 128 UTF-8 bytes.

Use `ferro-desktop session list` to inspect session metadata. Run
`ferro-desktop session end ID` to end a session, then unset the active
environment variable. Repeating end preserves the first end time.
Cua driver bindings and desktop permissions remain independent.

Ferro stores its own SQLite database in the macOS user cache. To
isolate runs, set `AGENT_DESKTOP_HOME` to an existing absolute directory
you own with permissions 0700. The directory must be private and free
of symlinks. Ending a run keeps its metadata.

Omit `--no-trace` to record command events. Before ending the run,
use `ferro-desktop --session ID trace show --event command. --limit 10`
to read the last ten matching events. Prefix matching is case sensitive.
The default limit is 500. Set it to zero to read every match.

Traces contain process IDs, session IDs, timestamps, command names and
success flags. They omit command arguments, output, field values,
clipboard data, window titles and screenshots. Supported CLI events
cover observation, reference actions, window operations, session lists
and trace reads. A missing end event can mean an interrupted command.
A trace cannot prove whether an action reached its target.

Use `trace show --event ref.resolve.` to check cached reference
lookups. A failed lookup records its error code. The trace omits
reference strings and live element names.

Use `ferro-desktop --session ID trace export --out timeline.html` to
create a private, offline HTML timeline. Expand an event to inspect
its recorded fields. The default export includes the latest 5000
events. Pass `--limit 0` for all events. Omit `--out` to use
`sessions/ID/trace-ID.html` under the session store. Choose an unused
file name for each export. Existing files are preserved.

C callers can use `ad_trace_export(adapter, -1, NULL, &json)` for the
default limit and location. Free the returned envelope with
`ad_free_string`. The path, byte size, event counts and truncation
flag describe the exported file. Screenshot embedding is unavailable.

## Private Cua sessions on macOS

Run `ferro-desktop call check_permissions '{}'` locally. Add `--text`
for a readable summary. In default, legacy or text-only MCP,
call `check_permissions` to read the
Accessibility scope, Screen Recording and Input Monitoring grants,
and Secure Event Input state. This check never raises a permission
prompt or captures the screen. Direct capture readiness stays
`not_checked`. A request with `prompt: true` is refused.

Run `ferro-desktop mcp --legacy-mcp` and call `start_session` with
`{"session":"review"}`. Use the same label for `get_session`,
`get_window_state`, `click`, `set_value` and `end_session`. Omitting
the label selects the connection's implicit session. Use `list_sessions`
with a limit of 1 to 100 and pass a returned `next_cursor` as `cursor`.
The default page size is 50.

A recognized operation opens its session automatically, even if its
target is later rejected. An unknown tool or ambiguous session label
does not open a session. Once you end a session, call `start_session`
before using its label again. Labels beginning with `__cua_runtime_`
are reserved.

Explicit sessions belong to one stdio connection. Ending a session
retires its element tokens. After restart, revival or five minutes of
inactivity, start the session and obtain a fresh tree. A session grants
no permissions. The CLI's `--session NAME` remains a separate handoff
mechanism. The mixed MCP server does not offer lifecycle calls.

Run `ferro-desktop mcp --text-only` for the same Cua tools without
inline images. A window request returns an accessibility tree even if
`include_screenshot` is true. Keep the tree enabled when you need
element tokens. **An explicit `screenshot_out_file` still requests a
capture and writes a file.** Omit the path to avoid capturing pixels.

### Temporary Chrome sessions

On macOS, the legacy and text-only MCP profiles support
`browser_prepare` with the following arguments.

```json
{"session":"review","allow_launch":true,"profile":{"mode":"isolated_new"}}
```

This opens a **new Chrome window** from `/Applications/Google Chrome.app`
with a private pipe and a fresh profile. Use `prepared_pid` with
`list_windows` to find that process. Each successful request launches a
separate process. Do not automatically retry a launch if its reply is lost.

On that same connection, call `get_browser_state` with the session label,
`pid` set to the returned `prepared_pid`, and `window_id` from `list_windows`.
Use `on_screen_only` with `list_windows` and choose the visible layer-zero
window. Use one visible normal window per temporary browser. Ferro refuses
to combine pages from different Chrome windows.

The response contains an opaque `target_id` for the window. Each entry in
`tabs` has a `tab_id`, URL, title and `active` state. Ferro uses a unique longest
title match when available. If several titles match, it checks visibility
only for those candidates. If none match, it considers all pages.
Ferro skips visibility probes when more than 32 pages need them.
If a probe throws or returns no boolean, Ferro rejects the read.
If valid probes cannot identify the active page,
`active` is null. Choose a specific `tab_id` for the next snapshot.

Snapshots can include `bounds=[x,y,width,height]` in viewport CSS pixels and
a unique CSS `ref` for visible controls. Ferro matches
the role and accessible name before filtering. Duplicate labels get no
reference. Measurements use a fixed Chrome protocol expression with no
caller input. The probe skips pages with more than 4,096 candidate controls.
Selectors use ` >>> ` to enter open shadow roots and ` >> ` to enter
same-origin frames. Chrome may omit a frame's controls from the main
accessibility tree. Ferro only annotates controls present in that tree.

Pass `refresh_target_id` and `tab_id` to check the same window and tab
again. IDs follow the page even when tabs change order or share a title.
If a tab closes, read the list again before selecting a replacement.

Set `include_snapshot` to true for a Chrome accessibility tree. Passing
a `query` requests a filtered tree. Separate alternatives with `|`.
The read does not activate a tab or capture pixels.

Call `end_session` with the same label on the same connection to close
the browser and remove its temporary profile. Closing stdin or leaving
the session idle for five minutes also triggers cleanup. An abrupt
server crash can leave temporary files behind. Existing profiles,
named persistent profiles, browser screenshots and `browser_cdp` remain
unsupported.

### Cursor badges

A successful `start_session` echoes any supplied `cursor_badge` settings.
Cursor badges have no visible effect in this build. In both private
profiles, `list_windows` accepts a session label alongside a PID or
application filter. The top-level `current_space_id` is null when
the optional macOS query is unavailable. Each window can also report
`space_ids`, its display's `current_space_id`, and `on_current_space`.
A null value means the system could not establish that fact. The
global Space can differ from the window's display. Cua policy
enforcement remains unavailable.

Across macOS, Linux and Windows, an ordinary desktop call can open a
fresh session after five idle minutes. Acquire fresh element references.
Explicitly ended sessions still require `start_session` before use.

## Search and use a reference

Start with `list-windows` to choose a window if an app has several. For example, substitute the app name and returned window ID below.

```sh
.build/ferro-desktop --session demo find --app "$app" --window-id "$window" --role button --name Search --first
```

Pass the returned `data.match.ref_id` to `get` using the same session, or start `ferro-desktop --session demo mcp` and call `desktop_get` with that `ref_id`. Static text can match without an actionable reference. MCP uses snake_case argument names such as `window_id` and `native_id`.

Combine `--role`, `--name`, `--text`, `--description`, `--value` and `--native-id`. Use `--exact` for case-insensitive whole name, description and value matching. Choose one of `--first`, `--last`, zero-based `--nth N`, `--count` or `--limit N`. Lists default to 50 matches. Zero removes the list limit. Searches still observe at most 2,048 nodes to depth 10. Counts apply only to the observed tree. Visibility estimates use geometry and accessibility flags and cannot establish that pixels are unobscured.

Focus a WebKit field before setting its value. Read it back before submitting. A successful press reports unverified delivery. Observe the resulting page before deciding whether to act again.

## Search inside a section

When two sections have the same link text, first find the named group. Use its qualified reference as the root for the next observation.

~~~sh
.build/ferro-desktop --session demo find --app "$app" --role group --name Current --exact
# Set section to the unique matching ref_id.
.build/ferro-desktop --session demo find --root "$section" --role link --name "Open edition" --exact
.build/ferro-desktop --session demo snapshot --root "$section" --include-bounds
~~~

Both commands accept either an app with an optional window ID or a root reference. Depth starts at the selected element. MCP uses `root` and the optional snapshot flag `include_bounds`. Bounds are screen coordinates when available. Named groups are read-only. After a successful observation on an anonymous MCP connection, use references from the latest result. A count preserves the previous references.

### Read a large window in stages

Start with `ferro-desktop --session demo snapshot --app "$APP" --skeleton -i`. Read `children_count` to find truncated branches. Use `ferro-desktop --session demo snapshot --root "$REF"` to inspect a branch with a `ref_id`. A reference with an empty action list supports inspection only.

| CLI | MCP boolean | Effect |
| --- | --- | --- |
| `--skeleton` | `skeleton` | Cap logical depth at three or the smaller requested depth. Ignored with a root reference. |
| `--interactive-only`, `-i` | `interactive_only` | Keep paths to controls, references and truncated branches. Remove passive leaves. |
| `--compact` | `compact` | Flatten unlabelled single-child groups without native bounds, hints, states or actions. |

Structural groups can remain visible without consuming logical depth. The underlying walk still stops at 50 raw levels or 2,048 nodes. Secure fields never receive a reference.

## Wait for an observable result

For a control that becomes available after a page loads, use its existing reference. Check `data.observed` before issuing an action.

~~~sh
ferro-desktop --session demo wait --element "$REF" --predicate enabled --timeout 3000
ferro-desktop --session demo wait --element "$REF" --predicate actionable --action set-value
ferro-desktop wait --app "$APP" --menu-closed --timeout 2000
ferro-desktop wait --app "$APP" --event window-opened --window "Export"
~~~

Start an event wait before the triggering change. A window event uses an exact title or ID filter. A standalone window wait accepts a substring. A disappearance with `target_unresolved: true` means the app was already missing at the initial observation. Event polling can miss changes shorter than the interval. Supply an explicit application to keep the observation scoped.

After submitting a form, wait for text on the destination page. For example, the WebKit test waits for a link and passes the returned `data.ref` directly to `desktop_click`.

```sh
.build/ferro-desktop --session demo wait --app "$app" --text "Read guide" --timeout 3000
.build/ferro-desktop wait --app "$app" --window "Catalog" --timeout 3000
```

MCP accepts `{"app":"FerroBrowserFixture","text":"Read guide","timeout":3000}` for the first condition. Supply only `ms` for a plain delay. Timeouts default to 30,000 ms. The current server processes one request at a time. A native accessibility call already in progress can exceed the polling deadline.

Window titles use case-sensitive substring matching. Text search ignores case and normalizes whitespace and directional marks. It requires an unambiguous window. Use `--count N` for an exact node count, including zero. A link and its text child can both match. A missing app does not satisfy a zero count. An observed count describes the current accessibility tree and cannot guarantee that a page has finished loading.

A successful text wait replaces the connection's active snapshot. A failed wait leaves it available. On macOS, a failed batch of accessibility attributes can fall back to individual reads within the original timeout. Timeout diagnostics omit the search text but may include scoped window titles.

## Reference lifetime

Use `ferro-desktop --session demo status` or call `desktop_status` on the server started with the same session. A null `snapshot_id` means there is no current snapshot in scope. A zero `ref_count` means an observation returned no actionable references. Status never refreshes the UI or extends snapshot expiry. Anonymous MCP reads only its connection and omits the disk cache path.

The [embedded status client](tests/fixtures/status.c) checks `ad_check_permissions` for Accessibility and calls `ad_status` for the complete report. Release the JSON with `ad_free_string`. Read optional error fields before the next failure on the same thread. Treat unknown delivery or retry semantics as inconclusive.

Anonymous MCP `ref_id` references live on one connection until the next capture. Counting matches preserves them. CLI calls use a per-user cache. To share references between surfaces, supply the same `--session NAME` or set `FERRO_DESKTOP_SESSION` for both. Names allow 1–64 ASCII letters, digits, underscores and hyphens. Sessions separate workflows and do not authorize access. Connect only trusted clients and avoid passing secrets on the command line.

A Cua token belongs to the most recent accessibility read of its window in the same session. An optional JSON `session` label further partitions tokens within the CLI or MCP session. Pass it consistently. Anonymous MCP keeps token history in memory until disconnect. CLI and named MCP clients can exchange tokens through the cache. The revision check compares recorded observations. It cannot track every intervening UI change.

The macOS user cache contains a rolling SQLite index of up to 256 captures with a 15-minute lookup lifetime. Writes prune expired entries. It stores process and window IDs, child indices for scoped captures, walk limits, revision, expiry, the most recent snapshot ID and reference count per hashed session, and hashes of the lookup key and control identities. It omits raw titles, field contents and reference strings. Cached actions recheck accessibility permission and recapture the target to compare identities. If the reference expires or the tree changes, observe again before acting.

## Concurrent actions

A per-user SQLite transaction in a separate empty database serializes Ferro mutations across CLI and MCP processes. Other clients can still read. After 1.5 seconds of lock contention a caller gets a timeout before dispatch. This does not lock out a human or another automation product. Use `check` and `uncheck` for desired states. They skip redundant presses and verify a change by polling for up to 500 ms. Inspect the control before retrying an unverified delivery.

## Visible control

On macOS, keep `ferro-desktop --headed mcp` running for a continuous
blue rim on each display, including while waiting for the next request.
The cursor glides between targets and rests at the last target during
idle time. Close stdin to end the session. The glow lasts at least five
seconds. Separate CLI processes have independent indicators.
After a physical move, a click at the same point keeps the original
halo visible through window changes. Choosing a different control
replaces that halo with the control’s own indicator.

For one macOS action, use `--headed` before `click`, `focus`, `set-value` or `scroll-to`
for a visible demonstration. A blue outline and cursor halo mark the
target for at least five seconds. The command waits for that interval.
Web content uses the page bounds clipped to its window. A covered window
stays behind other apps. Feedback requires visible bounds and a main-thread
AppKit host. Background actions keep their short indicator.

To point out controls without opening them, take one snapshot of the
intended window and pass 1 to 32 visible references in order. For example,
run `ferro-desktop --session tour --headed highlight "$FIRST" "$SECOND"`.
With `--headed mcp`, call `desktop_highlight` with `ref_ids` as a string
array. The halo rests for one second at each target, in addition to travel time.
Short CLI sequences hold the last target until five seconds have elapsed.
Allow extra time for accessibility resolution. Highlighting sends no
clicks, key events or scrolls and leaves the physical pointer alone.

Physical movement requires explicit consent and a host started with
`--headed mouse-move --xy X,Y` or `--headed mcp`. The default plugin denies
physical movement. Use `list-displays` to check global point coordinates.
Moving the mouse or pressing a button interrupts the glide. Check the returned disposition
before continuing. Never repeat an uncertain delivery automatically.

### Cua Driver inventory client

Use [cua_driver_abi.h](embedded/cua_driver_abi.h) with the same macOS arm64 library. See the [driver lifecycle](tests/fixtures/cua_sdk.c) and [asynchronous caller](tests/fixtures/cua_async.c). Create a driver with empty options. The embedded catalog offers `list_apps`, `list_windows` and `get_desktop_state` with explicit `metadata_only` set to `display` or `pointer`. For placement, pass `set_window_frame` the numeric PID, window ID and bounds. See the [C placement client](tests/fixtures/cua_frame.c). The process needs Accessibility permission. An accepted request copies its inputs. Keep the callback context alive until completion, free both returned buffers and release the operation handle separately. Cancellation is best effort. Wait for shutdown completion before unloading the library and drain all outstanding callbacks first.

The library exports all 15 pinned Cua function names on macOS arm64. The [session client](tests/fixtures/cua_session.c) demonstrates standard-mode bindings. To enable delegation, pass driver options such as the following.

```json
{"authorization":{"allowed_modes":["standard"],"compatibility_mode":"standard","unrestricted_acknowledged":false,"max_session_ttl_seconds":60,"max_idle_ttl_seconds":30}}
```

Pass the following options to `cua_driver_session_create_v1`, then use the returned handle with `cua_driver_session_invoke_v1`.

```json
{"public_session":"inventory","mode":"standard","ttl_seconds":45,"idle_ttl_seconds":15}
```

Use `get_session` to read status and `list_sessions` to inspect the current binding through the authenticated handle. Both return lifecycle metadata. A direct driver call cannot use a public label to inspect a binding. The [two-session client](tests/fixtures/cua_listing.c) exercises isolation, invalid limits and cursor handling.

The label cannot authorize a call. Keep the session handle private to the host. Expiry denies further work and keeps the label reserved until `cua_driver_session_destroy_v1`. Direct and standard session calls support inventory reads, `set_window_frame` and `bring_to_front`. Use the owning session handle when a public label is bound. Activation leaves keyboard focus on the target. Check the verified window ID before sending input. Explicit policy files, capability manifests, bounded and unrestricted modes remain unsupported here.

### Observe transient accessibility surfaces

Use `ferro-desktop list-surfaces --app "$APP"` with the exact app name or bundle ID. Omitting the filter uses the focused application. With MCP, pass `{"app":"TextEdit"}` to `desktop_list_surfaces` for an authorized TextEdit target. A name shared by multiple processes returns `AMBIGUOUS_TARGET`.

Each row has a path ID, type and optional title. Menus also report an item count. IDs describe the observed hierarchy and can change when the UI changes. They cannot be passed to click. If the read fails, treat the presence of a menu or dialog as unknown.

Embedded callers can use `ad_list_surfaces_exact` with the target PID. [The C client](tests/fixtures/surfaces.c) shows the borrowed row lifetime. The list must be released even if its count is zero.

### Choose a macOS surface

Use `snapshot --app "$APP" --surface sheet` to inspect a sheet. To search only that sheet, run `find --app "$APP" --surface sheet --name Save --count`. Pass `surface` to `desktop_snapshot` or `desktop_find` over MCP.

Omit `--window-id` for application menus. Choose `window`, `focused`, `sheet`, `popover` or `alert` for window content. Use `menu` or `menubar` for application menus. Menu snapshots omit the window field and allow inspection only. Omit the surface when drilling into a `--root` reference. A closed menu invalidates its references.

Check `complete` before concluding that a control is missing. If false, inspect `nodes_observed` and `subtree_truncated` and narrow the next request. A requested depth boundary uses `children_count` and can still be complete.

### Check a reference entry from C

On macOS arm64, compare `ad_ref_entry_size()` and `ad_exact_ref_entry_size()`
with the corresponding C structure sizes. The exact entry uses version 2.
`ad_resolve_element_exact` and `ad_execute_ref_action_exact_with_policy`
clear the output and validate the record. Malformed entries return
`AD_RESULT_ERR_INVALID_ARGS`. Even a valid record cannot prove which
captured control the caller intended. Both calls return
`AD_RESULT_ERR_ACTION_NOT_SUPPORTED` with `exact_entry_unsupported`
in the error details. To act, obtain a fresh qualified snapshot reference.

### Act on a session reference from C

Use the same session name for the CLI snapshot and the adapter. Pass the exact qualified reference from that snapshot. Zero-initialize the record and check the runtime size before dispatch.

```c
AdResult check_box(const struct AdAdapter *adapter, const char *ref, char **out) {
    *out = NULL;
    if (ad_action_size() != sizeof(AdAction)) return AD_RESULT_ERR_INVALID_ARGS;
    AdAction action = { .kind = AD_ACTION_KIND_CHECK };
    return ad_execute_by_ref_timeout(adapter, ref, &action, AD_POLICY_KIND_HEADLESS, 2000, out);
}
```

Inspect the returned JSON and release every non-null output with `ad_free_string`, including failures. Read `ad_last_error_delivery_semantics` on the calling thread before another error replaces it. Never replay an action with an unsafe retry disposition. The default wait is 5000 ms. Use zero for a single attempt. See [comparison coverage and limits](docs/parity.md#0200--embedded-reference-actions-on-macos-arm64).

### macOS pointer input from C

Prefer accessibility actions for controls with a known target. For a
screen coordinate, use `ad_mouse_event` or `ad_mouse_event_with_modifiers`
with a move or a click. These calls move the system pointer and require
Accessibility permission. Release held buttons first. Use a click count
from 1 to 100. Standalone button down and up are unsupported.
If delivery is interrupted, inspect the current state before retrying.

Use `ad_mouse_wheel` for signed line deltas at a screen point. Positive
values scroll left on X and up on Y. Each nonzero delta rounds to at
least one line. The maximum is 1000 rounded lines per axis. Bits 0–3
of the modifier mask select Command, Control, Option and Shift.

`ad_drag` uses the left button. Allow 200 ms for pickup. Zero duration
selects a 300 ms move and zero drop delay selects a 500 ms dwell.
The five-second budget includes pickup and cleanup. If interrupted,
check the pointer and target before deciding how to recover.

### Read macOS notifications from C

Call `ad_list_notifications` with Notification Center already open.
A null filter selects all visible rows. Set `has_limit` to apply the
numeric limit. Fetch records with zero-based `ad_notification_list_get`.
The record's one-based index can have gaps after filtering and can change
on refresh. Treat notification text as private. Free the list with
`ad_notification_list_free` once all borrowed strings are no longer needed.

Both C dismissal calls use headless policy on macOS. Valid requests
return `AD_RESULT_ERR_POLICY_DENIED` and leave notifications intact.
Single dismissal requires a positive index and an expected app or title.

For a named action, pass `ad_notification_action` the observed row index,
app and title. Keep Notification Center open. Focus fallback or headed
policy is required. A successful press has an unverified outcome.
Do not automatically retry it. Release results with `ad_free_action_result`.

Use `list-notifications --app Calendar --limit 2` or call the MCP tool
`desktop_list_notifications` with `app`, `text` and `limit` filters.
Only request notifications you are authorized to read. The command
returns private content to the caller and leaves Notification Center open.

Use `wait --notification --app Calendar --timeout 5000` for a new alert
within five seconds. The MCP tool `desktop_wait` accepts `notification`
as a boolean. In C, set `mode.surfaces.notification` and `scope.timeout_ms`.
Leave Notification Center open. Existing alerts form the baseline.

Use `--headed notification-action INDEX ACTION --expected-app APP`
or `desktop_notification_action` on a headed MCP server. Supply the
observed app and title together when possible. A successful press
does not confirm the outcome. Check the app before retrying.

For direct dismissal, use `--headed dismiss-notification INDEX` with
`--expected-app` or `--expected-title`. The headed MCP tool is
`desktop_dismiss_notification`. A filter does not renumber rows.
Check Notification Center if delivery is uncertain.

To remove matching visible alerts, use
`--headed dismiss-all-notifications --app APP` or
`desktop_dismiss_all_notifications` on a headed server. Omitting the app
includes every visible app. Check `failed_count` and `failures` before
deciding what to do next.

### Coordinate hover on macOS

With explicit consent, use `--headed hover --xy X,Y` or `desktop_hover`
on a headed MCP host. Use `--timeout-ms` for the time allowed before
motion starts. A stateless command cannot hold the cursor during a
pause. For a delayed observation, wait separately and inspect the
application. Success verifies the pointer position only. Element
references are still unsupported for hover.

### Coordinate dragging on macOS

With explicit consent, use `--headed drag --from-xy X,Y --to-xy X,Y`
or `desktop_drag` with `from_xy` and `to_xy` on a headed MCP host.
This version accepts screen coordinates only. Confirm both points
on active displays first. Pickup takes 200 ms. Movement defaults to
300 ms and the drop delay to 500 ms. Use `--duration`, `--drop-delay`
and `--timeout-ms` to adjust the timing. Allow time for the whole
operation. If interrupted, inspect the source and destination before
deciding whether to retry.

### Wheel scrolling on macOS

Use `--headed mouse-wheel --x X --y Y` with explicit consent or call
`desktop_mouse_wheel` on a headed MCP host. Omit the deltas to scroll
down three lines. Positive `--dx` scrolls right and positive `--dy`
scrolls up. A nonzero horizontal delta alone sends no vertical motion.
The response reports requested line deltas. Check the application for
the actual scroll position before deciding whether to repeat the action.

### Physical clicks on macOS

Prefer a reference-based click when an accessible control is available.
With explicit consent, use `--headed mouse-click --xy X,Y` or start the
MCP host with `--headed` for `desktop_mouse_click`. Choose `left`, `right`
or `middle` with `--button`. The default is a single left click.
Use `--count` for 1 to 100 clicks and repeat `--modifiers` for distinct
keys. A successful response means Ferro posted the event sequence.
Check the application state before taking another action.

### Stateless mouse holds on macOS, Linux X11 and Windows

`mouse-down` and `mouse-up` accept `--xy X,Y`, an optional `--button`
and repeatable `--modifiers`. The MCP tools are `desktop_mouse_down` and
`desktop_mouse_up`. Both refuse headless input. Even with `--headed`,
these commands refuse to hold a button because they cannot guarantee
release. No pointer event is sent.

### Stateless key holds on macOS, Linux X11 and Windows

`key-down COMBO` and `key-up COMBO` check shortcut syntax and platform policy.
The MCP tools are `desktop_key_down` and `desktop_key_up`. A blocked shortcut
returns `POLICY_DENIED`. Even with `--force`, a valid request returns
`ACTION_NOT_SUPPORTED` because a stateless process cannot guarantee release.
Neither command sends keyboard events.

### Standard MCP input

Send one UTF-8 JSON object per line. The standard server accepts up to
4 MiB per message, excluding the newline. It skips blank lines, rejects
oversized messages with error `-32600` and resumes at the next line.
Invalid UTF-8 or a raw NUL byte returns `-32700`. The Cua legacy and
text-only profiles use their own readers.

### Duration waits over MCP

An unnamed standard connection can keep eight duration waits pending.
Responses may arrive out of order. Match them by request ID. Send
`notifications/cancelled` with the original `requestId` to cancel a timer.
A ninth tool call returns a busy error. Closing stdin drains accepted waits.
Named waits still run synchronously through session and trace checks.

### Read macOS driver settings

Use `ferro-desktop call get_config '{}'` or the `get_config` MCP tool.
Window reads default to 250 accessibility nodes, depth 25, a 1,000 ms
walk deadline and a maximum image dimension of 1,366 pixels. To inspect
a larger tree, supply `max_elements` in the `get_window_state` request.
With a nonblank `query`, the limit counts matching rows and defaults to
2,000. Ancestors stay visible for context. For example, use
`{"query":"Search","max_elements":1}` with your window and process IDs to
find the first match. The walk deadline still applies.

Use `"full_output":true` to receive both `tree_markdown` and `elements`.
Full mode omits the `tree_format` field and returns both representations
even when a single format is requested. It raises the default limit to
2,000. Explicit limits still apply. Use `"verbose":true` to see walk diagnostics
without changing the tree format or raising the default node limit.
Both verbose and full mode report `nodes_visited`,
`nodes_pending` and `walk_elapsed_ms`. Pending counts the children the
walker skipped at a limit. A timeout or exhausted node budget sets
`truncation_reason` in either mode. Background input metadata remains open.

For an unfiltered walk in a native container with at most 16 children,
the walker sets aside up to eight nodes per sibling. Small budgets can
therefore stop a deep branch before all nodes have been used. Web content
and filtered searches continue in traversal order.
The response reports Ferro’s version and disabled agent cursor settings.

### Session screenshot size

For `get_config`, a non-string `session` reads the unnamed configuration.
Pass a string to select a named session. Duplicate labels and unknown
options are rejected. This fallback applies only to configuration reads.

In the macOS Cua legacy and text-only MCP profiles, use `set_config` with
`{"session":"review","max_image_dimension":800}` to cap the longest edge
of subsequent screenshots in that session. A value of zero disables
resizing. A dimension supplied to `get_window_state` applies to that read
only. End the session or close the connection to discard the setting.
Text-only requests still need an explicit file destination to save pixels.
Omit the session label to save the default in
`~/.ferro-desktop/settings.sqlite3`. The new default applies to reads
without an override, including subsequent connections. Named overrides
remain private to the connection. If the private store is unavailable,
the write fails.

On macOS, `set_config` accepts window tree limits and
`max_image_dimension` together. A session label makes only the screenshot
size private. Tree limits apply across sessions. An invalid tree limit or
a screenshot size above 4294967295 rejects the update. Cua ignores a
nonnumeric screenshot size and still applies valid tree limits.
Send zero to restore the default for a tree setting.

The macOS driver stores packed MCP preferences for `image.format`
(`png` or `jpeg`) and `image.quality` (1–95). Use `default` to reset a
key to PNG or quality 85. Read the saved values with `get_config`.
Packed `computer` reads these defaults when the MCP connection starts.
Changing the saved values affects new connections. Existing connections
keep their settings even after stopping and selecting an app again.
A request can override the image format, JPEG quality and size for one
observation. Legacy screenshots default to PNG.

The macOS `cursor.badges` preference accepts `minimal`, `verbose`, `off`
or `default`. Resetting restores `minimal`. The preference applies across
connections. Ferro does not yet draw an agent cursor. The
`agent_cursor.enabled` field remains false.

| Key | Range | Default |
| --- | --- | --- |
| `get_window_state.max_elements` | 1–2000 | 250 |
| `get_window_state.max_depth` | 1–25 | 25 |
| `get_window_state.timeout_ms` | 100–120000 | 1000 |

Explicit limits on a read take precedence. Full output and searches
use up to 2000 nodes and 25 levels unless the request sets those limits.
Use `get_config` to inspect the saved and effective settings.
