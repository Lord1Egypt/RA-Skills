# Forbidden scenes and metric boundaries

- Identity, medical, legal or audit research material that must be quoted verbatim: never slim; pass the untouched full original through.
- Industry reports, interview transcripts, archived web article bodies and local copies with unverified copyright or licensing: never slim or distill locally; pass the untouched full original through.
- Final compliance review and per-item source verification: topic-sentence extraction and domain filtering serve only as candidate discovery; final writing and sign-off use the untouched full original.
- Research topic and intent descriptions are never compressed; user-supplied topic words, Q&A text and source statements are retained verbatim.
- No network calls, no crawling new pages, no external API calls and no user data uploads: only already-collected local research material is processed; no authentication bypass and no cracking; external capability spending is decided by the user, with no budget set on their behalf.
- Topic zero-hit, empty result after filtering or any key-number/sentence/source loss: CONSERVATIVE_PASSTHROUGH of the untouched original, excluded from the average and never counted as a structural error.

Four metric layers: formula_exact = character/4 estimate for reference only, excluded from the main metric; the main metric is deterministic exact `tiktoken cl100k_base` counting; text_token_exact = uniform topic-block input versus four-stage trimmed text sent to the model, counted exactly per sample with each layered action labelled by its applicable scene; platform_invoice = not_measured (no cloud text or research API called; local counts are not a real invoice); format_byte_saving = transfer and storage bytes only, never converted into tokens.
