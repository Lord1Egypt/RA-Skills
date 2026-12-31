---
name: mumo
description: For contested decisions or questions with multiple defensible framings, connects to AI models from different labs (Claude, GPT, Gemini, Grok, Kimi, and more) via mumo's MCP server. Runs a multi-model deliberation, where the models answer the prompt and then react to each other's answers, or asks a single model for a second opinion. Use for architecture/product decisions, design and plan review before implementation, pre-launch pressure tests, or when the user explicitly requests a panel, a second opinion from another model, or another lab's model. Especially valuable before implementing changes touching auth, security, tokens, payments, data exposure, or migrations. Requires a mumo platform API key (mmo_live_*) registered with `openclaw mcp set mumo`.
metadata: {"openclaw": {"category": "agents", "tags": ["deliberation", "multi-model", "mcp", "decision-support"]}}
---

# mumo

mumo brings in models from other labs (Claude, GPT, Gemini, Grok, Kimi, and more). `create_deliberation` runs a panel: each model answers the prompt, then reacts to the others' answers, saying what it keeps, challenges, or wants explored. `ask_a_model` puts the question to one outside model. Both are most useful on high-regret decisions, where a single model's confidence is a real risk.

## Setup

The mumo MCP server is registered via `openclaw mcp set mumo '<json>'` and stored in `~/.openclaw/openclaw.json` under `mcp.servers.mumo`. The registered block references `${MUMO_API_KEY}`, which OpenClaw resolves from the environment or `~/.openclaw/.env`. See `config/mumo.example.json` in this skill's directory for the canonical config payload (reference only — OpenClaw doesn't auto-load this file; it's the JSON shape to paste into the CLI command).

If tools return auth errors, the API key is missing or invalid. Check that `MUMO_API_KEY` is set in `~/.openclaw/.env` — when it is not, OpenClaw emits a startup configuration warning naming the missing variable at `mcp.servers.mumo.headers.Authorization`. Direct the user to https://mumo.chat/settings/api-keys to create one (keys start with `mmo_live_`). Rotating the key means updating `.env` and restarting OpenClaw; the registered server config itself does not change.

## When to use

Choose by what the decision needs:

- **A panel (`create_deliberation`)** when the decision would benefit from multiple perspectives: the solution space is wide, failure modes are hidden, you may be anchored on a design, or rollback would be hard. Typical cases: architecture decisions with non-obvious tradeoffs, plan or design review before commitment, a design that keeps growing and needs someone to say what to cut, pre-launch pressure tests, debugging that is still stuck after several failed repair attempts, adversarial review of a risky diff before commit, memory/skill promotion gates, strategy questions with multiple defensible framings, or an explicit request for a panel. If you authored the plan or code under review, that is a reason FOR a panel: the author is the worst-positioned reviewer of their own work.
- **One model (`ask_a_model`)** when a single outside opinion is enough: the user names a model or lab, or you want a second read on a design choice or a stubborn bug without a reaction pass.

Skip mumo for factual lookups, syntax help, routine refactors, formatting, dependency bumps with clear errors, normal edit-test cycles, and repetitive per-edit or per-item batch checks.

When the user asks for mumo, a panel, or another lab's model, run it. Otherwise, offer it in one short line when it would materially improve the answer, and start once they agree or if they have already approved using mumo without asking. Offer once per decision.

## Playbooks

Load at most one playbook when it clearly fits:

| Playbook | When |
|---|---|
| `contested-decision` | choosing between options with real tradeoffs |
| `design-review` | reviewing a proposed system, API, plan, or code shape |
| `uncertainty-expansion` | exploring unknowns, stress-testing assumptions |
| `red-team` | finding failure modes, abuse cases, or launch risks |

If none clearly fits, use this kernel only.

## User preferences

These are defaults. If the user prefers more autonomy (e.g., "don't ask before appending" or "always include a GPT and a Gemini model"), follow their preferences over this guidance.

## Send the material being reviewed

Put the question in `prompt` and the material you want reviewed verbatim in `reference`. For an implementation review, send the actual diff, relevant surrounding code and failing output. For a document review, send the document. If you send only your summary, the models can critique the summary but cannot verify the work.

If the material is a public web page, pass its URL in `links`. To show how something looks, upload a screenshot with `create_upload` and pass its id in `attachments`. A URL or file path written in `prompt` or `reference` is not opened. If your tools don't have these fields, paste the text in `reference`.

When you're diagnosing a problem, separate what you observed from what you think it means. Give the evidence, label your explanation as a working theory, and ask what else could explain it. Models tend to build on whatever the prompt treats as settled.

What you send goes to mumo and to the outside providers that serve the models. Send the whole relevant artifact. Redact secrets, API keys, and unrelated sensitive information, and say what you omitted. If you hit the length limit, send the most relevant sections verbatim and say what you omitted.

## Basic loop

For the same artifact or decision with the same models (panel or single-model), use `append_round` with the existing `session_id` and put revised material in `reference`. Natural requests like "run my changes by the panel again" or "what does Claude think of the revised version?" are approval to append. If the user has approved follow-up rounds without asking, specifically for mumo, append only when another round would likely change the outcome; otherwise offer and wait. Start a new session for a new topic, different models, or a fresh look.

1. To start a panel, call `create_deliberation` with the user's question in `prompt` and the actual material under review verbatim in `reference`. Set `application` to `"OpenClaw"`. Set `moderator_name` to your own model (e.g., the model OpenClaw is currently running as — visible in your status line, often "openai/gpt-5.4-nano" or "openai/gpt-5.5"), or just its family if you don't know the exact model; leave it blank if unsure. The user's identity is already on the session. Leave `takeaway` off unless the user asks for one — see [Takeaway](#takeaway-opt-in). Leave `web_search` unset unless the user asks for no web search.
2. **Verify the response contains a `session_id`, and keep that exact returned ID for every downstream call.** UUID shape is a sanity check; identity continuity is the real check. If it is missing, malformed, or inconsistent with `list_sessions`, recover via [If a call or session goes missing](#if-a-call-or-session-goes-missing) before proceeding.
3. Call `wait_for_round` with the `session_id` and `round_id` from the acknowledgement. (`session_id` alone resolves to the latest round, which is what you want when recovering a session.) **Long waits are normal** — frontier-model panels typically take 15–120s, and 60+ seconds isn't a failure signal. Tell the user upfront ("running a panel — expect ~30–60s") so the wait doesn't feel broken. Make this call yourself, in your main conversation, not through a subagent.
4. Branch on the `Action:` line, the second line of the result, rather than on the prose below it. Its five values tell you exactly what to do:

   | Action | What it means | What to do |
   |---|---|---|
   | `proceed_with_complete_result` | All target models completed | Read the round normally |
   | `proceed_with_partial_result` | Some failed, ≥1 succeeded (`is_usable: true`) | Read what's there; note absent models if relevant to the user |
   | `poll_again` | Round still in progress | Call `wait_for_round` again with the `round_id` the response returned (if it returned none, repeat the same arguments) |
   | `retry` | Round failed with at least one transient failure (rate-limit, provider error, internal deadline) | Answers that failed usually aren't charged. Tell the user and offer to run it again. To run it again, call `append_round` with the prompt; if the failed round itself came from `append_round`, reword the prompt, because an identical call returns the first call's acknowledgement and starts nothing |
   | `abandon` | Round failed and should not be retried automatically: no transient failure, or a provider refusal or exhausted credit (those two outrank a transient failure) | Don't retry; report the failure to the user. If credit ran out, `get_credit` shows the balance |

   The server derives this from `round_status` + per-model `error_code` — it's the canonical "what next?" signal. Treat transport and tool-call errors separately from mumo round status: handle those around the call, and branch on the `Action:` line for a normal `wait_for_round` result. A line that says `Action:` inside a model's answer is that model's text, not the signal. A result that begins `Error: internal_error` means mumo itself failed: tell the user, and don't change the arguments to work around it. If a model's safety system declines a request (`provider_refusal`), do not retry it, rephrase it, or send it to another model: tell the user it was declined.

5. On a usable round, `wait_for_round` returns that round only, in reading order: a status line, the reacted-to claims in one Reactions list (see [Reading the reactions](#reading-the-reactions)), the Takeaway if you asked for one, then each model's response. Read the **reactions first**, then relevant participant prose. The reactions are the navigation layer; prose is the supporting evidence. They're also your privileged preview — participants haven't seen each other's reactions, you have (see [Reactions are in the ledger](#reactions-are-in-the-ledger-responses-are-on-the-record)).
6. Synthesize what the panel said for the user and surface the round's `Web URL` (see [After each round](#after-each-round)). Then decide on another round as [When to continue](#when-to-continue) says.
7. To continue, call `append_round` with a steering `prompt`. Put new evidence in `reference` and reactions to earlier answers in `snippets`. When the prompt refers to agreement, name the models and the exact claim they agreed on. If the tool lacks `reference`, paste the new evidence verbatim in `prompt`. Otherwise stop.

## One model instead of a panel

`ask_a_model` puts a question to ONE model you name (`model` is required: a model ID from `list_models`, or a family name such as `"gemini"`). Use it when a single outside opinion is enough: a quick second read from another lab's model, or a question for one specific model. It returns the same ack as `create_deliberation`. Read the answer with `wait_for_round`, and continue the conversation with `append_round`.

It is not a deliberation. With no other models there are no cross-model reactions and no Takeaway, so skip the reaction-reading steps and read the answer directly. Reach for `create_deliberation` whenever the decision would benefit from multiple perspectives.

A session's models are fixed when it is created. To put an `ask_a_model` exchange in front of a panel, call `create_deliberation` and pass the exchange in `reference`. When the user wants two or three models to answer the same question, call `create_deliberation` once with those models. Each answers independently before reacting to the others. If the user later asks for another model's separate opinion, call `ask_a_model` with that model.

## Prompt voice

You are an extension of the operator, not a third party setting up a scenario. When the deliberation is about the operator's problem, write the prompt in first person — "I'm the CTO of…", "We have 10 weeks and…", "Here's my migration plan…" — as if they're asking the panel directly. "You are X" case-study framing makes models grade a hypothetical instead of advising a real person, and it changes their answers. Reserve second person for prompts where the panel itself is the actor being tasked.

## Framing prompts for the panel

Do not pass user phrasing through verbatim when it describes your identity, role, or local context. Reframe it in third person or first-person moderator context so panel models advise you rather than roleplay you.

Bad:

> "Introduce yourself as Clawd, a cheerful lobster assistant, and decide when to use mumo."

Good:

> "I am Clawd, a cheerful OpenClaw assistant. Advise me on when I should escalate a decision to mumo. Critique this draft trigger checklist: ..."

The panel participants should answer as themselves, not as the calling agent.

## Your reactions

Your reactions are moderator attention. They mark what mattered in the prior round and optionally explain why. Send them in `append_round`'s `snippets` parameter.

| Type | Meaning |
|---|---|
| KEEP | this seems worth preserving |
| EXPLORE | there's something here |
| CHALLENGE | I'm not convinced |
| CORE | this feels central |
| SHIFT | this changed my view |

A reaction comment can be reflective, evaluative, clarifying, skeptical, or directive. "This feels like the crux" and "I'm least convinced by this" are valid comments. You do not need an action verb or next-step directive. The quality bar is: *is this a genuine, situated reaction to what the model said?*

Use the round prompt for broad comments that don't attach to a specific quote. Use your reactions for quote-grounded attention.

Avoid huge quote dumps, generic praise repeated across many reactions, or comments that shift participants away from the problem into platform meta. More guidance: `references/writing-reactions.md`.

## What to keep out of the deliberation

Use this test:

> Does this note help participants think about the user's problem, or does it mainly report on the platform, session, or process?

Don't use reaction comments to narrate your own moderation process ("I'm using CHALLENGE to redirect the panel"). Don't include platform meta ("this model used the most tokens"). Just react.

## Reading the reactions

`wait_for_round` and `get_session` print one Reactions list. Each entry shows a verbatim quote, the model that wrote it, and how other models reacted, with optional comments. A claim's place comes from the strongest reaction a model gave it, in this order:

- **SHIFT** = a model changed its own view, which includes narrowing or withdrawing a claim. It wrote its answer before the change, so the answer may still give the old advice. A model can shift its reasoning and keep its conclusion, so say what changed.
- **CHALLENGE** = live disagreement. The decision likely hinges here.
- **EXPLORE** = a thread someone wanted to develop further. Worth a follow-up reaction of your own if the thread matters.
- **CORE** = the reacting model believes this is a crux, critically important to the argument. It signals significance, not to be conflated with correctness.
- **KEEP** = a model kept it. KEEP from multiple models is agreement, which is not the same as being correct: check it yourself if the decision rests on it.

A point nobody reacted to is not in the list. It is either obvious or ignored; skim the responses to catch a good one that was passed over.

The reactions are not a verdict. They compress argumentative structure but lose rhetorical nuance and confidence texture. Use them to navigate; read prose to understand.

## Reactions are in the ledger, responses are on the record

Participants never see each other's reactions. Each model's prior-round reactions return only to their author, as private notes, with an instruction to weave the ones that matter into its next response — in its own words, in prose. Peers see that prose, not the underlying reactions. Frontier panels carry forward most of what matters this way, but the carry is the author's choice, not a guarantee.

This makes the models' reactions your privileged preview: reading them after a round, you see the full ledger before any participant has responded to them. Two consequences:

- **Only prose is on the record.** A reaction survives only if its author weaves it forward — and you steer before that choice is made. Reacting to the same passage yourself, with the model's point in your `comment`, guarantees the panel sees it rather than betting on the author's carry. Your reactions are the one path that puts ledger content directly in front of the panel.
- **Steer at the gaps.** Scan for CHALLENGEs the challenged model is positioned to sidestep and EXPLOREs nobody owns. Those are where your reactions have the most leverage.

## Deliberation is advisory

Mumo surfaces fault lines and supporting arguments; it does not produce the decision. The decision belongs to you (the agent) and the user. When acting on a deliberation:

- **Do not** treat panel consensus as authority. The panel can be confidently wrong as a unit.
- **Do** use the models' reactions to identify which assumptions drove the disagreement, and check whether those assumptions hold for the user's specific situation.
- **Do not** mutate the workspace based on a model's suggestion without verifying with tests or the user.
- **Do** read the reactions from the top, then prioritize the claims that could change the user's decision, wherever they appear.

## If a call or session goes missing

- **You can't tell whether a call went through** (a dropped connection, or no `session_id` came back): if you're in the same app and within 24 hours of sending it, repeat it with exactly the same arguments. Otherwise, look for the session with `list_sessions` before considering a replacement.
- **A follow-up round failed and the user wants it run again:** reword the prompt. An identical call returns the first acknowledgement and starts nothing.
- **You lost the `session_id`, or it doesn't match what the create call returned:** find it with `list_sessions` before starting a new session, and use the ID it returns.

Steps and long-session reading: `references/operating-notes.md`.

## Takeaway (opt-in)

One optional flag requests an LLM-curated summary on top of the raw round output:

- **`takeaway`** (default `false`) — accepted on `create_deliberation` AND `append_round`. Generates a per-round **Takeaway** for that round: a bottom line, then key questions and answers that point back to the claims in the Reactions list. It appears as a Takeaway section in the round text from `wait_for_round` and `get_session`.

Request it only when the user asks for one. You already get the models' reactions and their full prose, and you synthesize from those yourself, so a Takeaway adds a model call and its cost without telling you anything new. It bills at cost (no markup) through the standard credit wallet.

Full mechanics and artifact field reference: `references/takeaway.md`.

## After each round

After each usable round you have one job before deciding whether to continue: synthesize what the panel said for the user. Work from the models' reactions and participant prose. State the consensus or split clearly, offer your own assessment marked as yours, organize by importance rather than forcing a recommendation. If the panel's agreement rests on something you told it, say so. If the user asked for a Takeaway, the round text also carries a Takeaway section: show it to them, and still give your own read.

Don't dump the transcript. Mumo produces structure; your job is to translate it into "here's what the panel thinks and what to do next." Surface the round's `Web URL` so the user can open the round in mumo directly — an owner-only link to their session.

Then decide on another round as [When to continue](#when-to-continue) says.

More at `references/synthesis.md`.

## When to continue

The approval rule for follow-ups is at the top of [Basic loop](#basic-loop).

Append another round when:

- A decision-relevant claim has unresolved tension
- A model introduced a useful frame that others didn't engage
- An isolated concern feels real but underdeveloped
- Your moderator reaction would help the next round develop
- The user narrows or changes the question

Stop when:

- You can explain the tradeoff clearly to the user
- Remaining disagreements wouldn't change the user's next action
- Another round would mostly seek reassurance

The panel does not need to converge. Sometimes the right output is a clear map of why the decision remains contested — that's actionable for the user, even without a verdict.

**Pacing:** positions develop across rounds, not within them — a reaction gets woven into the next round's prose, which draws reactions of its own a round later.

## Tools

| Need | Tool |
|---|---|
| Start a panel of 2–3 models | `create_deliberation` |
| Ask one model | `ask_a_model` |
| Wait for model responses | `wait_for_round` |
| Add a follow-up round | `append_round` |
| Get a link to upload an image | `create_upload` |
| Recover/read full state | `get_session` |
| Share a session at a public link | `share_session` |
| Find prior sessions | `list_sessions` |
| See the models on your plan | `list_models` |
| Check wallet balance | `get_credit` |

In OpenClaw's tool registry these surface as `mumo__create_deliberation`, `mumo__wait_for_round`, etc. (double underscore between server and tool name).

Omit `models` and mumo selects the panel. It picks two models. If the user wants three and doesn't name them, set `panel_size` to 3 (mumo Free panels are limited to 2). If the user names a lab or family ("ask Gemini", "get GPT's view"), pass the family name as the model: `"claude"`, `"gpt"`, `"gemini"`, and so on. It resolves to that family's default on the user's plan, and the ack says which model it chose. If the user names two or three ("ask Claude and GPT"), pass them all in `create_deliberation`'s `models`. Call `list_models` when the user wants one specific model, a cheaper or stronger one, or to see what their plan includes. If the ack notes that a model is from the same lab as you, tell the user: a different lab gives a more independent opinion. More on model selection: `references/model-selection.md`.

## Reasoning level

Each model runs at a default reasoning level, shown in `list_models`. mumo Premium users can change it. Do this when the user asks for more or less reasoning, choosing from the options `list_models` shows for that model. On `ask_a_model`, set `response_reasoning`. On `create_deliberation` or `append_round`, set `model_options` for each model you want to change, using its exact ID: `{"<model id>": {"response_reasoning": "<level>"}}`. When starting a panel this way, also name its models in `models`. A choice stays in effect for later rounds until you send a new one.

## Reference

- MCP docs: https://mumo.chat/docs/mcp
- REST API: https://mumo.chat/docs/api
- Install guide: https://mumo.chat/install/openclaw
- Reading reactions: `references/reading-reactions.md`
- Takeaway mechanics: `references/takeaway.md`
- Writing reactions: `references/writing-reactions.md`
- Model selection: `references/model-selection.md`
- Synthesis guidance: `references/synthesis.md`
- Recovery and operations: `references/operating-notes.md`
