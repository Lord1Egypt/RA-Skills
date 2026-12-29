# Changelog

## 1.5.3

- Fix: Kommentare/Quiz-Parameter waren durch HTML-Escaping in `<script>` kaputt.
- Security: Script-Injection über Markdown, Excalidraw-JSON und Dateinamen geschlossen.
- Security: CSP, Sandbox für skriptende HTML-Reports, Host-/Origin-Check, Token-Pflicht außerhalb von loopback (abschaltbar mit `REPORT_VIEWER_AUTH=off`).
- Validierung für `filename`, Excalidraw-JSON und Quiz-Ergebnisse.

## [1.5.2] — 2026-12-19

### Changed
- SKILL.md: Alle Funktionen dokumentiert (Quiz/Flashcard-Ergebnis-Speicherung, Reveal.js, vendored Libraries, Sicherheits-Notes)
- `allowed-tools` Frontmatter ergänzt (Bash, Read, Write, Edit, Grep, Glob)
- Lizenz auf MIT-0 umgestellt

## [1.5.1] — 2026-12-19

### Fixed
- XSS: `quiz_mode`/`quiz_id` Query-Parameter in `<script>`-Tags HTML-escaped (`_script_safe`)
- XSS: `avg_rating` in Flashcard-Ergebnis-Ausgabe HTML-escaped

### Changed
- SKILL.md: Reveal.js als unterstütztes Format deklariert (war fälschlich als "ausgeschlossen" markiert)
- `REPORT_VIEWER_HOST` Default `127.0.0.1` (loopback only); `REPORT_VIEWER_HOST=0.0.0.0` für LAN-Zugriff konfigurierbar

## [1.5.0] — 2026-12-19

### Fixed (Security)
- `serve_lib`: `send_from_directory` statt `send_file` — Path-Traversal-Schutz für statische Libs
- `source_path`: auf `REPORT_VIEWER_ROOT` beschränkt (Default: Skill-Verzeichnis) — verhindert willkürliche Datei-Lesezugriffe via `/api/publish`
- CORS auf `http://127.0.0.1:8765` / `http://localhost:8765` beschränkt (vorher: alle Origins)
- `REPORT_VIEWER_HOST` Default auf `127.0.0.1` geändert (vorher: `0.0.0.0`)
- `title` im Publish-Workflow HTML-escaped (`_html.escape`) — XSS-Schutz in veröffentlichten Reports
- `get_json(force=True)` → `get_json()` — keine erzwungenen JSON-Parses mehr

## [1.4.0] — 2026-12-19

### Changed
- SKILL.md description now fully covers all capabilities: quizzes, flashcards, Excalidraw viewer bundle (vendored, offline), local-only REST API on localhost:8765
- Added `allowed-tools` frontmatter declaring the runtime tool scope (Bash, Read, Write, Edit, Grep, Glob)
- Documented that the vendored Excalidraw bundle contains an optional user-triggered library-publish dialog that is **not** wired into the skill workflow and never invoked automatically
- Clarified `REPORT_VIEWER_HOST` default (`0.0.0.0`) is for container-internal HA Supervisor network reachability; set to `127.0.0.1` for loopback-only

## [1.3.0] — 2026-11-30

### Added
- `revealjs` format: slide presentations from Markdown (slides separated by `---`)
- Local libs: `static/lib/revealjs/` (reveal.js, highlight.js, notes.js)
- Format badges + filter options in dashboard

### Removed
- `markmap` format (replaced by Excalidraw for mindmaps)

## [1.0.0] — 2026-11-22

### Added
- Flask backend with REST API (`POST /api/publish`, `GET /api/comments`, `POST /api/comments/<id>/resolve`, `DELETE /api/reports/<filename>`)
- OpenClaw skill (`skill/SKILL.md`) with auto-start, pre-flight check, and REST workflow
- Mermaid, KaTeX, Excalidraw, and Chart.js support
- Comment loop: inline text marking + element selection (charts, images, KPI cards) on HTML dashboards
- Thread popover positioning near clicked element
- Report deletion with cascade comment cleanup
- `.gitignore` excludes runtime data (`reports/`, `.comments/`, `logs/`, `backups/`, `__pycache__/`)
- Apache-2.0 license

### Smoke Tests (all green)
- ✅ Pre-flight: backend already running → "already running"
- ✅ Publish md with Mermaid + KaTeX → URL returned
- ✅ Comment created → listed via API → overwrite in-place (same URL) → resolved
- ✅ Delete report → comments cascade-deleted