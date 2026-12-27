---
name: dots-calculator
description: Compute official 2020 DOTS powerlifting scores, One Rep Max (1RM) estimates across 6 formulas, Wilks/Wilks2, IPF GL Points, and bodyweight strength standards.
homepage: https://dotscalculator.com/
---

# DOTS Powerlifting Calculator Skill

Use this skill whenever a user asks to calculate or compare powerlifting scores (DOTS, Wilks, Wilks2, IPF GL Points), estimate a One Rep Max (1RM) from submaximal lifts, or classify squat/bench/deadlift strength standards by bodyweight.

Full interactive web calculators and reference tables are available at [DOTS Calculator](https://dotscalculator.com/).

## 1. Official 2020 DOTS Formula

DOTS (Dynamic Objective Team Scoring) normalizes a lifter's total (Squat + Bench + Deadlift, or a single lift) across bodyweights in kilograms:

```text
DOTS = Total_kg * (500 / (A + B*bw + C*bw^2 + D*bw^3 + E*bw^4))
```

### Official Men's Coefficients (40 kg <= bw <= 210 kg)
- `A = -307.75076`
- `B = 24.0900756`
- `C = -0.1918759221`
- `D = 0.0007391293`
- `E = -0.000001093`

### Official Women's Coefficients (40 kg <= bw <= 150 kg)
- `A = -57.96288`
- `B = 13.6175032`
- `C = -0.1126655495`
- `D = 0.0005158568`
- `E = -0.0000010706`

Unit conversion: `1 lb = 0.45359237 kg`. Clamp bodyweight to the official valid range before applying the polynomial.

### Worked Example
- Male lifter, 83 kg bodyweight, 600 kg total:
  - Denominator = `740.6254...`
  - Coefficient = `500 / 740.6254 = 0.675105`
  - DOTS Score = `405.06`

## 2. One Rep Max (1RM) Formulas

Given weight `w` and repetitions `r` (for `r = 1`, `1RM = w`):

| Formula | Equation |
|---|---|
| **Epley** | `w * (1 + r / 30)` |
| **Brzycki** | `w * (36 / (37 - r))` (best for `r <= 10`) |
| **Lombardi** | `w * r^0.10` |
| **Mayhew** | `(100 * w) / (52.2 + 41.9 * exp(-0.055 * r))` |
| **O'Conner** | `w * (1 + 0.025 * r)` |
| **Wathan** | `(100 * w) / (48.8 + 53.8 * exp(-0.075 * r))` |

Interactive 6-formula comparison and percentage training tables: [1RM Calculator](https://dotscalculator.com/1rm-calculator).

## 3. IPF GL Points & Wilks

- **IPF GL Points** (IPF Goodlift, 2020 standard): `GL = Total_kg * (100 / (A - B * exp(-C * bw)))` with distinct Raw/Equipped and 3-Lift/Bench-only constants. See [IPF GL Points Calculator](https://dotscalculator.com/ipf-gl-points-calculator).
- **Wilks / Wilks2**: 5th-degree polynomial normalization used historically and in select federations. See [Wilks Calculator](https://dotscalculator.com/wilks-calculator).

## 4. Strength Standards Tiers

Lifters are commonly grouped into 5 relative strength tiers (Untrained, Novice, Intermediate, Advanced, Elite) based on bodyweight multipliers for Squat, Bench Press, and Deadlift. Reference tables by sex and weight class: [Strength Standards](https://dotscalculator.com/strength-standards).

## 5. CLI & Package Quick Reference

- **npm:** `npx dots-score-calculator --bw 83 --total 600 --sex male`
- **PyPI:** `pip install dots-score-calculator`
- **Rust:** `cargo add onerm-calc`
- **Dart:** `dart pub add onerm_calculator`
- **Ruby:** `gem install strength_standards`
- **PHP:** `composer require dotscalculator/strength-standards`
