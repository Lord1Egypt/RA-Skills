---
name: uicraft-wcag-design-auditor
description: Anti-slop frontend & WCAG 2.1 color contrast auditor for React, Next.js, and Tailwind apps — catches low-contrast text, mobile 390px overflow risks, accessibility bugs, and generic AI template patterns.
---

# UI-Craft Pro — Anti-Slop Frontend & WCAG 2.1 Design Auditor

Turn generic AI-generated layouts into crisp, accessible, mobile-first production interfaces. **UI-Craft Pro** combines exact **WCAG 2.1 contrast math** with a local codebase scanner that catches accessibility errors, 390px mobile overflow hazards, and placeholder slop.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit a React, Next.js, Tailwind, or HTML/CSS frontend for **accessibility, mobile responsiveness (`390px`), and visual craft** (`0–100 UI Craft Score`).
- Verify **WCAG 2.1 AA (≥ 4.5:1) / AAA (≥ 7.0:1) color contrast** for light and dark themes mathematically before shipping.
- Upgrade a generic dark-indigo AI layout into an authentic, domain-matched visual system with CSS tokens and clean typography.

---

## Step 1: Run the Deterministic UI & WCAG Auditor

Always execute the bundled zero-dependency Python auditor first:

```bash
python scripts/ui_audit.py --path .
```

To verify any foreground/background color pair mathematically:

```bash
python scripts/ui_audit.py --contrast "#f8fafc" "#0f172a"
```

---

## Step 2: Apply Anti-Slop Design Upgrades

Fix every `HIGH` and `MEDIUM` finding from `ui_audit.py`:
1. **Accessibility (`A11Y-001`, `A11Y-002`):** Add meaningful `alt` text to all images and replace clickable `<div>` elements with semantic `<button type="button">`.
2. **Mobile Safety (`MOB-001`, `MOB-002`):** Remove rigid `400px+` fixed widths, enforce `overflow-x: hidden; max-width: 100vw;` in `globals.css`, and ensure navbars/tabs scroll cleanly on `390×844` screens.
3. **Color & Token Craft (`SLOP-001`, `SLOP-002`):**
   - Replace lorem ipsum / dummy stats with authentic domain copy.
   - Define semantic CSS custom properties (`--bg`, `--surface`, `--text`, `--muted`, `--accent`, `--border`) for effortless Light/Dark mode switching.
   - Confirm body text passes **WCAG AA (≥ 4.5:1)** using `--contrast`.

---

## Step 3: Re-Audit & Confirm Award-Ready Score

Re-run `python scripts/ui_audit.py --path .` and confirm `ui_craft_score >= 88` (`AWARD_READY`) with `0` `HIGH` findings.
