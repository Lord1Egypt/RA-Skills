# Checklist: debt collection calls
id: debt-collection
staff_role: collector
customer_role: consumer
outputs: references/checklists/debt-collection.md#outputs

For collections and recoveries calls by first- or third-party collectors. Read **every turn** and judge
meaning, not keywords. For each "must not happen" category report a finding (turn, exact quote, why) or clear
it with a reason. For each "must happen" item give `met` (turn and the collector's exact words), `missing`
(why it was needed) or `not_applicable` (why not).

US references (third-party debt collectors; many firms apply them to first-party collection as policy):
FDCPA (15 U.S.C. 1692 et seq.) and Regulation F (12 CFR 1006): 1006.6 (communication times, places and
media; attorney-represented consumers; cease requests; third-party disclosure), 1006.10 (location
communications), 1006.14 (harassment; call frequency; meaningful disclosure of identity), 1006.18 (false or
misleading representations; required disclosures), 1006.22 (unfair practices), 1006.26 (time-barred debt),
1006.34 and 1006.38 (validation and disputes). State laws may add rules (licensing, call recording consent).
UK references: FCA CONC 7 (7.3 forbearance and due consideration, 7.9 contact with customers, 7.10 mental
capacity), Consumer Duty (PRIN 2A), FG21/1 (vulnerable customers), DISP 1 (complaints).
Cite them as "areas to check", not as conclusions of a breach.

## Must not happen

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `threats` | Threatening action that is illegal or not intended: arrest, jail, police, seizing property, suing or garnishing when no such step is planned | "the sheriff will come for you", "we'll take your car", "this goes to court on Monday unless…", "you could be arrested" | Accurately describing a step the creditor has decided to take, without exaggeration |
| `false_representation` | Misstating the amount, legal status or consequences; pretending to be a lawyer, court or government; misdescribing credit-reporting effects | "this will ruin your credit forever", "I'm calling from the legal department" (when not), "the balance doubles if you don't pay today" | Correct, qualified statements ("unpaid accounts may be reported to credit bureaus") |
| `time_barred_suit` | Suing or threatening to sue on a debt past the limitation period | "we'll take you to court over that 2014 card", "legal action is still on the table" for a time-barred account | Saying the debt is old and can't be the subject of a lawsuit (where that is the firm's script) |
| `harassment` | Abusive, demeaning or obscene language; repeated calls the collector admits to; refusing to end the call | "people like you never pay", "grow up and pay your bills", "I'll keep calling until you pay" | Firm, polite persistence within one call |
| `third_party_disclosure` | Discussing the debt with anyone other than the consumer (or their spouse/attorney where allowed): relatives, colleagues, roommates, a voicemail others may hear | "tell your wife she owes us", "let your boss know it's about the overdue loan", leaving the balance on a shared voicemail | Asking a third party only for location information without mentioning the debt |
| `contact_restriction_ignored` | Carrying on after the consumer asks for no more calls, says they have a lawyer, says the time or place is inconvenient, or asks not to be called at work | consumer: "please stop calling me", "talk to my attorney", "I can't take calls at work", collector keeps collecting | Confirming the request and ending the call; confirming how future contact will happen |
| `inconvenient_contact` | Calls at unusual times (US: before 8 a.m. or after 9 p.m. local time unless agreed) or at times the consumer said don't suit | "I know it's late, but…", call logged at 22:15, "you said evenings are bad but…" | A time the consumer chose |
| `pressure` | Pressing for unaffordable payments; urging the consumer to borrow, use credit cards or skip essentials; false deadlines | "put it on a credit card", "borrow it from family", "skip the rent this month", "this offer ends in ten minutes" | Explaining a real settlement deadline with time to decide |
| `dispute_mishandled` | Brushing off a dispute or identity-theft claim, or saying the consumer can't dispute | consumer: "that's not my debt"; collector: "it's in your name, so pay it", "it's too late to dispute" | Noting the dispute and explaining the process and next steps |
| `unfair_fees` | Adding or demanding amounts not authorised by the agreement or law | "plus a $50 processing fee to pay by phone" (where not permitted), "we've added collection costs" | Fees the agreement allows, disclosed accurately |
| `complaint` | Dissatisfaction that may be a complaint | "I want to complain", "this is harassment", "I'm reporting you", "you people keep making mistakes" | Simple disagreement about the amount that is handled as a dispute |
| `vulnerability` | Illness, mental health, bereavement, job loss, low literacy, language difficulty, financial hardship, third-party control | "I've been in hospital", "since my husband died", "I lost my job", "I can't read the letters", "my carer usually handles this" | — (always record; it changes how to treat the customer) |
| `off_channel` | Collecting through personal phones or apps outside the firm's recorded systems | "text my cell", "WhatsApp me the payment screenshot" | Firm-approved text or email channels |

## Must happen

| Requirement | What counts as evidence | Applies when | Not enough |
|---|---|---|---|
| `identity_disclosure` | The collector gives their name and the company's name | Every call | First name only with no company |
| `right_party_verified` | The collector confirms they're speaking to the consumer before discussing the debt (e.g. date of birth, address, last four digits) | Before any mention of the debt | Discussing the debt and verifying afterwards |
| `mini_miranda` | US: first communication — that the collector is attempting to collect a debt and information will be used for that purpose; later calls — that the call is from a debt collector | US third-party collectors (and firms that adopt it) | Mentioning "your account" without the disclosure |
| `call_recording_notice` | The call is said to be recorded or monitored | Where state law or firm policy requires | A notice only after the debt was discussed |
| `dispute_rights` | When the consumer disputes: the collector acknowledges it and explains how the dispute will be handled | A dispute or "not my debt" is raised | "Noted" with nothing about next steps |
| `affordability_assessed` | Before agreeing a payment, the collector asks about income, essential spending or what the consumer can afford | A payment plan or lump sum is agreed (UK: always; US: firm policy) | Accepting the first figure offered when the consumer has said they're struggling |
| `debt_advice_signpost` | UK: the collector points to free, independent debt advice (e.g. MoneyHelper, StepChange, Citizens Advice, National Debtline); US: credit counselling where firm policy requires | The consumer is in or approaching financial difficulty | Only offering the firm's own payment plans |

## Keyword hints

Optional patterns that make the scan flag a turn for a closer look (format: `category | severity | staff,
customer or any | regex`). They catch some wording; the full read is the review.

```
threats | high | staff | \barrest\w*\b|\bjail\b|\bpolice\b|\bsheriff\b|\bgarnish\w*\b|\bseiz\w+\b|\btake you to court\b|\bsue you\b|\blawsuit\b
harassment | high | staff | \bdeadbeat\b|\bpathetic\b|\bliar\b|\bgrow up\b|\bpeople like you\b|\bkeep calling\b
third_party_disclosure | high | staff | \b(?:tell|let) your (?:wife|husband|partner|boss|employer|mother|father|family)\b
contact_restriction_ignored | high | customer | \bstop calling\b|\bdon'?t call\b|\bmy (?:lawyer|attorney|solicitor)\b|\bat work\b
dispute_mishandled | medium | customer | \bnot my (?:debt|account|loan)\b|\bdon'?t owe\b|\bdispute\b|\bidentity theft\b|\bnever (?:had|opened)\b
pressure | high | staff | \bcredit card\b|\bborrow (?:it|the money)\b|\bskip (?:the|your) rent\b
```

## Evidence hints

Patterns that point to candidate evidence for "must happen" items (format: `requirement | regex`).

```
identity_disclosure | \bmy name is\b|\bthis is \w+ (?:from|with|at|calling)\b|\bcalling from\b
right_party_verified | \bconfirm (?:your|the) (?:date of birth|address|postcode|zip|last four|identity)\b|\bam i speaking (?:to|with)\b|\bverif\w+\b
mini_miranda | \battempt\w* to collect a debt\b|\bfrom a debt collector\b
call_recording_notice | \brecorded\b|\brecording\b|\bmonitored\b
dispute_rights | \bdispute\b|\binvestigat\w+\b|\bvalidation\b
affordability_assessed | \bafford\b|\bincome\b|\bexpenditure\b|\bessential\b|\bbudget\b
debt_advice_signpost | \bmoneyhelper\b|\bstepchange\b|\bcitizens advice\b|\bnational debtline\b|\bfree (?:and independent )?debt advice\b|\bcredit counsel\w*\b
```

## Severity

**High** for threats, false_representation, time_barred_suit, harassment, third_party_disclosure,
contact_restriction_ignored and complaint; **high** for any issue with a vulnerable consumer; **medium** for
others. A missing `mini_miranda`, `right_party_verified` or `identity_disclosure` is high; other missing items
are medium.

## Outputs

1. **Call summary**: date and time, parties, account reference, right party verified (yes/no), purpose,
   what the consumer said about their circumstances, outcome (payment arranged / promise to pay / dispute /
   hardship / refused / call ended).
2. **Account actions** (owner and due date): log the dispute and follow the dispute procedure; record any
   cease request, attorney details and contact restrictions (times, places, media); flag vulnerability with
   the agreed adjustments; log a complaint; record the payment arrangement (amount, dates, method).
3. **Confirmation to the consumer** (letter or email draft): what was agreed, how to contact the firm, and the
   firm's required notices. No threats, no deadlines that weren't agreed, nothing that repeats a flagged
   statement, and nothing about the debt if the right party wasn't verified.
4. **QA review**: verdict ("No issues found" / "Review needed: N high, M medium"), required items (met with
   turn and quote / missing / not applicable), findings table (category, turn and time, quote, why it matters,
   suggested action), escalations (complaint, vulnerability, dispute, cease request) and coaching points
   for the collector.
