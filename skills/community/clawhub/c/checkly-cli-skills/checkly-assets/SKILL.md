---
name: checkly-assets
description: List and download Checkly result assets with checkly assets. Use when investigating failed checks or test sessions and needing logs, traces, videos, screenshots, pcap captures, reports, or files from a result. Triggers on checkly assets, result assets, download screenshot, download trace, failure artifacts, result manifest.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly assets

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

List and download result assets captured for Checkly check results and test-session results.

## When to use

Use `checkly assets` after you have a result ID from `checkly checks get --result ...`, `checkly test-sessions get`, or Checkly UI failure details.

Assets are investigation artifacts. They can include sensitive request/response data, logs, traces, videos, screenshots, packet captures, reports, or arbitrary files produced by the check. Treat downloaded files as user/application data.

## List assets

```bash
# List all assets for a result
checkly assets list --result-id <result-id>

# For a scheduled check result, include the check ID when available
checkly assets list --check-id <check-id> --result-id <result-id>

# For a test-session result, include the test session ID when available
checkly assets list --test-session-id <test-session-id> --result-id <result-id>

# Machine-readable output for automation
checkly assets list --result-id <result-id> --output json
```

Useful filters:

```bash
checkly assets list --result-id <result-id> --type screenshot
checkly assets list --result-id <result-id> --type trace
checkly assets list --result-id <result-id> --type log
checkly assets list --result-id <result-id> --asset "*.png"
checkly assets list --result-id <result-id> --view tree
```

Asset types accepted by the CLI: `log`, `trace`, `video`, `screenshot`, `pcap`, `report`, `file`, and `all`.

CLI **10.8.0+** keeps literal pipes in `assets list --view tree --output md` because the tree is a fenced text block; CRLF, LF and lone CR in tree lines become spaces. Shared Markdown table cells still escape pipes and now normalize all three line-break forms. This is display formatting, not a change to asset identity, download names or JSON. The GitHub test reporter has its own existing escaping contract. [Asset tree](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/formatters/assets.ts); [table escaping](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/formatters/render.ts).

## Download assets

```bash
# Download all assets for a result into a local directory
checkly assets download --result-id <result-id> --dir ./checkly-assets

# Download only screenshots or traces
checkly assets download --result-id <result-id> --type screenshot --dir ./checkly-assets
checkly assets download --result-id <result-id> --type trace --dir ./checkly-assets

# Select by exact asset name or glob
checkly assets download --result-id <result-id> --asset "*.har" --dir ./checkly-assets
```

Overwrite/skip behavior:

**Warning:** `--force` overwrites existing local files in the target directory.

```bash
checkly assets download --result-id <result-id> --dir ./checkly-assets --skip-existing
checkly assets download --result-id <result-id> --dir ./checkly-assets --force
```

Use `--output json` when a script needs the download result.

## Investigation workflow

1. Get the failed check and recent result IDs:
   ```bash
   checkly checks get <check-id> --output json
   ```
2. Drill into the failing result and include retry attempts when needed:
   ```bash
   checkly checks get <check-id> --result <result-id> --include-attempts --output json
   ```
3. List available artifacts:
   ```bash
   checkly assets list --check-id <check-id> --result-id <result-id> --output json
   ```
4. Download only the assets needed for diagnosis:
   ```bash
   checkly assets download --check-id <check-id> --result-id <result-id> --type trace --dir ./checkly-assets
   ```

## Safety notes

- Do not paste downloaded logs, screenshots, packet captures, or reports into public channels without reviewing for secrets and customer data.
- Prefer targeted downloads (`--type` or `--asset`) over downloading everything when handling sensitive systems.
- Keep downloaded artifacts out of commits unless the user explicitly asks and the files are sanitized.

## Related skills

- See `checkly-checks` for `checks get`, `checks list`, `checks stats`, and `checks delete`.
- See `checkly-test` for `test-sessions` result drilldown.
- See `checkly-deploy` for Monitoring as Code deployment workflows.