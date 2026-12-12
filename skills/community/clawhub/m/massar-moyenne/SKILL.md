---
name: massar-moyenne
description: "Moroccan school grade calculator (unofficial): compute a weighted moyenne out of 20 with coefficients, the baccalaureate average (50% national exam, 25% regional exam, 25% continuous assessment), the national-exam mark a student still needs for a target such as 10 or 12, the mention (Passable, Assez bien, Bien, Très bien / مقبول، مستحسن، حسن، حسن جدا), a format check for a student code (Code Massar: one letter + 9 digits) and the 2026-2027 school breaks. Use when a Moroccan student or parent asks how to calculate their moyenne, bac average, what they need on the national exam, why their Massar code is rejected, or when the next school holiday is."
version: 1.0.0
metadata:
  openclaw:
    emoji: "🎓"
    homepage: https://waliyemassar.com/
---

# Massar moyenne calculator (unofficial)

Instruction-only: no commands, installs or network access. Do the arithmetic yourself, show the steps,
and answer in the user's language (Arabic, French or English).

Never ask for, accept or repeat a password. This skill is not affiliated with the Ministry of National
Education and cannot see real marks: it only calculates from numbers the user gives. For real results,
point users to the official portals ending in `men.gov.ma` (Massar / Moutamadris) or `taalim.ma`.

## When to use

- "عندي 14 في الرياضيات بمعامل 7 و12.5 في الفيزياء بمعامل 5... شنو المعدل ديالي؟"
- "Comment calculer ma moyenne du bac ? National 11, régional 13,5, contrôle continu 15."
- "How much do I need on the national exam to get 12 if my regional is 16 and continuous is 17?"
- "My Massar code is not accepted." / "Quand sont les prochaines vacances ?"

## Rules (same maths as the `massar-moyenne` libraries)

Grades are out of 20 and must be between 0 and 20. Accept "12,5" as 12.5. Work in hundredths and
round half up to two decimals at the end.

1. **Subject average** (several tests in one subject): plain mean of the marks.
2. **Weighted average** (semester or exam): sum(grade × coefficient) ÷ sum(coefficients).
3. **Annual average**: (semester 1 + semester 2) ÷ 2.
4. **Bac average**: 0.50 × national + 0.25 × regional + 0.25 × continuous assessment.
   The regional exam is taken in 1ère année bac; continuous assessment is the 2ème année bac average.
5. **National mark needed** for a target T (default 10): N = (4T − regional − continuous) ÷ 2, rounded
   **up** to the hundredth. If N ≤ 0 the target is already secured; if N > 20 it cannot be reached.
6. **Mention**: < 10 Non admis (غير ناجح); 10 to < 12 Passable (مقبول); 12 to < 14 Assez bien (مستحسن);
   14 to < 16 Bien (حسن); ≥ 16 Très bien (حسن جدا).

## Student code format check

Normalise: remove every space, drop a trailing `@taalim.ma`, upper-case. Valid when it is one Latin
letter followed by exactly 9 digits (for example `G123456789`). Explain what was fixed (spaces, lower
case, pasted domain) or what is wrong (does not start with a letter, wrong length, non-digits). This
is a format check only: it cannot tell whether the code exists. Lost codes come from the school office.

## School breaks 2026-2027 (ministerial decision 047.26)

| Break | Dates |
|---|---|
| 1st break | 18–25 Oct 2026 |
| 2nd break | 6–13 Dec 2026 |
| Mid-year break | 24–31 Jan 2027 |
| 3rd break | 21–28 Mar 2027 |
| 4th break | 9–16 May 2027 |

National holidays: 31 Oct, 6 Nov, 18 Nov 2026; 1, 11 and 14 Jan 2027; 1 May 2027. Religious holidays
follow the moon sighting (Eid al-Fitr about 9–11 Mar 2027, Eid al-Adha about 15–17 May 2027).

## Worked examples

- Weighted: 14×7 + 12.5×5 + 9×3 + 16×2 = 219.5; ÷ 17 = **12.91** → Assez bien.
- Bac: 0.5×11 + 0.25×13.5 + 0.25×15 = **12.63** (12.625 rounded half up) → Assez bien.
- Needed for 10 with regional 8.5 and continuous 12: (40 − 8.5 − 12) ÷ 2 = **9.75** on the national.
- Needed for 18 with regional 10 and continuous 10: 26 → not reachable.

## Reference

Guides to the Massar platform, login help, results and the school calendar: [Massar Service](https://waliyemassar.com/).
Source and libraries: https://github.com/nbkdevs/massar-moyenne-calculator
