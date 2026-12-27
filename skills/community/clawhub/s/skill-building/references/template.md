# SKILL.md template

Copy the block below into `skills/[name]/SKILL.md` and replace every bracketed part. Delete any section that has nothing real to say. An empty "Pitfalls" heading is better removed than filled with generic advice.

The frontmatter follows the [Agent Skills specification](https://agentskills.io/specification). `name` and `description` are required by every agent that reads skills. The name is lowercase with hyphens, matches the folder and stays under 64 characters. Keep angle brackets out of the description, since some loaders reject them.

```markdown
---
name: [skill-name]
description: Use when [the job, in the words the user uses to ask for it, plus symptom triggers]. [What the skill does, in one short sentence].
license: MIT
metadata:
  version: "1.0"
---

# [Title in sentence case]

[Two to four plain sentences. What the job is, what good looks like, and the one idea that makes this skill better than the model's default.]

## When to use

- [Request phrasing 1]
- [Request phrasing 2]
- [Symptom trigger, such as "the agent keeps getting X wrong"]

Covers [the different kinds of case]. Not for [neighbouring job]. Use [other skill] for that.

## Before you start

- [Inputs the agent must gather first, and where they live]
- [Existing records, threads or files it must read in full]

## Steps

1. [Action, with exact commands, fields or thresholds.]
   Check: [how the agent knows it worked, verifiable by someone else].
2. [Action.]
   Check: [...].
3. [Action with outside effects, such as send, publish, spend or delete.]
   Needs the owner's approval unless they have given a standing rule for it.
   Check: [...].

## Done means

[The acceptance condition for the whole job, judged by someone who didn't do the work.]

## Pitfalls

- [Imperative rule], because [reason].
- [Imperative rule], because [reason].

## References

- references/[topic].md holds [what], read it when [when].
```

## Reference file shape

```markdown
# [Topic]

[One line on when to read this file.]

## [Sub-topic]

[Detail, examples, tables, commands.]

## Sources

- [Practitioner or doc], [public link], [what was taken from it].
```

## Filled-in example

A small, invented skill for a common job, to show the level of detail that works.

```markdown
---
name: customer-quote-replies
description: Use when replying to a customer about a quote, a price or a start date. Reads the full history, answers every question in order and leaves a draft for approval.
license: MIT
---

# Customer quote replies

Replies to customers go wrong when the agent answers the last line and misses an earlier question or quotes an old price. Read everything first, write the facts as notes, then write the reply from the notes.

## Steps

1. Read the whole thread and every earlier thread with this customer.
   Check: you can name the last thing they asked and the last price we quoted.
2. Write the facts as notes. What they asked, our answer to each, any number involved.
3. Write the reply from the notes, answering in the order they asked.
   Check: every question in their last email has an answer.
4. Save it as a draft in the same thread. Sending needs the owner's approval.

## Done means

A draft in the right thread that answers everything asked, with numbers that match the latest quote.

## Pitfalls

- Answer a price objection with one concrete comparison, because a general claim gets ignored.
- Quote prices from the latest document only, because threads often carry superseded quotes.
```
