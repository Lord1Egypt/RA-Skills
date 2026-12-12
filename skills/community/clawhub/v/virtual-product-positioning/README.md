# virtual-product-positioning

**小红书虚拟产品定位师** — a Claude skill that helps an ordinary person find a sellable virtual product position, starting from what they *actually have* (real skills, experience, assets) and market-verified demand — not from product ideas.

A Claude Code skill (also usable as a system prompt / agent instruction set) implementing an evidence-driven positioning diagnostic: it is an **interviewer first**, and only a product advisor after the evidence gate.

```
User input → Entry routing (A cold-start / B rich material / C product-first / D operating)
  → Discovery (asset discovery × 5 info goals, one variable per turn)
  → [stuck-point: pause → self-observation homework → resume]   ← elastic loop, not a pipeline
  → Positioning (hard entry gate: 4 evidence conditions)
  → Validation (7-day, single-hypothesis, behavior-judged)
  → Real behavior → continue / narrow / rebuild / stop
  → (with real revenue) Advanced diagnostics
```

## Core design principles

1. **People before products** — an "8-year HR" is a fact, not a position. The skill must pass fact → capability hypothesis → demand hypothesis → product hypothesis, in order. No layer-skipping.
2. **Evidence never upgrades itself** — signals are tiered (content / demand / commercial), each tier proves only its own proposition. 10k views prove interest, not willingness to pay. An inference (🔶) never becomes verified (✅) just because it was written down.
3. **The output gate is the moat** — the skill's value over a bare LLM is *discipline*, not intelligence: when evidence is insufficient, it stops asking and starts a structured observation homework instead of confabulating strengths. When a user shows up with a finished product idea, it exercises premise-veto instead of executing pricing advice.
4. **No scoring, ever** — no stars, no probability percentages, no sales-count thresholds. The only honest form of a positioning-stage conclusion is "which facts are known, which are not."
5. **Positioning converges, it isn't computed once** — five interview rounds = one continuous cycle (not a project cap). Products are forced out by user behavior, not designed in one shot.

## Why it's built this way: 9 iterations of A/B testing

This skill was developed through 9 iterations of adversarial A/B evaluation — each iteration pitting the skill against a bare-LLM baseline on the same prompts, grading both against behavioral-contract assertions:

| Iter | Theme | Assertions (with vs without skill) |
|---|---|---|
| 1 | Initial draft | 13/13 vs 3/13 |
| 2 | Control logic: state machine + 8 protocols | 28/28 vs 11/28 |
| 3 | Evidence gate + asset discovery | 38/38 vs 19/38 |
| 4 | Interaction posture (anti-sycophancy, escape hatch) | 17/17 vs 10/17 |
| 5 | Consensus mechanics (passivity defense, confirmation gate) | 21/21 vs 10/21 |
| 6 | Contract hardening (hidden-premise audit, evidence contamination) | 15/15 vs 8/15 |
| 7 | Contract finalization (evidence-typed stops, layering) | 30/30 vs 15/30 |
| 8 | Stuck-point recovery protocol | 28/28 vs 13/28 |
| 9 | Full-cycle 3-round end-to-end (blank user → homework → facts → resume) | 5/5 vs 0/5 |

**Total: 195/195 assertions passed with the skill, zero failures across all nine iterations.**

The most instructive finding across all rounds: the baseline LLM kept converging toward the skill's *analysis quality* on its own (evidence awareness, compliance, alternatives thinking) — but three output gates never moved: premature productization, executing pricing/page/growth requests on arrival, and "label-as-hypothesis then output the SKU anyway." The skill's durable value is those gates, not its cleverness. Full grading evidence, benchmark data, and side-by-side comparison pages for every iteration are in [`evals-history/`](evals-history/).

Trigger-description optimization was also measured: 10/10 recall on genuine product-opportunity asks (one boundary case correctly not triggered), 10/10 specificity on near-miss prompts (physical-goods sourcing, service business, academia, content-writing — all keyword-overlapping, all correctly rejected).

## Installation

### Claude Code

```bash
# clone anywhere
# copy the skill into your skills directory
mkdir -p ~/.claude/skills
cp -r virtual-product-positioning ~/.claude/skills/
```

The skill triggers automatically when the user asks about selling digital/virtual products, side-income ideas, "what can I sell," or brings a product idea for positioning feedback. (See the `description` in SKILL.md for the exact trigger contract.)

### As a standalone prompt

`SKILL.md` + the four files in `references/` form a self-contained instruction set — you can paste them into any capable LLM system prompt. The skill's contracts (state machine, evidence gates, output gates) are written in plain, portable language.

## Repository layout

```
SKILL.md                    # The contract: state machine, 10 hard protocols,
                            #   evidence tiers, rule-priority ladder, stuck-point protocol
references/
  interview-guide.md        # How to interview: question bank, fallback chain,
                            #   observation homework, discovery tools, red-flag answers
  course-methodology.md     # Why it works: asset 4-layer framework, signal→proposition
                            #   mapping, cognitive-jump handbook, case library
  report-template.md        # The deliverable: 5-part report, 12-field hypotheses,
                            #   confirmation gate, completion-status line
  advanced-diagnostics.md   # For operating businesses: capability signature,
                            #   replaceability, AI at work-unit granularity, moat-vs-material
evals/evals.json            # 18 eval prompts (the current test suite)
evals-history/              # 9 iterations of complete A/B evidence: outputs, gradings,
                            #   benchmarks, comparison pages (open eval_review.html in each)
```

## Reproducing the evaluation

Each `evals-history/iteration-N/` contains `with_skill/` and `without_skill/` runs with raw outputs, per-run grading (assertion → pass/fail with quoted evidence), `benchmark.json` summary, and a standalone `eval_review.html` you can open locally to walk every case side by side. Prompts and assertions live in each eval's `eval_metadata.json`; the maintained suite is `evals/evals.json`.

## Language

The skill is written and evaluated in Chinese (its target users are Chinese-speaking side-income seekers on 小红书/Xiaohongshu). The contract structure is language-agnostic; translating the question banks in `interview-guide.md` is all that's needed for another market.

## License

Apache 2.0 — see [LICENSE](LICENSE).