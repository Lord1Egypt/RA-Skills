# RAG answers, structured outputs and rubrics
Use when: RAG answer instructions, citation rules, JSON or XML output contracts, extraction prompts, evaluation rubrics and LLM judges.

## Specific checks
- RAG: use only the provided sources; cite the source id or URL next to the claim; if the answer is not in the sources, say so instead of guessing. Keep quote limits and conflict handling explicit.
- Keep uncertainty instructions intact: what to do when sources disagree, are partial or are missing.
- Structured output: name the schema, required keys, types, enums and what "no extra keys" means. If a parser reads the output, say "no markdown fence, no prose around the JSON".
- Do not invent extra constraints, tools, fields or policies the draft did not ask for. Keep required schema keys, tool names, API signatures and placeholders exact.
- Rubrics and judges: one observable criterion per line, PASS/FAIL or a labelled scale, quote exact evidence. No double-barrelled questions, no "looks good".
- Keep the prompt's output language and format unless the user asks to change them.
- Check a concrete output against the contract: can two people follow the prompt and produce the same structure?

## Avoid
- "Use the sources to provide a comprehensive, engaging and helpful answer", "be accurate", "use your knowledge where needed" (which contradicts a sources-only rule).
- "Score quality from 1 to 10" with no rubric; criteria such as "clear and creative"; "return the best answer in a nice format".
- A schema named in prose but missing a required field or enum; extra markdown fences where the parser expects raw JSON.

## Example (rubric lines)
Before: "The summary should be clear, accurate and well-written, and should capture the key points."
After: "Criterion 1 — Names the approval decision: PASS if the summary states the decision exactly as the source does; FAIL if the decision is missing or changed. Quote the sentence used as evidence.\nCriterion 2 — Gives the meeting date: PASS if the date matches the source; FAIL if it is missing or different. Quote the sentence used as evidence."
