# Evidence: every number this skill quotes

One page, so anyone can check the claims. Nothing here is quoted anywhere
in the skill without its source, date and caveats.

## How common no-shows are

**Dantas et al. 2018, Health Policy** - "No-shows in appointment
scheduling, a systematic literature review", 105 studies. Average
no-show rate about **23%** across specialties, ranging from 13.2% in
Oceania to 43% in Africa. Dental 15-25%, primary care 19%, specialist
10-12%, behavioral health 30-40%. Verified via four agreeing secondary
pages (easyclinic.io, skdul.ai, avaritcall.com, helpware.com) on
2026-11-12. The primary paper was not read for this release, so the
citation says so in the README.

**Kheirkhah et al. 2016, BMC Health Services Research** - **18.8%** mean
across 10 US clinics; average cost **$196 per no-show** (2008 dollars);
gastroenterology 25.7%, audiology 12.6%. Secondary page, morning run.

**Sector split.** Zenoti 2026 beauty benchmark (platform data): salon
no-shows **1-2%**, barbershops/nail/medical spas 4%. A salon-focused page
puts the typical salon at about 3% no-show plus 8% cancelled. The skill
is scoped to clinics, trades and tutors for this reason.

## What cuts them

**Hasvold & Wootton 2011, J Telemed Telecare** - systematic review of 29
studies: reminders cut non-attendance by a weighted mean **34%** of the
baseline rate. Automated reminders 29%, manual phone calls 39%. Verified
via three agreeing secondary pages on 2026-11-12.

**Gurol-Urganci et al., Cochrane 2013** - text reminders raised
attendance from **67.8% to 78.6%**. Trial counts disagree across
secondary sources (7 trials/5,841 patients vs 8 trials/6,615), so the
skill quotes the percentages only, never the trial count.

**Robotham et al., BMJ Open 2016** - meta-analysis of 21 randomised
trials: text reminders **15% no-show vs 21%** without (25% relative
reduction).

**The two strongest predictors.** Dantas 2018: long lead time and a
previous no-show. The risk score is built on exactly these two, plus no
confirmation and no reminder sent.

## The lane, honestly

- Closest skill: `SkillMedev/skills` `skills/no-show-reduction`
  (repo 25 stars, created 2026-07-05) - read in full. A prompt-only
  playbook for a local service business: measure the rate by hand, a
  three-rung reminder ladder with full scripts, confirmation-required vs
  assumed by slot value, deposit rules (4+ tech-hours or ordered
  materials, 10-20% or flat $100), a reschedule-not-cancel script,
  same-day no-show SMS, repeat-offender escalation (2 no-shows =
  confirmation-required permanently, 3 = deposit), monthly re-measure.
  One SKILL.md file, no CLI, no CSV input, no tests, no per-booking
  risk flags, no segment breakdown. The morning "no no-show skill on
  GitHub" check was wrong: it searched repo names only and missed skills
  bundled inside larger repos. The code search for "no-show in:path
  SKILL.md" (28 results) found it.
- Also on GitHub: `Chili-Piper/mcp-assets` `no-show-analyzer`
  (enterprise sales meetings, needs the Chili Piper MCP);
  `CALLE-AI/awesome-phone-call-agents` `no-show-shield` (phone-call
  agents); `samber/dev-event-organizer-skills`
  `event-no-show-management` (events); `hugrowth98/superfounder-os`
  cold-call no-show sub-skill. All adjacent, different audiences.
- Agensi, site search 2026-11-12: no dedicated no-show skill. Nearest:
  "Appointment Keeper" bundle ($39, personal logistics, not business
  no-shows); "AI Sales & Appointment Automation Architect" (a blueprint,
  needs integrations).
- General web: "Salon and Spa Operations" (mcpmarket) does no-show
  RECOVERY sequences for salons; "No-show Killer" (Makani Tech, free n8n
  + Claude workflow, Oct 2026) sends WhatsApp reminders at 24h/2h, needs
  WhatsApp Business API + Anthropic key - a workflow, not a skill. Zavis
  is a SaaS product.

## Figures deliberately NOT used

- **Payment-at-booking anecdote** (one Vancouver builder, ~25% to under
  5%): a single-client story. Not used anywhere.
- **Kitomba salon figures** (one appointment in ten is a cancellation or
  no-show): vendor platform data, no sample size published. Not used as
  a benchmark; the salon split is stated from Zenoti instead.
- **Any vendor ROI claim** about reminder platforms. Not used anywhere.
