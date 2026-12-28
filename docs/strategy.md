# Implementation strategy

## What counts as parity

Target the union of the two pinned products' observable behavior across macOS, Windows and Linux. Track CLI, MCP and embedded interfaces separately. A matching command name alone proves very little. For each case record the platform, application toolkit, target, permitted input mode, expected state change, forbidden side effects and exact refusal outcome. Preserve differences where the upstreams disagree. Keep wire compatibility claims separate from behavioral parity.

Start with macOS because it lets us exercise native controls and browser content through one API. Verify the compiler and OS bindings before investing in a broad CLI. Browser work starts as soon as the first native control works.

## Engine boundaries

- **Ferro core** owns typed requests, target identity, grants, deadlines, cancellation, reference expiry, event ordering and delivery receipts. CLI, stdio MCP and an embeddable library call the same operations. Keep transport logic out of providers.
- **Platform providers** use narrow native bindings. Start with macOS AXUIElement, AXObserver and Core Foundation. Add Windows UI Automation and Linux AT-SPI with separate X11 and Wayland input capabilities. Evaluate [Ferro Plugger](https://github.com/Helms-AI/ferro-plugger) for compile-time provider selection. Prove each foreign call, callback lifetime and release path on its target OS.
- **Browser support** projects the same accessibility nodes into documents, headings, landmarks, links, fields, tables and navigation history. Keep browser controls distinct from page content. A provider reports what it can actually observe.
- **Input policy** distinguishes semantic actions, window-targeted background input and foreground physical input. A request sets the maximum permitted mode. Never raise a window, inject global input, access a browser profile or switch to CDP on an implicit fallback.
- **Verification** distinguishes refused, delivered but unverified, and confirmed. Only retry automatically when delivery is known not to have occurred. Reobserve on uncertainty. Serialize writes per target and lease shared input exclusively. A virtual display shares the user's OS session.

## Delivery order and exit tests

### 0. Prove the toolchain

Pin a publicly reproducible Ferro compiler revision and build a minimal test target on a clean Mac. First write a failing test for reading a known label from a fixture process. Bind the [attribute read](https://developer.apple.com/documentation/applicationservices/1462085-axuielementcopyattributevalue) and [action](https://developer.apple.com/documentation/applicationservices/1462091-axuielementperformaction) APIs. Verify denied access yields a structured error without prompting. Exercise callbacks, timeouts, Unicode and repeated cleanup. Document any compiler gap with a minimal reproducer.

### 1. One native interaction

Build a disposable two-window fixture with identically named buttons. Enumerate windows, snapshot one, find a single button, press it and verify only its counter changes. Bind each reference to a session, process instance, window, snapshot generation and node. Reject ambiguous matches, cross-session references and stale targets after replacement. Expose this path through the CLI first.

### 2. Accessibility-first browsing

Use a disposable Chromium profile and then Safari. [Chromium describes how a web document maps to AXWebArea](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/docs/accessibility/overview.md). Verify each browser independently.

1. Serve a deterministic local site with a labelled search field, a submit button, delayed results, duplicate link names in different sections and a destination heading. Keep another app focused and a second browser window open as controls.
2. Resolve the exact window and document. Search within the relevant landmark by role and accessible name. Return ambiguity if the scope is insufficient. Treat page text as untrusted data.
3. Set the field, read its value, submit once and wait for the results region using a bounded event subscription with a fresh-read fallback. Verify the fixture received exactly one submission.
4. Follow a scoped result. Invalidate old references on navigation, read the new heading and test back navigation. Confirm the control window, focus, pointer, clipboard and editor contents stayed unchanged throughout.
5. Repeat with a replaced node, an iframe, a modal, a tab change and a canvas without semantics. Report inaccessible content or missing capabilities explicitly. Record any browser that requires foreground delivery as a gap.

No CDP, JavaScript injection, extension, screenshot, or physical event may satisfy this milestone. Later, test each optional route independently under an explicit grant.

### 3. Desktop breadth and public interfaces

Work through the [inventory](parity.md). Add predicates, idempotent controls, waits, surfaces, notifications, window lifecycle, clipboard, batches, session traces and diagnostics. Test cancellation during a wait and failure halfway through a batch. Publish versioned CLI JSON, MCP schemas and a library ABI with shared conformance cases. Test two clients against one window and separate windows.

### 4. Background and visual operations

Test pixel targeting against fresh window captures, scaling, occlusion, moving windows, double-click, scroll and drag. Refuse stale captures. Measure focus and pointer changes throughout each action. Add explicit foreground control, virtual displays, cursor presentation, and separately authorized browser CDP. Evaluate local visual perception independently. Keep sandbox provisioning separate from display management and test VM cleanup after interruption.

### 5. Cross-platform qualification

Repeat the same fixture suite on Windows, Linux X11 and each supported Wayland compositor. Include native, Electron and webview targets. Publish a per-platform matrix of verified effects, verified refusals, unresolved gaps and unsupported cases. Measure cold start, snapshot latency, action-to-effect latency, memory and interference under concurrent use. Record hardware and sample counts alongside results.

## Change discipline

For each behavior, capture a failing test first, implement the smallest passing Ferro path, then refactor and run the full regression suite. Run upstream comparisons only on disposable fixtures, resetting state between drivers. Check effects independently of driver success messages. Keep real user windows, credentials, profiles, screenshots and traces out of test artifacts. Publish synthetic evidence only.

For each upstream update, review the pin diff, enumerate added or changed contracts and rerun affected cases. Ship from a clean checkout with submodules absent. Document remaining gaps before claiming parity.
