# Supplementary Rules: Figures, Formatting, AI-Flavor & Write-As-You-Build

| Type | Standard | Common error |
|----------|------|----------|
| Block diagram | Module names match the text; signal types annotated | Screenshot from a datasheet (similarity + blurry) |
| Schematic | Net labels on key nodes; only the relevant region | Full A3 sheet shrunk to unreadable |
| Flowchart | Timing parameters annotated (sampling period / timeout) | Logic mismatching the actual code |
| Data curves | Axes with units, legend, test conditions stated | No units; watermarked screenshots |
| Rig photos | Well lit, key modules visible, annotation lines welcome | Messy desk background (impression damage) |

**Redraw every figure yourself** (draw.io / Visio / Inkscape) — it avoids similarity hits and forces you to understand each figure. Every figure must survive "why does this look this way?"

- **Your institution's template governs format**: figure numbering (Fig. 3-1 vs Fig. 3.1), citation style (IEEE / APA / Harvard per program), headers/footers — whatever the template says goes
- **Cross-references**: every "as shown in Fig. X" must match the actual figure/section number (most error-prone after the final revision)
- **Three-place consistency**: abstract = Chapter 2 spec table = Chapter 5 results (a guaranteed defense killer if inconsistent)
- **Typos**: print it and read on paper (characters that slide past on screen all show up in print)
- **AI Use Declaration**: if required, honestly state the scope of AI assistance (the Proposal Coach skill drafts one)

**Never finish the build first, then write.** The mapping:
- Topic frozen → write the introduction
- Design justified → write Chapter 2
- Each schematic finished → write that Chapter 3 section
- Each module debugged → fill the test-case table + write that Chapter 4 section
- Integration period → add stability data
- What remains at the end: abstract, conclusion, formatting — **that fortnight of calm is bought in advance**

(When you transcribe AI-assisted framework content into your own prose, follow these — both supervisors and detection tools watch for AI flavor, and your institution watches for undisclosed AI text)

1. **Quantify, don't adjectivize**: not "high accuracy", but "measured error ±0.5 °C"; not "greatly improved efficiency", but "measurement time cut from 10 min to 2 min"
2. **No empty connective scaffolding**: drop the "Firstly… Secondly… In conclusion…" template cadence — engineering reports flow as "requirement → approach → verification"
3. **One information point per sentence**: AI flavor is long sentences nesting long sentences with no information gain. For every sentence ask "what do I lose deleting it?" — nothing means delete
4. **Moderate first person**: "this design uses…", "during debugging I found…" — human traces, not a literature-review robot
5. **Beware AI-invented "facts"**: AI can fabricate pin numbers, parameter values, and references that look plausible — **every technical detail must be checked against your physical rig and the datasheet**. This is the bottom line separating AI-as-assistant from AI-as-ghostwriter
6. **Disclose**: if required, file an AI Use Declaration honestly stating the assistance scope (the Proposal Coach skill drafts one)
