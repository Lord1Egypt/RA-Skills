# Chapter-by-Chapter Writing Framework (on-demand reference)

> Load this reference when expanding or reviewing a specific chapter. Spec consistency rules, tags, and the offline checker usage are in `SKILL.md`.

### Chapter 1 Introduction (80% writable once the topic is frozen)

1. **Background & motivation** (1–1.5 pages): start from a concrete problem ("conventional X suffers from A and B"), land on "this project addresses…". Never open with "With the development of technology".
2. **Literature review** (1.5–2 pages): 3–4 technical lines, each a short paragraph with citations, ending with their shared shortcoming → your entry point. Search terms: topic keywords on IEEE Xplore / Google Scholar / ACM DL (plus your region's national databases if your program requires them).
3. **Objectives** (0.5 page): 3–5 items mapping one-to-one to later chapters (examiners check this against your table of contents).
4. **Report organization** (0.25 page): one sentence per chapter.

### Chapter 2 System Design (writable once the design is justified)

- **Requirements & specifications**: a table — function / metric / verification method (this table is the *contract* between your abstract and your testing chapter)
- **Overall block diagram**: one full page, signal types annotated between modules (analog / digital / comms)
- **Design justification**: **the key scoring point**. For core components, a 2–3 option comparison table (cost / performance / dev difficulty / extensibility) with a reasoned conclusion. Bad: "the MCU I already own is the cheapest". Good: "need to drive a 1.2 A motor with 3.3 V logic → TB6612 (dual H-bridge, no level shifting) beats L298N (large voltage drop, needs 5 V logic)" — the justification table is prepared during selection, then pasted into the report
- **Development environment**: one sentence (toolchain versions), no more

### Chapter 3 Hardware Design (write each section as each schematic is finished)

**Every module follows three layers — skip one and the defense will find it**:

1. **Requirement layer**: what this module must satisfy (current / accuracy / interface levels / response time)
2. **Component layer**: candidate comparison (datasheet parameters), why this part over the others
3. **Circuit layer**: wiring topology, key R/C parameter calculations, decoupling/protection details (flyback diode, pull-up sizing)

**Must-write details** (what separates strong reports from thin ones):
- Power section: consumption budget table (per-module current → battery sizing rationale)
- Sensor signal conditioning: gain calculation, filter cutoff frequency
- Never present vendor HAL libraries as your own workload

### Chapter 4 Software Design (write alongside coding — never in the last week)

- **Main flowchart**: power-on through one complete task, one full page
- **State diagram** (if applicable): every transition condition labeled
- **Key submodules**: filtering, control algorithms, protocol handling — each with input / output / error / boundary conditions in prose
- **Code presentation**: only key snippets (≤20 lines each); meaningful function names (`heater_set_duty(uint8_t duty)`); consistent style; every snippet must be **code you debugged yourself**
- **Interrupt/task priorities**: configuration and rationale (a defense favorite)

### Chapter 5 Testing & Analysis (the workload chapter — heaviest grade weight)

- **Test environment**: photo of the rig + instrument list
- **Per-function tests**: one case table per function —

| Case | Input condition | Expected | Measured | Verdict |
|------|----------|----------|----------|------|
| Temp alarm | threshold 25 °C, heat sensor to 26 °C | beep within 3 s | triggered at 2.1 s | PASS |

(Fill this table **during debugging** — it doubles as your debug log and your report material. Nothing gets invented later.)

- **Error analysis**: measured vs spec deviations and their sources (sensor accuracy / ADC quantization / environmental interference) — never just "within tolerance"
- **Stability test**: continuous-run record (e.g. 8 h, sampled every 10 min, drift statistics) — lifesaving data when asked "did you test long-term operation?"
- **Debug narrative**: 1–2 typical problems you solved (symptom → localization → cause → fix) — the strongest possible proof that the work is yours

### Chapter 6 Conclusion & Future Work (1–1.5 pages)

- Summary: walk the Chapter 2 spec table item by item
- Limitations: honestly state 2 (real ones don't hurt; examiners respect them)
- Future work: concrete and feasible ("add an app for remote monitoring"), never "can be widely applied across industries"

### Abstract & Acknowledgements (written last, read first)

- **The abstract is a 300-word technical contract**: every feature claim carries a quantified metric, and the numbers match the Chapter 2 spec table and the Chapter 5 results — **three-place consistency** is a mandatory pre-defense check
- Keywords 3–5: topic core words + technical words (chip model / algorithm name); not generic words like "microcontroller design"
- Acknowledgements within one page: supervisor / lab / peers, specific and real ("thanks to J. for the PID tuning advice" beats "thanks everyone")
