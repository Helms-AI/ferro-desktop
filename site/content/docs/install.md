# Install

Add FerroDesktop to your coding agent, or download the command by itself.

## Claude Code

```sh
claude plugin marketplace add Helms-AI/ferro-marketplace && claude plugin install ferro-desktop@ferro
```

Start a new session afterwards. The plugin brings the program, its MCP server and a skill that teaches the agent to use it.

## Codex

```sh
codex plugin marketplace add Helms-AI/ferro-marketplace && codex plugin add ferro-desktop@ferro
```

The plugin also carries manifests for Cursor and Antigravity. In those, add the marketplace `Helms-AI/ferro-marketplace` and choose `ferro-desktop`.

## The command on a Mac

You need a Mac with Apple silicon.

```sh
curl -fsSLo ferro-desktop https://raw.githubusercontent.com/Helms-AI/ferro-marketplace/main/plugins/ferro-desktop/runtime/ferro-desktop-macos-arm64 && chmod +x ferro-desktop && ./ferro-desktop --version
```

It answers with its version:

```json
{"version":"2.6","ok":true,"command":"version","data":{"os":"macos","target":"aarch64","version":"0.220.0"}}
```

The first `version` is the version of the reply format. The one inside `data` is the program's.

Move the file to a folder on your `PATH` to run it as `ferro-desktop`. The rest of this documentation assumes you did.

## The command on Linux

Linux support is experimental and covers ARM64.

```sh
curl -fsSLo ferro-desktop https://raw.githubusercontent.com/Helms-AI/ferro-marketplace/main/plugins/ferro-desktop/runtime/ferro-desktop-linux-aarch64 && chmod +x ferro-desktop && ./ferro-desktop --version
```

[Platforms](platforms#linux) lists the system libraries it needs.

## The command on Windows

Windows support is experimental and covers x64. In PowerShell:

```powershell
iwr https://raw.githubusercontent.com/Helms-AI/ferro-marketplace/main/plugins/ferro-desktop/runtime/ferro-desktop-windows-x86_64.exe -OutFile ferro-desktop.exe; .\ferro-desktop.exe --version
```

## Give it permission on a Mac

macOS protects other apps' windows. Check what you have granted:

```sh
ferro-desktop permissions
```

```json
{"version":"2.6","ok":true,"command":"permissions","data":{"accessibility":{"state":"granted"},"screen_recording":{"state":"granted"},"automation":{"state":"unknown"}}}
```

- **Accessibility** is needed to read and work controls.
- **Screen Recording** is needed only for [screenshots](screenshots).

Grant them in System Settings, under Privacy & Security. Grant them to the app that runs the command, such as your terminal. The check never opens a prompt.
