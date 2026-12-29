# Choose a storage pattern

| Workload | Useful default | When to keep more |
| --- | --- | --- |
| Large caches | Check the tool’s own size report and eviction settings. Reuse valid entries and set a project budget when authorized. | Preserve offline inputs and active jobs. Ask before evicting entries. |
| Deep research and browsing | Keep a source list with URLs, access dates and short notes. Reuse verified downloads across questions. | Retain cited evidence, relevant versions and page references so conclusions can be checked. |
| Video editing | Reuse proxies, extracted frames and previews when source and edit settings match. Render only changed sections when supported. | Protect camera originals, project files, timelines and linked assets. Verify the final export and relink a test copy before retiring intermediates. |
| Audio and transcription | Share one approved working track and reuse timestamped transcripts. | Preserve original recordings, stems and edits needed for remixing or subtitle sync. |
| Documents and OCR | Process pages in batches and reuse extracted text by source revision and page number. | Keep original scans, annotations and page mappings until review is complete. |
| Data analysis | Filter early, select needed columns and share a versioned input snapshot across notebooks. | Preserve the query, input version and settings needed to reproduce results. |
| Parallel agents | Assign one producer per shared input. Pass a reference to the finished output instead of copying a workspace. | Never remove another worker’s files. Confirm all consumers have finished before retiring shared data. |
| Crawls | Index source, version and content hash. Revalidate cached responses and checkpoint successful records. | Keep raw responses when reproducibility, licensing or debugging requires them. Never share private responses across accounts. |
| Text and logs | Stream JSONL or CSV in bounded batches. Compress closed batches when a sample shows a benefit. Rotate logs using the existing tool. | Leave active logs alone. Preserve required audit history. |
| Searchable records | Use an existing database or SQLite for indexed lookups and resumable writes. Keep stable keys and update changed rows. | Avoid new infrastructure for a single small export. Preserve the source until row counts and a round trip agree. |
| Browser testing | Capture failures and meaningful visual changes. Reuse a single baseline per viewport. | Keep evidence for unresolved defects and required regression comparisons. |
| Builds | Reuse the package manager's cache and supported cleanup commands. | Preserve locked dependencies and active worktrees. Check filesystem compatibility before moving a build cache. |

## Decide when to review

Use the project's retention period. Where none exists, review scratch output after successful delivery and revisit interrupted work with its owner. Age is a prompt for review. It does not establish that work is abandoned.

Match the project and run using existing job records, source revision and output identity. Two jobs can have the same title. A moved folder, a missing drive or an unverified archive is a reason to stop.

Before replacing data, compare restored content against the original. For a backup, verify a usable independent restore. A shared block or hard link cannot serve as an independent backup. Never discard an original solely because compression succeeded.

## Report

State the scope, skipped categories, read errors, logical duplicate bytes, protected items and proposed next action. Use aggregate counts in public examples. Filesystem compression, snapshots and shared blocks can change the physical result. Measure free space on the same volume before and after an authorized change.

## License

MIT License

Copyright (c) 2026 Volodymyr Melnychuk (MelnixDev)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
