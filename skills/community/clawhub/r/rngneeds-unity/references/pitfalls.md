# Pitfalls

## `PickValues()` returns a shared list

Do not hold onto the returned list across later picks unless you copy it.

Bad assumption: “I stored the last result, so it is stable forever.”

Safe pattern:

```csharp
var stableCopy = new List<Item>(lootTable.PickValues(3));
```

## Disabled items can silently lower pick counts

Disabled items still occupy probability space.
If selection lands on one, that pick is ignored.

Symptoms:

- requested 100 picks, got about 66
- `PickValue()` returned `null` or `default(T)`

Check `MaintainPickCountIfDisabled` if the design values exact count more than exact distribution.

## Failed single picks can look real for value types

If a failed single pick returns `0`, `false`, or another default value, do not assume it was a valid selection.

Prefer `TryPickValue(out var value)` when success matters.

## Repeat prevention changes feel and distribution

Do not promise “same probabilities, just no repeats” unless you are specifically using `Shuffle` and even then explain the limitation.

- `Spread`: stronger correction, more bias
- `Repick`: lower bias, still altered
- `Shuffle`: better preservation, weaker cross-pick guarantees

## Influence can make preview math look surprising

If one item goes up, other items can effectively go down after normalization.

Common mistaken conclusion: “RNGNeeds ignored my spread.”

Often the real cause is that total effective probability exceeded 100%, so normalization changed the final percentages.

## Spread is in probability units, not percent

`InfluenceSpread` is a `Vector2` from 0 to 1, and it is clamped so `x <= BaseProbability <= y`.

Bad: `SetItemInfluenceSpread(0, new Vector2(-5f, 20f))` silently becomes `(0, 1)`.
Good: for a 0.2 base chance, `new Vector2(0.05f, 0.6f)`.

If the spread seems ignored, check that the base probability sits inside it and that the provider returns values in `-1..1`.

## External providers must be Unity objects

`InfluenceProvider` is stored as a Unity object reference. Assigning a plain C# class that implements `IProbabilityInfluenceProvider` leaves the item uninfluenced. Use a `MonoBehaviour` or `ScriptableObject`, or make the item's value itself implement the interface.

## Value-as-provider overrides external provider

If an item's value implements `IProbabilityInfluenceProvider`, that provider takes precedence over an externally assigned provider.

Debug this first when the wrong influence source seems to be active.

## Units don't change odds

A depletable item with 3 units is not 3 times as likely as one with 1 unit. Units only decide whether the item can still be picked; the chance comes from its probability.

If a "deck" built as one entry per card with `Units` = copies should behave like a real deck, the odds will be off. Use one item per copy, or Card Deck Extensions.

## Depletable items do nothing unless the list is depletable

Setting `item.IsDepletable = true` is not enough by itself.

The parent list also needs `list.IsDepletable = true`.

## Maintain-pick-count can intentionally bend outcomes

`MaintainPickCountIfDisabled` keeps filling until it reaches the requested count.

That is useful, but it no longer represents the same distribution as “pick once and ignore disabled/depleted results.”

## Weighted picks and deck operations solve different problems

Do not answer a top-of-deck or hand/discard workflow with `PickValue()` just because cards are involved.

Use weighted picks for outcome selection.
Use deck extensions for ordered card flow.

If the user says “draw from top”, “put on bottom”, “shuffle deck”, or “move from draw pile to hand”, treat that as a deck-order problem first.

## Shuffle helpers do not use weighted selection

Deck shuffle helpers reorder by seeded index/random operations.

They do **not** consult item probabilities the way `PickValue()` does.

Common mistaken assumption: “My higher-probability card should stay more likely to appear near the top after a shuffle.”

That is not what these helpers are for. They are deck-order tools, not weighted pick tools.

## Manual index traversal is now a fallback, not the default deck answer

Manual traversal still works for custom behavior.

But when the built-in deck helpers already match the gameplay, prefer them over custom loops. They communicate intent better and usually preserve moved `ProbabilityItem<T>` references correctly.

## Deck operations clear pick history

Every deck add, remove or reorder (draw, place, deal, cut, reverse, swap, shuffle) normalizes probabilities, recalibrates weights and **clears the list's pick history**.

That means `LastPickedValue`, repeat prevention, and any logic tied to previous positions start fresh after a deck operation.

## Draw then place can lose a card

`TryPlaceItem...` returns false for a null item, an item already in the target, or when the target's locked items would exceed 100%. If you drew the card first, it is now in neither deck.

Put it back on failure, or use `TryDealItemToDeck(...)`, which checks the target before drawing (it places on the target's **bottom**).

## Very small enabled probability can cause skipped selection

RNGNeeds has fail-safe protection when maintaining pick count would otherwise take too long or hang because enabled probability is tiny.

If nothing is returned and a hint appears in the console, check:

- too few enabled items
- too many disabled/depleted items
- too large pick count
- influenced outcomes driving enabled probability near zero

## Warnings are hidden by default

The default RNGNeeds log level shows Info and Hint messages only. Warnings such as "selection method already registered" stay silent.

While debugging, call `RNGNeedsCore.SetLogLevel(LogMessageType.All)` (from `StarphaseTools.Core`) or raise the level in Preferences > RNGNeeds.

## Keep seed repeats the same roll

`KeepSeed = true` with a fixed `Seed` makes every pick use that seed, so a list returns the same result on every call. It does not produce a varied but repeatable sequence.

For replays, install a custom `ISeedProvider` that draws seeds from your own seeded generator.

## A custom seed provider is reset on entering play mode

RNGNeeds puts the default seed provider back on every play mode entry, including with Enter Play Mode Options and no domain reload. A provider set from editor code, or in a previous play session, is gone.

Set it from runtime code during play (game start, or a `BeforeSceneLoad` `[RuntimeInitializeOnLoadMethod]`).

## History is index-based

History refers to item indices, not immutable IDs.

Removing items can invalidate assumptions about old picks, so do not build persistence logic on raw indices without your own mapping.

## Weights are authoring helpers, not sacred percentages

When weights are converted back to probabilities, rounding and snapping can make the displayed percentages differ slightly from an intended exact decimal setup.

Use precise probabilities when exact percentages matter more than friendly weight editing.
