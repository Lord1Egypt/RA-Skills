# Evaluation Rubric & Reproducibility Protocol

To keep cross-model comparisons honest and reusable by researchers, editors, and creators, every benchmark run recorded with this repository follows five rules:

1. **Same Prompt, Controlled Parameters**: Use the exact prompt text from `prompts/benchmark-prompts.json` and log the actual model ID, resolution, aspect ratio, duration, audio toggle, and seed (or mark `unknown` if the platform does not expose it).
2. **Never Fabricate Runs**: Unrun cells remain `pending` until an actual generation is completed and reviewed. Official vendor showcase frames included in this repo are explicitly labeled as **reference showcases**, not independent blind test outputs.
3. **Verify Physical Output**: For video outputs, verify actual duration, resolution, frame rate, and audio stream via `ffprobe` rather than trusting the requested duration parameter.
4. **Score Every Dimension Independently (1–5 Scale)**:

| Dimension | 1 (Fail) | 3 (Usable with edits) | 5 (Production-ready) |
| --- | --- | --- | --- |
| **Prompt Adherence** | Misses core subject, setting, or action | Follows main brief but drops secondary constraints | Executes subject, motion, timing, and exclusions cleanly |
| **Temporal / Identity Consistency** | Subject morphs, swaps identity, or flickers | Minor drift in background or secondary details | Face, wardrobe, product geometry stay stable throughout |
| **Camera & Physics** | Unnatural teleporting, broken limbs/objects | Mostly coherent path with minor contact artifacts | Plausible gravity, momentum, reflections, and smooth camera |
| **Audio / Lip-Sync** *(video)* | Desynced or garbled audio | Intelligible audio, slight timing offset | Natural dialogue, ambient cues, and clean lip sync |
| **Lighting & Typography** *(image)* | Muddy lighting or garbled text | Readable text, acceptable light direction | Intentional light contrast, clean surfaces, exact lettering |

5. **Record Attempts-to-Usable**: Log how many generations were needed to obtain one acceptable take — a more realistic production metric than single-run cost alone.
