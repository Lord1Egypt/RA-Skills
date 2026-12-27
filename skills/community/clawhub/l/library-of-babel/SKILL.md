---
name: library-of-babel
description: "Bidirectional mathematical engine for Borges' Library of Babel. Finds the permanent hexagon address of any text, reads any page at any coordinate, and scores pages by Shannon entropy. No database, no randomness — same input always produces identical output. Use when asked to locate text in the Library of Babel, generate a page at given coordinates, explore Borges' infinite library concept, or analyze page entropy. Triggers on: find this in the Library of Babel, what is the address of, read a page at coordinates, entropy heatmap, Borges library."
version: 0.2.2
---

# Library of Babel

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me use the Library of Babel skill (ClawHub: highnoonoffice/skills/library-of-babel), a deterministic engine for Borges' Library of Babel.

1. Find the skill. If it is installed, open its folder (usually skills/library-of-babel/ or ~/.openclaw/skills/library-of-babel/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/library-of-babel so I can install it.
2. Read SKILL.md first, including "Safety Rules (always apply)". Open references/spec.md only if I ask how the math works.
3. Walk me through it one step at a time. Ask one question, wait for my answer, then continue. Explain each result in plain language.
4. Check things read-only first: whether Python 3 is installed, whether the engine files SKILL.md describes (babel_core.py, demo.py) are present in this install, and what codex.json currently holds.
5. Before any write, overwrite, or delete, especially adding a passage to codex.json with add_to_codex(), show me exactly what will change and wait for my explicit yes. Locating text, reading pages, browsing the codex, and entropy analysis are read-only and need no confirmation.
6. When you finish, give me a short receipt: the address or page you found, what changed in codex.json (if anything), and what I might do next.
```

## How to Walk the User Through It (5-step loop)

Follow this loop for every lookup, page read, codex browse, or entropy check.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Find the permanent address of 'call me ishmael'."
   - "Read the page at Hexagon 1, Wall 1, Shelf 1, Volume 1."
   - "Show me the codex, then add my favorite quote to it."
2. **Inspect the existing setup, read-only.** Check that Python 3 is installed and whether `babel_core.py` and `demo.py` are present (they are not in the published ClawHub bundle as of v0.1.3; they live in `references/` in the GitHub source at https://github.com/highnoonoffice/hno-skills/tree/main/library-of-babel). Read `codex.json` to see the pre-mapped passages. If the engine files are missing, say so plainly and offer what still works: browsing `codex.json`.
3. **Propose a short plan in plain language.** Say which operation you will run (forward lookup, reverse lookup, entropy analysis, codex browse, or codex add) and whether anything will be written.
4. **Confirm before any write, overwrite, publish, send, or delete.** `add_to_codex()` rewrites `codex.json`. Show the passage, its source, and the entry that will be added, and wait for an explicit yes. Never remove or replace codex entries without their own explicit yes.
5. **Execute and report a receipt.** Give the address (Hexagon, Wall, Shelf, Volume) or the page, any codex change and where it was saved, and the next step, for example "Found at Hexagon 936,177,732,035,491,926 · Wall 3 · Shelf 4 · Volume 21. Want me to add it to the codex?"

## Safety Rules (always apply)

- **Read-only by default.** Locating text, reading pages, entropy analysis, and browsing the codex do not change any file.
- **Confirm before writing the codex.** `add_to_codex()` writes `codex.json`. Show the new entry first and wait for an explicit yes.
- **No silent overwrites or deletes.** Never edit, remove, or replace codex entries or engine files without showing the change and getting an explicit yes.
- **Keep sensitive text out of the codex.** Added passages are saved in `codex.json`. Avoid adding private or sensitive text.

---

A bidirectional mathematical engine for Borges' infinite library.

No database. No storage. No randomness. Same input always produces identical output — across machines, across time.

---

## What It Does

**Forward:** Paste any text → get its permanent address (Hexagon, Wall, Shelf, Volume).

**Reverse:** Give coordinates → get the 3,200-character page that has always lived there.

The Library doesn't generate text. It reveals what was always there.

---

## Usage

### Forward lookup — find where your text lives

```python
from babel_core import format_locate

print(format_locate("call me ishmael"))
```

Output:
```
📍 Hexagon 936,177,732,035,491,926 · Wall 3 · Shelf 4 · Volume 21
(Global index: 936177732...)

This text has always existed here. It is not generated — it is found.
```

### Reverse lookup — read a page at any coordinate

```python
from babel_core import format_read_page

print(format_read_page(hexagon=1, wall=1, shelf=1, volume=1))
```

Output:
```
📖 Hexagon 1 · Wall 1 · Shelf 1 · Volume 1

sw,quamqysyjnki.eog,u,gl.b.u uuejbadqcfwmbegfeljp.toqwpq... (3200 chars total)
```

### Entropy analysis — how noise-like is a page?

```python
from babel_core import index_to_page, shannon_entropy, space_frequency, classify_page

page = index_to_page(12345)
h = shannon_entropy(page)
sp = space_frequency(page)
tag = classify_page(h, sp)
print(f"H={h:.2f} bits | space={sp:.1f}% | {tag}")
```

Shannon entropy thresholds (theoretical max for 29-char alphabet: log₂(29) ≈ 4.86 bits):
- `🟢 coherent` — H < 3.8 and space > 14% (almost never random — that's the point)
- `🟡 interesting` — H 3.8–4.5 or space 6–14%
- `🔴 noise` — H > 4.5 or space < 6%

---

## The Codex

`codex.json` ships with 7 pre-mapped passages from literature and culture.
Zero tokens to browse — it's a static JSON read.
The coordinates are permanent and independently verifiable.

```python
from demo import show_codex, add_to_codex

# Display all pre-mapped passages
show_codex()

# Add your own — writes codex.json; show the entry and get the user's explicit yes first
add_to_codex("the medium is the message", "Understanding Media — Marshall McLuhan")
```

Pre-mapped passages:
- "call me ishmael" — Moby Dick
- "it was a bright cold day in april..." — 1984
- "the library of babel" — Borges
- "in the beginning god created the heavens and the earth" — Genesis 1:1
- "to be or not to be that is the question" — Hamlet
- "it was the best of times it was the worst of times" — A Tale of Two Cities
- "attention is a currency" — High Noon Office

---

## Three Demo Scripts

Run all four demos at once:

```bash
python3 demo.py
```

Or call individually:

```python
from demo import locate, read_page_demo, entropy_heatmap, show_codex, add_to_codex

# Demo 1: Locate any text
locate("the library of babel")

# Demo 2: Read a page at coordinates
read_page_demo(hexagon=1, wall=1, shelf=1, volume=1)

# Demo 3: Entropy heatmap — 5 random coordinates, ranked by Shannon entropy + space frequency
entropy_heatmap(n=5)

# Demo 4: Codex — browse pre-mapped passages
show_codex()
```

---

## The Math

**Alphabet:** `abcdefghijklmnopqrstuvwxyz ,. ` — 29 characters (Borges' 25-char set extended to full Latin alphabet)

**Forward (text → index):** Interpret the filtered character sequence as a base-29 integer.

**Coordinates:**
```
Volume  = index % 32
Shelf   = (index // 32) % 5
Wall    = (index // 160) % 4
Hexagon = index // 640
```

**Page generation:** SHA-256 counter-mode hash expansion. `SHA256(gi_bytes || chunk_id)` repeated to fill 3,200 bytes, each mapped to the alphabet via `byte % 29`. Deterministic, chaotic, sub-millisecond.

Note on the LCG approach: A Linear Congruential Generator with `a=30, m=29^3200` maps small indices (e.g. `640`) to tiny values like `19201`, which decode as 3,197 leading 'a' characters when expanded to 3,200 base-29 digits. Hash expansion solves the distribution problem correctly.

---

## Files

```
library-of-babel/
  SKILL.md          — This file
  babel_core.py     — Core math engine
  demo.py           — Four runnable demonstrations + codex functions
  codex.json        — Pre-mapped passages (add your own with add_to_codex())
  references/
    spec.md         — Full technical specification
```

---

## Setup

Pure Python 3 standard library — no external dependencies required.

```bash
cd library-of-babel
python3 demo.py
```

---

Built by Joseph Voelbel / High Noon Office. Questions or want to build on this? josephvoelbel.com/contact

### Changelog

- **0.2.0** (2026-12-22): Library Prompt redesign. Added a copy-paste Library Prompt, a guided 5-step walkthrough, and Safety Rules (confirm before writing the codex) at the top of SKILL.md, plus a version field in the frontmatter. All lookups, demos, codex contents, and math unchanged.

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
