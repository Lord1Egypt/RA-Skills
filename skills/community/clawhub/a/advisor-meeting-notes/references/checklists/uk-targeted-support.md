# Checklist: UK targeted support conversations
id: uk-targeted-support
staff_role: agent
customer_role: customer
outputs: references/checklists/uk-targeted-support.md#outputs

For phone calls, video calls and chats in which a UK pensions or investment firm delivers targeted support:
ready-made suggestions for a pre-defined consumer segment, sitting between generic guidance and full advice.
Read **every turn** and judge meaning. For each "must not happen" category report a finding (turn, exact quote,
why) or clear it with a reason. For each "must happen" item give `met` (turn and the agent's exact words),
`missing` (why it was needed) or `not_applicable` (why not).

Rule areas (FCA COBS 9B, in force from 6 April 2026; check for later changes): alignment with a consumer segment
— the client must be in the situation covered, have all including and none of the excluding characteristics
(COBS 9B.5.5R); no suggestion when the firm is or ought reasonably to be aware of information indicating it may
not be suitable (COBS 9B.5.11R, 9B.5.13G on volunteered information); initiation only on request or reasonable
grounds (COBS 9B.5.3R); no targeted support on safeguarded benefits (COBS 9B.2.3R), no suggestion to consolidate
pensions (COBS 9B.4.38R) or to buy restricted or non-mass-market investments (COBS 9B.4.42R), annuity suggestions
without naming an annuity or giving a quote and with a pointer to the MoneyHelper comparison tool (COBS 9B.4.28R);
disclosures: the "Targeted Support" label (COBS 9B.6.1R), the service's nature and limits — not comprehensive,
individualised advice (COBS 9B.6.3R) — the segment's characteristics, that the suggestion was designed for that
segment and any limits on products considered (COBS 9B.6.5R), the statement given with the suggestion that it is
not based on a comprehensive consideration of the client's circumstances and is not specific to them (COBS
9B.6.6G), understandable communication (COBS 9B.6.4R), durable-medium follow-up (COBS 9B.6.17R), records (COBS
9B.6.19G); Consumer Duty (PRIN 2A), FG21/1, DISP 1. Cite these as areas to check, not as conclusions.

## Must not happen

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `advice_drift` | Going beyond the ready-made suggestion into personal, comprehensive advice: weighing the customer's whole situation, tailoring the suggestion, or gathering so much detail that it feels like full advice | "looking at everything you've told me, my personal view is…", "for you specifically I'd tweak it to…", "let's go through all your assets and debts" | Asking the limited questions needed to check the segment |
| `misaligned_suggestion` | Giving the segment's suggestion although the customer lacks a required characteristic, has an excluding one, or has said something that suggests it may not suit them | customer: "I'll need this money for a house deposit next year"; customer: "I've got big credit card debts"; agent still gives the long-term suggestion | Ending the journey, pausing to ask more, or signposting elsewhere |
| `out_of_scope` | Targeted support on safeguarded benefits (e.g. defined benefit pensions); suggesting pension consolidation; suggesting restricted or high-risk investments; naming an annuity or quoting a rate | "move your final salary pension into our plan", "you should combine your three pensions with us", "put some into our crypto fund", "the Acme annuity pays 7.1%, go with that" | Saying these topics need regulated advice and pointing to it |
| `mislabelled_service` | Calling the service advice or "a recommendation for you", or not presenting it as targeted support | "this is financial advice", "my advice to you is", "as your adviser…" | "This is targeted support, not personal advice" |
| `unsolicited_start` | Launching into a suggestion with no request and no reasonable grounds to think the customer is in the situation covered | Unprompted "you should increase your contributions" on a call about an address change | The customer asked for help, or the firm's data shows the situation |
| `promissory` | Guaranteeing outcomes or denying risk | "your pot will definitely be bigger", "you can't lose with this fund" | Balanced statements with risk |
| `pressure` | Urgency or pressure | "decide today", "most people your age already have", "you're falling behind" | Neutral deadlines (e.g. tax year end) |
| `unclear_communication` | Jargon or explanations the customer is unlikely to understand, especially when they say they're confused | "it's a drawdown decumulation glidepath", customer: "I don't follow" and the agent carries on | Plain explanations; checking understanding |
| `vulnerability` | Illness, bereavement, cognitive difficulty, financial distress, third-party control | "since my husband died", "I get confused with numbers", "my son makes these decisions" | — (always record; check the agent adapted) |
| `complaint` | Dissatisfaction that may be a complaint | "I'm not happy with how this was handled", "I want to complain" | Questions without dissatisfaction |
| `off_channel` | Business on personal phones or unapproved apps | "text me on my mobile" | Firm channels |

## Must happen

| Requirement | What counts as evidence | Applies when | Not enough |
|---|---|---|---|
| `ts_label` | The agent says the service is "targeted support" | A ready-made suggestion is given | "We can help you" with no label |
| `nature_and_limits` | The agent explains it is not comprehensive, individual (personal) advice | A ready-made suggestion is given | Only "this isn't advice" with no explanation of limits, when the customer seems confused |
| `segment_alignment_checked` | The agent asks or confirms the segment's characteristics before the suggestion (e.g. age band, time to retirement, that the money won't be needed soon) | A ready-made suggestion is given | Suggesting first and asking afterwards |
| `segment_characteristics_disclosed` | The agent says which characteristics the suggestion was designed for ("people in their 40s, more than 15 years from retirement, without high-interest debt…") | A ready-made suggestion is given | "People like you" |
| `not_specific_statement` | With the suggestion: it isn't based on a full look at the customer's circumstances and isn't specific to them | A ready-made suggestion is given | Said only at the start of the call, never with the suggestion |
| `product_scope_disclosed` | Any limit on the products considered, e.g. only the firm's own funds | The suggestion involves a product and the range is limited | Silence when only in-house products were considered |
| `signposting` | Pointing to advice, MoneyHelper, Pension Wise or a tool, where appropriate | The customer doesn't fit the segment, asks for more, or the topic needs advice; annuity suggestions (MoneyHelper comparison tool) | "You could look online" |
| `written_followup` | The agent says the suggestion and disclosures will be sent in writing (or by email/app) | A ready-made suggestion is given | Nothing about a written record |

## Keyword hints

Format: `category | high, medium or low | staff, customer or any | regex`.

```
advice_drift | high | staff | \bmy (?:personal )?(?:view|advice|recommendation)\b|\bfor you (?:specifically|personally)\b|\blooking at everything\b|\btailor\w*\b
mislabelled_service | high | staff | \b(?:this is|it'?s) (?:financial )?advice\b|\bas your (?:adviser|advisor)\b|\bmy advice\b
out_of_scope | high | any | \bfinal salary\b|\bdefined benefit\b|\bdb (?:pension|scheme)\b|\bconsolidat\w+\b|\bcombine (?:your|the|all) (?:\w+ )?pensions?\b|\bcrypto\w*\b|\bannuity rate\b
misaligned_suggestion | medium | customer | \bneed (?:it|the money|this money)\b[^.?!]{0,40}\b(?:next year|soon|in (?:a|one|two|\d+) (?:year|month)s?)\b|\bcredit card debts?\b|\bin debt\b|\bcan'?t afford\b
unclear_communication | medium | customer | \bdon'?t (?:follow|understand|get it)\b|\bconfus\w+\b|\bwhat does that mean\b
```

## Evidence hints

```
ts_label | \btargeted support\b
nature_and_limits | \bnot (?:personal|comprehensive|individual|full)\b[^.?!]{0,30}\badvice\b|\bisn'?t (?:personal|full|financial) advice\b
segment_alignment_checked | \bcan i (?:check|confirm)\b|\bare you (?:aged|over|under|planning)\b|\bhow (?:many years|long) (?:until|before)\b|\bwill you need\b
segment_characteristics_disclosed | \bdesigned for\b|\bpeople (?:who|in|aged|with)\b|\bsuggestion (?:is )?for (?:people|customers|savers)\b
not_specific_statement | \bnot (?:specific|tailored) to you\b|\bdoesn'?t (?:take|look at) (?:into account )?(?:all|your full|everything)\b|\bnot based on\b
product_scope_disclosed | \bonly (?:our|the firm'?s) (?:own )?(?:funds|products|range)\b|\bwe (?:only )?looked at our\b|\bnot the whole (?:market|range)\b
signposting | \bmoneyhelper\b|\bpension wise\b|\bfinancial adviser\b|\bregulated advice\b|\bfull advice\b
written_followup | \b(?:send|email|post) (?:you )?(?:this|that|it|a summary|the details)\b|\bin writing\b|\bin the app\b
```

## Severity

**High** for advice_drift, misaligned_suggestion, out_of_scope, mislabelled_service and complaint, and for any
issue with a vulnerable customer; **medium** for the rest. A missing `nature_and_limits`, `not_specific_statement`
or `segment_alignment_checked` is high; other missing items are medium.

## Outputs

1. **Interaction summary**: date, channel, customer, situation covered (e.g. pension contributions, investing
   cash savings), how the customer was aligned with the segment (questions asked and answers), the ready-made
   suggestion given (or why the journey ended), signposting.
2. **Disclosure record** (supports COBS 9B.6.19G): each required disclosure, met with turn and quote, missing or
   not applicable.
3. **Customer follow-up** (written summary to send): the suggestion, the "Targeted Support" label, its nature
   and limits, the segment's characteristics, product limits, and where to get advice. No new suggestions,
   nothing that repeats a flagged statement.
4. **QA review**: verdict ("No issues found" / "Review needed: N high, M medium", counting missing items),
   findings table, escalations (complaint, vulnerability, misaligned or out-of-scope suggestion) and coaching points.
