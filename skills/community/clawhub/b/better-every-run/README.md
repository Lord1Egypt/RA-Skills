# Better Every Run

**How many times have you told your AI agent the same thing?**

Yesterday you asked it to run the tests before saying “done”. Today you open a fresh session, ask for a fix and get “Everything looks good.” Which tests passed?

Better Every Run lets you turn a correction into a rule the next agent can read. You choose which corrections to record and which ones belong in the project.

**[Try the interactive walkthrough](https://leostehlik.com/better-every-run/)** · [Install](#install) · [Open on ClawHub](https://clawhub.ai/leostehlik/skills/better-every-run)

## Try a correction

Suppose you’re editing a coding skill. Its agent keeps skipping the tests. Tell it once, explicitly, what went wrong and what you want instead.

```text
/ber fix agent forgets to run tests -> run the relevant tests and include the result
```

The agent saves a local lesson in `.better-every-run/`. Your project instructions are still untouched. **What should happen next?**

<details>
<summary><strong>Keep it local.</strong> I only needed this for today’s fix.</summary>

The correction stays in the project’s local report. No standing rule changes. You can revisit it later with `/ber report`.

</details>

<details>
<summary><strong>Review a rule.</strong> I want the next agent to do this too.</summary>

Ask the agent to prepare a review card for this project's existing `SKILL.md`. Check the file and proposed wording. If you approve and the checks pass, the helper appends the lesson. If the file changed during review, you need a fresh card.

A later session that loads the updated skill might reply like this.

> The checkout tests passed, 12 out of 12. I haven’t tested the payment provider.

That reply is illustrative. Better Every Run records the rule. The agent still has to load the file, run the tests and report honestly.

</details>

Try a different mistake in your browser. [Fix a newsletter that keeps using US spelling](https://leostehlik.com/better-every-run/#writing) or [question a deployment that passed the build](https://leostehlik.com/better-every-run/#deployment). The walkthrough simulates the files and replies. No installation required.

## Install

You need a client that can read a skill and run its bundled Node.js helper. Tested with Node.js 24. Choose one installation method.

**OpenClaw** via [ClawHub](https://clawhub.ai/leostehlik/skills/better-every-run)

```sh
openclaw skills install @leostehlik/better-every-run
```

**Codex, Claude Code or OpenCode** via the [skills CLI](https://skills.sh/docs/cli)

```sh
npx skills@1.10.1 add LeoStehlik/better-every-run --skill ber
```

Choose the client and project in the installer. To inspect the skill before installing, append `--list`. Start a fresh session in your project.

| Client | First request |
| --- | --- |
| OpenClaw or Claude Code | `/ber report` |
| Codex | `$ber report` |
| OpenCode | `Use the ber skill to show this project's correction report.` |

An empty report is fine. Try a correction, then ask for the report again in the same project. [See how the client checks work](docs/compatibility.md).

## What carries over?

| If you want to… | Ask your agent to… |
| --- | --- |
| Save a preference for review | `/ber remember use British spelling in the UK newsletter` |
| Keep a preference for later sessions | Prepare a card for an existing file such as `memory/style.md`. Review the wording and destination before approving. |
| Change how a project skill works | Prepare a card for the skill project's existing `SKILL.md`. Approve the change only if it applies to future uses. |
| Catch a repeated failure in tests | Export an accepted lesson as a JSON or JSONL test case under `tests/` or `evals/`. Connect it to your test runner. |

The helper runs in the current project. It has no background listener. An explicit `fix` or `remember` creates an accepted **local** lesson. Neither command changes a memory file or skill. Only a client that reads an updated file can use the new rule.

**Keep your corrections private.** Add `.better-every-run/` to your project’s `.gitignore` before recording real examples. Leave credentials and customer data out of corrections. Review any change that could end up in a shared file.

## Run the examples locally

```sh
git clone https://github.com/LeoStehlik/better-every-run.git
cd better-every-run
make test
```

The tests use Bash, Python 3 and Node.js. They replay all three examples in temporary projects and check which files change. No model or API key is required.

[CLI workflow](references/workflow.md) · [Review checks](docs/security-review.md) · [Report format](references/report-template.md) · [MIT licence](LICENSE)

If this saves you from repeating a correction, [star Better Every Run on GitHub](https://github.com/LeoStehlik/better-every-run) so you can find it again.
