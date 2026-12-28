# Initial parity inventory

Unchecked entries are incomplete. These are discovery lists from the pinned sources. Expand each entry into test cases per platform, transport, option and failure mode before claiming support. Count shared behavior once while retaining each interface mapping.

## agent-desktop CLI

[Command index at v1.3.1](https://github.com/vercel-labs/agent-desktop/blob/v1.3.1/apps/docs/content/docs/commands/index.mdx). Also compare global flags, MCP exposure and the C library separately.

### App and window

- [ ] `launch`
- [ ] `close-app`
- [ ] `list-apps` — macOS GUI inventory and filtering tested. Deadline and alias behavior remain open.
- [ ] `list-windows` — macOS scoped visible-window listing tested. Global inventory, minimized windows and ambiguous titles remain open.
- [ ] `focus-window`
- [ ] `resize-window`
- [ ] `move-window`
- [ ] `minimize`
- [ ] `maximize`
- [ ] `restore`

### Observation

- [ ] `snapshot`
- [ ] `find`
- [ ] `get`
- [ ] `is`
- [ ] `screenshot`
- [ ] `list-displays`
- [ ] `list-surfaces`
- [ ] `open-system-surface`

### Interaction

- [ ] `click`
- [ ] `double-click`
- [ ] `triple-click`
- [ ] `right-click`
- [ ] `type`
- [ ] `set-value`
- [ ] `clear`
- [ ] `focus`
- [ ] `select`
- [ ] `toggle`
- [ ] `check`
- [ ] `uncheck`
- [ ] `expand`
- [ ] `collapse`

### Scroll

- [ ] `scroll`
- [ ] `scroll-to`

### Keyboard

- [ ] `press`
- [ ] `key-down`
- [ ] `key-up`

### Mouse

- [ ] `hover`
- [ ] `drag`
- [ ] `mouse-move`
- [ ] `mouse-click`
- [ ] `mouse-down`
- [ ] `mouse-up`
- [ ] `mouse-wheel`

### Notifications

- [ ] `list-notifications`
- [ ] `dismiss-notification`
- [ ] `dismiss-all-notifications`
- [ ] `notification-action`

### Clipboard

- [ ] `clipboard-get`
- [ ] `clipboard-set`
- [ ] `clipboard-clear`

### Wait

- [ ] `wait`

### System

- [ ] `status`
- [ ] `permissions` — macOS read-only probes tested. Request and guide flows remain open.
- [ ] `version` — initial macOS arm64 CLI and MCP payloads tested in `tests/test_interop.py`. Cross-platform identity remains open.
- [ ] `skills`
- [ ] `session`
- [ ] `cursor-overlay`
- [ ] `trace`

### Sandboxes

- [ ] `sandbox`

### Batch

- [ ] `batch`

## Cua Driver portable SDK

[Experimental contract manifest](https://github.com/trycua/cua/blob/529243667397abaec5f178035920cc041aed98c6/libs/cua-driver/contract/manifest.json). Check the Rust contract and live tools on each platform for drift.

- [ ] `click`
- [ ] `clipboard_read`
- [ ] `clipboard_write`
- [ ] `drag`
- [ ] `end_session`
- [ ] `get_agent_cursor_state`
- [ ] `get_desktop_state`
- [ ] `get_session`
- [ ] `get_window_state`
- [ ] `hover`
- [ ] `invoke_menu`
- [ ] `list_apps`
- [ ] `list_sessions`
- [ ] `list_windows`
- [ ] `parse_visual_regions`
- [ ] `press_key`
- [ ] `scroll`
- [ ] `set_agent_cursor`
- [ ] `set_window_frame`
- [ ] `start_session`
- [ ] `type_text`

## Additional Cua surfaces to qualify

Reconcile the [MCP catalog](https://cua.ai/docs/cua-driver/reference/mcp-tools) with a runtime tools listing at the pin. Track availability by OS and permission mode. The following groups are provisional.

- [ ] Browser state, browser preparation and tab-bound CDP
- [ ] Virtual displays and off-screen window placement
- [ ] Application launch, termination, foreground activation and window diagnostics
- [ ] Direct value assignment and multi-step execution
- [ ] Linux parallel pointer operations
- [ ] Daemon lifecycle, embedded host, permission manifests and session recovery

## Evidence required per case

Record the upstream revision, OS, toolkit, test ID, requested operation, input mode, expected effect, observed effect, side effects, refusal code and retry safety. Use the [upstream action matrix](https://github.com/trycua/cua/blob/529243667397abaec5f178035920cc041aed98c6/libs/cua-driver/docs/action-support.md) to seed cases. A refusal test passes only if the expected refusal is observed and no input leaks to another target. Keep refusal counts separate from successful deliveries.

## macOS arm64 checkpoint

The released Ferro v0.2.0 compiler built the driver without either submodule. The native tests use a Swift AppKit fixture with two background windows, quoted Unicode titles and distinct bounds. A second fixture mode verifies that processes with prohibited activation policy stay out of the inventory.

On the same logged-in Mac, the JSON from agent-desktop 1.3.1 and this build matched for read-only permissions, fixture-filtered app listing and fixture-filtered window listing after sorting object keys and window records by ID. This checks one granted accessibility and screen capture configuration with unknown automation status. It does not establish ordering, denial handling, or Cua parity. No personal window records are stored.

## Accessibility and browser checkpoint

- CLI and MCP snapshots share explicit application, window and depth filters. The two-window test checks Unicode titles, control names, disabled states, scoped references, depth limits, ambiguity and missing windows. Traversal uses the native AX tree. Compact views, interactive filtering, bounds, other surfaces and full role mapping remain open.
- On one MCP connection, the native fixture independently observed one button press while inactive. Cross-connection references, a disabled control, a renamed control and a replaced snapshot were rejected. Full session management, timeouts and complete error and action metadata remain open.
- The WebKit fixture uses local pages with no script injection, CDP, screenshots or physical input. It verifies the query through the navigation URL and confirms the final heading. The server rejected a stale submit reference after navigation. A password input exposed neither its test value nor an actionable text-field reference. This is one fixture, with no claim about every sensitive control.
- WebKit can populate the accessibility tree asynchronously. The test polls fresh observations for up to four seconds. An unfocused field did not retain a direct value write in the initial experiment. The tested flow explicitly requests field focus, verifies it, writes once and checks the result without repeating the write.
- Remaining browser work includes standalone browsers, nested frames, multiple tabs, other accessibility providers, navigation history and independent monitoring of focus, clipboard and pointer effects. These tests establish no Cua compatibility claim.

## CLI and MCP interoperability checkpoint

- [AppKit tests](../tests/test_macos.py) exercise named sessions in both directions, default connection isolation, cache expiry, restricted file permissions, process exit and replacement of a button by a different button with the same label. These are scoped checks on macOS arm64. They do not establish persistent identity for every toolkit.
- Both surfaces expose properties, bounds and state checks. Visibility remains an estimate. Search tests cover option conflicts, ambiguous and missing applications or windows, match selection, limits, count without invalidation and acting on a returned reference. Native ID and description matching still need broader toolkit evidence.
- [WebKit tests](../tests/test_browser.py) now include separate CLI processes for field focus, entry, readback and submission, plus verification of field clearing. Independent Chrome and Safari testing remains open.
- [Transport tests](../tests/test_interop.py) check the shared tool catalog and JSON-RPC responses. Matching operation names alone does not establish equivalent options, errors, delivery or side effects across upstream products.

## Conditional wait checkpoint

- CLI `wait` and MCP `desktop_wait` share duration, app-scoped window and app-scoped text modes. [Protocol tests](../tests/test_interop.py) check milliseconds, invalid combinations, missing apps, failure metadata and Unicode length without echoing the text.
- [WebKit tests](../tests/test_browser.py) start a separate CLI waiter before submission, navigate through MCP and resolve the returned reference on another named MCP connection. On the results page both agent-desktop 1.3.1 and Ferro returned two matches for `Read guide`, with a qualified link reference first. Snapshot IDs and timings differed as expected. Other tests exercise immediate navigation, failed waits preserving live references and sibling paths at different depths.
- [Window tests](../tests/test_macos.py) check app ambiguity and scoped title diagnostics. The implementation polls at intervals of up to 100 ms between captures. It cannot interrupt an in-flight native call or handle a concurrent MCP cancellation yet. Exact counts reject known traversal truncation, but an asynchronously loading page may expose a partial tree without a truncation indicator.
- Open work includes element predicates, menus, notifications, lifecycle events, implicit target selection, action-linked waits, nonblocking cancellation, deadline propagation into native calls and the independent Cua Driver contracts.

## Checked controls and distribution

- [Native choice tests](../tests/test_choices.py) verify AppKit values 0, 1 and mixed 2, state flags, enabled and disabled actions, redundant delivery suppression, reversion, switch handling and a two-client race. Two MCP processes checking a delayed control produced two presses before serialization. They now produce one press and one verified skip. A busy lease permits reads and refuses writes before delivery. This is local coordination between Ferro clients only.
- On this fixture agent-desktop 1.3.1 reported the same checkbox action, state, step and disposition for check, repeated check, toggle and redundant uncheck. Its switch snapshot advertised Toggle but the action rejected the underlying button role. Ferro uses the switch subrole and the native fixture confirmed a state change. Disabled controls currently fail immediately in Ferro. Upstream actionability waits, lease metrics, radio buttons and other toolkit behavior need further work.
- The [WebKit test](../tests/test_browser.py) reads each checked state over MCP and independently verifies the submitted URL includes the selected field. The [package tests](../ci/test_plugin.py) verify an isolated copy of each launch configuration against the packaged executable. Manifest presence alone does not establish end-to-end client or platform parity.
