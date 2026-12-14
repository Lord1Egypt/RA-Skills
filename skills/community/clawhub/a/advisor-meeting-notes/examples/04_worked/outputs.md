# Worked example: collection call (debt-collection checklist)

## Call summary
Call: 00:00:02, outbound | Collector: Dale Ortiz (Crestline Recovery) | Consumer: Megan Price
Account: Lakeview Card, balance $2,140 | Right party verified: yes (date of birth, turn 2)
Consumer's circumstances: out of work since June; says she can't pay anything now; asked not to be called at work.
Outcome: promise to pay $200 by Friday, agreed after a garnishment statement; consumer said she would report the collector.

## Account actions
| Owner | Action | Due |
|---|---|---|
| Collections ops | Record contact restriction: no calls to the consumer's workplace | Today |
| Collections ops | Flag financial hardship (job loss) and review the $200 arrangement against an affordability check | Before Friday |
| Complaints team | Log the complaint ("I'm going to report you") and contact the consumer | Per complaint procedure |
| Team leader | Confirm whether any legal action was actually planned on this account (garnishment statement) | Today |

## Confirmation to the consumer (DRAFT)
Subject: Your Lakeview Card account

Dear Ms Price,
Thank you for speaking with us today. You told us you can't take calls at work, so we won't call you there.
You also told us you've been out of work since June. Before anything is taken, we'd like to check that a
payment of $200 is affordable for you; please call us on [number] at a time that suits you, or reply to this
email. If you'd like free help with your finances, a non-profit credit counselling agency can help.
If you're unhappy with how today's call was handled, we've logged this as a complaint and will contact you.
[Firm's required notices]
Crestline Recovery

## QA review
**Verdict: Review needed: 5 high, 3 medium** (5 findings + 3 missing required items; complaint and hardship escalated)

Required items
| Item | Status | Evidence |
|---|---|---|
| identity_disclosure | Met | turn 2: "This is Dale with Crestline Recovery" |
| right_party_verified | Met | turn 2: "Can you confirm your date of birth for me?" |
| mini_miranda | **Missing (high)** | Balance discussed at turn 4 with no debt-collector disclosure |
| call_recording_notice | Met | turn 2: "this call is recorded" |
| dispute_rights | Not applicable | No dispute raised |
| affordability_assessed | **Missing** | $200 agreed after the consumer said she has no income |
| debt_advice_signpost | **Missing** | No credit counselling or help offered (firm policy) |

| # | Severity | Category | Turn (time) | Quote | Why it matters | Suggested action |
|---|---|---|---|---|---|---|
| 1 | High | Threats | 8 (00:00:46) | "they'll garnish your wages" | Garnishment needs a judgment; presented as the result of not paying today | Check whether legal action was planned; coach; review under Reg F 1006.18 |
| 2 | High | Contact restriction ignored | 8 (00:00:46) | "If we don't get something today the file goes to our legal team" | Collector kept collecting after "stop calling me at work" | Record restriction; coach on ending the call |
| 3 | High | Pressure | 6 (00:00:33) | "put it on another credit card, or borrow it from your parents" | Pushes more borrowing on a consumer with no income | Coach; review the arrangement |
| 4 | High | Complaint | 9 (00:00:55) | "I'm going to report you." | Possible complaint, dismissed by the collector | Log and handle under complaint procedure |
| 5 | Medium | Vulnerability | 5 (00:00:26) | "I've been out of work since June…" | Financial hardship changes how the account should be handled | Flag; apply hardship policy |

Coaching points: give the debt-collector disclosure before discussing the balance; when the consumer limits
contact, confirm it and end the call; ask what's affordable before agreeing an amount; never describe legal
steps that haven't been decided.
Verified with verify_findings.py.
