# ferro-desktop

A desktop automation engine written in [Ferro](https://github.com/Helms-AI/ferro). The goal is to let agents operate native apps and browse the web through the operating system's accessibility APIs, with verifiable results and explicit control over whose keyboard, pointer and windows may be affected.

**Early prototype for macOS on Apple Silicon.** The CLI and stdio MCP server share four read-only operations. Desktop actions and browsing remain planned. See the [implementation strategy](docs/strategy.md) and [parity inventory](docs/parity.md).

## First demonstration

Leave a text editor focused. In a separate browser window, find a search field by its accessible label, enter a query, activate Search, follow a result and read the destination heading. Verify the editor kept focus and its text and the pointer stayed unchanged. Run against a local test site without browser debugging, extensions, screenshots or physical input.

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

Use the [Ferro v0.2.0 release](https://github.com/Helms-AI/ferro/releases/tag/v0.2.0) for macOS arm64. Tests use Python 3.11+ and Swift to launch an isolated two-window AppKit fixture in a logged-in desktop session. The full native checks require Accessibility and Screen Recording permissions for the launching application. Tests never request them. The version response currently identifies this target statically.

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

Both inventory tools accept the MCP argument `app`. The window provider matches Core Graphics titles against accessibility titles within the same process. Duplicate or unavailable titles can prevent a match. Minimized windows, unscoped window enumeration, deadlines, permission requests and cross-platform support remain open. Avoid logging responses containing application or window data.
