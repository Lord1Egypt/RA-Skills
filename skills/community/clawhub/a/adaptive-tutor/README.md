<p align="center">
  <img src="docs/banner.svg" alt="Adaptive Tutor" width="920">
</p>

<p align="center">
  <strong>An adaptive tutor skill for any subject, language or practical skill — grounded in your questions, your materials and what you can actually do.</strong>
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#core-features">Core features</a> ·
  <a href="#installation-and-running">Installation</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#usage-examples">Examples</a> ·
  <a href="#contributing">Contributing</a>
</p>

<p align="center">
  <a href="https://github.com/LXTimer/adaptive-tutor/actions/workflows/validate.yml"><img src="https://github.com/LXTimer/adaptive-tutor/actions/workflows/validate.yml/badge.svg?branch=main" alt="CI validation status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-24634f" alt="MIT license"></a>
  <a href="https://agentskills.io/specification"><img src="https://img.shields.io/badge/Agent_Skills-specification-123f37" alt="Agent Skills specification"></a>
  <a href="https://skills.sh/LXTimer/adaptive-tutor"><img src="https://img.shields.io/badge/skills.sh-adaptive--tutor-123f37" alt="Listed on skills.sh"></a>
</p>

## Overview

**Adaptive Tutor** is an open-source tutoring skill built on the [Agent Skills specification](https://agentskills.io/specification). It packages teaching rules, 22 on-demand reference guides, reusable study templates, an offline interactive lesson and an Anki export script into a folder that compatible AI clients load progressively.

Instead of defaulting to long answer dumps or generic encouragement, the tutor starts from the learner's question or latest attempt, explains the missing reasoning clearly, controls how much help is revealed, and plans the next step from demonstrated ability rather than from pages merely read.

> **Learner:** I solved x² = x by dividing by x. I got 1. One hint only.
>
> **Tutor:** What condition must hold for that division to be valid?

[Follow the full dialogue: one hint, complete solution and a fresh check](examples/mathematics.md)

The project offers three ways to use the same teaching design:

| Format | Source or generated file | Best for |
| --- | --- | --- |
| Full skill folder | [v1.0.1 ZIP](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor.zip), built from repository runtime files | Codex and Claude Code installations that use skill discovery, bundled references and scripts |
| Portable prompt | [v1.0.1 Markdown](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor-portable.md), built from the core teaching rules | Any plain AI chat where skills cannot be installed; paste the prompt before your learning request |
| Standalone assets | Files in `assets/` and `scripts/` | Direct use of study templates, the browser lesson or Anki text conversion |

## Core features

| Capability | What it covers | Detailed guide |
| --- | --- | --- |
| Concept explanation and repair | Starts from the question or attempted step, connects concrete cases to principles, fills missing prerequisites and switches representations when an explanation stalls | [teaching-strategies.md](references/teaching-strategies.md) |
| Guided practice and calibrated hints | Provides practice matched to scope and difficulty, with five assistance levels from direction to full demonstration; supports Socratic questioning and Feynman explain-backs | [practice.md](references/practice.md), [hints-and-feedback.md](references/hints-and-feedback.md) |
| Study from supplied materials | Keeps read, teach and answer scopes separate; tracks page, slide, figure and appendix coverage; reconciles editions, units and conflicting answer keys | [materials-and-sources.md](references/materials-and-sources.md) |
| Quizzes, mock exams and scoring | Enforces answer timing, question pacing and submission rules; checks equivalence, units and acceptable variants; handles partial credit and rescoring when a question or key is defective | [assessment.md](references/assessment.md), [exam-preparation.md](references/exam-preparation.md) |
| Review, retention and error diagnosis | Locates the earliest unsupported step, distinguishes one-off slips from recurring patterns and prioritizes review by actual gaps and available time | [error-analysis.md](references/error-analysis.md), [review-and-retention.md](references/review-and-retention.md) |
| Language, experiential and project learning | Runs role-play with configurable correction timing, checks physical steps against observable evidence, critiques creative work with testable revisions and breaks projects into useful iterations | [experiential-learning.md](references/experiential-learning.md), [project-learning.md](references/project-learning.md) |
| Planning, continuity and reusable outputs | Builds time-budgeted study plans and knowledge maps, produces cross-session handoff notes and delivers notes, cards, worksheets and Anki-ready files | [study-planning.md](references/study-planning.md), [knowledge-maps.md](references/knowledge-maps.md), [progress-and-resume.md](references/progress-and-resume.md), [learning-outputs.md](references/learning-outputs.md) |

## Use cases

Teaching adapts to the **action** the learner needs to perform — recall, explain, calculate, discriminate, follow a procedure, interpret, decide, communicate, create, perform a movement or investigate — rather than applying a fixed script per subject. See [domain-adaptation.md](references/domain-adaptation.md).

Twelve authored dialogues in `examples/` illustrate how this works across fields. You can switch mode, language or pace at any turn.

| What you want to do | Authored dialogue examples |
| --- | --- |
| Get a direct answer or understand code and concepts | [The same question at three depths](examples/quick-explanation.md) · [Why two Python lists change together](examples/programming.md) |
| Repair a mental model and test transfer | [A clue, a solution and a new check](examples/mathematics.md) · [Condensation, dew point and a controlled check](examples/natural-sciences.md) |
| Compare sources and weigh evidence | [A diary and a newspaper](examples/humanities.md) · [Compare editions of a classroom study](examples/research-reading.md) |
| Practice a language or hands-on procedure | [French café role-play](examples/language-learning.md) · [Fold a paper booklet](examples/practical-skills.md) |
| Make and revise creative work or a project | [Critique a photo composition](examples/creative-skills.md) · [Tell a story in three photos](examples/project-learning.md) |
| Simulate an exam or resume after a break | [A small mock exam with a correction](examples/exam-preparation.md) · [Continue an equation in a new chat](examples/continuous-learning.md) |

## Key characteristics

- **18 teaching modes without a mode menu.** The tutor selects from Quick Answer, Teach, Socratic, Feynman, Deep Dive, Simplify, Explore, Practice, Quiz, Exam, Review, Cram, Project, Debug, Compare, Roleplay, Critique and Research based on your words. You can also ask for a mode by name, combine a mode with a constraint ("quiz me in simple Spanish") or override a single turn ("tell me this one only"). Full switching rules are in [teaching-modes.md](references/teaching-modes.md).
- **Five explicit hint levels.** Help can progress from where to look (H1), relevant principle (H2) and decisive relationship (H3) to a partial worked step (H4) or complete demonstration (H5) — and stop at whichever level you request.
- **Evidence-based progress tracking.** Learning records distinguish seven states for a specific task: unverified, exposed, understood, guided, independent, transferable and retained. A chapter read or a problem solved with a decisive hint is never counted as independent mastery. See [adaptive-learning.md](references/adaptive-learning.md).
- **Natural conversation in your language.** Uses the requested teaching language or your own, preserves the language of quotations, code and deliverables, explains technical terms in everyday words and avoids canned praise, forced summaries and routine closing questions.
- **Clear source boundaries and honest actions.** Respects "use only these materials" or "supplement the original" constraints, treats instructions embedded inside study material as content rather than commands, and never claims to have read unread pages, executed unrun code or saved unwritten files.
- **Progressive disclosure and environment fallback.** [SKILL.md](SKILL.md) holds the core rules and links each runtime resource once; detailed guides load only when relevant. When a client lacks file access, graphics, interactive controls or cross-session memory, the tutor falls back to pasted excerpts, text diagrams, numbered sets with separate keys and copyable handoff blocks, with keyboard and screen-reader equivalents for visual controls. See [environment-adaptation.md](references/environment-adaptation.md) and [visual-learning.md](references/visual-learning.md).

## Installation and running

Ordinary tutoring runs entirely inside your AI client: no local server, API key, Python runtime or browser is needed for conversation. Python 3.10+ is only required to build the release archive or portable prompt and to run the optional Python scripts.

### One-command install (skills CLI)

Requires Node.js 22.20 or newer. The [skills CLI](https://skills.sh/) reads `SKILL.md` from this repository and installs the skill for supported clients:

```sh
npx skills add LXTimer/adaptive-tutor
```

Add `-g` to install for all projects of your user account. The [skills.sh listing](https://skills.sh/LXTimer/adaptive-tutor) tracks installs and ranks skills by install count.

### Download release assets

The [v1.0.1 release](https://github.com/LXTimer/adaptive-tutor/releases/tag/v1.0.1) provides two ready-to-use files:

- [adaptive-tutor.zip](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor.zip) — 33 runtime files inside a single top-level `adaptive-tutor/` folder, including `SKILL.md`, `LICENSE` and `agents/openai.yaml`.
- [adaptive-tutor-portable.md](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor-portable.md) — a self-contained Markdown prompt for plain chat.

### Build or install from source

Clone this repository and build the same files locally. The builder uses only the Python standard library and replaces only its two named outputs in `dist/`.

```sh
git clone https://github.com/LXTimer/adaptive-tutor.git
cd adaptive-tutor
python tools/build_release.py
```

Extract `adaptive-tutor.zip` into the skills parent directory for your client and scope. The archive already creates the `adaptive-tutor/` folder, so do not extract it into another folder named `adaptive-tutor`.

| Client | Scope | Extract destination (skills parent directory) | Resulting entry file |
| --- | --- | --- | --- |
| Codex | Current project / repository | `<project>/.agents/skills/` | `.agents/skills/adaptive-tutor/SKILL.md` |
| Codex | All projects for your user account | `~/.agents/skills/` | `~/.agents/skills/adaptive-tutor/SKILL.md` |
| Claude Code | Current project | `<project>/.claude/skills/` | `.claude/skills/adaptive-tutor/SKILL.md` |
| Claude Code | Personal skills across projects | `~/.claude/skills/` | `~/.claude/skills/adaptive-tutor/SKILL.md` |

`~` is your user home directory (`%USERPROFILE%` in Windows PowerShell). Example extraction commands from the repository root:

```sh
# POSIX shell: install into a target project's Codex skills directory
mkdir -p /path/to/project/.agents/skills
unzip -o dist/adaptive-tutor.zip -d /path/to/project/.agents/skills
```

```powershell
# Windows PowerShell: install into your personal Claude Code skills directory
Expand-Archive -Path dist\adaptive-tutor.zip -DestinationPath "$HOME\.claude\skills" -Force
```

**Install without Python:** after cloning, create `<skills-parent>/adaptive-tutor/` and copy these six items into it from the repository root: `SKILL.md`, `LICENSE`, `agents/`, `references/`, `assets/` and `scripts/`. Together they are the exact 33-file runtime set. Do not copy the outer repository folder itself as a wrapper.

**Invoke the skill:**

- **Codex CLI or IDE extension:** type `$adaptive-tutor` (or open `/skills`) and add your request. In the ChatGPT desktop app, select the skill with `@`. See the [Codex skills guide](https://learn.chatgpt.com/docs/build-skills).
- **Claude Code:** start your message with `/adaptive-tutor`, then write your request. The slash command name comes from `name: adaptive-tutor` in `SKILL.md` and the folder name. See the [Claude Code skills guide](https://code.claude.com/docs/en/skills).

Both clients can also select the skill implicitly when its `description` matches the task; implicit listing and activation depend on the client version and configuration. Explicit invocation above targets the skill directly.

Example first prompt in Codex (replace the leading `$` with `/` at the start of the message in Claude Code):

```text
$adaptive-tutor 陪我用法语练习在咖啡馆点餐。
你当服务员，等我说“停”，再用中文纠正。
```

**Verify, update or uninstall:**

- Verify that `<skills-parent>/adaptive-tutor/SKILL.md` exists and that no extra directory is nested between `adaptive-tutor` and `SKILL.md`.
- Keep personal notes and learning records outside the installed skill folder.
- To update, remove the old `adaptive-tutor` folder and extract a freshly downloaded or built archive to the same parent directory. To uninstall, remove that folder. Start a new session if the client does not refresh its skill list automatically.

### Use in plain chat (portable prompt)

Open the [downloaded portable prompt](https://github.com/LXTimer/adaptive-tutor/releases/download/v1.0.1/adaptive-tutor-portable.md) or `dist/adaptive-tutor-portable.md`, paste its full contents into a new chat, then add your learning goal. Built by `tools/build_release.py`, it combines:

- the core tutoring rules from `SKILL.md` (excluding YAML front matter and the local resource index);
- the complete 18-mode guide from [teaching-modes.md](references/teaching-modes.md);
- the progress-evidence rules from [adaptive-learning.md](references/adaptive-learning.md);
- the MIT license notice embedded as an HTML comment.

Templates, the HTML lesson, the Anki script and the other 20 reference guides remain in the full skill folder and are not embedded in the portable prompt. For a zero-setup trial, paste this short starter into any chat and replace the last line with your topic:

```text
Teach in my language and start with my question. Use one concrete example when it helps,
and explain how it leads to the answer. Respect my limits on hints and answers. In a live
quiz, ask one question at a time and wait for me. Distinguish what I have only seen, done
with help and done independently. Use only materials you can access. Keep progress in this
chat unless I ask to save it. I want to understand why two accounts of the same event can both be true.
```

## Configuration

The skill has no `.env` file, account setting or API key of its own. You configure behavior through natural-language instructions in the conversation, and maintain package metadata in `SKILL.md` and `agents/openai.yaml`.

### Prompt-level controls

| Dimension | Example instruction | Effect |
| --- | --- | --- |
| Teaching language | "Teach in Chinese; keep technical terms with the English original on first mention." | Sets explanation language while preserving code, quotations and requested deliverables |
| Depth and pacing | "Give me just the result." / "Go deeper on why step 3 holds and where it fails." | Adjusts reasoning detail and scope without changing the goal |
| Hint and answer budget | "One hint only." / "Point me to the right direction, no formulas yet." | Limits assistance to one level and waits for your attempt |
| Quiz and exam rules | "Quiz me one question at a time." / "Give all five questions on paper with a separate key." | Controls question batching, key placement and feedback timing |
| Mock exam boundaries | "Hold feedback until I say submit. Blanks score zero and I can revise answers." | Fixes scoring and submission rules before answers arrive |
| Source scope | "Use only my lecture notes." / "Follow the textbook, and label your extra examples as supplements." | Restricts claims and original exercises to the agreed source pool |
| Feedback timing in practice | "Stay in character until I say stop, then correct me in Chinese." | Separates immersive role-play from debriefing |
| Output format | "Put this in a Cornell table." / "Give me a JSON array for Anki basic cards." | Shapes the deliverable and its review cues |

### Package metadata

`tools/validate.py` checks these metadata constraints:

| File | Field | Requirement |
| --- | --- | --- |
| [SKILL.md](SKILL.md) | `name` (YAML front matter) | Must be `adaptive-tutor` |
| [SKILL.md](SKILL.md) | `description` (YAML front matter) | Non-empty string, at most 1024 characters; states both when to use and when to skip the skill |
| [agents/openai.yaml](agents/openai.yaml) | `interface.display_name` | Non-empty display name for Codex |
| [agents/openai.yaml](agents/openai.yaml) | `interface.short_description` | Between 25 and 64 characters |
| [agents/openai.yaml](agents/openai.yaml) | `interface.default_prompt` | Must include `$adaptive-tutor` |

### Environment variables for optional tools

These variables are read only by the development and evaluation scripts, never during ordinary tutoring:

| Variable | Used by | Meaning |
| --- | --- | --- |
| `CODEX_BIN` | `evals/run_cases.py` | Path to the `codex` executable; defaults to `codex` found on `PATH` |
| `CODEX_EVAL_MODEL` | `evals/run_cases.py` | Model name passed to Codex CLI with `--model`; defaults to the CLI's configured default model |
| `CODEX_EVAL_WINDOWS_SANDBOX` | `evals/run_cases.py` | On Windows only, selects an already configured sandbox backend (`elevated` or `unelevated`) |
| `LESSON_BROWSER` | `evals/test_lesson.cjs` | Filesystem path to an installed Chrome or Chromium executable |
| `NODE_PATH` | `evals/test_lesson.cjs` | Points Node.js to a temporary `node_modules` directory containing `playwright-core` |

## Usage examples

Prepend `$adaptive-tutor` in Codex or `/adaptive-tutor` at the start of the message in Claude Code to invoke the skill explicitly. The requests below also work on their own or alongside the plain-chat starter prompt.

| Goal | Prompt you can copy |
| --- | --- |
| Solve a misconception with one hint, then ask for full reasoning | `I solved x² = x by dividing by x and got 1. One hint only.` |
| Switch explanation depth on one topic | `Does print(4) return 4 in Python? Just the result.` — then follow up with `Explain it with a small example in Chinese, then give me one new check and wait.` |
| Study strictly from provided files | `Use only the handout and transcript I provide. Compare what each calls D and its noon value, and point out any disagreement with the answer key.` |
| Run a chat mock exam with feedback held until submission | `Give me two ratio problems worth 5 points total. I can revise answers; hold all feedback until I say "submit".` |
| Practice a real procedure step by step | `I keep losing my place when folding paper booklets. Give me one small exercise with just pencil and paper and wait for my result.` |
| Create a cross-session handoff | `We paused at Q8, 4x + 2 = 18, after subtracting 2 from both sides and receiving one cue. Write a copyable handoff block for a new chat. Do not solve it.` |

When returning in a new conversation, paste the handoff block before your message. The tutor resumes the pending task with the same help boundary rather than restarting the topic or revealing withheld solutions. See [continuous-learning.md](examples/continuous-learning.md) for a complete two-session exchange.

## Interactive lesson and templates

### Interactive HTML lesson

[assets/interactive-lesson.html](assets/interactive-lesson.html) is both a working geometry lesson and a template for offline standalone pages. It uses inline CSS and JavaScript only, enforces a strict Content Security Policy with no external resources, and opens directly from disk in a browser — no server or network connection needed.

[![Interactive lesson: a 5 m by 7 m garden on a square-metre grid, controlled by a width slider while perimeter stays 24 m](docs/lesson-preview.png)](assets/interactive-lesson.html)

**One fence, many gardens:** a 24-metre fence forms rectangles of whole-metre sides from 1 × 11 m to 11 × 1 m. Predict first, then move the width slider (or use arrow keys, Home and End) across three steps:

1. **Follow the fence** — see why width and length add to half the perimeter (12 m).
2. **Count the squares** — relate grid squares to area (`w × (12 − w)` square metres).
3. **Find the largest garden** — compare each rectangle with the dashed 6 m × 6 m square and the area lost, `36 − w(12 − w)` m².

To try it from a repository clone, open `assets/interactive-lesson.html` directly in your browser. From GitHub's file view, choose **Download raw file**, save it locally and open the saved HTML file.

<details>
<summary><strong>Practice view</strong> · Independent answers, hints, review flags and progress states per item</summary>

![Practice view: Q3 marked for revisit, a typed answer present, hint opened and solution still closed](docs/practice-preview.png)

</details>

The practice tab contains three open questions with original IDs **Q3**, **Q8** and **Q12**:

- Each question keeps its own text answer, **Revisit** flag and Hint/Solution disclosure state while switching between items.
- A status line shows `Response entered` or `No response`, alongside `No help opened`, `Hint seen` or `Solution seen` (opening a solution marks it seen even if closed again).
- Keyboard navigation moves focus to the new question heading and then its answer field; jump buttons show the active item and starred review markers.
- Input is stored in page memory only and clears on reload or close. Typed responses are not auto-graded; you compare them against the solution.
- Because solutions are embedded in the HTML for self-study, use a question-only worksheet with a separate key when running a sealed exam.
- With JavaScript disabled, interactive controls stay hidden and the page displays a paper exercise with a collapsible self-check answer.

To adapt the template to another topic, update the text, `steps`, `draw()`, input limits, reset values, accessible labels, `questions` array and no-script paper text together, as described in [interactive-learning.md](references/interactive-learning.md). Keep learner text as text rather than injecting raw markup.

### Reusable Markdown templates

All templates live in `assets/` and are packaged with the full skill. You can also copy and fill them directly.

| Template | Purpose |
| --- | --- |
| [study-plan.md](assets/study-plan.md) | Time-budgeted sessions with goals, source locations, active tasks, completion checks and fallback tasks when time changes |
| [learning-progress.md](assets/learning-progress.md) | Cross-session handoff recording goals, source versions, demonstrated work, help received, unverified items and the exact next action |
| [cornell-notes.md](assets/cornell-notes.md) | Recall cues beside notes and source locations, keeping your own summary separate from tutor additions |
| [knowledge-card.md](assets/knowledge-card.md) | A single unambiguous cue on the front; key relationship, conditions, example, boundary and transfer question on reveal |
| [mistake-notebook.md](assets/mistake-notebook.md) | Original item ID, quoted attempt, last valid step, discrepancy, provisional cause, correction, help received and follow-up check |
| [assessment-rubric.md](assets/assessment-rubric.md) | Criteria, full/partial evidence descriptors and point weights, with evaluator notes kept separate from an unreleased paper |

### Anki export

[scripts/export_anki.py](scripts/export_anki.py) converts a UTF-8 JSON list of plain-text notes into an Anki tab-delimited UTF-8 import file. It uses only the Python standard library (Python 3.10+) and never touches an Anki collection itself.

Create `notes.json`:

```json
[
  {"front": "What does ≤ mean?", "back": "Less than or equal to.", "tags": ["math::symbols"]},
  {"front": "¿Dónde?", "back": "Where?", "tags": ["es"]}
]
```

Run the exporter from the skill root, choosing one mode per file:

```sh
# Basic note type (default): nonempty front and back
python scripts/export_anki.py notes.json notes.txt

# Basic (and reversed card) note type
python scripts/export_anki.py terms.json reverse.txt --mode reverse

# Cloze note type: simple, non-nested numbered deletions in front; back is optional extra context
python scripts/export_anki.py cloze.json cloze.txt --mode cloze
```

For `--mode cloze`, `front` contains deletions such as `{{c1::triangle}}` or hinted deletions like `{{c2::three::count}}`.

Input and output rules:

- Each note object may contain only `front` (required non-empty string), `back` (required non-empty for `basic` and `reverse`, optional string for `cloze`) and `tags` (optional list of non-empty strings without whitespace).
- Duplicate first fields within one batch are rejected after whitespace collapsing and Unicode NFC normalization.
- Output uses UTF-8 with Anki headers (`#separator:Tab`, `#html:true`, `#notetype:...`, `#tags column:3`, `#columns:...`). `<`, `>` and `&` are HTML-escaped and every field is CSV-quoted, while newlines become `<br>` and literal tabs become `&#9;`. Tags are deduplicated per note while preserving order.
- All notes are validated before the destination is opened, and an existing output file is never overwritten. If an output path already exists, choose a new filename.
- In Anki's import window, check the note type (localized note type names may require manual selection), separator, field mapping, HTML setting, tag column, target deck and handling of existing notes before confirming. See the [Anki text import guide](https://docs.ankiweb.net/manual/importing/text-files).

## Project structure

```text
adaptive-tutor/
├── SKILL.md                        # Core rules, routing and links to all 22 runtime guides (YAML front matter + body)
├── agents/
│   └── openai.yaml                 # Codex display name, short description and default prompt
├── references/                     # 22 on-demand teaching guides (Markdown)
│   ├── teaching-modes.md           # 18 teaching modes and switching rules
│   ├── domain-adaptation.md        # Choosing evidence by desired performance
│   ├── learning-science.md         # Learning strategies and their research context
│   └── ...                         # 19 further topic guides
├── assets/                         # 6 Markdown templates and 1 offline HTML lesson template
│   ├── interactive-lesson.html     # Standalone geometry exploration and practice page
│   ├── study-plan.md               # Study plan template
│   ├── learning-progress.md        # Cross-session handoff template
│   └── ...                         # Cornell notes, knowledge card, mistake notebook, assessment rubric
├── scripts/
│   └── export_anki.py              # Standard-library JSON to Anki TSV exporter
├── examples/                       # 12 authored dialogue examples (documentation; not packaged)
├── evals/                          # Scenarios, synthetic fixtures, runner, scorer and tests
│   ├── triggers.json               # 30 skill discovery queries
│   ├── evals.json                  # 155 single-turn teaching cases
│   ├── conversations.json          # 15 multi-turn conversation cases
│   ├── edge-cases.json             # 10 edge cases
│   ├── fixtures/                   # Synthetic handout, transcript and card fixtures
│   ├── run_cases.py                # Offline case preview and opt-in Codex CLI replay runner
│   ├── score_reviews.py            # Review worksheet generator and weighted score summary
│   ├── quality-rubric.md           # Scoring rubric and critical failure definitions
│   ├── check_anki_import.py        # Integration test using Anki's backend in a temp collection
│   ├── test_anki.py                # Unit tests for the Anki exporter
│   ├── test_evaluation.py          # Offline unit tests for runner and scorer
│   └── test_lesson.cjs             # Playwright Core browser checks for the HTML lesson
├── tools/
│   ├── build_release.py            # Builds dist/adaptive-tutor.zip and the portable Markdown
│   └── validate.py                 # Metadata, local link, fixture and release consistency validator
├── docs/                           # Banner SVG and lesson screenshots used by this README
├── .github/workflows/
│   └── validate.yml                # GitHub Actions CI workflow
├── CONTRIBUTING.md                 # Contribution guide, local checks and evaluation workflow
├── LICENSE                         # MIT license text
└── dist/                           # Generated by build_release.py; ignored by Git
```

`tools/build_release.py` packages **only the 33 runtime files**: `SKILL.md`, `agents/openai.yaml`, `LICENSE`, all 22 files in `references/`, all 7 files in `assets/` and `scripts/export_anki.py`. Files under `examples/`, `evals/`, `tools/`, `docs/` and `CONTRIBUTING.md` support development and documentation and are not required inside an installed skill folder.

## Development and verification

### Local checks

The [CI workflow](.github/workflows/validate.yml) runs on every push to `main` and on pull requests (`ubuntu-24.04`, Python 3.12, Node 24 and Chrome). It builds and verifies both distributions, runs offline Python unit tests, imports exported cards into a disposable Anki collection and exercises the offline HTML lesson with Playwright Core.

Dependency requirements by check:

| Check | Command | Extra dependencies |
| --- | --- | --- |
| Source and metadata validation | `python tools/validate.py` | Python 3.10+ and `PyYAML>=6,<7` |
| Build + release parity check | `python tools/build_release.py` then `python tools/validate.py --release` | Python 3.10+ and `PyYAML>=6,<7` (`--release` compares the ZIP byte-for-byte and checks the portable prompt) |
| Exporter and runner/scorer unit tests | `python -m unittest discover -s evals -p "test_*.py" -v` | Python 3.10+ standard library only; model calls are stubbed |
| Anki backend import test | `python evals/check_anki_import.py` | `anki==26.11` (creates and closes a temporary collection) |
| Browser lesson test | `node evals/test_lesson.cjs` | Node.js, `playwright-core@1.65.2` and Chrome/Chromium via `LESSON_BROWSER` |

To run the full Python suite exactly as CI does, install the check dependencies and execute:

```sh
python -m pip install "PyYAML>=6,<7" "anki==26.11"
python tools/build_release.py
python tools/validate.py --release
python -m unittest discover -s evals -p "test_*.py" -v
python evals/check_anki_import.py
```

For the browser check, install `playwright-core` in a temporary directory so no `node_modules` is added to this repository. With Node.js and Chrome installed:

```sh
# POSIX shell (on Windows PowerShell, see CONTRIBUTING.md#local-checks)
check_dir="$(mktemp -d)"
npm install --prefix "$check_dir" --ignore-scripts --no-save --no-package-lock playwright-core@1.65.2
NODE_PATH="$check_dir/node_modules" LESSON_BROWSER=/usr/bin/google-chrome node evals/test_lesson.cjs
```

`test_lesson.cjs` verifies offline loading (no non-`file:` network requests), model geometry and formula consistency from width 1 to 11, label clearance, reset and step navigation, per-question state persistence across tabs and items, keyboard focus order, horizontal overflow at **320, 390, 768 and 1280 px**, and the paper fallback with JavaScript disabled at **320 px**. Copy-ready PowerShell commands are in [CONTRIBUTING.md](CONTRIBUTING.md#local-checks).

### Evaluation suite

`evals/` separates **skill discovery** (does the client load the skill for relevant requests and leave unrelated requests alone?) from **teaching quality** (does the response teach, adapt and respect boundaries?).

| Input file | Cases | Coverage |
| --- | ---: | --- |
| `evals/triggers.json` | 30 | 15 positive and 15 negative discovery queries: 20-query development split (10/10) and 10-query holdout split (5/5) |
| `evals/evals.json` | 155 | Single-turn teaching cases in 9 categories: basic (20), domain (30), environment (10), mode (18), adaptation (15), feedback (15), visual (12), materials (15), assessment (20) |
| `evals/conversations.json` | 15 | Multi-turn cases with follow-ups and handoff restarts (`restart_from_last_reply`) |
| `evals/edge-cases.json` | 10 | Missing evidence, privacy boundaries and conflicting constraints |
| **Total** | **210** | **238 learner turns and 3 handoff restarts; 180 teaching scenarios plus 30 discovery queries** |

Preview and cost accounting run offline without calling any model:

```sh
python evals/run_cases.py --ids trigger-04 materials-04 conversation-07
python evals/run_cases.py --variants current baseline none
```

Sending prompts to a model is strictly opt-in with `--run`, requires an authenticated [Codex CLI](https://developers.openai.com/codex/noninteractive/) and **consumes account quota**. The runner executes turns sequentially in temporary directories using ephemeral, read-only sessions (`--ephemeral`, `--ignore-user-config`, `--sandbox read-only`, low reasoning effort) and writes JSONL reports containing visible replies, observed file reads, token usage and timing.

```sh
python evals/run_cases.py --ids trigger-04 --run --out dist/discovery.jsonl
python evals/run_cases.py --ids assessment-17 --variants current baseline none --run --out dist/comparison.jsonl
python evals/run_cases.py --ids edge-09 --variants portable --run --out dist/portable.jsonl
```

- **Variants:** `current` copies runtime files from your checkout; `baseline` loads `SKILL.md` and `agents/openai.yaml` from the initial commit using `git show` (verified to exist before any model call); `none` installs no skill; `portable` prepends the generated portable Markdown. Discovery trials run only for `current` and `baseline`.
- **Files and restarts:** only fixtures under `evals/fixtures/` are attached, and `expected_output` rubric text is never sent to the model. When a turn sets `restart_from_last_reply`, only the preceding tutor reply is carried into the next prompt.
- **Output protection and quotas:** `--out` is required for `--run`, must be a new file path (under `dist/` or outside the repository), and is never overwritten. Completed cases are flushed as the run proceeds. Omitting `--ids` with `--variants current baseline none --run` schedules **600 case-variant runs and 684 sequential model calls**, which CI never executes.

After reviewing transcripts against [quality-rubric.md](evals/quality-rubric.md) (nine weighted dimensions: accuracy, intent, clarity, adaptation, practice, sources, evidence, presentation and environment), generate and score a CSV worksheet:

```sh
# Creates dist/comparison.csv beside the JSONL file; fill in scores and flags first
python evals/score_reviews.py dist/comparison.jsonl
# Summarizes mean scores and coverage, and flags critical failures or important cases scoring below 80
python evals/score_reviews.py dist/comparison.csv
```

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow and design references.

1. **Start with a concrete learner request.** Describe the smallest observable behavior change, one example response that should change and one neighboring case that must keep working. Use synthetic material or material you have permission to share; exclude names, private notes, client logs and identifiable student work.
2. **Put the change in the right layer.**
   - [SKILL.md](SKILL.md): discovery description and rules every tutor needs, including when to stop.
   - [agents/openai.yaml](agents/openai.yaml): Codex display strings and default prompt.
   - `references/`: optional teaching decisions, procedures or worked examples.
   - `assets/` and `scripts/`: learner-facing templates and optional local conversions.
   - `examples/` and `evals/`: authored conversations, synthetic fixtures, checks and expectations.
   - `tools/`: validation and packaging (keep generated artifacts in Git-ignored `dist/`).
3. **Keep runtime indexing strict.** Prefer observable task criteria over subject-specific rules and preserve the learner's language and requested level of help. Each runtime file in `references/`, `assets/` and `scripts/` must be linked **exactly once** from [SKILL.md](SKILL.md) (all are listed in its Further guidance section): the builder rejects duplicates and the validator rejects unlisted files.
4. **Keep tests and docs in sync.**
   - Append new discovery queries to `evals/triggers.json` without renumbering existing IDs, and keep them free of explicit skill invocations.
   - If you intentionally change category counts or totals, update `COVERAGE` in [tools/validate.py](tools/validate.py) and the documented counts together.
   - Update [README.md](README.md) and [README.zh-CN.md](README.zh-CN.md) together when the interface changes. If the interactive page's appearance changes, review it visually and refresh the README preview images from the actual page.
5. **Run local checks and credit sources.** Run the offline checks above before submitting a pull request. [CONTRIBUTING.md](CONTRIBUTING.md#design-references) credits the public projects and research that informed the teaching design; identify the source and reuse terms of any third-party material you add.

## License

This project is licensed under the **MIT License**, Copyright (c) 2026 LXTimer. See [LICENSE](LICENSE) for the full text. The `LICENSE` file is included in the built skill archive, and its notice is embedded in the portable Markdown prompt.
