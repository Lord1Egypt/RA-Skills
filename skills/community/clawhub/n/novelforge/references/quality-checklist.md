# Quality checklist

The script owns deterministic gates. Agents add evidence-based literary review.

## Script gates

`novelforgectl` must reject:

1. missing or malformed project, blueprint, Context Ticket, review, or
   settlement files;
2. a state transition that skips a phase or uses the wrong previous state;
3. a dependency ID that is missing, unsafe, or not declared by the blueprint;
4. a source hash, blueprint hash, engine manifest, or review hash that no longer
   matches the file on disk;
5. an engine card with an invalid contract, duplicate ID, or path escape;
6. a settlement submitted before both text and engine reviews pass.

## Text diagnostics

`novelforge_lint.py` reports cliches, possible perspective/mental-state signals,
modern units/terms, AI stock tropes (`ai-trope`, such as rhetorical question
endings or multi-genre cliches), pompous generic naming (`pompous-naming`),
repetitive mechanical symmetry (`repetitive-action`), and flat
sentence cadence (`flat-cadence`). These are warnings by default. Only the
current project policy can promote a rule ID to an error.

`scripts/aigc_check.py` is an optional external detector (Tencent Zhuque). It is
disabled until configured, produces no diagnostic when skipped, and reports
`aigc` evidence only through `.novelforge/diagnostics/<chapter-id>-aigc.json`.
Its verdicts follow [aigc-detector-spec.md](aigc-detector-spec.md). AIGC
verdicts never gate a state transition.

## Story review evidence

Every review check states `rule`, `status`, and an evidence location. Reviewers
must verify:

- scene goal, character choice, consequence, and next question;
- viewpoint and knowledge boundary;
- temporal, spatial, relationship, and resource continuity;
- hook introduction, progress, payoff, or retirement;
- character personality authenticity: key actions match current personality
  archive; personality shifts are supported by accumulated `pressure_log`
  evidence;
- anti-cliche plot sanity: conflicts are driven by institutional, economic,
  and social friction rather than cartoonish tropes (no unprovoked coffin gifting,
  no casual street market god-tier items, no unmotivated NPC loyalty);
- entity naming compliance: characters, locations, factions, and items
  adhere to `naming-methodology.md`;
- whether the selected Engine Snapshot was applicable rather than merely
  available.

## Arc review coverage (复盘)

章组、卷末、终局三级复盘必须覆盖：主线与支线的实际推进（对照计划）、节奏
（紧张与停顿的分布）、剩余篇幅（对照目标字数与规模梯队）、主题一致性，以及
人物弧光的计划与实际偏差。偏差写入下一章蓝图；**阻塞项**必须解决后才能继续
推进章节流水线。

## Polish passes (精修四轮)

精修阶段按结构、人物、节奏、语言四轮执行（见 `agents/quality-checker.md`
精修协议）。每轮记录范围、问题清单（含行号与原文片段）和结论；修订完成后
重新校验受影响的审查、结算与上下文哈希，全部通过才允许定稿，任何 `STALE`
或缺失证据都会阻止定稿。

## Closure gate (收束门槛)

必收伏笔全部兑现、主线闭合、人物归宿已审，三者同时成立才允许收束通过
（见 [settlement-spec.md](settlement-spec.md)）。

## Delivery rule

`TEXT_PASS` and `ENGINE_PASS` are independent. Both are required before
Settlement, and Settlement is required before `DELIVERABLE`. A warning may be
accepted with a recorded rationale; an error cannot be waived by Markdown.
