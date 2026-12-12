<img src="../assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | Deutsch | [Português](README.pt.md) | [Русский](README.ru.md)

Ein Agent Skill, der Änderungen nach einer Iteration prüft und Schritt für Schritt refactort.

Standardmäßig prüft er die in dieser Iteration geänderten Module samt ihren direkten Aufrufern und gemeinsamen Schnittstellen (auf Wunsch auch das gesamte Repository). Bevor eine Datei angefasst wird, erhältst du einen priorisierten Bericht mit konkreten Stellen und Belegen; nach deiner Auswahl setzt er die Änderungen Schritt für Schritt um und macht bei neuen Fehlern nur den aktuellen Schritt rückgängig.

## Ablauf

1. **Phase 1: Umfang & schreibgeschützte Prüfung**: Liest Projektregeln und Doku, grenzt die Iteration ein und schließt Build-Ausgaben, Caches und Drittanbietercode aus. Ohne Dateien zu ändern prüft er sechs Bereiche: Abweichungen von Regeln, Kommentaren oder Doku; Strukturprobleme wie überladene Dateien oder zyklische Imports; doppelte Logik und sinnvolle Aufteilungen; toter Code und Altlasten; Nebenläufigkeits-, Datenkonsistenz- und Sicherheitsrisiken; sowie fehlende Tests auf kritischen Pfaden.
2. **Phase 2: Priorisierter Bericht & Freigabe**: Gruppiert Befunde unter P0, P1 und P2 mit durchgehender Nummerierung samt Fundstelle, Ursache, Vorschlag und Risiko; Punkte für manuelle Prüfung stehen getrennt ohne Nummern. Erst wenn du die Nummern freigibst, werden Dateien geändert (gibt es nichts zu beheben, endet der Lauf direkt mit einer Zusammenfassung).
3. **Phase 3: Schrittweises Refactoring & Nachprüfung**: Merkt sich nach deiner Freigabe den Stand der Prüfungen vor dem Editieren und arbeitet deine Auswahl geordnet ab (Tests, dann P0-Fixes, dann Aufteilen und Entkoppeln, dann Aufräumen und Doku; lädt [`references/phase3-refactoring.md`](../references/phase3-refactoring.md) und [`references/stop-loss.md`](../references/stop-loss.md) bei Bedarf). Tritt ein neuer Fehler auf, wird nur dieser Schritt zurückgerollt. Zum Schluss prüft er, ob jedes behobene Problem ohne neue gleichartige Fehler gelöst ist, und lässt Lint, Tests und Build erneut laufen.

Die vollständigen Agent-Anweisungen findest du in [SKILL.md](../SKILL.md).

## Schnellstart

Installiere den Skill projektbezogen oder mit `-g` global über die [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill):

```sh
# Projektbezogen
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# Global
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

Probiere nach der Installation in einer neuen Sitzung einen dieser Prompts aus:

> Schau dir die Änderungen dieser Iteration auf Regelverstöße, starke Kopplung und doppelten Code an. Gib erst nur den Bericht aus und ändere noch keine Dateien.

> Nutze iteration-review für ein Review des gesamten Repos und liste die Befunde nach P0/P1/P2 auf.

Nach dem Bericht nennst du einfach die Nummern, die behoben werden sollen:

> Behebe 1-3 und 5.

### Manuelle Installation

Kopiere den gesamten Ordner `iteration-review` (`SKILL.md`, `references/` und `LICENSE`) in ein von deinem Client unterstütztes Projekt- oder globales Skill-Verzeichnis. Der Skill folgt der [Agent-Skills-Spezifikation](https://agentskills.io/specification).

| Client | Projekt-Skill-Verzeichnis |
| --- | --- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| GitHub Copilot in VS Code | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | `skills/iteration-review/` im Agent-Workspace |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

Für weitere Clients und globale Verzeichnisse siehe die jeweilige Dokumentation: [Client-Verzeichnisreferenz](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS-Code-Skill-Pfade](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## Lizenz

[MIT](../LICENSE)
