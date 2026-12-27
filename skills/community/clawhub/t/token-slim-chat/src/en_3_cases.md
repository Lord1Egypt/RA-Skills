# Real input -> real output cases

## Delivery case | Long decision thread -> handoff brief and anchor tables

### Real input (question and source excerpt)

Question: What has already been decided in this long conversation, and what is still open?

Real input excerpt: The assistant checked six model channels, kept a 30-minute stable prefix, pruned old tool outputs beyond the last three calls, and wrote the settled decisions plus open tasks into a handoff brief. Earlier draft A was rejected because it broke the cached prefix; the team agreed to keep the original transcript on disk and fetch it verbatim before writing any file.

### Real output (kept excerpt)

Stable prefix + action handoff brief + three anchor tables (settled decisions / open tasks / rejected options) + relevant verbatim segments with [Lstart-Lend] pointers + a diff manifest listing omitted ranges and verbatim restore instructions. On the representative decision thread, 44,637 -> 33,982 tokens (23.87% reduction), 100.0% key-information retention, 0 structural equivalence errors, and 41 decisions / 7 open tasks / 19 rejected options kept. On the large tool-response sample, 59,152 -> 13,448 tokens (77.27% reduction).

The full original is fetched and validated before writing or continuing; the user's intent stays verbatim.

