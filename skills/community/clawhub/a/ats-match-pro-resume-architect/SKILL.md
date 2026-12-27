---
name: ats-match-pro-resume-architect
description: Score any resume against a target Job Description (0-100 ATS Match Score), identify missing keywords and weak passive phrases, and rewrite experience bullets using Google's XYZ impact formula.
---

# ATS-Match Pro — Resume vs Job Description Architect

Beat automated Applicant Tracking Systems (ATS) honestly — without keyword stuffing or fabricating experience. **ATS-Match Pro** compares your resume against any Job Description locally, identifies exact missing skills, and rewrites bullets using Google's **XYZ formula**.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Check their **0–100 ATS Keyword Match Score** against a target Job Description.
- Identify missing role keywords, weak passive phrasing (`"responsible for"`, `"worked on"`), and missing quantified metrics.
- Rewrite resume bullets using the **XYZ method** (`Accomplished [X] as measured by [Y], by doing [Z]`) and draft a tailored cover letter.

---

## Step 1: Run the Deterministic ATS Matcher

```bash
python scripts/ats_matcher.py --resume ./resume.txt --jd ./job_description.txt
```

Or with inline text (`--resume-text` and `--jd-text`).

---

## Step 2: Tailor Resume Honestly (Zero Fabrication)

1. Present `ats_match_score (0–100)`, `verdict`, and `missing_high_priority_keywords`.
2. **Integrity Rule:** Only weave missing keywords into the resume where the candidate genuinely has that experience — list unverified skills separately as *"Skills to confirm before adding"*.
3. Replace every flagged weak passive phrase (`responsible for`, `worked on`) with strong action verbs + concrete metrics (`%`, `$`, latency, users).
4. Re-run `ats_matcher.py` on the tailored draft to confirm `STRONG_ATS_MATCH` (`>= 78/100`).
