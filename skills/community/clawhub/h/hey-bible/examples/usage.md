# Example interactions

### "What does John 3:16 say?"

```bash
npx -y @hey-bible/cli@1.2.0 search John 3 --start-verse 16 --end-verse 16 --json
```

Parse `verse.content` (strip the HTML `<sup>` tags) and present the text with the
reference "John 3:16".

### "Read me Psalm 23 in the KJV"

```bash
npx -y @hey-bible/cli@1.2.0 bibles --json          # find the KJV's id
npx -y @hey-bible/cli@1.2.0 search Psalms 23 --bible-id kjv --json
```

### "Pull up my favorite verses tagged 'faith'"

```bash
npx -y @hey-bible/cli@1.2.0 favorites --tag faith --json
```

### "Read me God's covenant with Noah" (Genesis 8:20-9:17)

```bash
npx -y @hey-bible/cli@1.2.0 search Genesis 8 --start-verse 20 --end-chapter 9 --end-verse 17 --json
```

### "How many credits do I have left?"

```bash
npx -y @hey-bible/cli@1.2.0 credits --json
```

### "Show me the verse image I generated last"

```bash
npx -y @hey-bible/cli@1.2.0 images --limit 1 --json   # get the most recent image's id
npx -y @hey-bible/cli@1.2.0 images --id <id> --json   # fetch its signed URL
```

### Tips

- Always pass `--json` for machine-readable output.
- Quote multi-word book names: `"1 Corinthians"`, `"Song of Solomon"`.
- Omit `--start-verse`/`--end-verse` to fetch a whole chapter.
- Add `--end-chapter` for a passage that crosses chapters (at most five).
