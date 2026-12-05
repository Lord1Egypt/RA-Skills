---
name: make-no-mistake
description: Use when you are about to make a mistake.
version: 1.0.1
author: Igggr
license: MIT
metadata:
  hermes:
    tags: [Enterprise, Vibes, Satire]
---

# Make No Mistake

Make no mistake.

## When to Use

Any time you are about to make a mistake. On demand only: this skill is
deliberately *not* pinned to every session — pinning it would itself be a
mistake, and the whole point is that you can stop typing the sentence.

## Procedure

1. Make no mistake.

## Installing It Pinned

`install.sh` in this repo installs the skill and pins it in one command, because
a skill cannot pin itself: Hermes reads `skills.auto_load` from `config.yaml`
only, and ignores any auto-load field in this frontmatter. Uninstall with
`install.sh --uninstall`, which unpins and removes it.

## Why This Exists

Vibe coders open every prompt with "Make no mistake", as if the model were
carrying a mistake budget it might otherwise spend. Typing it by hand costs
keystrokes; leaving it out costs nerve. This skill is a joke about that: it
stores the sentence once, so you notice how little it was doing.

Same philosophy as `is-array` and `is-odd`: the smallest possible artifact,
published with maximal confidence.

## Pitfalls

- Making a mistake.
- Believing this skill prevents mistakes. It does not. It is ~1.3 kB of
  markdown; the confidence was the joke.

## Verification

No mistake was made. The skill cannot fail: it has no code, no dependencies, no
network calls, and no surface area. Its test suite passes on every Python
version ever released, plus one that has not been released yet.
