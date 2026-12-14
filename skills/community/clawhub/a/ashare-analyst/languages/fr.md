# Assistant de recherche sur les actions A chinoises

[简体中文](zh.md) · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Español](es.md) · [Français](fr.md) · [Deutsch](de.md) · [Português](pt.md) · [Русский](ru.md) · [العربية](ar.md)

Analysez les actions A de Chine continentale avec EchoPai. Posez vos questions en français ou précisez une autre langue de réponse.

## Installation

Exécutez la commande dans votre projet. Les cours en temps réel nécessitent une autorisation distincte. Le lexique fonctionne hors connexion.

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

[EchoPai MCP](https://www.huishengpai.com/agent.html) · [EchoPai Agent](https://app.echopai.com/agent) · `https://mcp.huishengpai.com/mcp`

## Six requêtes à essayer

### Avant l’ouverture

`$ashare-analyst Quelles annonces depuis la dernière clôture ont changé les attentes ? Cite les sources et indique l’heure de Pékin.`

### Sélection par IA

`$ashare-analyst Relance le filtre de base des replis en tendance du 11 décembre 2026. Distingue les titres retenus, exclus et non évaluables.`

### Suivi en séance

`$ashare-analyst Compare les montants échangés de ma liste à ceux du secteur. Indique l’heure des cours et la phase de séance.`

### Chefs de file

`$ashare-analyst Qui a entraîné le secteur, le titre ayant la plus longue série de clôtures au plafond ou le premier en valeur échangée ? Présente les objections.`

### Sentiment du marché

`$ashare-analyst Le sentiment se dégrade-t-il ? Examine les performances des titres au plafond hier, leur nombre et la participation à la hausse.`

### Bilan de séance

`$ashare-analyst À partir de l’échantillon fourni, recalcule la proportion de titres ayant clôturé au plafond une deuxième fois de suite. Explique le dénominateur.`

## Lexique

| 中文 | Français |
|---|---|
| 涨停 | Plafond quotidien de hausse |
| 连板 | Clôtures consécutives au plafond |
| 一进二 | Passage de la première à la deuxième clôture au plafond |
| 炸板 | Décrochage du plafond |
| 龙头 | Chef de file du secteur |
| 市场广度 | Répartition des hausses et des baisses |

## Exemple historique

Le 11 décembre 2026, 11 des 48 titres ayant entamé leur série la veille ont de nouveau clôturé au plafond (22,92 %). Les 42 nouvelles séries du jour forment un autre groupe.

## Sources et limites

Les données sont actualisées sur demande. Aucun ordre ni alerte en continu. Cette proportion ne mesure pas le taux de réussite des transactions. La traduction des sources chinoises peut conserver les identifiants.

[11 / 48](../references/checks.json) · [149 · 中文](../references/comparison-evidence.md) · [README 中文](../README.md) · [English](../README.en.md)
