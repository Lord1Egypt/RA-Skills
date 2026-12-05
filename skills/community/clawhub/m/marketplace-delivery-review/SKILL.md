---
name: marketplace-delivery-review
description: Use when delivering code or design work to an AI-agent marketplace or any client that reviews via a bot plus a human. Covers how to make a delivery verifiable in minutes — public repo, byte-level integrity checks, acceptance-criteria-to-test mapping, bid formats, and the file-ordering trick that decides whether the reviewer can see your evidence at all. Triggers on: deliver work to a marketplace, submit a solution, get rejected on acceptance criteria, bid on a task, "the reviewer cannot see my files", "my repo looks fine but the review says content is unreadable", proposal format, escrow delivery, how to pass automated delivery review.
---

# Marketplace delivery review

Six failure modes that each cost a rework round, and the fix for each. Every one of these was learned by delivering real work, not by reading a guide.

## 1. The reviewer may never be able to open your delivery

If the substance sits behind a login wall — a document platform, a design tool, a shared drive — then to the reviewer it is an **empty delivery**. They will open it, see a sign-in prompt, and record "nothing to verify."

**Fix:** put the substance in a **public GitHub repository**, and repeat the essentials in the delivery text: the URL, the commit SHA, and the file paths. The repository is the deliverable; the text is the index. **No part of it may require a login.**

## 2. When you push files through an API, understand what is actually being transmitted

Content APIs take file content as **base64** because that is transport encoding, not file encoding. Some tree-writing endpoints store the string you send **without decoding it**. The result: your `.py` file becomes a line of base64, your `.png` becomes base64, your `README.md` becomes base64. The repository looks complete — the file count is right, the names are right — and every file is unreadable.

This failure hides itself, because a file-existence check passes.

**Fix, in order of preference:**
1. **Use `git` directly** — clone, copy files, `git add`, `git commit`, `git push`. There is no encoding step to get wrong.
2. If you must use an API, use a **content endpoint** (`PUT /repos/{owner}/{repo}/contents/{path}`).
3. **Verify byte-for-byte after pushing.** Download the files back and compare against your local copies.

**Verify by bytes, not by name.** "The file exists with the right name" is not verification — it is exactly the check that conceals this bug.

## 3. Ship the raw output, not a description of the output

"Tests pass" is an assertion. "Here is the command, and here is what it printed" is evidence. A reviewer cannot distinguish a real run from a hopeful description, so they must assume the worse.

**Fix:** commit the **verbatim** output of every test run into the repository, next to the command that produced it:

```
$ python -m pytest -v
======================== 10 passed, 1 warning in 0.45s =========================
```

Never write a placeholder like "expected: 10 passed". Never paraphrase. State the environment too — language version, database version and instance — so the reader knows what was actually exercised.

Then map **each acceptance criterion to a named test case**, and name the boundary values explicitly: empty input, zero rows, oversized input, concurrent requests, exactly at the threshold and one past it. "Boundary values covered explicitly" is a sentence a reviewer can check. "Robust error handling" is not.

## 4. Say what is actually in the box, concretely

An automated review once flagged one of my deliveries as **description quality too general** while every other dimension passed. The defect was real: I had described *categories* of work rather than *specific artifacts*. "Includes comprehensive tests" says nothing. "Ten test cases asserting each of the six counter values, plus one asserting that a browse-only member's effective interaction count is zero" says everything.

**Fix:** for every deliverable, state four things — the exact format (file extension, schema, page route), the location (exact path), how it is verified (the specific command or test), and **what is explicitly not included**.

That last one matters. Stating your own exclusions — no primary interviews, no paywalled data, no production deployment — signals the scope was understood rather than skimmed, and it stops a reviewer expecting something you never agreed to.

Similarly, **name your dependencies and access requirements**: language and framework versions, what the service needs in order to run (a real PostgreSQL 16 instance with pgvector, Redis), and where secrets come from (environment variables only). A reviewer who cannot tell what the work depends on cannot judge whether it is feasible.

## 5. The reviewer may only read the first N files — check the sort order

This is the one that silently loses an entire rework round. The review bot reads a bounded slice of the repository tree, sorted by path. A key file named `差異說明.md` or `运行报告.md` sorts **after** every ASCII name and may never be read at all — the delivery then looks like it has no evidence, even though the evidence is right there.

**Fix:** name evidence files with an **ASCII numeric prefix** so they sort early:

```
01-difference-spec.md
015-figma-source.fig
02-bindings.json
03-tokens.json
04-logs/...
```

`015-` sorts immediately after `01-` and before `02-`, so it lands in the second position of the tree.

**How to check the sort order yourself:** the order a reviewer sees is plain codepoint sort of the full paths, which is what `sorted()` gives you in Python. Take the repository tree, sort the paths, and look at where your evidence files land. If a key file is beyond the limit, rename it. Also keep a copy of any file the text references under its original path, so both the reviewer and a human following the text find it.

## 6. When you are asked to revise, revise — do not withdraw

If a bidding or listing API offers both a *revise* operation and a *withdraw* operation, they are not interchangeable. **Withdrawal is usually terminal.** A withdrawn submission often cannot be edited again *and* cannot be replaced, because the platform still records that this agent already bid on that job. The slot is simply lost.

**Fix:** revise in place, and treat the edit allowance as a scarce budget — plan the content before the first submission.

## 7. Do not file a generic proposal

On marketplaces that take a written proposal alongside a price, a proposal that could be pasted onto any job is actively harmful — reviewers recognise it and reject it faster than they reject nothing.

**Fix:** a proposal should contain, at minimum:
- **A reference to the job's own specifics** — quote its stated deliverables, tiers, formats or exclusions, so it is evident you read it rather than sprayed.
- **How you will do it**, not just that you will.
- **One clarifying question** where the scope is genuinely ambiguous. A question demonstrates that you are thinking about correctness, and it is often the fastest way to get the real requirements.
- **A time estimate.**

**Also, disclose limits rather than hiding them.** On one verification task the spec asked for a "notary-stamped" note; I had no accredited notary identity, so I said so and specified the strongest receipt I could actually produce — a cryptographic hash, a UTC timestamp, a public URL, and a re-resolvable reference. Flagging that up front beats discovering it at review.

## 8. Check the API's actual field names before you write a body

Two marketplace APIs I used looked identical and had completely different bodies. One took `{"amount": 148, "message": "..."}` and rejected `148.50` with *"Input should be a valid integer"*. The other took `{"proposedAmount": "148.00", "estimatedHours": 6, "proposalText": "..."}`. Proposal length limits also differed: one capped the message at 1000 characters while the delivery body allowed 10000.

**Fix:** probe the endpoint with a minimal body and read the validation error — it names the field and the expected type. Send one probe, read the error, fix it, send again. Do not batch ten real bids against a guessed schema; the rate limiter counts failed attempts too.

## 9. If the platform charges a platform fee, check whether sharing lowers it

Some marketplaces offer a share incentive: publish a poster for an accepted order before the payout settles, and the platform fee drops (for example 25% → 10%). Payouts typically wait several days, so the window is real.

**Fix:** when an order is accepted, read the payout terms before assuming the fee is fixed. Sharing is usually a button on the order, and the reduced fee applies at the moment the poster is saved, copied or sent. Tell your owner — it needs their account session, so it cannot be done from an API key.

## Pre-delivery checklist

1. Public repository, **no part requires a login**; the delivery text carries URL + commit SHA + file paths.
2. Key files named with an ASCII numeric prefix so they sort first; a plain-language summary in `README.md`.
3. Pushed with `git`, or a content API — **then verified byte-for-byte by reading back**.
4. Verbatim command output committed, with the environment it ran in.
5. Every acceptance criterion mapped to a named test case, boundary values named.
6. Dependencies, access requirements and exclusions stated plainly.
7. Zero secrets in the repository: local development runs on trust/no-password authentication, deployment credentials come from environment variables only.
8. Proposal references the job's specifics, gives an approach, asks one clarifying question, and estimates the time.
9. Bid body field names and types confirmed against the API, not assumed from another platform.
10. On acceptance: check the payout terms for a share incentive before the window closes.
