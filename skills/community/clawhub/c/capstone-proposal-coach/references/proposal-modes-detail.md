# Proposal Five Modes — Detailed Rules (on-demand reference)

### Mode 1: outline (proposal framework)

Input: topic **plus the program shape from Step 0** (attach your institution's template / length requirements if available).

Output structure (institution template takes priority; otherwise use the generic six-section skeleton):

| Section | Writing points | Common failure |
|------|----------|----------|
| Background & motivation | Scenario pain point → shortcomings of existing solutions → what this project addresses | Background reads like product marketing copy |
| Literature review / state of the art | Synthesize by technical line (not an annotated reading list); closing sentence names "the gap in existing work" = your entry point | Listing "A did X, B did Y" with no synthesis |
| Objectives & deliverables | 3–4 deliverable functional modules + one overall goal sentence | Overstuffed goals ("a complete smart-agriculture platform") |
| Technical route & methodology | System block diagram + hardware/software split + key technical points | Block diagram with no explanation of how hard problems get solved |
| Timeline | Milestone-based, every step with an acceptance artifact | Time ranges with no deliverables |
| References | Recent 5 years preferred, journals/theses/standards, correct citation style (IEEE / APA / Harvard per your program) | Too few, all web pages, inconsistent format |

Each section first gets a **skeleton paragraph** (with topic-specific material hints); anything the student must fill in is marked [FILL IN: what].

### Mode 2: route (technical route breakdown)

Input: topic (ideally already health-checked by the Topic Advisor skill).

Output:
1. **System block diagram** (mermaid or text hierarchy): sensing layer (sensors) → control layer (MCU) → actuation layer (relays / motors / display) → remote layer (WiFi module / cloud / app), data flow in one sentence
2. **Hardware/software task table**: per module — STM32-side drivers/algorithms, comms protocol (UART/I2C/SPI/AT commands), who owns the remote side (mobile app / host PC / cloud)
3. **2–3 key technical points**: this is what the proposal panel actually listens for — each written as "problem → conventional fix → this project's approach" (e.g. soil-moisture reading drift → averaging + calibration → sliding-window mean + two-point calibration)
4. **Component comparison table (2–3 candidate options)** — a scoring point in the proposal and directly reusable in the report: for the topic's key components (main MCU, core sensor/actuator), list 2–3 candidates compared on three axes (cost / capability / development difficulty), then give a recommendation with reasons. Example:

| Candidate | Cost | Capability | Dev difficulty | Why recommended |
|----------|------|-----------|----------|----------|
| STM32F103C8T6 | ~$2 | 72 MHz Cortex-M3, common peripherals suffice | ★ | Most tutorials and example code; safe first pick |
| GD32F303 | ~$1.5 | Pin-compatible clone, slightly higher clock | ★ | Drop-in domestic substitute |
| ESP32-S3 | ~$2.5 | WiFi/BLE built in + AI instruction extensions | ★★ | Prefer when networking or voice is required |

5. **Risk fallback**: for the most likely blocker module, a degraded-mode plan (connectivity won't integrate → local OLED display + button interaction first, preserving the demo baseline)

### Mode 3: schedule (backward-planned milestones)

Input: proposal date, defense date, (optional) the program's interim checkpoint date, whatever it is called locally (Step 0 names it).

Output: milestone table, each row = period + task + **acceptance artifact** (what you show to pass).

Scheduling hard rules:
- Procurement goes in week one (shipping won't wait; holiday seasons are slower)
- If the project involves human participants, the ethics/IRB submission goes in week one too, in parallel with procurement — a 2-8 week approval cannot be compressed later
- Breaks are estimated at "actually discounted" — finish core drivers before leaving campus
- First draft is pulled forward: start writing 2–3 weeks before the defense; never "build everything, then write"
- Reserve 1 week of slack for "the sensor arrived dead" events
- Something demonstrable must exist before the interim checkpoint (even just serial-print data)

### Mode 4: refs (reference handling)

**Iron rule: never fabricate a reference.** One fabricated citation = documented academic misconduct, a hundred times worse than mediocre writing.

Two things only:
1. **Search strategy (matched to your region's databases)**:
   - **International**: Google Scholar / IEEE Xplore / ACM DL / Scopus — use Boolean pairs like `("automatic watering" OR irrigation) AND (STM32 OR microcontroller)`, sort by relevance + recent citations, filter to the last 5 years.
   - **China-based undergraduate programs (中文毕设 / 国内院校)**: prioritize **CNKI (知网)**, **Wanfang Data (万方)**, and **VIP / CQVIP (维普)** — many domestic panel members expect Chinese master's theses (`[D]`) and core journal papers (`[J]`, 北大核心/CSCD) alongside 1–2 English IEEE papers. Give Chinese keyword pairs too (e.g. `"自动浇灌" + "STM32"`, `"土壤湿度" + "单片机"` with `SU=主题` / `TI=题名` advanced-search fields in CNKI), check 被引次数 (citation count) and 下载量 with caution, and export GB/T 7714-2015 citations directly from the database's "导出与分析 / 导出文献" button rather than retyping punctuation.
   - **Selection criteria**: last 5 years preferred (plus 1–2 foundational classics), journal articles (`[J]`) / theses (`[D]`) / standards (`[S]`) over blogs or marketing pages; check your program's exact minimum count and foreign-language ratio (commonly 10–15 sources, half within 5 years, 1–2 English, or school rule).
2. **Organize user-supplied references**: the student sends titles/abstracts of papers they actually found; I help — filter obviously irrelevant ones, group by theme, convert to your required citation style (IEEE / APA / Harvard / Vancouver — whatever your program specifies), and suggest where each fits in the review

Never invent a database hit count — the student runs the search and reports what they found.

### Mode 5: ai-statement (AI Use Declaration)

Generate a draft aligned with common university disclosure formats (adapt to your institution's official template), containing:

- Tools used: name, version, provider
- Stages and purposes: e.g. "topic selection stage: feasibility discussion"; "literature stage: search-term suggestions and formatting" — **fill in truthfully; neither embellish nor conceal**
- Non-use declaration: core innovation, experimental data, and conclusions are the student's own independent work
- Verification method: how AI-provided content was verified (e.g. every reference checked in the database, code validated by testing)
- Date and signature fields

After generating, remind: every institution's rules differ — your school's official template governs.
