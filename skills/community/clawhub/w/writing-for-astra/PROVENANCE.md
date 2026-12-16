# Writing for Astra

Adapted from [Matt Pocock’s Writing for Agents](https://github.com/mattpocock/skills/tree/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/writing-for-agents). The MIT license is included.

Original integration revision: 3cca18b368ae95cdbdebbff572ccafa662551015
Previous review: 49dd158d1076134a641b33efb035946536778336. All four source hashes still match at the revision in [UPSTREAM.json](UPSTREAM.json).

## Reviewing a Matt update

Compare the changed source with the last accepted hashes. Check the prompting section of [OpenAI’s GPT-6.3 Astra guide](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra) against the target runtime. Keep Matt’s useful triggers, grouping, references and observable completion conditions. Adapt invocation to the host. A short label must preserve exact constraints. Avoid hiding later steps solely to control the model’s attention.

Start from the existing prompt. Try one cut at a time on the same inputs and settings. Check an ordinary task, a plausible failure and an adjacent task that should not trigger the skill. For audience-facing work, include private context that must stay out of the result. Record the observed differences and any untested claim before updating the source pin. Keep the prior version if the evidence is inconclusive about a required behavior.

Review the shared text once. Check Codex and OpenClaw discovery separately. Preserve local changes and the license. A detector report opens review only. Publishing and updating installed copies are separate actions.
