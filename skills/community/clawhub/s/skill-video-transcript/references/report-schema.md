# `report.json` structure

`scaffold` creates this file with every ASR segment prefilled. Never delete
segments merely because the speech is repetitive or awkward.

```json
{
  "metadata": {
    "title": "Video title",
    "author": "Account or publisher name",
    "source_url": "https://www.bilibili.com/video/...",
    "published_at": "ISO 8601 publication time, if known",
    "duration_seconds": 104.86,
    "source_language": "en",
    "transcript_method": "faster-whisper ASR with one-second visual cross-check",
    "claim_disclaimer": "Wealth and identity are the speaker's self-report and were not independently verified."
  },
  "segments": [
    {
      "id": 1,
      "start": 0.0,
      "end": 1.2,
      "speaker": "采访者",
      "original": "Sir?",
      "chinese": "先生？",
      "note": ""
    }
  ],
  "summary": {
    "one_line": "One-sentence thesis based only on the transcript.",
    "key_points": [
      "A substantive point actually made in the interview."
    ],
    "sections": [
      {
        "heading": "Section heading",
        "text": "Detailed, evidence-based explanation."
      }
    ],
    "quotes": [
      {
        "original": "A short verbatim quotation.",
        "chinese": "对应的中文翻译。"
      }
    ],
    "context_notes": [
      "Publication metadata, speaker identification, access limits, self-reported claims."
    ]
  }
}
```

## Rules

- `metadata.title`: cleaned page title; hashtags may remain if they are part of
  the title, but do not invent a title.
- `metadata.author`: account/publisher, not necessarily the interviewer. Leave
  empty if unknown rather than using a guess.
- `metadata.duration_seconds`: from `metadata.json`, not from the title.
- `metadata.claim_disclaimer`: required when the guest claims wealth, rank,
  military connections, a company role or extraordinary achievements.
- `segments[].speaker`: consistent label. Use `采访者`, `受访者`, real names, or add
  `（疑似）` when uncertain. Never leave empty.
- `segments[].start` / `end`: seconds; chronological; end greater than start.
- `segments[].original`: spoken source language; preserve wording and oral
  repetition. Remove only ASR artefacts that are clearly not speech.
- `segments[].chinese`: complete translation of the same segment, not a summary.
- `segments[].note`: short evidence note for a correction, on-screen editorial
  card, inaudible word, or identity uncertainty. **Internal only** — this is
  cross-checking evidence and must NOT be rendered into the delivered Markdown.
  Apply the correction silently in `original`/`chinese` instead.
- `summary.one_line`, `key_points`, `sections`: only claims supported by the
  transcript. Do not take the clickbait title as a finding.
- `summary.quotes`: verbatim from the transcript; do not meld two speakers.
- `summary.context_notes`: separate context from content; mention if the
  transcript is partial, the public page failed, or a claim is unverified.

`render` fails when required speaker/original/Chinese fields are empty or when
timestamps are invalid. It warns when labelled speech leaves a large part of the
media duration unaccounted for.
