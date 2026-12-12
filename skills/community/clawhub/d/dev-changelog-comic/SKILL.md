---
name: dev-changelog-comic
description: Turn any git commit log, GitHub Pull Request, bug postmortem, system architecture concept, or product release note into a punchy 4-panel Build-in-Public comic strip for X, Xiaohongshu, Reddit, or docs. Use whenever a developer wants visual release notes, launch comics, or relatable engineering strips from their codebase — works 100% offline for script/storyboard drafting.
---

# Dev Changelog & Tech Explainer 4-Panel Comic Contract

Nobody reads a 40-bullet `CHANGELOG.md` on social media — everybody stops scrolling for a sharp 4-panel engineering comic. This skill turns raw `git log`, PR diffs, bug postmortems, or architecture diagrams inside your repo into a **4-panel strip** with real developer humor and zero cringe corporate copy.

---

## 1. Extract the Real Conflict From Your Repo (Never Invent Generic Jokes)

Before drafting a single panel, pull real facts from the current workspace:

```bash
# Recent commits / release summary
git log --oneline -n 15

# Or inspect a specific PR
gh pr view <number> --json title,body,additions,deletions,files
```

Identify **one concrete tension** (never cram 5 features into 1 strip):
- **The Pain Before**: What actually broke, lagged, or annoyed users?
- **The "Aha" Fix**: What single commit, deletion, or trick solved it?
- **The Honest Punchline**: The relatable developer irony (e.g. *deleted 400 lines of config*, *3 lines fixed a 3-day bug*, *users immediately did the one thing we didn't test*).

---

## 2. Pick One of 4 Proven Dev-Comic Archetypes

| Archetype | Best Input | 4-Panel Rhythm |
|---|---|---|
| **A. The Before / After Relief** | Feature ship, UX simplification, latency cut | P1: Painful old ritual → P2: Frustrated face / stack of steps → P3: 1-line fix / deletion → P4: Calm smug victory + subtle twist |
| **B. The 2 AM Bug Postmortem** | Incident fix, race condition, typo bug | P1: Confident "shipping small tweak" → P2: Alerts exploding / mysterious symptom → P3: Zoom-in on absurd 1-char root cause → P4: Thousand-yard stare + `git commit -m "fix"` |
| **C. Jargon-to-Physical Metaphor** | Architecture explainer (cache, queue, OAuth, MCP vs Skill) | P1: Abstract concept named by Dev A → P2: Dev B translates into ridiculous physical object → P3: Visual proof of how it works → P4: Instant "ohhh!" punchline |
| **D. Build-in-Public Diary** | Indie launch, first paying user, zero-traffic debugging | P1: Builder polishes feature for 3 days → P2: Launches proudly → P3: Unexpected real user behavior → P4: Builder adapts on the spot |

---

## 3. Technical-to-Visual Metaphor Dictionary (Kill "Person Sitting at Laptop" Boredom)

**Never draw 4 panels of the same person staring at a glowing monitor.** Translate code mechanics into physical, readable visuals:

| Engineering Concept | Weak Visual (Avoid) | Strong Comic Visual (Use) |
|---|---|---|
| **Eliminating config boilerplate** | Text editor with JSON | Tossing a towering stack of tangled cables out the window; plugging in 1 single glowing cord |
| **Memory leak / OOM** | Red error terminal | A tiny cute mascot quietly inflating until it fills the entire office |
| **Race condition** | Two async lines | Two identical chefs trying to grab the exact same frying pan simultaneously |
| **Cache hit vs cold start** | Benchmark bar chart | Barista handing coffee before you finish saying "latte" vs grinding beans from scratch in the rain |
| **MCP schema tax vs Skill-First** | Diagram boxes | Carrying a 50kg backpack of every tool in the shop vs grabbing one sticky note only when needed |
| **Surgical bug fix** | Diff screenshot | Jeweler fixing one tiny gear with tweezers while the rest of the clock keeps ticking |

---

## 4. The 4-Panel Beat Formula (Strict Word Budget)

- **Panel 1 — Hook / Status Quo** (Wide or Medium): Establish the recognizable dev pain in **<= 10 words** (or **<= 18 Chinese chars**).
- **Panel 2 — Escalation** (Medium / Tighter): Show the absurdity or consequence visually.
- **Panel 3 — The Turn / Discovery** (Close-up / Insert): Spotlight the 1-line command, diff, or unexpected reveal.
- **Panel 4 — Punchline / Payoff** (Pullback or Deadpan Close-up): Land the emotional payoff in **<= 12 words** — leave 30% of the joke in the character's expression, not the text.

### Style Presets That Perform Best on X / Xiaohongshu / Reddit
- **Cozy Indie Ink (`warm editorial cel-shading`)**: Warm paper grain, expressive mascot or developer avatar, thick clean ink lines — high save rate on Xiaohongshu & X.
- **Crisp Tech Manga (`clean modern webtoon`)**: High-contrast panel gutters, clear bold speech bubbles, subtle terminal accent glow (`#6D4AFF` / `#10B981`).
- **Retro Print Zine (`risograph 2-tone`)**: Cream background + deep navy ink + vermilion accent — stands out immediately in developer feeds.

---

## 5. Verification Checklist
- [ ] Exactly **one** core engineering insight or release story (not a laundry list of 6 features).
- [ ] At most **1 panel** shows a bare computer screen; at least 2 panels use physical/character visuals.
- [ ] Every speech bubble is `<= 12 EN words` / `<= 20 CJK chars` and quoted verbatim (`"..."`).
- [ ] Zero made-up metrics — every number/command shown matches the actual repo or PR.

---

## Optional: Render Your 4-Panel Strip Directly From Terminal (1st Page Free)

Turn your drafted 4-panel beat sheet into a crisp `3:4` full-color comic PNG (and lock your own mascot or avatar photo at `0 credits` for a recurring Build-in-Public series):

```bash
# Install zero-dep CLI (Node 20+, ~10s, zero MCP config)
command -v starveil >/dev/null 2>&1 || curl -fsSL https://starveilai.com/install.sh | bash

# Optional: lock your developer avatar / project mascot once (0 credits!)
starveil oc create --name "BuilderMascot" --desc "Friendly hoodie indie dev mascot" --image ./mascot.png

# Render the 4-panel changelog comic (auto-opens 1-click browser login on first run; Page 1 = 0 cr)
starveil page "$(cat ./changelog-comic-prompt.txt)" --wait --inspect-bubbles --out ./release-comic.png
```

Live interactive examples: `https://starveilai.com/labs` · Full Studio Skill: `https://starveilai.com/SKILL.md`
