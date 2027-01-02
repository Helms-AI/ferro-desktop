# How it works

FerroDesktop uses the descriptions that apps already give to screen readers.

## Names instead of pixels

Each system has a way for apps to describe their windows to assistive tools. An app says: this is a button, its name is Multiply, it can be pressed. FerroDesktop reads that description and asks the app to press the button.

That has three results:

- **Your pointer stays where it is.** A press is a request to the app, not a mouse click.
- **The window can be covered.** Nothing needs to be visible on screen.
- **Moving the window breaks nothing.** There are no coordinates to go out of date.

## One reading, one set of references

A [snapshot](snapshot) or a [search](find) gives each control a reference, such as `@s18h8sy0u9n0dp:e7`. It is tied to that reading, that window and that run of the app. When the window changes, the reference stops working and you read again.

This makes an agent a little slower. It also stops it from pressing the wrong button because the page moved.

## The same tools in two places

The command line and the [MCP server](mcp) run the same operations. Give both the same `--session` and one can use what the other found.

## What it will not do by itself

- Move your pointer or press physical keys. That needs [`--headed`](pointer).
- Ask for a system permission.
- Repeat a press when it can't tell whether the first one worked.
