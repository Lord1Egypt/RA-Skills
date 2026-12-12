# Research basis

This file explains where each rule in `SKILL.md` comes from, and what the sources do **not** say, so the agent does not overstate them.

All sources below are published, peer-reviewed or formal technical reports. None of them was written about large language models; they study human interaction with automation in general (aviation, process control, decision aids). Their findings are used here because the human side of the problem — monitoring, trust, skill fade, over-reliance — is the same whatever the automation is.

---

## 1. Levels of automation

**Sheridan, T. B., & Verplank, W. L. (1978).** _Human and computer control of undersea teleoperators._ Technical report, Man-Machine Systems Laboratory, Massachusetts Institute of Technology, Cambridge, MA.

- Introduced a 10-point scale describing how decisions and actions are divided between a human and a computer, from the human doing everything to the computer acting without regard to the human.
- The commonly cited wording of the 10 levels is the version tabulated in Parasuraman, Sheridan & Wickens (2000), below. `SKILL.md` paraphrases that table.

Used for: the 10-level table and the plain names in `SKILL.md`.

Does not say: which level is right for any particular business task. The "typical agent setting" column in `SKILL.md` is this skill's mapping, not the authors'.

---

## 2. Types and levels: the four stages

**Parasuraman, R., Sheridan, T. B., & Wickens, C. D. (2000).** A model for types and levels of human interaction with automation. _IEEE Transactions on Systems, Man, and Cybernetics — Part A: Systems and Humans, 30_(3), 286–297.

- Proposed that automation can be applied to four broad functions — information acquisition, information analysis, decision and action selection, and action implementation — each at its own level.
- Proposed evaluating a chosen level by its consequences for human performance (mental workload, situation awareness, complacency, skill degradation) and by automation reliability and the costs of decision/action outcomes.
- Advised more caution about high levels of automation for decision selection where outcomes are risky and the automation is not perfectly reliable.

Used for: setting levels per stage (A–D) and the principle that stages C and D carry the risk.

Does not say: the specific caps in the `SKILL.md` tables. Those are this skill's defaults, derived from the paper's reasoning about risk and reliability.

---

## 3. Ironies of automation

**Bainbridge, L. (1983).** Ironies of automation. _Automatica, 19_(6), 775–779.

Key points relevant here:

- Designers tend to automate what is easy to automate and leave the human with the leftover tasks, including the hardest: handling abnormal situations.
- Monitoring a mostly reliable system for rare faults is a task humans do poorly; the paper draws on classic vigilance research (e.g. Mackworth's studies on the decline of attention during prolonged monitoring).
- Manual and cognitive skills deteriorate when not used, so the operator who must take over during a failure may be less able to do so precisely because automation has removed their practice.
- Suggested mitigations include giving operators regular hands-on practice and designing displays and alarms that support the human's understanding.

Used for: Step 6 of the procedure (designing the human's job: what the reviewer sees, workload, skill retention, alerts instead of passive watching).

Does not say: anything about AI agents specifically, nor give numeric thresholds for review frequency. The schedule for manual practice is left to the business.

Related classic source on vigilance: **Mackworth, N. H. (1948).** The breakdown of vigilance during prolonged visual search. _Quarterly Journal of Experimental Psychology, 1_(1), 6–21.

---

## 4. Misuse, disuse and calibrated trust

**Parasuraman, R., & Riley, V. (1997).** Humans and automation: Use, misuse, disuse, abuse. _Human Factors, 39_(2), 230–253.

- **Misuse**: over-reliance on automation (e.g. failing to monitor it, complacency).
- **Disuse**: under-use, often after false alarms or a loss of trust.
- **Abuse**: automating functions without due regard for the consequences for human performance.

**Lee, J. D., & See, K. A. (2004).** Trust in automation: Designing for appropriate reliance. _Human Factors, 46_(1), 50–80.

- Argues that the goal is trust **calibrated** to the automation's actual capability — neither too much nor too little.

Used for: the evidence-based promotion path (trust should follow measured reliability), the demotion triggers, and the "more autonomy is not the goal" principle.

---

## 5. Automation bias

**Skitka, L. J., Mosier, K. L., & Burdick, M. (1999).** Does automation bias decision-making? _International Journal of Human-Computer Studies, 51_(5), 991–1006.

- Found that people working with an automated aid made errors of **omission** (missing problems the aid did not flag) and **commission** (following the aid's wrong advice even when other information contradicted it).

Used for: the verifiability (V3) adjustment and the "rubber-stamp signals" in Step 6 — an approval step is only protective if the reviewer can and does check independently.

Does not say: what approval rate or review time indicates rubber-stamping. `SKILL.md` names those as signals to investigate, not thresholds.

---

## 6. The rule of three

**Hanley, J. A., & Lippman-Hand, A. (1983).** If nothing goes wrong, is everything all right? Interpreting zero numerators. _JAMA, 249_(13), 1743–1745.

- If an event has not occurred in **n** independent trials, an approximate one-sided 95% upper confidence bound for its true rate is **3/n**.
- Derivation: the probability of zero events in n trials at rate p is (1 − p)^n. Setting this to 0.05 gives p ≈ −ln(0.05)/n ≈ 3.0/n (a good approximation when n is reasonably large, roughly 30 or more).

Used for: Step 4 (evidence threshold) and its table.

Limits:

- Assumes trials are independent and representative of real use. Easy-case-only trials make the bound meaningless.
- Applies only when **zero** errors are observed. With one or more errors, use a binomial confidence interval such as the Wilson score interval: **Wilson, E. B. (1927).** Probable inference, the law of succession, and statistical inference. _Journal of the American Statistical Association, 22_(158), 209–212.

---

## What is this skill's own synthesis (not from the sources)

To be transparent, these parts are practical design choices made for this skill:

- The S / R / V / E rating scales and their wording.
- "Risk class = the higher of S and R".
- The default caps by risk class and by evidence.
- The "never without approval" list.
- The runtime mode for agents.
- The evidence path order (shadow → approve → veto/notify → higher).
- Treating a change of model, tools or prompts as resetting evidence (a direct application of calibrated trust: evidence describes the configuration that produced it).

They are deliberately conservative. A business may adjust them, ideally recording why.
