---
name: global-search-radar
description: "Compare public search visibility by market, language and device. Use for international discovery checks or regional ranking questions."
---

# Compare search markets
Establish the person or product using two public identifiers. List the exact canonical targets and define what counts as a match before searching. Never send private CV content to a search engine.
 
Build a small reproducible set of brand, brand plus role, non-brand and local-language queries. Start with one unchanged query across markets. For each observation record UTC date, provider, feature, query, requested country, observed country, language, device, personalisation state, depth, matching URL and position when directly available. Distinguish country-filtered Search Console impressions, confirmed local observations and generic search samples. A country word, translated query or domain suffix does not establish a local IP. Do not circumvent access controls or simulate traffic.

Count matched queries over completed comparable observations. Log failed, blocked or empty-provider responses separately. Never infer deindexing from a miss. Report unsupported markets as unknown. Compare equal time windows and isolate language changes. Example: a Spanish result and an English miss from an unspecified region cannot prove a geographic restriction. Give the next verifiable test without scheduling it.

Count an explicitly completed zero-result search as a valid miss. If the provider returns no parseable records without a confirmed zero, mark it unavailable and exclude it from the denominator.
