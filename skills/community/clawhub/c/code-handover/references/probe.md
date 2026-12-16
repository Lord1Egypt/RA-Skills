# Source inspection with the Python probe

`probe.py` reads local files without importing or running them. Paths are relative to `--root`. Put only the paths you need; `.` means everything. On Windows use `py -3` if `python` is missing.

```text
python "<skill-dir>/scripts/probe.py" --root "<repo>" survey
python "<skill-dir>/scripts/probe.py" --root "<repo>" code src/orders src/events/OrderEvents.java:40-120 "web/**/*.vue"
python "<skill-dir>/scripts/probe.py" --root "<repo>" search OrderCanceled src/orders src/events --also cancelOrder --name "*.ts"
python "<skill-dir>/scripts/probe.py" --root "<repo>" risks src/orders src/shared
python "<skill-dir>/scripts/probe.py" --root "<repo>" verify --at src/orders/cancel-order.ts 42 'OrderCanceled'
```

## Reading code

`code` is the way to read. It prints whole files, folders, globs or `path:start-end` ranges as numbered text without comments, imports, styles and bare brackets, so line numbers can be cited as they stand. Test files in a folder are left out and counted.

- One page is at most 26,000 characters, which fits one tool result when nothing else is printed with it. The first line says how many pages there are; `--page 2` continues. Ask for one component per call instead of printing files one by one, and request several pages or components in the same turn, each in its own call. `--tests` keeps test files.
- Read a file once, in full, before writing about it. Note the deciding line numbers as you go, so the draft does not send you back to it.
- `--comments` keeps comments and imports when the reason behind a line matters. `read <path> --start 35 --end 70` returns the exact lines.

## Finding what to read

- **`survey`** lists components without opening files. Compare `project_candidates` with `project_candidate_count`, read every sibling in `scope_children["."]`, and use `candidates.stack_sources` to find manifests and version files.
- **`feature-inventory <paths>`** lists pages, server routes, handlers and jobs. Java files are opened to read annotations (`--names-only` skips that): a row without `signal` is only a guess from the name, and `declaration: interface` or `data_class` cannot run by itself.
- **`search <word> <paths>`** finds text, ignoring case. At least one path is required. `--also` adds a word, `--ignore-comments` drops comments in Java, JS/TS, Vue and SQL. A match may be a comment or the same name elsewhere; read the call before connecting two places.
- **`reach <value> [paths]`** answers "if this value or setting changes, where does it take effect?". It sorts each line that names the value into `sets`, `defines`, `checks` (a comparison, filter or query by it) and `mentions`, grouped by module, with `--also` for another spelling such as `trendWindowHours`. `checked_in` lists the modules that decide on it; `never_checked` means nothing does. Read the `checks` rows, and the queries of a module that reads the same data without one, before writing what a change affects.
- **`risks <paths>`** lists leads of five kinds: `swallowed_exception` (errors that are only logged, ignored or turned into a default), `unread_setting` (configuration no selected code reads; select the code that reads it too), `destructive_endpoint`, `cache_lifetime`, `retired_marker`. `--kind` picks kinds and `--limit` sets rows per kind; `summary` has the full counts. Open the ones on your flow and write what the user sees.
- **`web-links` and `web-trace`** pair requests with handlers and queries. See [tracing web requests](web-tracing.md). **`unused-java`** finds private methods nobody calls. See [unused code](unused.md).

## Limits

- A build or package manifest marks a module, and conventional output folders, dependency caches, links and plain directories in the root `.gitignore` are skipped. So are environment files (`.env*`, `prod.env`, `api.env.local`) and key files; name the settings they hold from the code that reads them. `src/api/src/main/java/example/target/` is still source when `src/api/pom.xml` exists. Name an ignored folder to read it, `--no-gitignore` walks everything, `--exclude` drops a path.
- Files that are not UTF-8 are read as Korean CP949 when that yields Hangul (`coverage.encodings` names them); other encodings and files over 2 MB are skipped and reported. `coverage.stopped_at` means a limit cut the result: raise `--limit` or `--max-files`, or narrow the path, before saying something does not exist.
- **Recheck citations.** `verify` reports `matched`, `moved`, `ambiguous`, `not_found`, `missing_file` or `unreadable` for each `--at`. Use `--anchors <file>` with `[["path", 42, "text"]]` when the shell would rewrite quotes. `--strict` needs the complete line, captured when you first read it, and exits nonzero on any difference.
- Without Python, use file listing, search and numbered reads, and say so.
