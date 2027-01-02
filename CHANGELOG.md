# Ferro Desktop releases

## [Unreleased]

## [0.220.1] - 2027-01-02

- Ferro Desktop builds and releases with `ferro-kit`, like every other Ferro product. One Mac builds the programs for macOS, Linux and Windows.
- A preview keeps its own settings and sessions, apart from the normal program.

## [0.220.0]

- Recheck one empty, unnamed top-level accessibility group on macOS
  when a snapshot has time remaining. This lets a newly launched WebKit
  window expose its controls on the first request.

## [0.219.0]

- Include clipped CSS bounds and unique selectors for supported controls
  in Chrome accessibility snapshots on macOS. Keep ambiguous labels unlinked.

## [0.218.0]

- Withhold Chrome snapshots when a candidate tab's visibility check
  throws or returns no boolean, including during final verification.

## [0.217.0]

- Limit visibility checks to Chrome tabs that can match the window
  title. Two matching pages can now be distinguished even when more
  than 32 tabs are open. Skip visibility checks when the title already
  identifies the active page.

## [0.216.0]

- Inspect multiple tabs in one isolated Chrome window through macOS
  `get_browser_state`. Preserve tab IDs across refreshes and return
  unknown activity when visibility and titles cannot distinguish pages.
  Discard snapshots if the tab list or active page changes during a read.

## [0.215.0]

- Read the single page of a temporary Chrome window through
  `get_browser_state` in macOS legacy and text-only MCP. Verify the
  session, native window and page before returning opaque IDs or an
  optional accessibility snapshot. Refuse ambiguous targets.

## [0.214.0]

- Launch a separate Chrome window with `browser_prepare` on macOS in
  legacy or text-only MCP. The caller must request a fresh profile and
  explicitly allow launch. Session end, idle expiry and stdin closure
  close the process and remove its temporary profile.

## [0.213.0]

- Bind internal macOS Chrome observations to the session, pipe, window,
  tab and document. Discard the read if the target changes and keep
  stale replies out of later snapshots. Public browser preparation and
  state tools remain open.

## [0.212.0]

- Add an internal macOS renderer for Chrome accessibility snapshots. It
  preserves distinct tooltips, keeps matching text with its description
  and omits ambiguous element bounds. Live tab binding and browser state
  commands remain open.

## [0.211.0]

- Keep macOS disclosure actions within a single positive timeout. If time
  runs out before delivery, no press is sent. If the app acknowledges a
  press too late to verify the result, Ferro reports it as unverified
  and does not repeat it.

## [0.210.0]

- On macOS, text waits now give each accessibility read the remaining
  wait time. A late batch or individual attribute response no longer
  starts another fallback read after the deadline.

## [0.209.0]

- Include visible untitled Windows app windows in Cua PID queries and
  resolve their exact handles. Exclude blank tool windows, owned windows,
  shell surfaces and minimized windows.

## [0.208.0]

- Preserve completed Windows and Linux text formatting runs when a later
  read times out. Return the native failure if the element disappears or
  its formatting becomes unavailable.

## [0.207.0]

- Read Windows UI Automation formatting through `get --property text-styles`
  and `desktop_get`. Use the end of the last run as the next CLI offset.
- Enforce the Windows `get` deadline during window lookup and range traversal.
  Reject stale references and omit unsupported formatting attributes.

## [0.206.0]

- Read Linux text formatting over AT-SPI with `get REF --property text-styles`
  or `desktop_get`. CLI offsets and limits count Unicode code points.
- Apply the Linux `get --timeout-ms` budget to snapshot restoration and
  formatting reads. Reject timeouts longer than 24 hours.

## [0.205.0]

- Read macOS text formatting through `get REF --property text-styles`
  and the first page through `desktop_get`. The CLI accepts `--offset`
  and `--limit` in UTF-16 units. Unknown attributes are omitted.
- Return at most 256 runs per page. Continue at the last reported end
  when the result is truncated.

## [0.204.0]

- Read a macOS link destination without navigation using `get REF --property url`
  or `desktop_get`. Report missing destinations as null and reject invalid
  attribute types and oversized values.
- Share the macOS `get` deadline across reference lookup and live reads.
  The CLI accepts `--timeout-ms` and defaults to five seconds.

## [0.203.0]

- Read macOS window element state and geometry together. Discard malformed
  groups and fall back to individual reads. Markdown-only trees skip the
  grouped request.
- Group the three identity reads used when saving and restoring macOS
  references. A changed identifier still invalidates the reference.

## [0.202.0]

- Recover from a transient macOS enabled-state read before `set-value` and
  `clear`. Check the window, field label and secure subrole again before
  retrying the read. Preserve single delivery and zero-timeout behavior.
- Give delayed WebKit values time to appear after an edit. Keep the same
  deadline and 25-read limit, with at most 50 ms between reads.

## [0.201.0]

- Accept Cua shorthand clicks and two-item edits in packed macOS MCP.
  Reject ambiguous quoted row numbers before sending any action.
- Read the role, subrole and label of a macOS focus target together.
  Recheck its window and enabled state within the existing focus deadline.
  Show the background focus indicator after verification so drawing
  cannot consume the input budget. Headed input keeps its preview.

## [0.200.0]

- Select macOS packed MCP controls by name for background clicks and
  value edits. Keep numbered targets available across lookups and
  reject ambiguous matches before sending input.
- Reserve time for a second macOS window capture if the first system
  helper stalls. Check permission and window identity before retrying.

## [0.199.0]

- Use the macOS capture utility for standalone MCP `get_window_state` images
  while other clients hold a capture. A private temporary PNG is removed
  after reading. Set `CUA_DRIVER_DISABLE_SCREENCAPTURE=1` before starting
  the server to opt out. Packed and embedded capture stay in process.

## [0.198.0]

- Keep the original image format and JPEG quality for each packed macOS
  MCP connection. New connections pick up changes to the saved defaults.

## [0.197.0]

- Use the macOS window capture utility for one-shot CLI `get_window_state`
  images when another client may hold a capture. This briefly creates a
  private PNG. Set `CUA_DRIVER_DISABLE_SCREENCAPTURE=1` to opt out.

## [0.196.0]

- Detect subtle window repaints after packed macOS JPEG previews. The
  comparison uses the lossless frame captured for the same view.

## [0.195.0]

- Add packed macOS `expect` steps that wait for text in the selected window
  and stop subsequent actions if the text never appears.

## [0.194.0]

- Emit ordered MCP progress notifications for packed action attempts with
  string or integer tokens. Reject duplicate progress tokens before dispatch.

## [0.193.0]

- Report packed macOS view identity, unattempted actions, step timing and
  sampled repaint history. Retain completed steps when a refresh fails.
  Reject reuse of a view invalidated by an excessive wait.

## [0.192.0]

- Support explicit and implicit change waits on packed macOS views. Compare
  the selected window with the previous image using its original settings.
  Short-lived changes between samples may be missed.

## [0.191.0]

- Wait for a packed macOS window change and return updated window bounds.
  Refuse excessive waits before sending input.

## [0.190.0]

- Support packed macOS accessibility clicks and text edits on numbered
  controls. Reject stale views, validate batches before delivery and
  retain delivery counts when a window disappears.

## [0.189.0]

- Add read-only `computer` to macOS packed MCP. Observe the selected app,
  switch windows, filter numbered controls, request PNG or JPEG frames
  and clear selection with stop. Actions and replay remain open.

## [0.188.0]

- Reject remote-debugging port and pipe switches and protected permission
  hosts in macOS packed launch before handing the request to Launch Services.

## [0.187.0]

- Match installed macOS apps in packed MCP by localized names and unique
  prefixes. Prefer exact names and preferred languages, suggest up to five
  candidates on ties and keep the embedded exact-name contract unchanged.

## [0.186.0]

- Packed macOS launch lets Launch Services resolve an explicit bundle ID
  shared by several running instances at the same path. A shared name or
  different bundle paths still leave the previous selection intact.

## [0.185.0]

- Packed MCP on macOS waits up to 3.75 seconds for a running app to show
  its first window when launched by exact name or bundle ID. The embedded
  exact-name API still checks a running app immediately.

## [0.184.0]

- Launch an absolute macOS app bundle path in packed MCP. Validate bundle
  metadata and confirm the launched bundle URL before selecting it. The
  embedded exact-name API continues to reject filesystem paths.

## [0.183.0]

- Launch a macOS app by exact name or bundle ID through packed MCP.
  Verify the process instance before selection. A windowless result leaves
  the previous selection unchanged.

## [0.182.0]

- Add optional macOS window focus to packed app selection. The host must
  grant focus explicitly with `--allow-foreground`. Physical input remains
  disabled and an ambiguous front window prevents activation.

## [0.181.0]

- Verify delegated macOS focus through the owning application's focused
  element and up to two parents. Reject unrelated controls and late
  evidence without repeating the focus write.

## [0.180.0]

- Read macOS checkbox state as either a Boolean or a number. Retry one
  temporarily unavailable read before pressing. Persistent failures
  leave the control untouched.

## [0.179.0]

- Include apps on other macOS Spaces in packed app discovery when they
  have no visible window here. Leave the front window unknown when the
  off-screen order cannot be determined.

## [0.178.0]

- List visible macOS windows by application and select a process with
  `mcp --packed-mcp`. Selection is private to the connection. This
  preview does not grant focus, launch or computer control.

## [0.177.0]

- Recheck the macOS target window once when reading its parent returns
  a temporary accessibility transport error. Preserve ownership checks
  and reject changed or persistently unavailable targets.

## [0.176.0]

- Batch structural reads in macOS Cua accessibility trees below the
  requested depth limit. Keep boundary reads and incomplete batches
  on the individual attribute path.

## [0.175.0]

- Request PNG or JPEG in macOS `get_window_state` over CLI or MCP.
  JPEG quality accepts 1 through 95 and defaults to 85. Read
  `screenshot_mime_type` before decoding the CLI's `screenshot_png_b64`.
  JPEG responses omit the action capture ID. PNG remains the default.

## [0.174.0]

- Stop polling for macOS field changes when the write verification
  budget expires. Preserve the unsafe-to-retry status of unverified writes.

## [0.173.0]

- Read enabled, focused and expansion states together when rendering
  macOS snapshots. Fall back to individual reads on invalid batches.

## [0.172.0]

- Read macOS accessibility structure in batches for fresh snapshots,
  filtered searches and text waits. Fall back to individual reads on incomplete batches.
- Skip rendering control states during searches and text waits. Preserve
  state predicates, reference registration and secure-field checks.
- Apply the macOS text wait deadline during traversal. Discard late
  matches before they can replace session references.

## [0.171.0]

- Save and reset macOS packed image preferences across connections.
  Legacy screenshots remain PNG. Packed image delivery is still open.

## [0.170.0]

- Save and reset the macOS cursor badge preference across sessions.
  The agent cursor overlay remains unavailable.

## [0.169.0]

- Update screenshot size and tree limits in one macOS MCP call.
  Keep named screenshot overrides private and restore them if the
  settings store refuses a write.

## [0.168.0]

- Save and reset macOS window tree limits across sessions. Reject
  invalid groups without changing the saved limits.
- Include native title bar buttons in macOS driver window trees.

## [0.167.0]

- Save unnamed macOS screenshot limits across connections. Named limits
  last until the session ends. Refuse writes to an unsafe settings file.

## [0.166.0]

- Match Cua configuration reads for non-string session labels. Keep
  named settings isolated and preserve validation for writes.
- Match the confirmation text for unnamed screenshot limit changes.

## [0.165.0]

- Report invalid macOS process IDs in partial CLI and MCP app lists.
  Keep valid matches and preserve the original index of each skipped row.

## [0.164.0]

- Accept the verbose flag on macOS Cua window reads. Request walk counts
  and elapsed time independently of tree formatting and the node limit.

## [0.163.0]

- Report full macOS Cua walk counts, elapsed time and truncation reasons.
  Reserve part of a native container’s budget for later siblings and
  retain the traversal order for cached references.

## [0.162.0]

- Support both tree representations and the expanded walk budget for
  macOS Cua full_output requests. Additional diagnostics remain open.

## [0.161.0]

- Count matching rows when filtering a macOS Cua window tree. Keep
  ancestors visible and apply the ordinary node limit to blank searches.

## [0.160.0]

- Add session-scoped screenshot sizing to the macOS Cua legacy and
  text-only MCP profiles. Keep explicit read limits and isolate sessions.

## [0.159.0]

- Expose macOS driver settings through get_config. Bound Cua window
  reads to 250 accessibility nodes by default and honor explicit budgets.

## [0.158.0]

- Allow eight concurrent duration waits on an unnamed MCP connection.
  Handle pings, duplicate IDs and timer cancellation while waits are pending.

## [0.157.0]

- Limit standard MCP messages to 4 MiB and reject invalid UTF-8 and raw
  NUL bytes before routing. Recover at the next line after a bad request.

## [0.156.0]

- Check Windows shortcut policy on key-down and key-up calls through
  the CLI and MCP. Refuse stateless holds without sending key events.

## [0.155.0]

- Add Linux X11 key-down and key-up refusals to CLI and MCP, including
  shortcut policy for virtual terminal changes and window management.

## [0.154.0]

- Validate macOS key-down and key-up through CLI and MCP. Report blocked
  shortcuts and stateless refusals with the pinned recovery guidance.

## [0.153.0]

- Add Windows mouse-down and mouse-up validation and refusal through
  the CLI and MCP. Share the stateless button policy with Linux.

## [0.152.0]

- Validate Linux X11 mouse-down and mouse-up requests through CLI and
  MCP. Refuse stateless holds without sending button events.

## [0.151.0]

- Add macOS coordinate hover for headed CLI and MCP clients with
  pointer readback. Reject positive dwell durations in stateless mode.

## [0.150.0]

- Add coordinate dragging on macOS for headed CLI and MCP clients.
  Check the display bounds and time budget before pickup. Report
  uncertain delivery if movement is interrupted.

## [0.149.0]

- Add headed macOS wheel input with horizontal and vertical deltas,
  held modifiers and explicit reporting of unverified application effects.

## [0.148.0]

- Add macOS coordinate clicks to the CLI and MCP with explicit headed
  access, button selection, click counts and modifier keys. Report the
  application effect as unverified.

## [0.147.0]

- Validate mouse-down and mouse-up requests on macOS and explain why
  stateless CLI and MCP clients cannot hold or release a button.

## [0.146.0]

- Recheck notification identity before fallback dismissal. Stop on an
  uncertain result and reject ambiguous close controls.


## [0.145.0]

- Dismiss matching macOS notifications through the headed CLI or MCP.
  Recheck original rows and report partial failures.


## [0.144.0]

- Dismiss a single visible macOS notification using its original index
  and an expected identity. Confirm that fewer matching rows remain.


## [0.143.0]

- Invoke a named action in an open macOS Notification Center through
  the headed CLI or MCP with an expected app or title.


## [0.142.0]

- Wait for new visible notifications from the macOS CLI, MCP and C.
  Existing alerts and row reordering do not satisfy the wait.


## [0.141.0]

- Read visible macOS notifications with list-notifications or
  desktop_list_notifications. Both use the embedded reader.


## [0.140.0]

- Invoke a named macOS notification action from C when Notification
  Center is already open. Verify the row identity before pressing.


## [0.139.0]

- Match the macOS headless dismissal policy for single and bulk
  C notification requests, including validation and delivery status.


## [0.138.0]

- List visible macOS notifications through the C API. Filter by app
  and text while preserving the original one-based row number.


## [0.137.0]

- Add macOS C drag input with bounded pickup, movement, destination
  dwell and an attempted release on interruption.


## [0.136.0]

- Add two-axis wheel input to the macOS C API with signed line
  rounding, bounded chunks and interruption checks.


## [0.135.0]

- Add macOS C pointer moves and clicks with modifiers, cursor readback
  and interruption checks. Standalone button holds remain unsupported.


## [0.134.0]

- Protect macOS runs during command execution, including commands
  without tracing. Process exit releases the cleanup lock.

## [0.133.0]

- Collect ended macOS session records and events using `session gc`
  or `desktop_session_gc`. Exports and active runs remain intact.

## [0.132.0]

- Register a macOS C log callback for snapshot requests and missing
  snapshot diagnostics. Messages omit app names and reference IDs.

## [0.131.0]

- Record macOS cached reference lookup starts and failures in CLI,
  MCP and C traces. Failed lookups include a structured error code.

## [0.130.0]

- Start, list and end macOS sessions through MCP, inspect their events
  and export private HTML timelines. Each tool has a CLI help entry.

## [0.129.0]

- Recheck macOS agent runs on MCP calls. Status returns the public ID
  and trace mode. A running server rejects agent operations after end.

## [0.128.0]

- Share macOS CLI runs with C snapshot, status, wait and by-reference
  operations. Status reports the public ID. Ending a run blocks new
  operations in that scope.

## [0.127.0]

- Export a macOS session timeline to private HTML with `trace export`
  or `ad_trace_export`. Each export requires a new destination.

## [0.126.0]

- Read macOS CLI session events from C with `ad_trace_show`. Repeated
  reads share the process segment and preserve event order.

## [0.125.0]

- New macOS agent sessions record command events by default. Inspect
  them with `trace show`. Existing sessions keep tracing disabled.

## [0.124.0]

- Start, list and end private macOS agent sessions with tracing disabled.
  The generated ID scopes CLI references across processes.

## [0.123.0]

- The macOS native handle API now supports field focus, check, uncheck,
  toggle, expand and collapse. Results distinguish a skipped step from
  an action that changed the control.

## [0.122.0]

- macOS native handle clients can press buttons and links or set and
  clear nonsecure text fields. Results retain the delivery status,
  step evidence and field readback until released.

## [0.121.0]

- The embedded macOS SDK supports bring_to_front through a direct
  driver or an authorized session. Calls that name a bound session
  require its original handle.

## [0.120.0]

- On macOS bring_to_front checks ownership and focus, verifies the front
  window on its display and restores minimized windows by exact ID.

## [0.119.0]

- Windows bring_to_front verifies the owner and foreground window.
  It can restore a minimized window. The CLI and all three MCP
  profiles share the same activation route.

## [0.118.0]

- On managed Linux X11, bring_to_front checks the process and window,
  requests activation and confirms both keyboard focus and the active
  window. Available through CLI and all three Linux MCP profiles.

## [0.117.0]

- Disabled expand and collapse now distinguish a single check at zero
  from an expired wait. Both report the failed enablement check.

## [0.116.0]

- Disabled controls report the failed enablement check. Timeouts include
  elapsed time and guidance to refresh the snapshot before retrying.

## [0.115.0]

- A disabled control gets a five-second default enablement wait for
  reference clicks, checkbox changes, field edits and clearing.
  Zero still requests one check. No uncertain write is repeated.

## [0.114.0]

- Report macOS window Space membership, including the current Space
  of the window's display when available. Missing or malformed system
  data leaves the affected fields unknown.

## [0.113.0]

- Reopen idle sessions with fresh references on the next desktop call.
  Keep explicit closure in effect until restart.
- Accept scoped window listings in both macOS Cua profiles and report
  the active Space when the system provides it.
- Label local tool schemas separately from upstream comparisons.

## [0.112.0]

- macOS field reads distinguish readable text from literal contents.
  A successful Accessibility write with mismatched readback reports
  unverified delivery and remains unsafe to repeat.

## [0.111.0]

- Add private sessions to Windows legacy and text-only MCP with
  window inventory, placement, display or pointer metadata, and
  clipboard reads. Windows x64 links the system SQLite library.

## [0.110.0]

- Linux Cua MCP profiles now support private sessions and five desktop
  tools. The Linux runtime requires the system SQLite library.

## [0.109.0]

- Make the macOS read-only permission report available through
  call check_permissions and default MCP. Support JSON on stdin
  and a readable summary with --text.

## [0.108.0]

- Support both positions and both spellings of --property in get and is.
  Publish MCP defaults and reject unknown properties before accessing
  the snapshot.

## [0.107.0]

- Report current macOS grant scope and Secure Event Input with
  check_permissions in Cua legacy and text-only MCP sessions.
  Refuse permission prompts and keep capture readiness separate.

## [0.106.0]

- Read field text from a pipe or file with set-value --stdin.
  Reject malformed and oversized input before dispatch and omit
  field text from CLI receipts.

## [0.105.0]

- Carry explicit wait budgets separately from field content on set-value
  and clear. Support literal CLI values after the option terminator.

## [0.104.0]

- Accept explicit timeouts on reference-based accessibility clicks.
  Wait only while the target is disabled and delivery has not begun.

## [0.103.0]

- Accept explicit CLI and MCP timeouts for check, uncheck and toggle.
  Recheck disabled controls before delivery and preserve verified
  state changes, idempotence and uncertain delivery reports.

## [0.102.0]

- Add `mcp --text-only` for macOS Cua tools. Preserve accessibility
  trees and element tokens without inline images. Explicit screenshot
  file paths still request capture.
- Return requested cursor badge settings on session start and reject
  unknown fields with a specific diagnostic. Overlays remain unavailable.

## [0.101.0]

- Open legacy MCP sessions automatically on the first recognized
  operation. Keep closed sessions unavailable until explicitly restarted.
  Report the first missing frame field in a legacy MCP request.

## [0.100.0]

- Start, inspect, list and end private sessions with `mcp --legacy-mcp`
  on macOS. Ending a session retires its element tokens. Other sessions
  and named CLI handoffs keep their own references.

## [0.99.0]

- Accept `focus REF --timeout-ms MS` and MCP `desktop_focus.timeout_ms`.
  Bound macOS interaction lock waits. On Linux distinguish an accepted
  focus request from a verified focus change. Preserve headed policy on
  Windows and Linux.

## [0.98.0]

- Extend `focus-window` and `desktop_focus_window` to Windows and
  managed X11. Verify the selected window twice after requesting focus.
  Report uncertain delivery when focus does not settle.

## [0.97.0]

- Bring a macOS window forward with `focus-window` or
  `desktop_focus_window`. Select by application, window ID or partial
  title. The result includes a fresh window record after focus settles.

## [0.96.0]

- Focus one macOS window with `ad_focus_window_exact`. The embedded
  library checks the owner and window identity before raising it and
  verifies the result through Accessibility.

## [0.95.0]

- Read the current authorized session with `get_session` and
  `list_sessions` in the embedded macOS SDK. Direct calls cannot
  enumerate authenticated sessions.

## [0.94.0]

- Search a specific macOS accessibility surface with `find --surface` or
  the `surface` argument to `desktop_find`. Choose a window, focused
  window, alert, sheet, popover, menu or menu bar.

## [0.93.0]

- Set deadlines for Windows and Linux accessibility searches and
  snapshots. A timed-out read preserves previously issued references.

## [0.92.0]

- Set macOS accessibility deadlines with `snapshot --timeout-ms` and
  `find --timeout-ms` or their MCP `timeout_ms` arguments. Timed-out
  reads do not replace the previous references.

## [0.91.0]

- Filter accessibility searches with repeated `find --state` conditions or
  the `states` array in `desktop_find`. Combine conditions with role, name,
  count and selection options.

## [0.90.0]

- On unmanaged X11, refuse app and window listings when a visible
  accessibility frame lacks a native client list. Cua-style window
  inspection keeps its separate X11 tree fallback.

## [0.89.0]

- Set a deadline for `list-apps` with `--timeout-ms` or use `timeout_ms`
  on `desktop_list_apps`. Both default to 5000 milliseconds.

## [0.88.0]

- Set a window listing deadline on Windows and Linux with `--timeout-ms`
  or MCP `timeout_ms`. Expired requests discard partial results.

## [0.87.0]

- List macOS windows across applications through `list-windows` and
  `desktop_list_windows`. Limit the query to one app for more detailed
  accessibility state. Set a deadline with `--timeout-ms` or `timeout_ms`.

## [0.86.0]

- Inspect minimized macOS windows by app through the CLI, MCP or embedded
  agent-desktop interface. Window actions keep their existing target rules.
- Use `set_window_frame` through the macOS embedded Cua interface with
  direct or standard session calls. A mismatched owner now returns
  `window_pid_mismatch` with a hint to refresh the window list.

## [0.85.0]

- Minimize, restore and maximize macOS windows through the CLI, MCP and
  `ad_window_op_exact`. Restore uses a saved window ID and checks its
  owner and accessibility state even when the window is off screen.

## [0.84.0]

- Set the visible frame of a restored Windows window by process and window ID.
  The request preserves stacking order and does not request activation.
- Request X11 window placement with `set_window_frame` and verify the
  result against the window list. Report unchanged geometry when a
  window manager ignores the request.

## [0.83.0]

- Use `move-window` and `resize-window` or their MCP equivalents with window IDs from `list-windows`.
- Move and resize a visible macOS window with `set_window_frame`
  through the CLI or MCP. Check the effect using WindowServer bounds.
- Support move and resize in the embedded `ad_window_op_exact` API
  with process validation and a shared interaction lock.

## [0.82.0]

- Read a macOS accessibility tree as a breadth-first C array with
  `ad_get_tree_exact`. Release the nodes, states and strings together
  with `ad_free_tree`.

## [0.81.0]

- Find an element in an exact macOS window, read its live bounds or
  text and release it through the embedded C API. Each handle belongs
  to one adapter and thread. Secure fields return no value.
- Include the 0.80.0 state function in the generated symbol inventory.

## [0.80.0]

- Check macOS accessibility element state through the embedded
  `ad_is_exact` C function with a process-bound window and identity filters.

## [0.79.0]

- Choose an X11 display for PNG capture by its index in `list-displays`.
  Refuse to publish if the selected monitor changes during the read.
- Preserve negative Windows cursor coordinates in metadata and text.

## [0.78.0]

- Capture a single X11 screen with the CLI or MCP. Return a PNG or
  save it to a new private file. The Linux runtime now requires Cairo.

## [0.77.0]

- Show display size or pointer position in MCP text and CLI `--text`
  output on Windows and X11.

- Read Windows primary display dimensions, system scale and cursor
  position through the CLI and MCP metadata modes of `get_desktop_state`.

## [0.76.0]

- Read X11 display dimensions and pointer coordinates through
  `get_desktop_state` in CLI and MCP without capturing an image.

## [0.75.0]

- Filter X11 `list_windows` results by application name with the CLI
  and MCP. Combine `app` with a PID and visibility filter.

## [0.74.0]

- Export X11 clipboard PNGs without supplying a destination. Named
  sessions have separate private directories under the user cache.
  Exports remain on disk until removed.

## [0.73.0]

- Export an X11 clipboard PNG to a new absolute path through CLI or MCP.
  The export preserves original bytes and refuses existing files and
  symlinks. Linux and macOS share PNG validation with system zlib.

## [0.72.0]

- Select file references or text automatically on Windows and X11.
  An image takes precedence over text and returns an unsupported
  action until image reads are available on these platforms.

## [0.71.0]

- Retry Windows `clipboard-get` once if the clipboard changes during a
  successful read. Report a timeout if both observations change.

## [0.70.0]

- Inspect titled Windows desktop windows with Cua-style `list_windows`.
  Filter by PID, executable name substring or on-screen visibility.

## [0.69.0]

- List Windows clipboard formats through `clipboard_read` in the CLI
  and MCP. Request text explicitly with `include_text`.

## [0.68.0]

- Read Windows file references from CF_HDROP through the CLI and MCP.
  The reader preserves order and returns paths without opening files.

## [0.67.0]

- Read Windows Unicode clipboard text through `clipboard-get` and
  `desktop_clipboard_get`. Invalid formats are refused before access.

## [0.66.0]

- Discover running Linux processes and installed desktop entries with
  `list_apps`. Group X11 windows by PID and use matching window classes
  to associate launchers with running applications.

## [0.65.0]

- Inspect native X11 client windows through `list_windows` with optional
  PID and visibility filters. The accessibility inventory retains its
  original identifiers. The Linux runtime also links libxcb.

## [0.64.0]

- List X11 selection formats with `clipboard_read` through Linux CLI
  and MCP. Request text only when explicitly enabled. Share the tool
  schema and privacy annotations with macOS.

## [0.63.0]

- Read local file references on X11 from URI lists or GNOME copied
  files. Skip remote hosts and reject malformed local escapes without
  returning partial paths.

## [0.62.0]

- Read incremental X11 clipboard transfers with a shared five-second
  wait and a 64 MiB limit. Report oversized text without returning a
  partial result. Accept UTF-8 MIME targets and Latin-1 STRING.

## [0.61.0]

- Read UTF-8 text or clear the shared clipboard with the Linux X11 CLI or MCP server.
  Distinguish missing content from empty text, time out a stalled
  selection owner and reject Wayland sessions without querying X11.

## [0.60.0]

- Request graceful or forced application exit through the macOS embedded
  API. Refuse protected, ambiguous and changed targets. Check for process
  exit after sending a request.

## [0.59.0]

- Launch or attach to a macOS app from the embedded API. Return one
  window tied to the process instance. The window fields remain valid
  after adapter destruction until the caller releases them.

## [0.58.0]

- Write PNG images on macOS through the CLI and both MCP protocols.
  Use `clipboard-get --format auto` to prefer file references, then
  PNG, then text. Image reads create a private file. Use `--out` to
  choose its location.

## [0.57.0]

- Copy ordered file references on macOS using repeated `--file-url`
  arguments and read them with `clipboard-get --format file-urls`.
  Cua clients can write one existing file with `file_path`.

## [0.56.0]

- Read, replace and clear clipboard text on macOS through CLI and MCP.
  Cua reads list available formats and omit text unless requested.
  Pipe text with `clipboard-set --stdin` to preserve trailing newlines.

## [0.55.0]

- Read, replace and clear plain text through the embedded macOS clipboard
  API. Detect ownership changes and report when a retry could overwrite
  someone else's clipboard.

## [0.54.0]

- Ignore null and unregistered pointers in macOS `ad_free_string` so
  releasing an unrelated allocation leaves it with its caller.
- Add macOS arm64 reference-entry layouts and both size queries for
  agent-desktop ABI 7. The header checks sizes and field offsets when
  compiled as C11 or C++11 and newer.
- Validate exact reference records for resolution and action requests.
  Both calls clear the output and refuse input without capture proof.

## [0.53.2]

- Keep the physical pointer halo visible when a macOS accessibility action
  targets the same point, even while the target window is replaced.
- Let the macOS cursor rest for a full second at each highlighted control.
  Travel time and accessibility checks no longer consume the pause.
- Restore saved macOS controls without scanning all windows, reading
  neighboring editor contents, or rendering an unused snapshot.

## [0.53.1]

- On macOS, count the five-second CLI highlight minimum from arrival at
  the first target. Slow panel creation no longer shortens the glow.
- Keep the headed MCP indicator visible through idle periods and measure
  its minimum at shutdown from the latest cursor arrival.

## [0.53.0]

- Add Linux X11 mouse movement and an idle blue screen rim in headed MCP.
- Glide to the scroll target and stop on unexpected pointer movement.
