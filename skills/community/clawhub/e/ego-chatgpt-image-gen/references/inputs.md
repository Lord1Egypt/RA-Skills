# Inputs (chatgpt-image-gen)

Pass the user's raw idea. The script adds the domain skeleton. Do not pass an already expanded prompt as `--idea`.

| Flag | Required | Meaning |
|------|----------|---------|
| `--idea` | yes, except `check-login` and `cleanup` | The subject to keep verbatim. At most 240 characters. |
| `--domain` | no | One of the ids in `scripts/lib/domains.mjs`. Overrides keyword detection. |
| `--style` | no | Kept exactly. At most 80 characters. Replaces the domain default style. |
| `--palette` | no | Kept exactly. At most 80 characters. Replaces the domain default palette. |
| `--aspect` | no | `16:9` shape. Written into the prompt. The aspect menu is not clicked. |
| `--constraint` | no, repeat up to 4 | Extra sentence fragments appended to the constraint line. |
| `--out` | yes with `--yes` | Absolute path ending in `.png`, `.jpg`, `.jpeg`, `.webp`, or `.gif`. |
| `--yes` | no | Consent to send one prompt. Without it, generate exits `3`. |
| `--force` | no | Overwrite `--out` if it already exists. |
| `--timeout-ms` | no | Integer from 1000 to 600000. Default 180000. |
| `--json` | no | Print the summary object instead of the plain prompt or path. |
| `--keep` | check only | Leave the login page open. |
| `--task-name` | no | Ego task space. Default `chatgpt-image-gen`. |

Examples use `/tmp/...` or `/absolute/path/to/image.png`. Do not bake in a home directory.

`enrich` never needs `--out` or `--yes`. A diagram domain ignores `--yes` and does not open the browser.
