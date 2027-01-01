# Use it from C

On a Mac, the same engine comes as a library for your own program.

The plugin folder holds `runtime/libferro_desktop.dylib` and the header `include/agent_desktop.h`.

## The shape of a call

1. Check the version with `ad_init(AD_ABI_VERSION_MAJOR)`.
2. Create an adapter.
3. Ask for a list, such as `ad_list_displays`.
4. Read the records by index. They belong to the list.
5. Release the list, then the adapter.

When a call fails, read the error code and message on the same thread. Free a string from `ad_version` with `ad_free_string`.

## What it covers

The library has 70 of the 89 functions in the agent-desktop interface it follows. The [list of functions](https://github.com/Helms-AI/ferro-desktop/blob/main/docs/embedded-surfaces.md) says which.

The [example client](https://github.com/Helms-AI/ferro-desktop/blob/main/tests/fixtures/displays.c) is the quickest way to start.
