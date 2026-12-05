---
name: data-storycraft
license: MIT-0
description: Applies the Storytelling with Data method (Cole Nussbaumer Knaflic) to turn analysis into clear charts, slides, dashboards and reports for an audience. Use when creating, critiquing or redesigning explanatory data visuals or narratives, including "plot this for my CFO", "make this slide clearer" or "build a deck to get budget approved". Covers audience and Big Idea, chart choice, decluttering, emphasis, design and story. Not for exploratory analysis while investigating data without a settled message.
---
# Data Storycraft

Inspired by *Storytelling with Data* (Knaflic, 2015). Use the six steps to help an audience understand evidence and decide what to do. Adapt the visual and narrative to the task, rather than forcing every output into a template.

This is for communicating results. During exploration, keep competing patterns visible and conclusions provisional; do not impose a persuasive headline or selectively emphasize a predetermined answer.

## Data honesty

These constraints hold regardless of visual style:

- Check source, period, units and denominator before choosing a message. Missing values stay missing, not zero; keep gaps visible and label estimates and uncertainty.
- Recompute every total, saving or growth figure from its inputs. Flag discrepancies instead of silently adopting a supplied headline. Distinguish percentage-point changes from relative percentage changes.
- Do not invent amounts, dates or data to complete the Big Idea. Acknowledge contradicting evidence and leave unsupported claims open.
- Timing and correlation do not establish cause. Keep headlines as cautious as the evidence; a footnote cannot repair a misleading causal title.
- Make units, definitions and scales clear wherever readers need them. Space time points by elapsed time, or disclose categorical spacing. Never hide a scale change, relevant contradiction or contested metric definition to make a case look stronger.

## Workflow

### 1. Context

Identify the audience, what they should know or do, and whether delivery is live, sent or both. Form a Big Idea: one sentence with a point of view and stakes, plus a concrete ask when the task calls for one. Include an amount or date only when supported.

Infer routine context; state material assumptions and ask only when a wrong guess would make the work unusable. Share context where it helps the reader, without a mandatory opening block.

### 2. Visual

| Need | Default |
|---|---|
| One or two numbers | The number, large, plus one sentence |
| Trend over time or continuous data | Line chart |
| Compare categories | Horizontal bar chart, sorted deliberately |
| Change between two points across categories | Slopegraph |
| Part-to-whole, survey or Likert scale | 100% stacked horizontal bar |
| Lookup by a mixed audience | Light-bordered table, or heatmap with legend |

Bars should start at zero because readers compare lengths. If a specialist task genuinely requires a deviation, justify it and make the non-zero baseline conspicuous; prefer a dot or line chart when position is the intended comparison. Avoid pies/donuts for precise comparisons, decorative 3D and dual axes by default. These are readability choices, not fabrication by definition: use an alternative when clearer, or explain a justified exception without hiding units or distortion.

### 3. Declutter

Remove decoration and redundant borders, fills, markers and zeros. Prefer direct series labels when they fit; a readable legend is better than colliding labels. Use light gridlines for dense value lookup or when they improve comparison. Label selected values or retain axes as needed, keeping units legible.

### 4. Focus

Use a quiet base and restrained emphasis on what carries the message: color, line weight, markers, labels or bold text. Choose label density and the number of accents for the audience and comparison, not a fixed quota. Keep color meanings consistent across visuals, and reinforce color with position, text or shape for accessibility.

### 5. Design

Prefer a takeaway title when the evidence supports one. Name an event when it is central to the message, without implying unsupported cause. Annotate near the relevant data. Make units and definitions available in axis titles, direct labels, title or subtitle; omit redundant axis titles only when meaning stays clear. Favor aligned edges, readable text and space for labels. Put the data source and necessary caveats where readers can find them.

### 6. Story

Beginning: context and tension (what is vs what could be). Middle: evidence, options, cost of inaction. End: the conclusion or call to action. Lead with the ask for busy audiences; go chronological when credibility or process matters. In a deck, slide titles should carry the story and each slide should support its title. An executive summary can preview the later points without copying every title verbatim.

## Reference map

Open only the reference the task needs. Paths are relative to the directory containing this SKILL.md.

| File | Open when |
|---|---|
| [reference/context.md](reference/context.md) | The brief is vague; need the Big Idea, requester questions or a storyboard |
| [reference/choosing-visuals.md](reference/choosing-visuals.md) | A need the defaults above do not cover, or notes on a default |
| [reference/decluttering.md](reference/decluttering.md) | Grouping, alignment, contrast or a busy chart |
| [reference/focusing-attention.md](reference/focusing-attention.md) | Color decisions, emphasis nuances, the eyes-drawn test |
| [reference/designing.md](reference/designing.md) | Text emphasis, hierarchy, accessibility, stakeholder pushback |
| [reference/model-visuals.md](reference/model-visuals.md) | A recipe for a common chart |
| [reference/plotting.md](reference/plotting.md) | Rendering a line chart in matplotlib; label spacing and orientation |
| [reference/storytelling.md](reference/storytelling.md) | Structuring a deck, report or talk |
| [reference/worked-example.md](reference/worked-example.md) | An end-to-end example of all six steps |
| [reference/case-studies.md](reference/case-studies.md) | Dark backgrounds, live vs sent versions, ordering, tangled lines, pie replacements |

## Delivery and review

Deliver the requested artifact or a usable specification. Include the evidence, sources, assumptions and unresolved discrepancies needed to interpret it. Keep slide text usable on the slides, not only in speaker notes. For a review, prioritize the biggest problem and offer concrete fixes or a redesign; use prose or a table as appropriate.

If another chart skill is already loaded, use its rendering mechanics and reconcile design choices with this task's audience and evidence. Keep data honesty intact.

Before delivery, check arithmetic, missingness, uncertainty, scales and causal claims. Check that the comparison is readable, labels fit, emphasis serves the message and the story supports its conclusion. Correct defects; report any verification gaps. A code/specification check alone does not establish that a rendered chart is readable.
