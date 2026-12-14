# Capture what Claude searches (Claude Code only)

Open at step 4. Idea from Jam ([@spreadjam](https://x.com/spreadjam/status/2129062456131772660)): before Claude recommends anyone, it runs web searches, and the first one often already names brands the buyer never typed. If your competitors are in those searches and you are not, that is the gap to fix before writing more content.

## Run it

1. In an empty folder, print the command for the buyer question: `python3 scripts/loss_ledger.py command "<question>" -o run1.jsonl`. It prints a `claude -p` call that streams JSON, loads no project settings or MCP servers, and allows only WebSearch and WebFetch, so the run cannot touch files or other tools.
2. Run it three times (`run1.jsonl`, `run2.jsonl`, `run3.jsonl`). Each run spends Claude usage; do one question per loss you are diagnosing, not the whole list.
3. Read the result: `python3 scripts/loss_ledger.py probe run1.jsonl run2.jsonl run3.jsonl --question "<question>" --own "<your brand>" --competitor "<A>" --competitor "<B>"`.

## Read it

- **Runs that searched.** If Claude answered from memory in a run, that run says nothing about searches. Report the count, never an average over all runs.
- **Brands in the first search that the question did not contain**, and in how many runs. Jam reports 14 of 15 searching runs on one lead-gen question; your numbers will differ, so only quote your own.
- **Your brand and each competitor** in the searches, as a count of runs. A competitor in every run and you in none is evidence for a `missing-third-party-coverage` or `weak-positioning` loss, not proof. Confirm in the cited pages.
- **Fetched pages.** WebFetch URLs are the pages Claude chose to open. Add them to the ledger sources and open them yourself (step 3). The idea of reading fetched pages came from a reply under Jam's post, not from Jam.

## Limits

- Claude Code with its web tools is one product, not what the Claude app, ChatGPT or Gemini do. Say so in the report.
- Brand detection is capitalised words that are not in the question. It over-flags ("Best", "Vs") and misses lower-case brands. Read the searches yourself and put the confirmed ones in `added_brands`.
- Claude Code's output format changes. If `probe` finds no WebSearch calls in a run that clearly searched, look at the raw file and fix the parser, don't conclude "no searches".
- Not tested against a live Claude Code run when this was written; the parser is covered by tests on a sample of the format.
