---
name: remote-job-boards
description: >-
  Use when someone hunting for remote work asks where to look: which remote job
  boards fit their role, region and pay model (full-time, contract, freelance,
  crypto or web3), a short ranked list instead of 40 open tabs, a weekly scan
  routine, and a scam check on a listing, recruiter message or apply link before
  they apply, even if they never say "board" or "scam". Picks from a bundled,
  tagged directory of 40 boards and flags pay-to-hire, fake-cheque, chat-app-only,
  lookalike-domain and wallet-or-script traps. Not for rewriting a resume or
  cover letter (use applicant-kit), judging a resume (use recruiter-lens), an
  application tracker or follow-ups (use application-pilot), career planning or
  salary talks (use career-track). Shortlists and checks only; it never applies,
  messages anyone or submits a form.
version: 0.1.0
metadata:
  openclaw:
    requires:
      anyBins:
        - python3
    homepage: https://skillsmith.tech/
---

# remote-job-boards

Turn "I need a remote job" into a short list of the right boards, a routine
small enough to keep up, and a habit of vetting every listing before applying.
The directory and the scam checklist come from FoxyhitsW
([@FoxyhitsW](https://x.com/FoxyhitsW)), who compiled 40 remote job sites in an
X Article ([post](https://x.com/FoxyhitsW/status/2129129112963043563)). The tags
on each board, the picker and the checker are this skill's own work.

Run the scripts from the skill folder. They need `python3` and nothing else.
`references/boards.json` is the directory. `references/playbook.md` holds the
routine, the manual checks and the answer format. Open
`references/trigger-cases.md` only when tuning this description.

## Ground rules

- **A few boards, not forty.** Give 3 "start here" boards and up to 3 more.
  Listing all 40 is the thing this skill exists to avoid.
- **Say what you could not confirm.** Board tags are our reading of each site
  on 5 Dec 2026, not live data. Boards close, go paid or change. If you can open
  a board, check it still exists and still lists the kind of role; if you
  cannot, say so.
- **Do not claim to have searched.** This skill picks where to look. It does not
  scrape boards or know what is open today. Never invent a job, a salary or a
  company.
- **"No flags found" is not "safe".** The checker reads text and domains only.
  Never tell the user a listing is legitimate. Say what you checked and what is
  still on them.
- **A red flag ends it.** If the checker returns WALK AWAY, say so plainly, name
  the signs, and do not help the user continue the application with that
  listing.
- **No sending.** Do not apply, message a recruiter, submit a form or enter any
  personal data for the user. Hand over the draft or the checklist.
- **Hand off the neighbours.** Resume or cover letter text: `applicant-kit`.
  Resume critique: `recruiter-lens`. Tracking applications: `application-pilot`.
  Career plans and pay talks: `career-track`. Name the skill and stop.

## Procedure

1. **Get the profile.** You need five facts. Ask once for any that is missing,
   and offer a default:
   - role family (`software`, `design`, `marketing`, `support`, `ops`,
     `writing`, `product`, `finance`, or `any`),
   - how they want to work (`fulltime`, `contract`, `freelance`),
   - region they can work from (`us`, `eu`, `uk`, `india`, or `global`),
   - free only, or paid boards too,
   - crypto and web3: `exclude` (default), `include` or `only`.
2. **Pick.** Run
   `python3 scripts/pick_boards.py --role <role> --mode <mode> --region <region> [--free-only] [--crypto include|only] --limit 6`.
   The first three are "start here"; the rest are "add later". Add `--json` if
   you want to post-process. Run `--list-roles` for the known roles. If it finds
   nothing, loosen one filter and say which.
3. **Check the picks.** Open each of the 3 "start here" boards if you can.
   Confirm it is live and has remote roles for the profile. Swap a dead or
   off-target board for the next one. Tell the user which you opened and which
   you took on trust.
4. **Write the plan** using the format in `references/playbook.md`: the 3 start
   boards with one line each on why, the add-later boards, the routine
   (alerts or email lists first, then a short fixed scan), and what to do with
   a listing before applying.
5. **Vet a listing when one comes up.** Save the listing or recruiter message
   to a file, then run
   `python3 scripts/listing_check.py --file listing.txt --company "<name>" --sender <recruiter email> --url <apply link>`.
   Exit code 2 means a red flag. Report the verdict, each finding with its
   quote, then the manual checks in `references/playbook.md` that the script
   cannot do.
6. **Confirm before the user invests time.** Boards, mainly crypto ones, keep
   dead listings up. Tell the user to confirm the role on the company's own
   careers page before applying.

## Pre-send checklist

- [ ] Profile facts were asked or defaulted, and the defaults are stated.
- [ ] No more than 6 boards, with 3 marked "start here".
- [ ] Each board says why it fits and what it costs.
- [ ] You said which boards you opened and which you did not.
- [ ] Any listing check shows the verdict, the quoted evidence and the manual
      checks still open. It never says "safe".
- [ ] Nothing was sent, submitted or applied for.
