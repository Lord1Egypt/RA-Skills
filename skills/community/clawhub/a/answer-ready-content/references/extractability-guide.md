# Extractability Guide

Why some pages get quoted by AI answers and others don't, and how to
rewrite so yours can be. The checker script
(`scripts/check_extractability.py`) scores these same signals 0–100.

## How answer engines use your page

An AI answer is assembled from passages. The engine retrieves candidate
chunks, then quotes or paraphrases the ones that directly answer the
question, name their subject clearly, and look trustworthy. A brilliant
point buried in paragraph nine of a story, referred to only as "it",
rarely survives that process. Extractability is not dumbing down — it
is making each section able to stand alone when lifted out.

## The seven signals

1. **Direct-answer opening.** The first paragraph gives the answer,
   definition, or bottom line in 1–3 sentences. Openings are quoted
   most; "In today's fast-paced world…" openings are quoted never.
2. **Question headings.** Headings phrased as the questions people ask
   ("How much does X cost?") match retrieval queries and tell the
   engine exactly which question the section answers. One question per
   section; no skipped heading levels.
3. **Scannable chunks.** Short paragraphs, lists for steps/options,
   tables for comparisons. Tables and lists extract almost verbatim —
   make every row/item meaningful out of context.
4. **FAQ block.** Real follow-up questions with short, self-contained
   answers. This is pre-packaged Q&A in exactly the shape answers need.
5. **Entity definitions.** "X is …" at first use. Definitions are the
   single most-quoted sentence type for "what is X" questions. Repeat
   the entity name instead of pronouns at chunk boundaries.
6. **Statistics & citations.** Specific numbers with units, named
   sources, and links signal verifiability. Invented numbers are worse
   than none: use a marked placeholder (`[ADD REAL DATA: …]`) until the
   owner supplies the real figure.
7. **Author & date.** A named author and a published/updated date are
   trust signals for readers and engines alike, especially on
   advice, money, and health topics.

## Before / after (original mini example)

**Before** — true, but unquotable:

> ## Our roasting philosophy
>
> Coffee has been part of morning rituals for centuries, and our team
> has always believed that great beans deserve great care, which is
> why we take our time with every batch and never rush the process
> that brings out the flavours our customers have come to love over
> the years since we first opened our doors.

**After** — same facts, extractable:

> ## How long do you roast your coffee beans?
>
> We roast every batch for 11–13 minutes, stopping at first crack for
> a light, bright cup. [ADD REAL DATA: roast temperature range, if you
> want it published]
>
> - **Light roast:** 11 minutes, stopped at first crack
> - **House blend:** 13 minutes, slightly deeper sweetness
>
> ## FAQ
>
> Q: Do you roast to order? A: Yes — beans ship within 48 hours of
> roasting.

What changed: the heading asks the customer's question, the first
sentence answers it with a number, details moved into a list, and the
FAQ pre-answers the obvious follow-up. Nothing was invented — the
temperature is a placeholder for the owner, not a made-up figure.

## Language notes

- 繁體中文用台灣慣用詞（搜尋、檔案、常見問題、擷取）；简体中文用大陆
  普通话惯用词（搜索、文件、常见问题、摘录）。兩邊各自寫、各自檢查，
  不要逐字轉換。
- Question headings work the same way in Chinese: 「如何…？」「什麼
  是…？」/「如何…？」「什么是…？」match how people actually ask.
- Keep paragraphs short in CJK too — roughly ≤150 字 per paragraph is
  a good ceiling for a quotable chunk.
