# Voice discovery and selection

Use live catalog records for voice IDs and descriptions. Listing and searching do not
generate audio, use credits, or create a personal voice.

## List every voice and its description

```bash
# All system voices across all languages plus this account's personal voices:
node scripts/uydi.mjs voices --all -o voices.json

# Human-readable descriptions, or JSON for an agent:
node scripts/uydi.mjs voices --all
node scripts/uydi.mjs voices --all --json

# Restrict the source, without confusing system voices with personal voice slots:
node scripts/uydi.mjs voices --source user --json
node scripts/uydi.mjs voices --source system --language en --json
node scripts/uydi.mjs system-voices --all
node scripts/uydi.mjs voice-models
node scripts/uydi.mjs system-voices --model uydi-audio-4-tts --language zh-yue --all
node scripts/uydi.mjs voices --all --model uydi-audio-4-tts --language zh-sh --json
```

`voices` without flags lists personal voices. `voices --all` combines the complete
system catalog with this account's personal library. For a system-only export, use
`system-voices --all`. The CLI follows every page, deduplicates IDs and checks the
catalog version and total. A failed page aborts the read. Never present partial data
as a complete catalog. For long lists, deliver the JSON file and a short
summary instead of dropping entries to fit a chat message.

Each normalized result has `id`, `voiceType` (`system` or `user`), `name`, `description`,
`descriptionAvailable`, `languages`, `gender`, `age`, `ageGroup`, `traits`, `scenario`,
`kind`, `model`, `speechCapabilities`, `provider`, `status`, and a preview URL when available.
System descriptions summarize catalog traits and use cases in English. Personal
descriptions come from the saved voice prompt. If `descriptionAvailable` is false,
`description` is `null`. Do not infer an accent, emotion, age or timbre from a name.

## Find voices for a user's brief

Turn hard requirements into explicit filters. For “用 UYDI 4 找个中文女声读睡前故事”,
use model `uydi-audio-4-tts`, language `zh`, gender `female` and query `睡前故事`.
Use `--age child` only if the speaker must sound like a child. A story for children
can also have an adult narrator.

```bash
node scripts/uydi.mjs find-voices --source system --model uydi-audio-4-tts --language zh --gender female --query "睡前故事" --limit 5
node scripts/uydi.mjs find-voices --source system --model uydi-audio-4-tts --language en --query "sports commentator"
node scripts/uydi.mjs find-voices --source system --query "唐小柠"
node scripts/uydi.mjs find-voices --source user --query "warm narrator"
```

### Filters for `find-voices`

| Flag | Meaning |
| --- | --- |
| `--source all\|system\|user` | Defaults to all for `find-voices` |
| `--model <id>` | Exact public ID from `voice-models`, such as `uydi-audio-4-tts` |
| `--language <code>` | Must be listed in the voice's supported languages |
| `--gender male\|female\|unknown` | Structured catalog metadata |
| `--age child\|young\|adult\|senior\|unknown` | Catalog age group |
| `--min-age n --max-age n` | Numeric age bounds; unknown numeric ages are excluded |
| `--scenario <text>` | Case-insensitive substring of the catalog scenario |
| `--provider uydi\|echo` | Provider filter |
| `--kind <value>` | Such as design, clone, system or basic |
| `--status ready` | Exclude personal voices not ready for synthesis |
| `--query <text>` | A name, ID or short Chinese or English brief describing the role, style or scene |
| `--match all\|any` | Require all concepts by default. Use `any` for partial alternatives |
| `--limit n` | Output count after searching all pages; defaults to 10 |
| `-o matches.json` | Save complete JSON results for the selected output limit |

Omit language or use `all` to browse every language. Read each voice's `languages`
to select a lowercase code. UYDI 4 supports regional codes including `en-gb`,
`zh-yue`, `zh-yue-hk`, `zh-sh` and `zh-cmn-tw`. Use `no` for Norwegian on UYDI 4.
When the brief calls for timing, check `speechCapabilities.duration`. For similarity,
filter with `--source user --kind clone --model uydi-audio-4-tts` and verify
`speechCapabilities.speechMode`. A model filter never changes a saved voice.

### Read the evidence

Ranking uses catalog text, common Chinese and English expressions and related
scenarios. It does not analyze recordings or call an external AI model. All hard
filters stay in effect. By default, every concept in `queryTerms` needs evidence.
Use `--match any` only to explore alternatives. Explicitly identify the unmet
requirements in `unmatchedTerms`. Compare `matchedTerms` with `matchEvidence`.
Each entry contains the `term`, the matching `field`, its `text` and the match `kind`.

| Kind | What the evidence supports |
| --- | --- |
| `literal` | The wording occurs directly in the catalog. |
| `equivalent` | A synonym or translation matches the brief. |
| `related` | A nearby use case suggests a candidate. Check its description and preview before recommending it. |

For example, `睡前故事` may surface `Children's stories` as a related scenario.
That describes the audience and genre. A soothing delivery needs its own evidence.
Compare `score` only within the same query.

`total` is the matching count. `returned` and `truncated` say whether the output limit
hid results. Remove or increase `--limit` to show more matches.

### Search the system catalog through the API

`system-voices` sends filters directly to `GET /api/v1/system-voices` with
`voices:read`. Use `--search` for a literal substring and `--query` for a brief
of 1–240 characters. The API requires `language`. The CLI defaults to `all`.
Pass an exact scenario from the returned `scenarios` list to `system-voices`.
Filtering and ranking happen before pagination. For all matching pages use `--all`.

```bash
node scripts/uydi.mjs system-voices --model uydi-audio-4-tts --language en --scenario "Sports commentary" --query "sports commentator" --all
node scripts/uydi.mjs system-voices --model uydi-audio-4-tts --language zh --query "睡前故事 温柔" --match any --limit 5
```

MCP's `uydi_find_voices` takes the same system filters, including `gender`, `age`
(age group), `scenario`, `query` and `match`. Keep all filters unchanged and pass
`nextCursor` as `cursor` until `nextCursor` is null. Use `uydi_my_voices` for personal
voices and filter by `model`, `status` or `kind`.

### Recommend a shortlist

If a literal query misses a useful concept, try a shorter English/Chinese equivalent
while keeping the user's hard filters. If no voice satisfies them, say which
requirement lacks evidence and offer nearby alternatives. Keep all firm requirements explicit.
When an exact numeric age or gender is missing for a personal voice, a hard metadata
filter excludes it even if its description mentions a related style. Explain this
limitation or inspect the personal-description results separately.

Present a shortlist with name, exact ID, source/type, languages, full or concise
description, preview link when available and a concrete reason each voice fits.
Keep identity and description tied to the returned record. For synthesis or Canvas,
select a `ready` voice and preserve its `voiceType`. For system TTS always specify the language.

```bash
node scripts/uydi.mjs tts --voice q4-beth --voice-type system --language en --text "Hello." -o beth.wav
node scripts/uydi.mjs tts --voice q4-longanhuan --language zh-yue --model uydi-audio-4-tts --duration 2.5 --text "我哋<strong>聽日</strong>見。" -o huan.wav
```

UYDI 4 is the default for system voices and new clones. For existing clones and
designs, omit `--model` or use the exact model in the voice record. New designs
use compatible UYDI 3.1 Flash by default.

## Long speech and recovery

Use `--file` for a UTF-8 script or `--text` for inline text. TTS accepts up to
20,000 UTF-16 units after trimming, including tags. Realtime messages are limited
to 2,000. For a voice with SSML and timing support, use one `<speak>` root and
keep individual tagged spans short enough to fit in a segment.

```bash
KEY="$(uuidgen)"
node scripts/uydi.mjs tts --voice q4-beth --language en --file chapter.ssml \
  --input-mode ssml --word-timestamps --key "$KEY" --timeout 1800 -o chapter.wav
```

1. Save the key once. It must contain 8–200 ASCII letters, digits or `._:-`.
   With no `--key`, the CLI creates one. It saves the key locally under a hash
   of the login and request, without copying the script into the recovery file.
2. Up to 2,000 units normally complete synchronously. Longer input returns HTTP 202.
   The CLI polls `GET /api/v1/operations/synthesize/{key}` until completion or
   failure. The completed result is in `response.synthesis`. Word times, if requested,
   refer to the entire WAV. An explicit UYDI 4 duration target is shared across
   segments in proportion to their length.
3. If the connection drops, rerun the command with the same key and unchanged
   inputs. Keep the same login for automatic recovery. The CLI checks the saved
   operation first and retries missing requests with the same key. A completed
   long recording is charged once for the whole script. Polls and downloads are free.
4. If the service cannot safely split the markup, it returns HTTP 400 before
   charging. Shorten individual tags or simplify the SSML, then submit the
   corrected script with a fresh key. For a failed operation with
   `responseStatus: 429`, check the returned error and current balance before
   starting a new recording.
