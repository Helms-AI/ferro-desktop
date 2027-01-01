# Fill in a field

Set a field's whole value at once, without pressing keys.

```sh
ferro-desktop --session demo set-value "$REF" "Example query"
ferro-desktop --session demo get "$REF" --property value
```

The first command writes the value and reads it back. The second lets you see it again for yourself.

- To empty a field, use `clear "$REF"`.
- In a web page, run `focus "$REF"` first.
- For long text, pass `--stdin` and pipe it in.

A field that holds the right text is not a saved form. Press Save, then check what the app says.

## Keep secrets out

Don't pass passwords or keys as arguments. Other programs on the computer can read a command's arguments. `set-value` refuses secure fields.
