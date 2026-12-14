# GPT-only edition

| Profile | Model | Effort | Use |
|---|---|---|---|
| Daily work and focused research | `gpt-6.3-astra` | `medium` | Preserve useful context across follow-ups. |
| Coordination, integration, planning and difficult decisions | `gpt-6.3-astra` | `high` | Own the decision, review the actual diff and verify the outcome. |
| Exceptional reasoning | `gpt-6.3-astra` | `xhigh` | Use when deeper reasoning materially changes a difficult decision. |
| Supervised implementation | `gpt-6.2-sol` | `medium` | Define the scope and acceptance check. Leave scope changes to the coordinator. |
| Visual detection and identification | `gpt-6.1-terra` | `low` | Locate or identify elements in an image when additional reasoning does not improve the required result. |
| Visual interpretation | `gpt-6.1-terra` | `medium` | Interpret images, charts, drawings and screenshots. |
| Demanding visual extraction | `gpt-6.1-terra` | `high` | Difficult OCR, structured fields, text localization and demanding counting. |
| Multistep computer use | `gpt-6.1-terra` | `high` | Complete desktop or browser operations with several steps and verify the resulting state; use `xhigh` when the quality gain justifies the added cost and wait. |
| Professional work with tools | `gpt-6.1-terra` | `high` | Starting point for tool-based work with documents, spreadsheets, forms and applications that produces a verifiable deliverable. |
| Exceptional Terra execution | `gpt-6.1-terra` | `max` | Use when demonstrated quality gains justify the additional consumption and latency; not a habitual default. |
| Bounded subtask | `gpt-6-luna` | `high` | Narrow, well-specified work with clear ownership and acceptance checks. |
| Defined execution | `gpt-6-luna` | `xhigh` | Implementation or transformation with a concrete outcome and verification. |
| Substantial execution | `gpt-6-luna` | `max` | Justified when deeper effort materially helps a bounded implementation with observable proof. |

Use Terra when operating applications or interpreting visual evidence is
central. Use Luna for mechanical work. Return ambiguous requirements and
integration risks to Astra. Keep tests proportional to the observed behavior.

A workflow involving a screenshot does not by itself require Astra. Select
effort for the particular workload and the required accuracy, cost and latency;
do not apply one effort to every Terra task or infer that more reasoning always
improves the result. These profiles do not override a fixed specialist binding
or the operator's selected main model and effort.


This edition recommends only GPT-6.3 Astra, GPT-6 Luna, GPT-6.2 Sol and
GPT-6.1 Terra. It does not recommend GPT-6 Sol, GPT-5.x or another provider.
An explicit operator selection outside this palette remains authoritative;
report the difference rather than silently rewriting it.

See the [December comparison](routing-20261212.md). The selected efforts remain workload recommendations, not a
claim that every higher setting is better.
