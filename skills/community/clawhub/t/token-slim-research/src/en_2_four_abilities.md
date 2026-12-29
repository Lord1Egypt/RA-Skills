# Four core abilities

1. Deterministic local four-stage pipeline: convert, compress, domain-filter, audit report.
2. Four separated metric layers with exact `tiktoken cl100k_base` counting; estimates and bytes never enter the main metric.
3. Fidelity gate with conservative passthrough on zero results or key-number, sentence and source loss.
4. Repeat-send deduplication caching plus one-time distillation into local skills and models.
