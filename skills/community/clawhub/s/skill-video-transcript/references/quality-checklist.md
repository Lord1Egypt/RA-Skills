# Final quality checklist

## Access and provenance

- [ ] Source URL was public and opened in the disposable Playwright profile.
- [ ] No user browser profile or cookie database was read.
- [ ] No login, captcha, VPN/geolocation trick, or access-control bypass was used.
- [ ] The folder's `metadata.json` points to the correct video ID and title.
- [ ] Captured audio duration matches the public player duration.

## Transcript completeness

- [ ] Every ASR segment appears exactly once and in chronological order.
- [ ] The first and last audible lines are present.
- [ ] No section was replaced with a paraphrase.
- [ ] No line was copied from the title, hashtags, description, comments, or a
      different video.
- [ ] False starts, repeated words and grammar are preserved where audible.
- [ ] Uncertain audio is marked `[听不清]` and explained in a note.
- [ ] Numbers, names, negation and currency were checked against full frames.
- [ ] On-screen editorial summary cards are not presented as spoken lines.

## Speaker labelling

- [ ] Speaker assignment follows mouth movement, microphone possession and turn
      taking in the stills.
- [ ] The account owner is not automatically treated as the interviewer.
- [ ] A guest's self-identification is not presented as verified identity.
- [ ] Uncertain labels say `（疑似）` rather than making a confident claim.

## Translation

- [ ] Each segment has a complete Chinese translation.
- [ ] The translation preserves the meaning, including negation and tense.
- [ ] The translation does not add facts or arguments absent from the source.
- [ ] Idioms are translated naturally, with a note if the literal meaning matters.
- [ ] Numbers use the same currency and magnitude as the source.

## Summary

- [ ] The one-line summary reflects the actual interview, not the clickbait title.
- [ ] Every key point is supported by a specific transcript passage.
- [ ] The summary distinguishes the interviewer's framing from the guest's view.
- [ ] Self-reported wealth, income, title, military connections and business
      achievements are explicitly described as unverified self-reporting.
- [ ] The publication date is not described as the interview date without proof.
- [ ] Context and limitations are listed separately from the content.

## Output purification (净化输出)

- [ ] **No advertising anywhere** in the delivered Markdown: no brand/product
      names, model numbers, promo lines, or "含 XX 软广/产品植入" notes in the
      summary, quotes, background, or transcript. Promotional segments are
      deleted entirely. Brands that are part of the guest's identity are kept.
- [ ] **No editorial/ASR notes** in the transcript: zero `_斜体校订说明_` lines,
      no "ASR 误识更正", "按字幕更正", "合并相邻X段" notes. Corrections are
      applied silently in the body text.
- [ ] Transcript reads cleanly and fluently (对白通顺), with only original +
      Chinese lines (or a single Chinese line for zh-only videos).
- [ ] `report.json`'s `note` field was NOT rendered into the final Markdown.

## Delivery

- [ ] One folder per video, containing EXACTLY 2 files: `<成品名>.mp4` + `总结.md`.
- [ ] `evidence/`, `media/`, `report.json`, `metadata.json`, contact sheets and
      other intermediate artifacts were deleted after the product was built.
- [ ] The final reply links to the folder and mentions any failed/uncertain parts.
- [ ] Temporary browser profiles and signed media URLs were not retained.
