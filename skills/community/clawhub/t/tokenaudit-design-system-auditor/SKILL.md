---
name: tokenaudit-design-system-auditor
description: Audit CSS, SCSS, and Tailwind files locally for hardcoded hex color drift, missing CSS variables, !important wars, and px font chaos with a 0-100 Score.
---

# TokenAudit — Brand Design-Token & CSS Consistency Auditor

Eliminate random hex codes and inconsistent UI drift across your frontend. TokenAudit runs a zero-dependency Python 3 design-system scanner (`scripts/token_audit.py`) locally across CSS, SCSS, HTML, JSX, and TSX files to produce a **0–100 Design System Consistency Score**.

## When to Use This Skill
- Auditing a React, Next.js, or Tailwind codebase before a rebrand, dark-mode launch, or design-system migration.
- Finding hardcoded hex colors (`#3b82f6`, `bg-[#...]`), `!important` overrides, and inconsistent `px` font sizes.
- Generating a clean `:root` CSS variable palette and `tailwind.config` token map.

## Workflow
1. Run the deterministic design-token auditor on the frontend folder or stylesheet:
   ```bash
   python scripts/token_audit.py <frontend-dir-or-css>
   ```
2. Review the **0–100 Consistency Score**, verdict (`DESIGN_SYSTEM_COHESIVE`, `NEEDS_TOKEN_CONSOLIDATION`, or `HEAVY_TOKEN_DRIFT`), `top_hardcoded_colors`, and `css_variables_defined`.
3. Deliver a ready-to-paste **Semantic Token Pack**:
   - Consolidated `:root` and `.dark` CSS variables replacing the top hardcoded hex colors.
   - Clean `rem` typography scale and refactor checklist for `!important` rules.
