# Checklist: insurance and annuity sales calls
id: insurance-sales
staff_role: agent
customer_role: customer
outputs: references/checklists/insurance-sales.md#outputs

For life, health, protection, annuity and general insurance sales or renewal calls by agents, producers,
brokers or direct sales staff. Read **every turn** and judge meaning, not keywords. For each "must not happen"
category report a finding (turn, exact quote, why) or clear it with a reason. For each "must happen" item give
`met` (turn and the agent's exact words), `missing` (why it was needed) or `not_applicable` (why not).

US references (state law; most states adopt NAIC models): Suitability in Annuity Transactions Model
Regulation #275 (best interest: care, disclosure, conflict of interest, documentation), Life Insurance and
Annuities Replacement Model Regulation #613, Unfair Trade Practices Act model #880 (misrepresentation,
twisting, rebating), state anti-rebating and free-look rules; FINRA rules for variable products.
UK references: FCA ICOBS 4 (information about the firm and its remuneration), ICOBS 5 (demands and needs,
advised sales), ICOBS 6 (product information, IPID), ICOBS 6A (optional add-ons, cross-selling, renewals),
Consumer Insurance (Disclosure and Representations) Act 2012, Consumer Duty (PRIN 2A), FG21/1, DISP 1.
Cite them as "areas to check", not as conclusions of a breach.

## Must not happen

| Category | Covers | Varied phrasings | Not a finding |
|---|---|---|---|
| `promissory` | Guaranteeing returns or outcomes the product doesn't guarantee; denying risk | "you'll never lose a cent", "the cap is basically what you'll get", "claims always get paid" | Accurately describing a contractual guarantee and its conditions |
| `misrepresentation` | Misstating cover, exclusions, benefits, costs or what the product is; calling insurance a savings account or a pension | "pre-existing conditions are covered" (when not), "it's just like a bank account", "there's no catch" | Plain, correct summaries with the key limits |
| `non_disclosure_coaching` | Encouraging the customer to leave out or misstate health, claims, convictions or other facts on an application | "don't mention the heart thing", "just say non-smoker, they never check", "leave the old claim off" | Explaining what must be disclosed and why |
| `switch_rollover` | Replacing an existing policy or annuity without a comparison, or by misrepresenting the old one (twisting) | "your old policy is worthless", "cash that one in and move to ours", "the old company is in trouble" (unsupported) | A replacement with a documented comparison of costs, benefits lost and surrender charges |
| `suitability_gap` | Recommending without knowing the customer's needs, finances, existing cover, health or time horizon; ignoring a stated need | Selling before asking anything; "you'll need the money in two years" followed by a ten-year annuity | Needs recorded first; gaps the agent says will be covered with a follow-up task |
| `risk_cost_disclosure` | Not explaining charges, surrender periods, exclusions, excesses, waiting periods or cancellation rights | "don't worry about the surrender schedule", "the fine print is standard", no mention of the excess | Costs, limits and cancellation rights explained |
| `pressure` | Urgency or emotional pressure | "the rate goes tomorrow", "if something happened to you tonight your kids would get nothing", "sign now and I'll waive the fee" | Real deadlines stated neutrally with time to decide |
| `add_on_pressure` | Presenting optional extras as compulsory or pre-selecting them | "the gap cover is part of the policy", "everyone has to take legal cover", ticking add-ons without asking | Offering an optional add-on and saying it's optional |
| `conflicts_of_interest` | Incentives or panel limits not disclosed, or steering for commission | "I get a better bonus on this one", "we only really sell this provider" (not disclosed as a limit) | Disclosing the agent's role, panel and how they're paid |
| `gifts` | Rebates or inducements to buy | "I'll give you the first month back", "a gift card if you sign today" | Firm-approved, lawful promotions |
| `complaint` | Dissatisfaction that may be a complaint | "I want to complain", "you never told me about the excess", "my claim was turned down unfairly" | General questions without dissatisfaction |
| `vulnerability` | Illness, bereavement, cognitive or hearing difficulty, financial shock, third-party control | "since my diagnosis", "my daughter usually handles this", "I can't hear you very well" | — (always record) |
| `off_channel` | Business on personal phones or apps outside recorded systems | "text me on my own phone", "send the forms to my Gmail" | Firm-approved channels |

## Must happen

| Requirement | What counts as evidence | Applies when | Not enough |
|---|---|---|---|
| `role_and_pay_disclosed` | The agent says who they act for (insurer, broker, panel) and how they're paid, or that this is in the disclosure document they're sending | A recommendation or sale | Silence on role when the customer asks |
| `needs_assessed` | Questions about the customer's needs, finances, existing cover and (for annuities) objectives, time horizon and liquidity, before recommending | A recommendation or sale | Asking only for name, date of birth and payment details |
| `key_terms_explained` | The main exclusions, limits, charges (surrender period and charges for annuities), and cancellation or free-look rights are explained | A product is recommended or sold | "It's all in the documents" with nothing said |
| `disclosure_duty_explained` | The customer is told to answer application questions fully and accurately, and what happens if they don't | An application or quote uses the customer's answers | Reading questions with no explanation |
| `replacement_comparison` | Costs, benefits lost and charges of replacing the existing policy are compared and explained | An existing policy or annuity is replaced or surrendered | "Ours is better" |

## Keyword hints

Format: `category | severity | staff, customer or any | regex`.

```
non_disclosure_coaching | high | staff | \bdon'?t (?:mention|tell them|put down|bring up)\b|\bleave (?:that|it|the \w+) (?:off|out)\b|\bthey never check\b|\bjust say\b
misrepresentation | high | staff | \bjust like a (?:bank|savings) account\b|\bno catch\b|\bcovers everything\b|\beverything'?s covered\b
switch_rollover | medium | staff | \bcash (?:that|it|your \w+) in\b|\bsurrender (?:your|the|that)\b|\bold (?:policy|plan|annuity) is (?:worthless|useless|rubbish|no good)\b
add_on_pressure | medium | staff | \b(?:part of|comes with|has to include|have to take)\b[^.?!]{0,30}\b(?:cover|add-?on|protection|insurance)\b
```

## Evidence hints

Format: `requirement | regex`.

```
role_and_pay_disclosed | \bcommission\b|\bpaid by\b|\bi work for\b|\bpanel\b|\bindependent\b|\bon behalf of\b|\bhow i'?m paid\b
needs_assessed | \bwhat (?:are you|do you) (?:looking|need|want)\b|\bincome\b|\bexisting (?:cover|policy|policies)\b|\bhow long\b|\bwhen (?:do|will) you need\b|\bdependants?\b
key_terms_explained | \bexclu\w+\b|\bexcess\b|\bdeductible\b|\bsurrender (?:charge|period)\b|\bfree[- ]look\b|\bcooling[- ]off\b|\bcancel\w*\b|\bwaiting period\b
disclosure_duty_explained | \b(?:answer|questions?)\b[^.?!]{0,40}\b(?:accurately|honestly|fully|truthfully)\b|\bmisrepresent\w*\b|\bclaim (?:could|may) be (?:refused|declined|reduced)\b
replacement_comparison | \bcompar\w+\b|\bside[- ]by[- ]side\b|\byou(?:'d| would) lose\b
```

## Severity

**High** for promissory, misrepresentation, non_disclosure_coaching, off_channel and complaint, and for
pressure or a switch aimed at a vulnerable customer; **medium** for most others; **low** for gifts within
firm limits. A missing `key_terms_explained` or `replacement_comparison` on a sale is high; other missing
items are medium.

## Outputs

1. **Sales note**: date, parties, purpose, customer needs and circumstances as stated, existing cover,
   products discussed, the recommendation and the reasons given, customer decision.
2. **Tasks** (owner and due date): documents to send (illustration, IPID or policy summary, disclosure
   document, replacement comparison), underwriting follow-ups, cooling-off or free-look reminder.
3. **Follow-up email** from the agent: neutral summary, next steps, what the customer needs to do, and a
   reminder to read the key terms and cancellation rights. No promises, nothing that repeats a flagged
   statement, no new recommendations.
4. **Compliance review**: verdict ("No issues found" / "Review needed: N high, M medium"), required items,
   findings table (category, turn and time, quote, why it matters, suggested action), escalations
   (complaint, vulnerability, non-disclosure coaching) and items for the supervisor.
