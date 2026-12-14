# KI-Assistent für chinesische A-Aktien

[简体中文](zh.md) · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Español](es.md) · [Français](fr.md) · [Deutsch](de.md) · [Português](pt.md) · [Русский](ru.md) · [العربية](ar.md)

Analysieren Sie chinesische Festlandaktien der Klasse A mit EchoPai. Fragen auf Deutsch werden auf Deutsch beantwortet, sofern Sie keine andere Sprache wählen.

## Installation

Führen Sie den Befehl im Projektordner aus. Echtzeitkurse erfordern eine separate Freigabe. Das Glossar ist offline verfügbar.

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

[EchoPai MCP](https://www.huishengpai.com/agent.html) · [EchoPai Agent](https://app.echopai.com/agent) · `https://mcp.huishengpai.com/mcp`

## Sechs Beispielanfragen

### Vor Handelsbeginn

`$ashare-analyst Welche Meldungen seit dem letzten Handelsschluss haben die Erwartungen verändert? Nenne Originalquellen und Pekinger Zeit.`

### KI-Aktienauswahl

`$ashare-analyst Wiederhole den Basisfilter für Rücksetzer im Aufwärtstrend am 11. Dezember 2026. Trenne Treffer, Ausschlüsse und fehlende Daten.`

### Intraday-Überblick

`$ashare-analyst Vergleiche die Handelsumsätze meiner Beobachtungsliste mit dem Sektor. Gib Kurszeit und Handelsphase an.`

### Führende Aktien

`$ashare-analyst Welche Aktie führte den Sektor an, die mit der längsten Serie am oberen Kurslimit oder die umsatzstärkste? Nenne Gegenargumente.`

### Marktstimmung

`$ashare-analyst Schwächt sich die Stimmung ab? Prüfe die Entwicklung der gestrigen Limitgruppe, ihre Größe und die Marktbreite.`

### Tagesrückblick

`$ashare-analyst Berechne mit den Beispieldaten den Anteil der Aktien, die zum zweiten Mal in Folge am oberen Kurslimit schlossen. Erkläre den Nenner.`

## Glossar

| 中文 | Deutsch |
|---|---|
| 涨停 | Oberes Tageslimit |
| 连板 | Aufeinanderfolgende Schlusskurse am oberen Limit |
| 一进二 | Vom ersten zum zweiten Limitschluss |
| 炸板 | Rückfall unter das obere Limit |
| 龙头 | Führende Aktie im Sektor |
| 市场广度 | Marktbreite |

## Historisches Beispiel

Am 11. Dezember 2026 schlossen 11 der 48 Aktien, die ihre Serie am Vortag begonnen hatten, erneut am oberen Limit (22,92 %). Die 42 neuen Serien desselben Tages gehören zu einer anderen Gruppe.

## Quellen und Grenzen

Daten werden auf Anfrage abgerufen. Es gibt keinen automatischen Handel oder Dauerüberwachung. Die Quote ist keine Handelsgewinnrate. Chinesische Belege können mit ihren Quellenkennungen übersetzt werden.

[11 / 48](../references/checks.json) · [149 · 中文](../references/comparison-evidence.md) · [README 中文](../README.md) · [English](../README.en.md)
