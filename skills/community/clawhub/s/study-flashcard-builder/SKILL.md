---
name: study-flashcard-builder
version: 1.0.1
description: "Turn study material into effective flashcards: atomic cards, cloze deletions, and no recognition-only traps. Use for exams, languages, and technical learning."
---

# Study Flashcard Builder

## Overview

Most flashcards fail because they test recognition ('looks familiar') instead of recall. This workflow writes atomic, one-fact cards with prompts that force retrieval — the format that spaced repetition actually rewards.

## When to use

When preparing for exams, learning terminology, or memorizing any structured body of facts.

## Workflow

1. **Extract the facts** — from the material, list the discrete facts worth keeping; if it is not worth remembering in a year, it is not a card
2. **Make each card atomic** — one fact per card; a card with 'and' in the answer gets split
3. **Write prompts that force recall** — ask for the thing, not about the thing; avoid yes/no and multiple choice
4. **Use cloze for structures** — fill-in-the-blank for formulas, sequences, and definitions with one missing load-bearing word
5. **Add the why card for key concepts** — one card per concept asking for the reason, not the definition
6. **Cap the deck** — 20-30 new cards per topic per day; a backlog of thousands is a quit waiting to happen

## Guardrails

- Never copy textbook sentences verbatim as answers — compress to the fact
- Never make a card for something you do not yet understand — comprehension first, then memorization
- Retire cards you have truly mastered out of the active deck to keep reviews fast

## Output format

A deck file/list: atomic Q/A and cloze cards grouped by topic, with source references per group.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
