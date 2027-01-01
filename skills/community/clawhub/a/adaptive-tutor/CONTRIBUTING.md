# Contributing

Start with a learner request and the smallest observable change that would improve the response. Please include one example that should change and a neighboring case that should keep working. Use synthetic material or work you have permission to share. Leave out names, private notes, client logs and identifiable student work.

## Where to put a change

| Path | Responsibility |
| --- | --- |
| [SKILL.md](SKILL.md) | Discovery and rules every tutor needs, including when to stop |
| [Client metadata](agents/openai.yaml) | Codex display and starter prompt |
| [Guidance index](SKILL.md#further-guidance) | Link each runtime resource once with a reason to open it |
| `references/` | An optional teaching decision, procedure or worked example |
| `assets/` and `scripts/` | Reusable learner-facing templates and optional local conversions |
| `examples/` and `evals/` | Authored conversations, synthetic fixtures, checks and expectations |
| `tools/` | Validation and packaging. Keep generated files under ignored `dist/` |

Prefer an observable task over a subject-specific rule. Preserve the learner's requested language and level of help. Update the [English](README.md) and [Chinese](README.zh-CN.md) guides together when the interface changes.

## Local checks

Run from a source checkout. Use a disposable Python 3.12 virtual environment for parity with [CI](.github/workflows/validate.yml). The installation step needs network access. The following checks make no model calls.

```sh
python -m pip install "PyYAML>=6,<7" "anki==26.11"
python tools/build_release.py
python tools/validate.py --release
python -m unittest discover -s evals -p "test_*.py" -v
python evals/check_anki_import.py
```

[PyYAML](https://pyyaml.org/) is for validation. The [Anki backend](https://pypi.org/project/anki/) is only for the last command, which creates a temporary collection. You can check sources before building with `python tools/validate.py`. The builder takes no third-party dependencies and replaces only its two named outputs. Inspect the generated ZIP and portable prompt before distributing them.

For the browser check, install [Playwright Core](https://playwright.dev/docs/api/class-browsertype) in a separate temporary directory. With Node 24 and Chrome installed, a POSIX shell can run the following.

```sh
check_dir="$(mktemp -d)"
npm install --prefix "$check_dir" --ignore-scripts --no-save --no-package-lock playwright-core@1.65.2
NODE_PATH="$check_dir/node_modules" LESSON_BROWSER=/usr/bin/google-chrome node evals/test_lesson.cjs
```

In PowerShell, substitute the executable path of an installed Chrome or Chromium build as needed.

```powershell
$checkDir = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
npm install --prefix $checkDir --ignore-scripts --no-save --no-package-lock playwright-core@1.65.2
$env:NODE_PATH = Join-Path $checkDir 'node_modules'
$env:LESSON_BROWSER = Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'
node evals/test_lesson.cjs
```

Review [the page](assets/interactive-lesson.html) visually as well. Check that labels stay legible, the diagram matches the formula and a keyboard user can navigate and reveal help. If the appearance changes, refresh the README preview from the actual page.

## Evaluation workflow

Pick the matching input file. [Teaching cases](evals/evals.json) specify an ID, category, learner prompt, expected behavior and optional files under `evals/fixtures/`. [Conversations](evals/conversations.json) add follow-ups. Use `restart_from_last_reply` to test what survives a handoff. Use [edge cases](evals/edge-cases.json) for missing evidence, privacy or conflicting constraints. Keep [trigger queries](evals/triggers.json) free of explicit skill invocations. Append new triggers so existing IDs remain stable. Adjust the coverage table in [the validator](tools/validate.py), test totals and README counts when the suite changes.

Preview the work first. These commands only list cases and invocation counts.

```sh
python evals/run_cases.py --ids trigger-04 materials-04 conversation-07
python evals/run_cases.py --variants current baseline none
```

**Paid or quota-consuming tests are opt-in.** Review the prompts and confirm the budget before using `--run`. Use an authenticated [Codex CLI](https://developers.openai.com/codex/noninteractive/) in a clean test profile without a second installation of this skill. The runner requests an ephemeral, read-only session in a temporary project, ignores user configuration and passes synthetic inputs to the model. It uses low reasoning effort. Set `CODEX_BIN` for an explicit executable, `CODEX_EVAL_MODEL` to pin a model and, on Windows, `CODEX_EVAL_WINDOWS_SANDBOX` only if needed to select an already configured backend. Check access on a single case first.

```sh
python evals/run_cases.py --ids trigger-04 --run --out dist/discovery.jsonl
python evals/run_cases.py --ids assessment-17 --variants current baseline none --run --out dist/comparison.jsonl
python evals/run_cases.py --ids edge-09 --variants portable --run --out dist/portable.jsonl
```

`current` copies the runtime from this checkout. `baseline` reads the initial version with `git show` and needs the initial commit in the local history. `none` installs no project skill. `portable` prepends the generated Markdown. Only the first two support discovery trials. Teaching trials explicitly request the installed skill when applicable.

Each follow-up uses a fresh process and the preceding transcript. A restart receives only the last tutor reply as conversation history. Reports contain visible responses, tool-read observations, usage and timing. The runner never overwrites a report. Keep logs private. An interrupted run preserves completed cases, which you can omit from a later run using an explicit list of remaining IDs and a new output path.

For a complete comparison, omit `--ids` and use `--variants current baseline none --run --out dist/full.jsonl`. This requests **684 sequential model calls** for the current suite. CI never runs this command. Use [the rubric and scoring worksheet](evals/quality-rubric.md) to review real responses. Include client version, model, task IDs, limitations and observed outcomes with a proposed change.

## Design references

These public projects informed the teaching design. The instructions, examples, scripts and interactive page here were written for this repository.

- Visual explanation and controlled comparisons draw on [Vibe Learning by Tasihi89](https://github.com/Tasihi89/vibe-learning) and [Vibe Learning by themarchrain](https://github.com/themarchrain/vibe-learning).
- Guidance by demonstrated ability draws on [Learn Anything](https://github.com/Nar101/learn-anything), [Jane Street's Socratic Tutor](https://github.com/janestreet/agent_skills/blob/master/socratic-tutor/SKILL.md) and [DAIR.AI Learn](https://github.com/dair-ai/dair-academy-plugins/blob/main/plugins/learn/skills/learn/SKILL.md).
- Course planning and material handling draw on [SugarMGP's Study Skill](https://github.com/SugarMGP/study.skill) and [Learning Plan Skill](https://github.com/justonehe/learning-plan-skill).
- Practice, review and continuity draw on the archived [Myelinate](https://github.com/Students-of-Local/myelinate) project and [Mordor Forge Study Skill](https://github.com/mordor-forge/study-skill).
- Role-play and critique draw on [Kouyu](https://github.com/maverickgao8848/kouyu) and [Writing Coach](https://github.com/nadiem99/claude-writing-skills/blob/main/skills/pipeline/coach/SKILL.md).

See the [IES practice guide](https://ies.ed.gov/ncee/wwc/PracticeGuide/1) for research on specific teaching practices and the [Agent Skills specification](https://agentskills.io/specification) for package structure. Please identify the source and reuse terms of any third-party material you contribute.
