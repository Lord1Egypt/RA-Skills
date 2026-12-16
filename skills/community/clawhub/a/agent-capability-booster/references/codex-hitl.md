# Codex HITL integration

DAPE v1.2.1 uses a host-aware instruction workflow, not an independently installed UI or MCP service. It does not change Codex's tool availability, client mode or permissions.

- Native structured input: use `request_user_input` only if advertised and permitted in the current turn. Follow the live schema and limits; ask only consequential unresolved directions, with compact effect-based options. In Default mode the host may restrict the tool to optional questions and require continuing after an empty answer. For required decisions use the host-approved direct question path. Never use a preference picker as a permission escalation.
- Plan Mode: read-only discovery, native preference clarification, decision-complete native plan. The host/client must switch to execution mode before file changes. The skill itself cannot switch modes.
- Default Mode: when native input is available, ask relevant optional questions before expensive or direction-dependent work. If unavailable, follow the client's permitted concise conversational fallback. If structured interaction is important, the user may start with Plan Mode and use the client's native implement action. Do not write a fake tool call, mock choices, or claim that a form was rendered.
- Continue after answers using the same confirmed direction state. Unanswered or timed-out input is never confirmation; follow runtime rules and label permitted assumptions.
- Explicit `Return only the prompt` is PROMPT_ONLY. Explicit `$direction-aware-prompt-expansion` followed by a task such as `Improve this HTML` is EXECUTE, subject to current host mode and authorization.

Reference links retained from v1.2.0 (not independently rechecked for this language-only release):
- https://github.com/openai/codex/blob/main/codex-rs/collaboration-mode-templates/templates/default.md
- https://github.com/openai/codex/blob/main/codex-rs/collaboration-mode-templates/templates/plan.md
- https://developers.openai.com/plugins/build/skills

The installed client may differ from main branch; inspect actual availability. No runtime behavior test is claimed.
