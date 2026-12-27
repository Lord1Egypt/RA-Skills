# Similarity guide: what the numbers mean

## The method in one paragraph

Each document is lowercased, stripped of punctuation and split into
words. Shingles are sets of 5 consecutive words. Similarity is Jaccard:
the number of shingles two documents share, divided by the number of
shingles they have between them. Two documents are grouped at 0.6 or
above. Groups form through chains: if A matches B and B matches C, all
three are one group even when A and C score below the threshold.

## What the scores look like

| Score | What it usually means |
|---|---|
| 1.000 | Same bytes (exact group), or same words in the same order. |
| 0.80-0.99 | The same document with a few sentences changed. |
| 0.60-0.79 | The same document with a section changed, or a newer version. |
| 0.40-0.59 | Same template, different content. Usually both matter. |
| 0.00-0.39 | Unrelated documents that share boilerplate. |

These are rules of thumb from the sample folder, not universal truths.
A short document pair can score high on a shared header alone, which is
why files under 50 words are skipped.

## Why 5-word shingles

- 1-word shingles (bag of words) cannot tell a reordered document from
  a rewritten one.
- 5-word shingles catch edits: changing one sentence breaks the
  shingles that cross it, but leaves the rest intact. A document with
  one changed sentence out of twenty scores around 0.8.
- Longer shingles (10 words) are too brittle: a single changed word
  breaks ten shingles, and near-duplicates score too low.

## Why 0.6

- The AdSense Low Value Content Recovery skill on Agensi independently
  chose token-Jaccard with a 0.6 threshold for near-duplicate web
  pages. Same method, same threshold, different problem.
- Below 0.5, template sharing dominates: two different contracts from
  the same template score 0.4-0.5 and get grouped wrongly.
- Above 0.8, real near-duplicates are missed: a version with a changed
  section scores 0.6-0.7 and would be left out.
- 0.6 is the default, not a law. Raise it to 0.7 when the folder is
  full of same-template documents. Lower it to 0.5 only to survey, and
  review every group it adds.

## What similarity cannot tell you

- **Meaning.** A contract and its amendment can score 0.9 and both be
  legally needed. A proposal and its losing twin can score 0.95 and
  only one should be kept. The number says "these look alike". The
  owner decides what that means.
- **Which copy is right.** The keeper rule (newest, then longest, then
  shortest path) is a convention, not knowledge. A draft saved yesterday
  over a final from last week is newer and wrong.
- **Numbers inside.** Two invoices for different amounts can score
  0.95 if the rest of the text is identical. The tool does not compare
  amounts, dates or names. Open the files.
