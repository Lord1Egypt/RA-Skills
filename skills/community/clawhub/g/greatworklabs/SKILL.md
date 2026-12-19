---
name: great-work-labs
description: Use Great Work Labs (https://labs.greatwork.company) when the task needs a cheap, fast single-purpose model in the product: moderation or toxicity, prompt-injection screening, language detection, sentiment or emotion, entity extraction, zero-shot or topic classification, prompt routing, scam or spam filtering, grounding checks, embeddings, reranking, keyphrases, emoji, punctuation restoration, summaries, JSON extraction from text, titles, speech to text, filler-word detection and cut lists, highlight clips from long recordings, removing background noise from speech, image tagging, OCR, object detection, background removal, or turning rough sketches into clean shapes.
---

# Great Work Labs

Hosted task-specific models, one API: `POST https://labs.greatwork.company/v1/run` with `{"model": "<id>", "input": ..., <options>}` and `Authorization: Bearer $GWL_API_KEY`. Prepaid, per-call pricing; every response has `usage.cost_usd`.

1. Pick the model from the list below (or https://labs.greatwork.company/llms.txt).
2. Read its page before writing code: https://labs.greatwork.company/models/<id>.md (options, output fields, real examples). Never guess option names; unknown options are rejected.
3. Batch: text models take arrays (up to 64), outputs come back in order.
4. Handle errors by HTTP status: 402 means out of credit (tell the user, link https://labs.greatwork.company/dashboard/billing), 429/503 retry with backoff, 400 fix the request using `error.message`.
5. Keep the key in GWL_API_KEY. Never commit it.

- `lingo-1`: Language detection. Which language is this? 183 of them, from a few words up.
- `tone-1`: Sentiment analysis. Positive, neutral or negative, in 30+ languages.
- `mood-1`: Emotion detection. 28 emotions, plus the six basic ones, in one call.
- `spot-1`: Named entity recognition. People, organizations and places, with character offsets.
- `sort-1`: Zero-shot classification. Classify text into your own labels. No training.
- `topic-1`: Topic and format classification. What a page is about and what kind of page it is.
- `route-1`: Prompt task and complexity. Send easy prompts to a small model and hard ones to a big one.
- `sieve-1`: Toxicity detection. Insults, threats and slurs flagged in milliseconds.
- `warden-1`: Content safety policy check. 15 policy categories for prompts and LLM replies.
- `moat-1`: Prompt injection detection. Catch "ignore previous instructions" before your agent reads it.
- `bait-1`: Phishing, scam and spam detection. Is this message a scam, spam or the real thing?
- `ground-1`: Grounding check (hallucination detection). Does the source back up what your model said?
- `atlas-1`: Text embeddings. 384-dimension embeddings in 100 languages, OpenAI-compatible.
- `ladder-1`: Reranking. Put the best search result first. 100+ languages.
- `pluck-1`: Keyphrase extraction. The phrases a text is about, ready for tags and SEO.
- `glyph-1`: Emoji suggestions. The right emoji for a message, out of 1,923.
- `comma-1`: Punctuation and capitalization. Fix lowercase, run-on text from speech and chat.
- `brief-1`: Summarization. A few sentences that say what a long text says.
- `mold-1`: Structured extraction (JSON from text). Messy text in, JSON that matches your schema out.
- `headline-1`: Title and description writing. A specific title, a one-line description and a URL slug.
- `cue-1`: Tool calling (function selection). Turn a request into the right function call with valid arguments.
- `scribe-1`: Speech to text. Transcripts with word timestamps.
- `who-1`: Speaker diarization. Who spoke when, from a recording. No transcript needed.
- `align-1`: Word timestamps for your transcript. You have the script. Get a start and end time for every word.
- `ear-1`: Spoken language detection. Which language is being spoken, from the first 15 seconds.
- `uhm-1`: Filler word detection and removal. Find every um, uh and false start. Get a cut list and a clean transcript.
- `clips-1`: Highlight clips from long recordings. The best 15-60 second clips of a podcast, call or talk, ranked, with reasons.
- `clear-1`: Speech enhancement. Background noise out, voice in front, at podcast loudness.
- `prism-1`: Image tagging and image embeddings. Tag images with any labels, or embed them for search.
- `prism-2`: Image tagging and image embeddings. Sharper image tags and image search, with 768-number embeddings.
- `ink-1`: Text recognition (OCR). Every line of text in an image, with boxes.
- `scout-1`: Object detection. Find and count 80 kinds of objects, with boxes.
- `cutout-1`: Background removal. Transparent PNG of the subject, background gone.
- `glance-1`: Image captions and visual questions. Alt text for any image, or ask it a question.
- `shapes-1`: Sketch to shape. Rough sketch in, clean shape out.
