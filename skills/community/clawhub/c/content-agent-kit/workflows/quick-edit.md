# Quick edit

Use when the user supplies a draft and wants a better version. No full workspace is required, but facts still matter.

## Steps

1. Save the supplied draft as `before.md` in a scratch folder. Ask for the format, language, channel, and register only if they are unclear. If the user wants the same format and language, use those.
2. Load `skills/not-just-x/SKILL.md` and the language/content references it names. Decide repair, retell, or leave alone.
3. Run a before check when a shell is available:

```text
node skills/not-just-x/scripts/check.mjs --start before.md --mode content
```

4. Write the improved text to `after.md`. Respect format hard limits from `config/formats.json`; if the draft does not follow a kit format, apply the contract by eye and say so.
5. Compare:

```text
node tools/kit.mjs edit before.md after.md --format <format> --mode content
```

6. Undo or explain every changed fact. Remove new slop patterns. If the draft was already good, leave it alone and say so.
7. Do the second pass on `after.md`: stiff sentences, choppy runs, lost warmth, merged paragraphs, register shifts.
8. Run `node tools/spelling.mjs after.md`. Report remaining style findings as questions, not failures.

## If there is no shell

Apply the reference tables in `skills/not-just-x/` by eye and compare facts line by line. Say clearly that automated checks were not run.

## Handoff

Return the improved text first, complete and ready to use. Then at most three one-line notes: a gap, a suspect fact, or a meaning change to approve. Do not include a full list of edits unless asked.
