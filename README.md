# ferro-desktop

A desktop automation engine planned in [Ferro](https://github.com/Helms-AI/ferro). The goal is to let agents operate native apps and browse the web through the operating system's accessibility APIs, with verifiable results and explicit control over whose keyboard, pointer and windows may be affected.

**Early prototype for macOS on Apple Silicon.** The CLI and stdio MCP server share one version operation. Desktop actions and browsing remain planned. See the [implementation strategy](docs/strategy.md) and [parity inventory](docs/parity.md).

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

Tested with Ferro 0.2.0 from [compiler source 9cdc28e](https://github.com/Helms-AI/ferro/tree/9cdc28ef1f5b1cbe0d292daa509bef8234837228/ferro) and Python 3.15 for the external protocol tests. Use an Apple Silicon Mac. The version response currently identifies this target statically.

```sh
mkdir -p .build
ferro check src
ferro build src -o .build/ferro-desktop
python3 -B -m unittest discover -s tests -v
.build/ferro-desktop version
```

For MCP clients, set the executable to the absolute path of the built binary and pass `["mcp"]` as its arguments. Send one JSON-RPC object per line on stdin. Only `desktop_version` is currently advertised. It returns the CLI envelope as structured content and JSON text. The server has initial legacy initialization and modern discovery support. Full protocol conformance, input limits and long-running resource use are still under test.
