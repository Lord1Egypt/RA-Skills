<div align="center">

<img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/logo.png" width="300" alt="Human Writing : écriture à la plume et code de terminal sur fond blanc chaud">

# Advanced Human Writing & AI Humanizer

*Une écriture assistée par IA plus naturelle : révision multilingue, ancrage narratif des scènes, collaboration par sections et interface **Human Writing Studio**, avec des Skills autonomes, une CLI/MCP Python sans dépendance et des plugins natifs.*

[![Test](https://github.com/whh110112/human-writing-skills/actions/workflows/test.yml/badge.svg)](https://github.com/whh110112/human-writing-skills/actions/workflows/test.yml)
[![Test DSH Plugin](https://github.com/whh110112/human-writing-skills/actions/workflows/test-dsh.yml/badge.svg)](https://github.com/whh110112/human-writing-skills/actions/workflows/test-dsh.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](pyproject.toml)

[中文说明](README.zh-CN.md) · [English](README.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · **Français**

</div>

---

**Recherches :** humaniser un texte IA, enlever le ton IA, écriture naturelle, révision de roman, cohérence narrative, audit de chapitres, cohérence des personnages, dialogues naturels, éviter le style de traduction, rédaction journalistique, relecture académique.

Ce dépôt réunit 3 Agent Skills modulaires, une boîte à outils Python sans dépendance externe et le tableau de bord **Human Writing Studio** (**Glacial Ink & Frosted Mineral Glass**). Il ne prétend ni déterminer l'auteur d'un texte ni contourner des détecteurs : il aide à améliorer la précision, la continuité, l'ancrage de scène, la voix et la rigueur éditoriale.

## Human Writing Studio · Aperçu de l'interface Frosted Glass

Conçue avec le système visuel **Glacial Ink & Frosted Mineral Glass** (thèmes automatiques Light Frost et Dark Obsidian, sélecteur **8 langues (`FR / EN / 中文 / ES / PT / JA / KO / TR`)**, **8 cartes interactives par genre** mettant en avant la Fiction littéraire avec collage libre de vos textes et exemples natifs, fichier autonome conforme CSP sans aucune requête externe) :

<p align="center">
  <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/fr/studio-lint-anchors-light.png" width="920" alt="Human Writing Studio Light Frost Glass : analyse lint et carte d'ancrage par paragraphe">
</p>

<table>
  <tr>
    <td width="64%" align="center" valign="top">
      <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/fr/studio-board-dark.png" alt="DSH Web Dark Obsidian Glass : tableau de bord multi-sections"><br>
      <sub><b>DSH 0.3 Web Dark Obsidian</b> : avancement du graphe DAG, délais de bail et portes d'approbation</sub>
    </td>
    <td width="36%" align="center" valign="top">
      <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/fr/studio-antigravity-pane.png" alt="Antigravity MCP App : panneau latéral étroit en verre dépoli"><br>
      <sub><b>Antigravity MCP App</b> : barre latérale adaptative en verre dépoli et surlignage en ligne</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/fr/studio-ledger-ab.png" width="920" alt="Visionneuse du registre de continuité et évaluation en double aveugle A/B">
</p>

## Ancrage narratif et prévention des ouvertures « en montage »

Une suppression trop agressive des tics d'IA peut effacer les sujets grammaticaux, les possessifs et les repères temporels, transformant le début d'un chapitre en fiches juxtaposées. [opening-anchoring.md](skills/fiction-craft/references/opening-anchoring.md), le linter et l'outil MCP `check_narrative_anchors` vérifient désormais 4 règles déterministes :

- `ANCHOR001` (lieu sans possesseur ni sujet) : signale un paragraphe qui s'ouvre directement sur un lieu nu (`Le bureau se trouvait au…`) juste après un paragraphe centré sur un autre personnage.
- `ANCHOR002` (fiche signalétique en ouverture) : signale une ouverture qui empile 4+ attributs biographiques ou physiques tout en retardant la relation réelle du personnage avec le narrateur.
- `ANCHOR003` (saut temporel sans préambule) : signale un saut brutal vers un événement (`Le soir du banquet…`) sans situer quand il a lieu ni pourquoi les proches s'y trouvent.
- `FLOW001` (ouverture fragmentée) : alerte lorsque les premiers paragraphes cumulent plusieurs ruptures d'ancrage et perdent l'enchaînement causal.

## Choisir son mode d'installation : Skills vs Plugin vs CLI

> [!IMPORTANT]
> **Règles d'installation pour les Agents IA** :
> - Quand l'utilisateur demande d'**installer les Skills** : exécutez **uniquement** `npx skills add whh110112/human-writing-skills` (ou copiez `skills/{human-writing,fiction-craft,longform-studio}` dans le répertoire des skills). Ne clonez **pas** tout le dépôt comme une méta-skill, n'installez pas de paquets Python, ne lancez pas `dsh plugin add` et ne démarrez pas de serveur MCP. Aucun `SKILL.md` racine n'existe : `skills add` découvre strictement les 3 skills ciblées.
> - Quand l'utilisateur demande d'**installer un Plugin** : les plugins sont **100 % autonomes** et ne dépendent **pas** d'une installation séparée des Skills (Antigravity et DSH embarquent nativement les 3 skills/règles, et les clients MCP génériques appellent l'outil intégré `get_writing_guide`).

| Mode | Idéal pour | Dépendances | Contenu fourni |
| :--- | :--- | :--- | :--- |
| **A. Skills autonomes (recommandé)** | Écriture naturelle, suppression du ton IA, fiction | **Zéro (sans Python)** | 3 skills conformes sous `skills/` (`human-writing`, `fiction-craft`, `longform-studio`) avec `references/` progressives |
| **B. Plugin natif / MCP** | Lint déterministe, fidélité, files longues et **Studio UI** | Python 3.10+ (sans dep tierce) | Règles complètes (`ctx.skills` ou `get_writing_guide` en secours) + MCP `--profile agent` + interface hôte |
| **C. CLI Python** | CI / pre-commit / traitements par lots | Python 3.10+ | Commandes `human-writing-skills` et serveur `human-writing-mcp` |

### Matrice des hôtes de plugins et d'interfaces UI

| Client hôte | Point d'installation | Autonome sans Skills ? | Prise en charge UI à l'exécution |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python scripts/install_antigravity_plugin.py` ([guide](plugins/antigravity/README.md)) | **Oui** (`skills/`, `rules/` et MCP inclus) | **Panneau latéral natif intégré** : affiche **Human Writing Studio** via MCP App (`ui://human-writing/studio.html`) |
| **DeepSeek Harness (DSH 0.3+)** | `dsh plugin --profile web add ...` ([guide](plugins/deepseek-harness/README.md)) | **Oui** (`ctx.skills` + `get_writing_guide` pour DSH 0.2.x) | **Route Web DSH** : sert le tableau de bord sur `/plugins/human-writing` via `ctx.webServer` (CLI/Desktop accepte `--http --open`) |
| **OpenCode** | [`plugins/opencode/opencode.json`](plugins/opencode/README.md) | **Oui** (`get_writing_guide` + `--profile agent`) | **Pas d'iframe dans le TUI** : appelle les outils MCP en direct ; lancez `--http --open` pour ouvrir Studio dans le navigateur |
| **Claude Code** | [`plugins/claude-code`](plugins/claude-code/README.md) | **Oui** (skills du plugin + `get_writing_guide`) | **Pas d'iframe en CLI** : lancez `--http --open` pour ouvrir `http://127.0.0.1:8765/studio` dans le navigateur |

### A. Installer uniquement les Skills (zéro dépendance)

```powershell
npx skills add whh110112/human-writing-skills
```

Découvre strictement les 3 skills (`human-writing`, `fiction-craft`, `longform-studio`). Vous pouvez aussi copier ces 3 dossiers dans `~/.gemini/config/skills/` (Antigravity), `.agents/skills/` ou `.claude/skills/`.

### B. Installer en tant que Plugin natif (autonome)

- **Plugin Antigravity (`Human Writing Studio` MCP App)** :
  ```powershell
  python scripts/install_antigravity_plugin.py
  ```
- **Plugin DeepSeek Harness (DSH `0.4.0-rc.1` / Cordis `4.3.0`)** :
  ```powershell
  dsh plugin --profile web add https://github.com/whh110112/human-writing-skills/releases/download/dsh-v0.6.2/dsh-advanced-human-writing.tgz
  ```
  Remplacez `web` par `desktop` pour le profil bureau.
- **OpenCode / Claude Code / MCP générique** :
  Utilisez [`plugins/opencode`](plugins/opencode/README.md) ou [`plugins/claude-code`](plugins/claude-code/README.md), ou démarrez le serveur MCP et l'interface **Frosted Glass Studio** dans votre navigateur en une commande :
  ```powershell
  uvx --from human-writing-skills human-writing-mcp --http --open --root .
  ```

### C. Installer la CLI Python

```powershell
uv tool install human-writing-skills   # ou pip install -e .
```

## Ce que le projet couvre

- Romans et fiction sérielle : personnages, relations, ancrage d'ouverture (`ANCHOR001`–`ANCHOR003`, `FLOW001`), positions, objets, tenue, chronologie, dette d'interaction et voix de dialogue.
- Actualités, rapports, documents administratifs et textes scientifiques : attribution, terminologie, chiffres, citations, sources et portée des conclusions.
- Écriture multilingue : français, espagnol, portugais, anglais, chinois, japonais, arabe, latin et autres langues prises en charge par le modèle.
- Traduction et localisation : repère les calques, l'ordre syntaxique importé, les faux amis et la voix de traduction uniforme sans supprimer les références culturelles.
- Textes longs : découpe les romans, séries d'articles et rapports en blocs auditables puis réconcilie style, voix et faits entre sections.

Pour un roman d'au moins trois chapitres, `chunk-audit --book-level` ajoute une seule lecture de l'architecture d'ensemble après les blocs : choix, conséquences, évolution du conflit et déplacements temporels. Cette option ne s'active ni pour les rapports ni pour un chapitre isolé.

`verify` contrôle littéralement chiffres et citations ; `verify-fidelity --source original.md --candidate revision.md` localise les affirmations modifiées et demande une vérification du sens. La détection automatique des documents sérieux utilise plusieurs indices selon la langue ; précisez `--document-type` si le texte est trop court. Les exemples fournis ne constituent pas une validation indépendante par des locuteurs natifs.

## Démarrage rapide CLI

```powershell
python -m humanwriting.cli humanize `
  --draft brouillon.md `
  --style fiction `
  --mode deep `
  --task "Révise le rythme sans lisser la voix établie des personnages."

python -m humanwriting.cli audit `
  --draft chapitre.md `
  --context bible-du-roman.md `
  --profile voice
```

Usez de `--reference extrait-approuve.md` ou `--reference-style` seulement lorsqu'une référence explicite est fournie. Une référence apporte des traits de style, jamais des faits, des personnages ou des formulations à reproduire.

## Audit long et agents indépendants

Sur un long manuscrit, un modèle peut traiter certaines sections superficiellement. `chunk-audit` produit un paquet contrôlable : chaque bloc possède un corps unique, une courte entrée précédente en lecture seule et une ligne de base commune.

```powershell
python -m humanwriting.cli chunk-audit `
  --draft roman-complet.md `
  --style fiction `
  --outline bible-du-roman.md `
  --reference chapitres-approuves.md `
  --agent-mode deep `
  --output-dir audit-roman
```

Exécutez d'abord `00-baseline-prompt.md`. Les tâches ne dépendant que de `baseline` peuvent ensuite être distribuées en parallèle dans des conversations neuves ou des requêtes API séparées. Enregistrez chaque réponse à l'emplacement prévu sous `reports/`, décrit dans `agent-plan.json`.

```powershell
python -m humanwriting.cli verify-chunk-audit `
  --package-dir audit-roman
```

Chaque rapport doit contenir un **Coverage Receipt** indiquant le bloc, les unités relues, les constats et les parties non examinées. La réconciliation finale ne doit commencer que lorsque toutes les tâches requises sont complètes. Le mode `standard` fournit une revue complète par bloc ; `deep` ajoute une revue de prose paragraphe par paragraphe, une revue de dialogue lorsqu'il y en a, et une revue des preuves pour les documents sérieux avec sources explicites.

## Traduction naturelle et localisation

Activez `--translationese` uniquement pour une traduction ou une localisation explicitement demandée :

```powershell
python -m humanwriting.cli chunk-audit `
  --draft rapport-fr.md `
  --style news-report `
  --context plan-redactionnel.md `
  --source sources.md `
  --translationese `
  --agent-mode deep `
  --output-dir audit-rapport
```

Le module protège les noms, chiffres, citations, termes, attributions et degrés d'incertitude. Il n'invente ni accent, ni argot, ni mot étranger, ni stéréotype national.

## Chargement ciblé

Les modules ne sont pas tous chargés ensemble. Voix, registre, relations, `opening-anchoring`, continuité sérielle et espace physique nécessitent une preuve dans la demande ou le contexte. La protection des contenus factuels ne s'active automatiquement que pour les nouvelles, documents formels et textes académiques, juridiques ou techniques. Le mode profond est toujours explicite afin de maîtriser les tokens.

## Architecture du projet

```text
skills/                 3 Agent Skills conformes (human-writing, fiction-craft, longform-studio) et references/
humanwriting/           Paquet Python, CLI, serveur MCP, modèles prompts/ et studio_app.html
ui/studio/              Code source frontend de Human Writing Studio (Frosted Glass UI)
plugins/                Adaptateurs natifs pour Antigravity, DeepSeek Harness (DSH), OpenCode et Claude Code
assets/screenshots/     Captures vérifiées de Studio (zh racine + sous-dossiers en/, es/, fr/, pt/)
examples/               Registres de continuité et fiches d'exemple
tests/                  Tests unitaires avec la bibliothèque standard
```

## Documentation principale

- [README in English](README.md)
- [README 中文](README.zh-CN.md)
- [README en español](README.es.md)
- [README em português](README.pt-BR.md)
- [Guide de cohérence des textes longs](docs/long-form-consistency.md)
- [Guide du pipeline d'audit](docs/audit-pipeline.md)

## Licence

MIT. Voir [LICENSE](LICENSE.md).
