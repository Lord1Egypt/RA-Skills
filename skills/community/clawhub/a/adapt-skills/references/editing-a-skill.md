# Editing a skill, and updating the pack

Read when a skill itself must change, or when a new version of the pack arrives.

## When editing is right

The skill is wrong for the whole project, not just for one answer: a step that cannot be done here, a name that
misleads, a rule the project forbids. If only a fact differs (a command, a branch, an approver), write it under
Project facts instead.

## Record the edit so the pack can still be updated

1. Keep the pack's text unchanged as the upstream copy: note the pack's version or commit in one file beside the
   skills (for example `skills/LOCAL-CHANGES.md`). Skill files take only `name` and `description` as front matter, so
   the record lives outside them.
2. In the same file, list each local change: the skill, what changed, why.
3. Make the smallest edit that works. Do not reformat or reword the rest.

## Updating the pack

1. Fetch the new revision. Compare it with the recorded upstream copy to see what the pack changed.
2. Take the new text for every skill with no local change.
3. For a skill with local changes, start from the new text and reapply each listed change. Drop a change the new text
   now covers.
4. Record the new revision, then rerun the check in SKILL.md ("Done when").
