# Forbidden scenes and metric boundaries

- Compliance, legal or audit retrieval records that must be quoted verbatim: never slim; pass the untouched full original through.
- Web pages and caches with unverified copyright or licensing: never slim or distill locally; pass the untouched full original through.
- Final sign-off on model input: use the full original; candidate trimming is for preparation only.
- Empty results after filtering or any key-number/URL loss: CONSERVATIVE_PASSTHROUGH of the untouched original, excluded from the average, never counted as a structural error.
- No network calls, no new page fetching, no authentication bypass; external account spending is decided by the user.

Four metric layers: formula_exact = character/4 estimate for reference only, excluded from the main metric; text_token_exact = exact `tiktoken cl100k_base` counting of the uniform result card versus trimmed text; platform_invoice = not_measured (no cloud text or search API called; local counts are not a real invoice); format_byte_saving = transfer and storage bytes only, never converted into tokens.
