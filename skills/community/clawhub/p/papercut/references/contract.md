# Papercut data contract 1.0.0

**Scope: explicitly requested complete packages or structured JSON.** Plain Markdown lessons use `markdown-lesson.md` and `validate_lesson.py`; they do not require this contract, JSON, geometry, SVG, templates or a cover. For packages containing prose, write the usable Markdown first, then add geometry/assets and align JSON step order with that prose. JSON-only requests need no extra Markdown or generated assets: keep unavailable asset records pending, use a non-ready status, and validate with `--data-only`. User-specified deliverables and directories take precedence.

This is a project-specific contract, not an asserted industry standard. The schema uses JSON Schema draft 2020-12. English keys/enums are stable; text follows `request.locale`. Breaking field or enum changes require a major version; current validator accepts exactly 1.0.0. Do not add unknown fields to this version.

## Package and execution

```
tutorial.json
tutorial.md
assets/
  step-01.svg
  template.svg
  final-preview.svg
  cover.png
```

`cover.png` exists only after real AI generation. `tutorial.md` embeds relative paths for portability. JSON stores package-relative forward-slash paths; no absolute paths, URLs, parent traversal or external asset dependencies. New outputs use a new directory rather than overwriting another tutorial.

Validation dependency: Python 3.10+ and `jsonschema>=4.18,<5`. If missing, install with `python -m pip install "jsonschema>=4.18,<5"` in the active environment. Do not add API keys to JSON. The validator never resolves schema references over the network.

```
python <skill>/scripts/validate_tutorial.py <output>/tutorial.json
python <skill>/scripts/validate_tutorial.py <output>/tutorial.json --data-only
```

The second command checks data only, and explicitly does not prove asset delivery. Exit 0 means the requested automated checks passed, not that the tutorial was physically tested. The validator returns a JSON report. `validation` in tutorial.json records authored review evidence; the CLI does not silently rewrite it.

## Main fields

| Field | Meaning |
|---|---|
| schema_version | Exactly `1.0.0` |
| tutorial_id | Stable lowercase identifier |
| status | draft: being authored; partial: deliverable with requested omissions; ready: all requested assets delivered and geometry/visual reviews passed |
| request | Original text, language, recorded assumptions, `hybrid` or explicitly requested `svg_only` |
| project | Subject, difficulty, minutes, technique, actual stock width/height in mm, gsm and six-digit hex paper color (e.g. `#ba3038`); describe its localized name in materials |
| materials | ID, localized name, positive quantity, localized unit and notes |
| design | Single geometry authority for all states and assets |
| states | Paper and cutting state snapshots, referenced by steps |
| steps | Ordered operations with material/cut/asset references and observable completion checkpoints |
| assets | Actual file inventory plus generation states and optional AI prompts |
| validation | Geometric/visual review and separate physical trial evidence; known limitations |

IDs are unique within each collection. Every design_id equals design.id. Steps have consecutive order 1..N; step N's after-state equals step N+1's before-state. More than one step may share an unchanged state (e.g. preparation).

Asset paths are unique after resolving within the package. The flat renderer additionally requires a distinct diagram asset per step; it preflights every target before writing so reused IDs or paths cannot silently overwrite a preceding step.

## Geometry and state conventions

Coordinates use millimetres, origin top-left, +x right and +y down, within the stock paper. `outline` is a nonrepeated closed polygon bounding the intended retained exterior. For `geometry_type=polygon`, it is the exact exterior. `regions` has one or more keep regions and explicit remove regions for holes. Polygon points close implicitly. Cut paths are **open ordered polylines** (closure must repeat the first point) or an SVG path, exclusively. For curved/complex designs, `geometry_type=svg`, region `svg_path` is authoritative and outline is only a coarse bounding polygon. SVG paths use the same mm coordinates, no hidden transforms.

`minimum_bridge_mm` is a measured narrowest connector, or null when unmeasured/not applicable; it is not a claimed automatic measurement. If a connector matters, measure and review it. Distinguish internal holes from discarded exterior; removing a ring can detach its center. Do not rely on a pretty cover to establish connectedness.

`folds` names the crease endpoints on the original sheet, prose direction, total layers after that fold, and reflection matrix `[a,b,c,d,e,f]`, mapping `x'=a*x+c*y+e`, `y'=b*x+d*y+f`. State `fold_ids` lists active folds in application order; layers reflect that active stack. On unfolding, remove fold IDs and update layers. Cut points remain in original unfolded coordinates; author per-layer SVG transforms manually. The bundled flat renderer rejects folds and SVG geometry. The validator checks references and bounds, not layer intersection physics or SVG path geometry.

States record traced/not traced, completed cut IDs and detachment. Cuts accumulate monotonically: a cut step adds exactly its cut_ids. It may not delete previous cuts, and other actions may not introduce cuts. A final detached state requires all design cuts completed. Folding/unfolding affects layer/fold metadata; finishing does not invent new cuts.

A fold appends one fold ID to the ordered stack; an unfold removes one or more folds from its end. Other actions preserve the stack and layer count exactly.

For the flat renderer, cut polylines partition every exterior polygon edge exactly once in polygon order. Edges already lying on the stock boundary need no cut. Begin at an accessible stock edge, as in the cat fixture. If the whole outline is inset, author an explicit approach cut and custom SVG diagrams; the bundled renderer does not model that approach cut. Coordinates in instructions are measured from the original top-left corner even when the user turns the paper while cutting.

The renderer writes diagram assets and updates their JSON inventory. It resets the visual review to not_checked and ready to draft, because regenerated images need fresh inspection. After inspection, record actual evidence and mark ready only when the complete contract is satisfied.

## Images and readiness

Each step references at least one `step_diagram` derived from geometry and describing its before/after states. One diagram can contain two panels. Required roles: step_diagram per step, printable template, final_preview. Hybrid also requires an AI cover record. All SVG assets carry `data-design-id` matching design.id. Provide line legends: solid dark = trace/outline, numbered dashed = current cut, dotted blue = fold, hatch = discard. Text/shape changes identify the operation in addition to color.

`status=generated` requires a readable file at path. Other asset statuses require null path and an explanatory reason. A prompt lives in `prompt`; it is never treated as an asset path. Failed AI cover yields partial output. `skipped` may be used only for an explicitly declined optional image; SVG-only mode omits the cover. A hybrid ready tutorial must include a generated AI cover. A generated cover must match the final geometry on visual inspection; record any inability to enforce exact topology as a limitation.

The cat fixture is explicitly SVG-only to allow an offline reproducible contract example. Ordinary one-sentence requests default to a Markdown lesson, outside this data contract. Use hybrid only for an explicitly requested mixed/complete image package or AI cover. The fixture does not contain a fabricated AI cover.

## Geometry review and physical trial

`geometry_review` evidence describes connectivity, cut accessibility, bridges and (where applicable) fold-to-unfold correspondence. `visual_review` describes the inspected files and consistency findings. Use not_checked until actually reviewed. `physical_trial` stays not_tested unless someone has really cut this exact design and provided evidence. Required caution is local to the actual action, e.g. keep supporting fingers away from the cut; avoid unrelated warnings.

Automatic checks cover schema, IDs, state transitions, bounds of point geometry, basic polygon self-intersection, cut accumulation, local asset paths, file types and XML parseability. They do not certify print scale, arbitrary SVG geometry, material strength, AI visual fidelity or real-world completion.
