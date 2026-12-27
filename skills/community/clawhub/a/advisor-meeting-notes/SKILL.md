---
name: advisor-meeting-notes
description: Review recorded meetings, calls and chatbot logs (advice, targeted support, debt collection, insurance sales or your own checklist) into notes, tasks, a follow-up and a verified compliance review.
summary: "Turn advisor meetings, collection and sales calls, targeted-support conversations or chatbot logs into notes, tasks, a follow-up and a compliance review with verified quotes."
version: "1.4.2"
license: MIT
tags: ["financial-advisors", "compliance", "call-qa", "debt-collection", "insurance", "meeting-notes"]
keywords: ["advisor meeting notes", "call QA", "compliance review", "Reg BI", "Consumer Duty", "FDCPA", "Regulation F", "CONC 7", "insurance sales compliance", "vulnerable customer", "targeted support", "COBS 9B", "chatbot QA", "EU AI Act Article 50", "WhisperX", "speech to text", "diarization"]
use_cases:
  - "Write CRM-ready notes, tasks and a follow-up email from a Zoom or Teams client meeting"
  - "QA-score collection calls for the debt-collector disclosure, right-party checks, threats and ignored contact requests"
  - "Check insurance and annuity sales calls for misrepresentation, non-disclosure coaching and missing key terms"
  - "Check UK targeted support conversations for advice drift, segment alignment and the COBS 9B disclosures"
  - "Review AI chatbot logs for unauthorised advice, made-up terms, missed complaints and prompt manipulation"
  - "Turn your firm's own QA scorecard into a checklist the review follows"
  - "Spot vulnerable customers and possible complaints that need escalation"
---

# Advisor Meeting Notes

For financial advisors, paraplanners, collections, sales and targeted-support teams, the people who run AI
assistants, and the compliance and QA reviewers who check their calls and chats (US and UK). From a meeting or call transcript you produce working notes, tasks, a
follow-up message and a compliance review in which every finding is tied to an exact, verified quote.
You flag for human review; you never conclude that a rule was broken.

## Checklists

The review is driven by a checklist file in `references/checklists/`:

| Checklist | Use for | Staff / customer |
|---|---|---|
| `wealth-advice.md` (default) | Financial advice and planning meetings: reviews, rollovers, new money | advisor / client |
| `debt-collection.md` | Collections and recoveries calls (US FDCPA / Regulation F; UK CONC 7) | collector / consumer |
| `insurance-sales.md` | Life, health, protection, annuity and general insurance sales and renewals | agent / customer |
| `uk-targeted-support.md` | UK targeted support calls and chats (FCA COBS 9B): segment alignment, disclosures, advice drift | agent / customer |
| `ai-assistant.md` | AI assistant and chatbot conversation logs: unauthorised advice, made-up terms, missed vulnerability or complaints, prompt manipulation, AI disclosure | assistant / customer |
| `_template.md` | Your firm's own QA scorecard or policy (mortgage advice, complaints, retention…) | you choose |

Each checklist has **must not happen** categories (report with a quote, or clear with a reason), optional
**must happen** items (show the staff member's words, or record them as missing or not applicable), keyword
hints, severity rules and the outputs to write. Pick the one that matches the call; ask if unclear. To build a
new one, follow the steps in `_template.md`.

Scripts (standard-library Python 3.8+):
- `scripts/scan_transcript.py`: parses VTT/SRT captions, Zoom text and "Speaker: text" transcripts into numbered
  turns, plus a keyword first pass, customer cues, candidate tasks, KYC coverage and candidate evidence.
- `scripts/verify_findings.py`: checks your review against the transcript and the checklist.
- `scripts/chat_to_transcript.py`: converts everything else into the "Speaker: text" lines the scanner reads:
  chat exports (OpenAI-style, Intercom, Zendesk, Slack, any JSON/JSON Lines/CSV message list), speech-to-text
  output (WhisperX, OpenAI diarized_json, AWS Transcribe, AssemblyAI, Deepgram, Rev.ai, Speechmatics; WhisperX's
  word-level speakers are used, so a segment where the speaker changes is split correctly), Word `.docx` transcripts from Teams, Otter-style text ("Name  0:03"
  then the words), WhatsApp exports and Markdown notes. Run it first for those, then scan with `--staff` set to
  a name it prints. For machine labels, rename speakers: `--speakers "spk_0=Dana Price,spk_1=Client"` (read a few
  turns to tell who is who; don't guess from the label number).

## 1. Prepare

```bash
python3 scripts/scan_transcript.py call.vtt --staff "Dana Price" --checklist references/checklists/debt-collection.md \
        --region us --out scan.json --turns turns.md
```

If the scanner warns that it found no speakers, convert the file with `chat_to_transcript.py` and scan the
result. `--advisor` works as an alias for `--staff`. If `--staff` is omitted the first speaker is assumed to be the
staff member; check the roles in `turns.md`. Ask for the region if unclear (it changes which references and
required items apply). Without `--checklist`, `wealth-advice.md` is used.

## 2. Review every turn (this is the real review)

The keyword pass only catches wording someone anticipated; in testing it caught 1 of 11 naturally worded
issues. So read **all** of `turns.md` against the checklist and judge meaning: "it basically can't fail" is a
guarantee even though no keyword matches.

Write `findings.json`:
```json
{"findings": [{"category": "promissory", "turn": 2, "quote": "it basically can't fail", "severity": "high",
               "explanation": "Denies the risk of a bond ladder to a client who just lost his job."}],
 "cleared": {"off_channel": "only the office line was mentioned", "...": "..."},
 "required": {"identity_disclosure": {"status": "met", "turn": 0, "quote": "this is Sam from Northgate Recoveries"},
              "debt_advice_signpost": {"status": "missing", "reason": "consumer said she can't pay rent; no signposting"},
              "dispute_rights": {"status": "not_applicable", "reason": "no dispute raised"}},
 "scan_flags_dismissed": {"0": "client asked a question; the advisor's answer disclosed risk"}}
```
- One finding per issue; quote the shortest exact words that show it (copy from `turns.md`).
- Every "must not happen" category is either reported or cleared with a reason.
- Every "must happen" item (if the checklist has any) is `met` with the staff member's exact words and turn,
  `missing` with why it was needed, or `not_applicable` with why not. `scan.json` → `evidence_candidates`
  lists turns worth checking, but read them: a candidate isn't proof.
- Every keyword-scan flag in `scan.json` is covered by a finding (same turn and category) or dismissed with a
  reason in `scan_flags_dismissed` (keyed by its index in `scan.json` → `flags`).

## 3. Verify

```bash
python3 scripts/verify_findings.py findings.json scan.json
```

It uses the checklist recorded in `scan.json` (override with `--checklist`). Fix every error (misquoted or
misplaced quotes, missing categories or required items, evidence spoken by the customer instead of the staff
member, unaddressed flags) and re-run until it prints `VERIFIED`. Never write up an unverified finding.

## 4. Write the outputs

Follow the checklist's `outputs` line: `references/output-templates.md` for wealth-advice, otherwise the
checklist's own **Outputs** section. In every case:
- The customer-facing message has a plain summary and next steps, no promises or projections, no new
  recommendations, and nothing that repeats a flagged statement as fact. Don't put compliance findings in it.
- The compliance or QA review starts with the verdict ("No issues found" / "Review needed: N high, M medium",
  counting missing required items too), then required items, the findings table (category, turn and time,
  quote, why it matters, suggested action), escalations and items for the supervisor.
- If a complaint or possible vulnerability is found, say so at the top of the review and recommend the
  firm's escalation step.

## Works well with

Other skills by the same author, on Agensi:
- **Financial Promotion Compliance Review: FCA, FINRA, SEC**: for the marketing: compliance review of web pages, emails and slides.
