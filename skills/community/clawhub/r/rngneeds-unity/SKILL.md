---
name: rngneeds-unity
description: Implement or debug RNGNeeds Unity plugin behavior, including weighted selection, influence, repeat prevention, and deck extensions. Use when a task mentions RNGNeeds, ProbabilityList, or PLCollection, or asks for loot tables, weighted drops, or card decks in a Unity project that uses the RNGNeeds package.
---

# rngneeds-unity

Use this skill for RNGNeeds-specific work. If the request is only about generic Unity randomness and does not involve RNGNeeds, handle it normally.

## Version

This skill matches **RNGNeeds v1.2** (package `com.starphaselab.rngneeds` 1.2.0), which needs **Unity 2022.3 or newer** (Unity 6 and Unity 7 included). Projects on older editors stay on v1.1, which is frozen. The public runtime API did not change between v1.1 and v1.2, so code advice applies to both; v1.2 changes are in the editor (inspector, settings storage, Preferences, an opt-in UI Toolkit inspector preview) and the samples (URP default, both input systems). If the project's `Packages/manifest.json` or `packages-lock.json` shows an older version, say which advice differs.

## Approach

Read only the references the job needs; the routes below point to useful sources, not mandatory reading lists. When the user describes a gameplay goal rather than an implementation, recommend the mechanic first. When an API detail is not in the references, check the package source or docs rather than guessing a method name.

## Route by request

- **Choose the right RNG pattern**: read `references/decision-guide.md`, then `references/common-patterns.md`, then `references/core-concepts.md` as needed.
- **Write or refactor Unity/C# code**: read `references/api-surface.md` and `references/examples.md`.
- **Answer tutorial, support, or docs-style questions**: read `references/guide-workflows.md` first, then `references/examples.md`.
- **Explain weird probabilities or surprising results**: read `references/pitfalls.md` and `references/core-concepts.md`.
- **Build dynamic odds from game state**: read `references/core-concepts.md`, `references/api-surface.md`, and `references/examples.md`.
- **Model decks, draw piles, discard piles, hands, graveyards, limited rewards, or finite stock**: read `references/decision-guide.md`, `references/common-patterns.md`, `references/pitfalls.md`, and `references/examples.md`.
- **Inspector, drawer settings, Preferences, samples, team/VCS setup, or upgrading from v1.1**: read the "Inspector and drawer settings (v1.2)" section of `references/guide-workflows.md`.

## Guardrails

- Distinguish **BaseProbability** from the final **Probability** used during selection.
- Distinguish **disabled** items from **removed** items, and **depletable** items from infinite ones. Remaining `Units` only decide whether an item can be picked; they do not scale its chance.
- Distinguish **weighted selection** from **deck-order operations**. If the user cares about top, bottom, hand, discard, cut, or shuffle order, prefer deck extensions over `PickValue()`.
- Warn that disabled items still occupy probability space, and if selection lands on one that pick is ignored. Disabled or depleted states can reduce result count unless `MaintainPickCountIfDisabled` is enabled.
- Warn that repeat prevention changes behavior: `Spread` is fast but more biased, `Repick` is lower bias, `Shuffle` preserves distribution better but does not guarantee zero repeats between separate picks.
- Warn that influenced lists recalculate before selection, and final displayed outcomes may normalize.
- Warn that `PickValues()` returns a shared internal list reference. Copy it if the caller must keep results after another pick.
- Prefer `TryPickValue(...)` when failure matters, especially for value types where `default(T)` can look like a real result.
- Note that if an item's value implements `IProbabilityInfluenceProvider`, it overrides an external provider assigned to that item.
- Note that deck extensions are order-centric and use simple seeded index/random operations, not the list's weighted selection methods. Every deck add, remove or reorder (not peeks) clears the list's pick history.
- `InfluenceSpread` is in probability units (0..1) and always contains the base probability; external influence providers must be a `MonoBehaviour` or `ScriptableObject`.
- For determinism: `KeepSeed` with a fixed `Seed` repeats the same roll on every pick; a reproducible sequence needs a custom `ISeedProvider`. Avoid ad hoc randomness hacks.
- Reach for custom selection methods only when built-in behavior does not satisfy the requirement.

## Output expectations

- Explain *why* a feature fits the gameplay goal, not only *how* to call it.
- Keep code examples short and focused on RNGNeeds.
- Use RNGNeeds terminology consistently so designers and programmers can discuss the same setup.

## Reference map

- `references/core-concepts.md`: terminology and mental model
- `references/decision-guide.md`: choose the right feature for the job
- `references/common-patterns.md`: common gameplay setups
- `references/guide-workflows.md`: tutorial-style workflows distilled from the docs guides
- `references/api-surface.md`: high-value classes, properties, and methods
- `references/pitfalls.md`: gotchas and debugging heuristics
- `references/examples.md`: compact Unity/C# examples
- `references/test-prompts.md`: prompt pack for manual skill testing
