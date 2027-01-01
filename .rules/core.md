---
description: "Repository scope, host boundaries, and verification gates for Helms-AI/ferro-desktop."
mode: always
priority: 70
---

# Repo Scope: `Helms-AI/ferro-desktop` (Cross-Platform Desktop Automation Engine)

- **Owns:** Pure-Ferro desktop automation CLI and stdio MCP engine (`src/`), `plugger.lock`-bound OS accessibility and input providers (`providers/common/`, `providers/macos/`, `providers/linux/`, `providers/windows/`), embedded native libraries (`embedded/`), universal multi-harness plugin manifests and launchers (`plugin/`), and desktop/ABI verification suites (`tests/`, `ci/`).
- **Excludes:** Keep upstream references under `deps/` (`deps/agent-desktop`, `deps/cuda-drivers`) strictly read-only — never link, shell out to, or package them in production artifacts. Do not add Ferro compiler/stdlib internals (belongs in `Helms-AI/ferro`) or standalone media capture core (belongs in `Helms-AI/ferro-capture`); hand off upstream changes to dedicated repository sessions.
- **Verification:** Keep `VERSION` and all `plugin/` harness manifests synchronized; verify `ferro check --plugger plugger.lock src`, `node .rules/sync.mjs --check`, and the `desktop` workflow policy guard (`ferro-ci-desktop.yml`) before opening or merging PRs.
