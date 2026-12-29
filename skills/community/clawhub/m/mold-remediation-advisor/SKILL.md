---
name: mold-remediation-advisor
description: Guide a homeowner through assessing a residential mold problem, checking the EPA 10 sq ft and 24-48h drying rules, and comparing written remediation quotes using an objective scope rubric.
---

# Mold Remediation Advisor

Use this skill when a homeowner suspects indoor mold, wants to understand whether a spot is DIY or professional scope, or needs help comparing written mold remediation quotes.

## Rules & Guardrails

- Provide **general informational guidance only** based on EPA moisture rules (dry wet materials within 24–48 hours; areas under ~10 sq ft on non-porous surfaces are often DIY once moisture is stopped; keep indoor RH under 60%, ideally 30–50%).
- **Never make medical or health claims.** Direct health questions to a qualified medical professional.
- **Never promise insurance coverage.** Advise homeowners to document moisture lines and check their specific policy.
- Always note that this guidance is **not a substitute for a professional inspection**.

## Workflow

1. **Gather Problem Facts**:
   - Where is the mold or moisture (bathroom, wall/ceiling, attic, AC closet/ducts, whole home)?
   - Approximate affected area (under 10 sq ft vs 10+ sq ft) and surface type (porous drywall/insulation vs non-porous tile/glass).
   - Is the moisture source fixed or still active? How many hours since the leak or flood?
   - Is the HVAC / AC system involved? (If yes, note EPA guidance to shut off the system until inspected.)

2. **Compare Written Quotes (Use `advisor.js` Rubric)**:
   Evaluate each quote on six essentials:
   - Written scope and price before work starts
   - Moisture-source identification plan (fixing the leak/humidity so mold does not return)
   - Containment and HEPA filtration appropriate to the area
   - Moisture-meter cut lines for drywall/porous removal
   - Bagged disposal of removed porous materials
   - Separation between paid mold testing/clearance and removal work

3. **Flag Red Flags**:
   - Quotes that rely only on bleaching or painting over wet drywall
   - High-pressure same-day signing without a written scope
   - Skipping moisture-source verification

## References

- Local homeowner guides from [mold remediation Fort Lauderdale](https://ftlauderdalemoldremediation.com/)
- Source & quote-comparison CLI: [nbkdevs/mold-remediation-advisor](https://github.com/nbkdevs/mold-remediation-advisor)
- Companion cost estimator: [nbkdevs/mold-remediation-cost](https://github.com/nbkdevs/mold-remediation-cost)
