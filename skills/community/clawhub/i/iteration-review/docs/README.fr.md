<img src="../assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | Français | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

Une skill d'agent pour relire le code d'une itération et le refactorer étape par étape.

Par défaut, elle inspecte les modules modifiés pendant l'itération en cours, le code qui les appelle directement et leurs interfaces partagées (ou tout le dépôt sur demande). Avant de toucher au moindre fichier, elle vous remet un rapport priorisé avec emplacements et preuves concrètes ; une fois votre sélection faite, elle applique les changements étape par étape et n'annule que l'étape en cours si une vérification échoue.

## Flux de travail

1. **Phase 1 : Périmètre et revue en lecture seule** : Lit les règles et la documentation du projet, définit le périmètre de l'itération et ignore les builds, les caches et le code tiers. Sans modifier aucun fichier, elle examine six points : écarts avec les règles, commentaires ou docs ; problèmes de structure comme les gros fichiers multi-responsabilités ou les imports circulaires ; logique dupliquée et modules à extraire ; code mort et résidus ; risques de concurrence, d'intégrité des données et de sécurité ; et tests manquants sur les chemins critiques.
2. **Phase 2 : Rapport priorisé et validation** : Classe les constats en P0, P1 et P2 avec une numérotation globale, en précisant l'emplacement, la cause, la correction proposée et le risque, tout en plaçant les vérifications manuelles dans une section séparée sans numéros. Elle attend votre choix avant d'éditer le moindre fichier (ou termine directement s'il n'y a rien à corriger).
3. **Phase 3 : Refactoring par étapes et vérification** : Après validation, elle note l'état initial des vérifications et applique vos choix dans l'ordre (tests, puis correctifs P0, puis découpage et découplage, puis nettoyage et docs), en chargeant [`references/phase3-refactoring.md`](../references/phase3-refactoring.md) et [`references/stop-loss.md`](../references/stop-loss.md) à la demande. Si une étape casse un contrôle, elle annule uniquement cette étape. Une fois terminé, elle vérifie que chaque problème corrigé est résolu sans en introduire de semblables, puis relance le lint, les tests et le build.

Consultez [SKILL.md](../SKILL.md) pour les instructions complètes de l'agent.

## Démarrage rapide

Installez-la pour un projet, ou ajoutez `-g` pour une installation globale via [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) :

```sh
# Portée projet
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# Portée globale
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

Après installation, essayez l'un de ces prompts dans une nouvelle session :

> Relis les changements de cette itération pour repérer les écarts de règles, le couplage excessif ou le code dupliqué. Fais juste le rapport sans modifier de fichiers.

> Utilise iteration-review pour auditer tout le dépôt et lister les problèmes en P0/P1/P2.

Après avoir lu le rapport, indiquez-lui les numéros à corriger :

> Corrige 1-3 et 5.

### Installation manuelle

Copiez l'intégralité du dossier `iteration-review` (`SKILL.md`, `references/` et `LICENSE`) dans un répertoire de skills projet ou global pris en charge par votre client. Cette skill respecte la [spécification Agent Skills](https://agentskills.io/specification).

| Client | Répertoire de skills du projet |
| --- | --- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| GitHub Copilot dans VS Code | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | `skills/iteration-review/` dans l'espace de travail de l'agent |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

Pour les autres clients et les répertoires globaux, consultez la documentation de votre client : [Référence des répertoires clients](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [Emplacements des skills dans VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## Licence

[MIT](../LICENSE)
