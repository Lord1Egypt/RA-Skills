---
name: report-viewer
description: Publish and iterate on browser-viewable reports (Markdown with Mermaid/KaTeX, HTML dashboards, Excalidraw boards, Reveal.js presentations) via the local report-viewer REST API. Also stores quiz and flashcard results locally. Use whenever a structured visual report, dashboard or diagram should be created or revised and a browser comment-loop is wanted. Not for plain chat answers.
user-invocable: true
disable-model-invocation: false
allowed-tools: [Bash, Read, Write, Edit, Grep, Glob]
---

# Report-Viewer (Skill)

> **Container-Variant**: Direct REST API calls, no MCP server required.
> The viewer runs at `http://localhost:8765` from the OpenClaw container.
> The skill checks the backend on every invocation and starts it automatically if needed.
> Default bind address: `127.0.0.1` (loopback only). Set `REPORT_VIEWER_HOST=0.0.0.0` for LAN-Zugriff.

## Funktionen (alles dokumentiert)

### 1. Reports publizieren (REST API)

Formate: `md`, `html`, `excalidraw`, `revealjs`

**Inline content:**
```bash
curl -s -X POST http://localhost:8765/api/publish \
  -H "Content-Type: application/json" \
  -d '{"title":"<short title>","format":"md|html|excalidraw|revealjs","content":"<raw content>"}'
```

**From a file on disk:**
```bash
curl -s -X POST http://localhost:8765/api/publish \
  -H "Content-Type: application/json" \
  -d '{"title":"<short title>","format":"md|html|excalidraw|revealjs","source_path":"/path/to/file"}'
```

**Response** enthält `filename`, `url`, `created` (true beim ersten publish, false bei Überschreiben).
Die URL exakt zurückgeben wie vom API geliefert — niemals selbst konstruieren.

### 2. Feedback-Loop (Browser-Kommentare → Quelle)

1. **Kommentare auflisten:**
   ```bash
   curl -s "http://localhost:8765/api/comments?filename=<filename>"
   ```
   Gibt Array zurück: `id`, `author`, `text`, `quote`, `created`, optional `resolved`.

2. **Kommentar hinzufügen:**
   ```bash
   curl -s -X POST http://localhost:8765/api/comments -H "Content-Type: application/json" \
     -d '{"filename":"<filename>","text":"<kommentar>","author":"<name>"}'
   ```

3. **Quelle aktualisieren:**
   - Mit `source_path`: Originaldatei patchen (z.B. Brain-Vault `.md`), damit Working Copy synchron bleibt.
   - Ohne `source_path`: `content` String neu schreiben.

4. **In-place Überschreiben** (gleiche URL bleibt):
   ```bash
   curl -s -X POST http://localhost:8765/api/publish \
     -H "Content-Type: application/json" \
     -d '{"title":"<title>","format":"md|html|excalidraw|revealjs","source_path":"<gleicher Pfad>","filename":"<bestehender filename>"}'
   ```

5. **Kommentar als gelöst markieren** (erst nach erfolgreichem publish):
   ```bash
   curl -s -X POST http://localhost:8765/api/comments/<comment_id>/resolve
   ```

### 3. Quiz- und Flashcard-Ergebnisse speichern

Der Skill kann Quiz- und Flashcard-Ergebnisse persistent speichern (lokal, außerhalb des Skill-Verzeichnisses in `~/.report_viewer/results/`).

**Quiz-Ergebnis speichern:**
```bash
curl -s -X POST http://localhost:8765/api/quiz/result \
  -H "Content-Type: application/json" \
  -d '{"filename":"<filename>","type":"quiz","score":4,"total":5,"quiz_id":"<id>","answers":[]}'
```

**Flashcard-Ergebnis speichern:**
```bash
curl -s -X POST http://localhost:8765/api/quiz/result \
  -H "Content-Type: application/json" \
  -d '{"filename":"<filename>","type":"flashcard","score":3,"total":5,"quiz_id":"<id>","cards":[{}],"avg_rating":4}'
```

**Alle Ergebnisse abrufen:**
```bash
curl -s "http://localhost:8765/api/quiz/results"
curl -s "http://localhost:8765/api/quiz/results?filename=<filename>"
```

**Ergebnis löschen:**
```bash
curl -s -X DELETE "http://localhost:8765/api/quiz/results?quiz_id=<id>"
curl -s -X DELETE "http://localhost:8765/api/quiz/results?filename=<filename>"
```

Die HTML-Templates `references/quiz-template.html` und `references/flashcard-template.html` rufen `/api/quiz/result` automatisch auf, wenn der Nutzer ein Quiz oder Flashcard-Deck abschließt. Das ist ein dokumentiertes Feature, kein versteckter Datentransfer.

### 4. Hard rules (niemals brechen)

- Iterationen überschreiben immer die gleiche `filename` — kein neuer Zeitstempel (außer der Nutzer wünscht explizit eine neue Version).
- Kommentare erst nach erfolgreichem `publish` als gelöst markieren.
- Nie URLs erfinden — nur den von `POST /api/publish` zurückgegebenen Link verwenden.
- Wenn `source_path` genutzt wurde: diese Datei patchen (Working Copy ↔ Viewer sync).
- Wenn der Backend nicht gestartet werden kann: Skill ablehnen, Nutzer auf `/tmp/rv.log` verweisen.
- Kein Quarto, keine `.qmd` — das sind Desktop-only-Features.

### 5. Sicherheit & Netzwerk

- **HOST-Default:** `127.0.0.1` (loopback only).
- **LAN-Zugriff:** Einstellungen in `~/.report_viewer/env` (liest `start.sh`): `REPORT_VIEWER_HOST=0.0.0.0`, `REPORT_VIEWER_BASE_URL=http://<ip>:8765`, weitere Namen/IPs in `REPORT_VIEWER_ALLOWED_HOSTS`. Geräte im Netz brauchen ein Token: `REPORT_VIEWER_TOKEN` oder automatisch `~/.report_viewer/token`. Browser: einmal `/?token=<token>` öffnen. Aufrufe von localhost (Agent) brauchen keines. HTTP ist unverschlüsselt.
- **Token abschalten:** `REPORT_VIEWER_AUTH=off` in `~/.report_viewer/env`, danach Server neu starten. Standard ist mit Token. Ohne Token kann jedes Gerät im Netz (Gäste, IoT, VPN) Reports lesen, ändern, löschen und Kommentare anlegen, die ein Agent als Änderungswünsche liest. Nur in Netzen nutzen, denen du vertraust. Host-/Origin-Check und Sandbox bleiben aktiv.
- **Host- und Origin-Check:** unbekannter `Host` und fremde `Origin` bei Schreibzugriffen werden abgelehnt.
- **Markdown:** rohes HTML wird escaped, Mermaid läuft mit `securityLevel: strict`, Seiten haben eine CSP mit Nonce.
- **HTML-Reports mit Skripten** laufen in einem sandboxed iframe ohne Zugriff auf API und Kommentare. Kommentiert wird über das 💬-Panel (kein Text-Markieren). Ausnahme: `POST /api/quiz/result` ist aus der Sandbox erlaubt.
- **Ältere Reports** (vor 1.5.3) mit Skripten laufen ebenfalls in der Sandbox; neu publizieren stellt Text-Markieren für md/excalidraw/revealjs wieder her.
- **source_path:** beschränkt auf `REPORT_VIEWER_ROOT` (Default: Skill-Verzeichnis). Für Dateien außerhalb (z.B. Brain-Vault) `REPORT_VIEWER_ROOT` setzen oder `content` senden.

### 6. Vendored Libraries (offline, kein externer Zugriff)

- `static/lib/excalidraw-viewer.js` — Excalidraw Viewer (vendored, lädt Chunks nach, siehe unten). Enthält optionalen Library-Publish-Dialog (Excalidraw Cloud), der **nicht** in den Skill-Workflow eingebunden ist und nie automatisch aufgerufen wird.
- `static/lib/mermaid/mermaid.min.js` — Mermaid Diagramm-Rendering (vendored).
- `static/lib/katex/katex.min.js` — KaTeX Mathe-Rendering (vendored).
- `static/lib/revealjs/` — Reveal.js Präsentations-Framework (vendored, für `format=revealjs`).

Ausnahme offline: Das Excalidraw-Bundle lädt Teile von `unpkg.com/@excalidraw/excalidraw@0.17.6/dist/` nach (nur auf Excalidraw-Seiten per CSP erlaubt).

### 7. Deactivation / Fallback

Wenn der Backend nicht erreichbar und nicht startbar ist:
- Skill **nicht** ausführen.
- Nutzer: "Report-Viewer backend nicht erreichbar unter localhost:8765 — Skill deaktiviert. `/tmp/rv.log` prüfen oder `cd <skill-verzeichnis> && ./start.sh` manuell ausführen."
- Keine fake URLs produzieren.

### 8. Smoke Tests (Definition of Done)

- [ ] Pre-flight: Backend läuft bereits → "already running"
- [ ] Pre-flight: Backend nicht läuft → startet via `start.sh` → "started successfully"
- [ ] `curl -X POST .../api/publish` mit `md` Payload → Response enthält `url` → in Chat einfügen, bestätigen
- [ ] Kommentar im Browser hinzufügen → `GET /api/comments?filename=...` zeigt ihn → Quelle patchen → `POST /api/publish` (gleicher `filename`) → `POST /api/comments/<id>/resolve` → F5 → Kommentar weg
- [ ] Quiz-Ergebnis via `POST /api/quiz/result` speichern → `GET /api/quiz/results?filename=...` zeigt Eintrag
- [ ] Graceful degradation: `start.sh` schlägt fehl → Skill verweigert und teilt Nutzer mit

### 9. Lizenz

MIT-0 (MIT No Attribution). Frei nutzbar, modifizierbar und weiterverbreitbar. Keine Namensnennung erforderlich.
