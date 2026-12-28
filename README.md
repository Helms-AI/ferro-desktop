# ferro-desktop

A desktop automation engine written in [Ferro](https://github.com/Helms-AI/ferro). The goal is to let agents operate native apps and browse the web through the operating system's accessibility APIs, with verifiable results and explicit control over whose keyboard, pointer and windows may be affected.

**Early prototype for macOS on Apple Silicon.** The CLI and stdio MCP server share five read-only operations. The MCP server also supports reading, focusing, editing and pressing selected controls through macOS accessibility. See the [implementation strategy](docs/strategy.md) and [parity inventory](docs/parity.md).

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

For MCP clients, set the executable to the absolute path of the built binary and pass `["mcp"]` as its arguments. Send one JSON-RPC object per line on stdin. The server handles legacy initialization and initial modern discovery. Tool responses carry the same CLI envelope in structured content and JSON text.

| CLI | MCP | Scope |
| --- | --- | --- |
| `version` | `desktop_version` | Product version and build target |
| `permissions` | `desktop_permissions` | Accessibility, screen recording and System Events automation preflight without prompting |
| `list-apps [--app NAME]` | `desktop_list_apps` | Running GUI applications with process start identity |
| `list-windows --app NAME` | `desktop_list_windows` | Visible layer-zero windows for an exact app name or bundle ID |
| `snapshot --app NAME [--window-id ID] [--max-depth N]` | `desktop_snapshot` | One visible window, up to 2,048 accessibility nodes and depth 24 (default 10) |
| MCP only | `desktop_get` | Read the label or text of a referenced control |
| MCP only | `desktop_focus` | Set accessibility focus and verify the focused flag |
| MCP only | `desktop_set_value` | Set and verify a nonsecure text field |
| MCP only | `desktop_click` | Send one accessibility press to an enabled button or link |

Both inventory tools accept the MCP argument `app`. The window provider matches Core Graphics titles against accessibility titles within the same process. Duplicate or unavailable titles can prevent a match. Minimized windows, unscoped window enumeration, deadlines, permission requests and cross-platform support remain open. Avoid logging responses containing application or window data.

## Reference lifetime

Call `desktop_snapshot` with `app` and, when more than one window matches, `window_id`. Select a returned `ref_id` by role and label. Use that reference on the same stdio connection. Focus the field explicitly before setting `value` in WebKit. Read the field back before submitting. A successful press reports unverified delivery. Observe the resulting page before deciding what to do next.

Each new capture replaces the live reference set. Exiting the process releases it. Standalone CLI snapshots are for inspection only. No references are stored on disk yet. Treat the MCP server as capable of changing desktop state with the launching process’s permissions. Connect only trusted clients.
