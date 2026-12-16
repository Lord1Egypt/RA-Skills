Target file: `article.md`

```md
# A reusable content workflow

![Cover](./images/cover.png)

<img src="./images/diagram.png" alt="workflow diagram">

![Architecture][arch]

[arch]: ./images/architecture.png "architecture"

![Existing](https://img.example.com/already-public.png)
```

Place three real PNG files at the referenced paths. No R2 settings are needed. To try diagnostics, leave one out, run the check and then restore the missing file.

```bash
bash ./run.sh article.md
```

For a reviewed local replacement test, create `replacements.json`:

```json
{
  "./images/cover.png": "https://img.example.com/md-assets/cover.png",
  "./images/diagram.png": "https://img.example.com/md-assets/diagram.png",
  "./images/architecture.png": "https://img.example.com/md-assets/architecture.png"
}
```

Preview the destinations offline. Inspect the source lines and destinations before approving a write.

```bash
bash ./run.sh article.md --url-map replacements.json
```

After explicit confirmation, apply the reviewed map.

```bash
bash ./run.sh article.md --apply --confirm-write --url-map replacements.json
```
