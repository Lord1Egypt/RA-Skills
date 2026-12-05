---
name: recipe-scaler-workflow
version: 1.0.1
description: "Scale a recipe up or down reliably: ingredient math, pan and time adjustments, and the ingredients that do not scale linearly. Use for cooking and baking at non-standard batch sizes."
---

# Recipe Scaler Workflow

## Overview

Doubling a recipe is not just doubling: leavening, salt, spices, evaporation and cooking time all behave differently at scale. This workflow does the arithmetic and flags the judgment calls.

## When to use

When cooking for a crowd, halving a family recipe, or converting a recipe to a different pan or batch size.

## Workflow

1. **Compute the factor** — target servings divided by recipe servings; write it down
2. **Scale the linear ingredients** — flours, liquids, proteins, produce scale by the factor
3. **Adjust the non-linear ones** — salt, spices, chili, and leavening scale sub-linearly (start at 75% of the factor for seasonings, taste and correct)
4. **Convert units as you go** — grams beat cups at scale; note every conversion
5. **Adjust equipment and time** — pan surface area drives baking time more than volume does; thicker means longer and lower
6. **Write the scaled recipe out in full** — nobody should have to do math mid-cooking

## Guardrails

- Never scale baking soda/powder blindly in large batches — over-leavening ruins the whole batch, not a portion
- Taste-driven ingredients get a range, not a number
- Keep the original recipe untouched; the scaled version is a new document

## Output format

A complete scaled recipe: ingredients with quantities and conversions, adjusted times/temperatures, flagged judgment calls.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
