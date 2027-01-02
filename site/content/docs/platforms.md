# Platforms

The Mac version does the most. Linux and Windows are experimental.

| | Mac | Linux | Windows |
|---|---|---|---|
| Processor | Apple silicon | ARM64 | x64 |
| Reads through | Accessibility API | AT-SPI 2 | UI Automation |
| Find and press controls | Yes | Yes | Yes |
| Fill in fields | Yes | Yes | Yes |
| Recorded sessions | Yes | Partly | Partly |
| C library | Yes | No | No |
| Support | Main platform | Experimental | Experimental |

Run `ferro-desktop help --json` on your own computer. It lists exactly what that version can do.

## Mac

Grant [Accessibility](install#give-it-permission-on-a-mac). Grant Screen Recording too if you want pictures.

## Linux

You need a logged-in desktop with a session bus and AT-SPI 2, plus GLib, GObject, libX11, libxcb, libXrandr, libXtst, libXext, libsqlite3, Cairo and zlib. The project tests GTK apps on Ubuntu 24.04 and Firefox ESR on Debian 13.

Bringing a window forward works on X11 with a window manager. It doesn't work on Wayland.

## Windows

Name apps by their program, such as `notepad.exe`:

```powershell
.\ferro-desktop.exe list-windows --app notepad.exe
.\ferro-desktop.exe find --app notepad.exe --window-id $windowId --role button --first
```

For an MCP client, use the full path of the `.exe` as the command, with `mcp` as its only argument.
