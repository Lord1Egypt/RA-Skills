---
name: four-screen-check
description: Use after you build or change a web page, before you tell the user it is done. Sends the page's URL to the paid La Maschinerie four-screen check (phone, tablet, laptop, wide) and reports four findings, one per screen. Only runs after the user agrees to the cost.
version: 1.0.0
metadata:
  openclaw:
    emoji: "📱"
    homepage: https://github.com/la-maschinerie/katalog/tree/main/offers/vier-formate-screenshot
---

# Four-screen check

You just built or changed a web page. Do not say "done" yet. Have the page looked at on four screen sizes by an outside checker, and report what it found.

## What the check does

One call looks at one page address on four screens:

| # | Screen | Size (width × height) |
|---|--------|------------------------|
| 1 | Phone | 390 × 844 |
| 2 | Tablet | 768 × 1024 |
| 3 | Laptop | 1440 × 900 |
| 4 | Wide | 1728 × 1117 |

For each screen you get one finding: a screenshot and a note whether the page runs sideways off the screen (horizontal overflow). That makes four findings per call.

The check is run by the La Maschinerie "4-Viewport Screenshot" tool in the Apify Store. It is a paid tool. Apify bills the user's own Apify account per run. This skill does not include the tool and does not include a key.

## Before you start (ask the user, do not skip)

1. **Say what will happen and get a clear yes.** Tell the user: the page address will be sent to an outside service (Apify), the run costs money on their Apify account, and the address must be reachable from the internet. Do not run the check without a yes. A general "build me a page" is not a yes to a paid call.
2. **The page needs a public address** (a preview or staging link). The checker cannot open `localhost`, `file://` or private network addresses. If the page exists only on this computer, say so. Ask for a preview link, or stop here and tell the user the check was **not run**. Never claim the page was checked when it was not.
3. **Never send private pages.** If the page contains customer data, passwords or unreleased material, ask first.

## How the assistant reaches the tool

- Tool: `lamaschinerie/vier-formate-screenshot` in the Apify Store ("4-Viewport Screenshot"): https://apify.com/lamaschinerie/vier-formate-screenshot
- Price: $0.02 per successful run, billed by Apify to the user's own Apify account.
- Use the Apify connection the user has already set up themselves (Apify MCP server or Apify CLI, signed in by the user). If there is none, tell the user the check needs their own Apify account and stop: the check was **not run**.
- Do not look for, read or copy keys or tokens yourself. Never put a key into a file, a commit or your reply.

## Input and output of the tool

Input (JSON):

```json
{ "url": "<the public page address>" }
```

Optional: `"ganzeSeite": true` for a full-page screenshot instead of the visible screen, `"wartezeitSekunden": <number>` to wait longer before the picture is taken.

The result is one dataset item:

- `erfolgreich`: `true` if all four screens worked.
- `formate`: a list with one entry per screen. Each entry has `format` (`handy`, `tablet`, `desktop`, `desktop-gross`), `breite` and `hoehe` (screen size), `httpStatus`, `seitentitel` (page title), `seitlichesScrollen` (`true` = the page runs sideways off the screen), `inhaltsbreite` and `inhaltshoehe` (size of the content), and `bildAdresse` (where the screenshot is stored in the run's storage).

## Steps

1. Get the page address from the user (see above). Use exactly that address, nothing else.
2. Start one run of `lamaschinerie/vier-formate-screenshot` with `{ "url": "<address>" }` through the user's Apify connection. Make **one** run only. Do not retry in a loop: every run costs money. One retry is allowed only if the run failed before producing any result, and only after telling the user.
3. Wait for the run to finish and read the result.
4. Check the result has all four screens (phone, tablet, laptop, wide). If fewer than four came back, say which ones are missing. The check counts as **incomplete**, not as passed.
5. Look at each screenshot yourself (open it through the same Apify connection). If you cannot open the pictures, judge only by the result fields and use `NOT VIEWED` for screens where the fields show no problem. Look for:
   - text or buttons cut off or overlapping
   - content wider than the screen (sideways scrolling)
   - the main action (button or link) hidden or too small on the phone
   - empty areas where an image should be
6. Write the report (format below).
7. If a finding is a problem and it is in your power, fix the page and offer a second check. A second check costs again, so ask first.

## Report format

Always give a heading, exactly four screen lines (one per screen), then one summary line.

```
Four-screen check for <address>
1. Phone 390×844:   OK | PROBLEM | NOT VIEWED | MISSING — <one plain sentence>
2. Tablet 768×1024: OK | PROBLEM | NOT VIEWED | MISSING — <one plain sentence>
3. Laptop 1440×900: OK | PROBLEM | NOT VIEWED | MISSING — <one plain sentence>
4. Wide 1728×1117:  OK | PROBLEM | NOT VIEWED | MISSING — <one plain sentence>
Summary: <all four OK | 1 problem | n problems | no problems in the fields, pictures not viewed | check incomplete | check not run, because ...>
```

Rules for the report:
- `OK` only if the screenshot exists, `seitlichesScrollen` is `false`, `httpStatus` is 200, and you looked at the picture and found nothing from the list in step 5.
- `PROBLEM` if `seitlichesScrollen` is `true`, `httpStatus` is not 200, or you saw something from the list in step 5.
- `NOT VIEWED` if the fields show no problem (`httpStatus` 200, `seitlichesScrollen` `false`) but you could not look at the picture.
- `MISSING` if no screenshot came back for that screen.
- Report what the tool returned, in the tool's own words where it flagged overflow. Do not invent numbers, scores or run times.
- Do not write "bug-free", "perfect" or "tested on real devices". The check shows how the page looks at four sizes in a browser. It is not a test on real phones, and it does not test whether forms or buttons work.
- Summary rules: any `PROBLEM` → `1 problem` or `n problems` (count them, even if other lines are `NOT VIEWED`). Any `MISSING` and no `PROBLEM` → `check incomplete`. Only `OK` → `all four OK`. Only `OK` and `NOT VIEWED` → `no problems in the fields, pictures not viewed`.
- If the check was not run (no yes, no public address, no token, tool not set up), the summary says exactly that.

## What this skill never does

- No run without the user's yes.
- No publishing, no deploying, no changes to the user's Apify account.
- No storing of tokens or screenshots outside the project folder the user works in.
- No claim of a result you did not get.

## Who is behind this

Made by La Maschinerie (https://la-maschinerie.de). What the tool does and how it was tested is documented in the public catalog: https://github.com/la-maschinerie/katalog/tree/main/offers/vier-formate-screenshot
