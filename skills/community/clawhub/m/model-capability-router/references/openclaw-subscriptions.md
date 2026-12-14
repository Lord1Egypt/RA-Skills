# OpenClaw subscription guide

Use this table when the user has left a choice open. Keep explicit choices,
active sessions, scheduled jobs and named specialists intact. Check each
agent and child separately. A configured model may be unavailable to a
particular channel or account.

Prefer a supported earlier Astra on the same subscription as a proposed
fallback when continuity matters. A task assignment to Sol does not make
Sol the parent's fallback. Use a different provider only with permission for
that account, task and data. For costs, context and optional credits, see the
[December comparison](routing-20261212.md).

## Task choices

| Work | Starting choice | Effort / native control | Selection boundary |
|---|---|---|---|
| Home, daily work and focused research | GPT-6.3 Astra | medium | Use high for sustained work or decisions. Verify audio and video support on the actual route before relying on them. |
| Coordination, synthesis and integration | GPT-6.3 Astra | high | Check the result and reject speculative work. |
| Supervised bounded implementation | GPT-6.2 Sol | medium | Keep the brief narrow and verify the actual change. |
| Planning, review and difficult judgment | Claude Opus 5.5 or GPT-6.3 Astra | high | Choose directly for the task and existing context. Use Opus xhigh or Astra xhigh only when the problem warrants deeper work. |
| Hard open-ended technical work and expert consultation | Claude Fable 5.2 or GPT-6.3 Astra | Fable medium/high; Astra medium | Use Fable medium for analysis/consultation and high for demanding technical execution when exposed; xhigh/max only when justified. Live account/adapter availability still needs checking. |
| Routine implementation and debugging | Claude Sonnet 5.5 | xhigh | A quality-oriented starting point for bounded coding; high suits faster, well-specified changes. |
| Complex coding and repository-wide integration | GPT-6.3 Astra or Claude Opus 5.5 | high | Preserve a suitable existing worker; max is exceptional and justified by the work. |
| Small, well-specified execution | Claude Haiku 5.5 or GPT-6 Luna | high | Haiku is the added general execution candidate; Luna remains useful for suitable narrow work and available allowance. |
| Substantial bounded execution | Claude Haiku 5.5 or GPT-6 Luna | xhigh | Choose Sonnet/Astra directly when ambiguity or integration risk needs stronger coding; do not require a failed cheap attempt. |
| Visual detection and identification | GPT-6.1 Terra | low | Fast, economical visual location; use a stronger setting only when it helps the acceptance check. |
| General screenshot/chart interpretation | GPT-6.1 Terra | medium | Use Argon when the task specifically needs more demanding visual interpretation. |
| Difficult OCR, counting and multimodal analysis | Gemini 4 Argon | high | Terra high remains a useful extraction choice; select for workload, latency and allowance. |
| Multistep browser/desktop operation | GPT-6.1 Terra | high | Opus/Sonnet or Argon are alternatives when the actual provider exposes the required image and computer-use tools. Vision accuracy alone is not GUI proof. |
| Professional work across documents and applications | Gemini 4 Argon | high | Terra high is the faster general tool-work choice; compare the required deliverable and account allowance. |
| Long-context analysis, code explanation and multimodal reasoning | Gemini 3.1 Pro | high | Include Pro as a distinct available option; its older benchmarks are not current Argon results. |
| Fast interactive summaries and structured tool work | Gemini 3.8 Flash | low for simple work; medium for tool work | Prefer shallow, checkable tasks; fast token generation does not establish low complete-task cost. |
| High-volume classification, extraction and routing | Gemini 3.5 Flash-Lite | minimal or low, when exposed | Inputs must be narrow and outputs independently checkable; not the default for autonomous administration. |
| Coding within the Cursor/Composer harness | Composer 2.5 | adaptive/provider default | Use through an already-authorized native route that advertises it; do not invent a GPT-style effort value. |
| X/web-grounded work and an additional coding/review perspective | Grok 4.7 | high; xhigh when justified | Verify search tools and sources. Consider Grok Build Fast for bounded coding only when advertised and authorized. |

Effort labels differ across adapters. Use the closest supported control
only when permitted. Explain unsupported requirements instead of silently
dropping them.

## Resolve the actual subscription route

Before dispatch, read the current OpenClaw provider catalog and the capabilities
of the actual target channel. Match model identity, provider/account, subscription
transport, tools and effort support. A listed API model or an available API key
is not evidence that a subscription covers the call.

| Family | Model identity to resolve |
|---|---|
| GPT | gpt-6.3-astra, gpt-6-luna, gpt-6.2-sol, gpt-6.1-terra |
| Anthropic | Claude Fable 5.2, Claude Opus 5.5, Claude Sonnet 5.5, Claude Haiku 5.5 |
| Cursor | Composer 2.5 |
| Grok | Grok 4.7 |
| Gemini | Gemini 4 Argon, Gemini 3.1 Pro, Gemini 3.8 Flash, Gemini 3.5 Flash-Lite |

Treat these as model identities, not universal provider-qualified config IDs.
Resolve aliases and preview suffixes from the live target. For example, a
catalog may expose Gemini Pro as gemini-3.1-pro-preview and a Grok subscription
as an ACP route, rather than their direct API IDs. Preserve that account and
transport identity. Do not use a mutable latest alias as proof of a version.

Use a requested native effort only if the channel actually supports it. Keep
Composer's adaptive control; map Gemini thinking levels and Claude/Grok effort
through the provider's documented interface. A policy preference does not
establish that an adapter forwards the parameter. Report any unsupported
setting rather than silently dropping it or pretending the target accepted it.

Treat the table as a shortlist. Check coverage on the user's actual
subscription. When access, quota or a tool is missing, keep independent work
moving and identify the gap. Do not reconnect accounts or switch to API
billing, another subscription or an aggregator without authorization.

Keep Argon distinct from Carbon and Fable distinct from Mythos. Their names
do not establish entitlement. Check each route before recommending it.
The [November comparison](gpt62-20261117.md) and
[earlier baseline](benchmarks-20261106.md) are historical evidence.
