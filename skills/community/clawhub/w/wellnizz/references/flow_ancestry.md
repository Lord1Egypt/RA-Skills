# Ancestry breakdown

Guide: `https://docs.wellnizz.com/use-cases/ancestry`.

1. Upload the genome with [Connect data](flow_connect.md): `POST /genetics/uploads`, then the signed PUT, then `POST /genetics/uploads/:source_id/complete` for WGS or large exports. Small raw SNP exports may use `POST /imports/file` (category `genetics`).
2. `POST /genetics/ancestry` (MCP `run_ancestry_analysis`) with the `source_id` and a `resolution` of `continental`, `regional`, or `sub_population`. Ancestry reads the annotated genome for that source when one exists, because a raw WGS file often has no rsIDs. If the result says no rsIDs were found, wait for `annotation_depth: "full_dbsnp"` on that source, then call ancestry again. You get proportions (percent), maternal and paternal haplogroups, a geographic map, and a per-chromosome breakdown. Always show `methodology.limitations`: genetic ancestry is not identity, ethnicity, or nationality.

Read [Safety](shared_safety.md) before you deliver the breakdown.
