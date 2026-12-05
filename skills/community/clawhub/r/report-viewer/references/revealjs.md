# Reveal.js im Report-Viewer

## Format

`format: "revealjs"` — Slides aus Markdown, getrennt durch `---`.

## Beispiel

```markdown
# Titel
Erste Folie

---

# Slide 2
- Punkt 1
- Punkt 2

---

# Slide 3
Letzte Folie
```

## Plugins (alle aktiv)

| Plugin | Shortcuts | Nutzen |
|---|---|---|
| **highlight** | — | Code-Highlighting (Monokai) |
| **zoom** | `Ctrl+Scroll` | In Slide zoomen |
| **search** | `Ctrl+F` | Durch alle Slides suchen |

## Reveal.js-Shortcuts

| Taste | Aktion |
|---|---|
| `→` / `Space` | Nächste Slide |
| `←` | Vorherige Slide |
| `Home` / `End` | Erste / Letzte Slide |
| `F` | Vollbild |
| `Esc` / `O` | Overview (alle Slides) |
| `B` | Blackout |
| `?` | Hilfe (alle Shortcuts) |
| `S` | Speaker Notes (nicht verfügbar) |
| `Ctrl+F` | Suche |
| `Ctrl+Scroll` | Zoom |

## Markdown-Features in Slides

- **Headings:** `#`–`######`
- **Listen:** `-`, `1.`
- **Code:** ```` ``` ````
- **Tabs:** `:::` (Reveal.js vertical slides)
  ```markdown
  # Slide
  :::
  ## Vertikale Slide 1
  :::
  ## Vertikale Slide 2
  ```
- **Fragments** (nacheinander anzeigen):
  ```markdown
  - . Punkt 1
  - . Punkt 2
  - . Punkt 3
  ```
  (Das `.` am Anfang macht es zu einem Fragment)

## Frontmatter (optional)

```markdown
---
revealjs:
  transition: fade
  background: "#1e1e28"
---
# Slide 1
...
```

## Publish

```bash
curl -s -X POST http://localhost:8765/api/publish \
  -H "Content-Type: application/json" \
  -d '{"title":"Präsentation","format":"revealjs","content":"# Slide 1\n---\n# Slide 2"}'
```

## Dateien

- `static/lib/revealjs/reveal.min.js` — Core
- `static/lib/revealjs/reveal.css` — Styles
- `static/lib/revealjs/highlight.js` — Code-Highlighting
- `static/lib/revealjs/highlight.css` — Monokai Theme
- `static/lib/revealjs/plugin/zoom.js` — Zoom-Plugin
- `static/lib/revealjs/plugin/search.js` — Search-Plugin
