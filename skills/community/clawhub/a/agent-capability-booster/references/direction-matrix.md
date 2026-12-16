# Direction discovery matrix

Use this matrix internally for systematic discovery, not as a compulsory user questionnaire. Select, combine, or extend dimensions according to the original task. Prioritize unresolved high-level intent and delegate implementation details to the executing agent. Do not ask when there is no substantive ambiguity; executable does not necessarily mean direction-aligned. Existing implementations and AI-generated proposals are not automatically user-confirmed preferences.

## General dimensions

| Dimension | Diagnostic question | Example directions |
|---|---|---|
| Purpose and value | What problem should the outcome primarily solve? | Practical use, aesthetics, exploration, commercial conversion, education, research |
| Audience and context | Who uses it, when, and how? | Personal, professional, public, customer, internal team; everyday, exhibition, production |
| Deliverable and use | What final artifact does the user need? | Runnable application, design, report, paper, plan, component, production package |
| Scope and depth | Prototype or complete delivery? | Proof of concept, usable MVP, production product, quality upgrade; local or comprehensive |
| Experience and expression | What should the audience perceive? | Immersion, clarity, efficiency, trust, emotion, visual impact |
| Creativity and autonomy | Which decisions belong to the user or agent? | Fixed theme, open theme, reference style, original exploration, multiple alternatives |
| Priorities and tradeoffs | Which competing goals need prioritization? | Realism vs. expression, efficiency vs. detail, performance vs. fidelity, quality vs. cost |
| Preservation and change | What existing achievements must remain? | Architecture, branding, visual language, interfaces, behavior, data boundaries, compatibility |
| Real constraints | What resources, permissions, or external conditions are known? | Platform, budget, time, dependencies, privacy, copyright, network, hardware |
| Success criteria | What distinguishes completion, excellence, and failure? | Functional acceptance, user feedback, business metrics, expert review, reproducible evidence |
| Failure and rollback | What consequences are unacceptable? | Misleading output, data loss, security flaws, performance regression, goal drift, irreversible changes |

## Visual art and animation

| Decision dimension | Example user-owned directions | Professional deepening (agent-owned) |
|---|---|---|
| Visual representation | Realism or photorealism, stylized realism, abstract or generative art, illustration or stylization | References, form, materials, lighting, color, stylistic consistency |
| Motion expression | Biologically realistic motion, poetic exaggeration grounded in nature, abstract rhythm, dance-like motion | Continuous movement, pose transitions, deformation, timing, inertia, rhythm, physical plausibility |
| Spatial viewpoint | Fixed viewing composition, free 3D observation, first-person immersion, cinematic camera | Perspective, occlusion, scale, depth, camera continuity, compositional stability |
| Emotion and artistic language | Meditative, vital, dreamlike, austere, narrative-driven; or delegated | Light, color, negative space, focal points, pacing, music and sound |
| Interaction relationship | Contemplation, autonomous life, viewer guidance, creative instrument, gamification | Behavior systems, response latency, discoverability, controllability, idle behavior |
| Purpose of the work | Digital art exhibition, brand communication, science education, desktop companion, technical demonstration | Presentation and artistic or functional evaluation appropriate to the context |
| Technical and experience priorities | Maximum visual fidelity, smoothness, portability, offline operation, balanced quality | Profiling, adaptation, fallback strategies, optimization, runtime verification |
| Acceptance | Reference comparison, user perception, blind expert review, functional and performance checks | Continuous recordings, key pose frames, interaction replay, multi-angle review, frame rate and regression |

Visual style and motion style are separate choices. Realistic materials with abstract motion or an abstract fish with realistic biological motion can both be valid. Clarify priorities for hybrids; avoid falsely exclusive options. Do not present a 2D texture as a true 3D material or claim to have observed a video that was not accessible.

## Product design and software development

- Business objectives, primary users, usage scenarios, product positioning, and core task flows.
- Delivery scope (prototype/MVP/complete release), required capabilities, and exclusions.
- Experience direction (professional workspace, lightweight assistant, automation, immersive interaction, etc.), human-agent responsibilities, and error recovery.
- Reliability, security, permissions, concurrency, data lifecycle, existing contracts, platform and deployment constraints.
- Ask about technical directions only when they materially affect compatibility, cost, authorization, or business tradeoffs. The agent investigates and selects frameworks, algorithms, file organization, and ordinary implementation details.
- Align acceptance with functionality, actual execution, boundary scenarios, performance budgets, regression, and delivery evidence. Preserve verified features and protocols in existing projects; do not use prompt expansion as a pretext to refactor the entire system.

## Scientific research and research reports

- Research subject, scientific question, research paradigm (theory, methods, empirical research, evaluation, review), intended contribution, and audience.
- Treat hypotheses as propositions to test rather than conclusions. Distinguish innovations in phenomena, methods, and measurement.
- Scope of prior work, source standards, levels of evidence, competing explanations, and falsifiability.
- Data and experimental resource constraints, reproducibility, ethics, evaluation and statistical design. The agent proposes specific methods after research.
- Preserve a user-specified publication target. Otherwise ask about venue only if it materially changes the research direction, or accept delegation. Never invent deadlines, publications, data, or experiments.

## Business and organizational strategy

- Business objectives (cash flow, growth, brand, validation, profit), customers, and budget decision-makers.
- Value proposition, delivery form, channels, pricing mechanisms, resources, and risk preferences.
- Time horizon, geographic and industry scope, ownership and compliance, unacceptable losses.
- Distinguish market evidence from subjective assumptions. Use verifiable indicators such as real interviews, willingness to pay, collected revenue, and repeat purchases rather than automatically writing a business success story.

## Writing, communication, and education

- Audience, occasion, communication objective, boundaries between facts and opinions, tone, language, genre, and length.
- Brand personality, narrative structure, emotional intensity, intended action, accessibility.
- For educational tasks: learning objectives, starting level, teaching approach, practice, and evaluation.
- Do not substitute impressive terminology for clarity or insert unconfirmed opinions or fabricated experience.

## Other professional tasks

Start from the user's goal and discover domain-specific consequential dimensions. Do not skip discovery merely because a field is absent from this matrix. For high-risk work, do not substitute multiple-choice questions for necessary facts or professional judgment. Do not expand authorization by default when personal preferences, material resources, sensitive information, or external actions are involved.

## Everyday, operational, and cross-tool tasks (OpenClaw and other hosts)

- Scheduling and travel: purpose (rest, efficiency, experience), pace, budget, geography, companion constraints, and whether actual booking is authorized. Planning is not booking.
- Personal assistance and email: goal, recipient relationship, tone, disclosure level, intended action, draft versus send. Separate factual content from wording choices; do not send messages without authorization.
- Recurring information services: information scope, source quality, importance threshold, brief versus detailed analysis, delivery timing and channel, permission for proactive notifications. Do not create tasks or push notifications without authorization.
- Document and knowledge organization: audience, information hierarchy, precision, preservation of original content, intended use, permissions, and update mechanisms. Do not disclose private files by default.
- Existing process optimization: distinguish the actual business objective, user-perceived problem, and internal implementation metrics. Compare real outcomes before and after changes; avoid unauthorized process redesign.

For cross-domain tasks, separate independent value dimensions before allocating the question budget. Let the task determine directions; missing generic fields are not grounds for mandatory questioning.

## Redesign of an existing artwork (additional scan, not a fixed questionnaire)

- Narrative subject: the same character across different worlds; different individuals or forms of the same species; the same motif expressed through different artistic media.
- Chapter relationship: distinct moods within one artistic language; separate visual styles per chapter; evolution from realism to abstraction or vice versa.
- Narrative: contemplative scenes; an explicit narrative arc; a story progressively generated through audience behavior.
- Primary differentiating dimensions: subject form and materials, spatial lighting, motion rhythm, artistic interaction mechanisms, medium, sound. Prioritize decisions that materially change the outcome rather than asking about every dimension.
- Preservation scope: retain existing calligraphy, chapter concepts, 3D movement, and functions, or permit artistic restructuring? Use the user's actual instructions; do not automatically fix directions previously generated by an AI.
- Delivery and performance: desktop-first with mobile compatibility as a non-regression constraint, or equal formal mobile acceptance priority? Distinguish existing support from newly imposed acceptance responsibilities.

When necessary, present these tradeoffs through native questions with short, perceptible outcome descriptions. Allow hybrids and delegation. Where multi-select is unsupported, accept other/free-form answers or split genuinely independent choices.
