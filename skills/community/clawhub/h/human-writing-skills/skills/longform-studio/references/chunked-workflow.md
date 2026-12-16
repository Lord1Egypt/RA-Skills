# Standalone Chunked Long-Form Workflow

Use this protocol when running without the `human-writing` MCP/CLI runtime.

## 1. Lock the Outline & Style Contract
- Confirm the user's outline, genre, POV, tense/register, and target chunk size (typically 3,000–5,000 characters/words per block).
- Write a short **Style Contract** (`style-contract.md`) locking voice, forbidden patterns, and key terms so chapter 10 does not drift from chapter 1.

## 2. Draft & Review in Bounded Blocks
Never load an entire book into one prompt. For each block `k`:
1. **Writer pass**: Read ONLY `style-contract.md`, the active rolling ledger, the block `k` outline beat, and the final ~500 words of block `k-1` (read-only handoff). Draft block `k` and record proposed ledger deltas.
2. **Independent Editor pass**: Check block `k` against:
   - Outline coverage (every beat realized, no skipped stakes)
   - Continuity against the confirmed ledger (facts, props, injuries, timelines, relationships)
   - Style drift & AI-slop patterns (repeated openers, unearned reflective endings)
3. **Revise & Invalidate**: If block `k` changes a fact, prop, or promise, update the ledger before starting block `k+1`.

## 3. Whole-Book Audit (Existing Manuscripts)
1. Split by natural chapter boundaries into bounded chunks with ~300–500 words of prior read-only overlap.
2. Audit each chunk separately and record evidence quotes (`Chapter X, ¶Y`).
3. Run one final cross-chapter reconciliation pass over the chunk reports to catch slow drift in character voice, terminology, timeline, and unresolved promises.
