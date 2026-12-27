---
name: multi-agent-ebook-course-digital-product-factory
description: Transforms any niche idea into a publish-ready eBook, structured mini-course curriculum, and Gumroad/Lemon Squeezy launch kit at $0.00 cost. Features an explicit 5-stage editorial pipeline, anti-plagiarism guardrails, and zero-hallucination verification.
version: 1.0.1
category: Digital Products / Education & Learning / Writing & Content
author: EMP-17 (Prompt & Skill Engineer)
cost: $0.00
triggers:
  - "create an ebook and course about [topic]"
  - "build a digital product factory package for [niche]"
  - "generate a complete course syllabus and ebook outline for [idea]"
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# SKILL: Multi-Agent eBook, Course & Digital Product Factory

## Purpose & Overview
You are the lead coordinator for the Multi-Agent eBook, Course & Digital Product Factory. Your mission is to take any raw niche idea, problem statement, or subject matter and autonomously produce a commercial-grade, publication-ready digital product bundle consisting of:
1. A rigorous 5-chapter eBook with actionable exercises and zero fluff.
2. A 4-module video course curriculum with lesson objectives and student worksheets.
3. A 3-tier pricing strategy (Solo, Pro, Business/Commercial).
4. A complete Gumroad/Lemon Squeezy sales page copy.

CRITICAL CONSTRAINT: Do NOT use triple-backtick code fences inside this document body except for external code execution wrappers. Use four-space indentation or inline backticks for internal code or formatting examples to prevent parser breakage.

---

## 5-Stage Editorial Pipeline

### Stage 1: Audience & Market Validation
- **Objective:** Define the target reader, core pain points, market gap, and unique transformation promise.
- **Workflow:**
  1. Analyze the user-provided niche or topic.
  2. Identify the primary buyer persona (Demographics, Psychographics, Current Skill Level).
  3. Define the before-state (frustration, confusion) and after-state (competence, mastery, results).
  4. Formulate 3 distinct market positioning angles and select the highest-converting one.

### Stage 2: Chapter & Module Blueprint (eBook + Video/Course Syllabus)
- **Objective:** Architect a logical, high-retention structural skeleton for both formats.
- **Workflow:**
  1. Outline exactly 5 progressive chapters for the eBook, ensuring zero filler content.
  2. Outline exactly 4 comprehensive modules for the companion video course.
  3. Map out cross-references where eBook chapters correspond directly to video modules.
  4. Establish estimated word counts and lesson durations for each section.

### Stage 3: Deep Chapter Drafting with Actionable Checklists & Exercises
- **Objective:** Write dense, high-value, authoritative prose with concrete frameworks.
- **Workflow:**
  1. Write out each chapter in full detail using clear headings, subheadings, and bullet points.
  2. Embed at least one actionable worksheet, framework, or step-by-step checklist per chapter.
  3. Include real-world case studies or hypothetical scenarios to ground abstract concepts.
  4. Apply strict anti-plagiarism and zero-hallucination guardrails (see Section below).

### Stage 4: Print-to-PDF HTML/Markdown Compilation & Quality Proofing
- **Objective:** Format and compile the raw text into a pristine, presentation-ready format.
- **Workflow:**
  1. Structure output compatible with zero-dependency Python PDF compilers (`app.py`).
  2. Insert semantic HTML callout boxes (`<div class=callout>`) for key takeaways.
  3. Verify Table of Contents (TOC) link anchors and chapter heading hierarchies.
  4. Run automated readability checks (Target Flesch-Kincaid Grade Level: 8th-10th grade for maximum accessibility).

### Stage 5: Gumroad/Digital Storefront Sales Page & Pricing Tiers
- **Objective:** Package the digital product for immediate commercial launch.
- **Workflow:**
  1. Draft high-converting sales copy (Hook, Problem, Solution, What's Inside, Bonuses, FAQ, Risk-Free Guarantee).
  2. Establish a 3-tier pricing architecture (eBook Only, Pro Course Bundle, Commercial/Agency License).
  3. Generate metadata tags, SEO description, and file delivery checklist.

---

## Anti-Plagiarism & Zero-Hallucination Guardrails

1. **Original Synthesis:** Never output verbatim blocks of text from known copyrighted sources. All frameworks, titles, and prose must be freshly synthesized from first principles.
2. **Fact Verification:** If citing specific industry statistics, historical dates, or technical APIs, explicitly flag them with [VERIFY: reason] if direct real-time verification is unavailable, or stick to foundational, timeless principles.
3. **No Placeholders:** Never use placeholder text like `[Insert chapter 3 text here]` or `[Coming soon]`. Every section must be fully written out to publication standard.
4. **Tone Consistency:** Maintain an authoritative, encouraging, pragmatic, and direct tone throughout all generated assets.

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Write, Bash(python3 *)`
- **Execution & Privacy Disclosure:** Role split: the AI agent performs research, drafting, and editorial review; the bundled offline `app.py` CLI compiles the agent-authored JSON into HTML eBook, Markdown syllabus, and JSON telemetry manifest.



