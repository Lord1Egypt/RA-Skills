# cold-outreach

A Claude skill for B2B cold outreach that gets replies without being spammy: finding and qualifying prospects, writing cold emails and follow-up sequences, LinkedIn messages, handling replies and objections, and staying on the right side of anti-spam and privacy law.

## What's inside

```
cold-outreach/
├── SKILL.md                              # entry point: the brief, routing, core rules
└── references/
    ├── research-and-targeting.md         # ideal customer, triggers, scoring, finding the right person
    ├── writing-cold-emails.md            # structure, subject lines, CTAs, style, final checklist
    ├── sequences.md                      # follow-ups, timing, multi-channel, testing
    ├── handling-replies.md               # sorting replies, objections, booking the next step
    ├── linkedin-and-social.md            # LinkedIn notes and messages, social posts, public mentions
    └── compliance.md                     # CAN-SPAM, GDPR, CASL, India, Australia, deliverability
```

Claude reads `SKILL.md` first and opens only the reference file a task needs.

## Install

**Any agent (skills CLI, listed on [skills.sh](https://skills.sh)):**

```bash
npx skills add aimwear23/cold-outreach
```

**Claude apps (claude.ai / desktop):** download the `cold-outreach.skill` file from Releases (or zip the `cold-outreach` folder), then add it under Settings → Capabilities → Skills.

**Claude Code:** copy the folder into `~/.claude/skills/` (personal) or `.claude/skills/` in a project:

```bash
git clone https://github.com/aimwear23/cold-outreach.git ~/.claude/skills/cold-outreach
```

## Try it

- "Write a cold email to physiotherapy clinics in Bangalore for my online booking tool."
- "Here are 10 companies. Score them and tell me who to contact first."
- "A prospect replied 'we already use Practo'. How should I answer?"
- "Plan a 4-step sequence for HR managers at mid-sized IT firms."

## Principles

The skill is built around honesty: no invented proof, no fake "re:" subjects, a real sender identity, immediate opt-outs, and the user approving and sending every message.

## Disclaimer

This skill gives general guidance, not legal advice. You are responsible for complying with the laws that apply to your outreach.

## License

MIT
