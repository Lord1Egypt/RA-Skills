# Public repo checklist

Read before the first push of a repository and before making a private one public. Run it on the tree and on every
commit on every branch.

| Look for | Where it hides |
|---|---|
| Secrets (keys, tokens, passwords) | config samples, test fixtures, shell history pasted into docs, old commits |
| Machine, host and domain names; internal IPs and ports | READMEs, scripts, CI files, screenshots |
| Absolute paths with a username | stack traces, logs, docs, build output |
| Personal names, accounts, email addresses | commit author and trailer lines, licence headers, issue templates |
| Quotes or message ids from private conversations | "Decisions and why" sections, code comments, tests |
| Metadata in pictures, PDFs and archives | screenshots, exported documents, build artifacts |
| Licence and notice files for bundled material | fonts, icons, vendored code |

## Habits that prevent leaks

- Write public decisions in neutral words: "the update check is off by default", not who asked for it or when.
- Use obviously fake example names (`example.com`, `alice`).
- Keep private notes, logs and scratch files in a folder outside the public tree, or ignored by version control.
- Check pictures at full size before committing them.
- Search the final tree for the exact strings you know are private (your hostname, username, domain).
