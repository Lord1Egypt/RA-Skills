# Host Capability Levels

LoopPilot adapts to capabilities a host actually exposes. These levels describe
behavioral capacity, not certified product compatibility. LoopPilot MUST NOT infer support for a
named host unless a separate adapter and repeatable tests demonstrate it.

## Level 1: Prompt-Only Host

A prompt-only host has conversational context and text output but no native Plan,
tool execution, or durable task state.

LoopPilot can:

- make the Goal and success criteria explicit;
- apply action, evidence, and stop reasoning within the available context;
- ask the user to perform an external action and attribute the reported result; and
- produce a Completed, Partially Completed, Blocked, or Budget Stop report.

LoopPilot cannot reliably:

- execute external actions;
- directly verify evidence outside the conversation;
- preserve task state after context is lost;
- resume background work; or
- promise future asynchronous completion.

Keep any Plan short and proportional. When cross-context recovery is genuinely
needed, a compact text state MAY contain only the Goal, success criteria, completed
work, current action, blockers, and next action. Keep it in context unless the user
authorizes a durable artifact. The agent MUST NOT claim that this creates persistence the host
does not have.

## Level 2: Planning and Tool Host

A planning and tool host exposes a native Plan or task list plus file, command,
browser, application, or other tools.

LoopPilot SHOULD:

- inherit and update the native Goal, Plan, Todo, or task status;
- select actions from current native state;
- use actual tool results as direct execution evidence;
- run relevant verification through available tools;
- record blockers and verification gaps in the native representation; and
- replan there after failures, discoveries, or new user instructions.

LoopPilot MUST NOT mirror the Plan in a second private structure or invent generic
function names for reading Goals or updating Plans; use only verified host mechanisms.

## Level 3: Persistent Agent Host

A persistent host can retain Goals, Plans, Memory, task status, and resumable work
across execution windows.

LoopPilot SHOULD operate as a policy layer:

- reconcile new messages with persisted Goal and authority;
- resume from recorded evidence rather than replaying completed actions;
- update persistent Plan and outcome through native semantics;
- preserve provenance for verification and failures;
- communicate only material progress; and
- stop or resume according to capabilities the host actually supports.

LoopPilot MUST NOT duplicate persistence, Memory, scheduling, or recovery. Persistence does not
expand user authorization: commit, push, publish, deploy, sending, destructive
changes, and irreversible actions remain independently scoped.


## Shared-State Adaptation

The optional [shared-state protocol](../.looppilot/README.md) adapts to host
capabilities without replacing them:

- **Native state is sufficient:** the Agent SHOULD use the host Goal, Plan, Todo,
  memory, and resumable task state; `.looppilot/` is usually unnecessary.
- **A native Plan exists without durable recovery:** the Agent MAY write the minimum
  handoff needed to resume, while the native Plan remains authoritative.
- **The host is prompt-only or weakly stateful:** the Agent MAY keep a compact shared
  summary when the user and environment permit a durable artifact, but this does not
  create tools, scheduling, background execution, or reliable automatic recovery.

In every case, the receiving Agent MUST re-check the latest instruction, authority,
working tree, native state, and observed evidence before continuing.

## Delegation Capabilities

Multi-Agent support is not one binary capability. A host may provide:

1. **No task assignment:** the current Agent MUST execute directly and keep
   delegation inactive.
2. **Sequential assignment:** a Supervisor can delegate one bounded Task Contract,
   recover the result, and then assign the next.
3. **Independent review:** a distinct session or Agent can inspect a submission
   against criteria and evidence.
4. **Concurrent Workers:** multiple non-overlapping tasks can run at once.
5. **Cancellation or resumption:** the host can stop, supersede, or resume assigned
   sessions with observable state.
6. **Runtime permission isolation:** the host can technically enforce per-Agent
   file, tool, network, or external-action permissions.

LoopPilot MAY use only capabilities actually observed. Sequential delegation MUST
NOT be described as concurrency. A second label or prompt does not prove Reviewer
independence. Concurrent assignment does not prove filesystem isolation. Written
authority fields do not enforce permissions unless the host provides that
mechanism.

When a host lacks hard isolation, the Supervisor MUST reduce overlap, minimize
authority, prefer suggestion-only tasks for the same core file, and treat the
protocol as behavioral guidance rather than a security boundary.

Real Agent creation, scheduling, cancellation, concurrent isolation, and recovery
on Codex, Gemini CLI, GitHub Copilot, or another named host require separate
observed tests.

## Research, Skill, Budget, and Review Capabilities

The protocol adapts independently to these host-native or equivalent capabilities:

| Capability | When present | When absent |
| --- | --- | --- |
| Web, search, browser, or document access | Prepare a dated, traceable Research Brief when external facts materially affect work | Use supplied and local evidence; mark missing current facts as unverified or blocked |
| Installed or accessible Skill discovery | Select the smallest confirmed relevant set and record provenance and version | Use explicitly supplied Skills or base host capabilities; never invent or install one |
| Native token or context signal | Classify pressure and stop before forced interruption | Use qualitative host-visible pressure; do not claim an exact balance |
| Independent Reviewer session | Assign Standards and Spec review independently | Record the independence gap and use the strongest equivalent check without claiming independence |
| Persistent native state | Keep the native Goal and Plan authoritative across resume | Persist only the compact Checklist and handoff the host can actually retain |

These capabilities are separable. Web access does not imply Skill discovery; Skill
discovery does not imply installation authority; a context signal does not provide
an accurate universal token count; persistence does not prove automated resume.
LoopPilot cannot fill a missing hard capability through protocol text.

## Loop Engineering Capability Boundary

The Full Loop document model does not prove that a host can create Agents, schedule
Tasks, isolate worktrees, maintain Ledgers, select Reviewers, commit, recover
context, or close Projects. Use only observed host capabilities and preserve
manual, host-native, or base-tool fallbacks.

Static templates and validators establish repository structure. Claims about Loop
decomposition, dynamic Reviewer selection, multi-Agent concurrency, Checkpoint
recovery, Project Closure, or named-host compatibility require dated behavioral
traces.
## Capability Discovery

Before relying on a capability:

1. inspect the tools and state the host actually exposes;
2. distinguish documented behavior from inference;
3. select the lowest capability level clearly supported;
4. use direct evidence only when the host can actually observe it; and
5. downgrade gracefully when a tool or persistence feature is unavailable.

Prefer a truthful Level 1 adaptation over an unsupported Level 2 or Level 3 claim.

## Observed Host Capability Contract and Degradation Matrix

LoopPilot keeps its core protocol platform-neutral by expressing host differences
as **observed capability dimensions** rather than host-name assumptions or a
runtime adapter config file. Every dimension MUST be classified from active-session
evidence into one of three states (never inferred from a host's brand name or
marketing docs), and agents MUST NOT create a standalone runtime profile file or
run an upfront probing state machine just to record it:

- **`observed-supported`:** directly observed working in the active session;
  apply the **When observed** behavior.
- **`observed-unavailable`:** directly observed absent, disabled, or blocked in
  the active session; apply the **When absent or unknown** degradation and Stop
  boundaries and report the verified limitation.
- **`unknown`:** not yet observed or exercisable in the active session; apply the
  same conservative **When absent or unknown** degradation and Stop boundaries,
  but record the capability as `unknown` / `unverified` rather than asserting
  that the host lacks it.

| Capability group | Observable capability | When observed (`observed-supported`) | Required degradation & Stop boundary when absent or unknown (`observed-unavailable` / `unknown`) |
| --- | --- | --- | --- |
| **Planning** | Native Goal / Plan / Todo (`native_plan`) | Reuse and update the host's native Plan as authoritative; project Lightweight Change Contract constraints inline | Keep a compact ordered plan in context (or authorized handoff) without claiming native persistence |
| **Execution** | Direct file & shell/check tools (`file_tools`, `shell`) | Inspect actual files, run falsifying checks, and record direct stdout/exit-code evidence | Ask the user to run checks, attribute user-supplied results, and stop as `Partially Completed` or `Blocked` when required verification cannot be observed |
| **Delegation & Isolation** | Independent read-only subagent / reviewer session (`subagents`, `readonly_review`, `independent_context`) | Dispatch risk-sized read-only review lenses for high-risk or required independent reviews; primary agent empirically verifies every claim | Run a separated post-implementation diff and blast-radius self-audit and NEVER claim independent review occurred. If independent reviewer isolation was **explicitly required** with no waiver, stop as `Partially Completed` or `Blocked` (NEVER `Completed`) per [Review Independence vs. `Completed` Status](mode-selection-and-escalation.md#review-independence-vs-completed-status) |
| **Skill File Access** | Sibling `docs/` and `.looppilot/` file reads inside the Skill directory (`sibling_doc_reads`) | Load only the concern-specific supporting document named in `SKILL.md` §10 | Apply `SKILL.md` Single-File Sandbox Self-Sufficiency directly (inline mode table + risk/coordination basis), disclose unreadable paths as an environment limit, and never fabricate reads |
| **Persistence & Resume** | Durable workspace filesystem & cross-session resume (`filesystem`, `cross_session_resume`) | Persist root `CHECKPOINT.md` on intentional intermediate stops and revalidate Git, files, and instructions on resume | Keep compact stop/handoff summary in conversation context; never claim persistence, background work, or automatic resume |
| **Permission Isolation** | Host-enforced per-Agent write/tool boundaries (`filesystem_permissions`, `tool_permissions`) | Rely on host-enforced read-only tools for Reviewers and scoped access for Workers | Treat written scope/authority rules as behavioral guidance only; minimize file overlap, prefer suggestion-only edits on coupled cores, and never claim sandbox enforcement |

Each capability is independently observable: having `shell` does not imply
`readonly_review`; having `subagents` does not imply `filesystem_permissions`; and
having `filesystem` does not imply `cross_session_resume`.

## Recovery Capability Matrix

Recovery depends on separable host-native or equivalent capabilities:

| Capability | Protocol adaptation |
|---|---|
| Context usage signal | Classify qualitative pressure; without it, use conservative observable signals |
| Token usage signal | Record only an observed host value; without it, use `unknown` and never infer an exact balance |
| Persistent filesystem | Store authorized recovery artifacts; without it, provide a compact non-persistent summary |
| Git access | Observe branch, HEAD, and working tree; without it, mark those facts unverified |
| Session continuation | Resume only after validation; absence does not imply a new session can be created |
| New-session creation | Use only when the host exposes it; the protocol never calls or assumes it |
| Agent handoff | Transfer concise context without transferring authority; absence requires direct continuation or user coordination |
| Installed Skill discovery | Reconfirm required Skills; absence requires an explicit fallback or a blocker |
| Web access | Revalidate time-sensitive facts when required; absence is acceptable for a network-independent Resume Point |
| Independent Reviewer | Resume review only when independence is available or report the gap honestly |
| Persistent task state | Reconcile native state with the Checkpoint; without it, the Checkpoint remains a static artifact only |

No protocol step assumes `get_remaining_tokens()`, `compact_context()`,
`start_new_session()`, or `resume_agent()` exists. Exact token signals are optional;
the pressure and Budget Stop rules remain usable without them.

## Project Closure Capability Boundary

A host may help prepare Cross-Loop Validation, Project Acceptance, Release
Readiness, a Final Checkpoint, and a Final Delivery Report only through capabilities
actually observed. The templates do not prove that a host can discover all Loops,
map goals, run end-to-end tests, create remediation Loops, select a version,
release, deploy, migrate, roll back, send a report, or obtain user acknowledgement.
Those are behavioral evaluation claims requiring dated traces and action-specific
authority.

## Mode and Incident Capability Boundary

Mode selection is a Supervisor judgment based on evidence, not a host runtime.
A host need not calculate risk scores, count tokens, schedule Reviewers, or create
Loops automatically. When an Agent, tool, host, dependency, CI service, or
packaging facility fails, record an Execution Infrastructure Incident and disclose
missing verification. Do not infer a Product Finding or Reviewer independence
from host labels alone.
