# Library maintenance

Read this when a skill is getting long, when two skills overlap, or when running a periodic tidy of the whole library.

## Size limits

- The Agent Skills specification recommends keeping SKILL.md under 500 lines and the body under about 5,000 tokens. Aim for well under that, around 80 to 300 lines.
- Agents and tools add their own caps. Some reject a skill file over a character limit or a description over 1,024 characters. Check the limits of the agents you use and treat the smallest one as yours.
- The agent re-reads the whole SKILL.md each time it loads. A skill that has grown to twice its useful length costs twice as much on every job and buries the steps that matter.

When a skill nears the limit, move material out in this order.

1. Worked examples and long samples.
2. Catalogues and lookup tables (error codes, field lists, tool options).
3. Research notes and sources.
4. Settled edge-case lessons that only apply to one branch of the job. Put them in a reference named for that branch and point to it from the step where the branch starts.

Steps, checks, approval gates and the lessons that apply to every run stay in SKILL.md.

## Reference files

- One topic per file, named by the topic (`pricing-rules.md`, `transcripts.md`). Names like `notes.md`, `misc.md` or `update-2.md` tell the agent nothing about when to open them.
- Extend the existing file on a topic before creating a new one.
- Every reference has a one-line pointer in SKILL.md that says what it holds and when to read it. An unreferenced file is never opened.
- Scripts are self-contained, do one thing, and say what they change. The skill gives the exact command to run them.

## Curation routine

Run it monthly, or whenever the library has grown by a handful of skills.

1. List every skill with its description, size and when it was last loaded, if your agent logs that.
   Check: you have a single list to work from.
2. Find overlaps. Two skills whose descriptions could match the same request are candidates to merge. Keep the broader one as the umbrella, move the durable lessons from the narrow one into it (a section or a reference), then archive the narrow one.
   Check: no two remaining descriptions would match the same everyday request.
3. Find contradictions. Search for rules on the same subject across skills (approval, formatting, tool choice). Where two disagree, decide which is right, fix it at its source and delete the other.
   Check: each rule lives in one place.
4. Find dead skills. A skill nothing has loaded in months is either badly described or no longer needed. Rewrite the description and test it, or archive it.
5. Find stale facts. Tool versions, commands, platform limits and prices change. Re-check them against the official source, and for skills built from practitioners, check what those people are doing now.
6. Trim. Apply the size order above to anything past its cap.
7. Record what changed in the library's change log (outside the skills), so a merge can be traced and undone.

Archive instead of deleting where possible. A merged skill's old text is useful if a lesson was missed in the merge. Before merging or rewriting a skill, keep a copy of its current text (version control or the archive), and show the owner the change log entry, since skills change how future jobs run.

## Signs a skill needs work

- The agent loads it and then improvises anyway. A step is missing or doesn't work.
- The agent doesn't load it for a request it should match. The description is wrong.
- The user corrects the same thing twice. The first correction wasn't written in, or was written in the wrong place (the learning-from-corrections skill has the diagnosis).
- Two skills both get loaded for one job and give different instructions. Merge or set the boundary.
- The skill mentions a specific client, date or one-off file. It has been overfitted and needs generalising.
- Every example, source or check comes from one trade, one kind of software or one person's setup, while the name and description promise more. That's overfitting too, and a search for names won't find it. Widen the text or narrow the description.
