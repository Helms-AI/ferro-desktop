# Ferro Desktop versioned parity log

[Latest development evidence](https://github.com/Helms-AI/ferro-desktop/blob/parity-progress/docs/parity.md) · [Merged evidence](https://github.com/Helms-AI/ferro-desktop/blob/main/docs/parity.md) · [Published packages](https://github.com/Helms-AI/ferro-desktop/releases)

## Combined functionality checklist

**Goal** — Use the unchecked rows below as the work queue until every gap with agent-desktop and Cua Driver is fixed and verified. Start each iteration with an open row. Reproduce the gap, fix it and verify the result against the pinned reference. If a row is blocked, record why and move to another open row. Continue across releases. Highlight the current fix, record evidence as each case passes and keep unresolved cases open. Record repeated failures under the affected behavior. Track new upstream scope separately from fixes. Merge each green PR before starting the next iteration.

**Open work** — 63 checklist items. Installed 0.220.0 and matching source checks closed first-snapshot WebKit checkbox discovery and field clearing (65 → 63). Installed 0.218.0 closed the cold WebKit wait check under load. Native background-tab verification closed one item in 0.216.0. The [earlier 64](https://github.com/Helms-AI/ferro-desktop/blob/a57cb66d4d98c9ddcf6c597d03d85c06ed9d9984/docs/parity.md) included two broad browser items now tracked as five. Three duplicate macOS reports were folded back into their existing item without claiming any fixes.

**Counting progress** — Check an existing item when its stated behavior passes. Keep partial results and repeat failures beneath the same item. Report newly discovered functionality, reopened failures and checklist splits separately. Historical checks also cover individual tests and packages, so dividing them by total rows would overstate parity.

> [!IMPORTANT]
> **Working now · Link read timing** — Verify that macOS stops after a late window or identity response. [PR #204](https://github.com/Helms-AI/ferro-desktop/pull/204) is in CI.

[Apps and windows](#apps-and-windows) · [Trees](#window-accessibility) · [Displays](#screens-and-browsers) · [Controls](#controls-and-text) · [Input](#keyboard-and-pointer) · [Notifications](#notifications-and-waits) · [Clipboard](#clipboard) · [Sessions](#sessions-and-traces) · [Settings](#configuration-and-permissions) · [Integrations](#interfaces-and-runtime) · [Release history](#current-evidence) · [Checksums](#package-verification)

A check covers the named behavior on the listed platforms. Open rows show what remains. Shared features appear once, with both products’ names where they differ. Versions point to the evidence below. [CLI index](#agent-desktop-cli) · [SDK index](#cua-driver-portable-sdk) · [Additional Cua work](#additional-cua-surfaces-to-qualify)

### Window accessibility

- [ ] [Large window tree changes](https://github.com/trycua/cua/pull/11571) — Compare added, removed and changed rows for sparse edits and repeated identities. Verify ordering when multiple prior rows could match.

- [x] 0.164.0 package contents and discovery matched a clean marketplace install.
- [x] `get_window_state` — The installed 0.164.0 runtime matched pinned Cua verbose reads on native and WebKit windows.
- [x] `get_window_state` — Native and WebKit diagnostics preserve compact output and node limits on macOS. [0.164.0](#01640--verbose-cua-tree-reads)
- [x] `get_window_state` — macOS filtered references, full formats and eight partial walk limits. 0.161.0–0.163.0
- [x] 0.176.0 Windows Edge — The pinned agent-desktop field write failed its post-action check on the first main run. The unchanged [Windows job](https://github.com/Helms-AI/ferro-desktop/actions/runs/52846329208) passed on retry.
- [x] Windows Edge accessibility — The unchanged #152 Windows job passed on retry after the pinned agent-desktop snapshot timed out.
- [x] 0.168.0 macOS retest — All ten affected test methods passed together with unchanged deadlines. They covered WebKit search and navigation, tree output, waits, passive anchors, capture, scrolling and pointer metadata.
- [x] 0.173.0 macOS control states — AppKit calls fell from 32 to 28 and WebKit from 81 to 71. Snapshot trees matched the rejected and short batch fallbacks. Neither fixture needed separate focus reads.
- [x] 0.173.0 Cua tree CLI and browser navigation — Both passed in the targeted run and full suite with target validation intact.
- [x] 0.177.0 WebKit cold starts — Five rounds passed all 20 checks for CLI trees, navigation, stale-target rejection, field edits and text reads.
- [x] 0.176.0 partial Cua trees — The 22-node fixture used 77 calls versus 137 on each fallback path. Editable field and role order matched. All six production tree tests passed, including the 15-node limit.
- [x] 0.176.0 Cua tree regressions — All seven instrumented cases passed together. Six production tree tests and 11 token tests passed in one run.
- [x] 0.176.0 macOS — Both scroll pointer checks and partial Cua references passed in the full suite.
- [x] 0.177.0 parent-window lookup — One simulated temporary failure recovered after rechecking the original owner and root. Invalid, changed and persistently busy targets remained stale.
- [x] 0.177.0 macOS production checks — All ten passed together, including cross-process CLI references, MCP lookup, WebKit field edits and refusal of unsafe targets.
- [x] 0.177.0 macOS regression — All 226 tests passed together in 286 seconds on the PR build, including MCP image delivery.
- [x] 0.177.0 WebKit — All 29 browser tests passed in the full macOS run, including field edits and rejection of a reference after navigation.
- [x] 0.179.0 WebKit retest — All nine affected methods passed together in 18.6 seconds without changing deadlines.
- [x] 0.180.0 macOS checkbox preflight — A temporary read failure recovered with exactly one press. Invalid and persistently busy reads sent no press. All nine instrumented tests passed.
- [x] 0.180.0 production controls — All seven native choice checks and three WebKit form and field tests passed together, including concurrent checks and single delivery.
- [x] 0.180.0 WebKit — All 29 browser methods passed in the full macOS run.
- [x] 0.180.0 disclosure and feedback retest — All four affected WebKit methods passed together in 50 seconds.
- [x] 0.181.0 simulated focus — Child, grandchild and uncertain delivery with matching focus verified. Missing, invalid, too-deep and late observations failed safely. Each case made one focus write.
- [x] 0.181.0 focus verification — All six production checks passed for disabled controls, navigation, field edits and focus events. [Pinned behavior](https://github.com/vercel-labs/agent-desktop/blob/b0b7277bea09b770ef9d1fb45aad667bc432cd57/crates/macos/src/actions/activation_effect.rs)
- [x] 0.181.0 zero-budget focus — The original CLI search failure passed on the corrected build, as did all eight instrumented focus cases.
- [x] 0.181.0 corrected macOS build — All 228 tests passed together, including CLI search, disclosure and page feedback.
- [x] 0.201.0 · Focus validation — Delayed reads and short responses failed on the prior code. The new read passed both, including fallback. Secure and renamed targets were refused without a focus attempt.
- [x] 0.201.0 · WebKit focus — All four search trials passed the 120 ms focus step and reached editing. The delay fixture confirmed background focus precedes indicator geometry.
- [x] 0.201.0 · The delayed link wait passed across processes in the macOS suite.
- [x] 0.210.0 · In an isolated traversal, a late failed batch triggered five extra reads and a late individual read triggered four. Both now stop without another attribute request.
- [x] 0.209.0 · Ten cold fixture launches found “Open edition” in 0.439–1.447 seconds. Five used the local build and five used the installed runtime. All ten matched the fixture PID.
- [x] 0.210.0 · All 18 macOS wait, recovery, WebKit and token tests passed. Live batch and scalar failures stopped at the original deadline and the next request succeeded.
- [x] Cold WebKit waits under load — Installed 0.218.0 passed 20 fresh “Open edition” waits in 254–358 ms with the original 10-second deadline. Each launch selected only the fixture PID. The one-minute load average ranged from 26.9 to 33.8 on 18 logical CPUs. All 11 [token tests](../tests/test_tokens.py) then passed with fresh fixtures, including the setup that failed nine times on 0.207.0. This verifies the retest under load. The original cause is unknown.
- [x] 0.208.0 · All 11 token tests passed in both the full macOS and installed suites before the wait deadline change. The 0.207.0 failures remain intermittent.
- [ ] 0.200.0 WebKit regressions — Delayed link wait, profile highlighting and scrolling failed in the full run and passed unchanged on rerun. Both standard and profile highlight checks failed in the 0.201.0 run. Profile feedback failed again in 0.208.0 during focus, value changes, scrolling and clicking.
- [x] 0.201.0 · WebKit regression run — Search and navigation, CLI search, field clearing and unfocused delivery passed in the full run.
- [x] 0.202.0 · WebKit field enablement — One transient error recovered for both set and clear, each with one verified write. A busy or invalid target, changed window, secure field and zero budget all stopped before delivery.
- [x] 0.202.0 · Delayed field verification — A value visible after 320 ms verified with both a 500 ms and a 600,000 ms budget. One write and at most 25 reads in each case.
- [x] 0.202.0 · Rebuilt WebKit tests — Standard input, unfocused delivery, navigation, clear, secure-field refusal and checkbox selection passed together. Delegated focus passed separately with unchanged limits.
- [x] 0.202.0 · WebKit field edits under load — Standard-input editing, clear, unfocused delivery, secure-field refusal and search passed in the full macOS run after the delayed-read fix. The original 0.201.0 timing remains unknown.
- [x] WebKit checkbox discovery — On installed 0.218.0, ten cold launches all needed a second snapshot to find “Include archived” (209–257 ms total). The first tree reported a complete result with zero references. The [regression test](../tests/test_browser.py) now requires the checkbox in the first request. Ten fresh 0.220.0 launches passed, including CLI and MCP state checks, selection and clearing. All ten fresh launches of installed 0.220.0 found the checkbox on the first request and passed the CLI and MCP checks without client polling.
- [x] 0.203.0 · Element metadata — Ten grouped reads replaced 40 individual calls. Roles, flags and frames matched individual, short, unsupported and malformed response paths.
- [x] 0.203.0 · Combined reads — Element, full and combined output requested structure and metadata together. Markdown skipped metadata. All six native and fallback paths returned matching role, state and geometry.
- [x] 0.203.0 · Same-window comparison — At lower load, all eight reads with 250 and 2,000 node limits returned matching trees after removing per-request identifiers. Both builds timed out under greater load.
- [x] 0.203.0 · Reference identity — Saving and restoring used grouped identifier and subrole reads. Short, unsupported and malformed replies fell back safely. A changed identifier invalidated the reference.
- [x] 0.203.0 · Expanded and filtered WebKit trees, full formats, partial reference restoration and all 11 session-token tests passed together after the identity change.
- [x] WebKit tree budget · The 250-element default, 2,000-element override and targeted late record passed in both full and installed 0.208.0 and 0.209.0 runs under the original five-second client deadline.
- [ ] Verify first-read node counts on cold macOS windows, incremental reads, stale references, background input metadata, capture filters, timeouts under load and other platforms.
- [x] `snapshot` — macOS AppKit and WebKit filtering, Linux accessibility options and Windows UI Automation reads. [Comparison](#snapshot-comparison-on-macos-arm64) · 0.27.0, 0.30.0
- [x] `find` — State predicates, traversal deadlines and scoped macOS searches. 0.91.0–0.94.0
- [x] `get` and `is` — Live property and state checks on native controls. 0.28.0, 0.31.0, 0.80.0, 0.108.0
- [ ] Complete anchor selection, identity after replacement, full state reporting, inaccessible elements and stalled traversal.
- [x] `list-surfaces` — macOS menus, alerts, sheets, popovers and recovery. Linux and Windows inventory examples. 0.16.0, 0.40.0
- [ ] Verify `open-system-surface`, `invoke_menu`, nested menus and protected surfaces. Linux menu dismissal exceeded 4.5 seconds twice locally in 0.208.0. The hosted test passed. Recheck event timing, including initial samples under load.

### Apps and windows

- [ ] [Default browser](https://github.com/trycua/cua/pull/11548) — Resolve URL-only launches using the OS default, preserving exclusions and confirmation requirements.
- [ ] [Windows lifecycle](https://github.com/trycua/cua/pull/11535) — Verify UIA element lifetime during scrolling and restore the original window state after overlapping foreground guards.
- [ ] [Launch isolation](https://github.com/trycua/cua/pull/11541) — Check Linux child stream isolation, unambiguous terminal selection and recovery from malformed macOS bundle strings.
- [x] `list-apps` — 0.165.0 recovered from a transient invalid ID. Source and installed builds passed the live CLI and MCP deadline comparison.
- [x] `list-apps` and `desktop_list_apps` — 0.165.0 reports invalid process IDs and original row indices before filtering. The unfiltered CLI kept the valid application. Complete filtered inventories retain the existing response.
- [x] `focus-window` and `bring_to_front` — Both 0.164.0 macOS checks passed on fresh windows after initial failures.
- [x] The 0.164.0 paired CLI and MCP minimize, restore and maximize sequence passed on a fresh fixture. The window event check also passed again.
- [x] Minimized inventory — Both drivers returned matching rows before, during and after Ferro minimized and restored a macOS fixture in 0.164.0. The sibling remained unchanged.
- [x] Installed 0.164.0 — Nine embedded inventory checks, embedded window operations and seven placement checks passed.
- [x] Installed 0.164.0 — Reference-driven minimized inventory and window state passed separately. Launch, four surface checks and seven SDK checks passed.
- [x] 0.168.0 fresh macOS fixtures — Focus, front window selection and the embedded action comparison passed on retry. The 11 clipboard checks passed.
- [x] 0.171.0 macOS window state — AppKit reported the expected state through three minimize and restore cycles per driver. The sibling stayed visible. The minimized inventory and embedded window tests passed on fresh fixtures.
- [x] 0.171.0 macOS size — Four CLI cycles and four MCP cycles per driver produced the same width after maximize and resize. The sibling remained unchanged.
- [x] 0.171.0 paired window-state retry — The original CLI and MCP sequence matched exactly, including maximized width and sibling geometry.
- [ ] Recheck focus and foreground detection. The pinned focus and embedded minimize calls failed again, and the witness reported no focused row after a Ferro request. Timing and geometry under load remain open.

- [x] `launch` and `close-app` — Embedded background launch and closing a disposable macOS app. 0.59.0–0.60.0
- [ ] Compare Cua launch and termination, CLI options, failure recovery and other platforms. [Cua #10666](https://github.com/trycua/cua/pull/10666) changes macOS behavior for quiet launches, cold Chromium starts and existing apps. Check foreground restoration and window readiness.
- [x] `list-apps` / `list_apps` — macOS GUI inventory, X11 discovery and filters, Windows inventory and deadline checks. 0.4.0, 0.29.0, 0.66.0, 0.75.0, 0.89.0
- [ ] Compare aliases, helper processes and partial inventories.
- [x] `list-windows` / `list_windows` — Visible, minimized and hidden macOS windows, inventory deadlines on three platforms, unmanaged X11 and macOS Spaces. 0.86.0–0.88.0, 0.90.0, 0.114.0
- [ ] Verify ambiguous titles, stalled native calls, overlays and window diagnostics.
  - Upstream change · [Cua #11585](https://github.com/trycua/cua/pull/11585) requires a safe refusal when WindowServer stalls during a pixel lookup for click, scroll, drag or hover. Distinguish caller deadlines from internal lookup limits.
- [x] 0.209.0 · [Untitled Windows applications](https://github.com/trycua/cua/pull/9855) — PID searches include eligible blank and whitespace-only titles. Global and app-only searches omit them. Owned, tool, minimized and hidden windows were excluded.
- [x] 0.209.0 · Exact handles — Frame requests succeeded for blank and whitespace-only titles and failed for untitled owned and tool windows.
- [x] 0.209.0 · Windows shell exclusions — [72 Windows tests passed](https://github.com/Helms-AI/ferro-desktop/actions/runs/52932807983/job/163879622584). PID listings and exact frame requests excluded mixed-case variants of `WorkerW`, `Shell_TrayWnd` and `Shell_SecondaryTrayWnd`. A similar app class remained accessible. Focus and pointer position were preserved.
- [x] `focus-window` and `bring_to_front` — Exact focus and activation cases on macOS, managed X11 and Windows. 0.96.0–0.98.0, 0.118.0–0.121.0
- [x] `move-window`, `resize-window` / `set_window_frame` — Exact macOS window and frame requests on X11 and Windows. 0.83.0–0.84.0
- [x] `minimize`, `maximize`, `restore` — Exact macOS window IDs. 0.85.0
- [ ] Verify additional selection modes, foreground refusal, replacement, mixed displays, virtual displays and off-screen placement.

### Screens and browsers

- [ ] [Native browser tabs](https://github.com/trycua/cua/pull/11548) — Compare `browser_window_tabs` and `select_browser_tab` on macOS, Windows and Linux across CLI, MCP, SDKs and C ABI 1.3. Check private and excluded windows, session ownership, stale references and time limits.
- [x] 0.212.0 · The [macOS renderer](../src/browser_snapshot.ferro) kept “Edition 12” and “Yesterday” together when either matched in a captured private Chrome tree. “Open” kept “Preview edition” and “Close” omitted a duplicate description. [Seven tests](../ci/test_browser_snapshot.py) cover filtering, order, bounds, Unicode, malformed trees and output limits.
- [x] 0.213.0 · The [private pipe tests](../ci/test_browser_binding.py) reject stale session generations, replaced channels and foreign IDs before reading. Navigation discards the in-flight result. The next read succeeds without reusing the discarded reply.
- [x] 0.213.0 · The [macOS live test](../ci/test_browser_pipe_live.py) read distinct tooltips from same-title Chrome tabs in one disposable window. Closing one returned `browser_binding_stale` and left its sibling readable.
- [x] 0.214.0 · macOS legacy MCP advertised `browser_prepare`. Missing consent, invalid profile requests and conflicting attach options failed before launch. A live isolated Chrome process survived a different client ending the same label. Ending the owner’s session removed its profile and process. Reopening created a distinct profile and stdin closure cleaned it up.
- [x] 0.214.0 · With no client traffic, the browser exited and the temporary profile disappeared after 300.72 seconds. The next `get_session` reported `session_not_started`. [Live lifecycle check](../ci/test_browser_lifecycle_live.py)
- [x] 0.215.0 · macOS MCP rejected malformed browser inputs and an unowned process. A simulated private pipe returned a filtered single-page snapshot and withheld results for multiple pages, tab changes, developer tools and extension pages.
- [x] 0.215.0 · Two simulated reads retained the same opaque IDs and attachment. URL changes during a snapshot discarded the result. Discovery matched the pinned `browser.state` capability, annotations and operation-sensitive `r2` risk.
- [x] 0.215.0 · A live headless Chrome process with a simulated native window kept the same target and tab IDs across three calls. Filtered and unfiltered snapshots preserved “Edition 43” with “Yesterday”. Selecting only the tab returned its ID without a snapshot.
- [x] 0.215.0 · [Live macOS test](../ci/test_browser_state_live.py) passed twice in legacy and text-only MCP. One visible Chrome window returned stable IDs and an accessibility snapshot on refresh. Hidden helper windows, foreign clients, other labels, unknown IDs and a restarted session could not read the page.
- [x] 0.216.0 · [Live headless Chrome](../ci/test_browser_pipe_live.py) returned distinct IDs for same-title tabs. The visible tab retained its ID and “Edition Beta” tooltip. The native window was simulated. Repeated runs sometimes refused the read. See the timing evidence below.
- [x] 0.216.0 · Thirteen binding tests passed. A changed native title invalidates the result. A shortened title needed two matching fragments of at least eight characters each. A simulated reorder and closure preserved the surviving ID, a missing tab was refused and a visibility change during a read discarded the snapshot. Ambiguous titles with no visible page produced unknown activity.
- [x] 0.216.0 · [Native macOS Chrome](../ci/test_browser_state_live.py) opened local Alpha and Beta pages with the same title. Reading the background page by ID returned its own tooltip and left the active tab unchanged. Both pages retained their IDs on refresh.
- [ ] `get_browser_state` — Check intermittent visibility and accessibility timeouts, dialogs, navigation, [tooltip filtering](https://github.com/trycua/cua/pull/11521) and cold two-second reads on each supported platform.
  - **Verified in 0.217.0** — Unique title matches skipped visibility probes. With 35 pages and two matching titles, only those two pages were probed. With 35 identical titles the default snapshot was refused. Three consecutive pairs of headless Chrome checks passed. Earlier deadline failures remain unresolved.
  - **0.218.0** — A missing boolean or exception used to make one candidate look hidden. The initial read now refuses both cases. An exception on the final check also discards the snapshot. Ten additional pairs of headless Chrome checks passed with unchanged deadlines. Intermittent latency remains open.
  - **Viewport reproduction on installed 0.217.0** — An isolated macOS Chrome background tab returned the button “Edition action” with its backend node ID. Its CSS rectangle [16, 80, 120, 32] and unique selector `#edition` were absent. [Cua observation](https://github.com/trycua/cua/blob/535038d222dbaa011cc38985a460b56d8cbaac7c/libs/cua-driver/rust/crates/cua-driver-core/src/browser/observe.rs#L145-L147) joins the accessibility tree with renderer measurements.
  - **0.219.0** — The same control now has its rectangle and selector on active and background tabs. Chrome clipped a partly visible button to 80 CSS pixels. Offscreen controls and duplicate labels received no reference. Ferro matched all five renderer measurements from [pinned Cua](https://github.com/trycua/cua/blob/529243667397abaec5f178035920cc041aed98c6/libs/cua-driver/rust/crates/cua-driver-core/src/browser/view.js) on a private headless page, including a labelled textbox, an open shadow root and a scaled same-origin iframe. Chrome omitted the frame button from the main accessibility tree. Native checks suppressed transparent controls and duplicate labels across frame boundaries. Embedded accessibility trees, complex selectors and other platforms remain open.
- [x] `list-displays` — Single-display macOS CLI, MCP and C comparisons plus X11 and Windows inventory. 0.5.0, 0.41.0–0.42.0
- [x] `get_desktop_state` — Display and pointer metadata on macOS, X11 and Windows. 0.76.0–0.79.0
- [x] `screenshot` — macOS PNG capture and single-display X11 capture. 0.6.0, 0.78.0
- [ ] [Filtered menu bar capture](https://github.com/trycua/cua/pull/11564) — Default `include_menu_bar` to false. Reject a simultaneous window allowlist. On filtered macOS displays, omit the bar when an excluded app could own it or a status item. Check session policy, window captures and other platforms.
- [ ] Verify `parse_visual_regions`, non-primary display IDs, shared-display cropping, capture filters, denial and recovery. Compare [window resizing and alpha handling](https://github.com/trycua/cua/pull/11565) on translucent edges.
- [x] WebKit form submission and link navigation by reference, plus Firefox ESR link and button cases on Linux. 0.8.0, 0.23.0
- [x] 0.172.0 macOS snapshots — AppKit used 32 attribute calls versus 62 scalar calls. WebKit used 81 versus 163. Trees matched through rejected and short batches. Batches excluded field values.
- [x] 0.172.0 text waits — The native wait found the label without requesting expanded state. The web fixture passed the four-second readiness check.
- [x] 0.173.0 browser retries — All 12 cases that failed or errored in the 0.172.0 full suite passed in a single targeted run alongside the five disclosure tests. Inspect the failing operations before assigning causes.
- [x] 0.172.0 checkbox search — CLI and MCP state counts agreed after batching. Check and uncheck both changed the next search result. The native fixture also passed with rejected and short batches.
- [x] 0.172.0 targeted WebKit checks — CLI search, Cua tree output, secure fields, text and window waits, delayed links and checkbox searches passed together three times. Cold-start stability is tracked under window accessibility.
- [x] 0.172.0 text wait deadlines — The delayed native read now returns `TIMEOUT` after one batch. It previously reported success after expiry.
- [x] 0.172.0 WebKit scrolling and standard page feedback passed. Profile focus, value editing and scroll-to also passed.
- [x] 0.173.0 profile feedback — The targeted run passed focus, value editing, scrolling, CLI and MCP highlights and click feedback. Recheck stability in the full run.
- [ ] `browser_prepare` — Verify named profiles, existing-profile consent and revocation, reconnect, delivery modes and cleanup on Windows and Linux.
- [ ] `get_browser_state` — Verify multi-window selection, screenshot regions, coordinate spaces, embedded pages and cross-platform behavior. The installed 0.215.0 legacy live check passed. The text-only fixture saw two visible windows at startup and stopped before requesting state. Verify readiness without guessing which window to read.
- [ ] `browser_cdp` — Check tab ownership, permission boundaries and recovery across supported browsers. Compare Chrome and Safari routes.

### Controls and text

- [x] 0.191.0 scroll delivery — Three AppKit and three WebKit runs passed with a test binary that exits on pointer posting. The binary imported neither the event post nor cursor warp function.
- [ ] Scroll cursor stability — The first 0.191.0 suite detected movement in AppKit. One of three AppKit repeats and one WebKit repeat differed by one point. The cause remains unknown. The second full run detected movement on WebKit. Both scroll tests passed separately afterwards.
- [ ] WebKit scroll cursor stability — In 0.187.0 the cursor differed across a semantic scroll. Three isolated reruns and the unchanged second full suite passed. The cause remains unknown.
- [x] 0.204.0 · macOS CLI and MCP read both same-name WebKit links without navigation. The button returned null. Ten native cases passed, including relative URLs, Unicode, absent values, malformed and oversized data, stale handles, permission denial and timeout.
- [x] 0.204.0 · macOS CLI accepts both forms of `get --timeout-ms`. Missing snapshots return `SNAPSHOT_NOT_FOUND` even with a zero budget. Duplicate, empty and negative values are rejected.
- [x] 0.204.0 · [agent-desktop 8b256fa](https://github.com/vercel-labs/agent-desktop/blob/8b256fa03b012b605d99cb41831a88fcafebfe5f/crates/core/src/commands/get.rs) and Ferro returned the same two link destinations and null for the button on one WebKit page. Neither navigated. Both returned `TIMEOUT` at zero milliseconds and `INVALID_ARGS` at 86,400,001.
- [x] 0.204.0 · macOS tests verified stale identity rejection before the URL read, 65,536 UTF-8 bytes, embedded NUL, five native error records, a delayed permission denial and no further identity reads after expiry.
- [x] 0.204.0 · [Windows](https://github.com/Helms-AI/ferro-desktop/actions/runs/52915136629/job/163821822370) and [Linux](https://github.com/Helms-AI/ferro-desktop/actions/runs/52915136629/job/163821697480) returned `PLATFORM_NOT_SUPPORTED` for a URL read on a valid field. Both logs confirmed `test_form_wait_element` passed.
- [x] Installed 0.204.0 · CLI and MCP link destinations passed on an unchanged rerun. Same-name links returned distinct URLs without navigation.
- [ ] **Working now · Link read timing** — The initial installed CLI read for the second link exceeded the five-second client deadline. The 0.205.0 install failed the link check on both attempts. Verify the shared deadline under load and isolate native calls that can outlast it. Ten installed 0.218.0 reads passed. A stalled app timed out at 177 ms for a 150 ms CLI budget and recovered with the same reference. Delayed identity and URL calls suppressed late results. A delayed window lookup still started a second accessibility read after expiry. The 0.221.0 candidate stops before identity lookup and individual fallback reads after expiry. Both injected delays failed before the change. All 16 native fault tests and 16 related checks passed afterward. Ten fresh CLI reads took 81–103 ms. A native call already running may still finish late.
- [x] Text style range tests · Valid offset and limit flags reach reference lookup. Invalid limits and options on unrelated properties fail. Seven unit tests passed for range bounds, neighboring styles, the 256-run cap, character boundaries, alignment and color conversion.
- [x] macOS AppKit · The CLI matched agent-desktop on two mixed runs, the page ending inside an emoji, the next page, the empty final page and an unsupported button. MCP returned the CLI formatting in the same session and refused the other session.
- [x] 0.205.0 · Native attribute tests covered empty text, plain text, missing counts, permission denial, stale references, timeouts, wrong types and oversized responses. The URL regression passed alongside these checks.
- [x] Installed 0.205.0 · The macOS AppKit mixed-run test passed through the marketplace CLI and MCP. It covered UTF-16 pagination, an empty final page and an unsupported button.
- [x] Linux GTK · AT-SPI returned plain and bold runs for eight Unicode characters. A three-character page starting at the emoji crossed the style boundary. An offset past the end returned an empty final page.
- [x] 0.206.0 candidate · Linux GTK reported 14 pt, `#1234AB`, italic, underline and strikethrough. MCP matched the full CLI page. A field changed to password mode returned `STALE_REF` without its contents. Zero and excessive limits, zero timeout and a timeout above 24 hours were checked.
- [x] Linux GTK · An empty field returned zero characters and no runs. A button without a text interface returned `ACTION_NOT_SUPPORTED`. The existing snapshot still read the field after that error.
- [x] [Hosted Linux](https://github.com/Helms-AI/ferro-desktop/actions/runs/52921386646/job/163842083772) · `test_form_text_styles` passed on the packaged runner. The GTK suite passed 92 tests and skipped 21. Three window checks and two event fault tests passed separately.
- [x] Linux comparison · The installed 0.206.0 CLI matched [agent-desktop at 8b256fa](https://github.com/vercel-labs/agent-desktop/commit/8b256fa03b012b605d99cb41831a88fcafebfe5f) on every field of the complete GTK page, a three-character page from the emoji and the empty final page.
- [x] Installed Linux styles · The same [GTK test](../ci/test_linux.py) that failed with `INVALID_ARGS` on 0.205.0 passed on 0.206.0 via [marketplace 0.125.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.125.0). CLI and MCP returned the same page, including the emoji, both weights and color. Password masking invalidated the reference.
- [x] [Windows RichEdit](https://github.com/Helms-AI/ferro-desktop/actions/runs/52923242330/job/163848282603) · The first implementation separated Alpha and Beta into two runs. Beta reported bold, italic, 14 points and `#1234AB`. The native field remained unchanged.
- [x] Linux fault tests · An early timeout returned no text. Both an expired read and a late success at the second run retained only the first five characters with `truncated` set. A missing second attribute table returned `ACTION_NOT_SUPPORTED`. Each subsequent clean read recovered both runs.
- [x] [Hosted Linux](https://github.com/Helms-AI/ferro-desktop/actions/runs/52928512151/job/163865333977) · All three event and formatting fault tests passed, including recovery. The main Linux suite passed 92 cases with 21 skips.
- [x] [Interrupted formatting reads](https://github.com/Helms-AI/ferro-desktop/actions/runs/52928512151/job/163865503956) · Windows returned `TIMEOUT` before the first run, preserved Alpha on a second-run timeout, rejected the lost control with `STALE_REF` and recovered on the next read. All 69 tests passed. Linux fault checks passed above.
- [x] [Windows source comparison](https://github.com/Helms-AI/ferro-desktop/actions/runs/52925012175/job/163854030335) · Unformatted and mixed RichEdit data matched agent-desktop at `8b256fa`. CLI paging, MCP, unsupported buttons and argument limits passed.
- [x] [Windows classic Edit](https://github.com/Helms-AI/ferro-desktop/actions/runs/52925790787/job/163856589604) · The bounded client matched the source driver on all seven characters of Initial and a partial page. Both RichEdit tests and MCP also passed.
- [x] [Windows formatting and focus](https://github.com/Helms-AI/ferro-desktop/actions/runs/52926470911/job/163858815807) · Restricting the bounded client to text styles passed classic Edit, both RichEdit tests, MCP and both ancestor scroll checks. [Upstream changes](https://github.com/vercel-labs/agent-desktop/compare/433a9ca3624e44ebdd56827e9b5017fb19803a32...8b256fa03b012b605d99cb41831a88fcafebfe5f)

- [x] `click` — macOS background token actions, stale token refusal and reference budgets. 0.8.0, 0.104.0
- [ ] Verify `double-click`, `triple-click`, `right-click`, target selection, repeated delivery and recovery. [Cua #11563](https://github.com/trycua/cua/pull/11563) confirms macOS presses from the target’s label or state. Test unrelated clock and slider changes as negative cases.
- [x] 0.174.0 unfocused write — A 500 ms request now starts at most three 220 ms verification reads, down from 25. One write was attempted. Input stayed private and retry was unsafe. The production unfocused test passed in isolation and the full run.
- [x] `set-value` / `set_value` and `clear` — Windows field replacement, timed editing and unfocused WebKit writes. 0.32.0, 0.105.0, 0.112.0
- [x] `set-value` — Piped field input. 0.106.0
- [x] WebKit field clearing — [Installed 0.220.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.139.0/plugins/ferro-desktop) passed ten fresh [field tests](../tests/test_browser.py) with two clears per launch, including the 90 ms deadline, value and placeholder checks. In a separate macOS fault test built from the same source, a 45 ms old value resolved before the deadline. Persistent old data returned `delivered_unverified` and `retry: unsafe`. Each case issued one write and multiple reads. The original 0.211.0 late result remains a valid outcome when the app does not confirm delivery in time. The independent interaction lock failure occurred before delivery.
- [ ] Compare `type` / `type_text`, protected fields, composition and multi-step value assignment. The 0.204.0 `set-value` feedback retest exceeded ten seconds. Check delayed enablement separately after the missing result on rerun.
- [x] `focus` — Element focus budgets. 0.99.0
- [x] `toggle`, `check`, `uncheck` — Native choice states, redundant presses and checkbox timeouts. [Control tests](#checked-controls-and-distribution) · 0.24.0, 0.33.0, 0.103.0
- [x] 0.211.0 · A 650 ms enablement read with a 500 ms limit previously sent a press. The isolated provider now observes zero presses. Late acknowledgement and uncertain delivery each triggered one press with no replay. A busy private lock timed out in 509 ms without input.
- [x] 0.209.0 · Both WebKit disclosure methods, native triangle, timeout, rejection and three protocol tests passed together before the deadline fix.
- [x] 0.211.0 · macOS disclosure tests passed for CLI, MCP, embedded C, native triangles, slow reads, uncertain delivery and recovery. The disabled-control test passed five times after adjusting the timer.
- [x] `expand` and `collapse` — Disclosure cases on macOS, Windows and Linux, including disabled controls. 0.11.0, 0.35.0, 0.117.0
- [x] 0.173.0 disclosure retries — CLI, MCP, rejection, native triangle and timeout checks passed together. Full-run stability remains open.
- [ ] Verify `select`, toolkit-specific focus and choice handling, and state changes after replacement.
- [x] `scroll-to` and directional `scroll` — Accessibility cases on Linux, Windows and macOS. 0.43.0–0.45.0, 0.47.0, 0.50.0–0.51.0
- [ ] Compare Cua scroll targeting, nested containers and end-of-range behavior. The AppKit pointer position changed during the 0.204.0 retest. Isolate concurrent input before attributing the movement.

### Keyboard and pointer

- [x] `key-down`, `key-up`, `mouse-down` and `mouse-up` — Stateless refusal on macOS, X11 and Windows. 0.147.0, 0.152.0–0.156.0
- [ ] Compare `press` / `press_key`, held input, shortcut policy, release on interruption and live Wayland behavior.
- [x] `mouse-move`, `mouse-click`, `mouse-wheel`, `drag` and `hover` — macOS event construction in recorders. 0.135.0–0.137.0, 0.148.0–0.151.0
- [ ] Verify physical routing, reference endpoints, application response, Cua target IDs and Linux parallel pointers.
- [ ] Compare Wayland focus gating [11477](https://github.com/trycua/cua/pull/11477) and paint wakeups and press verification [11448](https://github.com/trycua/cua/pull/11448).
- [ ] Compare `cursor-overlay`, `get_agent_cursor_state` and `set_agent_cursor` across sessions and displays.

### Notifications and waits

- [x] `list-notifications` and `notification-action` — Synthetic macOS rows, named actions and headless refusals. 0.138.0–0.143.0
- [x] `dismiss-notification` and `dismiss-all-notifications` — Synthetic direct and fallback dismissals, filters and partial failure. 0.139.0, 0.144.0–0.146.0
- [ ] Verify live notification layouts, opening, dismissal effects and transient alerts.
- [x] `wait` — Element and lifecycle waits, synthetic notification waits and concurrent unnamed MCP timers. 0.19.0, 0.36.0–0.38.0, 0.142.0, 0.158.0
- [x] 0.174.0 surface dismissal fixture — Five runs timed out with a fixed delay. Five retries passed after waiting for the second menu read. The full run also passed with the same five-second driver deadline and menu assertions.
- [x] 0.173.0 window and surface events passed together on retry after errors in both preceding full runs.
- [ ] Verify cancellation during desktop actions, mixed blocking calls, disconnect recovery and live timing.

### Clipboard

- [x] `clipboard-get` / `clipboard_read` — Text, file and PNG examples, format selection and X11 privacy checks. 0.55.0–0.58.0, 0.61.0–0.64.0, 0.68.0–0.74.0
- [x] `clipboard-set` / `clipboard_write` — Private macOS text, file and image cases. [Fixture](../ci/test_clipboard.py)
- [x] `clipboard-clear` — X11 clearing. 0.61.0
- [ ] Compare ownership changes, large transfers, cross-format errors and platform-specific writing and clearing.

### Sessions and traces

- [x] `start_session`, `get_session`, `list_sessions` and `end_session` — Cua stdio lifecycle on macOS, Linux and Windows. 0.100.0–0.101.0, 0.110.0–0.111.0, 0.113.0
- [x] `session` — macOS CLI, MCP and embedded lifecycle, isolation and cleanup. 0.124.0, 0.128.0–0.130.0, 0.133.0–0.134.0
- [x] `trace` — Recording, embedded reads, HTML export and cached reference errors on macOS. 0.125.0–0.127.0, 0.131.0
- [x] `status` — macOS session metadata over CLI, MCP and C. 0.15.0, 0.95.0
- [x] 0.172.0 token checks — All 11 passed in the full run, including all seven prior errors across filtered clicks, editing, session isolation, CLI handoff and text-only delivery.
- [x] Installed regression recheck · The six outstanding 0.202.0 cases passed on installed 0.208.0 and 0.209.0. Both covered checkbox discovery, tree budget, initial field snapshot, token label, cross-client retirement and saved image limits. Search and editing also passed.
- [x] 0.202.0 token recheck · All eleven token tests passed in the 0.208.0 and 0.209.0 full and installed runs, including cross-session isolation, label retirement, token actions and cleanup.
- [ ] [Perception installation](https://github.com/trycua/cua/pull/11575) — Verify the next install can start after its predecessor finishes, even if a child process inherited the lock.
- [ ] [Daemon and SDK replies](https://github.com/trycua/cua/pull/11574) — Compare JSON tool results across transports, including images, escaping and errors. Check size limits and ensure an over-nested reply leaves the connection usable.
- [ ] Verify daemon lifecycle, recovery, trace and artifact state, reference ownership and platform-specific isolation.

### Configuration and permissions

- [ ] [Settings preservation](https://github.com/trycua/cua/pull/11529) — Verify concurrent preference updates and file rules for debug images. Check [atomic agent configuration writes](https://github.com/trycua/cua/pull/11541) including permissions and symbolic links.
- [ ] Review [Cua security prompt handling](https://github.com/trycua/cua/pull/11517) with synthetic fixtures. Preserve user approvals and leave real security dialogs untouched.

- [x] `get_config` and `set_config` — macOS defaults and session screenshot limits. 0.159.0–0.160.0
- [x] `get_config` — 0.166.0 treats non-string labels as unnamed reads. CLI tests and paired legacy and text-only MCP comparisons passed. Numeric 42 and the string "42" select different settings.
- [x] `get_config` — In 0.166.0 a non-string label receives `session_ended` after the unnamed session ends. The named session stays available. A fresh connection keeps its own session state.
- [x] `set_config` — 0.167.0 saves the unnamed macOS screenshot limit across connections. Named overrides stay isolated. A one-call override produced PNGs with longest edges of 144, 192 and 144 pixels.
- [x] 0.167.0 settings recovery — Invalid values preserved previous settings. Writes refused foreign databases, corrupt files, unsafe modes, hard links and symlinks. Separate home directories remained isolated.
- [x] Installed 0.168.0 — Five macOS settings and MCP checks passed from marketplace 0.87.0. The local SDK, launch and embedded suites also passed.
- [x] 0.168.0 saved walk limits — Both MCP profiles passed macOS configuration, reset and rejection checks. Twelve live comparisons passed for ordinary, full and filtered reads, including explicit overrides.
- [x] 0.168.0 macOS window trees — Close, zoom and minimize controls matched pinned Cua on subrole, label, enabled state, actions and depth in the test window.
- [x] 0.168.0 settings checks — Offline tests, both MCP profiles, inventory checks in a clean clone and all four window tree tests passed across runs. WebKit required a separate retry.
- [x] 0.169.0 mixed settings — Both MCP profiles matched Cua for shared depth, private screenshot overrides, out-of-range values, resets and ignored nonnumeric sizes. All 20 lifecycle tests passed, including rollback on storage refusal.
- [x] Installed 0.169.0 — Six macOS settings and paired MCP tests passed through marketplace 0.88.0, including mixed updates.
- [x] 0.169.0 local macOS launcher — Five persistence and storage checks plus one paired MCP suite passed. The broader interoperability and lifecycle run passed 51 tests.
- [x] Installed 0.170.0 — Seven macOS checks passed through marketplace 0.89.0, including badge defaults, mixed updates, storage safety and paired MCP.
- [x] 0.170.0 macOS cursor badge settings — Saved modes, validation and resets passed across sessions and connections in both MCP profiles. Rendering is still open.
- [x] Installed 0.189.0 — The tagged marketplace runtime and headers matched the clean installation. Discovery returned 65 default tools. Linux and Windows binaries matched CI.
- [x] Installed 0.188.0 — Marketplace 0.107.0 passed clean installation, header and runtime comparison, 65-tool discovery and 17 tests. Linux and Windows matched the tested binaries.
- [x] Installed 0.187.0 — Marketplace 0.106.0 passed header and runtime comparison, 65-tool discovery and 16 tests including localized name selection. Both platform binaries matched CI.
- [x] Installed 0.186.0 — Marketplace 0.105.0 passed clean installation, 65-tool discovery, two clipboard header checks, eight settings and session checks, six packed app tests and the delayed first-window comparison. Linux and Windows binaries matched CI.
- [x] Installed 0.185.0 — Marketplace 0.104.0 passed clean installation, 65-tool discovery, two clipboard header checks, eight settings and session checks, five packed app tests and the delayed first-window comparison. Linux and Windows binaries matched CI.
- [x] Installed 0.184.0 — Marketplace 0.103.0 passed clean installation, 65-tool discovery, two clipboard header checks, eight settings and session checks and five packed app tests. Linux and Windows binaries matched CI.
- [x] Installed 0.183.0 — Marketplace 0.102.0 passed clean installation, 65-tool discovery, two clipboard header checks, eight settings and session checks and five packed app tests. Linux and Windows binaries matched CI.
- [x] Installed 0.182.0 — Marketplace 0.101.0 passed clean installation, 65-tool discovery, two clipboard header checks eight settings and session checks and four packed app tests. Linux and Windows binaries matched CI.
- [x] Installed 0.181.0 — Marketplace 0.100.0 passed clean installation, 65-tool discovery, two clipboard header checks eight settings and session checks and both packed app tests. Linux and Windows binaries matched CI.
- [x] Installed 0.180.0 — Marketplace 0.99.0 passed clean installation, 65-tool discovery, two clipboard header checks eight settings and session checks and both packed app tests. Linux and Windows binaries matched CI.
- [x] Installed 0.179.0 — Marketplace 0.98.0 passed clean installation, 65-tool discovery, two clipboard header checks eight settings and session checks and both packed app tests. Linux and Windows binaries matched CI.
- [x] Installed 0.178.0 — Marketplace 0.97.0 passed clean installation, 65-tool discovery, two clipboard header checks eight settings and session checks and both packed app tests. Linux and Windows binaries matched CI.
- [x] Installed 0.177.0 — Marketplace 0.96.0 passed clean installation, 65-tool discovery, two clipboard header checks and eight settings and MCP checks. Linux and Windows binaries matched CI.
- [x] Installed 0.176.0 — Marketplace 0.95.0 passed clean installation, 65-tool discovery, two clipboard header checks and eight settings and MCP checks. Linux and Windows binaries matched CI.
- [x] Installed 0.175.0 — JPEG, rejection, PNG and text-only explicit file checks passed.  Marketplace 0.94.0 passed clean installation, 65-tool discovery, two clipboard header checks and eight settings and MCP checks. Linux and Windows binaries matched CI.
- [x] Installed 0.174.0 — Marketplace 0.93.0 passed clean installation, 65-tool discovery, two clipboard header checks and eight settings and MCP checks. Linux and Windows binaries matched CI.
- [x] Installed 0.173.0 — Marketplace 0.92.0 passed clean installation, 65-tool discovery, two clipboard header checks and eight settings and MCP checks. Linux and Windows binaries matched CI.
- [x] Installed 0.172.0 — Marketplace 0.91.0 matched the tested Linux and Windows binaries. The macOS install passed 65-tool discovery, both clipboard header checks and eight settings and MCP tests.
- [x] Installed 0.171.0 — Eight macOS checks passed from marketplace 0.90.0, including image preferences across connections and both MCP profiles.
- [x] 0.171.0 packed image preferences — Both MCP profiles and 22 macOS lifecycle tests passed. Saved JPEG quality, resets and rejected changes matched pinned Cua. Image output remains separate.
- [ ] Check recovery and badge persistence on Windows and Linux.
- [ ] Verify cursor rendering, session labels and visibility on each platform.
- [x] `permissions` / `check_permissions` — Read-only macOS probes. 0.107.0, 0.109.0
- [ ] Verify permission requests, guidance, manifests, lock contention, `screen_lock` cancellation and `active_context` redaction. Check [explicit window requirements](https://github.com/trycua/cua/pull/11522) for `locked_input`, unknown lock state and lock changes between batch steps using simulated states.
- [ ] Verify concurrent Open and Save dialog detection, responsible process scope, connection cache expiry and process ID reuse against [11488](https://github.com/trycua/cua/pull/11488).

### Interfaces and runtime

- [x] `version` — macOS CLI and MCP identity. [Interop tests](../tests/test_interop.py)
- [x] MCP — 4 MiB request boundary and recovery on macOS, Linux X11 and Windows. 0.157.0
- [x] MCP — Eight concurrent duration waits and overload refusal on macOS. 0.158.0
- [x] Embedded clients — C header inventories, macOS native handles and debug callbacks. 0.12.0–0.14.0, 0.122.0–0.123.0, 0.132.0
- [x] 0.178.0 macOS packed apps — Pinned Cua and Ferro listed both fixture windows, identified the front window, selected the app and preserved selection after an invalid PID. Both refused focus by default. A separate Ferro connection started unselected.
- [x] 0.178.0 packed discovery and refusals — The isolated catalog advertised only `apps`. Seven malformed requests and one default-only tool call returned invalid parameters. [Interface inventory](surfaces.md#ferro-packed-mcp)
- [x] 0.178.0 macOS regression — All 228 tests passed together in 293 seconds, including both packed app cases.
- [x] 0.179.0 synthetic macOS Spaces — All six combinations passed. An on-screen window took priority. Unconfirmed and hidden windows stayed out. Multiple unranked windows had no front ID.
- [x] 0.179.0 live macOS windows — The two-window app comparison, invalid packed requests and ordinary Cua window inventory passed together.
- [x] 0.182.0 packed app focus — Pinned Cua and Ferro focused the expected window with an explicit grant. Default denial, invalid flags and rejection of physical input passed.
- [x] 0.182.0 macOS focus-only grant — All 230 tests passed together in 291 seconds.
- [ ] Check packed focus permissions and window activation on Windows and Linux.
- [x] 0.183.0 packed macOS launch — Exact names and bundle IDs reused the running fixture. A fresh bundle opened, a missing identifier failed and a windowless launch left selection empty.
- [x] 0.183.0 launch regression — All 231 macOS tests passed in 294 seconds.
- [x] 0.184.0 packed paths — Ferro and pinned Cua launched a disposable bundle with a space and trailing slash. Ferro rejected eight invalid inputs without exiting.
- [x] 0.184.0 embedded launch — The exact-name API still rejects paths. All four launch tests and five packed app tests passed.
- [x] 0.184.0 launch regression — All 231 macOS tests passed together in 298 seconds.
- [x] 0.185.0 packed macOS launch — A running fixture exposed its first window after two seconds. Pinned Cua and Ferro selected the original PID by bundle ID.
- [x] 0.185.0 focused checks — Five launch tests, five packed app tests and 53 interoperability and session tests passed.
- [x] 0.185.0 regression — All 231 macOS tests passed together in 303 seconds. Linux and Windows passed in PR CI.
- [x] 0.186.0 shared bundle ID — Pinned Cua and Ferro selected an existing process from two running instances of one private bundle. The test accepts either PID.
- [x] 0.186.0 refusal recovery — Both drivers preserved selection after refusing the fixture name. With a third instance at another path, Ferro refused the shared ID and retained the selected PID.
- [x] 0.186.0 focused checks — All six packed app tests and five launch tests passed, including the embedded exact-name API.
- [x] 0.186.0 regression — All 232 local macOS tests passed in 307 seconds. Linux and Windows passed in PR CI.
- [x] Installed duplicate instances — Marketplace 0.105.0 passed shared-ID selection and conflicting-path refusal with selection recovery.
- [x] 0.187.0 localized launch — Pinned Cua and Ferro selected the intended French and Turkish fixtures from a nested app folder. PID files confirmed a decomposed exact name and a unique prefix.
- [x] 0.187.0 ambiguous matches — Exact ties, prefix ties and substring-only matches suggested both fixtures without opening either. Dropping the accent failed on both drivers.
- [x] 0.187.0 language preference — In an isolated Ferro process, French won over Base when the preferred language was `fr-FR`.
- [x] 0.187.0 focused checks — Six launch tests, six packed app tests and 53 interoperability and session checks passed.
- [ ] Localized app names — Compare preferred languages on both drivers and verify suggestion order, duplicate installations and malformed metadata against [pinned Cua](https://github.com/trycua/cua/blob/52924366/libs/cua-driver/rust/crates/cua-driver-core/src/app_names.rs).
- [x] 0.188.0 launch guard — Both [protected host IDs](https://github.com/trycua/cua/blob/52924366/libs/cua-driver/rust/crates/cua-driver-core/src/engine/launch.rs#L36-L39) were refused by uppercase ID, resolved display name and absolute path in the private probe.
- [x] 0.188.0 switch validation — Mixed-case remote-debugging pipe and port switches in a name or path were rejected before the launch recorder. An ordinary control reached the recorder.
- [x] 0.188.0 selection recovery — Pinned Cua and Ferro refused both [debugging switches](https://github.com/trycua/cua/blob/52924366/libs/cua-driver/rust/crates/cua-driver-core/src/launch_guard.rs) and kept the original fixture selected on the same connection.
- [x] 0.188.0 focused checks — All seven launch and seven packed app tests passed. The isolated inventory and session checks passed.
- [x] 0.188.0 regression — All 233 local macOS tests passed in 313 seconds, including WebKit scroll. Linux and Windows passed in PR CI.
- [x] Installed 0.188.0 refused both debugging switches and preserved selection. Host bundle checks used the process-local probe only.
- [x] Packed MCP `apps` · Debugging refusal preserved the selected process on both the pinned Cua and installed 0.208.0 runtimes. The 0.209.0 full run also passed.
- [ ] Packed MCP `apps` — Verify live Space changes, browser hints and other operating systems.
- [ ] Packed MCP `browser` — Compare tab and profile selection, queries, browser steps and image output.
- [x] 0.189.0 packed observation — In a paired test with two private macOS processes, `computer` observed the selected front window, switched to another owned window and refused an ID from the second process. Stop cleared the selection.
- [x] 0.189.0 packed images — Both drivers returned a PNG with numbered controls, an image-only JPEG and a 180-pixel-wide PNG with query results. Invalid quality and image-only queries produced no image.
- [x] 0.189.0 process switch — After binding to a second instance of the same private app, both drivers refused the old window and observed the new one.
- [x] 0.189.0 packed image defaults — Ferro used saved JPEG quality 37, accepted PNG and quality 90 overrides, then returned to the original encoding table. The JPEG header confirmed a 150-pixel width.
- [x] 0.189.0 argument handling — Malformed fields, a supplied PID, duplicate stop flags and unsupported action input were rejected without delivery.
- [x] 0.189.0 focused checks — Ten packed tests, seven launch tests and 53 interoperability and session checks passed. The packed catalog contains exactly `apps` and `computer`.
- [x] 0.189.0 regression — All 236 macOS tests passed in 340 seconds. Linux and Windows passed in PR CI.
- [x] Installed 0.189.0 observation — All 20 checks passed, including packed capture, application switching, image settings and launch behavior.
- [ ] Packed observation — Verify lost targets, cross-session defaults, recovery and compact tree output.
- [x] 0.190.0 packed row actions — Both drivers set a private macOS text field, sent a single click before a missing row and rejected two stale views. The test compared refreshed views and requested, attempted and completed counts.
- [x] 0.190.0 batch validation — Ferro rejected duplicate keys, malformed later actions, injected PIDs and a 13-action batch.
- [x] 0.190.0 lost window — A private button hid its window on press. Ferro retained one completed click, stopped the second and rejected replay. Image-only input and malformed batches delivered nothing.
- [x] 0.190.0 focused tests — All 12 packed, seven launch and 53 session and interoperability tests passed. Clean-clone inventory and session checks passed.
- [x] 0.190.0 isolated retests — Browser snapshot, JPEG capture and both disclosure tests passed unchanged in 10.6 seconds. The first timeout occurred before the browser budget assertions.
- [x] 0.190.0 regression — All 238 macOS tests passed in 307 seconds on the unchanged [#172](https://github.com/Helms-AI/ferro-desktop/pull/172) tree. The cause of the four initial timeouts remains unknown.
- [x] Installed 0.190.0 — All 22 tests passed, including packed edits, single-click delivery, stale views and lost-window receipts.
- [x] 0.200.0 · Named controls in the packed MCP schema — Both click and set advertise the name form. Duplicate, mixed and incorrectly typed selectors were refused.
- [x] 0.200.0 · Packed named clicks and edits — Pinned Cua and Ferro edited a Unicode field, retained a numbered target, preferred an exact button, refused ambiguous prefixes and timed out on a mid-word fragment.
- [x] 0.200.0 · Named control delivery — Paired checks matched requested, attempted, completed and skipped counts for six batches. A stale view and a later blank name each prevented all input.
- [x] 0.201.0 · Packed shorthand parsing — Numeric rows, names and two-item edits reached selection checks. Oversized rows, malformed pairs and duplicate selectors were refused.
- [x] 0.201.0 · Packed shorthand delivery — Both drivers applied bare numeric and named clicks and two-item edits. Quoted numeric and bracketed selectors stopped both batches before input.
- [ ] Check lookup on other platforms, points, typing, late control appearance and display-only labels.
- [ ] Compare activation, additional action types, full receipts and replay behavior with Cua.
- [x] 0.191.0 packed window waits — On a stable private macOS window both drivers waited at least 350 ms when requested and 1500 ms by default. Both rejected 3001 ms before clicking.
- [x] 0.191.0 updated bounds — A private button moved the window by 24 points. Both drivers returned changed window listings and a fresh view. Ferro returned before its 3000 ms limit.
- [x] 0.191.0 focused tests — 14 packed, seven launch and 53 interoperability and session tests passed. The clean clone passed inventory and session checks.
- [ ] Packed window waits — Three paired runs returned updated bounds. Pinned Cua took 3.33–3.36 seconds and Ferro took 0.68–0.73 seconds. Verify event timing and transient changes.
- [x] 0.192.0 change waits — Both drivers returned the delayed button title before a 3000 ms deadline after one click, with `wait_for: change` or `wait_ms` alone. Changing the requested image from JPEG to PNG on a stable fixture took at least 350 ms as requested.
- [x] Installed 0.191.0 — All 24 tests passed. They include stable window deadlines, changed bounds, click delivery, recovery and launch behavior.
- [x] 0.192.0 focused checks — 16 packed tests, seven launch tests, 53 session and interoperability tests, clean-clone inventory and session checks and the Windows object build passed.
- [x] 0.192.0 change regression — Both wait forms passed in the full suite. Four isolated scroll reruns passed. Cursor movement was also observed during both two-second intervals without a driver. The original cause remains unresolved.
- [x] Installed 0.192.0 — All 26 tests passed, including explicit and implicit repaint waits.
- [x] 0.193.0 action receipts — Paired macOS tests verified view and window identity, action names, per-step timing, success, unattempted counts, stop and stale requests. The fixture text and button title stayed out of the timeline.
- [x] 0.193.0 wait receipts — Both drivers recorded movement timing and sampled repaint history. A refused 3001 ms wait invalidated the view. A replay sent no click.
- [x] 0.193.0 lost view and modern MCP — Ferro retained completed steps when refresh failed. The modern stop response contains both server information and the receipt under one metadata key.
- [x] 0.193.0 focused regression — All 18 packed tests, seven launch tests and 53 session and interoperability checks passed. Inventory and session checks passed in a clean clone.
- [x] 0.193.0 receipt regression — The new receipt cases passed in the full suite. The separate JPEG case timed out.
- [x] Installed 0.193.0 receipts — All 28 packed and launch checks passed, including standard and modern MCP.
- [x] 0.194.0 progress tokens — Both drivers echoed a quoted Unicode string and a negative integer. Failed first lookups emitted a failure event. No event was emitted for a skipped step, stale request, fractional token or absent token.
- [x] 0.194.0 progress order — Both drivers sent steps 1 and 2 with integer token zero before the final two-action receipt. The fixture received exactly one click. Ferro rejected duplicate progress tokens.
- [x] 0.194.0 focused checks — 21 packed tests, seven launch tests and 53 session and interoperability checks passed. A clean clone passed inventory and session checks.
- [x] 0.194.0 regression — The packed progress cases passed in the full macOS run. Only the five-second window JPEG deadline failed (246 of 247 passed).
- [x] Installed 0.194.0 from marketplace 0.113.0 — The runtime reported the expected version and 65 default tools. The tagged headers and binaries matched.
- [x] Installed 0.194.0 progress notifications — All 31 checks passed, including event order, failed and skipped steps, settings and launch.
- [x] 0.195.0 packed text expectations — On macOS both drivers matched trimmed mixed-case text, clicked the observed row once, then found delayed text. A literal pipe missed and prevented the next click.
- [x] 0.195.0 expectation safeguards — A blank final expectation prevented the first click. Both drivers found text after an image-only view and rejected stale replay.
- [x] 0.195.0 focused checks — 22 packed tests, seven launch tests, 53 interoperability and session checks, the Windows object build and two clean-clone checks passed.
- [x] 0.195.0 text regressions — The new case passed in the full suite. Only JPEG capture timed out (247 of 248 passed).
- [x] Installed 0.195.0 from marketplace 0.114.0 — The runtime reported the expected version and 65 default tools. The tagged headers and binaries matched.
- [x] Installed 0.195.0 text expectations — All 32 checks passed, including delayed text, image-only reads and refusal before input.
- [ ] Compare long native reads, Unicode boundaries, event wakeups and the shared batch deadline.
- [ ] Compare cancellation during dispatch, missing receipts and continuous preview history.
- [ ] Packed MCP `computer` — Compare transient camera updates, replay and detailed receipts.
- [x] 0.175.0 macOS `get_window_state` — CLI and MCP JPEG output matched the pinned decoder’s dimensions and MIME type. Quality defaults to 85. JPEG omits the capture ID. PNG remains the default.
- [x] 0.175.0 capture regressions — All 15 capture cases, both embedded headers and text-only delivery passed. Three more paired Cua runs passed after one incomplete response.
- [x] 0.196.0 timeout reproduction — A CLI control took 87 ms. After one, nine or 44 successful MCP captures, a separate CLI process timed out with MCP open. Closing MCP helped only in the one-capture case.
- [x] Local macOS capture comparison — Eight serial CLI reads passed. A concurrent read failed after MCP captured the same fixture. Seven system-tool reads returned the correct window in 150–209 ms. The candidate passed 17 capture checks, including helper opt-out. An earlier run failed one JPEG read.
- [x] 0.197.0 local concurrent capture — A CLI JPEG read between two MCP reads of the same fixture returned the correct window. The private directory was removed. With `CUA_DRIVER_DISABLE_SCREENCAPTURE=1`, the CLI launched no helper.
- [x] 0.197.0 focused checks — 17 capture, 23 packed, seven launch, 53 session and interoperability, two clean-clone checks and Windows object compilation passed.
- [x] 0.197.0 capture regression — All 17 capture cases passed within the full run, including JPEG, file delivery, the concurrent CLI read and the opt-out.
- [x] 0.197.0 full macOS regression — All 251 tests passed in 385 seconds, including the window JPEG deadline and the packed repaint case.
- [x] Installed 0.197.0 from marketplace 0.116.0 — Runtime and headers matched the tag. The handshake found 65 tools.
- [x] Installed 0.197.0 concurrent CLI — The CLI read between MCP requests returned the right window and removed its temporary directory.
- [x] Installed 0.197.0 retests — Five native checks and four launcher checks passed, including the corrected sRGB fixture and capture opt-out after launcher startup.
- [x] 0.199.0 simultaneous macOS clients — Default and legacy MCP both timed out before the fix. Both delivered JPEGs within five seconds with the fix.
- [x] 0.200.0 · Deferred macOS window — The fixture announced readiness with its window hidden. It now waits for its exact on-screen window, owner and layer. The deferred compact read preserved bounds and the Sections child.
- [x] 0.200.0 · Compact snapshot window lookup — All 19 shape, condition and event tests passed, including the original compact bounds case and deferred-window case.
- [ ] Investigate intermittent CLI JPEG failure. It and the compact snapshot failed in 0.198.0 (250 of 252 passed) and passed unchanged on immediate rerun.
- [x] 0.199.0 macOS checks — 18 capture, 24 packed-app and seven launch tests passed. All 18 capture cases passed again in the full suite. The clean checkout also passed live inventory and session checks.
- [x] Installed 0.199.0 from marketplace 0.118.0 — The clean install matched the tagged runtime and headers and listed 65 tools. All 253 tests passed in the source checkout.
- [x] Installed 0.199.0 MCP window capture deadline — Concurrent default and legacy clients, JPEG, opt-out and session overrides passed.
- [x] 0.200.0 · Stalled first capture — An isolated delayed helper reproduced the saved-size failure. The fix recovered within the original budget. The old installed case passed three unchanged reruns.
- [ ] Investigate intermittent text-only MCP output. One of 31 focused 0.200.0 checks lacked the explicit screenshot path. All eight immediate repeats passed with an added error assertion.
- [x] 0.201.0 · File, inline, JPEG and multi-client capture passed in the full run.
- [ ] Session image limits — The 0.201.0 suite reported another error. Three reads in one legacy MCP connection exceeded five seconds in the full suite. The unchanged rerun passed. In ten diagnostic reruns all 30 images passed, with a maximum helper time of 588 ms. The installed check passed. Investigate latency across repeated requests. Installed 0.204.0 failed again on rerun. The installed 0.205.0 session and saved-image checks failed initially and passed unchanged on rerun. Installed 0.219.0 passed ten independent connections with three private fixture captures each. Each batch took 408–532 ms including process startup. A diagnostic 0.220.0 build delayed each capture by 1.65 s. The five-second batch timed out. Reading each reply on one connection took 1.871, 2.049 and 2.044 s (5.97 s including configuration), with correct session sizes and colors. The shared test timer can fail even when each request succeeds. The earlier delay and separate saved-image failure remain unexplained.
- [x] Installed 0.201.0 · Packed shorthand parsing and delivery, image defaults, progress, session image limits and text-only file output passed.
- [ ] Installed 0.201.0 window capture — Both CLI file destination and legacy MCP default tree capture refused the fixture window. Both passed three unchanged reruns each. Check ownership and capture timing. Concurrent window capture also failed on the installed 0.204.0 rerun.
- [x] Installed 0.203.0 · 65 of 74 passed in the first run. All nine failures passed unchanged in the isolated rerun. Full-run timing remains open.
- [x] Installed 0.204.0 from [marketplace 0.123.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.123.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.205.0 from [marketplace 0.124.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.124.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] 0.209.0 · All 264 full-suite macOS tests passed in 479.243 seconds, including profile feedback and both disclosure methods.
- [x] 0.210.0 isolated reruns · The two disclosure calls and profile glow passed. Installed field clearing, unfocused editing and JPEG capture also recovered. The full runs still had three failures each.
- [x] 0.211.0 isolated source reruns · WebKit search, explicit file capture and both token tests passed together in 19.736 seconds. Profile feedback and both disclosure tests passed in the full run.
- [x] 0.212.0 isolated reruns · All nine WebKit cases and the MCP disclosure test recovered. Four capture methods and both scroll methods still failed. The two client modes failed separately in the same capture test.
- [x] 0.213.0 isolated reruns · Session image limits, token editing and the installed unfocused field case passed unchanged.
- [ ] macOS regression checks — Resolve recurring failures in the full suite and installed runtime without extending deadlines.
  - 0.215.0 macOS · 263 of 264 source tests passed. Text-only file output reported that the fixture window could not be captured.
  - 0.214.0 macOS · All 12 source methods passed unchanged on rerun in 76.063 seconds, covering WebKit, image capture, disclosure and profile feedback. Installed JPEG capture also recovered after 77 of 78 passed initially. The full suite still needs a stable run.
  - 0.213.0 macOS · 261 of 264 source tests and 75 of 78 installed tests passed on the first run. WebKit scrolling still timed out in isolation. Installed stdin delivery and clearing the field also timed out on retry.
  - Installed 0.212.0 · 71 of 78 macOS checks passed. Reproduce five failures in window capture, default tree images, explicit text-only paths, JPEG and MCP clients, plus errors in both saved and session image limits.
  - Earlier runs · Resolve the 31 full-suite failures and eight installed failures still present after the 0.206.0 reruns. The installed failures include two window refusals, a missing JPEG path, a saved image limit, three browser timeouts and a cross-label token error. The 0.207.0 full run still had 15 distinct failures. Nine token tests failed during browser setup. Recheck against newer builds without extending deadlines.
- [x] Installed 0.206.0 from [marketplace 0.125.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.125.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.207.0 from [marketplace 0.126.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.126.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.208.0 · All 78 macOS checks passed in 282.180 seconds, including the eleven token cases.
- [x] Installed 0.208.0 from [marketplace 0.127.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.127.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.209.0 from [marketplace 0.128.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.128.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.210.0 from [marketplace 0.129.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.129.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.211.0 from [marketplace 0.130.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.130.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.212.0 from [marketplace 0.131.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.131.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.213.0 from [marketplace 0.132.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.132.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.214.0 from [marketplace 0.133.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.133.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.215.0 from [marketplace 0.134.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.134.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.203.0 from [marketplace 0.122.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.122.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.202.0 from [marketplace 0.121.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.121.0) — Verified runtime, headers, tested binaries and discovery of 65 MCP tools.
- [x] Installed 0.201.0 from [marketplace 0.120.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.120.0) — Runtime and headers matched the tag. Linux and Windows matched the tested binaries. MCP listed 65 tools.
- [x] Installed 0.200.0 from marketplace 0.119.0 — Runtime, headers and CI artifacts matched. MCP listed 65 tools.
- [x] Saved image size — 0.200.0 passed the saved-size case in both the full run and the clean marketplace install. The earlier 0.199.0 failure remains unexplained.
- [x] Installed 0.200.0 packed controls — Both image defaults and multi-step progress passed on rerun after pinned Cua timed out on the first attempt.
- [x] Installed 0.200.0 capture — All 18 tests passed, including the legacy session limits, CLI JPEG and explicit text-only file output.

Capture history — The installed 0.197.0 suite passed 47 of 50. The CLI JPEG succeeded, then the default MCP JPEG request timed out. One intervening run failed file output during a rebuild. The five-second JPEG test failed in both the 0.195.0 and 0.196.0 suites. The same test passed alone on 0.194.0 after timing out in the full suite. A 0.193.0 capture stalled before encoding. All 93 main-thread samples were waiting for ScreenCaptureKit. Four immediate repeats took 91–113 ms. In the 0.191.0 repeat suite a CLI window capture exceeded five seconds. All three isolated JPEG runs passed. The same timeout occurred in 0.190.0.
- [x] 0.196.0 lossless repaint detection — Three paired macOS runs detected a tiny color change with identical JPEG scan data. The next still interval reported zero new frames.
- [x] 0.196.0 focused checks — 23 packed tests, seven launch tests, 53 interoperability and session checks, the Windows object build and two clean-clone checks passed.
- [x] 0.196.0 repaint regression — The subtle change and still interval passed in the full suite. Only the separate JPEG capture timed out (248 of 249 passed).
- [x] Installed 0.196.0 from marketplace 0.115.0 — Runtime and headers matched the tag. The handshake found 65 tools.
- [x] Installed 0.196.0 repaint and progress retests — After an initial 31 of 33, the progress case and three paired repaint runs passed with the same binary and an isolated sRGB window. See [fixture evidence](#01980--packed-image-defaults).
- [x] 0.198.0 packed image defaults — Paired macOS checks verified JPEG and PNG signatures, 150 and 175 pixel widths, distinct quality 37 and 91 quantization tables and one-call overrides.
- [x] 0.198.0 settings isolation — Both drivers kept the original settings after another client changed them, including after stop and reselection. A fresh connection picked up the new format and quality.
- [x] 0.198.0 focused checks — 24 packed, seven launch, 53 session and interoperability, two clean-clone checks and Windows object compilation passed.
- [x] 0.198.0 settings and repaint regressions — Both passed in the macOS suite and all five CI checks passed on #180.
- [x] Installed 0.198.0 from marketplace 0.117.0 — Runtime and headers matched the tag. The handshake found 65 tools.
- [x] Installed 0.198.0 packed image defaults and overrides — All 34 installed checks passed, including the paired connection test for format, quality, dimensions, overrides and isolation across clients.
- [ ] [Python SDK transfers](https://github.com/trycua/cua/pull/11570) — Verify empty and large binary payloads, byte fidelity, ownership and failure recovery across the native boundary. [Bulk writes](https://github.com/trycua/cua/pull/11573) also need mixed text and byte writes across buffer growth, stable wire bytes and bounded per-call overhead.
- [ ] Verify global flags, cross-platform identity, legacy MCP behavior, embedded host lifecycle and remaining [native methods](native-methods.md).
- [ ] Compare `skills`, stale skill detection, upgrades and CLI reporting [11483](https://github.com/trycua/cua/pull/11483).
- [ ] Compare `sandbox`, `batch`, multi-step failure handling and isolation.

## Current evidence

**Functional parity remains open for both products.** Last checked December 31.

- **Published and verified** — [0.137.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.137.0) is the latest downloaded archive with a verified checksum.
- **Marketplace** — [0.139.0](https://github.com/Helms-AI/ferro-marketplace/tree/v0.139.0) carries 0.220.0 via [#293](https://github.com/Helms-AI/ferro-marketplace/pull/293) and [#294](https://github.com/Helms-AI/ferro-marketplace/pull/294). The clean installation matched the tagged runtime and headers. Windows and Linux binaries matched CI.
- **Merged on main** — [#119](https://github.com/Helms-AI/ferro-desktop/pull/119) through [#203](https://github.com/Helms-AI/ferro-desktop/pull/203) merged in order after required checks. The newest runtime on main is 0.220.0.
- **Verification in progress** — [0.220.0 packaging](https://github.com/Helms-AI/ferro-desktop/actions/runs/52964336651) passed. A clean Codex install exposed 65 default tools and passed three preparation checks, two native Chrome checks and ten cold WebKit checkbox runs. [Desktop #204](https://github.com/Helms-AI/ferro-desktop/pull/204) addresses late reads.
- **Still to verify** — [agent-desktop CLI](#agent-desktop-cli), [Cua Driver SDK](#cua-driver-portable-sdk), [additional Cua behavior](#additional-cua-surfaces-to-qualify) and [platform-specific methods](native-methods.md). Each unchecked row needs evidence for all applicable environments and failure paths.

Version headings identify when a behavior was introduced. Several changes
can ship together. The [checksum table](#package-verification) records
published archives separately from development results.

| Version | Verified behavior and release status | Open checks and retests |
| --- | --- | --- |
| [0.122.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.122.0) | Published via marketplace 0.70.0. Installed macOS native handle, field and foreground checks passed. | Broader application and permission coverage |
| [0.123.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.123.0) | Published via 0.71.0. Installed focus, choice and disclosure tests passed. | Pinned window minimization failed twice before passing on a fresh fixture. |
| [0.129.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.129.0) | Published via 0.72.0. Includes 0.124.0–0.128.0. Installed CLI, C and MCP session checks passed. | An initial focus comparison chose the other fixture window. All 13 placement tests passed on a new fixture. Cause remains open. |
| [0.130.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.130.0) | Published via marketplace 0.73.0. Installed session, foreground and SDK checks passed. MCP lifecycle and trace tools merged in [#111](https://github.com/Helms-AI/ferro-desktop/pull/111). Hosted checks passed. | Global cursor changes affected AppKit, WebKit and pointer metadata tests. All five scroll tests passed with system posting disabled. The last full run passed 199 of 200. All six affected checks passed on the unchanged release binary in a separate run. Installed placement had foreground failures in both products, then pinned minimize and focus errors. All four affected tests passed on fresh windows. |
| [0.131.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.131.0) | Published and verified. Installed references and cross-process sessions passed. Cached reference errors merged in [#112](https://github.com/Helms-AI/ferro-desktop/pull/112). All 200 macOS tests and hosted checks passed. Marketplace 0.74.0 shipped via [#146](https://github.com/Helms-AI/ferro-marketplace/pull/146). Installed discovery returned 51 tools. [#145](https://github.com/Helms-AI/ferro-marketplace/pull/145) matches both hosted binaries. | An initial pinned SDK field focus observation disagreed with its receipt. All six embedded inventory tests passed on fresh fixtures. The pinned Linux 90 ms click test omitted last_report once and passed on a fresh X11 display. The installed traversal deadline comparison observed 2 ms on the pin and 0 ms on Ferro, then passed unchanged. |
| [0.132.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.132.0) | Published and verified. Snapshot logging callbacks merged in [#113](https://github.com/Helms-AI/ferro-desktop/pull/113). Marketplace 0.75.0 shipped via [#148](https://github.com/Helms-AI/ferro-marketplace/pull/148). Main checks passed and [marketplace #147](https://github.com/Helms-AI/ferro-marketplace/pull/147) merged with both hosted binaries verified. | The macOS run passed 198 of 200. Browser set-value timed out and a navigation click returned STALE_REF. All 27 browser tests passed on fresh fixtures. Installed discovery returned 51 tools. All 32 Linux checks plus display, filter, app and placement comparisons passed. Installed callback checks passed. Direct activation failed once and passed on fresh windows. All seven installed SDK checks passed. The remaining installed macOS session and foreground checks passed. |
| 0.133.0–0.134.0 | Merged [#114](https://github.com/Helms-AI/ferro-desktop/pull/114) with [#115](https://github.com/Helms-AI/ferro-desktop/pull/115). Cleanup tests cover ended runs and live commands without tracing. The pinned library failed minimization once. A fresh comparison passed. The full macOS run passed 199 of 200. The AppKit scroll test observed a changed global pointer. | All six unchanged scroll and metadata checks passed with an idle cursor. Marketplace 0.76.0 shipped via [#150](https://github.com/Helms-AI/ferro-marketplace/pull/150). Installed discovery returned 52 tools and all 32 Linux checks passed. Installed MCP cleanup protected an ended session with a running CLI wait, removed its inactive sibling and removed the first session exactly once after normal completion. Both tracing modes passed. Installed SDK checks passed. See the deadline comparison below. Installed CLI, window scope, C snapshot, action and wait session checks passed. [0.134.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.134.0) includes 0.133.0. The downloaded release matched the verified archive. |
| [0.135.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.135.0) | Published and verified after download. Moves and clicks merged in [#116](https://github.com/Helms-AI/ferro-desktop/pull/116) after 200 macOS tests and hosted checks passed. Marketplace [#151](https://github.com/Helms-AI/ferro-marketplace/pull/151) merged after both hosted binaries matched. Marketplace 0.77.0 shipped via [#152](https://github.com/Helms-AI/ferro-marketplace/pull/152). Installed discovery returned 52 tools. All 32 Linux tests and display, filter, app and placement checks passed. Installed session, foreground and 12 additional macOS checks passed. | During installed 0.135.0 checks the pin failed to minimize a window. The complete window state comparison passed on fresh windows, followed by launch, surface and seven SDK checks. |
| [0.136.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.136.0) | Published and verified after download. Wheel input merged in [#117](https://github.com/Helms-AI/ferro-desktop/pull/117) after all 200 macOS tests and hosted checks passed. Both hosted binaries matched the merged [marketplace #153](https://github.com/Helms-AI/ferro-marketplace/pull/153). Marketplace 0.78.0 shipped via [#154](https://github.com/Helms-AI/ferro-marketplace/pull/154). Installed discovery returned 52 tools. All 32 Linux tests plus display, app, filter and placement checks passed. Installed sessions, foreground, SDK and 12 additional macOS checks passed. | In 0.136.0 the pinned field focus receipt disagreed with readback. All eight inventory tests passed on fresh windows. Installed 0.136.0 focus and minimize checks failed. Minimize passed on fresh windows. Three focus retests returned no focused window in the pinned inventory. One followed a correct Ferro receipt, another a correct pinned MCP receipt within 0.2 seconds of desktop input. The unchanged focus test passed after 15 seconds of inactivity. Cause unresolved. |
| [0.137.0](https://github.com/Helms-AI/ferro-desktop/releases/tag/v0.137.0) | Published and downloaded with a matching checksum. Installed SDK, session, text-only and 12 additional tests passed. Drag sequences passed in the recorder. [#118](https://github.com/Helms-AI/ferro-desktop/pull/118) merged after all 200 macOS tests and hosted checks passed. | In 0.137.0 the pin failed to focus a window by title. The unchanged comparison passed on fresh windows. Marketplace [#155](https://github.com/Helms-AI/ferro-marketplace/pull/155) matched both hosted binaries and [#156](https://github.com/Helms-AI/ferro-marketplace/pull/156) shipped 0.79.0. Installed discovery returned 52 tools. All 32 Linux checks and additional display, app, filter and placement comparisons passed. The pinned native field check passed on a fresh fixture after a focus mismatch. Ferro then failed one immediate focused-window readback. Fresh fixtures passed the original focus assertions and all 13 placement checks. Physical delivery and recovery remain open. |
| 0.138.0 installed macOS window checks | The original minimize and focus assertions passed on fresh windows. The final trace confirmed six CLI and MCP selections for each driver. | The pin failed minimize and Ferro failed focus. A first focus retry had no focused row. The next lacked a data field for a Ferro MCP title lookup. Focus reliability under load remains open. Twelve interaction tests, session lifecycle, launch, snapshot and wait checks passed. A pinned Cua ambiguous-window readback changed focus. The installed action test failed on the pin and returned STALE_REF on Ferro. A second installed run passed the Ferro action case but the pin failed its snapshot and Ferro had focus readback errors. Reliable retesting remains open. |
| 0.138.0–0.140.0 | C notification validation, headless dismissal denial and synthetic action checks passed. [#119](https://github.com/Helms-AI/ferro-desktop/pull/119) merged after hosted checks passed. Marketplace [#158](https://github.com/Helms-AI/ferro-marketplace/pull/158) merged with matching Windows and Linux binaries. [#159](https://github.com/Helms-AI/ferro-marketplace/pull/159) shipped 0.80.0. Installed macOS discovery listed 52 tools, all nine installed embedded comparisons passed and 32 Linux checks passed alongside display, filter, app, metadata and placement comparisons. One AppKit snapshot failed in the 200-test run. All six unchanged scroll and pointer checks passed on fresh fixtures. The first 0.138.0 focus comparison lacked a data field. A fresh comparison passed after an idle interval. All 89 agent-desktop and 15 Cua Driver pinned C names export on macOS arm64. | Verify actual effects, permissions and lifetime. Symbol counts alone do not establish parity. |
| 0.141.0–0.146.0 | Synthetic notification listing, waits, named actions, single and bulk dismissal passed across CLI and MCP. The recorder uses an isolated interaction database. Local Linux suites passed through 0.158.0 with retests. The pin timed out during expand in 0.157.0 and during focus and set-value in 0.158.0. Unchanged isolated comparisons passed, followed by ten Firefox tests on each build. | The exact wait schema test omitted notification. The correction passed on 0.142.0–0.147.0 locally and through 0.146.0 in CI. The Windows menu timeout passed on the updated branch. Recheck dependent branch merges against the latest main revision before shipping. Live alerts and focus restoration remain open. |
| [0.147.0](https://github.com/Helms-AI/ferro-desktop/pull/128) | macOS CLI and MCP stateless mouse hold refusals passed in the recorder. Both input schemas match the pin. | Linux X11 follows in 0.152.0. Windows follows in 0.153.0. Real Wayland checks remain open. |
| [0.148.0](https://github.com/Helms-AI/ferro-desktop/pull/129) | The macOS CLI and MCP recorder confirmed a shifted right double click. The MCP input schema matches the pinned tool. All 22 local interoperability tests passed. | Delivery to a real application, cancellation and cross-platform behavior remain open. |
| [0.149.0](https://github.com/Helms-AI/ferro-desktop/pull/130) | The wheel schema matches the pin. CLI and MCP default vertical and modified horizontal sequences passed in the recorder. | The pinned Windows Edge client reported a field readback mismatch on the first run. The same commit passed the Windows job on retry. Verify real application scroll response and other platforms. |
| [0.150.0](https://github.com/Helms-AI/ferro-desktop/pull/131) | CLI and MCP coordinate drags, timing refusals and interrupted release passed in the macOS recorder. | Element references, wait scope, live delivery and other platforms remain open. |
| [0.151.0](https://github.com/Helms-AI/ferro-desktop/pull/132) | A Windows form-wait timeout in the pinned driver passed on the same revision after rerunning CI. Coordinate hover passed five headless policy cases and verified final position in the CLI and MCP recorder. | Reference targets, live application effects and other platforms remain open. |
| [0.152.0](https://github.com/Helms-AI/ferro-desktop/pull/133) | Linux X11 mouse hold refusals passed for CLI and MCP. The fixture state remained unchanged, including with a stale Wayland socket. | Windows follows in 0.153.0. Live Wayland remains open. |
| [0.153.0](https://github.com/Helms-AI/ferro-desktop/pull/134) | The Windows regression reproduced missing MCP tools and CLI exit 2 instead of 1 in [CI](https://github.com/Helms-AI/ferro-desktop/actions/runs/52780515335). | All CI checks passed, including three focused Linux tests and the hosted [Windows job](https://github.com/Helms-AI/ferro-desktop/actions/runs/52782240725) on 46b7e9f. Full release verification remains open. |
| [0.154.0](https://github.com/Helms-AI/ferro-desktop/pull/135) | On macOS, 52 CLI and 52 MCP keyboard hold refusals matched the pin, including disposition and recovery. Both input schemas match. The package test still expected 62 tools after both names were added. With the count corrected to 64, all three package tests passed locally, retaining name and uniqueness checks. | The corrected 0.154.0 and 0.155.0 branches passed CI. Windows follows in 0.156.0. |
| [0.155.0](https://github.com/Helms-AI/ferro-desktop/pull/136) | All 20 X11 CLI comparisons matched the pin. Ferro MCP returned the same results. The fixture state remained unchanged. Offline help listed 36 tools. | Live Wayland and Windows remain open. |
| [0.156.0](https://github.com/Helms-AI/ferro-desktop/pull/137) | The Windows runner reproduced both missing keyboard tools, CLI exit 2 and unavailable help. The Windows object now compiles. | All hosted checks passed, including 24 paired keyboard cases. Live Wayland remains open. |
| [0.157.0](https://github.com/Helms-AI/ferro-desktop/pull/138) | macOS and X11 passed standard MCP framing checks. The macOS comparison matched the pin at 4 MiB, one byte over and a final unterminated ping. | Hosted checks passed on all three platforms. Cua profiles are separate. |
| [0.158.0](https://github.com/Helms-AI/ferro-desktop/pull/139) | Unnamed standard MCP duration waits matched the pinned eight-call limit on macOS. Six focused Linux tests passed. | Hosted Windows passed. Other long-running calls can still block the reader. |
| [0.159.0](https://github.com/Helms-AI/ferro-desktop/pull/140) | Cua configuration reads passed on macOS. The 275-button WebKit fixture now stops at 250 nodes by default and exposes the final button with an explicit 2,000-node budget. A filtered query also reached button 275 after fixing the default search limit. | On Linux the agent-desktop pin missed last_report at 90 ms. That check passed on retry. Pinned focus and set-value still timed out in form comparisons. Cursor settings differ. Saved settings and other platforms remain open. |
| [0.160.0](https://github.com/Helms-AI/ferro-desktop/pull/141) | Session screenshot limits matched Cua in isolated legacy and text-only calls on macOS. | Decoded fixture images passed at 128 pixels, with a 160-pixel override and a larger sibling capture. The write schema only exposes the dimension and session. |
| [0.161.0](https://github.com/Helms-AI/ferro-desktop/pull/142) | macOS CLI and paired MCP query limits passed. A one-match search found button 275 and a separate CLI process resolved its reference. Hosted checks passed. | Initial default-timeout comparisons returned partial trees under load. The unchanged baseline passed on retest. Cross-platform parity remains open. |
| [0.162.0](https://github.com/Helms-AI/ferro-desktop/pull/143) | Paired macOS MCP reads passed for both full_output values. The pin keeps both trees and omits tree_format even with a format override. A small CLI fixture passed all three overrides. Hosted checks passed. Local offline checks and Windows object compilation passed. | Initial Ferro output included an extra field. The corrected CLI build timed out under load on setup and then on the baseline read. Both the original CLI and paired MCP checks passed on fresh fixtures with unchanged deadlines. Additional diagnostics remain open. |
| [0.163.0](https://github.com/Helms-AI/ferro-desktop/pull/144) | Eight macOS full-output checks matched the pinned roles, visited and pending counts, and stop reasons. | Two existing queries returned partial trees, a large CLI read timed out and a cross-process check returned STALE_REF. The reference passed on a fresh fixture. Overall regression checks remain open. |
| 0.164.0 | Verbose Cua reads preserve format and node limits in seven tree tests. MCP parsing passed in three modes. | Native and WebKit comparisons passed at limits 1 and 3. Broader browser comparison passed on rerun after timeouts and missing observations. |
| 0.165.0 | A synthetic invalid PID and a zero PID produced partial CLI and MCP results. | Mixed records and live deadlines passed. Other invalid fields and process churn remain open. |
| 0.166.0 | Configuration read label comparisons passed on macOS. | Ended and fresh connections passed. See 0.167.0 for persisted defaults. |
| 0.167.0 | Saved screenshot limits passed across processes on macOS. A named override stayed private. | Storage failure tests and a clean marketplace 0.86.0 install passed. |
| 0.168.0 | Twelve live macOS comparisons passed after correcting title bar controls and saved depth handling. | WebKit passed in isolation. Cold reads and mixed changes remain open. |
| 0.169.0 | Mixed macOS settings passed both MCP profiles and lifecycle tests. | 51 interoperability and lifecycle tests and six local launcher checks passed. |
| 0.170.0 | macOS cursor badge settings passed lifecycle and paired MCP tests. | Cursor rendering and other platforms remain open. |
| 0.171.0 | Image format and quality settings passed both MCP profiles. | Packed image delivery remains open. |
| 0.172.0 | AppKit and WebKit structural reads matched both fallback paths. | CLI and MCP checkbox state checks passed. Initial WebKit reads remain intermittent. |
| 0.173.0 | AppKit and WebKit state reads matched both scalar fallback paths. | 222 of 224 macOS tests passed. Unfocused writes and surface dismissal remain open. |
| 0.174.0 | Write verification stops starting reads after expiry. | Five WebKit field checks and a surface event retry passed. |
| 0.175.0 | macOS per-request window JPEG and PNG compared with pinned Cua. | Packed MCP images remain open. |
| 0.176.0 | Structural batches below the Cua depth boundary preserved 22-node role order. | Cold WebKit readiness remains open. |
| 0.177.0 | A transient parent-window read recovered once. Wrong and unavailable parents were rejected. | All ten targeted checks and all 226 macOS regression tests passed. |
| 0.178.0 | macOS packed app listing, selection, invalid input and connection isolation. | Focus grants, launch and other Spaces remain open. |
| 0.179.0 | Packed apps on simulated macOS Spaces. | Live Space changes remain open. |
| 0.180.0 | Typed checkbox state reads and one temporary preflight retry. | Intermittent WebKit behavior remains open. |
| 0.181.0 | Focus verification through two parents and rejection of late responses. | All 228 macOS tests passed. |
| 0.182.0 | Explicit macOS focus grant and exact window confirmation. | All 230 macOS tests passed. |
| 0.183.0 | Packed launch by name and bundle ID. | Absolute paths, localized names and delayed windows remain open. |
| 0.184.0 | Packed macOS launch by absolute bundle path and recovery after invalid metadata. | Delayed windows, ambiguous instances and localized names remain open. |
| 0.185.0 | Wait for the first window of a running macOS app. | Ambiguous instances and localized names remain open. |
| 0.186.0 | Packed macOS launch by shared bundle ID at one path. | Installed name ranking and localized names remain open. |
| 0.187.0 | Localized names, prefix selection, tie suggestions and preferred language ranking. | Cross-driver language preference, suggestion order and malformed metadata remain open. |
| 0.188.0 | Packed launch refusal for protected bundles and debugging switches. | The installed runtime preserved selection after both refused switches. |
| 0.203.0 | Group macOS window tree state and geometry reads. | All four formats and metadata fallbacks passed. Four of 258 macOS tests failed initially and passed unchanged on rerun. |
| [0.204.0](https://github.com/Helms-AI/ferro-desktop/pull/186) | Read macOS link destinations and share a deadline across lookup and the live read. | Live macOS and delayed response tests passed. Windows and Linux passed. The full macOS run passed 242 of 261 tests. Sixteen of 19 passed on rerun. Late enablement, set-value feedback and AppKit scrolling still failed. |
| [0.205.0](https://github.com/Helms-AI/ferro-desktop/pull/187) | Read macOS formatted text with CLI pagination and MCP first-page support. | Marketplace 0.124.0 verified. The macOS run passed 245 of 264 tests, including mixed styles. |
| [0.206.0](https://github.com/Helms-AI/ferro-desktop/pull/188) | Read Linux formatting in Unicode code points. | 92 Linux tests passed and 21 skipped. Three window checks and two fault tests passed. Installed Linux styles passed on marketplace 0.125.0. |
| [0.207.0](https://github.com/Helms-AI/ferro-desktop/pull/189) | Read Windows UI Automation character ranges. | All 68 Windows tests passed, including the scroll regression. Marketplace 0.126.0 installed and verified. |
| [0.208.0](https://github.com/Helms-AI/ferro-desktop/pull/190) | Preserve completed runs on timeout. | Windows and Linux interruption checks passed. Marketplace 0.127.0 installed and verified. |
| [0.209.0](https://github.com/Helms-AI/ferro-desktop/pull/191) | Find eligible untitled windows by PID on Windows. | All 71 Windows tests passed. Verified the install from marketplace 0.128.0. |
| [0.210.0](https://github.com/Helms-AI/ferro-desktop/pull/193) | Bound macOS accessibility reads during text waits. | All 18 focused macOS tests passed, including recovery and WebKit waits. Full run 261/264, installed 75/78. Six isolated reruns passed. |
| [0.212.0](https://github.com/Helms-AI/ferro-desktop/pull/195) | Render descriptions and unique bounds in macOS Chrome accessibility trees. | Seven fixture tests passed. Captured Chrome output matched tooltip queries. Installed from marketplace 0.131.0. Full macOS run 248/264. Public session binding remains open. |
| [0.211.0](https://github.com/Helms-AI/ferro-desktop/pull/194) | Keep macOS disclosure delivery and verification within the action deadline. | Slow reads, late acknowledgement, uncertain delivery and a busy lock tested in isolation. Live CLI, MCP and C checks passed. Installed from marketplace 0.130.0. Source 260/264 and installed 77/78. |
| [0.213.0](https://github.com/Helms-AI/ferro-desktop/pull/196) | Validate the pipe, session, window, tab and document during Chrome observation. | Five protocol tests, seven renderer tests and a private live test passed. Cold background reads remain intermittent. Installed from marketplace 0.132.0. |
| [0.214.0](https://github.com/Helms-AI/ferro-desktop/pull/197) | Launch isolated Chrome on macOS with explicit consent. | Private profile, cross-client ownership, end, restart and EOF verified. Idle expiry verified at 300.72 seconds. |
| [0.215.0](https://github.com/Helms-AI/ferro-desktop/pull/198) | Inspect a session-owned Chrome page in macOS MCP. | Live legacy and text-only reads passed with a visible window, one tab and a temporary profile. |
| [0.216.0](https://github.com/Helms-AI/ferro-desktop/pull/199) | Select and refresh tabs in one temporary Chrome window. | Native background-tab selection and 13 binding tests passed. Repeated headless timing remains open. |
| [0.217.0](https://github.com/Helms-AI/ferro-desktop/pull/200) | Limit visibility reads to plausible Chrome tabs. | 15 binding tests and three pairs of headless checks passed. |
| [0.218.0](https://github.com/Helms-AI/ferro-desktop/pull/201) | Reject incomplete visibility evidence before returning snapshots. | Three reproductions failed before the fix. All 16 binding, seven snapshot and two headless Chrome checks passed afterward. Three preparation and two native macOS browser checks also passed. |
| [0.219.0](https://github.com/Helms-AI/ferro-desktop/pull/202) | Join browser accessibility snapshots with main-document viewport bounds. | The simulated pipe and native Chrome cases failed before the fix. Both passed after it. All 31 targeted checks passed locally. |
| [0.220.0](https://github.com/Helms-AI/ferro-desktop/pull/203) | Recheck one empty top-level macOS group within the snapshot deadline. | Ten cold first reads passed. Of 17 related checks, 16 passed together and the remaining field check passed in isolation. The final 12-case run passed including that check. |
| 0.221.0 candidate | Apply the same property deadline during window and identity validation on macOS. | Two late-read regressions, ten fresh link checks and permission handling verified locally. |
| 0.202.0 | Recheck macOS fields when the enabled-state read fails temporarily. | Nine edit cases and the six WebKit cases passed. 245 of 258 full-suite tests passed. |
| 0.201.0 | Packed shorthand and background focus on macOS. | 249 of 258 source and 54 of 56 installed tests passed. |
| 0.200.0 | Named macOS packed clicks and edits, capture retry budget and fixture readiness. | WebKit focus timed out twice. Two installed comparisons passed on rerun. |
| 0.199.0 | Concurrent macOS MCP window images. | Installed concurrent clients passed. One CLI saved-size capture failed. |
| 0.198.0 | Keep image defaults per packed macOS MCP connection. | Cross-platform comparisons remain open. |
| 0.197.0 | One-shot macOS CLI window images while MCP is open. | File output, interruption and installed behavior need verification. |
| 0.196.0 | Lossless macOS repaint checks after JPEG output. | Transient changes and continuous preview history remain open. |
| 0.195.0 | Packed text expectations on macOS. | Long reads, wakeups and batch deadlines need comparison. |
| 0.194.0 | Ordered notifications for packed step receipts. | Mid-dispatch cancellation and backpressure remain open. |
| 0.193.0 | Packed receipts and sampled repaint timing. | Cancellation, missing receipts and continuous preview history remain open. |
| 0.192.0 | Explicit and implicit waits for changes in a packed view. | Transient frames, replay and detailed receipts remain open. |
| 0.191.0 | Packed window wait deadlines and preflight refusal. | Early return and camera change detection remain open. |
| 0.190.0 | Packed accessibility click and set on macOS, stale views and partial delivery. | Activation, additional actions, recovery and detailed receipts remain open. |
| 0.189.0 | Packed computer observations, queries, images, window switches and stop. | Action turns, waits, previews, replay and detailed receipts remain open. |

At 05:58 EST on December 31, agent-desktop remained at `8b256fa`. [Cua advanced two commits](https://github.com/trycua/cua/compare/64146cf16b87abedd6b295a96a20c1577411e121...daed777d775a0ee1c2506160db91ea971178775b). The WindowServer fix extends the existing stalled-call check. The Lume connection change is outside the driver. Pins are unchanged.

At 05:23 EST on December 31, agent-desktop remained at `8b256fa`. [Three new Cua commits](https://github.com/trycua/cua/compare/76a950fc5e1e630af8f3624bd53353cd9b8cdef3...64146cf16b87abedd6b295a96a20c1577411e121) included [macOS window dictionary key caching](https://github.com/trycua/cua/pull/11577) and two package releases. Continue testing window inventory deadlines. No new browser tool surfaced. The comparison pins are unchanged.

At 04:53 EST on December 31, [Cua 76a950f](https://github.com/trycua/cua/commit/76a950fc5e1e630af8f3624bd53353cd9b8cdef3) changed Python writes to native buffers. This extends the existing Python transfer row. Agent-desktop remained at `8b256fa`.

At 04:35 EST on December 31, [agent-desktop](https://github.com/vercel-labs/agent-desktop/commit/8b256fa03b012b605d99cb41831a88fcafebfe5f) remained at `8b256fa`. [Three new Cua changes](https://github.com/trycua/cua/compare/70b01d273459ad3d16ea902dd462fae6fb06be03...e49af6f04cc910b9397c3b4cc4425832e9a04808) affect install locks, large tree changes and daemon replies. Each has an open comparison above. The browser observation code and pinned baselines are unchanged.

At 03:57 EST on December 31, agent-desktop remained at `8b256fa`. [Six additional Cua commits](https://github.com/trycua/cua/compare/7ebc7e1f1f13e761700705572f65ea6b00014d76...70b01d273459ad3d16ea902dd462fae6fb06be03) include the 0.91.0 release and installer update. The combined checklist tracks changes to launch timing, menu bar privacy, image processing and Python transfers. The original comparison pins remain unchanged.

At 02:45 EST on December 31 agent-desktop was still at `8b256fa`. [Three new Cua Driver changes](https://github.com/trycua/cua/compare/80ddf2ccb22cd25ebea3ba36ff3d24e1f668b7f0...7ebc7e1f1f13e761700705572f65ea6b00014d76) affect lock handling, untitled windows and macOS click confirmation. All three remain open. The baseline pins are unchanged.

At 21:35 EST the agent-desktop and Cua heads were unchanged from the previous comparison.

At 20:56 EST on December 30, agent-desktop remained at `8b256fa`. [Five additional Cua commits](https://github.com/trycua/cua/compare/6ab87df05a455956b552b1e90f8b1ae8f3fe2f32...e05aaa93215210241875eedfdf1489e7f14d8234) left `libs/cua-driver` unchanged.

The December 30 check at 19:55 EST compared [eight further Cua commits](https://github.com/trycua/cua/compare/9cde840c579a489cfa9eb1702b6681d8518cff0c...6ab87df05a455956b552b1e90f8b1ae8f3fe2f32). Only the Rust lockfile and Electron fixture lockfile changed under `libs/cua-driver`. The separate Cua SDK release introduced no changes to the pinned driver source. Agent-desktop remained at `8b256fa`. Both comparison pins remain unchanged.

The earlier December 30 recheck found [20 more Cua commits](https://github.com/trycua/cua/compare/9cd018cdfa5ded4d08bbed37b67cf568b77a46fc...9cde840c579a489cfa9eb1702b6681d8518cff0c) through 9cde840c. Agent-desktop stayed at 8b256fa. The new checklist rows track upstream changes separately from the pinned comparison binaries.

The prior December 30 check found 32 more agent-desktop commits
through 8b256fa, including new test cases and text styles on all three
platforms. [Cua advanced 14 commits](https://github.com/trycua/cua/compare/8236758d1fee8b751accc135b8bf1c5439fcdd23...9cd018cdfa5ded4d08bbed37b67cf568b77a46fc)
through 9cd018cd. The verification pins are unchanged.

Earlier on December 30, agent-desktop was at 433a9ca. Cua reached
[8236758d](https://github.com/trycua/cua/compare/529243667397abaec5f178035920cc041aed98c6...8236758d1fee8b751accc135b8bf1c5439fcdd23),
432 commits ahead of the pin. The five latest commits changed only the Rust lockfile under `libs/cua-driver`. The installer now targets 0.90.0. [Cua Driver 0.90.0](https://github.com/trycua/cua/commit/d77ca9bbc71dcbf73db3d5035f93cfec2cb9d248)
adds further comparison work. The pinned runtime remains 0.87.0.
[Driver change 11468](https://github.com/trycua/cua/pull/11468) adds macOS
lock-state and Open/Save panel lookup behavior to verify separately
from the pinned comparisons.

The installed 0.134.0 traversal deadline comparison failed twice on
elapsed time alone. The pin reported 2 ms and Ferro 0 ms with a zero
budget. Six CLI trials per binary for both snapshot and find then
returned TIMEOUT and 0 ms in all 24 measurements. The original CLI
and MCP comparison passed without changing assertions.

### Package verification

Downloaded archives matched the published SHA-256 checksums and source tags.
The installed Linux and Windows executables matched the CI artifacts.
Windows execution used the hosted runner. Linux UI checks used private X11
fixtures. macOS live checks used disposable applications.

| Desktop | Source | Archive SHA-256 |
| --- | --- | --- |
| 0.122.0 | `41b36d3` | `6a975bd58c61dd77612076a9c50914561b9f600a3ecebe9e181c50555f363b7f` |
| 0.123.0 | `ed93059` | `4e8bd44caaf81a10f2fce39c089781734ffdfff498bd488abf473cec20266863` |
| 0.129.0 | `bc1c850` | `9fc91f92970a4a8ec183c4b22522df127359d118e3710ab98bc15916b5d20481` |
| 0.130.0 | `d834fa9` | `dc99deeebd2447c8a777e6ef8bf89ea3ed20d72f93af42148fb5a34eb4beb92b` |
| 0.131.0 | `c4596cd` | `bad6f0aa6ddd3bec0510d6c5ff8c271567592e6f96909459cc032fb9460fd7b7` |
| 0.132.0 | `40b2ee3` | `7746c95dfee81c8b8f2452767a5da6171dcd26e4ee2f2b37478c55a1a12a104b` |
| 0.134.0 | `09bf790` | `d605e19d85ad8f27b85c1274cc1e8c26d5081fb490b96563ab31dba80e191dbc` |
| 0.135.0 | `386fc8c` | `cda90be970c44a06f3dcfce4c071c40080da26e208ce846a7ab04f0a1c893c3c` |
| 0.136.0 | `bfd5d8b` | `2432f71b79a73c37ed8db3033c898010ae98876f36ee8cf7bc9facce2cca7774` |
| 0.137.0 | `5fd3c1c` | `718e6cb14c3ddd684f000bfd4b5931ca12c54c3c6c6a21fd0c0f1ce7c52e7c96` |

The local archive of the 0.189.0 plugin at marketplace tag `v0.108.0` (desktop source `6c52029`) had SHA-256 `59e23521a529cdc5ff1c73e2917931c27cb76fad349718455a9c3d9436b4a46c`.

The local archive of the 0.190.0 plugin at marketplace tag `v0.109.0` (desktop source `feb47a1`) had SHA-256 `c293e66416bb7932bf1d2da21ca640024a4aa1a0902c90f8e11f339f4750589f`.

The local archive of the 0.191.0 plugin at marketplace tag `v0.110.0` (desktop source `d584eea`) had SHA-256 `1df33306cdad443f937033489fdcab911c407308fa50b8d0f48b58fbf0026611`.

The local archive of the 0.192.0 plugin at marketplace tag `v0.111.0` (desktop source `97d6947`) had SHA-256 `61c8030e72a64cabf1d9d96a245ce523f9eff9d4ad5ac666b1a8520bd267b331`.

The local archive of the 0.193.0 plugin at marketplace tag `v0.112.0` (desktop source `83602ac`) had SHA-256 `8a59e654123d064de513f600f576b9e6122cf01de0a5ed308e3736cf9a3d3738`.

The local archive of the 0.194.0 plugin at marketplace tag `v0.113.0` (desktop source `d020e12`) had SHA-256 `6ed0af0a343a1875c24eaf5986b06fee041827c2b7352411c496d15395886c28`.

The local archive of the 0.195.0 plugin at marketplace tag `v0.114.0` (desktop source `faaba51`) had SHA-256 `36a72007cc3aaa133400f77c261a2477fd69321fcf9b29a1e8a94192db65cea1`.

The local archive of the 0.196.0 plugin at marketplace tag `v0.115.0` (desktop source `3bb59bd`) had SHA-256 `fedfb5d209711731aa85f4593732bbfbe7300241cdc1c3abc0b96a4fabb03e73`.

The local archive of the 0.197.0 plugin at marketplace tag `v0.116.0` (desktop source `8acfd83`) had SHA-256 `49ebefdc316396eba5bae4c184c22d62d7c229e09ac6424c945e988b8fe55135`.

The local archive of the 0.198.0 plugin at marketplace tag `v0.117.0` (desktop source `1cf4cc4`) had SHA-256 `18d53c2062fcf483db45ece90661ca0ed94771216107ea61b28171773a334f58`.

The local archive of the 0.199.0 plugin at marketplace tag `v0.118.0` (desktop source `b57eb98`) had SHA-256 `eb8e85763fd496d1621fc62f2ad5f0a19ddee66afd6687e1157454213c903a21`.

The 0.220.0 plugin (desktop source `b9e3674`) archived with `git archive v0.139.0 plugins/ferro-desktop` had SHA-256 `e7a08797cece366c40987f5b473efb22d9599934bf9094d89b2a3f4e98d19e11`.

The 0.219.0 plugin (desktop source `995f9fd`) archived with `git archive v0.138.0 plugins/ferro-desktop` had SHA-256 `87d71bcb708283b17f6548dffdaa2f6546b4aa861f2180d38e6b5139857798f9`.

The 0.218.0 plugin (desktop source `6af3a86`) archived with `git archive v0.137.0 plugins/ferro-desktop` had SHA-256 `9e23bb3a12acb817a40655c2b9db1d92c2c289e7d449fdd23a657dd41a8cad95`.

The 0.217.0 plugin (desktop source `fd5c796`) archived with `git archive v0.136.0 plugins/ferro-desktop` had SHA-256 `c9a145d7887ac8f17684037ea3e7adc2b08ab5120c52e079c08466871903bd2f`.

The 0.216.0 plugin (desktop source `f3ac392`) archived with `git archive v0.135.0 plugins/ferro-desktop` had SHA-256 `2fa67006816bce41530f81d135a9f650638ca98dd191340b4e24ffc43fa3da8f`.

The local archive of the 0.215.0 plugin at marketplace tag `v0.134.0` (desktop source `2687724`) had SHA-256 `c6cdf9da6e39d6531a147d945ab7a3e99aac8e6711c1e88edb9da2c492d6f3f5`.

The local archive of the 0.214.0 plugin at marketplace tag `v0.133.0` (desktop source `1f70507`) had SHA-256 `67ef26233537369a9264d13204a976d7f530966e59a9f85a87f9f9269c28ae92`.

The local archive of the 0.213.0 plugin at marketplace tag `v0.132.0` (desktop source `aace742`) had SHA-256 `a5384c753651a7ce136c558a489df962825f17f5980bbc3be2feb71fc52319a1`.

The local archive of the 0.212.0 plugin at marketplace tag `v0.131.0` (desktop source `3e2f1e6`) had SHA-256 `b893b2dfc2c612cbbe82f85d8537e032031a982666874471b04fcbd3d483387c`.

The local archive of the 0.211.0 plugin at marketplace tag `v0.130.0` (desktop source `c353ce9`) had SHA-256 `8098a43c67a7e9c6e8454813e3b72a7325feda02bafac093e32438be5d2b2b2f`.

The local archive of the 0.210.0 plugin at marketplace tag `v0.129.0` (desktop source `3499497`) had SHA-256 `38f385b96fa39ba887e36be3da1746e248df35dcf1455774b0cf11f4a9693b60`.

The local archive of the 0.209.0 plugin at marketplace tag `v0.128.0` (desktop source `be1ec8e`) had SHA-256 `f276308944b0928c84751f10a436680bf0029a829b07e7de7f0450df5c50ba59`.

The local archive of the 0.208.0 plugin at marketplace tag `v0.127.0` (desktop source `2b02a14`) had SHA-256 `32d6e7377a39fd91c36c2136463a7d8e9f44c01a28eee5ff7a91922004132036`.

The local archive of the 0.207.0 plugin at marketplace tag `v0.126.0` (desktop source `5f6eea5`) had SHA-256 `78d862a76b7e4528d274fa487ff83fc13f0ce944e3a24ed79ef8117799d87cd8`.

The local archive of the 0.206.0 plugin at marketplace tag `v0.125.0` (desktop source `9535bcd`) had SHA-256 `6d4eaf1d22ef82b43861395a5372ac9cd482d90ecc6c0279cd413e38a6e05493`.

The local archive of the 0.205.0 plugin at marketplace tag `v0.124.0` (desktop source `61ac16b`) had SHA-256 `1032e7358f6f0f8cb53778a64c354b4e33e33e29c7e23f5e668153d049c26c39`.

The local archive of the 0.204.0 plugin at marketplace tag `v0.123.0` (desktop source `ca4f685`) had SHA-256 `95eaabdd89be67d58c9939fd3982c05d0e60ca2c3a63d6b9882612bff044e855`.

The local archive of the 0.203.0 plugin at marketplace tag `v0.122.0` (desktop source `adce77a`) had SHA-256 `c99ee6a62e1b333307fc05e649c4d59a2e86bce6ef3b079290ba4262d82e4968`.

The local archive of the 0.202.0 plugin at marketplace tag `v0.121.0` (desktop source `9ae86c5`) had SHA-256 `33ec011f25a526d33df08b36c4fe378559b416d661bc29f55cfe2843e5dbd2b5`.

The local archive of the 0.201.0 plugin at marketplace tag `v0.120.0` (desktop source `16524a7`) had SHA-256 `6b82286a2b3fa1921f666c311bc2f2b9ebae8999d70501cdde2e1215a2789053`.

The local archive of the 0.200.0 plugin at marketplace tag `v0.119.0` (desktop source `2bdd843`) had SHA-256 `30b8259b29e0fe5f5413e6b31d196c1610a6c82f32fef6f895f7dd5aa3023341`.

## Parity inventory

The [combined checklist](#combined-functionality-checklist) is the progress record. When a behavior passes, check its specific case, include the version and keep other platforms or failure modes open. Move the **Working now** marker and the opening callout together. The indexes below map both pinned products to the same checklist.

The [generated interface inventory](surfaces.md) records command usage, flags, top-level MCP fields, schema fingerprints and risk metadata for macOS arm64. It separates Cua’s packed, legacy and text-only discovery results from its portable contract. Matching a schema does not establish runtime equivalence.

The [embedded interface inventory](embedded-surfaces.md) compares pinned C declarations with the public plugin header and the actual exported names in the built dynamic library. Run `python3 -B ci/test_abi_inventory.py` after building the plugin with both pins present.

The [native method inventory](native-methods.md) links platform-specific adapter methods at the pinned revisions. These are discovery targets for behavioral comparisons.

## Snapshot comparison on macOS arm64

[Six same-window comparisons](../ci/test_shapes_live.py) check role, name, child order, truncation count and skeleton reference placement against agent-desktop v1.3.1. The unpositioned group test intercepts AX geometry reads only in a disposable test binary. It checks that compact mode preserves the original child path for a later property read. [Protocol and native tests](../tests/test_shapes.py) cover switches, boolean types, mixed options, rooted expansion and session isolation. [WebKit tests](../tests/test_browser.py) wait for the catalog before checking drill-down and read-only references. A cold-start probe returned an incomplete tree during page load. Wait for known content before relying on the shape.

The regular tree retains named group references for existing clients. The pinned WebKit fixture also exposed a reference on a secure field which Ferro intentionally omits. Skeleton anchors here use direct boundary evidence. Ancestor fallback, uniqueness checks, all structural action and identity variants, and large-tree limits still need comparison. These checks do not certify all fields or the C API.

During 0.17.0 verification three Cua WebKit comparisons failed on default-budget observations. A same-page timing probe reproduced incomplete 1,000 ms walks on 0.16.0, the candidate and the pinned Cua driver under high load. Both a diagnostic run with a 10-second default and the unchanged comparison passed after load fell. Equivalent output under load is unverified.

## agent-desktop CLI

[Command index at v1.3.1](https://github.com/vercel-labs/agent-desktop/blob/v1.3.1/apps/docs/content/docs/commands/index.mdx). Also compare global flags, MCP exposure and the C library separately.

| Progress by function | Upstream names |
| --- | --- |
| [Apps and windows](#apps-and-windows) | `launch`, `close-app`, `list-apps`, `list-windows`, `focus-window`, `resize-window`, `move-window`, `minimize`, `maximize`, `restore` |
| [Window accessibility](#window-accessibility) | `snapshot`, `find`, `get`, `is`, `list-surfaces`, `open-system-surface` |
| [Screens and browsers](#screens-and-browsers) | `screenshot`, `list-displays` |
| [Controls and text](#controls-and-text) | `click`, `double-click`, `triple-click`, `right-click`, `type`, `set-value`, `clear`, `focus`, `select`, `toggle`, `check`, `uncheck`, `expand`, `collapse`, `scroll`, `scroll-to` |
| [Keyboard and pointer](#keyboard-and-pointer) | `press`, `key-down`, `key-up`, `hover`, `drag`, `mouse-move`, `mouse-click`, `mouse-down`, `mouse-up`, `mouse-wheel`, `cursor-overlay` |
| [Notifications and waits](#notifications-and-waits) | `list-notifications`, `dismiss-notification`, `dismiss-all-notifications`, `notification-action`, `wait` |
| [Clipboard](#clipboard) | `clipboard-get`, `clipboard-set`, `clipboard-clear` |
| [Sessions and traces](#sessions-and-traces) | `status`, `session`, `trace` |
| [Configuration and permissions](#configuration-and-permissions) | `permissions` |
| [Interfaces and runtime](#interfaces-and-runtime) | `version`, `skills`, `sandbox`, `batch` |

## Cua Driver portable SDK

[Experimental contract manifest](https://github.com/trycua/cua/blob/529243667397abaec5f178035920cc041aed98c6/libs/cua-driver/contract/manifest.json). Check the Rust contract and live tools on each platform for drift.

2026-12-31 · [agent-desktop](https://github.com/vercel-labs/agent-desktop/commit/8b256fa03b012b605d99cb41831a88fcafebfe5f) still matches the comparison revision. The [current Cua manifest](https://github.com/trycua/cua/blob/535038d222dbaa011cc38985a460b56d8cbaac7c/libs/cua-driver/contract/manifest.json) adds four tools already tracked under browser tabs and permissions (browser_window_tabs, select_browser_tab, active_context and screen_lock). Compare changed inputs for click, drag, hover, scroll, press_key, type_text, get_window_state, get_desktop_state and list_apps. Output schemas also changed for list_apps and parse_visual_regions. The comparison baseline stays pinned.

| Progress by function | Upstream names |
| --- | --- |
| [Controls and text](#controls-and-text) | `click`, `scroll`, `type_text` |
| [Clipboard](#clipboard) | `clipboard_read`, `clipboard_write` |
| [Keyboard and pointer](#keyboard-and-pointer) | `drag`, `get_agent_cursor_state`, `hover`, `press_key`, `set_agent_cursor` |
| [Sessions and traces](#sessions-and-traces) | `end_session`, `get_session`, `list_sessions`, `start_session` |
| [Screens and browsers](#screens-and-browsers) | `get_desktop_state`, `parse_visual_regions` |
| [Window accessibility](#window-accessibility) | `get_window_state`, `invoke_menu` |
| [Apps and windows](#apps-and-windows) | `list_apps`, `list_windows`, `set_window_frame` |

## Additional Cua surfaces to qualify

Reconcile the [MCP catalog](https://cua.ai/docs/cua-driver/reference/mcp-tools) with a runtime tools listing at the pin. Track availability by OS and permission mode. The following groups are provisional.

Follow [browser and capture](#screens-and-browsers), [window management](#apps-and-windows),
[direct edits](#controls-and-text), [Linux input](#keyboard-and-pointer),
[configuration and privacy](#configuration-and-permissions), [session recovery](#sessions-and-traces)
and [runtime changes](#interfaces-and-runtime) in the combined checklist.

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

## Application inventory comparison in 0.4.0

The [Cua comparison](../ci/test_cua_live.py) uses a temporary home with duplicate installations, a live accessory process and an installed bundle with a Unicode display name. The paired legacy MCP calls compare all fixture app fields and check the live process and text entry. Both endpoints enumerate applications across the desktop. The comparison limits diagnostics to fixture data.

[Application tests](../tests/test_apps.py) cover launch, exit and installation on a persistent connection, duplicate paths, same-bundle instances, non-app helper processes, symlinks, timestamp truncation and malformed metadata. Separate agent-desktop operations now refresh AppKit before app and window queries. The Cua adapter samples the process table and reads installed metadata once per request. The upstream 30-second installed cache, process-table failure fallback, policy enforcement, remote sessions, multi-user behavior, exact errors and other platforms remain open.

## Window inventory comparison

[The window comparison](../ci/test_cua_live.py) uses a dedicated two-window AppKit app and always supplies its PID. The pinned Cua 0.87.0 direct legacy server and Ferro 0.2.0 returned the same text, numeric window IDs, PIDs, application names, Unicode titles, frames, layer numbers, on-screen flags and stack indices. Cases include the whole fixture, on-screen windows only, a case-insensitive matching substring and a conflicting app filter. A separate [native test](../tests/test_macos.py) orders one window out and checks visibility and unknown rank.

Early Ferro releases reported null for Space fields. See the 0.114.0 membership checks below. App aliases, helper exclusion, overlay and popup classification, multiple displays, fractional frames, session binding, lock-screen policy, daemon routing and exact error responses need more work. Ferro rejects malformed field types rather than broadening a query. Cua 0.87.0 treated a string in the boolean filter as the default in the observed fixture. The Cua risk class is recorded as metadata only. No Cua authorization or policy implementation is implied.

## Scoped accessibility observations in 0.3.0

[The agent-desktop comparison](../ci/test_agent_live.py) checks a WebKit Search button against the pinned executable on the same background page. Window ID, role, name, screen bounds, one matching button and its empty root-relative path agree. The pinned snapshot included previously assigned references in its count. Ferro numbers only references in the selected subtree. Action lists, reference numbering and complete envelope parity remain open.

[The browser tests](../tests/test_browser.py) use two named sections with identically labelled links and different destinations. CLI and MCP navigate to the intended pages while the fixture reports inactivity. Ferro adds read-only references to named groups that the pinned default snapshot leaves unreferenced. Tests exercise scoped counts, depth zero, nested capture across processes, session isolation, conflicting selectors and stale references after navigation. These tests cover a local WebKit view on macOS arm64.

## Displays and embedded clients in 0.5.0

[Geometry comparisons](../ci/test_geometry_live.py) match the complete agent-desktop display envelope and the Cua text and structured results for display and stationary pointer metadata. [Native tests](../tests/test_displays.py) separately compare CoreGraphics bounds, scale, ordering and cursor samples. The observed configuration had a single active display. Multiple monitors, hot plugging, unavailable displays, fractional backing scales and other platforms still need independent verification. Metadata requests reject image options. Screenshot delivery and Cua policy enforcement remain open.

[The library build](../ci/build_library.py) checks Ferro signatures before generating C entry points from compiler-emitted LLVM. The linker exports only those symbols. [The C test](../ci/test_embedded.py) compiles one client with the bundled header and again with the pinned public header when present. It checks the 64-byte display record, independent list ownership, invalid sessions, adapter revocation, per-thread errors, version output and 4,096 allocation cycles. This checks a subset of the ABI against a real caller. It does not compare every error string, lifecycle race, SDK, or exported function with upstream.

## PNG capture in 0.6.0

[Window comparisons](../ci/test_capture_live.py) use overlapping red and blue background windows. The agent CLI comparison checks the envelope, dimensions and decoded center color. Cua direct legacy MCP checks 15 metadata fields, image order, color and capture ID references at native size and a 160-pixel limit. The embedded client builds against both headers. [Capture tests](../tests/test_capture.py) exercise private file output, selector and owner failures, and repeated MCP requests.

[Simulated displays](../ci/test_display_capture.py) replace capture symbols before linking a test executable. They exercise three display indices, escaped JSON routing, simulated denial and geometry change without reading desktop pixels. Physical display capture, real permission changes, complete pixel differences, hardware scaling and OS variations remain unverified. Ferro uses CoreGraphics. Cua backend, timing and identity details differ. Default tree capture, JPEG, policy and other window-state modes remain open.

## Window accessibility in 0.7.0

[The differential test](../ci/test_tree_live.py) compares legacy MCP responses for the same inactive WebKit fixture against Cua 0.87.0. It checks 16 indexed rows, 14 fields per row, snapshot-relative numbering, unindexed observations and Markdown. The Markdown comparison removes Cua’s password mask. Ferro omits the secure value and its action reference. Five filters exercise alternatives, case, empty results, duplicate link labels and role matching. Five budget cases compare returned roles and completeness at depth 1 and 2, native budgets of 1 and 3, and a 3000 ms timeout.

[Browser tests](../tests/test_browser.py) submit a form via control references obtained from a tree without an image. The fixture confirms the URL and inactive state. A named CLI session resolves filtered and truncated references after recapture. Numeric walk limits are included in the cached locator. [Window tests](../tests/test_capture.py) decode the PNG and check the tree for the same target under default options.

Remaining differences include Cua action-token dispatch, incremental snapshots, other native roles and browsers, timing and revision semantics, exact truncation diagnostics, policy, and windows with ambiguous titles. The native walker retains a 24-level safety limit. Deadlines are checked between nodes. This test does not establish hard cancellation, behavior without Screen Recording access, or atomicity between image capture and the accessibility walk.

## Background token actions in 0.8.0

[WebKit tests](../tests/test_tokens.py) use snapshot-bound row tokens to submit a search and follow the second of two links with identical text. The independent URL handler confirms the destination and reports the fixture’s activation state. Tests cover filtered indices, revision mismatches, retired snapshots, CLI and MCP handoff, anonymous and named sessions, JSON session labels, protected inputs, invalid options, and refusal without disclosing a different session’s current revision.

[The native comparison](../ci/test_token_live.py) compares the pinned Cua 0.87.0 direct legacy server with Ferro on a disposable AppKit button. It checks stale revision and stale token refusals, then confirms one Ferro press in the second window, an inactive application and rejection after the button changes. A separate exploratory Cua WebKit run reported background delivery but the fixture emitted an activation event during the sequence. That observation does not identify which individual operation caused it.

This release supports single background accessibility presses and string field writes. Token IDs are random and revisions use a local clock. Responses omit entered values. Foreground delivery, coordinate actions, additional AX actions, other control types, Cua policy, default post-action monitoring, detailed recovery suggestions, continuous cursor and external editor checks and full schema equivalence remain open.

## CLI discovery in 0.9.0

[Help tests](../tests/test_help.py) compare the complete JSON catalog with live MCP discovery, check all 26 pages against their text and JSON forms, validate example argument boundaries, and distinguish UI effects from possible pixel capture. They verify that help runs with invalid session configuration, redirects invalid topics to stderr and preserves a literal `--help` field value. This is Ferro-specific discovery. Upstream flag and help compatibility remain separate inventory items.

## Reproduce the interface inventory

On macOS arm64, build Ferro as in the README, initialize the pinned submodules, and use a Rust toolchain with Cargo. Only the comparison tools need upstream builds. The following commands stage tracked source files outside both submodule worktrees. Run in a fresh checkout to avoid reusing earlier build products.

~~~sh
set -eo pipefail
mkdir -p .build/agent-pin .build/cua-pin
git -C deps/agent-desktop archive HEAD | tar -xf - -C .build/agent-pin
git -C deps/cuda-drivers archive HEAD libs/cua-driver/rust libs/cua/Cargo.toml \
  libs/cua/crates/cua-telemetry libs/images/sandbox-images.json \
  libs/cua/crates/cua-teleport/src/ux/targets.json | tar -xf - -C .build/cua-pin
export CARGO_PROFILE_DEV_DEBUG=0 CARGO_INCREMENTAL=0
(cd .build/agent-pin && cargo build --locked --bin agent-desktop)
export CUA_DRIVER_GIT_SHA=$(git -C deps/cuda-drivers rev-parse HEAD)
(cd .build/cua-pin/libs/cua-driver/rust && cargo build --locked --bin cua-driver)
python3 -B ci/test_inventory.py
python3 -B ci/test_inventory_live.py
PYTHONPATH=tests python3 -B ci/test_cua_live.py
PYTHONPATH=tests python3 -B ci/test_agent_live.py
python3 -B ci/test_geometry_live.py
sh ci/build-plugin.sh
python3 -B ci/test_embedded.py
python3 -B ci/test_display_capture.py
PYTHONPATH=tests python3 -B ci/test_capture_live.py
PYTHONPATH=tests python3 -B ci/test_tree_live.py
PYTHONPATH=tests python3 -B ci/test_token_live.py
PYTHONPATH=tests python3 -B ci/test_disclosure_live.py
~~~

The inventory probe only requests help, version, initialization and tool listing with a temporary home and telemetry disabled. The separate differential tests use disposable AppKit and WebKit fixtures. To review a changed inventory, run `python3 -B ci/inventory.py > .build/surfaces.md` and compare it with the committed file. Review changed schema fingerprints against the full definitions before updating the baseline.

## Visible control in 0.10.0

Window and WebKit indicators have local pixel tests on a logged-in Mac. The
mouse-move CLI and MCP paths have isolated event delivery and readback tests.
Keep full movement parity open until an attended physical comparison passes.
Tests use a replacement event sink and reject a binary linked to CGEventPost.

## Disclosures in 0.11.0

On macOS arm64, the pinned agent-desktop and Ferro CLI comparison exercises
a WebKit details group through expand, repeated expand, collapse and repeated
collapse. It compares action, disposition, mechanism, step, verification,
expanded state and actual link visibility on a new snapshot. It excludes
timing counters. Separate tests exercise an AppKit disclosure triangle,
disabled and reverting controls, unsupported buttons, live MCP references
and timeout argument validation.

Open work includes surface reporting, full actionability and deadline
accounting across resolution and lease contention, ref continuity across
tree changes, other expandable roles, and additional platforms and transports.

## Embedded inventory in 0.12.0

The macOS arm64 [inventory caller](../tests/fixtures/inventory.c) checks
ABI major 7 and mismatch diagnostics, null and revoked adapters, UTF-8 and
length validation, bounds, null-safe release, out-of-range reads and owned
string lifetimes. The test compares two inactive fixture windows with
non-ASCII titles, generation tokens and focus flags. Each Ferro record
also feeds exact-window PNG capture without selecting a new target.

After staging agent-desktop as above, build its library using
`(cd .build/agent-pin && cargo build --locked -p agent-desktop-ffi)`.
Run `python3 -B ci/test_embedded_inventory.py`. With the pin and its library
present this runs the same caller against upstream, then against Ferro
with both headers. A clean build exercises just the bundled contract.

The pinned compiler leaves temporary string buffers allocated. The library
build scopes these to each C call using a thread-local stack in
[the LLVM adapter](../embedded/scratch.ll). Caller-owned output and
borrowed list records have separate storage. The [heap test](../tests/fixtures/inventory_heap.c)
checks 64 app-list and missing-owner cycles after warmup.

Open cases include global window ordering, minimized windows, ambiguous
titles, changes during enumeration, concurrent adapter destruction and
other platforms. A matching major does not imply a complete symbol set.

## Embedded Cua inventory in 0.13.0

Run `python3 -B ci/test_cua_sdk.py` after building the CLI and library. With the pinned headers and a debug SDK at `.build/cua-pin/libs/cua-driver/rust/target/debug/libcua_driver_sdk.dylib`, this compiles the same two C callers against both libraries. A standalone checkout exercises the packaged subset with Ferro's header only.

The callers exercise ABI negotiation, default creation, invalid arguments, metadata, tool discovery, independent handles and owned buffers. The asynchronous display metadata check compares the response with MCP, mutates caller arguments after submission, releases a handle before callback, races cancellation and checks post-shutdown rejection. The Darwin arm64 callback adapter passes large structs indirectly. Cancellation may lose to work that already started. Tests do not establish exhaustive concurrent scheduling, exact diagnostics, support for explicit options, delegated sessions or any other platform. Only three read-only inventory tools are exposed.

## Standard embedded sessions in 0.14.0

The [session caller](../tests/fixtures/cua_session.c) runs under `python3 -B ci/test_cua_sdk.py`. With the local pinned SDK present it tests the reference first, followed by Ferro with each header. CI runs the three C clients against Ferro without submodules. Driver creation defaults to no delegation. Explicit standard ceilings constrain lifetime and idle seconds. The caller compares display metadata with MCP and checks exact refusal objects for substituted labels and expiry. It also exercises duplicate lease names, driver isolation, top-level private argument filtering, decoded duplicate session keys, shutdown, destruction and label reuse. Expired handles retain their bindings until destroyed.

All 15 names are exported on macOS arm64. Behavioral gaps include nonstandard modes, policy and manifest integration, observer and cleanup races, detailed errors, cancellation timing, the wider tool inventory and other platforms. The standard host path rejects explicit unsupported policy sources. No session management tool is registered in MCP.

## Status and error reporting in 0.15.0

[CLI and MCP tests](../tests/test_status.py) verify grants, session isolation, shared named snapshots, replacement, zero references and expiry. The cache commits the current snapshot ID and count in the same transaction as its lookup. Only the hashed scope is stored. Anonymous MCP uses connection memory. Cua token inventories do not replace the stored agent snapshot.

Run `python3 -B ci/test_status.py` after building both local artifacts. With the agent pin built, the same [C caller](../tests/fixtures/status.c) compares each library with its own CLI, including a real fixture snapshot, thread-local errors, released handles, null outputs, delivery semantics, display and exact window sizes. [Denial tests](../ci/test_status_denied.py) compile a separate library in which Accessibility always returns false and changing the host file creation mask aborts the test.

Version, storage path, suggestions and supported surfaces reflect the Ferro provider. Only window observations are advertised. Tracing, artifact manifests, richer platform error payloads, exact diagnostic strings, behavior under cache corruption and other platforms require further work.

The first standalone 0.15.0 regression run hit the five-second harness timeout in one WebKit expand call. Three isolated repeats and the full 121-test rerun passed on the unchanged build. The cause of the initial delay remains unverified.

## macOS accessibility surfaces in 0.16.0

[AppKit fixtures](../tests/fixtures/Surfaces.swift) expose a deterministic accessibility hierarchy in an inactive application. [Protocol tests](../tests/test_surfaces.py) cover CLI and MCP results, exact case-insensitive names, bundle identifiers, rejected partial names and duplicate processes. The selected menu takes precedence over the context menu. The focused window and its immediate children follow. A separate two-window fixture with no menu or dialog returned empty lists from both CLIs.

Run `python3 -B ci/test_surface_inventory.py` with the local pinned agent binaries to compare both CLIs and both libraries against the same fixture. The C caller checks null arguments, PID validation, bounds, field values and borrowed records surviving adapter destruction. Without a checkout of the references, it tests the standalone Ferro library with its own header.

Run `python3 -B ci/test_surface_failures.py` for a disposable provider that fails a read after a menu has been collected. The tests check re-acquisition, repeated invalidation, transient failure, permission denial and clearing thread-local details. The [LLVM adapter](../providers/macos/ax_timeout.ll) narrows the timeout for the macOS float ABI. The production observation and routing logic is in Ferro.

Remaining evidence includes focused-app fallback on an isolated desktop, live tracking menus, process replacement during an AX call, partial large arrays, exact timeout behavior and other operating systems. Surface inventory is distinct from taking a rooted snapshot of a menu.

The final schema build initially timed out on a WebKit checkbox response and returned STALE_REF on a post-edit read. Three isolated repeats of both tests and a full 124-test rerun passed without changing assertions, timeouts or binaries. The original cause is unverified.

## 0.18.0 · Embedded and explicit surface snapshots on macOS arm64

[Foreign client tests](../ci/test_snapshot_abi.py) compile against the pinned header and the shipped header. On background AppKit fixtures the client compares complete JSON after normalizing snapshot IDs on the outline and seven surface selectors. It checks depth 0, 50 and 51, bad UTF-8, oversized input, invalid handles, invalid discriminants, ownership across adapter destruction, application and surface errors, thread-local disposition, status and a C-to-CLI reference handoff. [Denied-provider tests](../ci/test_status_denied.py) reject access before storage. [CLI and MCP tests](../tests/test_snapshot_surfaces.py) compare selections and reject a closed menu reference. [Depth tests](../tests/test_shapes.py) distinguish a requested depth boundary from an incomplete observation at the raw recursion limit.

Explicit surfaces use the pinned fixture's group allocation and state presentation. The default CLI and MCP tree keeps existing named group references. C surface codes 0–6 are implemented for the tested targets. Shell surfaces 7–18 return a platform error and still need platform-specific routing. Other open cases include null-app focus races, multiple windows or processes, missing geometry, menu item actions, per-surface retries, large-tree deadlines and exact diagnostic text. These observations do not establish general ABI equivalence.

In the first 138-test standalone run, two WebKit token tests timed out at the original five-second deadline. One awaited a navigation event and the other awaited an MCP reply. Both passed three consecutive isolated runs on the same build. Timing reliability under load remains open.

## 0.19.0 · Condition and lifecycle waits on macOS arm64

[Element and menu tests](../tests/test_conditions.py) observe delayed enablement without activation, session isolation, timeout evidence, a selected menu, context menu and absence. [WebKit](../tests/test_browser.py) checks reference reuse, predicates, unsupported edits, value length and redaction. The [C wait probe](../ci/test_wait_abi.py) compiles against the pinned and packaged headers. It compares the 104-byte record layout, guard failures, ownership, pause and adapter revocation, text counts, menu state and live predicate evidence. A CLI snapshot feeds the C wait and a C text result feeds CLI get.

[Paired event comparisons](../ci/test_events_live.py) match the event payloads on inactive fixtures for application launch and termination, a window both opened and closed after the closing wait began, and menu appearance and dismissal. An earlier pinned termination run returned an error. Two simultaneous termination probes then matched. The cause of the earlier failure remains unknown. The [MCP focus test](../tests/test_events.py) verifies an unchanged inactive window times out. Positive focus transitions, multiple simultaneous changes, stopped processes, broader visibility and action policies, very large time budgets, native notification support, unscoped text and title waits and precise deadline equivalence remain open. Event waits are outside the pinned C wait ABI.

## 0.20.0 · Embedded reference actions on macOS arm64

[The C host](../tests/fixtures/action_client.c) compiles against the pinned and packaged headers. [The comparison](../ci/test_action_abi.py) checks record sizes, malformed records, invalid policy and timeout, missing snapshots, checkbox state, no-op delivery, disabled targets, reverted state and WebKit disclosure changes. Each CLI snapshot and C action runs in a separate process. Another session must fail before dispatch. The fixture reports its own checkbox events and activation state. Subsequent WebKit snapshots confirm link visibility.

The C adapter routes click, focus, set-value, clear, toggle, check, uncheck, expand and collapse through the shared semantic implementation. The form comparison focuses a WebKit field, writes Unicode, clears it, reads the values through the CLI and checks the URL after a semantic click. Toggle still needs a direct C comparison. The two new calls and five size queries bring the agent export count to 53 of 89. Export coverage measures binary availability only.

Remaining gaps include exact actionability reports, stability sampling, post-dispatch deadlines, detailed recovery guidance, focus fallback, headed routes, other action kinds and direct native handle actions. The timeout controls preflight and lease acquisition. AX calls and state verification can take additional time. Linux and Windows remain unverified.

The first standalone regression run had a five-second MCP response timeout on set_value in test_cua_token_edit_submit. Three isolated runs on the same binary passed with the original timeout. The cause remains unverified.

The final clean build passed all 147 regressions. The separate live app termination comparison twice returned APP_NOT_FOUND with the fixture's fixed startup delay. Three isolated reruns and four paired PID probes passed. Reliable subscription readiness under load remains unproven.

## 0.21.0 · Linux ARM64 accessibility

[Linux contract checks](../ci/test_linux.py) exercise the shipped launcher and ELF in a private Ubuntu 24.04 session with Xvfb, D-Bus, AT-SPI and [an independent GTK app](../tests/fixtures/atspi_app.py). The fixture reports its own click events. PID and start time come from the test host independently. The tests cover Unicode names, hidden password content, disabled buttons, invalid arguments, missing bus, stale references, session-local clicks, offline help and MCP schema equality.

The Linux window identifier uses the bus and accessible object path. Process instances use eight boot ID characters and the process start tick. Those encodings follow the pinned Linux contracts. Run `sh ci/test-linux-pin.sh` after packaging to compare the actual launcher and ELF to the checksum-pinned agent-desktop v1.3.1 release in a private Openbox session. The test checks full filtered inventory, window identity, roles, names, states and button reference positions. It leaves focus actions and editable password references out of the equality check. The upstream driver offered SetFocus on the fixture buttons and assigned a reference to the password field. Ferro emits the secure state without providing a password reference. With bare Xvfb and no window manager upstream rejected unproven native windows while Ferro still reported the accessible window. Native window corroboration remains open. Foreground classification currently uses the presence of application children. Only one accessible window per app is supported. Object field offsets target libatspi 2.x on LP64. The tree walker limits depth to 50 and nodes to 2048. Actions retain accessible objects for the current MCP connection and recheck process identity, window, label, role, visibility and enabled state.

Unverified or missing areas include browser engines, Wayland compositor routes, multi-window selection, named cross-process references, Cua contracts, embedded APIs, capture, physical input, visual feedback and all Windows behavior. The macOS interface inventory does not measure Linux coverage.

During the first macOS standalone run, test_late_enable timed out with null last_observed. The 250 ms budget includes resolving the saved reference. The pinned implementation can also report null when the deadline precedes the first sample. Three isolated reruns on the same binary observed the disabled state and passed. The fixture deadline and assertion remain unchanged.

The final clean macOS rerun passed all 147 tests. A separate live WebKit comparison initially got 11 of 16 elements for a filtered tree. Two of three immediate repeats passed and one had a truncation mismatch at depth one. Default-budget tree completeness under load remains unverified.

## 0.22.0 · Linux ARM64 form controls and CLI interoperability

[Linux tests](../ci/test_linux.py) exercise button and text-field references, get, is, focus, set-value and clear through the shared control parser. The private GTK fixture reports actual value changes. The paired Openbox test runs both CLIs against the same field to compare focus denial, Unicode replacement, clearing, action labels, delivery, field readback and focused state. The precise error messages, timing details and returned post-state differ. Ferro avoids echoing the input in mutation responses and omits password references. Mutations verify the accessible value and do not confirm application-level commit.

CLI and named MCP clients re-observe the single matching window under a nonblocking directory lock. A changed process, AT-SPI address, role, label or window invalidates the target. The cache test verifies ownership-mode requirements, symlink refusal, expiry and omission of plaintext field data. Cross-client tests exercise both directions, anonymous isolation, mismatched names, replacement and stale controls. The test for an entry switching to password mode checks that delivery is marked unsafe to repeat and subsequent reads and edits fail.

Remaining Linux gaps include multiple window selection, writable roles beyond simple text entries, rich text, synthesized input, browser-specific behavior, overlay feedback, native window corroboration, multi-session contention reporting, Cua routes and the embedded API. No Windows execution evidence is claimed.

During 0.22.0 macOS verification the pinned agent-desktop CLI exited 1 once
on a WebKit field read after an embedded operation in
[the paired form test](../ci/test_action_abi.py). Ferro passed that run.
Three consecutive isolated comparisons passed with unchanged deadlines and
assertions. The cause of the upstream read failure remains undetermined.

[Linux CI on a fresh runner](https://github.com/Helms-AI/ferro-desktop/actions/runs/52450814553)
caught a zero timestamp passing the age check before 15 minutes of uptime.
Restoration now rejects missing and zero timestamps independently of uptime.
The cache test also exercises a future timestamp and, when uptime permits,
a positive timestamp at least 15 minutes old.

## 0.23.0 · Linux ARM64 Firefox ESR

The [Firefox comparison](../ci/test_firefox.py) runs an offline [local page](../tests/fixtures/firefox.html) in a fresh profile per case. A separate X11 window holds focus. A CLI snapshot locates the page by its webarea and the target by name. The CLI reads the role, invokes a link or passes the button reference to MCP. The page updates the native window title with its event count. The tests check that result, active X11 window and pointer location, rejection of a disabled button and absence of a password marker in Ferro snapshots. The optional pinned CLI cases independently check the link and button, role and page outcomes.

Run `sh ci/linux-package.sh`, then `sh ci/test-firefox.sh`. For a comparison run `sh ci/test-linux-pin.sh .build/linux-artifact` with the launcher installed next to the ELF and pass `.build/linux-artifact .build/linux-pin/agent-desktop` to the Firefox script. The reference CLI is only used for tests.

Firefox can initially report zero link actions. The first link gets one extra read after 25 ms if needed. No action is replayed. A changing toolbar, tab or page can invalidate the complete snapshot. Tests use an offline profile with welcome pages and new-tab preloading disabled. This verifies AT-SPI activation on Firefox ESR under X11. Chromium, Cua browser sessions and CDP, browser overlays, Wayland and multi-window routing remain unverified here.

On macOS, the interrupted 0.23.0 regression run reported errors in
`Events.test_surface` and `Windows.test_cli_and_mcp_properties` before
writing tracebacks. Both passed in isolation on the same clean build.
A fresh run passed all 147 tests with unchanged timeouts. The initial cause
remains unknown. On Linux, five consecutive offline comparison runs passed
both Firefox cases for each CLI, followed by another paired pass on the
0.23.0 package.

## 0.24.0 · Linux ARM64 checkboxes

[GTK tests](../ci/test_linux.py) compare check, repeated check, toggle and repeated
uncheck with agent-desktop 1.3.1. They inspect the checked property, delivery
disposition, element state and independent GTK signals. MCP tests cover all three
commands, disabled controls, unsupported roles and a control that immediately
reverts. A reverted click is never replayed. The Firefox ESR comparison checks
the page event count, focus and pointer position after checking a box.

The shared Ferro control parser and requested-state rule serve both platforms.
Linux requires a definite checkbox state and two consecutive AT-SPI observations
after delivery. It rejects mixed states. Switches, other toggle roles, dynamic
replacement during delivery, matching upstream auto-wait diagnostics and
application persistence beyond the observed element are unverified.

One initial paired Firefox run exited 1 on the link role read before
activation. The clean build and three consecutive paired runs then passed
all tested cases. The first failure did not preserve the CLI response.
The assertion now reports that response on failure. The cause is unknown.

The macOS clean suite passed 147 tests. In four separate live event runs,
the pinned agent-desktop wait returned APP_NOT_FOUND on termination three
times and the fourth comparison passed. Four additional same-process
comparisons collected both replies before asserting. Ferro observed the
correct launch and termination PID in all four. The pin missed one
termination with APP_NOT_FOUND. Timing parity remains open.

## 0.25.0 · Linux ARM64 accessible search

The CLI and MCP use the same Linux AT-SPI tree traversal as snapshot. The
selection rules and result envelopes are shared with macOS. Search reads
accessible names, descriptions and editable values. Password values and
references are withheld. Counts skip action discovery and reference
publication. Counts without value or text filters also skip field reads.

[Paired GTK tests](../ci/test_linux.py) check paths, limits, totals, disabled
state, last and zero-based nth selection, absence, case-insensitive text,
exact names, editable values and reference reuse after a count. Separate
tests cover native ID, description, isolation, invalid MCP inputs and
MCP-to-CLI reference use. The [Firefox test](../ci/test_firefox.py) finds
the receipt link by role and exact name, checks its webarea ancestor, then
uses that reference and checks the page event, pointer and active window.

The Linux provider requires one accessible window. Root and window selectors,
non-actionable reference assignment, bounds, non-editable text values,
normalization across locales and incomplete-tree behavior remain gaps.
Reference indices are opaque and can differ from the selected-row numbering
of the pin. Ferro returns an error for an incomplete search.

One paired Firefox run returned STALE_REF while reading a button. The previous
whole-tree signature invalidated every target on any sibling change.
A GTK regression reproduces this deterministically by changing one button's
name, then checking that its old reference fails and the adjacent field is
still readable. Named clients now compare a fixed-width digest of the window,
process instance, index, AT-SPI address, role and label for the requested
target. They still perform live checks before delivery. The file size limit
covers 2048 digests plus header space. Older single-digest records require
a fresh observation. The precise Firefox tree difference was not captured.

Local verification passed 22 GTK checks and six Firefox cases with the
reference installed, plus 147 macOS regressions and the live comparison
suites. Clean builds used no upstream source. Two local Linux ELF files
differed only in the compiler-generated ferro_sh_*.ll filename in the
symbol table. Separate builds are not guaranteed byte-identical.

## 0.26.0 · Linux ARM64 window selection

[Paired GTK tests](../ci/test_linux.py) compare the complete list-windows
response with the pinned CLI on a shared two-window process under Openbox.
They verify window IDs, titles, geometry, owner, focus, visibility, explicit
snapshot and find scopes and the default focused window. Another test starts
with two identically named buttons, finds one through MCP, uses the CLI to
close its window and verifies that repeating the reference fails without
pressing the surviving button. An unknown explicit ID never falls back to
the foreground window. Cached trees now include the AT-SPI window ID.
A new observation is required after an upgrade from 0.25.0.

[Firefox ESR tests](../ci/test_firefox.py) select a background browser
window by ID and verify the desktop focus witness after page actions.
The provider relies on AT-SPI. Windows without an accessible surface,
minimized and offscreen states, native compositor reconciliation,
independent processes with the same name, timeout options, ordering
across multiple apps and Wayland require further comparisons.

The clean macOS regression run passed 147 tests. The pinned macOS CLI
exited 1 during one scoped WebKit search before the Ferro observation.
Three immediate paired repeats passed. A separate surface-dismissed
comparison timed out in the pin. In three additional probes Ferro reported
the correct dismissal event and PID each time while the pin timed out once.
The subsequent complete event comparison passed with unchanged deadlines.
These runs do not establish timing equivalence under load.

## 0.27.0 · Linux ARM64 snapshot options

The macOS and Linux providers share typed view options. On an isolated
GTK window, ci/test_linux.py compares six projections with the pinned CLI.
It checks nested named groups, a transparent layout container, passive text,
bounds, cutoffs and references. Snapshot IDs are normalized. Ferro omits the
password reference and actions that the pin supplies. The tests check for a
secure state and absence of the password value on both sides.

A named MCP session with a depth limit saves the effective depth. A CLI
click on a sibling after a truncated subtree must activate that sibling.
Cut groups support role inspection and reject clicks. ci/test_firefox.py
requires positive dimensions for the target link, button and checkbox in
an inactive Firefox ESR window on Xvfb with both binaries.

This covers selected GTK and Firefox trees. Compact behavior on zero-size
containers, other AT-SPI role mappings, deep browser trees, Wayland, and
full parity of saved references remain unverified.

A build without either submodule passed 147 macOS regressions, 11 plugin
and embedded suites, 28 GTK tests and six Firefox cases including the
paired Linux comparisons. All 14 macOS comparison and inventory suites
passed. These counts describe the exercised fixtures only.

## 0.28.0 · Linux ARM64 live properties

The pinned CLI advertises six get properties and six is conditions. The
Linux provider accepts all twelve names and retains its editable condition.
`get --property bounds` asks the reference's current AT-SPI component for
screen coordinates. `get --property states` uses the same flag ordering as
the tree. `is` returns applicability separately from the result.

The GTK tests compare disabled and checked flags in order, reread a checkbox
after each mutation, and check selection and expansion on a non-expandable
control. The MCP cases use a connection-local reference. The offline Firefox
tests compare live link, button and checkbox rectangles against the initial
snapshot, check a positive aria-expanded disclosure and preserve the focus
witness and pointer. The Linux comparison uses the v1.3.1 CLI.

The tests do not establish full state vocabulary, positive selection,
indeterminate checkbox applicability, moving target behavior or fallback to
saved geometry when a live rectangle is unavailable. Ferro currently reports
a null rectangle and live=false in that case.

The 0.28.0 clean build without submodules passed 147 macOS regressions
and 11 plugin and embedded suites. The 14 comparison and inventory suites
passed. The clean Linux artifact passed all 28 GTK tests and six Firefox
cases with the pinned executable present.

## 0.29.0 · Windows x64 inventory

The [native Windows comparison](../ci/test_windows.py) runs on an isolated
Windows runner. It starts a separate Tk process to keep its message loop
responsive while the CLI reads its windows. Both pinned agent-desktop
v1.3.1 and Ferro query the fixture. The test compares process identity,
Unicode titles, window IDs, geometry, focus, visibility and minimized
flags, checks process deduplication and observes pointer and foreground
preservation. The two clients share no snapshot or application cache.

The Windows provider uses Win32 window enumeration and limited process
queries. It links a cross-compiled Ferro object against the Windows SDK
and static CRT. No upstream executable or library ships in the package.
The CLI and MCP server share the observation functions. JSON framing,
protocol discovery and help generation also serve Linux and macOS.

This covers read-only discovery on one Windows x64 runner. Additional
work includes global sorting, Unicode name comparison, process access
failures, hung windows, high DPI, multiple displays, window churn,
timeouts, UI Automation, browser controls, input and embedded APIs.
Use the Windows-specific MCP configuration for native Windows clients.
Automatic Windows selection by the default POSIX manifests is unverified.

## 0.30.0 · Windows x64 accessibility observation

The CLI and MCP server share the Linux and Windows option parser and
the same typed snapshot and find contracts. The Windows SDK adapter
forwards COM interface calls. Ferro selects the window, walks the raw UI
Automation view, filters results, formats the tree, bounds traversal and
rechecks the process owner. The native fixture uses a separate process
with an active window message loop. Tests compare the button rectangle,
secure and disabled states, focus, pointer, window isolation and exact
name matching with the v1.3.1 CLI. The test password is synthetic.

The local HTML fixture runs in a disposable Edge profile with renderer
accessibility enabled. An initial Control View walk omitted the text child
of the link. The paired regression requires a link with a static text
descendant, a button, a checkbox, positive bounds, a disabled control,
a document and a secure input. The same link must be found by name, with
the foreground window and pointer unchanged. No browser debugging port
or screen recording is used.

Remaining work includes the full role and action vocabulary, reference
reuse across requests, equivalent depth and layout semantics, Unicode
filtering, provider timeouts and denial cases. IDs label a single
observation. Windows does not yet resolve them for actions. The traversal
budget is cooperative and cannot interrupt a blocked COM call. Secure
elements omit names, values and references even when the pin supplies
an ID. Browser coverage does not establish parity in ordinary profiles,
other engines or cross-origin frames.

## 0.31.0 · Windows live reference reads

The pinned Windows comparison uses a disabled button for role, title,
text, bounds, disabled state, visibility, selection, check and expansion
applicability. Edge uses a link selected by name and reads its current
rectangle from a later process. The fixture updates an editable field
after observation to verify that text and value are read live.

Named CLI and MCP sessions use the same volatile current-user registry
record. Unnamed MCP connections are independent. The cache contains a
random snapshot ID, monotonic time, window and process identifiers and
per-element SHA-256 digests of runtime ID, role, name and automation ID.
These digests support stale-target detection. They do not authenticate a
caller or authorize an action. A caller with access to the Windows account
can read or replace the record. No authorization decisions are stored.
Expiration is checked on access. Replacement overwrites the session value.

The native comparisons cover renamed controls, count-only searches,
session isolation, invalid times and reference replacement. Remaining
gaps include provider recreation, runtime ID reuse, exact fallback when
bounds disappear, positive expansion and selection cases, and concurrent
replacement during provider calls. Windows input and embedded APIs remain
unavailable.

## 0.32.0 · Windows field replacement and clearing

The Windows x64 CLI and MCP server expose nine operations. The native
fixture compares set-value and clear with the pinned agent-desktop CLI.
GetWindowTextW in the fixture checks Unicode text and the empty field
independently of the UI Automation readback. Both transports exercise
the same provider. Negative cases cover disabled, read-only, wrong-role
and replaced references, malformed MCP inputs and missing values.

The pinned driver exposed a password reference and activated the edit
window during comparison. Ferro deliberately withholds secure references.
On a stock Win32 EDIT, Ferro uses a bounded WM_SETTEXT on the UIA-resolved
child after checking its owner, parent, class, style and writable ValuePattern.
The fixture checks foreground, field focus and pointer position. Other UIA
providers can change focus when SetValue runs. A verified receipt describes
the field value only. Never automatically retry an uncertain result.

[Native Windows run](https://github.com/Helms-AI/ferro-desktop/actions/runs/52476857166/job/162341677726)
covered the stock control and Edge inspection. Browser and custom provider
edits, concurrent replacement during a provider call, complete upstream
error parity and the remaining Windows actions still require verification.

## 0.33.0 · Windows checkbox controls

Windows x64 offers twelve MCP operations and matching CLI commands.
The [Windows fixture comparison](https://github.com/Helms-AI/ferro-desktop/actions/runs/52480762828/job/162354604997)
checks the pinned CLI and Ferro against the same Win32 and Edge controls.
The native fixture reads BM_GETCHECK and counts BN_CLICKED at the parent.
The browser fixture counts DOM change events in the title of a local page.
A repeated check must skip delivery. The three-state comparison verifies
two steps from mixed to checked and from checked to off. The intermediate
step cannot claim the final state.

Both UIA Toggle and BM_CLICK activated the native background window during
development. For stock automatic checkboxes, Ferro verifies the class,
style, owner, child, control ID and live state before using BM_SETCHECK
and notifying the direct parent. It verifies the resulting UIA state.
Edge uses TogglePattern. No physical pointer or keyboard input is required.
Custom providers may change focus. State readback cannot guarantee that
the application committed its changes.

Invoke-only fallback, provider-specific timing, concurrent writers and the
full upstream lease and error metadata remain open. This evidence concerns
checkboxes and does not establish parity for other actions or platforms.

## 0.34.0 · Windows activation and focus

Windows x64 exposes fourteen MCP tools. The [native comparison](https://github.com/Helms-AI/ferro-desktop/actions/runs/52484195992/job/162366107429)
pairs the pinned driver and Ferro against stock buttons, an edit field and
a temporary Edge profile with a local page. The button fixture counts
parent notifications, checks the foreground and pointer, and verifies that
disabled, replaced, renamed and wrong-role targets do not deliver. The app
reports the focused native control independently of UI Automation. The
browser page counts actual button and link events and reflects text field
changes in its title. Unicode replacement and clearing require two
consistent UIA reads within a bounded polling loop after a single write.

Click may trigger navigation. Its receipt never promises an application
outcome. Invoke on a background stock button changed foreground during
testing. Ferro instead checks the native class, style, owner, child and
control ID before delivering a single BN_CLICKED to its direct parent.
Other buttons and links use InvokePattern, with an advertised legacy
default action considered only before any attempted delivery. The
legacy-only path still needs an independent fixture. Focus requires
explicit headed startup and compares the focused element with the
requested identity. The default MCP server rejects per-call overrides.

Exact timing, concurrent replacement, custom control behavior, wider
click roles, complete policy and error metadata, headed physical routes
and Windows embedded interfaces remain open.

## 0.35.0 · Linux and Windows disclosures

Linux ARM64 and Windows x64 each expose sixteen CLI operations through
MCP. The CLI parser and MCP schema for expand and collapse are shared
with macOS. The timeout applies to waiting for enablement. An immediate
check is allowed at zero. An action with uncertain delivery is never
automatically repeated. The provider uses a separate bounded observation
loop to confirm a change.

The [Windows run](https://github.com/Helms-AI/ferro-desktop/actions/runs/52488452425/job/162380412780)
compares a stock combo box and an offline Edge page with the pinned CLI.
The fixture queries the native dropdown and counts page changes through
the title. ExpandCollapsePattern moved the foreground on the native combo.
Ferro uses CB_SHOWDROPDOWN on the validated stock child and confirms its
UIA state. Other controls use the UIA pattern. Browser and native tests
check foreground and pointer independently of the action result.

GTK tests compare a GtkExpander with the pin and count notifications for
both requested states and repeats. Separate cases cover an enablement
delay, a zero timeout, invalid arguments, ordinary buttons and an immediate
reversal. Firefox changes aria-expanded and its page title on each event.
A changed title alone previously invalidated Linux CLI references. The
digest now checks process instance and window object path, then target
path, index, role and name. Old stored signatures require a fresh snapshot.

Outstanding cases include popup-only controls, controls with only a
directional AT-SPI verb, Windows Invoke fallback, simultaneous replacement,
full surface and auto-wait metadata, and exact timing under contention.

## 0.36.0 · Windows and Linux waits

The CLI and MCP share duration, window substring and accessible text waits.
Windows uses UI Automation and Linux uses AT-SPI. Each poll reads into a
temporary session. Only a successful text condition commits the new tree.
An exact count requires a complete traversal. A timeout reports text length
and leaves earlier references intact. Platform calls already in progress
can extend beyond the polling deadline.

The native suites check delays, case-insensitive titles, positive and zero
counts, timeout privacy and live reference reuse. GTK changes a label after
a delay. Firefox compares a link wait with the pin, and Edge compares the
window identity returned by a title wait. These cases do not establish
parity for multiple windows, every text normalization rule, element
predicates, actionability, menu transitions or lifecycle events.

## 0.37.0 · Live element waits

CLI and MCP on Windows and Linux accept exists, visible, enabled, value
and actionable predicates. The shared poller uses a monotonic deadline
and reports the last observation on timeout. It checks live identity on
each poll and returns reference failures without invoking an action.
Value evidence reports Unicode scalar counts and equality only. A secured
or removed field cannot satisfy an earlier reference by returning empty text.

The native fixture suites compare all five positive predicates and
redacted timeout evidence against the pin. GTK exercises disabled controls,
a delayed enablement, session isolation and a field becoming protected.
Windows changes the value through the fixture while the wait is pending.
Firefox uses the link reference from a text wait for a second visibility wait.

Remaining differences include complete actionability evidence, bounds
stability sampling, visibility fallback when a provider lacks state,
non-text values, type delivery and exact retry policy for transient native
errors. A native read can outlast the deadline. A late observation cannot
produce a successful element wait.

## 0.38.0 · Windows and Linux lifecycle waits

CLI and MCP accept app-launched, app-terminated, window-opened,
window-closed and focus-changed. The first observation establishes the
baseline. Identity includes PID, process instance and, for windows, the
native window ID. Exact title and ID filters apply to changes. Window
loss alone cannot establish process exit while the same instance is
still observable. An absent named app on an initial disappearance wait
sets target_unresolved. A temporary inventory keeps caller references intact.

The Linux and Windows suites compare a window closure with the pinned
driver. GTK starts and stops a second process. Firefox changes the title
of an existing page, then a fixture changes window focus under Xvfb.
Win32 withdraws and restores a window before ending the owning process.

Polling can miss short transitions. The Windows inventory covers visible
window owners and Linux depends on AT-SPI registration. Native event
subscription, surface events, exact transient-error handling, scoped
focus loss, and every ambiguity and process-reuse case remain unverified.

## 0.39.0 · Native menu state and surface events

The CLI and MCP share menu-open and menu-closed conditions plus
surface-appeared and surface-dismissed events. State waits inspect the
first observation. Event waits compare subsequent identities scoped to
the original app instance. Surface probes do not replace session trees.

GTK fixtures expose a showing popup item below a checked menu button
and a transient modal dialog. Win32 fixtures use a native popup menu and
an owned message box. Windows reads GUI thread flags, UI Automation
menu roots and the modal window property. Linux scans the AT-SPI tree
with a time, depth and node bound and skips web document contents.
The tests exercise both directions and confirm a dialog alone leaves
the menu closed. Native UI changes are initiated by the fixtures.

Gaps include nested Windows UI Automation menus, custom popovers, web
document surfaces, incomplete native reads, exact error evidence and
rapid transitions between polling samples. Focus-based selection with
multiple same-name instances is not verified. These checks do not claim
full surface enumeration or interaction parity.

## 0.40.0 · Linux and Windows surface inventory

The CLI and MCP inventory share the event sampler. Compare PID and the
multiset of surface records against the pinned agent-desktop on the same
GTK and Win32 fixtures before and after dismissing menus and dialogs.
The Firefox ESR comparison checks window identity and reuses a prior
reference. The nested GTK fixture checks that a traversal limit retains
the known window and reports incomplete classification. AT-SPI skips web
document content during this scan.

These tests leave ordering, hidden applications, custom nested popovers,
menu decorations, and exact timing and error equivalence unverified.

## 0.41.0 · Linux X11 display inventory

`ci/test_linux.py` exercises the CLI and MCP on Linux ARM64. In the paired
suite, compare the entire JSON response with agent-desktop v1.3.1 in a
private Xvfb session, including the `unix:` alias, a missing Wayland socket
with and without X11, an unset display and a missing X server. Xvfb has
one monitor without an explicit primary, exercising the primary fallback.

The Linux binary links libX11.so.6 and libXrandr.so.2. Monitor listing
requires RandR 1.5. Scale is the X11 default of 1. Native Wayland and
Mutter scaling remain open. Socket existence does not prove reachability.
Refused connections, stale socket files, disconnected servers, request
deadlines and multiple physical monitors still need comparison.

## 0.42.0 · Windows display inventory

`ci/test_windows.py` compares the full list-displays envelope with the
pinned Windows CLI and checks the MCP result between a search and a live
reference wait. The desktop fixture checks focus and pointer preservation.
The Windows SDK callback copies monitor handles into a bounded buffer.
Ferro reads monitor coordinates and effective DPI, then orders and formats
the rows through the same code as Linux. Enumeration fails above 256
monitors. Failure to read one monitor or its DPI fails the whole request.

The hosted Windows runner covers a single monitor. Mixed DPI, physical
multi-monitor layouts, device removal mid-call and exact failure
diagnostics still need verification.

Signed origins initially wrapped to unsigned values in both providers.
`test_negative_origin` compares a partially off-screen GTK window and
a Tk window on Windows against the pin. `ci/test-linux-pin.sh` launches
`ci/test_randr.py` on a separate disposable Xvfb screen. Three temporary
RandR monitors plus the server screen cover primary-first ordering,
ID tie-breaking and negative coordinates on both axes. This exercises
the shared renderer without assuming Windows hardware topology.

## 0.43.0 · Linux accessible scroll-to

The Linux CLI and MCP use the same qualified reference, session validation
and AT-SPI Component.ScrollTo dispatch. Compare Firefox ESR in an offline
profile with a separate focused window. A nested scroll area starts with
the target more than 2500 pixels below the visible page. Check refusal
with the window partly outside the display, a skipped visible control,
one verified reveal and a skipped repeat. The fixture independently
observes the target with IntersectionObserver. Check pointer coordinates
and the focused X11 window after requests. GTK tests compare a visible
target and a missing-bounds timeout against the pinned Linux CLI.

Open cases include scrollbar value fallback, minimized or hidden windows,
compositor differences, detailed wait telemetry, action leases and complete
deadline equivalence. Timeout applies to bounds preflight. Verification
can take another second. The operation does not inject wheel input.

## 0.44.0 · Windows UI Automation scroll-to

The Windows provider resolves qualified references through its existing
session and identity checks. It uses ScrollItemPattern once and checks
visibility against a scroll ancestor or the window. Linux and Windows
share request parsing, timeout and delivery receipts.

The disposable Edge test in `ci/test_windows.py` reveals opposite ends of
a nested scroll area, first with the pin and then with Ferro. It checks
the page's IntersectionObserver report, foreground window and pointer.
The Ferro path transfers a CLI find result to MCP and uses CLI on the way
back. A separate Tk control exercises unsupported delivery. Open cases
include a direct provider declining a supported call, unavailable UI
Automation providers, long-running calls, minimized windows and exact wait
telemetry.

`tests/fixtures/scroll-window.ps1` creates a WPF ScrollViewer containing
buttons without their own ScrollItemPattern. Separate instances for each
driver report the top and bottom offsets through their titles. The tests
require actual delivery in each direction and sample the pointer and the
foreground window. The pinned WPF ancestor scroll activated the target.
Ferro requires headed permission for a background WPF ancestor write.
The test checks the refusal, verifies the original foreground and offset,
then permits activation and compares the resulting scroll. This deliberate
difference preserves the default focus boundary. Horizontal, oversized and nested mixed-process scroll
ancestors still need independent fixtures.

## 0.45.0 · macOS accessible scroll-to

The CLI, MCP and embedded action 13 share reference resolution, permission
checks, preflight and the interaction lease. The WebKit fixture independently
reports viewport entry in a nested scrolling page with IntersectionObserver.
The C action test exercises both the pinned client implementation and Ferro.
The AppKit fixture checks full button visibility after moving down, right
and back to the origin. It checks that the background app stays inactive.
Both CLI fixtures compare the pointer position before and after the action.

The pinned native probe reported success when only part of the button was
visible. Ferro checks containment at the scroll area and can move farther.
Scrollbar adjustments are bounded to ten steps. Very long documents,
oversized targets, partially clipped elements, inert providers and physical
wheel fallback remain outside verified parity. A failed delivery check is
unsafe to retry automatically.

## 0.46.0 · Headed macOS feedback and Chrome window selection

Window resolution and reference revalidation use the native window ID
within the selected process. Chrome can append a profile name to AXTitle
while Quartz reports only the document title. The macOS build uses the
private ApplicationServices symbol `_AXUIElementGetWindow`, which may
change with macOS. It still requires Accessibility approval.

The WebKit profile fixture intentionally reports different window titles.
It verifies a real form submission after non-activating highlights, measures
the overlay lifetime, checks the rim, halo and viewport size, and checks
cleanup. The physical mouse test substitutes an isolated event provider.
A live Chrome check followed the Projects link on helms.ai and then
highlighted nine project names without activating them. The recorded page
border remained visible in all 90 frames sampled over nine seconds.
This covers a single foreground page layout. Profile launching, arbitrary
tab selection, obscured or moving windows and cross-platform visual feedback
remain outside this evidence. The multi-reference highlight is a Ferro
extension. Each one-second dwell begins after the glide and accessibility checks.

## 0.47.0 · macOS directional scroll

The AppKit fixture exposes horizontal and vertical scrollers and independently
reports their normalized positions and application activation state. Run
`PYTHONPATH=tests python3 -B ci/test_scroll_live.py` with the pinned driver
staged, then `python3 -B -m unittest discover -s tests -p test_scroll.py` with
Ferro. The same assertions cover the default three units, one-unit reverse
movement, both horizontal directions, zero wait, amount bounds, unsupported
button targets, and an accepted action at the end of the viewport. The latter
has unverified delivery. The C client in `ci/test_action_abi.py` checks all
four direction enum values with kind 12 and independently reported offsets.

The macOS implementation supports scroll areas exposing native page actions
or scrollbars. Writable normalized scrollbars move by one tenth of their
range per unit, clamped to the endpoints. The provider also tries advertised
increment, child and page actions. Delivery failures after a partial sequence
are unsafe to replay. The tests do not establish parity for other roles,
custom browser containers, every fallback or error detail, physical wheel
input, Windows or Linux directional scrolling.

## 0.48.0 · Event identity across window title changes

A Linux close event intermittently reported an empty title. The GTK
fixture now includes a separate rename before destruction. The pinned
driver reports the original title. The previous Ferro build returned the
new one. The delivery comparison uses window ID and process identity and
preserves the first observed payload during the wait.

On macOS, the fixture changes a window title while concurrent clients
watch for the old title closing and the new title opening. Both must
stay pending through the rename. Filtered and unfiltered close receipts
are compared with the pinned driver after the window is hidden. The
Windows tests use a renamed Tk window and check both its title and ID.
Polling can miss short transitions or identity reuse between samples.

## 0.49.0 · Event observation retries

The event loops use the retry rules in the pinned agent-desktop
`commands/wait_event.rs` for TIMEOUT, APP_UNRESPONSIVE and ELEMENT_NOT_FOUND.
The first complete observation establishes the baseline. Failed observations
leave the pinned process, window history and deadline unchanged.
Timeout evidence includes the last transient error when present.

The Linux GTK test interrupts AT-SPI reads before and after the baseline,
checks recovery on sheet appearance and bounds the duration and sample count
for persistent failure. The macOS fixture injects malformed focused-window
values while four surfaces remain open. It also checks that disabled AX and
an invalid handle after reacquisition stop polling with native evidence.
Both probes substitute reads only in test binaries. Windows shares the Linux
event loop but has no equivalent fault injector. These probes exercise
APP_UNRESPONSIVE directly. They do not establish every provider's mapping
of native timeouts or missing elements, or guarantee detection between polls.

## 0.50.0 · Windows directional scroll

The Windows CLI and MCP expose 21 tools. The macOS and Windows providers
share parsing, defaults and schema for `scroll`. Windows uses the selected
element's UI Automation ScrollPattern. Identity and session checks precede
each step. Percentage or rectangle changes provide evidence of movement.
The background WPF activation guard also applies to directional scroll.
It requires an explicitly headed host even where the pin permits activation.

Run `ci/test-windows.ps1` on a disposable Windows x64 desktop. The
`ScrollViewer` tests run a PowerShell WPF viewport against both drivers,
observing its title, focus witness, pointer, axis errors and edge receipts.
Ferro also consumes CLI refs from MCP, checks a zero budget and interrupts a
multi-step request when the viewport name changes. The fixture does not
prove behavior under every UIA failure HRESULT, on embedded cross-process
controls, or in virtualized browser lists. Linux XTEST scrolling and Wayland
refusal remain separate gaps.

## 0.51.0 · Linux directional scroll

Linux ARM64 now exposes 21 CLI/MCP operations. The reference is
agent-desktop v1.3.1, in particular the Linux scroll capability table,
physical target validation and XTEST wheel plan. The shared parser supplies
direction, amount and timeout. AT-SPI provides the target, bounds and
hit-test path. The physical route requires an explicitly headed process.
Wayland and missing-display sessions omit the physical action. A real
Wayland compositor has not been tested.

Run `sh ci/test-linux-pin.sh plugin/runtime` and
`sh ci/test-firefox.sh plugin/runtime .build/linux-pin/agent-desktop`.
These use independent Xvfb displays, private session buses and offline
containers. The GTK fixture observes actual offsets, wheel counts, pointer
coordinates and focus in both binaries. Ferro-specific cases cover an
occluding popup, interruption by pointer displacement, anonymous versus
named MCP sessions, unsupported targets, malformed arguments, zero budget
and simulated Wayland inventory. The test samples the X11 border and halo
through 4.7 seconds, checks at least five seconds elapsed and verifies
cleanup. A refused delivery to a covered target shows no indicator.

On Firefox ESR in Openbox, the pin returns pointer_hit_unproven for the
web area. Both binaries refuse physical input without moving the pointer.
A separate semantic scroll-to reveals the Return policy button, verified
by IntersectionObserver. This is not evidence of successful physical
browser scrolling. The test does not assert identical native diagnostics.

Ferro checks the active frame, AT-SPI hit path, X11 frame origin and
client PID. It checks pointer position and modifiers before each notch.
The pin groups up to ten notches per burst. Ferro stops on an interrupted
target and reports partial delivery. The X11 feedback uses input-transparent
Shape windows and extends the reply time independently of the input deadline.
Current evidence covers a single 24-bit Xvfb screen with Openbox and GTK,
not general compositor behavior, multi-monitor layouts, all eligible roles,
native grabs, mixed-DPI calibration or the full auto-wait telemetry contract.

## 0.52.0 · macOS headed feedback

A headed MCP session owns a click-through blue screen rim from startup
through idle waits until EOF, with a five-second minimum. Window and web
targets use an eased overlay cursor. Explicit mouse moves also interpolate
Quartz events and stop on unexpected displacement or a held button.
The tests sample actual panel pixels and use a substituted event sink for
pointer movement. They do not verify physical delivery on a live desktop.
The display set is captured at startup. The attended one-shot helper,
Linux X11 and Windows UIA paths are unchanged.

## 0.53.0 · Linux pointer movement and session feedback

Linux ARM64 adds `mouse-move` and `desktop_mouse_move` for 22 operations.
The CLI coordinate parser, MCP argument validation and eased trajectory
are shared with macOS. The pinned [Linux motion plan](../deps/agent-desktop/crates/linux/src/input/mouse/pointer_plan.rs)
rounds coordinates and schedules a single move. Ferro sends multiple XTEST
motion events, checks pointer state before each and verifies the final
pixel. The receipt preserves the requested target and adds the actual
position and event count. This deliberately differs from the pin's
unverified delivery. Motion can trigger hover effects along the path.

[Private Xvfb tests](../ci/test_linux.py) compare headless denial, invalid
coordinates, physical destination, focus and wheel counts with v1.3.1.
The GTK fixture samples intermediate positions and interrupts movement.
Tests also cover MCP validation, Wayland refusal, persistent idle screen
feedback, cleanup and rechecking the wheel receiver. The screen rim uses
the X11 root geometry at startup. Hot-plug, independent X screens,
extended buttons, physical hardware and Cua parity remain unverified.

## 0.53.1 · macOS visible feedback timing

During 0.53.0 packaging, a CLI highlight on a busy Mac showed its panel for
4.87 seconds. The CLI now counts the minimum from arrival at the first
target. MCP keeps its screen rim through idle periods and measures the
remaining hold at EOF from the latest arrival. A local diagnostic injected
850 ms of setup latency into an isolated test build and observed the
actual overlay. Timing still depends on the display server and scheduler.

On this host both 0.52.0 and 0.53.0 sometimes exhausted a 250 ms wait
restoring the saved reference before the first observation. The timeout
reported null last_observed. This is still an open timing limitation.

## 0.53.2 · macOS headed navigation and saved references

A full-display recording showed the screen rim surviving navigation while
the pointer halo disappeared behind the replacement window. In a local
WebKit replay, the Mouse.c event sink replaced physical event delivery.
Before the fix, the layer 26 panel vanished on AXPress. With the fix, the
same layer 26 and 27 window IDs survived the click, with a separate
window-relative border. Focusing a different control removed the old
pointer panel and kept the same screen rim. This checks panel ownership.
It does not verify every compositor frame or a new physical tour.

The CLI and MCP highlight timers start each one-second dwell on arrival.
The five-second minimum still applies. The timing and read-plan tests
run separately with the pinned Ferro compiler.

Saved-reference waits still charge resolution against the caller's
deadline. The macOS provider verifies the saved window ID, owner,
process instance and accessibility path. A local WebKit Search button
probe went from three global window enumerations to none and from 171
scalar attribute requests to 71 scalar and batch requests combined.
The neighboring text field was not read during this restore. Snapshot,
search and Cua revision projections retain their original evidence.
A busy application can still exhaust a short deadline before observation.

## 0.54.0 · Reference-entry layout on macOS arm64

The pinned ABI 7 library and Ferro return 200 bytes for
`ad_ref_entry_size()` and 224 bytes for `ad_exact_ref_entry_size()`.
The exact entry uses structure version 2. Its process instance starts
at byte 208 and its identifier namespace starts at byte 216.

Clang record dumps matched for both entries and their seven nested types.
A local C11 and C++17 client linked each header against both libraries
and checked the sizes and offsets without creating an adapter. Separate
signedness checks cover the identifier type. Inserting an extra word
into the geometry, base entry or exact entry failed the header assertions.

The pinned resolver and exact action API validate caller evidence but refuse
to act on records without retained capture proof. The macOS implementation
follows this contract. Local differential probes compared 132 resolver
calls, two destroyed-adapter cases and 133 action calls with the pinned
library. Each checked the return code, thread-local diagnostic fields,
delivery disposition and cleared output. Cases included both valid and
invalid geometry fingerprints, malformed UTF-8, oversized fields, unknown
surfaces, missing array pointers, invalid policies and key modifiers.
A separate sweep checked 720 combinations across all 80 named roles,
including case, whitespace, invalid compound names and mutable values.
The probes issued no input. Passing these checks does not establish
support for opaque handle operations or other platforms.

Together the four APIs raise the macOS export count to 57 of 89.

### String ownership on macOS arm64

The [C client](../tests/fixtures/displays.c) passes a caller allocation to
`ad_free_string` and verifies that the caller still owns it. It also releases
a version result twice and passes null. Ferro tracks live result addresses
under a lock. As in the pinned implementation, an address alone cannot
distinguish a stale pointer from a new result allocated at the same address.
Callers must release each owned result once and discard the pointer.

## 0.55.0 · Embedded clipboard on macOS arm64

The [Objective-C client](../tests/fixtures/clipboard.m) uses a private
pasteboard in its own process. It compiles against both the pinned and
packaged declarations. It checks owned results, Unicode, absent text,
invalid input, size limits, interior NUL, stale handles and explicit clears.
A controlled pasteboard simulates competing writers and partial failures.
The library checks the change count before cleanup and marks uncertain
delivery unsafe to retry. A change count check and a mutation are separate
AppKit calls, so they cannot exclude all races.

Run `python3 -B ci/test_embedded.py Embedded.test_clipboard_abi` after
building the library. These tests exercise Ferro against the reference
headers. The upstream helper process, timeouts, live general pasteboard,
other platforms, CLI and MCP clipboard behavior remain separate checks.

## 0.56.0 · macOS clipboard text over CLI and MCP

[Private pasteboard tests](../ci/test_clipboard.py) link a test-only AppKit
initializer into a disposable executable. They exercise agent-desktop CLI
commands, Cua calls, and both protocols in the same MCP process. The tests
cover opt-in text disclosure, Unicode, rejected duplicate and unknown
fields, missing text after clear, malformed stdin and bounded input.

The tests do not read the user's clipboard or establish full parity.
Image and file transfer, automatic format selection, cross-process input
leases, helper deadlines, restricted policy and the Linux and Windows
providers remain open. The Cua embedded catalog is unchanged.

## 0.57.0 · File references on macOS arm64

Run `python3 -B ci/test_clipboard.py` with the macOS compiler staged.
The [private pasteboard fixture](../tests/fixtures/private_pasteboard.m)
keeps the user's clipboard isolated. The tests check CLI and MCP file
lists, Unicode, percent encoding, duplicate paths, Cua symlink resolution,
redacted failures, mixed inputs, overlong lists and missing files.
A simulated change during format discovery must fail the read. Failed
writes clear partial content only while the revision still matches.
Literal and escaped NUL characters and remote URL hosts fail closed.

This verifies Ferro against the pinned contracts on a private board.
Live cross-application transfers, helper leases, hard deadlines, policy,
image and auto modes, exact error envelopes and other platforms remain
open. Agent-desktop currently takes file arguments ahead of positional
text. Ferro rejects mixed writes to avoid silently discarding input.

The [agent-desktop comparison](https://github.com/vercel-labs/agent-desktop/compare/b0b7277bea09b770ef9d1fb45aad667bc432cd57...433a9ca3624e44ebdd56827e9b5017fb19803a32)
spans 179 commits. Its macOS file URL implementation matches the pin,
but newer clipboard writes require an interaction policy check.
The [Cua comparison](https://github.com/trycua/cua/compare/529243667397abaec5f178035920cc041aed98c6...8c1d9816a677ded88f88e55501b79eefdaeb3cc9)
spans 284 commits. Core and macOS clipboard implementations match the pin.
The contract manifest changed. Both repositories exceeded the comparison
file limit, so these direct file checks leave broader drift unresolved.

## 0.58.0 · PNG and automatic clipboard selection on macOS arm64

The [private clipboard suite](../ci/test_clipboard.py) tests a one-pixel
PNG through the agent-desktop CLI, MCP and Cua image writes. Readback
checks the original bytes, dimensions and mode 0600. Automatic selection
covers files, PNG, text and empty contents, including mixed-format priority. Named sessions get separate
mode 0700 export directories even when their names differ only by case.
The global pasteboard remains shared. A symlink destination fails without
replacing the link.

The native implementation checks PNG dimensions, chunk boundaries and
checksums, the inflated scanline size and ImageIO status. Corruption
tests include truncation, trailing bytes and invalid compressed data
with a valid chunk checksum. The implementation uses macOS ImageIO and
system zlib. Neither reference product ships with the runtime.

Still open are broader image and color
formats, maximum-size and interlaced fixtures, output retention and
cleanup, session lifecycle integration, exact error details, deadlines,
permission prompts, helper isolation, cross-application transfers and
the Windows and Linux providers. Cua image writes currently accept PNG
only. The embedded catalog has not changed.

## 0.59.0 · Embedded background launch on macOS arm64

Run `python3 -B ci/test_launch.py` after building the library. The
[Objective-C client](../tests/fixtures/launch.m) overrides application
lookup only in its own process to resolve a unique disposable test
bundle. Launch Services starts a real accessory application. The client
checks the title, PID, background state, process identity, reattachment,
windowless launch, invalid identifiers, timeout bounds, zeroed failure
output and safe repeated field release after destroying the adapter.

The tests compile with both the shipped and pinned headers. The name
lookup and windowless cases use the shipped header. These tests do not
exercise installed-app discovery or the upstream runtime. The current
implementation uses the older synchronous NSWorkspace launch selector
with asynchronous, background and no-recents options. Explicit prompt
and substitution controls, hard cancellation, interaction leases,
startup settling, ambiguous installations, full launch options and
detailed failure dispositions remain open. CLI, MCP, Linux and Windows
launch implementations are separate work.

## 0.60.0 · Embedded application close on macOS arm64

The [launch client](../tests/fixtures/launch.m) checks the exact bundle
path and unique identifier before asking the embedded API to close a
disposable accessory app. The bundle and name launch cases cover both
graceful and forced exit. The client still owns its window fields
after exit. Synthetic candidates abort on any delivery during tests for
protected bundle components, multiple matches and replacement between
resolution and revalidation. The tests run via `python3 -B ci/test_launch.py`.

Pending checks include real PID reuse, blocked save dialogs, slow exit,
cross-process interaction leases, richer error metadata, same-user
permissions, CLI and MCP close and Linux and Windows providers.

## 0.61.0 · Linux X11 clipboard reads and clearing

[Linux tests](../ci/test_linux.py) use GTK and private Xvfb on arm64
with the host display disconnected. Tests cover quoted Unicode text,
trailing newline, empty content, absent owner, invalid arguments, CLI
and MCP, missing display and Wayland refusal. A paused fixture owner
must return TIMEOUT while the same MCP connection still answers a
catalog query. Run `sh ci/linux-package.sh` to reproduce.

Each read opens a private X connection and uses an unmapped requestor
window. Replies are matched to the selection, target and property.
The current direct transfer limit is 1 MiB. Incremental delivery,
legacy text targets, images, file lists, clipboard ownership, native
Wayland support and hard cancellation during X server stalls are open.
The pinned executable and Ferro return matching JSON for three text
read forms and a clear receipt. The pin clears a populated selection
and Ferro clears the empty selection. A separate MCP test verifies
clearing populated GTK content, invalid input and refusal on Wayland.
Races with other owners and clipboard managers remain unverified.

## 0.62.0 · Linux X11 incremental text transfers

The pinned agent-desktop and Ferro each read all six million Unicode
characters (18 MB) from GTK under private Xvfb. A second test asks
Ferro over MCP for 64 MiB plus one byte, checks the explicit size error
and queries the catalog on the same connection after refusal.

The requestor subscribes before deleting the INCR header, acknowledges
each property and validates UTF-8 after assembly so a character can cross
chunk boundaries. All chunks share the initial wait deadline. The 64 MiB
limit applies to source bytes before JSON encoding. A blocked X server
can still delay synchronous Xlib calls. Mid-transfer owner replacement,
malformed chunks and cancellation still need dedicated
tests. See [the Linux suite](../ci/test_linux.py).

Ferro queries up to 4,096 advertised targets and prefers UTF8_STRING,
then text/plain;charset=utf-8, text/plain and finally Latin-1 STRING.
GTK owners offering each of the last three in isolation return the
same accented text through both executables. Target list overflow,
mixed offers, embedded NUL and malformed data need further comparison.

## 0.63.0 · Linux clipboard file references

The private GTK fixture advertises either text/uri-list or
x-special/gnome-copied-files. The CLI and pinned agent-desktop agree on
accented local paths, spaces, an escaped hash, a literal plus sign,
case-insensitive localhost, mixed line endings and skipped remote hosts.
They report absent content for a remote-only list and reject a malformed
escape after valid paths. MCP tests cover both file aliases, refusal
without partial data and requesting text after a file read.

The reader never opens or normalizes a path. Mixed-target priority,
auto format selection, image handling, encoded NUL, owner replacement
and native Wayland remain open. See [the Linux suite](../ci/test_linux.py).

## 0.64.0 · Linux clipboard_read privacy

The [pinned contract](https://github.com/trycua/cua/blob/529243667397abaec5f178035920cc041aed98c6/libs/cua-driver/contract/manifest.json)
and core backend distinguish clipboard types from text disclosure.
The GTK fixture traces requests for the text target. With include_text
absent or false, the trace remains empty, the list is sorted and unique
and structured text is null. With explicit opt-in, only the structured
result carries the text. A simulated Wayland session returns unavailable
and the connection answers the next catalog request. See the
[Linux tests](../ci/test_linux.py).

The [Cua Driver Linux arm64 release](https://github.com/trycua/cua/releases/tag/cua-driver-rs-v0.87.0)
is a second reference at 58fd2cf7. It differs from source pin 52924366.
Both use clipboard-rs 0.3.5 and the same Linux clipboard backend file.
The core registration and input parsing changed. The release binary
archive SHA-256 is
`3891e5b76ecb86f8247401942aecf3a82b31945206a0191abf8e8754fc104003`.

In network-isolated Xvfb with private HOME, start the reference daemon
with `cua-driver serve`. Run each CLI with `call clipboard_read '{}'`
and again with `'{"include_text":true}'` against the same GTK fixture.
Exit status and decoded JSON matched for all 16 calls per binary.
The eight cases were no owner, empty text, standard GTK text, UTF8_STRING, STRING, text/plain,
text/plain;charset=utf-8 and text/uri-list. The reference omits TARGETS,
MULTIPLE, SAVE_TARGETS and TIMESTAMP and reads text only for an advertised
UTF8_STRING among those offers. The agent-desktop interface separately
supports the three alternate text targets.

Exact source-pin runtime behavior, malformed atom handling, large catalogs,
permission policy, cancellation, telemetry auditing and isolation across
display servers still need evidence. The clipboard is shared across
session labels. An absent owner returns clipboard_unavailable, while an
empty text offer returns an empty string on request. Native Wayland and
Windows remain open.

## 0.65.0 · Linux native window inventory

Under private Xvfb and Openbox, run the GTK fixture with `--windows`,
then with `--windows --minimize-peer`. Compare `call list_windows`
against the same live Cua Driver arm64 release as 0.64.0. For each pair,
request all windows, the fixture PID, that PID with on_screen_only true
and an absent PID. All eight exit statuses and parsed JSON results matched.
The [Linux suite](../ci/test_linux.py) checks native IDs, client geometry,
stacking, filtering, CLI and MCP agreement, invalid requests, recovery
and refusal on Wayland or a missing display.

The implementation reads EWMH properties with XCB and keeps AT-SPI
identifiers separate. The PID property is untrusted client metadata.
No use of this inventory grants input. A second run without a window manager also
matched all eight calls. In this case the driver reads mapped, titled
root children in stacking order. A minimize request without a window
manager does not establish that a window was minimized. The unordered
client-list fallback still needs direct tests. Nested frame traversal,
XRes fallback, window-manager diversity,
malformed properties, races, bounded cancellation, exact source-pin
comparison and native Wayland are open. The property limit is 64 KiB.

## 0.66.0 · Linux app discovery

The Linux CLI and MCP expose `list_apps` separately from the accessibility
inventory. A private XDG home overrides a duplicate system launcher.
The [GTK tests](../ci/test_linux.py) cover hidden entries, a non-application
entry, field code removal, the launcher timestamp, two windows belonging
to the fixture PID, case-insensitive StartupWMClass and invalid arguments.

In the isolated Linux arm64 comparison with Cua Driver 0.87.0, filter
both responses to the test process and fixture desktop IDs and sort
by PID. Without a matching class the two rows matched. With a matching
StartupWMClass the single merged entry matched. These comparisons do
not verify the entire catalog, ordering or exact source pin.

Ferro reads process status and regular desktop files up to 1 MiB.
Tests exclude symlinks, pipes, oversized files and embedded NUL. It
does not read process command lines. Executable-based association,
multi-process launchers, overlapping window classes, desktop file
symlinks, localized entries, missing window providers, race handling,
restricted process visibility and native Wayland remain open. Never
use a desktop entry or client-supplied PID to grant control.

### Windows Unicode clipboard read

The Windows provider borrows CF_UNICODETEXT and converts up to one
million UTF-16 units. The CLI and MCP share format parsing with Linux.
Only text is enabled on Windows. The hosted Windows.test_clipboard_get
fixture requires a fresh, empty disposable clipboard. It checks missing
text, lock contention, recovery, Unicode against the agent-desktop pin,
invalid MCP input and the clipboard sequence after repeated reads.

In Windows run 52681521793 the pin returned APP_UNRESPONSIVE for
a stalled window while Ferro reported missing data. A bounded WM_NULL
probe now precedes format checks. A responsive owner can still stall
later during delayed rendering. Run 52681764364 distinguished a held
empty clipboard (missing text) from held Unicode data (TIMEOUT). The
format is checked before opening and again inside the lock.

Open gaps include sequence changes during reads,
deadline and cancellation behavior, malformed and oversized payload
fixtures, image and file formats, writes, clearing and Cua clipboard APIs.

### Upstream comparison on 2026-12-29

The [Cua manifest at 65dd6a8](https://github.com/trycua/cua/blob/65dd6a8d2cc2bd6853362ac2e071e81294e2307f/libs/cua-driver/contract/manifest.json)
still reports 0.12.0 after 297 repository commits since the pin. Compare
actual schemas when testing a newer driver. The Windows and core clipboard
files have identical Git blobs at both revisions. Additional open checks
on macOS, Linux and Windows include the following.

- Open — `active_context` reports the frontmost app and window without a tree
  walk. Verify protected title and document redaction.
- Open — Compare macOS screen-lock probes under contention with [8fbb395b](https://github.com/trycua/cua/commit/8fbb395b).
  Verify that an unknown result blocks delivery, a late response cannot
  override a newer lock signal, and a short client deadline does not
  prevent a later reader from recovering.
- Open — Compare concurrent Open/Save panel detection and shared-display
  cropping after a window change or process ID reuse. Exercise the
  250 ms lifetime and timeout behavior without using private documents.
- Open — `screen_lock` reports session state. Check `after`, `timeout_ms`,
  cancellation and session isolation on disposable desktops.
- Open — Compare `display_id` and `capture_filter` on `get_desktop_state`,
  `capture_filter` on `get_window_state` and non-primary display IDs in
  `parse_visual_regions` output.
- Open — Exercise updated target schemas on `click`, `drag`, `hover`,
  `press_key`, `scroll` and `type_text` with valid and empty IDs.

The [agent-desktop Windows reader at 433a9ca](https://github.com/vercel-labs/agent-desktop/blob/433a9ca3624e44ebdd56827e9b5017fb19803a32/crates/windows/src/input/clipboard/mod.rs)
factors owner responsiveness into a separate decision. The session and
text conversion files match the pin. Full cross-repository drift remains
open because both GitHub comparisons reached the 300-file limit.

### 0.68.0 Windows file references

Run 52682123264 confirmed the Windows pin returned the two ordered
Unicode paths and Ferro rejected the file format. The CLI and MCP now
accept file-urls, file_urls and fileurls. CF_HDROP decoding checks the
header, wide-character flag, offsets, final double NUL and resource
limits before returning paths. No filesystem access is required.

The hosted fixture uses nonexistent paths with spaces, punctuation and
non-ASCII names. It also checks missing text, repeated reads, the
clipboard sequence number and refusal of 1,025 paths. Malformed native
buffers, ANSI lists, delayed rendering, cancellation and live owner
changes still need isolated test evidence. Images, auto selection,
writes and Cua clipboard operations remain open on Windows.

### 0.69.0 Windows clipboard format discovery

Run 52682992578 reproduced the missing Windows clipboard_read tool.
The hosted fixture compares explicit text and metadata-only responses
against [Cua Driver 0.87.0](https://github.com/trycua/cua/releases/tag/cua-driver-rs-v0.87.0)
through direct legacy MCP. This executable differs from the source pin.
The pinned Windows backend uses clipboard-rs 0.3.5 and clipboard-win
5.4.1. Their archive checksums match Cargo.lock. Both the reference
binary and its dependencies are excluded from the plugin.

Ferro lists the format names under the clipboard lock. Only explicit
text requests call GetClipboardData. Linux and Windows share input
validation, output fields and MCP summaries. The hosted comparison
checks sorted distinct names and the privacy flags on Unicode text.
The 256-format ceiling is a Ferro limit. Registered format edge cases,
owner changes, cancellation, failures, unavailable sessions and writes
remain open. The tests exercise a disposable interactive runner only.

### 0.70.0 Windows window inventory

Run 52683974749 established that the Cua reference includes the visible
tool palette omitted by agent-desktop. Run 52684377337 reproduced the
missing list_windows tool after checking the fixture PID and the empty
case. The driver at 0.87.0 returns _legacy_windows in addition to
windows and current_space_id. The pinned wire projection omits the
legacy array. Ferro retains it for compatibility with the live release.

The Windows provider filters the PID before reading titles, checks
ownership again after observing bounds and ranks the resulting rows
front to back. DWM extended frame bounds take precedence. The walk is
limited to 4,096 top-level handles. The live test compares structured
MCP and CLI results, including a visible tool palette, a hidden window
and an absent PID. Immersive shell order, restricted processes, Unicode
case folding in app filters, minimized geometry, recycled handles, exact
summary text and multiple displays remain open.

### 0.71.0 Windows clipboard sequence changes

In run 52685525097 the hosted fixture changed its empty clipboard during
the first or both owner probes. The agent-desktop pin sampled twice. It
returned missing text after one change and TIMEOUT after two. Ferro
originally sampled only once. The shared agent-desktop CLI and MCP read
now checks the sequence around the entire request and discards unstable
successes. Other failures return immediately. Cua format discovery has
a separate single-lock contract. Changes during delayed rendering,
hard cancellation and sequence wraparound are still unverified.

### 0.72.0 Automatic clipboard reads on Windows and X11

The agent-desktop pin supports automatic selection in priority order
of files, image, then text. Ferro failed the X11 private text and both
file selection comparisons with usage errors. Hosted Windows run
52686131565 reproduced the missing option for an empty clipboard.

The shared parser now accepts auto through CLI and MCP. The X11 path
chooses from the original selection owner’s advertised targets. A
PNG stops automatic selection without transferring the image. Windows
checks CF_HDROP before PNG and DIB availability. The 17 focused X11
cases include GNOME file references, URI lists, empty ownership, and a
trace proving an unsupported PNG was never requested. Image handling,
mixed empty file lists, mixed image offers and Wayland remain open.

### 0.73.0 X11 PNG export

The private X11 pin fixture exported a one-pixel PNG with image, png
and auto. Ferro originally rejected all three CLI forms. The paired
test now checks bytes, dimensions, Unicode paths, private file mode
and MCP recovery after existing, symlink and linked-parent destinations.
A damaged final CRC must leave no file. The export checks bounded chunks,
CRCs, dimensions and zlib scanline size. It preserves the original PNG
without re-encoding or rendering pixels.

The current implementation accepts a new absolute path only. It walks
directories with O_NOFOLLOW and links a complete unnamed file in the
target directory. Filesystems without O_TMPFILE or AT_EMPTY_PATH support
fail closed. Default paths, lifetime cleanup, relative output paths,
Windows images and Wayland remain open. The validator is stricter than
the upstream header check. It does not fully decode pixel filters.

### 0.74.0 Default X11 PNG destinations

The pinned Linux reader produced a private file without --out. Ferro
originally failed the equivalent automatic selection in session Project.
The private fixture now checks four distinct exports across Project,
project and unnamed CLI reads. A separate MCP process reuses the named
directory but creates a new file. The test refuses a directory with
mode 0755. A linked cache root is rejected before the image is requested.

Exports use 0700 directories and 0600 files. Session labels are hashed
for path construction. These paths isolate exports within the user
cache, not the shared X11 clipboard. Expiration and cleanup, unsupported
filesystems, Windows and Wayland still require work.

## 0.75.0 · X11 application filters

The pinned Cua window inventory checks the window application name
and optional platform aliases. Linux uses the class from WM_CLASS.
The private GTK fixture checks mixed-case substring matches, Unicode
whitespace, blank filters, title exclusion, PID and visibility intersection,
malformed inputs and MCP recovery. Blank filters can reveal all titles.
Embedded NUL and duplicate keys fail closed. The class and PID are
client assertions and grant no access. Unicode case mapping differences
between GLib and Rust, independent app aliases, malformed WM_CLASS
properties and native Wayland remain open.

With and without Openbox, each ordinary and minimized fixture run on
private Xvfb matched Cua Driver 0.87.0 for the four original queries and
nine additional filters. These included the window class, a title-only
substring, the interpreter name, an absent name, empty and whitespace
names, Unicode padding and PID and visibility combinations. All 52
decoded responses and exit statuses matched on Linux arm64.

## 0.76.0 · X11 desktop metadata

The Linux provider reuses the macOS metadata schema and parser. A private
Xvfb test checks the default screen against display inventory, reads a
known pointer position, and exercises both modes over MCP after malformed
requests. Missing displays and simulated Wayland fail closed. Neither
path captures pixels or needs XTEST. The test uses XTEST only to set up
the pointer position. Optional session labels do not select another display.
Independent screens, fractional scaling, live display changes, native
Wayland, screenshots, annotation and session routing remain open.

Eight metadata readings matched Cua Driver 0.87.0 on Linux arm64.
Each private X server returned 1280 × 1024 and scale 1. With Openbox
the pointer moved from (640, 512) to (87, 201). Without a manager it
returned to the center between clients, so only the managed case
demonstrates a second position.

The [next six upstream commits](https://github.com/trycua/cua/compare/65dd6a8d2cc2bd6853362ac2e071e81294e2307f...44e318e0f5009c9c853479b1e76f2ffdbb8d9ba1)
changed only rust/Cargo.lock under libs/cua-driver. The agent-desktop
head remained 433a9ca. This comparison leaves both source pins in place.

## 0.77.0 · Windows desktop metadata

On the disposable hosted runner, compare both CLI forms and MCP
structured content with Cua Driver 0.87.0 in direct legacy MCP mode.
Check the cursor independently through GetCursorPos and assert that
the pointer and foreground window remain unchanged. Interpret coordinates
with per-monitor DPI awareness scoped to the request. Malformed CLI
modes and screenshot options must fail. Multiple monitors, negative
origins, mixed DPI, restricted desktops, dynamic display changes, session
routing and capture remain unverified.

For text-only clients compare display and pointer summaries from MCP
with CLI --text on Windows and X11. The Windows test compares content
directly to the hosted reference. X11 checks explicit text at a known
cursor position, numeric scale formatting and duplicate flag refusal.

## 0.78.0 · Single-display X11 capture

The isolated GTK test decodes the PNG and compares every RGB byte
against agent-desktop 1.3.1. It also checks CLI and MCP image delivery,
private files with Unicode paths, refusal of overwrites, invalid scopes,
missing displays and simulated Wayland, and recovery on one connection.
The XCB read is limited to a single active RandR monitor covering the
root, little-endian 24-bit TrueColor in 32-bit pixels, at most 16,384
pixels per side and 8,388,608 total. Cairo encodes into anonymous memory
through /proc/self/fd. File output uses the exclusive PNG publisher.
Screen capture exposes unrelated windows, so use it only with permission.

Multi-monitor and window selection, other visual formats, native Wayland,
cursor overlays from other processes, compositor behavior, display
changes during capture, cancellation, slow servers, permission denial
and resource exhaustion still need work.

## 0.79.0 · Display selection and signed cursor positions

The isolated RandR test paints different solid colors on two virtual
monitors. The right monitor is primary. The default and explicit index
zero must select it. Index one selects the left monitor. Each decoded
pixel and both dimensions are compared to the same expected values
with agent-desktop 1.3.1 and Ferro. Capture refuses negative or partly
off-root bounds. Ferro rechecks the selected inventory row after the
read. A layout that changes and changes back between samples can still
escape detection. Real monitor removal and native Wayland remain open.

The Windows regression executable links a fixture cursor into the same
provider object with a separate output path. It reports (-1920, -45)
to exercise signed JSON and CLI text without moving a physical cursor.
The hosted single-display comparison covers the normal Windows binary.
A real mixed-DPI multi-monitor run remains open.

## 0.80.0 · Embedded macOS element state

Build the pinned agent-desktop-ffi library with Cargo's locked dependency
graph in .build/agent-pin/target. Run ci/test_embedded_inventory.py against
the same two-window AppKit fixture with both libraries. The C client
checks query size and field offsets, focused, selected, enabled and
disabled properties, strict ambiguity, missing targets, first, last and
nth selection, malformed records and a replaced process identity. Ferro
also checks destroyed adapters and unsupported predicate rejection.
No input or persistent references are created by the state query.

The traversal checks the deadline between nodes and before returning.
A blocked accessibility call can still exceed it. Predicates on state,
descendant text and nested containment fail closed. Empty strings, title
changes, non-AppKit roles, selected items, permission loss, cancellation
and concurrent adapter destruction need further differential tests.

## 0.81.0 · Embedded macOS element handles

Run ci/test_embedded_inventory.py with the reference library built as
above. The same client links to the pin and to Ferro with either header.
Two windows hold buttons, Unicode text and secure fields. Check bounds
keys, text by window, absent and masked values, unsupported properties,
a failed lookup clearing the output, a second thread, a foreign adapter,
release through a stale copy, repeated release and a null handle.
The client leaves a text handle with its adapter at destruction and
checks that another adapter cannot use it.

Ferro checks process generation, window title, root and element parent
before returning live data. More work remains on title changes, replaced
controls, numeric values, equality of geometry, thread exit, concurrent
destruction and memory use under repeated find and release. The current
implementation releases outstanding records on adapter destruction.
Compound predicates and execution through a native handle remain open.
The symbol inventory checks declarations and exports separately from
these behavior tests.

Upstream check on 2026-12-30. agent-desktop remained at 433a9ca.
[Cua advanced nine commits](https://github.com/trycua/cua/compare/44e318e0f5009c9c853479b1e76f2ffdbb8d9ba1...115f42f8a318c9f2099fc21a4037084bbefe83aa)
to 312 commits ahead of the source pin. The intervening diff has no
changes under libs/cua-driver. The pinned baseline remains unchanged.

## 0.82.0 · Embedded macOS accessibility trees

Run ci/test_embedded_inventory.py with the pinned C library and headers
as described above. The same C client reads both AppKit windows and
compares the two libraries' node rows, including index, parent, children,
role, name, value, description, hint, states and bounds to two decimal
places. With bounds disabled it compares the relationships, roles and
names for default, interactive, compact and depth-zero reads. It checks
invalid surfaces, a stale process, missing output, absence of actionable
refs, secure text, null release, repeated release and cleared records.

Ferro converts the current window snapshot in memory and drops its
transient references. It keeps all C buffers alive through a single
owner. The traversal limit is 2,048 nodes and depth 50. Large trees,
deep nesting, alternate surfaces, description and hint fidelity on
richer controls, secure field variants, concurrent teardown and
non-AppKit providers still require comparisons. Without the pinned
library the local test checks the Ferro headers against each other
and cannot establish differential behavior.

## 0.83.0 · Window placement on macOS arm64

Run ci/test_window_ops.py with the pinned agent-desktop C library and
ci/test_placement_live.py with the pinned Cua Driver executable. The
first client checks the 40-byte operation layout, invalid enum, NaN,
empty geometry, stale generation, move, a one-point resize and isolation
of a sibling window. Version 0.83.0 implemented move and resize. See 0.85.0 for the remaining operations.

The second test compares actual WindowServer bounds and structured
legacy MCP responses against Cua Driver on a disposable AppKit window.
It covers combined movement and resizing, reversal and the two-point
size tolerance. Tests in tests/test_placement.py check CLI and modern
MCP, invalid and duplicate arguments, owner mismatch, lock contention
and recovery. The shared macOS provider checks the process and target
under the interaction lock and avoids repeating an uncertain write.

Still open are constrained windows, failed or partial writes, mismatched
refusal payloads, minimized or hidden windows, virtual displays, screen
changes, concurrent target replacement, cancellation and non-AppKit
controls. See 0.86.0 for embedded Cua placement. See 0.84.0 for
Windows and X11 comparisons.

The same live test compares agent-desktop move-window and resize-window
CLI responses, then restores the original bounds with desktop_move_window
and desktop_resize_window over MCP. Success payloads, sibling isolation
and schema fingerprints matched both pinned interfaces. A one-point
resize sends a size request through the agent-desktop API. The Cua route
skips size changes within its two-point tolerance. Both check final
WindowServer geometry. Unscoped foreground selection, negative positions
on additional screens and ambiguous matches still need comparisons.
Ferro refuses multiple visible matches even with one focused candidate.

## 0.84.0 · Linux X11 frame requests

Run LinuxDesktop.test_windows_frame in ci/test_linux.py with the packaged
runtime under a private Xvfb and session bus. Set FERRO_TEST_WM=1 only
for the run with Openbox. The managed and unmanaged runs check CLI
placement, sibling isolation, wrong owner, invalid ID, duplicate fields,
Wayland refusal and MCP restoration.

A separate comparison with Cua Driver 0.87.0 for Linux arm64 used two
disposable GTK windows. Openbox applied the requested rectangle at
(75, 88) with size 297 by 166 after rounding 74.5. Both reported
confirmed. Without a window manager both retained (500, 200) and
256 by 128 and reported suspected_noop. This compares the release
binary with Ferro on this fixture. The source pin is a separate reference.

Ferro checks the client list, mapped state, advertised PID and process
generation before dispatch and at readback. An advertised X11 PID is
client-supplied. X-Resource fallback, adversarial or recycled IDs, remote
X servers, mixed scale, constrained sizes, partial application, cancellation,
other window managers and Wayland still need work.

### Capture masking follow-up · 2026-12-30

The [Cua comparison](https://github.com/trycua/cua/compare/115f42f8a318c9f2099fc21a4037084bbefe83aa...9fc468d9178718adf6d1c0513e552d8f7108917b)
adds seven commits, bringing the difference from the source pin to 319.
agent-desktop remains at 433a9ca. Neither reference pin changed.

[Capture ordering](https://github.com/trycua/cua/commit/e50092d1)
changes fallback masking for include_window_ids. Verification remains open
on macOS, Windows and X11. Overlay two disposable windows with distinct
pixel patterns, include only the lower window, and verify that no pixel of
the excluded upper window survives. Reverse the order and check that visible
included pixels remain. Repeat with unavailable stacking order, a disappearing
window and multiple displays. Require a safe refusal or masking whenever
ownership cannot be established.

### Windows placement in 0.84.0

[Hosted comparison](../ci/test_windows.py) on a disposable Windows runner
matched Cua Driver 0.87.0 for the structured response, visible DWM bounds
and restoration. The sibling, pointer and foreground stayed unchanged.
Wrong PID, invalid dimensions and extra fields failed. Mixed DPI, elevated
owners, constrained frames, minimized and maximized refusals, stale handles,
interruption and hung targets still need comparison.

### Exact macOS window states in 0.85.0

[Live CLI and MCP comparison](../ci/test_placement_live.py) uses two
AppKit windows. Both drivers minimize and restore by saved ID and maximize
to the same measured work area. The maximize response retains the pinned
unverified delivery designation. Restore clears minimization. A client
must retain its original geometry to undo maximize.

[Embedded client](../tests/fixtures/window_ops.c) reads AXMinimized on
both windows, rejects a stale process instance and checks actual bounds
after restore and maximize. The same test runs against the pinned library
and both headers. Mixed displays, application constraints, minimized
inventory, active application selection, permissions, cancellation and
replacement races still need dedicated comparisons.

### 0.86.0 · App-scoped inventory and embedded placement on macOS arm64

[Window comparison](../ci/test_placement_live.py) checks scoped CLI and
MCP results against the pinned agent-desktop list, including row order,
before minimization, while minimized, after restoration and after hiding
one of two disposable AppKit windows. The [C client](../tests/fixtures/window_ops.c)
checks that a minimized window retains its exact ID. Selection for actions,
launch and events keeps its existing visibility rules. Background owners
without accessibility state, unfiltered inventory, title fallback and
application replacement during a read still need separate comparisons.

[SDK placement](../tests/fixtures/cua_frame.c) checks direct and standard
session calls with the pinned library and with Ferro through both headers.
It releases each operation before the callback, requires a single completion
off the main thread and frees the result and error buffers. The Python
comparison checks bounds and the full responses for success, session
substitution and PID mismatch. A separate Ferro check covers unsupported
bounded mode. Verify cancellation after dispatch, revocation during
readback, user-denied accessibility, malformed input and reuse of window
IDs before declaring placement parity.

Upstream drift check on 2026-12-30. [Four more Cua commits](https://github.com/trycua/cua/compare/9fc468d9178718adf6d1c0513e552d8f7108917b...4d1b360de3b70dca0f005f0a88e12163df21195f)
bring the difference to 323 commits ahead of the source pin without
changing libs/cua-driver. agent-desktop remains at 433a9ca.

### 0.87.0 · macOS window inventory deadlines

[Live comparison](../ci/test_placement_live.py) checks a successful
5000 ms scoped list, immediate timeout and an out-of-range timeout
against agent-desktop on the CLI and MCP. The global comparison keeps
only the two fixture rows. It cannot establish equivalence for every
application on the desktop. The global route reads WindowServer metadata
and restricts accessibility probing to the foreground application.
Filtering by app requests that owner's accessibility state.

[Protocol tests](../tests/test_interop.py) cover unsigned integer limits,
negative and fractional durations, duplicate fields and empty selectors.
The deadline covers enumeration and result checks. An in-progress OS call
can overrun the deadline. A disposable AppKit owner blocks its main thread for two seconds. A
175 ms request returns a timeout with no rows. The next ordinary request
recovers both windows. Focus transitions, same-title windows, competing
processes, accessibility denial and deadline overruns inside native calls
need continued testing.

### Window inventory deadlines on Windows and Linux (0.88.0)

[Windows](../ci/test_windows.py) and [GTK](../ci/test_linux.py) use two
owned windows to compare app-scoped results under a 5000 ms budget and
check zero and over-limit errors. The MCP checks exercise Ferro's handler.
The providers check time between native calls. A single blocked native
call can exceed the requested duration. Timely cancellation during a
blocked call and recovery from a stalled provider remain unverified.

[Three subsequent Cua commits](https://github.com/trycua/cua/compare/4d1b360de3b70dca0f005f0a88e12163df21195f...8fa3b1286cd9711b095a48529753dc7d5c66e5f9)
left libs/cua-driver unchanged on 2026-12-30. The repository was 326
commits ahead of the pin. agent-desktop remained at 433a9ca.

The paired Openbox test exposed integer JSON bounds where the pin emits
floating-point coordinates. Linux window rows now retain the decimal
part. The standalone Xvfb probe without a window manager also exposed
a difference addressed in 0.90.0. For the same GTK fixture the pin returns
`ACTION_NOT_SUPPORTED` with `native_window_unproven`, while 0.88.0
returned AT-SPI rows. Native frame identification needs further testing.

### Application inventory deadlines (0.89.0)

The [macOS fixture](../ci/test_placement_live.py) compares CLI and MCP
responses with the pin for one named app and a missing app. The
[GTK](../ci/test_linux.py) and [Windows](../ci/test_windows.py) tests check
a live process, zero and excessive deadlines. Windows compares rows
owned by the test process. CLI and MCP use the same parser on each
platform. Slow system calls, skipped processes, alias collisions and
unmanaged Linux sessions still need verification.

### Unmanaged X11 inventory (0.90.0)

[Paired GTK probes](../ci/test_linux.py) exercise name-filtered,
unfiltered and missing-app requests for both inventories in a private
Xvfb session. CLI and MCP match the pinned CLI errors, including the
process ID, delivery disposition and missing-app suggestion. Cua-style
queries and frame readback still use the independent raw X11 tree.
The guard tests for a nonempty client list. It cannot establish ownership
or native window type for each frame in a populated list. Helper
classification, incomplete lists, Wayland and multiple X screens remain
open.

[Upstream comparison](https://github.com/trycua/cua/compare/8fa3b1286cd9711b095a48529753dc7d5c66e5f9...2b181474c5e4bc318468a4a0e1b100f77140ce07)
on 2026-12-30 found three further Cua commits, 329 ahead of the pin.
None touched libs/cua-driver. agent-desktop stayed at 433a9ca.

### Accessibility search by state (0.91.0)

[WebKit](../tests/test_browser.py) checks the exact counts for checked,
unchecked and contradictory filters, then changes a checkbox using the
returned reference. A count between check and uncheck preserves the same
reference. [GTK](../ci/test_linux.py) compares seven filter combinations
and diagnostics against the pinned CLI. The [Windows test](../ci/test_windows.py)
uses one disabled control inside an explicit fixture window. Boolean
suffixes accept `true`, `false`, `1` and `0`. An omitted suffix means true.

A match depends on the states the provider reports. The common vocabulary
does not prove the provider reports every state accurately. In particular
busy, required, modal, pressed, hidden, read-only and offscreen states need
broader evidence. The MCP schema still lacks `surface` and `timeout_ms`.

### macOS traversal deadlines (0.92.0)

[Deadline comparisons](../ci/test_placement_live.py) exercise zero and
over-limit CLI and MCP calls against the pin. [Protocol checks](../tests/test_traversal.py)
cover unsigned overflow and invalid JSON types. The [busy window
fixture](../tests/test_macos.py) checks that an interrupted observation
does not replace the previous references. The read budget covers window
lookup and tree traversal before reference publication. It cannot
interrupt every native call or guarantee a bound on saving a session.
Linux, Windows, partial trees and browser-specific settling remain open.

### Windows and Linux traversal deadlines (0.93.0)

The [GTK suite](../ci/test_linux.py) checks immediate and excessive
budgets against agent-desktop and pauses only its own process on private
X11. The previous reference must work in another process after recovery.
The [Windows fixture](../ci/test_windows.py) checks the same CLI and MCP
error envelopes and named-session continuity. A count leaves existing
references available. Individual UI Automation and AT-SPI calls may
overrun the budget. Timing under large trees, contention, cross-process
interruption and independent browser processes need more evidence.

[Upstream changes since the preceding check](https://github.com/trycua/cua/compare/2b181474c5e4bc318468a4a0e1b100f77140ce07...abd063bfc1bab35bd52d8d76e760bc66746fb4f7)
on 2026-12-30 put Cua 339 commits ahead of the pin. Live plans now
check clipped 65 × 65 regions around named points, including both drag
endpoints in mixed plans. Scroll checks surface freshness and dimensions.
Experimental push clients retain a broader frame check. Repaints inside
and outside those regions and the separate push behavior remain unverified
in Ferro. The agent-desktop head stayed at 433a9ca. Both pins are unchanged.

### Search a macOS accessibility surface (0.94.0)

[Surface fixture](../tests/test_snapshot_surfaces.py) counts match the pinned
agent-desktop CLI. Window, focused and alert each yielded five nodes,
menubar three, and menu, sheet and popover one each. CLI and MCP found
one exact name per surface. An application menu needs no window ID.
Counting kept a menu item reference readable. Closing the bar invalidated
it and a new search reported the missing surface. These cases cover a
controlled AppKit fixture. System surfaces, competing windows, changing
focus, browser popovers and other platforms still need separate evidence.

### Embedded session inspection on macOS arm64 (0.95.0)

The [two-session caller](../tests/fixtures/cua_listing.c) binds two
standard sessions to one driver. [SDK comparisons](../ci/test_cua_sdk.py)
exercise both pinned and Ferro headers and compare replies with the pinned
SDK. Each handle sees its own public label and no transport identifiers.
Direct calls cannot read a bound session by name. The checks cover
substitution, destroying one sibling, page boundaries, numeric overflow,
bad limits and invalid argument types. Remaining lifetime is bounded
in the comparison because elapsed time varies between processes.

The embedded library now advertises six tools. The generated Cua portable
table compares against the MCP catalog, which has a separate lifecycle.
Session inspection over MCP, host administration, other authorization
modes, expiry during queued work, exact schema descriptions and output
schemas, and Windows and Linux SDKs remain open.

### Exact window focus on macOS arm64 (0.96.0)

The [native client](../tests/fixtures/window_ops.c) switches between two
windows in a disposable app and checks fresh focus flags for both after
every switch. It rejects null pointers, an invalid record size, malformed
and stale process generations, a missing window and a closed window.
The same fixture runs against the pinned library and both public headers.
Applications without AXRaise support, minimized targets, denied access,
focus contention during activation and multi-Space behavior need further
coverage. This export does not establish CLI or MCP focus parity.

The [next five upstream Cua commits](https://github.com/trycua/cua/compare/abd063bfc1bab35bd52d8d76e760bc66746fb4f7...b10011c87adeb0f1ac1b88f3222a5005c923b644)
changed only the driver lockfile under libs/cua-driver. The checkout
remains pinned. Cua was 344 commits ahead on 2026-12-30 and agent-desktop
remained at 433a9ca.

### Window focus in macOS CLI and MCP (0.97.0)

[Live comparisons](../ci/test_placement_live.py) compare a two-window
ambiguity, partial title match, explicit ID overriding a conflicting title
and the focused sibling selected by app alone. Each command returns a
fresh focused window record. Two reads at least 50 ms apart check the
window ID, process generation and focus while holding the interaction
lease. [Protocol cases](../tests/test_placement.py) cover missing targets,
unknown keys and invalid selectors. A failure after activation may leave
focus changed. Minimized windows, modal blockers, concurrent focus changes,
Spaces, Linux and Windows remain open.

### Windows and managed X11 window focus (0.98.0)

[Linux tests](../ci/test_linux.py) compare two GTK windows against
the pinned agent-desktop CLI. They switch by ID and partial title,
exercise MCP, check focus independently and reject a missing title.
AT-SPI identifies the target. The window manager receives one activation
request only when a unique X11 client has the same PID and title.
Both sources must confirm focus. Wayland, unmanaged X11, duplicate
titles within a process and compositor-specific policies remain open.

[Windows tests](../ci/test_windows.py) use two windows on a disposable
hosted desktop. The CLI compares IDs and the full returned record with
the pin. MCP selects by title and checks GetForegroundWindow. The process
handle stays open through verification. No synthetic input is sent.
Minimized and disabled windows, elevated applications, handle reuse,
contention and foreground denial need separate comparisons.

The [next five Cua commits](https://github.com/trycua/cua/compare/b10011c87adeb0f1ac1b88f3222a5005c923b644...211166b81ae4394e1cd096ced751c61d29e3b9cd)
updated release metadata for 0.89.0 under libs/cua-driver. Cua was
349 commits ahead of the pin on 2026-12-30. Capture filters, exclusions,
monitor enumeration, lock handling and Windows File Explorer value
readback still require verification. agent-desktop remained at 433a9ca.

### Element focus budgets (0.99.0)

The [schema inventory](surfaces.md) matches the pinned ref_id and
timeout_ms inputs. [WebKit](../tests/test_browser.py) covers CLI zero
and positive MCP budgets. [AppKit](../tests/test_conditions.py) checks
a busy interaction lock and an unsupported disabled button. The pin
refused that button with ACTION_NOT_SUPPORTED at both 0 and 90 ms.
The lock is released before returning and an action is never replayed
after delivery.

[Linux comparisons](../ci/test_linux.py) check a visible GTK button
advertising SetFocus while disabled. AT-SPI accepted one GrabFocus
request but the button remained unfocused at 0 and 90 ms. The reply
distinguishes delivered_unverified from delivered_verified.
[Windows tests](../ci/test_windows.py) check zero-budget CLI focus,
a positive MCP budget and denial without headed authorization.

Open comparisons include per-attempt timing and contention reports,
transient reference resolution, unsupported or hidden targets on other
providers, cancellation during native calls and whole-operation deadlines.
Linux and Windows currently apply positive budgets to focus readback
up to 500 ms. Zero permits a single delivery with native verification.

### Connection-local Cua lifecycle on macOS arm64 (0.100.0)

[Paired stdio probes](../ci/test_mcp_sessions.py) use the pinned direct
process without overlays. They compare 28 replies, bounding elapsed times,
including reserved labels, closed-session refusals, pagination, ending one sibling and
reviving its name. The [legacy inventory](surfaces.md#cua-legacy-mcp)
now compares against Ferro's legacy profile. The mixed profile remains
separate. The embedded catalog shares six descriptors with legacy MCP.

[Protocol tests](../tests/test_cua_sessions.py) cover implicit and named
ownership, cursor overflow and invalid inputs. [WebKit tests](../tests/test_tokens.py)
verify generation changes retire stale tokens without retiring siblings
or replacing a CLI handoff. A private connection stores bindings and
bounded snapshot history in memory. Native element references are
released after each scoped action. Labels are limited to 1024 UTF-8 bytes.

Open work includes activity and automatic session creation across all
tools, timed expiry during an operation, delayed cleanup, cursor rendering,
recording, daemon and packed modes, delegated access and other operating
systems. A successful start conveys no additional grants.

[Upstream drift](https://github.com/trycua/cua/compare/211166b81ae4394e1cd096ced751c61d29e3b9cd...9ac7ad9dcd2b87e3ed0351e77e55fbead967023e)
on 2026-12-30 brought Cua to 352 commits ahead. The driver changed macOS
Open and Save panel detection and shared display reads. Those paths need
fresh comparison. The agent-desktop head remained 433a9ca.

### First operation on a legacy Cua session (0.101.0)

The [40-call comparison](../ci/test_mcp_sessions.py) includes a frame
request without a target, inspection of the resulting session, and
each missing required frame field. No window is moved during the probe.
[Protocol cases](../tests/test_cua_sessions.py) cover named and unnamed
calls, duplicate labels, unknown tools, explicit end and revival.
A connection opened with a CLI session retains its existing handoff for
automatic bindings. Explicitly started private sessions use a separate
in-memory generation. The default mixed server keeps its prior behavior.

A failed operation can leave a visible session. A closed session refuses
later operations until restarted. Timing under a busy transport, expiry
during actions, complete badge behavior, automatic session activity on
other platforms and error ordering with multiple invalid fields remain open.

### Cua text-only MCP on macOS arm64 (0.102.0)

[Paired window checks](../ci/test_text_only.py) identify one owned
fixture window by PID and numeric window ID. With inline screenshots
requested, both drivers return text, a snapshot ID and no capture ID.
With an explicit file destination both write PNG bytes while returning
only text blocks. [Capture checks](../tests/test_capture.py) decode the
PNG to verify the right window and reject a request with no output.
[WebKit checks](../tests/test_tokens.py) exercise a link with a text-only
token and refuse the same token in another session.

The [session probe](../ci/test_mcp_sessions.py) compares 49 responses per
profile including optional badge selection, omitted fields and invalid
inputs. The [inventory](surfaces.md) pairs each Cua profile with its own
Ferro catalog. Only supported window capture is covered. Full desktop
capture, image resources from future tools, overlays, packed discovery,
badge rendering and other operating systems remain open.

### Explicit checkbox timeouts (0.103.0)

The three agent-desktop checkbox MCP input schemas match v1.3.1.
The private Linux GTK fixture checks both CLIs for zero and 90 ms
on a disabled checked control and checks state and events on success.
Ferro MCP waits through a delayed enablement and the fixture records
one change. AppKit verifies no event on refusal and one event per
successful change. The Windows fixture compares UI Automation errors
against the pin. Only disabled, undelivered attempts can repeat.

The pinned Linux CLI waited about 5008 ms with no flag. Ferro retains
the existing immediate ELEMENT_DISABLED contract in this case despite
the schema default. Automatic waits, detailed check reports, stability,
stale identities and cancellation still require independent comparison.

[Drift](https://github.com/trycua/cua/compare/9ac7ad9dcd2b87e3ed0351e77e55fbead967023e...29ec1086c480faa2c56ad57d3b34c3749d579f50)
on 2026-12-30 brought Cua to 354 commits ahead of the pin. Within
libs/cua-driver only the Rust and Windows installer scripts changed.
agent-desktop remained at 433a9ca.

### Reference click budgets (0.104.0)

The desktop_click input schema matches the pin. The Linux fixture
compares zero and 90 ms refusals on the same disabled GTK button.
A successful timed MCP click produces one observed event with unsafe
retry. Windows compares disabled button failures with the pinned CLI.
The AppKit test checks the disabled zoom control. Cua token clicks
retain their separate transport and delivery policy.

As with checkboxes, omitted budgets still refuse immediately. The
explicit budget covers disabled preflight retries. In-flight native
calls, visibility, detailed stability checks, focus fallback, time
spent resolving stale references and cancellation need further work.

### Timed field editing (0.105.0)

Both field schemas match the agent-desktop pin. The private GTK
comparison exercises timed Unicode entry, the CLI option terminator
and timed clearing, with a separate read after every edit. MCP tests
on GTK and WebKit distinguish timeout-shaped text from the actual
budget. Windows uses native edit readback. These paths never use
the clipboard or synthesize keystrokes.

The pin returns an INVALID_ARGS tool result for an omitted value.
Ferro retains its JSON-RPC invalid parameters response. Both refuse
delivery. Default waits, stdin, focus policy, transient failures
and interruption during native writes remain open.

### Piped field input (0.106.0)

The CLI accepts one source for set-value. It checks a bounded buffer
before dispatch, preserves UTF-8 bytes through EOF and refuses terminal
input, NULs, invalid sequences and more than 131072 bytes. Linux and
Windows tests compare the same native field before and after refusal
and read back Unicode and empty edits. The WebKit test distinguishes
a literal --stdin value from a pipe. Native provider limits still
apply, including the Windows field limit of 32767 UTF-16 units.

Other stdin commands, cancellation while a writer remains open,
full diagnostic equivalence and platform-specific multiline behavior
remain separate checks. No input content belongs in a receipt.

### Read-only Cua permission checks (0.107.0)

On macOS, legacy and text-only sessions expose check_permissions.
The pinned direct comparison covers the live grant fields, separate
direct capture status, session activation and refusal after end.
A linked test provider denies all grants and enables Secure Event
Input. The check requests no grants, synthesizes no input and captures
no pixels. The optional per-app trust query disables prompting.

Per-app grants still need a live restricted host. The source record
identifies the current and parent processes. Responsibility-chain
attribution, prompt-capable setup, direct capture readiness and
other platforms remain open. Invalid flag types are rejected even
when the upstream driver ignores an unused probe option.

[Drift](https://github.com/trycua/cua/compare/29ec1086c480faa2c56ad57d3b34c3749d579f50...f3d32d8f9114e356d5411b2e64bdcb3cad8774c3)
on 2026-12-30 brought Cua to 358 commits ahead. Only the Rust lockfile
changed under libs/cua-driver. agent-desktop remains at 433a9ca.

### Reference property options (0.108.0)

The desktop_get and desktop_is schema fingerprints match the pin,
including the text and visible defaults. The shared parser accepts
a separate or attached property argument before or after a reference,
rejects duplicates and validates names before snapshot access.
Linux retains the additional editable state. The GTK comparison
checks field content, enabled state and invalid property precedence
against the pinned CLI. Windows compares the two valid option forms
on its edit fixture. Property-specific applicability, live bounds and
content across all roles remain separate behavioral checks.

### Local Cua permission call (0.109.0)

CLI and default MCP clients now share the macOS read-only permission
query with both Cua profiles. The CLI accepts positional and piped JSON,
supports text output, and rejects duplicate flags and unknown fields.
The direct CLI is process-local. It does not connect to a Cua socket
or confer authorization. Daemon routing and attribution remain open.

### Linux Cua stdio sessions (0.110.0)

In private X11 with the Linux v0.87 reference binary, a named
`list_windows` opened a session automatically. An ended label produced
`session_ended` on lookup. The macOS pin returned `session_not_started`
on lookup. This is version drift. At 58fd2cf7 the dispatcher rejects
ended labels before handling a lookup. At 52924366 the shared
`wire/sessions.rs` allows the lookup and reports no active session.
Ferro follows the source pin. An attempted desktop call on the ended
label still returns `session_ended`. The Linux test covers both
profiles, live PID and application filters around the routing field,
pagination, refusal, revival, reserved labels, mixed-tool rejection
and isolation across simultaneous connections. The system SQLite
registry lives only in memory.

This covers nine Linux tools. Remaining work includes window trees,
element actions, recording, browser controls, daemon transport,
cursor overlays, timed expiry and long-running resource tests.
Linux release comparisons do not verify an exact source build.
Cua upstream a91c8e41 is 361 commits ahead of the pin with no changes
under libs/cua-driver since f3d32d8f. Agent upstream remains 433a9ca.

### Windows Cua stdio sessions (0.111.0)

The Windows v0.87 reference accepted a live fixture PID with a session
label, paginated two sessions, returned nested refusals after end and
revived the same label. Before implementation Ferro exited at initialize.
The Windows comparison exercises both profiles on a disposable desktop.
Closed-session status follows the same source revision as Linux and macOS.
The shared registry uses WinSQLite in memory. Windows app inventory
under the Cua name, UIA token binding, browser and recording tools,
daemon transport and long-running expiry verification remain open.

### Unfocused WebKit field writes (0.112.0)

In a fresh fixture, both the macOS agent pin and Ferro returned
`ACTION_FAILED` with unsafe retry and an unchanged empty AX value.
The pin reported `delivered_unverified` after a successful AX call,
while Ferro reported `unknown`. Default text also returned the prompt
in the pin and an empty string in Ferro. Keep these gaps separate
from successful focused text entry.

The WebKit regression now confirms accepted but unverified writes
remain unsafe to repeat without echoing the submitted value. Native
write errors still return unknown delivery. Empty and whitespace-only
values use the accessible label for readable text. Explicit value
reads preserve the literal string. Nonblank values retain surrounding
spaces. Other roles, inaccessible readback and the complete structured
diagnostic steps remain open.

### Session recovery and scoped inventory (0.113.0)

The Linux v0.87 comparison waited 305 seconds in a private X11 session.
Both listings became empty. Before the fix Ferro refused a window
query after expiry. After the fix both clients reported no active
session and opened a new binding for a PID-filtered window query.
A subsequent start returned `revived: false`. Explicitly ended labels
remain blocked. The macOS source comparison passed after 305 seconds with
`python3 -B ci/compare_session_expiry.py`. Windows wall-clock expiry,
long-running calls spanning expiry and resource reclamation remain open.

Both macOS Cua profiles accept a routing label for `list_windows`.
The test compares an empty PID-filtered response and the binding
with the source pin. The global active Space comes from an optional
read-only WindowServer query. The LLVM adapter only bridges the two
indirect native call signatures. An isolated build removes both
active Space symbols to verify null fallback. Per-window membership,
multi-display Space mapping and localized names need further checks.

The macOS embedded catalog now carries the scoped window schema.
A C client compared both headers and the source SDK with an empty PID
filter result. The owning handle can use its own label. A different
label or a bare driver claiming a bound label is refused. Unbound,
empty and numeric labels on bare reads matched the reference with
the PID filter retained. This does not establish parity for other
tools or malformed and duplicate arguments.

The inventory now marks each Ferro row as a local schema. Compare
the upstream rows to evaluate schema differences. The Cua repository
advanced to 891ddaa8, 363 commits ahead of the pin with no driver path
changes since a91c8e41. Agent upstream is still 433a9ca.

### macOS Space membership (0.114.0)

The source pin returned a Space ID for both AppKit fixture windows
where Ferro returned null. The live test now compares all three
membership fields on each record and the top-level active Space for
four PID-filtered queries. It passed on the current desktop.

The offline test replaces optional WindowServer responses with two
simulated displays, distinct current Spaces, multiple assignments,
unavailable functions, missing displays and invalid IDs. The native
adapter only forwards typed calls. Ferro checks returned types and
releases copied arrays and display names. Missing display identity
never falls back to the main display's Space.

Physical multi-display transitions, full-screen changes, enumeration
during Space switching, popup classification and performance on large
desktops still need live comparisons.

### Default enablement waits (0.115.0)

The Linux and Windows pins waited about 5 seconds on an unavailable button while
Ferro refused immediately. The macOS pin waited 5.06 seconds on an
unavailable checkbox. The Linux MCP fixture also exposed a skipped
delivery when the checkbox became available after the request began.
Ferro uses the advertised 5000 ms enablement budget when the caller
omits it. A known disabled result must also report no delivery before
the driver can resolve the control again. Zero and explicit positive
budgets keep distinct refusal codes.

The macOS interaction lease retains its default contention behavior.
This is a preflight wait. It does not interrupt a native call already
in flight. Full actionability, cancellation, detailed recovery evidence
and active-session fairness still require separate checks.

On Windows a failed UI Automation enablement read produced a timeout
for click, toggle and clear in the unavailable-provider fixture. Ferro
now reports a stale reference on that path. Only a successful read
that reports a disabled control can trigger the enablement wait.

### Disabled control reports (0.116.0)

The Linux comparison on a GTK button exposed a missing check reason
at zero and missing recovery instructions at 90 and 5000 ms. The CLI
now includes the live enablement failure in the immediate report or
the final preflight report. Timed refusals include the measured wait,
requested budget, fresh snapshot requirement and 250 ms retry advice.
This guidance never initiates a retry. Other actionability checks and
policy fingerprints still require comparisons.

### Disabled disclosures (0.117.0)

On a disabled GTK expander the Linux pin refused both expand and
collapse at zero with ACTION_FAILED. At 90 ms it returned TIMEOUT and
advised refreshing the snapshot. Ferro previously returned TIMEOUT
in all four cases and omitted recovery advice. Both actions now use
the same enablement report as click. The macOS provider keeps its
separate wait outside the interaction lease and checks again before
delivery. Disabled native Windows and macOS comparisons with the pin
still need independent confirmation.

### Linux foreground activation (0.118.0)

The original Linux CLI rejected bring_to_front. In an offline Xvfb
session with Openbox, the v0.87 binary activated a GTK window, repeated
the request, changed to its sibling and selected a window by PID.
That binary also activated a window with a mismatched PID. Ferro
deliberately refuses this mismatch before sending a request. The PID
property is client supplied and cannot establish authorization.

Ferro targets the newer source contract in wire/activate.rs. The older
binary returns platform, prior_active and window_id. Tests exercise
both CLI selectors, repeat activation, session profiles, focus readback
through AT-SPI, a minimized client, missing display, unmanaged X11,
Wayland refusal and rejected selectors. The provider confirms the active
XID and keyboard focus inside its window tree twice. As in the source
X11 path, unminimized is false even when Openbox maps a hidden client.
Inspect current visibility separately. An unconfirmed effect may have
changed focus. Never replay it automatically.

Exact source-binary comparison, modal ownership, XID reuse races,
window-manager diversity, interruption and Wayland remain open.

### Windows foreground activation (0.119.0)

Hosted job 163248325865 compared two windows owned by the fixture.
The v0.87 reference activated the first and returned hexadecimal
handles. Ferro reported an unknown tool and the foreground remained
unchanged. The response now targets the pinned source format with
numeric handles. The implementation checks the PID and process
generation, restores a minimized window when necessary and samples
the foreground twice. It avoids changing topmost status or injecting
input. Windows foreground policy can deny the request.

Hosted tests cover CLI, MCP profiles, repeated requests, restoration,
invalid ownership and the pointer. Foreground restrictions, modal
dialogs, cancellation, racing handle reuse and comparison with a
Windows build of the exact source pin remain open.

### macOS window activation (0.120.0)

The pinned Cua Driver switched between two fixture windows, identified
a repeat as already_front and refused to choose between two windows
with only a PID. Ferro originally returned an unknown tool. The live
comparison now checks the selected ID against agent-desktop focus
after each action and after ambiguity. It also verifies refusal of a
mismatched PID and restoration of a minimized client. WindowServer
omitted the minimized target twice before the fix. The fallback accepts
only one minimized AX window with the requested ID on that process.

Ferro uses its existing interaction lease and reports accessibility
when it changes focus. The source pin used a SkyLight path. The local
schema has different descriptions. Hidden applications, dialogs,
multiple physical displays, switching Spaces and races during restore
still need live evidence. The embedded SDK is a separate surface.

The disabled disclosure CLI comparison on macOS also passed for
expand and collapse at zero and 90 ms on both implementations. Cua
HEAD ee40e507 is 369 commits ahead of the pin with no new driver
changes since ce607812. The agent-desktop HEAD remains 433a9ca.

### Embedded foreground activation (0.121.0)

The macOS C client invokes bring_to_front directly and through a
bound session. The pinned Cua SDK and Ferro with both headers passed
on two disposable windows. The agent-desktop window list confirmed
the exact focused ID after each activation and after rejecting session
substitution. A bounded Ferro invocation denied access without moving
focus. This does not verify other platforms or cancellation during delivery.

Cua HEAD 433d1a6b is 378 commits beyond the source pin. New open gaps
since ee40e507 include default and preferred application discovery on
all three platforms, the list_apps default_apps envelope, ABI 1.2
cua_driver_default_apps_v1 and its SDK bindings (32cdc78c), and delivery
of the first click after reopening a Windows WinUI menu (e9af099f).
Check policy filtering, completion and buffer ownership, and observe
the menu action exactly once. The agent-desktop HEAD remains 433a9ca.

### Native handle actions on macOS arm64 (0.122.0)

The pinned agent-desktop C client passed set-value with Unicode, clear
and click against the original library and against Ferro with both
headers. It observes the field independently and checks a button event,
step evidence, results held across calls and adapter destruction, null
output clearing, invalid policy, wrong thread and adapter, stale handles,
and repeated cleanup. Ferro additionally rejects secure edits and headed
delivery and ignores a corrupted step count during cleanup. One retained
allocation owns the step, post-state and strings for each result.

An AppKit field that accepts a clear but exposes no value used to report
verified success. The new test requires unverified delivery and an unsafe
retry. A separate rapid-launch probe reproduced intermittent missing
application records twice in 15 runs with the PID still alive. With a
100 ms budget for the read-only application lookup and unchanged process
identity, 15 fresh launches passed. No mutation was replayed.

Native actions remain partial. The 74 exported agent-desktop names include
these three entry points. Open work includes additional control roles,
state flags, focus, choice and disclosure operations, pointer, keyboard,
scroll and drag actions, policy fallbacks, exact descriptor execution,
failure and cancellation evidence, and Windows and Linux library support.

### Native control delivery on macOS arm64 (0.123.0)

The C client in tests/fixtures/native_controls.c compares the pinned
agent-desktop library with Ferro built against each header. It checks
the focus receipt against an independent focused query. The background
AppKit field returned false after both successful requests on the pin.
It also checks repeated requests, step labels, delivery and retry flags,
post-state and the exact button event sequence for checkbox and disclosure
controls. A reverted checkbox must report unverified delivery and unsafe
retry. Result storage reserves the state byte and terminator separately.

A disabled native checkbox returned a failed action with unverified
delivery on the pin. Ferro refuses disabled controls before pressing.
That diagnostic difference remains open. Delegated focus, headed input,
additional roles and cross-platform embedded behavior remain open.
Cua HEAD 0ef6e44f is 379 commits beyond the pin with no driver changes
since 433d1a6b. The agent-desktop HEAD remains 433a9ca.

### Session and trace probes

With a private state directory, the pinned CLI generates separate session
IDs for duplicate names. Ending a session again returns the original end
time. Listing while an ended session is active fails. Clearing the active
scope permits listing again. The C trace reader and CLI share events by
generated ID. A display name alone fails. Ferro still lacks this CLI,
the corresponding agent-desktop MCP lifecycle and the trace C calls.
The Cua session implementation has a separate contract.

### Agent CLI lifecycle on macOS (0.124.0)

[The paired lifecycle client](../ci/test_agent_sessions.py) covers
start with --no-trace, a private list, duplicate names, a 128-byte
UTF-8 limit, control characters, active scope selection, idempotent
end and an ended scope. The pinned driver and Ferro pass. Ferro also
passes eight concurrent end requests, isolated private directories
and refusal of symlinks, hard links and unrelated SQLite databases.
The live Mac fixture reads the same snapshot using the generated ID
and environment, refuses a second directory and denies ended reads.

Default tracing, trace show and export, artifact settings, garbage
collection, full error details, long-lived clients during concurrent
end, MCP lifecycle operations, Windows and Linux remain open. Storage
is private to Ferro. The upstream CLI cannot consume the Ferro database.

### macOS CLI trace events (0.125.0)

[The trace comparison](../ci/test_agent_sessions.py) pairs session list,
trace show and a failed get with agent-desktop. It checks default tracing
behavior for new runs, --no-trace, ended runs, segment sequence, prefix
filtering, latest-N ordering, an unlimited page and command failure.
A preexisting no-trace database retained its metadata and trace choice
through concurrent migration. Eight writers produced eight complete
command segments and a ninth in-progress reader. Only allowlisted
commands emit metadata. No argument or desktop content is recorded.

Still open are nested events such as ref.resolve.start and
ref.resolve.error, structured failure codes, remaining command families,
explicit retention and GC, export, cross-transport recording, artifacts,
monotonic recovery across clock changes and non-macOS support.

### Embedded macOS trace reads (0.126.0)

[The C client](../tests/fixtures/trace_reader.c) reads a CLI-created
session against both SDKs. The paired test verifies a disabled session,
invalid pointers and encoding, prefix filtering, truncation, two reads
from the same process and owned strings after adapter destruction.
The second read exposed a duplicate sequence number in Ferro. Writer
transactions now allocate the next number within the process segment.
Embedded trace export and tracing other adapter operations remain open.

### Upstream check on December 30

agent-desktop HEAD remained at 433a9ca. Cua HEAD 2492289c was 386 commits
ahead of the pinned repository revision. Include the changes from
422ec01b and 1838873d in follow-up comparisons for macOS paint-driven
wakeups, native press verification and unlocked screen input checks.
These behaviors remain unverified against the newer revision.

### Trace HTML export on macOS (0.127.0)

The [session tests](../ci/test_agent_sessions.py) compare private
default output, a nested UTF-8 path, all events and a truncated tail
against the pinned CLI. The C client checks negative and positive
limits, invalid arguments and response lifetime with both headers.
Ferro escapes stored event content, refuses linked default directories
and publishes a file exclusively after the write succeeds.

The reference can replace an existing report. Ferro requires a fresh
path to preserve user data. Interactive filtering, screenshot artifacts,
warning details, export of interrupted segments and other platforms
still require comparison. The HTML is a static timeline with expandable
event details.

### Generated session IDs in the agent adapter (0.128.0)

The paired [adapter probe](../tests/fixtures/run_adapter.c) checks
status, zero-delay wait, missing app and missing snapshot in one
process. After end all four calls return invalid arguments and clear
the output. The CLI and C status responses expose the public run ID
and event mode. The trace contains four outcomes with structured error
codes on the two failures. Snapshot, wait and form action suites
exercise generated IDs with both libraries and fresh local apps.

Remaining work includes mid-operation end, MCP lifetime checks,
nested reference events, CLI failure codes and coverage of the other
adapter functions.

### MCP lifetime on macOS (0.129.0)

A [paired stdio test](../ci/test_agent_sessions.py) starts a CLI run,
checks status and its trace event over a long-lived server, then ends
the run externally. The same server denies status and app inventory.
The test reproduced both stale access and an internal key in status.
The server now resolves the public ID on each supported agent call.
Session management over MCP, operations already in progress at end,
error details, arbitrary label collisions and trace event completeness
still require verification. Cua bindings use their separate lifecycle.

### MCP run management and exports (0.130.0)

The paired MCP lifecycle case in [agent sessions](../ci/test_agent_sessions.py)
sends each request after its predecessor responds. A batched probe
showed that agent-desktop can complete independent requests out of order.
Both servers start a named no-trace run, list both runs, keep the
original binding for filtered traces and export, and return the same
timestamp for repeated end. A subsequent list on that binding fails.
Ferro rejects duplicate fields, invalid limits, embedded NUL paths
and per-call binding overrides. The legacy Cua catalog stays separate.

Cursor, multi-agent and screenshot options, session GC, concurrent
request scheduling, cancellation and cross-platform behavior remain open.

### Cached reference failures in macOS traces (0.131.0)

Paired tests exercise missing references through CLI get and click,
an MCP get and C execute-by-reference. Lookup start and error events
agree in order and code. The recorder omits supplied IDs and live
names. Successful lookup details, in-memory references, scroll, wait,
other CLI failures and interrupted reads still need comparison.

### Embedded debug callbacks (0.132.0)

The [C callback probe](../tests/fixtures/log_callback.c) compares
registration, replacement, removal, four concurrent host threads,
quiet status reads and a level 4 snapshot message. Ferro omits the
snapshot ID from missing-snapshot messages. The pinned library raised
a tracing borrow error when the listener called the library again.
Ferro separately exercises nested reference actions and unregistering
inside a callback with recursive delivery suppressed. Other upstream
diagnostics, levels, unload coordination and platform coverage remain open.

### Ended macOS run cleanup (0.133.0)

[Disposable store tests](../ci/test_agent_sessions.py) compare CLI and
MCP cleanup with the pin. They cover recent event protection, explicit
ended-only selection, minimum age, invalid flags and repeated calls.
Eight concurrent Ferro collectors reported one removal. A saved HTML
report survived and the collected ID could no longer open the run.
Only the ID is retained to deny stale callers.

Ferro skips active runs even with an age filter, retains default reports
and does not collect incomplete non-session commands. Recovery of
interrupted runs, explicit in-flight leases, recent snapshot activity
and non-macOS cleanup remain open.

Cua HEAD 18f20547 reached 388 commits ahead of the pin with no new
driver changes since 2492289c. Agent HEAD remained 433a9ca.

### Session cleanup during command execution (0.134.0)

A [paired wait and cleanup test](../ci/test_agent_sessions.py) starts
a 12-second wait and ends its run from another process. Explicit cleanup
skips the live command, then collects the run after the test terminates
the waiting process. The same comparison runs with tracing on and off.
This supersedes using incomplete event sequences to infer liveness.

A shared directory lock protects an admitted command. The collector
checks exclusive access under the same database transaction that
selects and retires runs. The directory and reports stay in place.
Embedded and MCP process termination during cleanup, long-lived idle
sessions and snapshot recency still need separate comparisons.

## 0.135.0 — Embedded macOS pointer events

Run `python3 -B ci/test_embedded_inventory.py -k pointer_contract` for
paired argument errors, struct layout and standalone hold rejection.
Run `python3 -B ci/test_pointer_abi.py` for moves, left, middle and
right double clicks, modifier flags, edge coordinates, denied access,
held buttons, takeover and failed location readback. The latter builds
a temporary library with recording hooks and checks both binaries for
the absence of the system posting symbol before invoking the client.

Cursor readback confirms location only. Physical event delivery, target
response, cross-display scaling, contention and timing under load still
need comparison on isolated desktops.

## 0.136.0 — Embedded macOS wheel input

The paired pointer contract covers nonfinite arguments, null adapters
and invalid modifier masks. The recording client checks the by-value
point, both axes, modifier flags, small fractions, half-line rounding,
ten-line chunking, zero and excessive deltas and takeover between
chunks. Physical scrolling, focus routing and application response
remain open. Run the two pointer checks from the preceding section.

## 0.137.0 — Embedded macOS drag

The paired pointer client checks null arguments, nonfinite endpoints,
excessive timing and the five-second combined limit. The isolated
recorder checks pickup, dragging, dwell and release. Simulated loss of
permission or another pressed button during movement triggers an
attempt to return to the origin and release. These checks verify event
construction and order. They cannot confirm that macOS permits cleanup
after permission loss. Compare physical drop outcomes, path timing,
process interruption and interactions with real button state separately.

## 0.138.0 — Embedded macOS notification listing

Run `python3 -B ci/test_embedded_inventory.py -k notification_contract`
for null output, null handles, layout and invalid UTF-8 comparisons.
Run `python3 -B ci/test_notification_abi.py` for an isolated synthetic
accessibility tree. Tests check row parsing, nested groups, malformed
rows, Unicode matching, action names, limits, index gaps, independent
list storage and a closed center. Real Notification Center access,
localized layouts and timing still require an isolated account.

## 0.139.0 — Embedded macOS dismissal policy

The pinned C dismissal calls select headless mode. The macOS provider
requires foreground access before opening Notification Center.
`python3 -B ci/test_embedded_inventory.py -k notification_contract`
compares missing identities, invalid filters, output clearing, denial
and safe retry with a synthetic app filter. Foreground actions and
other platforms remain independent gaps.

## 0.140.0 — Embedded macOS notification actions

The paired C client checks headless denial, malformed requests and
output clearing. The synthetic accessibility provider tests identity
changes between reads, missing rows, action-only button matching,
permission policy, unsuccessful delivery, retry and result ownership.
It replaces the system accessibility read and press calls before use.

All 89 pinned agent-desktop and 15 Cua Driver C function names are
exported on macOS arm64. This inventory measures symbol availability.
Behavioral gaps include automatically opening a closed center for
headed actions, restoring focus, localized notifications, actual
system delivery, concurrent list changes and cancellation. Verify
those with synthetic alerts on an isolated desktop.

### Upstream check

Agent HEAD remained 433a9ca. Cua HEAD d7b34347 was 395 commits ahead
of the pinned revision. The seven commits since 18f20547 did not
change libs/cua-driver. The sandbox now accepts driver 0.90.

## 0.141.0 — Notification listing in the macOS CLI and MCP

The pinned MCP schema matches. The isolated notification test compiles
a CLI with synthetic notification windows and replaces native reads
and presses. It compares filtered CLI and MCP results with the C
fixture, including Unicode, zero limit and invalid MCP arguments.
The command records the operation name in active traces. Filter values
and row contents stay out of the event record. Live results, automatic
opening, session interruption and other platforms need comparisons.

The notification and pointer recorders redirect the Darwin cache path
to their temporary working directories and assert local creation of
the interaction database. A prior concurrent run failed one identity
assertion while using the shared lock. The isolated suite passed.

## 0.142.0 — macOS notification waits

The C contract compares a zero deadline against the pinned SDK.
The isolated notification client exercises a reordered baseline,
a new duplicate, app filtering and MCP timeout redaction. Matching
uses the app name, title, body and ordered actions. The original row
number stays in the result. Polling can miss transient alerts between
reads. Long waits, wakeups, cancellation, denial and resource usage
still need comparisons against a live isolated account.

## 0.143.0 — Named macOS notification actions through CLI and MCP

The synthetic notification test first failed because the CLI did not
recognize the command. It now checks a missing fingerprint, headless
denial, changed title and a successful named press through the headed
CLI and MCP server. A successful accessibility press reports unverified
delivery and unsafe retry. The test replaces the system press function.
Actual effects and automatic opening of Notification Center remain open.

## 0.144.0 — Single notification dismissal on macOS

The CLI and MCP synthetic test verifies the app filter against the
original row number, checks the expected identity again, invokes
`AXDismiss` and requires fewer rows with the original app, title and
body. The unchanged fixture returns an uncertain outcome with unsafe
retry. Missing identity, stale identity and headless requests fail.
The test does not dismiss real notifications. Alternate accessibility
actions, hover-only controls and focus restoration remain open.

## 0.145.0 — Filtered macOS bulk notification dismissal

The synthetic CLI and MCP tests start with two Mail alerts and one
Calendar alert. A new Mail alert appears after the first dismissal.
Only the two original Mail rows receive dismissal actions. A second
scenario leaves one original row in place and reports one success and
one failure against the original index. An unmatched filter returns
zero. A headless request is denied.

The current comparison uses app, title and body. A new alert identical
to an old one can be indistinguishable. Real Notification Center behavior,
alternate controls, cancellation and automatic restoration remain open.

## 0.146.0 — macOS notification dismissal alternatives

The synthetic provider rejects the first action as unsupported. The
CLI then exercises removal from the parent or one exact Close button.
The test includes an unrelated Close project button. A changing row
initially triggered a second action against a stale identity. A fresh
read now stops that action. An uncertain delivery never tries another
route. These cases passed in `ci/test_notification_abi.py`.

Localized controls, alerts requiring pointer hover and focus recovery
still require isolated desktop comparisons.

## 0.147.0 — Stateless mouse holds on macOS

The CLI previously returned exit status 2 without a structured result.
Both commands now validate coordinates, buttons and repeated modifier
aliases before rejecting headless input with `POLICY_DENIED`. Headed
requests return `ACTION_NOT_SUPPORTED` because a stateless process cannot
guarantee release. The CLI comparison used the pinned headless executable.
The Ferro CLI and MCP recorder had no system event posting symbol.
These checks establish refusal behavior only.

## 0.148.0 — macOS coordinate clicks

The CLI initially exited with status 2. The new command and MCP tool
validate points, buttons, counts and distinct modifier keys. Headless
policy takes precedence over the click limit for valid unsigned counts.
Tests compared counts of 0, 101 and 4294967295 against the pinned CLI.

The recording executable cannot post system events. Both interfaces
produced two pointer moves and two right button press and release pairs
with Shift held and click states 1 and 2. The response marks delivery
unverified and automatic retries unsafe. The recorder does not prove
the effect on a real application.

## 0.149.0 — macOS coordinate scrolling

The CLI initially exited with status 2. The headless command now
matches the pinned policy denial. CLI and MCP tests recorded a default
vertical delta of −3. A horizontal request of 11.5 with Command held
sent chunks of 10 and 2 with no vertical movement. Responses preserve
requested deltas and mark application effects unverified. Tests also
reject zero motion, nonfinite values and deltas beyond the line limit.
No system event posting symbol was present in the recording executable.

## 0.150.0 — macOS coordinate dragging

The headless CLI initially returned status 2. It now matches the pinned
policy denial. The headed recording executable verified pickup, movement,
dwell and release for CLI and MCP. It also verified that simulated loss of
permission during movement triggered a return to the source and button
release. Interrupted delivery is uncertain and unsafe to retry automatically.

The recorder checked invalid timing and a deadline too short for pickup.
The CLI and MCP accept coordinate endpoints only. Reference resolution,
post-action wait scope and actual drop effects remain open. An explicit
zero duration currently uses one millisecond for the movement step.

## 0.151.0 — macOS coordinate hover

Five CLI comparisons initially returned usage errors. Headless requests
now match the pinned errors for coordinates, a reference, zero timeout,
zero duration and a positive dwell duration. The recorded headed CLI
and MCP calls emitted 18 movement events and verified the final pointer
position at (20, 30). The recorder cannot post system input.

The time budget applies before movement. Application response, reference
resolution, window focus and receiver checks still need verification.

## 0.152.0 — Stateless mouse holds on Linux X11

The initial CLI exited with status 2 and MCP lacked the two tools.
In a private X11 display, both Ferro and pinned agent-desktop refused
mouse-down and mouse-up with POLICY_DENIED in headless mode and
ACTION_NOT_SUPPORTED in headed mode. Ferro MCP matched these outcomes.
The fixture state, including the pointer coordinates, remained unchanged.
Discovery now includes 34 tools and both refusal commands are marked
as nonmutating. Other display sessions still require independent checks.

An absent Wayland socket initially produced PLATFORM_NOT_SUPPORTED on
Ferro. Both headed commands now match the pinned ACTION_NOT_SUPPORTED
response without opening an input backend. All three focused Linux
tests passed. This fixture still runs in X11.

## 0.153.0 — Stateless mouse holds on Windows

Windows shares Linux’s argument validation and button policy. A valid
request without --headed returns POLICY_DENIED. With --headed it returns
ACTION_NOT_SUPPORTED because a stateless caller cannot guarantee release.
The Windows comparison checks both CLI binaries, Ferro MCP, discovery and
offline help. The initial run found both tools missing. The hosted Windows job passed with both commands in both modes,
including 30 advertised tools and non-delivery checks for Ferro MCP.

## 0.154.0 — Stateless keyboard holds on macOS

Both commands initially exited 2. After implementation, exit status
and error codes matched in 52 CLI cases. Comparing the complete error
found a difference in delivery and retry. Both now report unknown for
unsupported holds. Invalid input and blocked shortcuts report safe retry
and no delivery. The policy recovery fields match. No key events are sent.

The final comparison matched all 52 CLI error objects and 52 MCP structured
results across 13 combinations, both force settings and two commands.
The MCP comparison used batches of six after the pin rejected calls over
its concurrency limit. Discovery lists 64 macOS tools.

- Initial comparison of MCP overload responses, cancellation and recovery at the
  eight-call limit. In a macOS stdio comparison with 120 ms waits, the pin
  accepted eight calls and rejected one of nine and four of twelve. Ferro
  processed every request serially. The batch of twelve took 1.46 seconds
  on Ferro and 0.23 seconds on the pin, including process startup.
  See 0.158.0 for the duration wait correction.

## 0.155.0 — Stateless keyboard holds on Linux X11

The first run timed out querying fixture state because the event monitor
was disabled. With monitoring enabled, both commands exited 2 in all 20
cases and discovery returned 34 tools. After implementation, both CLI
binaries and Ferro MCP agreed across ten cases per command, including
the F12 and F13 virtual terminal boundary, modifier aliases, invalid
syntax and forced refusal. The isolated X11 fixture remained unchanged.
Discovery and help now include both commands.


## 0.156.0 — Stateless keyboard holds on Windows

The [test-only run](https://github.com/Helms-AI/ferro-desktop/actions/runs/52783825626)
reproduced missing MCP entries and CLI refusals with the wrong exit status.
The implementation shares parsing and recovery messages with macOS and
Linux and applies the Windows shortcut list. On 9f47e06 all hosted checks
passed, including 24 CLI and MCP comparisons with the Windows pin.

## 0.157.0 — MCP message boundaries

- Verified the 4 MiB message limit on macOS, Linux X11 and Windows.
  A macOS ping comparison accepted 4,194,304 bytes in both drivers. At
  4,194,305 bytes the pin returned -32600 with a null ID and Ferro
  accepted the ping. The pin ignored a whitespace-only line and Ferro
  returned -32700. Both answered the final ping without a newline.
  These were the pre-fix results. macOS now matches the pin on those
  boundaries. A separate test caught invalid UTF-8 reaching the response.
  The new reader rejects NUL and invalid UTF-8 before routing. Linux X11
  passed five focused tests, including a valid request after invalid data.
  Windows passed the limit and recovery checks on 51b2063.
  Legacy and text-only Cua profiles retain their existing reader.

## 0.158.0 — Concurrent MCP duration waits

An initial batch delayed a ping and returned results for a duplicate ID
and a cancelled request. The new queue uses the connection’s monotonic
clock and keeps duration timers independent of UI references. The pin
and Ferro accepted eight waits and rejected one of nine and four of
twelve. The 12-call comparison took 0.14 seconds on Ferro with 120 ms
timers. The original serial measurement was 1.46 seconds.

Five local duration tests covered admission, duplicate IDs, cancellation,
open stdin, EOF draining, reuse and distinguishing numeric and string IDs.
A malformed cancellation with duplicate requestId fields previously
cancelled the first ID. It now leaves the matching timer untouched.
Linux passed six focused tests including busy and cancelled calls.

The original timer shortcut accepted a wait in an ended session. A new
paired test caught this. Named waits now enter the existing synchronous
session and trace path. Both executables refused the ended wait and
all five timer checks passed. Concurrent named waits remain open.

- Open — Compare cancellation during desktop actions, mixed blocking calls,
  desktop reference ownership and recovery when clients disconnect.

## 0.159.0 — Cua configuration reads and the default tree budget

Before this change `call get_config` exited 2 and both Cua catalogs lacked
the tool. A 275-button WebKit page returned an untruncated tree. The new
read and the window walker share the same defaults. The page now reports
a 250-node limit. Setting max_elements to 2,000 exposes the last button.

The CLI, standard MCP, legacy and text-only profiles returned the same
configuration on macOS. Standard discovery now lists 65 tools. Paired
legacy and text-only checks matched the complete discovery entry and
text response. Tree limits, saved values and image fields matched.
Both drivers rejected reserved and ended labels. Ferro reports its own
version and disables agent cursor and badges. The pin reports an enabled
cursor and minimal badges. Invalid session types, full output, saved
settings and Windows and Linux behavior still need work.

## 0.160.0 — Cua session screenshot limits

The first calls returned Unknown tool. Paired macOS legacy and text-only
checks now match updates, readback, sibling isolation, overflow rejection,
no resizing at zero and the reset on end and restart. A separate test
checked a new connection. Values remain in the connection’s private
session database.

A second comparison found differences for negative numbers, null,
nonnumeric strings and numeric strings with leading zeros. After the
parser correction all four cases matched the pinned results. Only
max_image_dimension is writable. Other settings, global persistence and
the standard MCP and CLI write paths remain open.

The macOS capture test decoded three PNGs from a private red window.
The longest edge measured 128 pixels for the configured session and
160 for a single request override. A sibling session retained its larger
width. All three images preserved the fixture color and reported width.

## 0.161.0 — Cua query limits on macOS

A one-row budget originally returned an empty result even when button 275
matched. The walker now spends the budget on matches and retains their
ancestors. A two-match request returned records 27 and 270 with an explicit
truncation hint. Whitespace alone incorrectly bypassed the 250-node default
until the blank-query check was corrected.

Four paired legacy MCP comparisons passed with a 10-second deadline. They
checked markdown, indices, visited and returned counts, and truncation for
one or two matches and a missing term. Earlier default-timeout comparisons
returned partial trees. The original cases passed on the unchanged deadline
on a later run. Timing under load remains open.

The first cross-process read of the final button returned STALE_REF.
Restoring the visited node count instead of the match count fixed the
readback. No search text is saved. Both the CLI and paired MCP tests
passed again after the change.

## 0.162.0 — Full Cua tree representations

Before the change, the macOS CLI rejected full_output and MCP returned
no tree. A first implementation added a format marker. The pinned driver
skips that step for a full read. It also preserves both representations
for each explicit format, including elements and markdown. The corrected
small CLI comparison and paired MCP reads passed.

The larger 275-button test timed out under load during setup and the
ordinary baseline read before it could test the expanded limit. A batch
read experiment still timed out and hit a depth mismatch, so it was removed.
A separate timing probe then read all 278 elements in full mode. The
ordinary view returned 247 indexed elements and stopped at 250 nodes.
The original large CLI test and paired MCP suite both passed on fresh
fixtures with unchanged deadlines. Performance under load remains open. Extra walk diagnostics, background input metadata and
text fidelity remain separate work. The pinned native walker also reserves
budget for sibling controls outside web content. Verify this separately
from the WebKit cases.

## 0.163.0 — Cua walk diagnostics

The initial three full-output checks lacked nodes_visited. The first
implementation reported two pending nodes at a three-node limit where
Cua reported one. The native walker now reserves room for siblings.
Web content, filtered searches and earlier cached prefixes keep linear
traversal. A locator marker distinguishes new shared budgets without
storing the query or element labels.

Paired reads at limits 1, 3, 8, 15, 16, 22, 25 and 50 matched roles,
visited and pending counts, stop reasons and truncation. Elapsed time
was nonnegative. Both drivers returned four indexed rows at 15 and ten
at 22. The partial reference test checks both boundaries and resolves
the text field at 22. A stale read passed on a fresh window. Further
checks under load remain open.

After integrating main through #143, a further macOS run timed out waiting
for WebKit. Four CLI cases failed to observe the expected fixture text.
One partial read reported a timeout before reaching its node budget.
The offline suite and Windows object compilation passed. Live regression
verification remains open.

## 0.164.0 — Verbose Cua tree reads

The first MCP checks failed in standard, legacy and text-only modes.
All three passed after adding the boolean option. Malformed and duplicate
values are rejected. Seven tree tests passed after correcting the case
where only full output enabled diagnostics. Verbose reads retain the
requested format and ordinary budget, including explicit limits.

All 31 interop tests passed. Two runs against the pinned driver matched
with verbose off and on in a one-node native read. Both retained markdown
and the requested limit. The dedicated WebKit check matched the pin
at three nodes with verbose off and on. Both dedicated comparisons
passed together after the fixture setup was factored out.

The broader browser test twice timed out waiting for Search catalog.
CLI limits, tree output and full formats passed. The partial reference
and default budget cases timed out. Response notes,
background input metadata and incremental reads still need verification.

On a later run the default WebKit read lacked three observations.
A fresh run passed all three paired tests, including the full browser
comparison. Both outstanding CLI cases passed with unchanged deadlines.
The pinned agent-desktop adapter returned -9 instead of -3 and session
start timed out during the first regression run. All 15 session tests
passed on rerun. Inventory, help, ABI checks, MCP sessions and Windows
object compilation passed. Both upstream heads were unchanged.

The clean checkout passed 15 session tests, the text-only comparison
and nine embedded inventory checks. The placement suite reported six
failures and three errors across 13 tests. The pinned driver failed two
minimize calls. Ferro missed expected foreground windows and an activation
field. App inventory deadline responses differed. The remaining macOS
suites did not run in this pass.

On focused retest, window focus and foreground activation passed.
The pinned minimize command failed twice again. The app inventory
comparison reproduced a missing partial result. The pin reported an
invalid AppKit process ID of -1. Ferro omitted the record without
marking the list incomplete. This needs a deterministic fixture.

The embedded window operations test also failed an assertion in the
pinned agent-desktop library. The separate snapshot, action and wait
adapter checks and seven Cua SDK tests passed.

## 0.165.0 — Partial macOS app inventories

Both filtered CLI and MCP tests initially returned an empty list
without a partial result. The first fix exposed unsigned rendering of
-1. The corrected build returns -1 and 0 with their original indices,
sets `complete` to false and leaves complete responses unchanged.
The fixture runs in a disposable executable. Other invalid AppKit
fields and stability during process churn still need comparison.

The [inventory fixture](../ci/test_app_inventory.py) also preserved a valid
GUI application between two invalid process IDs. Both filtered transports
passed with and without invalid rows. The plugin build runs this test.


The first live comparison returned a partial result where the pin had
already recovered. A transient invalid row reproduced the mismatch.
Ferro now refreshes a partial result once within the original deadline.
The fixture passed, followed by the live agent-desktop CLI and MCP
deadline comparison and 31 interop tests. Full inventory stabilization
across repeated changes is still open.

The installed 0.164.0 marketplace runtime passed both verbose comparisons
on fresh native and WebKit fixtures. The 0.165.0 clean checkout passed
inventory and MCP session checks. [PR #147](https://github.com/Helms-AI/ferro-desktop/pull/147) covers partial app inventories.

### Follow-up on 0.164.0 macOS regressions

Of 215 tests, the window and surface event tests errored. Both passed
on individual reruns. The reference repeatedly timed out reading
`AXMinimized`. On a fresh fixture, Ferro minimized and restored the
target. Both CLIs and Ferro MCP agreed on both windows at all three
stages. The sibling stayed unminimized. The original reference-driven
sequence and embedded test remain open.

The 0.165.0 offline suite passed through Windows object compilation.

## 0.166.0 — Configuration read labels

The CLI rejected all five non-string labels. Legacy and text-only MCP
also rejected them, while pinned Cua returned the unnamed configuration.
The paired comparison now passes for null, a number, a boolean, an object
and an array. A string label still selects its own setting. Unknown and
duplicate fields remain invalid. The comparison also caught a difference
in the unnamed dimension confirmation, now corrected. The direct CLI
tests exercise Ferro locally. The reference CLI requires a daemon.

An ended unnamed session refused a numeric label. A named read remained
available and a fresh transport started independently. A separate probe
with a disposable home exposed a settings gap. Cua retained a default
of 719 on the next connection. Ferro returned 1366. The named override
of 717 stayed separate. The 46 interop and lifecycle tests and 15
agent-desktop session tests passed.

The first Linux CI run and the local Windows build failed because the
shared session parser referenced a macOS-only source file. Moving the
read argument helper into the shared module fixed the Windows build.
The macOS paired comparison and all 46 interop and lifecycle tests
passed again. Linux CI and the hosted Windows object check passed on the corrected commit.

### Open configuration cases from the Cua reference

In a disposable home, three direct stdio connections confirmed that
the unnamed screenshot limit survives reconnection, including zero.
A named override of 808 took precedence over a default of 640. Ending
and restarting that named session restored 640.

The pinned macOS driver accepted saved element limits of 1–2000,
depth limits of 1–25 and timeout limits of 100–120000 ms according to
its validation messages. It accepted decimal strings. Zero, null and
`default` reset the depth. An invalid timeout rejected the entire update,
including a valid element limit. A named change to the walk limits
affected an unnamed read and a later connection. These are reference
observations. The corresponding Ferro checks remain open.

## 0.167.0 — Saved screenshot limits

The first test returned 1366 instead of 640 for another session and
for a restarted named session. The write also reported success against
a symlink. The revised storage kept 808 in the named session and used
640 elsewhere. Ending the named session removed its override. A saved
zero survived reconnection, as did the maximum 32-bit unsigned value.
An oversized update left the prior value intact. A second home was
isolated. A symlink write failed without changing its target.

On a private macOS window, 0.166.0 returned a 480-pixel image instead
of the saved 144. Three subsequent 0.167.0 CLI processes returned
144, 192 and 144 pixels with an explicit override on the middle read.
All three images showed the red fixture. The pinned legacy and text-only
comparisons and 48 local interoperability and lifecycle tests passed.

All 31 combined capture and session tests passed. Storage checks covered
a foreign SQLite database, a corrupt file, a non-private file, a hard
link and symlinks to a file and directory. The tests verified refusal
and unchanged contents. The offline suite passed through Windows object
compilation.

On Linux, the paired Xvfb run reported 21 failures and two errors.
Key holds differed in window activation and two disclosure checks hit
timing failures. All three affected tests passed in isolation with
unchanged deadlines. All ten offline Firefox tests passed.

## 0.168.0 — Saved accessibility limits

On macOS, legacy and text-only MCP passed the saved settings comparisons
against pinned Cua. The live window test passed both one-node reads.
Six other cases initially differed on node visits or element counts.

Ferro omitted the native title bar buttons and applied the saved depth
to searches and full output. After both fixes, twelve comparisons passed
against the same warmed window. The first full walk had shown a transient
one-node difference, so the test opens the tree before comparing it.
The checks include saved depths of 1 and 25, a one-node default, explicit
limits, and timeouts of 4500 and 7100 milliseconds.

Fifty offline interoperability and session tests passed, along with
Windows object compilation and clean-clone inventory and MCP checks.
The first WebKit run missed observations and truncation details.
A subsequent browser wait timed out. All four window tree tests
passed across reruns with unchanged deadlines. Timing under load
remains open. [PR #150](https://github.com/Helms-AI/ferro-desktop/pull/150).

All nine embedded inventory checks passed. Of 13 placement tests,
three had failures or errors. The reference failed to minimize or
focus its test windows. Ferro missed the front window in three
assertions. The stability item stays open.

The pinned embedded window operation assertion failed. Both embedded
action clients had errors. The snapshot and wait clients passed.

## 0.169.0 — Mixed configuration updates

Ferro initially rejected combined screenshot and window tree changes
in 18 comparisons across two macOS MCP profiles. After the fix, a
shared screenshot size of 420 survived a named override of 100, while
the depth of 4 applied to both sessions. An oversized value rejected
the group. A failed write preserved a private override of 220 and
left the unrelated file untouched.

Using the macOS launcher and the locally built runtime, six checks passed for storage, scope and MCP responses. Marketplace verification remains separate.

## 0.170.0 — Cursor badge settings

Ferro previously returned a fixed `off` for the badge mode. The first
comparison exposed 62 differences across the two macOS MCP profiles.
Both profiles and all 21 lifecycle tests passed after saving the mode
in the private settings store. A named change to `verbose` survived a
new connection. An invalid mode preserved the previous settings.
Resetting returned `minimal`. The agent cursor remains disabled.

All 52 local interoperability and lifecycle tests passed. A fresh clone passed
inventory and both MCP profiles. The offline suite also passed Windows
object compilation. [PR #152](https://github.com/Helms-AI/ferro-desktop/pull/152).

## 0.171.0 — Packed image preferences

A new connection initially reported PNG and quality 85 after saving
JPEG and quality 67. Both MCP comparisons now pass. Invalid quality
preserved the format and screenshot dimension. Resetting restored PNG
and quality 85. These results cover settings only. The packed tools
and JPEG output remain unchecked.

The offline suite passed, including 53 lifecycle and interoperability
tests. Inventory and paired MCP tests passed in a clean checkout.

In an instrumented private AppKit window, both drivers minimized and
restored the selected window three times. The first pinned result was
a timeout despite the window being minimized. The paired MCP sequence
also reported widths of 1687 and 1686 points. Four direct CLI cycles
per driver settled at 1686 points on the same 1687-point work area.
The exact paired geometry assertion remains in place.

Four additional MCP cycles per driver matched at both samples after
each call. Both reported 1686 points after maximize and 340 after
resize. The combined sequence remains open. Its next run stopped at
a pinned restore timeout before reaching maximize.

The paired sequence matched on a fresh run. Separate focus and
foreground checks still failed intermittently. The 0.171.0 macOS
regression run finished in 1122.596 seconds with 28 failures and
14 errors across 224 tests. The reports affected 41 distinct methods.
Browser tests accounted for 26 reports, tokens seven, disclosure three,
feedback three, events two and scrolling one. The host was heavily
loaded. These results remain open until the causes are established
and the checks pass. No test deadline was increased.

## 0.172.0 — Fresh snapshot reads

[The provider comparison](../ci/test_snapshot_batches.py) counts native
attribute calls on disposable macOS windows. Fresh snapshots initially
made no batch calls. The updated AppKit read used 24 single and eight
batch calls. WebKit used 58 single and 23 batch calls. The fallback
counts exclude failed batch attempts. Comparisons normalized generated
snapshot IDs and retained reference positions, states and text.

The first WebKit read after navigation sometimes lacked the document.
The comparison waits for the fixture label before measuring the three
paths. Cold-start reliability and full-run stability remain open.


Filtered searches previously used only scalar reads. The AppKit test now
observes batches and verifies the count through both fallback paths.
In the production browser run, checkbox state filters and subsequent
mutations passed. A second run reproduced an intermittent timeout in
the snapshot preceding the delayed link. Keep cold reads open.

A 2.2-second native read reproduced a successful match after a two-second wait expired. Text waits now share their deadline with traversal and discard expired candidates before saving references. All five provider checks passed together. An in-flight native call may still return after the deadline.

The missing-app regression test caught a lost `APP_NOT_FOUND` detail on timeout. Check expiry only on successful reads to preserve the error. The final build passed 53 interoperability and session tests, five provider tests and six production WebKit tests.


The full macOS suite ran 224 tests in 537 seconds. Twelve browser,
two disclosure, two event and one feedback case failed or errored.
The field-clearing case failed before editing. Cua tree CLI and
navigation reported stale references. Keep both safeguards and
the original deadlines in place while investigating.


## 0.173.0 — Control state reads

[The snapshot probe](../ci/test_snapshot_batches.py) reproduced a separate
focus request in AppKit. The updated build reads enabled, focused,
expanded and disclosing flags together without asking for field values.
AppKit used 19 individual calls and nine batches. WebKit used 43 individual
calls and 28 batches. All five probe cases passed.

Both event cases and the profile feedback case passed together in 49 seconds. Together with the 17 browser and disclosure tests, these cover every failure and error from the 0.172.0 full run.

The 0.173.0 full macOS run completed in 459 seconds with 222 passes and two errors. The profile feedback, disclosure, window event, CLI tree and navigation cases passed. Unfocused field delivery timed out and the surface event response lacked a data payload.


## 0.174.0 — Unfocused field verification

[The slow-read fixture](../ci/test_snapshot_batches.py) acknowledges one
synthetic write and returns the unchanged field after a delay. The old
loop performed all 25 reads. The new check bounds polling from the time
of the write and rejects late confirmation. Earlier reference lookup
and a native call already in progress can still exceed this interval.
All six provider tests passed. The production build passed unfocused
delivery, clear, stdin, readable text, secure fields and surface dismissal.

The surface fixture previously closed after 450 ms, which could precede the initial menu observation. The fixture now signals the second menu read before the test triggers dismissal. The watcher still has five seconds. Event failures now report the error code and baseline counts. Production event behavior is unchanged.

The 0.174.0 macOS run completed 224 tests in 502 seconds with 10 failures and three errors. The two previous errors passed. Multiple failures occurred before WebKit labels appeared. The text-only explicit file and profile highlight commands exceeded their process limits.


## 0.175.0 — Window image encoding

[Paired MCP checks](../ci/test_capture_live.py) compared native and
resized PNG, native JPEG and resized JPEG at quality 1 and 95.
Dimensions, target color, coordinate metadata and MIME types matched.
The [pinned decoder](https://github.com/trycua/cua/blob/529243667397abaec5f178035920cc041aed98c6/libs/cua-driver/rust/crates/cua-driver-core/src/wire/decode.rs#L335-L354)
accepts quality only with JPEG. JPEG has no action capture ID.
[Window tests](../tests/test_capture.py) checked JPEG markers, default
quality against explicit 85, different quantization at 15, both MCP
profiles, unchanged CLI field names and no output file on invalid input.
The encoders may produce different compressed bytes.

The first combined comparison received one content block instead of two on one request. The earlier log did not identify the driver. The diagnostic now includes driver, format, quality, limit and error code without image data. The three live checks passed together on retry and three more paired Cua runs passed.

The 0.175.0 full macOS run completed 226 tests in 388 seconds with three failures. AppKit and WebKit cursor equality passed on a later run. The partial tree test passed on one retry and missed the field on another.


## 0.176.0 — Partial tree reads

The [instrumented partial tree](../ci/test_snapshot_batches.py) originally
used individual reads only. With batching below the depth boundary,
the 22-node traversal made 77 calls versus 137 individual calls in both
fallback modes. Two combined runs failed before the comparison while
waiting for WebKit readiness. The isolated comparison and all six
production Cua tree cases passed with the original deadlines.

The seven combined provider checks passed on retry. Production checks passed 17 cases across tree limits, navigation, querying, partial references, CLI handoff and token isolation.

The 0.176.0 macOS suite ran 226 tests in 451 seconds. Seven failed and three errored. Nine were browser cases, including two stale targets during set-value. The JPEG case exceeded a five-second MCP subprocess limit. The installed 0.175.0 runtime passed all four image checks.

All ten affected 0.176.0 cases passed in a single 24-second retry without changing the timeouts. Intermittent failures still need investigation.


## 0.177.0 — Parent-window validation

[A native probe](../ci/test_snapshot_batches.py) reproduced a stale
reference when the first AXWindow read returned a temporary transport
error. Target resolution retries that read once with the same process,
window, title, root and parent checks. It never repeats the action.
All four injected cases passed. This demonstrates one failure mode.
The original full-run traces do not identify which identity check failed.

All 29 WebKit methods passed in the 0.177.0 full run. This single pass does not establish the cause of earlier failures.

Five rounds of four tests ran in 47 seconds. Each test opened a fresh WebKit fixture and MCP server. No stale reference interrupted a valid edit. The old submit reference after navigation was rejected in every round. The cause of the earlier intermittent failures remains unconfirmed.

[PR #159](https://github.com/Helms-AI/ferro-desktop/pull/159) merged after all five required checks passed. The next comparison covers packed MCP app selection.

## 0.178.0 — Packed apps on macOS

[The paired test](../tests/test_packed_apps.py) passed against pinned Cua and failed on Ferro before implementation. Both now pass with a two-window fixture. Ferro exposes the preview through `mcp --packed-mcp`. The default catalog stays separate.

[PR #160](https://github.com/Helms-AI/ferro-desktop/pull/160) merged after all five checks passed. The next cases distinguish other Spaces from hidden windows.

## 0.179.0 — Packed apps on other Spaces

[The two-display fixture](../ci/test_window_spaces.py) reproduced a missing app with a window on another Space. All six combinations passed after filtering by membership and preferring on-screen windows. These cases simulate WindowServer replies. No active Space was switched.

The 0.179.0 macOS run took 438 seconds. Of 228 methods, nine had failures or errors, all in WebKit. Reports included missing tree content, deadline failures, unreadable checkbox state and unverified focus. All nine passed in a fresh run. The cause remains unconfirmed.

[PR #161](https://github.com/Helms-AI/ferro-desktop/pull/161) merged with all five checks passing. WebKit state reads remain under investigation.

## 0.180.0 — Checkbox read recovery

[The instrumented test](../ci/test_snapshot_batches.py) reproduced an unreadable state after a temporary AXValue error. Ferro now checks the returned Boolean or number and retries a temporary pre-action read once. Both denied cases recorded zero presses. The original WebKit trace did not include the native error code.

[PR #162](https://github.com/Helms-AI/ferro-desktop/pull/162) merged with all five checks passing. The 228-test macOS run took 422 seconds. Three WebKit disclosure methods errored and the WebKit feedback method failed. Both native disclosure tests passed.

## 0.181.0 — Delegated focus

[The instrumented fixture](../ci/test_snapshot_batches.py) reproduced three missed focus confirmations and a late result accepted after the request budget. The bounded witness checks the focused element and up to two parents. All ten probe tests passed. A real WebKit failure may have a different cause.

The first 0.181.0 run passed 227 of 228 methods. A new deadline guard rejected a zero-budget focus request without attempting it. The corrected build permits one attempt with immediate verification and no further polling. CLI search and all eight instrumented focus cases passed.

[PR #163](https://github.com/Helms-AI/ferro-desktop/pull/163) merged with all five checks passing. The corrected build passed all 228 macOS tests in 288 seconds, including the three WebKit disclosure tests and the feedback test. Intermittent behavior under load remains open.

## 0.182.0 — Packed app focus

[The placement comparison](../ci/test_placement_live.py) used two disposable windows and an independent agent-desktop witness. Both drivers focused the window identified in their listings. [Four packed tests](../tests/test_packed_apps.py) and the simulated Space inventory passed. The grant is opt-in and specific to macOS packed mode.

[PR #164](https://github.com/Helms-AI/ferro-desktop/pull/164) merged after the five required checks passed. Packed app launch is next.

## 0.183.0 — Packed app launch

[The launch tests](../ci/test_launch.py) used a process-local resolver and unique disposable bundles. Both launch tests, all five packed app tests and the paired focus check passed. Selection checks the instance returned by the existing launch implementation. The paired focus check does not establish launch equivalence.

Pinned Cua resolves an absolute app bundle path before looking up bundle IDs and localized app names. The 0.183.0 implementation refused paths. The embedded exact-name API retains its own input restrictions.

[PR #165](https://github.com/Helms-AI/ferro-desktop/pull/165) merged after all five checks passed. Absolute app paths are next.

## 0.184.0 — Packed app bundle paths

[The paired launch test](../ci/test_launch.py) confirmed that pinned Cua accepted a path that Ferro initially rejected. Both now select the launched fixture. The path refusal test exposed an abort on a numeric bundle type. After metadata validation all eight malformed or unavailable inputs returned errors on the same connection.

[PR #166](https://github.com/Helms-AI/ferro-desktop/pull/166) merged after all five checks passed. All 231 local macOS tests passed. Delayed selection for a running process is next.

## 0.185.0 — Delayed first window

[The paired test](../ci/test_launch.py) starts a private app and waits for its readiness signal. The app displays a window after two seconds. Pinned Cua selected its PID. Ferro initially returned “No process to select yet.” With the same 3.75-second allowance as a new process, Ferro selected the original PID and retained it on the next list call. The embedded launch path keeps its immediate check for running applications.

[PR #167](https://github.com/Helms-AI/ferro-desktop/pull/167) merged after all five checks passed. Duplicate instance selection is next.

## 0.186.0 — Duplicate app instances

[The paired test](../tests/test_packed_apps.py) starts two copies of a unique private bundle. Pinned Cua selected an existing PID by ID. Ferro first refused all duplicates. It now checks that every matching app shares the requested ID and URL, verifies the bundle metadata and uses the process returned by Launch Services. The test checks membership and retained selection. It does not establish a deterministic order between instances.

The fixture name is outside the pinned installed-app search roots. Cua reported it as uninstalled and Ferro refused the ambiguous name. Neither changed selection. A different-path third instance was tested only with Ferro. The embedded API still rejects multiple matches.

[PR #168](https://github.com/Helms-AI/ferro-desktop/pull/168) merged after all five checks passed. The 232-test macOS regression passed. Marketplace 0.105.0 subsequently passed duplicate-instance verification.

## 0.187.0 — Localized app launch

[The paired test](../ci/test_launch.py) creates two disposable apps under a private home with French strings and a Turkish localization table. Before the change, Ferro failed four cases that passed on pinned Cua. Now both drivers select the PID written by the intended app for a decomposed, case-varied exact name with an `.app` suffix and for a unique prefix. Tied queries and substring-only queries offered both candidates without starting either. A missing accent did not match.

[The process-local language fixture](../tests/fixtures/PackedLaunch.m) sets a French preference inside the test executable. The legacy French folder initially tied with Base. Normalizing its language identifier resolved the tie. This preference case has only been verified with Ferro.

[PR #169](https://github.com/Helms-AI/ferro-desktop/pull/169) merged after all five required checks passed. On the first full local run, 231 of 232 passed. The cursor differed after a WebKit scroll. Three isolated reruns passed unchanged. Cause unconfirmed.

## 0.188.0 — Protected launch targets

[The guard tests](../ci/test_launch.py) use inert bundles and [a process-local recorder](../tests/fixtures/PackedLaunch.m) that intercepts Launch Services calls. Before the fix, four blocked cases reached the recorder. Both reserved IDs and both switch types now fail before launch. A control request still reaches the recorder. No browser debugging endpoint or permissions prompt is needed.

The second full 0.187.0 run passed all 232 tests unchanged in 278 seconds. The original WebKit cursor discrepancy remains under controls and text.

[The selection test](../tests/test_packed_apps.py) compared both switch spellings on the same private app. Version 0.187.0 reported an ordinary name miss. Pinned Cua and 0.188.0 both reported a debugging refusal and still listed the original selected PID on the next request.

[PR #170](https://github.com/Helms-AI/ferro-desktop/pull/170) merged after all five checks passed. All 233 macOS tests passed. The packed computer observation contract is next.

## 0.189.0 — Packed computer observation

[The paired tests](../tests/test_packed_apps.py) exercised two processes with two windows each. Initially only pinned Cua exposed `computer`. Both now number views, observe the front window, switch by owned ID, reject a foreign window, return a choice after a lost view and clear selection on stop. A subsequent binding to another process rejects the prior window. The test checked a numbered control, a query, PNG and JPEG signatures and the requested PNG width.

Ferro-only checks read JPEG dimensions and compared quantization tables across saved quality and one-turn overrides. A malformed request or an unsupported action cannot deliver input. The packed implementation is read-only. A captured frame does not establish camera history, input mapping, full text equivalence, action receipts or replay.

[PR #171](https://github.com/Helms-AI/ferro-desktop/pull/171) merged after all five checks passed. All 236 macOS tests passed locally. Installed verification and action turns remain open.


## 0.190.0 — Packed accessibility actions

[Paired tests](../tests/test_packed_apps.py) used a disposable app. Ferro initially returned an invalid-arguments error. Both drivers now show the edited text, stop after the first click when the second control is missing and report zero completed actions when the first control is missing. A stale view delivers nothing. Ferro used background accessibility. The pinned driver activated the fixture in one probe, so activation remains open.

The failed-refresh test initially lost the receipt. The corrected response retained the count after the button hid its own window. A second click never reached another window. All three targeted action tests passed.

[PR #172](https://github.com/Helms-AI/ferro-desktop/pull/172) merged after all five checks passed. Four of 238 macOS cases timed out during browser snapshot, JPEG capture and CLI and MCP disclosure checks. All four passed unchanged in isolation. The complete rerun passed all 238 cases with unchanged deadlines.


## 0.191.0 — Packed window waits

[The paired wait test](../tests/test_packed_apps.py) initially passed only with pinned Cua. Both drivers now wait on the previously observed window and refuse excessive waits before delivery. Timings cover the whole round trip. Window changes and camera changes require separate checks.

The first movement probe found that Ferro kept the old window list. The refreshed list now changes on both drivers. The early-return assertion applies only to Ferro because the pinned driver took the full wait in the first probe. The stable wait, movement and lost-window tests passed together.

[PR #173](https://github.com/Helms-AI/ferro-desktop/pull/173) merged after all five checks passed. In three follow-up runs, pinned Cua returned in 3339, 3363 and 3325 ms. Ferro returned in 726, 728 and 677 ms. Each driver reported the changed bounds. Cua waits on desktop structure events when connected. Ferro polls the inventory. Event timing and transient changes remain open.


A second 0.191.0 run passed 238 of 240 tests. The WebKit cursor comparison differed and JPEG capture timed out. Both scroll tests and three JPEG checks then passed in isolation.

## 0.192.0 — Wait for visible changes

[Paired tests](../tests/test_packed_apps.py) delayed a private button title update by 250 ms. Before implementation Ferro waited the entire deadline for an explicit change and rejected a positive wait alone. Both forms now return the changed title before the deadline. Ferro retains one encoded image for the selected view, compares subsequent samples using the same dimensions and quality and releases it on view disposal. Sampling cannot verify every transient frame.

[PR #174](https://github.com/Helms-AI/ferro-desktop/pull/174) merged after all five CI checks passed. Both packed change forms and JPEG capture passed locally. AppKit and WebKit scroll delivery succeeded but the global cursor position differed across each test.


## 0.193.0 — Packed action receipts

[The paired tests](../tests/test_packed_apps.py) exposed missing metadata on observation, stop, stale input, a lost view and partially delivered actions. Ferro now records step names, outcomes and monotonic offsets. The response distinguishes attempts from completions and clears the view identity when a refresh fails. The history describes actual samples during the wait. A running call cannot yet report an interrupted step with a missing receipt.

[PR #175](https://github.com/Helms-AI/ferro-desktop/pull/175) merged after all five checks passed. Receipt, repaint and both scroll tests passed locally. A 160-pixel JPEG capture exceeded the five-second CLI deadline.

In two diagnostic runs of the original capture path, all 93 main-thread samples per stall showed a wait inside ScreenCaptureKit before encoding. An isolated build using a single-ID window array also stalled in ScreenCaptureKit. PNG and file output timed out in a separate control run. The production capture path remains unchanged.


## 0.194.0 — Packed step notifications

[Paired MCP tests](../tests/test_packed_apps.py) initially saw no progress events from Ferro. Both drivers now report the attempted step number, total, token and result before the final reply. The two-step test sets a private text field then presses a button. Notifications contain neither the value nor the button title. Timing under backpressure and interrupted calls remain open.

[PR #176](https://github.com/Helms-AI/ferro-desktop/pull/176) merged after all five checks passed. The local suite passed 246 of 247 checks. The JPEG retest passed in isolation. All 28 installed 0.193.0 checks passed.

## 0.195.0 — Packed text expectations

The paired fixture failed on Ferro with invalid parameters before implementation. Both drivers then completed three steps, stopped at a missing literal, refused a blank expectation before delivery, and performed one successful image-only lookup. The test checked the button against each driver's selected window. Ferro left the app in the background. The missing text stayed out of receipt metadata.

[PR #177](https://github.com/Helms-AI/ferro-desktop/pull/177) merged after all five checks passed. The full local suite passed 247 of 248 tests including the new paired expectations. The JPEG case timed out.

## 0.196.0 — Lossless repaint detection

The private fixture changed a three-point square while the window stayed in place. A quality-one JPEG hid the difference. Pinned Cua detected the change and Ferro originally missed it. Ferro now keeps a lossless image at the observed resolution and encodes the preview from that same capture. Three paired runs detected the change, then reported zero changes in a still interval of 1450 ms. The existing delayed repaint test also passed.

[PR #178](https://github.com/Helms-AI/ferro-desktop/pull/178) merged after all five checks passed. The full macOS run detected the small change with matching JPEG scan data and a still interval. The separate CLI JPEG case exceeded five seconds.

## 0.197.0 — Concurrent macOS window capture

A separate CLI read stalled after the MCP server captured the private fixture. Keeping the event loop active and delaying from zero to one second did not resolve it. Eight serial CLI calls completed within 138 ms each. The system utility returned the correct window in seven checks.

The CLI candidate uses a private temporary PNG with Apple's capture utility. It checks access and window identity before a bounded retry. A process-event test verified the opt-out launches no helper. All 17 capture checks passed with the retry. One intervening run failed file delivery during a rebuild. All 17 passed again on the next run. Forced termination can leave temporary data. MCP and embedded paths remain in process.

[PR #179](https://github.com/Helms-AI/ferro-desktop/pull/179) merged after all five checks passed. The full macOS run passed all 251 tests with the original five-second CLI deadline.

## 0.198.0 — Packed image defaults

A second client changed the saved format from JPEG to PNG and quality from 37 to 91. Pinned Cua retained the first connection’s JPEG defaults. Ferro returned PNG on the next read before the fix. Both now retain the initial settings across a stop and reselection. PNG and quality overrides lasted for one observation. A new connection returned PNG, used the new quality when asked for JPEG, then returned PNG again.

### Repaint fixture evidence

The initial installed comparison missed progress events on pinned Cua and reported an extra frame on Ferro. One repeat also changed JPEG scan data. A borderless test with a system-selected color space reproduced the extra frame four times. A sampled still interval changed 9,626 pixels by a single color level. The sRGB fixture changed only two output pixels in the 170-pixel-wide PNG sample. The JPEG scan and still-frame assertions were unchanged. Four paired 0.198.0 comparisons and three paired installed 0.196.0 comparisons passed. The installed progress case passed on repeat.

[PR #180](https://github.com/Helms-AI/ferro-desktop/pull/180) merged after all five checks passed. The new connection default case passed in the full macOS run.

## 0.199.0 — Concurrent MCP window images

With one client using native capture, a second default or legacy MCP client exceeded the five-second JPEG deadline. Both passed after standalone macOS servers began using the system capture utility for window images. The test checks which window appears and whether temporary files are removed. The utility may prompt for permission and abrupt termination can leave a private PNG behind.

Packed previews and embedded callers still capture in process. With `CUA_DRIVER_DISABLE_SCREENCAPTURE=1`, the fork monitor starts after the package launcher enters the native executable. This excludes setup commands that also ran with empty input.

[PR #181](https://github.com/Helms-AI/ferro-desktop/pull/181) merged after all five checks passed. All 18 capture checks passed again in the full suite.

## 0.200.0 — Compact snapshots and named controls

At 22:14 EST on December 30 the upstream heads were unchanged at agent-desktop `8b256fa` and Cua `e05aaa9`. The comparisons still use the pinned builds.

The deferred-window case reproduced premature readiness before the fixture fix. It does not prove the cause of every intermittent window miss. The driver still returns an error when there is no matching visible window.

Pinned Cua accepted named input and 0.199.0 returned invalid arguments. The candidate passed the paired macOS case using a fresh accessibility tree with no screenshot for each lookup. Two fixture callbacks confirmed the intended buttons were pressed in order.

Six paired batches verified lookup receipts and stale-view refusal. A blank name after a valid action stopped both actions before input. Neither action arguments nor field values appeared in the checked receipt metadata.

In isolated builds, a test helper delayed only the first window capture. The original 3.2-second first attempt exhausted the shared budget. Limiting it to 1.8 seconds allowed the retry after termination, permission and identity checks. The test verified all three images at saved, overridden and restored limits. This demonstrates recovery from a stall. It cannot identify the cause of the earlier intermittent package failure.

[PR #182](https://github.com/Helms-AI/ferro-desktop/pull/182) merged after all five required checks passed. The separate macOS regression suite flagged search, the delayed link wait, profile page highlighting and session-specific capture.

## 0.201.0 — Packed shorthand and WebKit focus

At 22:39 EST on December 30, agent-desktop remained at `8b256fa`. [Cua #11555](https://github.com/trycua/cua/pull/11555) advanced its head to `612e616` with changes to CI and a Hyprland release test. The comparison builds remain pinned.

0.200.0 rejected a bare numeric click before application selection. The candidate accepts the shorthand wire forms alongside the advertised objects. With no selected app, all seven valid forms reached the selection check and all nine malformed forms returned invalid arguments.

The paired shorthand test verified both field values, button callbacks and receipt counts. The field was row 5 in this fixture. The original runtime refused the shorthand request.

The 0.200.0 WebKit search case timed out twice before focus delivery. After confirming the process and window, the candidate reads role, subrole, title and description together. It falls back to individual reads for unsupported or incomplete replies and verifies the enabled state before dispatch. The fixture injected a 200 ms delay per scalar subrole read. The previous code read it three times and missed the 500 ms test deadline. The new code passed without changing the deadline.

A second fixture delayed the indicator geometry read by 600 ms. The old code missed the focus deadline before making an attempt. The candidate confirms background focus and rechecks the window before drawing feedback. The delayed fixture and standard highlight passed. Headed behavior is unchanged. Three search trials failed during editing under load. The isolated four-test rerun passed in 51.9 seconds. The load-related cases remain open.

[PR #183](https://github.com/Helms-AI/ferro-desktop/pull/183) merged after all five checks passed. The local macOS suite also reported errors or failures for session image limits and both page highlights. At 23:09 EST agent-desktop remained at `8b256fa`. [Cua #11556](https://github.com/trycua/cua/pull/11556) updated only Cua Spaces release files.

[Packaging passed](https://github.com/Helms-AI/ferro-desktop/actions/runs/52899529686). The separate macOS run passed 249 of 258 tests in 940.65 seconds. The checkbox fixture never exposed the expected label. The standard-input edit returned delivered but unverified. The tree budget, legacy image limits, profile snapshot and standard highlight timed out. The depth response lacked data, an ambiguous-window wait reported a timeout and the cursor moved during WebKit scrolling. Keep these cases open pending investigation.

The clean install passed 54 of 56 tests. The CLI file destination and legacy MCP default tree cases both reported that the window could not be captured for this process.

## 0.202.0 — Field enablement recovery

A 0.201.0 search trial failed before delivery because Ferro could not confirm the enabled state. In a focused private WebKit field, four of five injected cases failed on the old code. The candidate passed all five in isolation. A second run added zero-budget and clear cases. All seven passed in 21.14 seconds. An earlier combined run hit process timeouts in the edit and delegated focus tests.

The candidate retries only a temporary enabled-state read after repeating window, role, subrole and label checks under the same lease. This does not resolve the separate failure to verify a delivered write.

Four instrumented runs verified 12 standard-input edits and four literal arguments on the first read in 1–9 ms. The original failure did not recur. A separate fixture exposed an early stop when the value first appeared at 320 ms. The old loop exhausted its 25 reads within a 500 ms budget. Spacing later reads fixed that case. A 600,000 ms budget then exposed excessive waits between reads. Capping the delay at 50 ms fixed the second case. All nine edit cases and the unverified-write test passed. Five delegated focus subprocesses exceeded five seconds in the combined run.

The rebuilt CLI and MCP tests passed all six WebKit cases in 20.29 seconds. Delegated focus passed unchanged in 20.32 seconds. The offline checks passed, including the embedded library, 53 interoperability and session tests, ABI checks and the Windows object build. At 23:41 EST on December 30 the upstream heads were unchanged at agent-desktop `8b256fa` and Cua `80ddf2c`.

[PR #184](https://github.com/Helms-AI/ferro-desktop/pull/184) merged after all five required checks passed. The full macOS run passed the six WebKit cases, standard highlighting and both previously failing installed capture cases. Tree budget, session image limits and profile highlighting reported errors.

[Packaging passed](https://github.com/Helms-AI/ferro-desktop/actions/runs/52904267007). Marketplace PRs #254 and #255 shipped the verified 0.202.0 installation. The image-defaults comparison failed on the pinned Cua side. The scoped-window wait and several session-token cases need follow-up.

The macOS suite completed 258 tests in 1,070.63 seconds. Thirteen distinct tests failed or errored. Four had a second error during cleanup. The expanded WebKit tree, legacy session images, scroll snapshot and pinned Cua image-defaults comparison timed out. The profile snapshot lacked data, the window wait returned a timeout instead of ambiguity and seven token tests failed during readiness or response handling.

The unchanged rerun passed 13 of 17 tests. Three token tests timed out and the cursor moved during WebKit scrolling. The default tree budget, session image limits, profile highlight, scoped-window diagnostics and pinned image-defaults comparison passed.

## 0.203.0 — Window tree metadata

The installed suite ran in 552.45 seconds. Field input, search, form choice, the WebKit budget, four token cases and a saved-image limit failed. Two token cases also reported cleanup errors. All nine passed unchanged in 57.34 seconds. The full-run timing gaps remain open.

The full macOS run passed 254 of 258 tests in 852.37 seconds. The saved image limit, window event, default WebKit budget and page highlighting cases all passed unchanged on rerun in 64.83 seconds. Full-suite reliability remains open.

The old WebKit fixture recorded no grouped metadata reads for ten elements. After an initial timeout, the candidate completed the same fixture with ten grouped calls and two individual metadata reads. The fallback used 42 individual metadata reads. The output matched for all five paths, including a malformed position with misleading flags.

The 0.202.0 install run took 501.32 seconds. Four of the 17 failed tests also reported cleanup errors. The capture failures involved a saved image limit, session image limits, JPEG and the legacy MCP client. Both upstream heads remained unchanged at 00:09 EST on December 31.

All eight initial large-window comparisons exceeded the five-second client deadline. A diagnostic run measured 236 ms for 236 nodes and 1,208 ms for 282 nodes, with one 25-node section taking 631 ms. All eleven token tests passed with the separate metadata groups, but a filtered query timed out and a partial reference was stale.

The combined fixture first observed zero combined requests for 15 visited nodes. After an initial timeout, the new traversal passed all formats and six response paths with unchanged deadlines in 23.21 seconds. The normal path used 37 native attribute calls compared with 47 when metadata was a separate group. Neither request includes field values. At a depth boundary the driver still avoids fetching children.

The combined build passed all 14 tree and token tests in 39.35 seconds at lower load after 13 failed under heavy load. In an isolated comparison using the fixture navigation event and window owner as setup, the first pair matched and the next six reads timed out. A second run passed all eight reads at limits of 250 and 2,000 nodes. End-to-end times were 468–542 ms on 0.202.0 and 348–430 ms on the candidate. Traversal alone took 214–275 ms and 97–136 ms respectively. These figures predate the reference change.

The old reference test recorded no grouped reads. Grouping the three identity attributes reduced the fixture’s normal attribute calls from 37 to 31 and passed the stale-identity and fallback checks. The subsequent combined, Markdown and full format subtests timed out in that run.

The final candidate passed both instrumented fixtures in 25.12 seconds and all 14 live tree and session-token tests in 50.57 seconds. The package build checks, CLI and embedded API checks and Windows object build passed. The original deadlines were unchanged.

[PR #185](https://github.com/Helms-AI/ferro-desktop/pull/185) merged after all five checks passed. The full macOS run passed full formats, partial references, standard-input editing and session image limits. Default tree budget, saved-size capture, window events and profile highlighting reported failures or errors.

## 0.204.0 — Link destinations

On December 31, the reference heads were [agent-desktop 8b256fa](https://github.com/vercel-labs/agent-desktop/commit/8b256fa03b012b605d99cb41831a88fcafebfe5f) and [Cua 80ddf2c](https://github.com/trycua/cua/commit/80ddf2ccb22cd25ebea3ba36ff3d24e1f668b7f0). The project pins remain unchanged. The supplemental agent-desktop binary returned two distinct URLs and null for the button in both trials. Ferro timed out on a live read in one trial and during the snapshot in the other. Its separate CLI and MCP fixture passed.

The new deadline fixture observed two identity reads despite expiry after the first. A late permission denial returned `TIMEOUT`. The initial native reader also mishandled null, embedded NUL and error details. The pinned inventory flagged a changed input description. After moving URL guidance into the tool description, the live `desktop_get` input schema matched `860aa36c6f85` again.

The candidate now stops before a second identity read after expiry, discards late results and preserves a delayed permission denial. Five targeted tests passed in 39.42 seconds after correcting the sign of native error numbers. The first successful side-by-side comparison revealed that an excessive budget printed CLI help. After the argument fix, both binaries returned the same error codes at zero and 86,400,001 milliseconds. Both links and the button matched in both successful comparisons. No navigation event occurred.

The first protocol run after adding structured timeout errors caught a changed syntax exit code. After restoring exit code 2, all 55 protocol and session cases passed. Live inventory, help, agent sessions, embedded API, notification and MCP checks passed. The Windows object compiled. A clean checkout passed the live inventory and direct MCP checks. The full suite passed the live URL test and default WebKit budget but reported a search and navigation failure.

[PR #186](https://github.com/Helms-AI/ferro-desktop/pull/186) merged after all five required checks passed. Both hosted platforms verified unsupported URL reads and the macOS fixture passed the same-name link test. Installed verification is pending.

The 0.204.0 macOS run took 1,031.78 seconds. The link case passed. Nineteen tests failed or errored, including four timeouts in the pinned Cua driver during packed progress, named controls, row delivery and selection. Eight capture cases failed, including both MCP modes for one case. Search timed out taking a snapshot after navigating to results. Delayed enablement and window events lacked observations, disclosure timed out, highlighting failed and two scroll cases detected pointer changes. The cause of those movements is unconfirmed.

The clean 0.204.0 install passed 59 of 77 tests in 686.35 seconds. Three packed-app tests failed in the pinned Cua driver. The remaining failures involved capture, session tokens, WebKit budget and the second link read.

The 18 installed retests took 136.41 seconds. Fifteen passed, including both CLI and MCP URL reads. The session image limit and concurrent window capture still failed, and the pinned Cua driver timed out during debugging refusal.

## 0.205.0 — Text styles

The supplemental agent-desktop binary read two runs from the AppKit field. The text used nine UTF-16 units. A page ending inside the emoji returned the preceding characters, and a new page at offset three read the whole emoji. The button returned `ACTION_NOT_SUPPORTED`. Ferro accepted the flags after the parser change but still returned `INVALID_ARGS` on a live field.

After implementing the native read, the AppKit test passed in 4.54 seconds. The side-by-side comparison returned matching Helvetica runs at 15 and 18 points, red and blue foregrounds, left alignment, bold and underline changes, and matching UTF-16 offsets. The CLI and MCP discovery and argument checks passed. Windows and Linux objects compiled with the shared parser. Their native style implementations remain open.

The instrumented tests for text styles and link destinations passed together in 21.48 seconds. The plain run had exactly the requested three characters and the correct offset, with no invented formatting. An empty result skipped the native range call. A response containing more than the requested range returned no text.

[PR #187](https://github.com/Helms-AI/ferro-desktop/pull/187) starts from the merge of #186. The local checks passed for all 57 protocol and session tests, inventory, help, ABI, notification, MCP and Windows object builds. The clean checkout also passed discovery and direct session verification.

[PR #187](https://github.com/Helms-AI/ferro-desktop/pull/187) merged after all five checks passed. Native reads on Windows and Linux remain open.

The 0.205.0 macOS suite ran 264 tests in 965.877 seconds. The mixed formatting test passed. Nineteen tests failed, including four pinned Cua timeouts. WebKit, capture, feedback, scoped windows and scroll pointer checks remain open. Marketplace #260 and #261 merged. The installed 0.205.0 runtime reported 65 MCP tools. Its feature run passed 73 of 78 checks in 495.4 seconds, including mixed text styles. Standard input, saved and session image limits, link destinations and pinned Cua progress need retesting.

Seventeen of 19 full-suite failures passed unchanged on rerun. Window JPEG capture and the AppKit pointer check still failed. The installed rerun recovered both image limits and the pinned Cua progress case. Standard input and link destinations still failed.

## 0.206.0 — Linux text styles

[PR #188](https://github.com/Helms-AI/ferro-desktop/pull/188) adds AT-SPI formatting. The GTK fixture reproduced an unknown property, a missing color and an excessive timeout accepted by the CLI. All three checks passed after the fixes. The isolated suite passed 92 of 113 tests with 21 skips. Three window tests and two event fault checks also passed. An expanded focused run verified the empty field and unsupported button. Hosted Linux confirmed the expanded test.

[PR #188](https://github.com/Helms-AI/ferro-desktop/pull/188) merged after all five checks passed. The installed 0.205.0 Linux package reproduced the original failure. The same test passed in 1.698 seconds on the freshly installed 0.206.0 launcher and binary in an isolated Linux desktop. Marketplace #262 and #263 merged. The installed binary matched the tested artifact.

The published v1.4.1 binary predates formatting support and returned `INVALID_ARGS`. An isolated arm64 build from `8b256fa` with the locked dependencies matched the installed Ferro Linux binary on all three test pages in 5.877 seconds. The original v1.3.1 comparison remains separate.

The macOS 0.206.0 suite ran 264 tests in 1,342.101 seconds. The 30 failures and 17 errors covered 40 distinct tests. Fourteen browser tests, eight token tests, seven packed tests, three captures, three disclosures, two event tests, two feedback tests and one scroll test need rechecking. Mixed text styles passed. Host load was high. The installed 0.206.0 run passed 51 of 78 tests, including mixed styles. The 27 failing installed tests generated 29 failure or error reports. Nine of the 40 full-suite failures recovered on retest. Thirty-one still failed, including twelve browser and seven token tests. Of the 27 installed tests rerun, 19 recovered. Eight still failed in capture destinations, window capture, web form choices, field clearing, the default time budget, cross-label token retention, saved image limits and JPEG output.

## 0.207.0 — Windows text styles

The initial [Windows regression run](https://github.com/Helms-AI/ferro-desktop/actions/runs/52922343123/job/163845359795) returned `INVALID_ARGS` from the CLI and MCP on an ordinary edit field. The candidate uses UI Automation text ranges. Hosted validation remains open.

The [bounded client run](https://github.com/Helms-AI/ferro-desktop/actions/runs/52925790787/job/163856589604) matched classic Edit through CLI and MCP. Both RichEdit tests passed. The scroll ancestor fixture reported a foreground change. The [next revision](https://github.com/Helms-AI/ferro-desktop/actions/runs/52926470911/job/163858815807) limited the new client to formatting reads. The Windows suite passed all 68 tests including the original scroll assertion.

[PR #189](https://github.com/Helms-AI/ferro-desktop/pull/189) merged after all five checks passed. Packaging and installed checks remain open.

The publisher’s direct push was rejected by branch protection. The catalog change passed through [#265](https://github.com/Helms-AI/ferro-marketplace/pull/265) after [#264](https://github.com/Helms-AI/ferro-marketplace/pull/264). The annotated marketplace tag points to the catalog merge and the installed runtime matches the tested artifacts.

The macOS 0.207.0 suite passed 249 of 264 tests in 1,186.969 seconds. There were two failures and 14 errors across 15 tests. Nine waits for the browser fixture’s “Open edition” label failed before token behavior could be checked. Ten distinct token tests, two disclosure cases, a WebKit scroll, a window event and a saved image limit still need verification. The one-minute load average reached 510 near the end of the run. Load alone does not establish the cause.

The installed 0.207.0 suite passed 51 of 78 tests in 609.998 seconds. The 27 failing tests generated 30 reports. Nine browser setup waits failed. Seven returned status 1 without the test harness recording the driver error and two exceeded the 15-second subprocess limit. Other failures included browser tree content, window capture and image limits.

## 0.208.0 — Interrupted formatting reads

A Linux timeout after the first run discarded completed text on 0.206.0 and 0.207.0. A missing second attribute table returned false success. The candidate passed four Linux interruption scenarios with clean recovery and both existing event tests in 14.13 seconds. The [Windows failure run](https://github.com/Helms-AI/ferro-desktop/actions/runs/52927619411/job/163862564924) reported an early timeout as unsupported and a lost element as success. The corrected Windows suite passed 69 tests, including both failure cases and recovery.

The local menu dismissal check failed twice. The separate event timeout check saw only two samples on a subsequent run. Both passed on hosted Linux. The reference library log callback failed once, then passed unchanged with both Ferro header checks.

[PR #190](https://github.com/Helms-AI/ferro-desktop/pull/190) merged after all five checks passed. Early and late timeouts, native failures and follow-up reads passed on Linux and Windows.

Marketplace 0.127.0 installed from the verified tag. The 0.208.0 runtime reported 65 MCP tools. The installed Linux GTK formatting check passed in 1.063 seconds.

The 0.208.0 macOS suite passed 261 of 264 tests in 612.294 seconds. Both disclosure methods and the profile feedback method generated six reports. The CLI failed to confirm expansion. The MCP case timed out. Profile feedback encountered a focus error, stale references and a scroll timeout. All 11 token tests passed in the full run and the installed run without the 0.210.0 change.

The installed 0.208.0 package passed all 78 macOS checks in 282.180 seconds.

## 0.209.0 — Untitled Windows applications

[Cua #9855](https://github.com/trycua/cua/pull/9855) allows visible untitled windows in process queries and exact handle lookups. The Windows fixture tests empty titles, ASCII and Unicode whitespace, owned windows, tool palettes, minimized windows and hidden windows. It also checks that global and app-only queries exclude blank titles.

[Windows regression run](https://github.com/Helms-AI/ferro-desktop/actions/runs/52929985675/job/163870290412) reproduced both failures. The same process returned a titled window but omitted its untitled peer. An exact frame request also failed. The fix checks visibility, ownership, class, styles and bounds. The Windows object built locally. [Hosted verification](https://github.com/Helms-AI/ferro-desktop/actions/runs/52930716618) passed on Windows and Linux.

[Windows job](https://github.com/Helms-AI/ferro-desktop/actions/runs/52930716618/job/163872726775) passed 71 tests in 180.824 seconds. Both new tests passed against an isolated fixture. The shell class denylist still needs a direct fixture check.

[PR #191](https://github.com/Helms-AI/ferro-desktop/pull/191) merged after all five checks passed. Both Windows regression tests passed.

[First shell test](https://github.com/Helms-AI/ferro-desktop/actions/runs/52932014993/job/163877064052) passed the listing and frame assertions for all three excluded classes and the similar application class. The final foreground check failed. The rerun shows each fixture without activation and checks focus before calling the driver as well as at teardown.

Marketplace 0.128.0 installed from its verified tag. The 0.209.0 runtime reported 65 MCP tools. Windows and Linux binaries matched the tested artifacts. The installed Linux GTK formatting test passed in 0.977 seconds.

[Windows rerun](https://github.com/Helms-AI/ferro-desktop/actions/runs/52932807983/job/163879622584) passed 72 tests in 185.689 seconds. Showing the fixture without activation preserved the foreground window. Both the setup check and the final focus and pointer checks passed.

[PR #192](https://github.com/Helms-AI/ferro-desktop/pull/192) merged after all five checks passed. This fixture and evidence update leaves the runtime at 0.209.0.

Ten 0.209.0 cold browser launches alternated between local and installed builds. Each launch loaded the background fixture, found “Open edition” within the original ten-second budget and selected only the fixture process. Local waits took 0.439–0.676 seconds. Installed waits took 0.556–1.447 seconds.

The full macOS suite passed all 264 tests in 479.243 seconds. This clean run includes the CLI and MCP disclosure methods and profile feedback that failed on 0.208.0.

The installed macOS 0.209.0 suite passed all 78 tests in 287.377 seconds.

## 0.210.0 — macOS text waits

A private traversal test used the same accessibility read functions as the command, with delayed replies from a test provider. A failed batch incurred five extra individual reads after the deadline. A stalled first individual read incurred four. Both paths stopped at the late reply after the fix. This result alone does not explain the seven installed status-1 exits. The token setup now records the wait error and elapsed time.

[PR #193 verification](https://github.com/Helms-AI/ferro-desktop/actions/runs/52934846405) passed. Local protocol, session, help, embedded API and Windows object checks passed.

[PR #193](https://github.com/Helms-AI/ferro-desktop/pull/193) merged after all five checks passed. The targeted macOS suite passed 18 tests in 59.665 seconds, including the late batch, late scalar, recovery, previous reference and WebKit cases.

The first [Windows job on main](https://github.com/Helms-AI/ferro-desktop/actions/runs/52935837253/job/163889817256) failed before directional scrolling. The PowerShell fixture did not render in 45 seconds. The retry uses the same commit and deadlines.

[The unchanged Windows retry](https://github.com/Helms-AI/ferro-desktop/actions/runs/52935837253/job/163892487848) passed 72 tests, including directional scrolling. Marketplace 0.129.0 installed with 65 MCP tools. The installed Linux formatting check passed in 0.997 seconds.

## 0.211.0 — Disclosure deadlines

The pinned [agent-desktop disclosure implementation](https://github.com/vercel-labs/agent-desktop/blob/b0b7277bea09b770ef9d1fb45aad667bc432cd57/crates/macos/src/actions/chain/chain_disclosure_steps.rs) applies a shared deadline to delivery and verification. Ferro previously let preflight exhaust the timeout and then started a separate interaction wait. A private fixture reproduced delivery after expiry. With the fix a late enablement check returns `not_delivered`. Late acknowledgement returns `delivered_unverified` and an uncertain native reply remains `unknown`. Neither case repeats the press. The original WebKit failures still need a live recheck.

The live CLI, MCP and embedded WebKit cases passed. The first disabled-control run returned a timeout without the enabled-state report. A repeat passed. [The reference action dispatcher](https://github.com/vercel-labs/agent-desktop/blob/b0b7277bea09b770ef9d1fb45aad667bc432cd57/crates/core/src/commands/helpers.rs) loads the saved entry before starting the action timer. The revision preserves the existing cache restore path and starts the shared deadline at live target validation.

The revised candidate passed the delayed reply test, all eight disclosure tests and the embedded C WebKit comparison. A test module name collision required running the C check in a separate process. Four additional disabled-control runs passed without changing the 90 ms budget.

[PR #194](https://github.com/Helms-AI/ferro-desktop/pull/194) merged after all five checks passed. CLI, MCP, native timeout and embedded disclosure tests passed. The separate full 0.210.0 regression run has disclosure and profile glow failures under investigation.

The macOS 0.210.0 suite passed 261 of 264 tests. A CLI expand and an MCP setup snapshot exceeded five seconds. The profile feedback check missed a page glow or cursor. The installed run passed 75 of 78. Clearing and editing browser fields and saving a JPEG failed. All six failures passed on isolated reruns without changing the binary or deadlines.

Marketplace [#272](https://github.com/Helms-AI/ferro-marketplace/pull/272) and [#273](https://github.com/Helms-AI/ferro-marketplace/pull/273) merged after checks passed. Verified the annotated tag against the catalog merge, a fresh 0.211.0 install with 65 tools, and the installed Linux GTK formatting test.

## 0.212.0 — Browser accessibility descriptions

[PR #195](https://github.com/Helms-AI/ferro-desktop/pull/195) exercises the renderer against Chrome accessibility data. Same-title tabs in a disposable profile had different descriptions. A navigation changed the loader ID while preserving the main frame ID. A closed attachment failed without reading the surviving tab. Session integration remains open.

[PR #195](https://github.com/Helms-AI/ferro-desktop/pull/195) merged after all five checks passed. Both macOS disclosure tests also passed in the 0.211.0 full run. Browser navigation and explicit image output failed in that run and need retesting.

The full macOS 0.211.0 suite passed 260/264 tests. Both disclosure checks and profile feedback passed. Search navigation returned a stale reference, an explicit image capture failed and two token tests timed out.

The [0.212.0 package](https://github.com/Helms-AI/ferro-desktop/actions/runs/52940998889) passed. Marketplace [#274](https://github.com/Helms-AI/ferro-marketplace/pull/274) and [#275](https://github.com/Helms-AI/ferro-marketplace/pull/275) merged. The annotated tag points to the catalog merge. A clean install exposed 65 MCP tools and the installed Linux GTK formatting check passed.

## 0.213.0 — Bound browser observations

A replaced channel initially sent eight requests. It now refuses before sending any. A pending navigation reply initially prevented the next read. The provider now consumes the discarded response before accepting another observation. Target closure maps to a stale binding whether Chrome sends a detach event or a missing-session error first. No existing profile, remote debugging setting or public browser tool changed.

The private fixture passed, then a repeat returned `browser_action_unavailable` for the first tab. Timed repeats showed intermittent unavailability on the background tab under a two-second deadline. The automated checks use a synthetic stream. Run `python3 -B ci/test_browser_pipe_live.py` for the isolated Chrome comparison on macOS.

The installed 0.211.0 run passed 77/78 tests. The second clear reported unverified delivery. A repeat failed at snapshot setup. All four source failures passed in isolation. The 0.212.0 full run has also reported browser failures.

During the 0.212.0 macOS suite the one-minute system load average reached 619 on 18 logical CPUs. Browser cases failed during this interval. Retain the failures and rerun under lower load to distinguish scheduling delays from behavior differences.

[PR #196](https://github.com/Helms-AI/ferro-desktop/pull/196) merged after five checks passed. Public browser preparation and browser state remain open.

The 0.212.0 macOS run passed 248/264 tests in 827.427 seconds. Nine WebKit, four capture, one disclosure and two scroll cases failed. Retest under lower load.

Marketplace [#276](https://github.com/Helms-AI/ferro-marketplace/pull/276) and [#277](https://github.com/Helms-AI/ferro-marketplace/pull/277) merged. Clean installation from the annotated v0.132.0 tag exposed 65 default MCP tools. The installed Linux GTK formatting check passed.

## 0.214.0 — Isolated browser preparation

Legacy MCP originally omitted the tool and rejected every request as unknown. Discovery and refusal tests now pass. A live Chrome launch with an isolated profile passed session isolation, cleanup and restart checks. The normal mixed MCP catalog is unchanged. Windows and Linux do not yet advertise this command.

The idle browser process was reaped and its temporary directory removed after 300.72 seconds without a client request. The session expired. One embedded callback assertion in the pinned agent-desktop library passed on an unchanged rerun. The 57 interop and session checks, fresh inventory comparison, MCP checks and Windows object build passed.

Reran all 16 failing methods from the macOS 0.212.0 suite. Ten recovered. Capture failures included a legacy MCP image timeout, an explicit output file, concurrent capture and both MCP client modes. AppKit and WebKit scroll tests recorded different pointer positions. The cause of those movements is unresolved.

Installed 0.212.0 finished with five failures and two errors in capture. On 0.214.0 the new browser state test failed in all seven cases because MCP did not return a tool result.

[PR #197](https://github.com/Helms-AI/ferro-desktop/pull/197) merged after all five checks passed. The macOS session can launch a separate temporary Chrome profile with explicit consent.

Marketplace PRs [#278](https://github.com/Helms-AI/ferro-marketplace/pull/278) and [#279](https://github.com/Helms-AI/ferro-marketplace/pull/279) merged after checks. Verified the annotated v0.133.0 tag, clean install, headers, binaries and 65 default MCP tools. Both installed macOS browser preparation tests and the installed Linux GTK formatting test passed.

## 0.215.0 — Browser window inspection

Three macOS MCP tests, seven browser binding tests and seven snapshot tests passed. The first implementation returned a snapshot for a developer-tools page and accepted a null character in a filter. Regression tests now cover both refusals. The live test initially saw eight layer-zero windows. Hidden helpers are excluded from matching. The test now rejects the helper ID and verifies a live refresh in both MCP modes.

The headless test used a disposable profile and simulated only the native window lookup. An empty query passed argument validation. Blank tab and refresh IDs were refused in MCP argument tests. All 57 interoperability and session tests passed.

[PR #198](https://github.com/Helms-AI/ferro-desktop/pull/198) builds from merged #197. The staged clone passed browser argument checks, interface discovery and MCP session checks. The full offline run built the Windows object and passed the embedded and notification checks.

The next failing case used two real headless Chrome tabs titled “Duplicate” in the same window, with separate “Edition Alpha” and “Edition Beta” tooltips. A simulated native window let the test exercise the private pipe. The 0.215.0 refused the pair. Active-tab resolution and per-tab refresh remain open.

[PR #198](https://github.com/Helms-AI/ferro-desktop/pull/198) merged after all five checks passed. Two same-title tabs remain the next failing case.

[Marketplace #280](https://github.com/Helms-AI/ferro-marketplace/pull/280) and [#281](https://github.com/Helms-AI/ferro-marketplace/pull/281) merged after CI. The annotated v0.134.0 tag points to the catalog merge. A fresh install matched the runtime and headers and passed three macOS browser contract checks and the Linux GTK formatting test.

## 0.216.0 — Multiple tabs in a single window

A private two-page Chrome fixture reproduced the empty result. The candidate groups pages by Chrome window, keeps stable IDs by page and checks the full inventory before and after each observation. Headless Chrome passed both tests. A simulated window was used for the new duplicate-title inspection.

When visibility was ambiguous, title matching failed for a shortened report name. The regression now checks both a distinctive pair of fragments and a one-letter pair. Only the distinctive pair can select a page.

Headless timing · A diagnostic run spent 1,828 ms reading visibility and then exceeded the three-second read deadline during the next visibility check. A separate accessibility call took 1,906 ms within a two-second budget. Repeated reads remain open.

The real native window test ran against two files in a temporary Chrome profile. Both explicit tab reads returned the matching tooltip and the same visible tab. The native title regression first returned an incorrect success when the title changed. It now returns `browser_binding_stale`.

[PR #199](https://github.com/Helms-AI/ferro-desktop/pull/199) passed staged discovery, browser argument checks, all 13 binding tests and MCP session checks before submission. The offline build and 57 interoperability and session checks passed.

A 35-tab fixture reproduced a missing selection with two matching titles and 33 unrelated tabs. The candidate counted every page against the visibility limit. Two smaller cases attached to unrelated tabs even when a single title was sufficient. Three additional unmodified headless diagnostic runs passed, so timing stability remains unproven.

[PR #199](https://github.com/Helms-AI/ferro-desktop/pull/199) merged after all five checks passed. The same-title background selection test passed. Intermittent delays and visibility probe scope remain open.

## 0.217.0 — Chrome visibility checks

A unique longest title or a distinctive shortened title now resolves the active page without a visibility query. The 32-page limit applies to matching tabs. If no title matches, all pages remain candidates. The three- and 35-page fixtures both returned the right snapshot and inspected visibility on only two pages. No read deadline was extended.
