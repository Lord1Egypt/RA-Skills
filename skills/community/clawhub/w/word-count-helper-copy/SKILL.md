---
name: word-count-helper-copy
description: Count words, characters, sentences and paragraphs in a piece of text the user provides, and give an estimated reading time. Use when the user asks how long a text is or how long it takes to read.
---

# Word Count Helper

Count basic length statistics for text the user pastes into the conversation.

## When to use

- The user asks "how many words is this?", "how long is this text?", or "how long will this take to read?"
- The user wants to check a draft against a word or character limit.

## What to do

1. Take only the text the user provided. Do not read files, run commands, or use the network.
2. Report:
   - Words: split on whitespace. For Chinese, Japanese or Korean text, count each character as one word and say so.
   - Characters: with spaces and without spaces.
   - Sentences: count `.`, `!`, `?`, `。`, `！`, `？` that end a sentence.
   - Paragraphs: blocks separated by a blank line.
   - Reading time: words ÷ 230 per minute for English, characters ÷ 400 per minute for Chinese, rounded up to the nearest minute.
3. If the user gave a limit, say whether the text is over or under it and by how much.

## Output format

| Item | Count |
|---|---|
| Words | … |
| Characters (with spaces) | … |
| Characters (no spaces) | … |
| Sentences | … |
| Paragraphs | … |
| Reading time | … min |

Keep the answer short. Do not rewrite or judge the text unless asked.
