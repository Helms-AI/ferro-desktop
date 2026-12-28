# ferro-desktop

A desktop automation engine planned in [Ferro](https://github.com/Helms-AI/ferro). The goal is to let agents operate native apps and browse the web through the operating system's accessibility APIs, with verifiable results and explicit control over whose keyboard, pointer and windows may be affected.

**Design stage.** This repository contains the [implementation strategy](docs/strategy.md), [initial parity inventory](docs/parity.md) and pinned references. There is no executable yet.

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
