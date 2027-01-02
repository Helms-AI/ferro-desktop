# Clipboard

Read and write text, pictures and files on the clipboard.

```sh
ferro-desktop clipboard-set "Copied by an agent"
ferro-desktop clipboard-get
```

| Command | What it does |
|---|---|
| `clipboard-get --format image --out shot.png` | Saves a copied picture |
| `clipboard-get --format file-urls` | Lists copied files |
| `clipboard-set --image /path/shot.png` | Copies a picture |
| `clipboard-set --file-url /path/a.pdf` | Copies a file |
| `clipboard-clear` | Empties the clipboard |

Setting the clipboard replaces what the person copied last, and reading it can show something private. Ask first.

To put text in a field, use [`set-value`](text). It leaves the clipboard alone.
