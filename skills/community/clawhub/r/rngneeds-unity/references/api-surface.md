# API Surface

This is a practical subset, not an exhaustive dump. Checked against RNGNeeds v1.2.0. The public runtime API is the same as v1.1, so everything here also works on v1.1 (the Card Deck Extensions arrived in v1.1).

All runtime types are in the `RNGNeeds` namespace.

## `ProbabilityList<T>`

`[Serializable]`, implements `IEnumerable<ProbabilityItem<T>>`, so `foreach` over a list yields its items.

### Core configuration

- `ListName`
- `SelectionMethodID` (unknown or unregistered IDs fall back to the default method)
- `PreventRepeat` (`PreventRepeatMethod.Off`, `Spread`, `Repick`, `Shuffle`; ignored when only one item is enabled)
- `ShuffleIterations` (clamped to 1..5, used by `Shuffle`)
- `PickCountMin`
- `PickCountMax` (returns `PickCountMin` while `LinkPickCounts` is true)
- `LinkPickCounts` (default true: `PickValues()` picks exactly `PickCountMin`)
- `MaintainPickCountIfDisabled` (default false)
- `PickCountCurve`
- `KeepSeed`
- `Seed` (`uint`; read before every pick, regenerated unless `KeepSeed` is true; a value below 1 is always regenerated)
- `CurrentSeed` (read-only, the seed of the last pick)
- `PickHistory`
- `LastPickCount`
- `LastPickedIndex` (-1 when history is empty)
- `LastPickedValue`
- `LastPickedIndices` (shared list)
- `LastPickedValues` (shared list)
- `BaseWeight`
- `WeightsPriority`
- `TotalWeight` (read-only)
- `ItemCount`
- `EnabledItemsCount`
- `UnlockedItemsCount`
- `IsDepletable`
- `IsListInfluenced` (read-only: true when any item is influenced)

### List editing

- `AddItem(T value, bool enabled = true, bool locked = false)` returns the new `ProbabilityItem<T>`. The same value can be added more than once (one item per card copy, for example).
- `AddItem(int index, T value, bool enabled = true, bool locked = false)`
- `AddItem(T value, float baseProbability, bool enabled = true, bool locked = false)`
- `AddItem(T value, int weight, bool enabled = true, bool locked = false)`
- `AddItem(ProbabilityItem<T> item)` (returns `void`)
- `AddItems(IEnumerable<T> values, bool enabled = true, bool locked = false)`
- `AddItems(bool enabled, bool locked, params T[] values)`
- `RemoveItem(ProbabilityItem<T> item, bool normalize = true)`
- `RemoveItem(T value, bool normalize = true)`
- `RemoveItemAtIndex(int index, bool normalize = true)`
- `ClearList()`
- `GetProbabilityItem(int index)`
- `TryGetProbabilityItem(int index, out ProbabilityItem<T> item)`
- `TryGetProbabilityItem(T value, out ProbabilityItem<T> item)`
- `IndexOf(ProbabilityItem<T> item)`

Removing items clears pick history, because history stores indices.

Probabilities when adding: `AddItem(value)` (no probability) gives the new item an equal share and scales the unlocked items down to keep the total at 100% (the first item gets 100%). `AddItem(value, baseProbability)` and `AddItem(item)` add the item as is and do **not** normalize, so call `NormalizeProbabilities()` when you are done unless your values already add up to 1. `AddItem(value, weight)` derives the probability from the weights.

### Probability and weights

- `GetItemProbability(int index)`
- `GetItemBaseProbability(int index)`
- `SetItemBaseProbability(int index, float baseProbability, bool normalize = true)` returns `bool`
- `AdjustItemBaseProbability(int index, float amount)`
- `NormalizeProbabilities()` returns the total as `float`
- `ResetAllProbabilities()`
- `GetItemWeight(int index)`
- `SetItemWeight(int index, int weight)`
- `CalculatePercentageFromWeights()`
- `ResetWeights()`
- `RecalibrateWeights()`

### Item state and influence helpers

- `SetItemEnabled(int index, bool enabled)` returns `bool`
- `SetAllItemsEnabled(bool enabled)`
- `SetItemLocked(int index, bool locked)` returns `bool`
- `SetAllItemsLocked(bool locked)`
- `SetItemProperties(int index, float baseProbability, bool enabled, bool locked)` returns `bool`
- `SetItemInfluenceProvider(int index, IProbabilityInfluenceProvider influenceProvider)`
- `SetItemInfluenceSpread(int index, Vector2 spread)`
- `SetItemInvertInfluence(int index, bool invertInfluence)`

### Selection

- `PickValue()` returns `default(T)` on failure
- `TryPickValue(out T value)`
- `PickValueWithIndex()` returns `(T Value, int Index)`, index -1 on failure
- `TryPickValueWithIndex(out T value, out int index)`
- `PickValues()` (count from `PickCountMin`..`PickCountMax` and `PickCountCurve`)
- `PickValues(int pickCount)`
- `PickValues(int pickCountMin, int pickCountMax)`
- `PickValues(List<T> listToFill)` returns `bool`, appends to the list
- `PickValues(List<T> listToFill, int pickCount)`
- `PickValues(List<T> listToFill, int pickCountMin, int pickCountMax)`

The `List<T>` returned by `PickValues(...)` is the shared `LastPickedValues` list. The `listToFill` overloads copy into a list you own.

### History and diagnostics

- `GetLastPickedIndices(List<int> listToFill)`
- `GetLastPickedValues(List<T> listToFill)`
- `SetHistoryCapacity(int capacity)` (minimum 1)
- `ClearHistory()`
- `RunTest()` returns `TestResults` and prints them. It runs a real selection, so on a depletable list it consumes units.

### Depletable list helpers

- `RefillItems()`
- `SetAllItemsUnits(int units)`
- `SetAllItemsMaxUnits(int units)`
- `SetAllItemsDepletable(bool depletable)`
- `SetItemDepletable(int index, bool depletable = true, int units = 1, int maxUnits = 1)`
- `SetAllItemsDepletableProperties(bool depletable = true, int units = 1, int maxUnits = 1)`
- `GetTotalUnits()` (enabled depletable items only)
- `GetTotalMaxUnits()`

## `ProbabilityItem<T>`

Constructor: `new ProbabilityItem<T>(T value, float baseProbability, bool enabled = true, bool locked = false)`.

### Core properties

- `Value`
- `BaseProbability`
- `Probability` (read-only: base probability, or the influenced probability when the item is influenced)
- `Enabled`
- `Locked`
- `Weight` (read-only on the item; change it with `list.SetItemWeight(...)`)

### Influence

- `InfluenceSpread` (`Vector2` in probability units 0..1: `x` is the lowest and `y` the highest probability influence can reach. It is clamped so `x <= BaseProbability <= y`.)
- `InvertInfluence` (flips the provider's sign for this item: influence `+1` moves it to `InfluenceSpread.x`, `-1` to `InfluenceSpread.y`)
- `InfluenceProvider` (a `MonoBehaviour` or `ScriptableObject` implementing `IProbabilityInfluenceProvider`)
- `ValueIsInfluenceProvider`
- `IsInfluencedItem`
- `GetInfluencedProbability(float influence)`

### Depletable item state

- `IsDepletable`
- `Units` (stock left; only gates whether the item is selectable, it does not change the item's chance)
- `MaxUnits`
- `IsDepleted`
- `IsSelectable`
- `Refill()`
- `SetDepletable(bool depletable = true, int units = 1, int maxUnits = 1)`

## Card Deck Extensions on `ProbabilityList<T>`

Static class `ProbabilityListDeckExtensions`. Use these when the list should behave like an ordered deck, not a weighted table. Top is index `0`, bottom is the last index.

Naming: `...Item` methods take or return `ProbabilityItem<T>` references (card state travels with the card); the same names without `Item` work on raw `T` values. Most methods have a `Try...` variant that returns `bool` instead of failing.

### Peek

- `PeekTopItem()` / `TryPeekTopItem(out item)`, `PeekBottomItem()` / `TryPeekBottomItem(out item)`, `PeekAtItem(index)` / `TryPeekAtItem(index, out item)`
- `PeekTop()` / `TryPeekTop(out value)`, `PeekBottom()` / `TryPeekBottom(out value)`, `PeekAt(index)` / `TryPeekAt(index, out value)`

### Draw (removes from the deck)

- `DrawTopItem()` / `TryDrawTopItem(out item)`, `DrawBottomItem()` / `TryDrawBottomItem(out item)`, `DrawAtItem(index)` / `TryDrawAtItem(index, out item)`
- `DrawTopItems(count)`, `DrawBottomItems(count)`, `DrawAtItems(index, count)` return `List<ProbabilityItem<T>>`
- `DrawAtRandomItem()`, `DrawAtRandomItems(count)`, `DrawAtRandomItems(min, max)` (uniform random position, not weighted)
- Value versions: `DrawTop()`, `TryDrawTop(out value)`, `DrawTop(count)`, `DrawBottom(...)`, `DrawAt(...)`, `DrawAtRandom(...)`

### Place

- `PlaceItemOnTop(item)` / `TryPlaceItemOnTop(item)`, `PlaceItemOnBottom(item)` / `TryPlaceItemOnBottom(item)`, `PlaceAtItem(index, item)` / `TryPlaceAtItem(index, item)`
- `PlaceItemsOnTop(items, preserveOrder = true)`, `PlaceItemsOnBottom(...)`, `PlaceAtItems(index, items, ...)` and their `Try...` versions
- Value versions: `PlaceOnTop(value)`, `PlaceOnTop(values, preserveOrder = true)`, `PlaceOnBottom(...)`, `PlaceAt(index, ...)`, `PlaceAtRandom(value)` and `Try...` versions

Placing fails (the `Try...` version returns false) for a null item, an item already in the target, or when the target's locked items would add up to more than 100%. `PlaceAtItem` clamps the index; `TryPlaceAtItem` is strict.

### Move between decks

- `DealItemToDeck(target)` / `TryDealItemToDeck(target, out item)`: top item of the source onto the **bottom** of the target. It checks the target can accept the card before drawing, so a failed deal leaves both decks unchanged.
- `DealItemsToDeck(target, count)` / `TryDealItemsToDeck(target, count, out items)` (validated as a whole, keeps relative order)
- `DealToDeck(target)`, `DealToDeck(target, count)` (value versions)

### Reorder and shuffle

- `MoveTo(fromIndex, toIndex)` / `TryMoveTo(...)`
- `Swap(indexA, indexB)` / `TrySwap(...)`, `SwapRandom()`
- `Cut(index)` / `TryCut(index)`
- `ReverseDeck()` / `TryReverseDeck()`
- `CreateShufflePlan()`, `CreateShufflePlan(IDeckShuffleMethod shuffleMethod)`
- `ApplyShufflePlan(DeckShufflePlan plan)` / `TryApplyShufflePlan(plan)`
- `ShuffleDeck()` / `TryShuffleDeck()`, `ShuffleDeck(IDeckShuffleMethod)` / `TryShuffleDeck(IDeckShuffleMethod)`
- `RiffleShuffle()`, `OverhandShuffle()`, `CutNearHalf()` and their `Try...` versions

Every add, remove or reorder normalizes probabilities, recalibrates weights and clears pick history.

Seeding: each random deck operation (`CreateShufflePlan`, `ShuffleDeck`, the named shuffles, `DrawAtRandom...`, `SwapRandom`, `PlaceAtRandom`) reads the list's `Seed` once and seeds a `System.Random` from it. Like a pick, that read takes a new seed from the seed provider unless `KeepSeed` is on. So with `KeepSeed` and a fixed `Seed` every shuffle applies the same permutation again (shuffling twice is not the same as shuffling once), and with a custom `ISeedProvider` the shuffles follow its sequence. `ApplyShufflePlan` uses no randomness.

`TryApplyShufflePlan` fails only when the plan's `FinalOrder` length differs from the deck's item count or holds an out-of-range index. It applies positions, not cards: if the deck changed but kept its count after the plan was made, the plan still applies, to the new contents. Create the plan right before applying it.

### Deck shuffle planning types

- `IDeckShuffleMethod`: `Identifier`, `DisplayName`, `DeckShufflePlan CreatePlan(IProbabilityList list, System.Random random)`
- `DeckShufflePlan`: `MethodId`, `DisplayName`, `Steps` (`IReadOnlyList<DeckShuffleStep>`), `FinalOrder` (`IReadOnlyList<int>`)
- `DeckShuffleStep`: `StepType` (`DeckShuffleStepType`), `Description`, `SourceIndices`, `ResultIndices`
- `DeckShuffleMethods`: `Default` (= `Uniform`), `Uniform`, `Riffle`, `Overhand`, `CutNearHalf`
- `DeckShufflePlanDebugExtensions`: `plan.ToDebugString(DeckShufflePrintMode mode = StepsOnly)`, `plan.Log(...)`; `DeckShufflePrintMode` is `StepsOnly`, `StepsWithIndices` or `Full`

## `PLCollection<T>`

`[Serializable]`, so it can be a serialized field and is edited in the inspector like a list of probability lists. Use this when many named lists belong together. Most methods take either an `int` index or a `string` name.

- `Count`
- `AddList(ProbabilityList<T> list, string name = "")`, `AddList(string name = "")`
- `RemoveList(index | name)`
- `GetList(index | name)`, `GetList(index | name, out ProbabilityList<T> list)`
- `SetListName(int index, string name)`, `SetListName(string oldName, string newName)`
- `IsListEmpty(index | name)` returns `(bool ListFound, bool IsEmpty)`
- `ClearCollection()`, `ClearList(index | name)`, `ClearAllLists()`
- `MoveListUp(int index)`, `MoveListDown(int index)`
- `PickValueFrom(index | name, out T value)` returns `bool`
- `TryPickValueFrom(index | name, out T value)` returns `(bool ListFound, bool ValuePicked)`
- `PickValuesFrom(index | name)` returns `List<T>` (null if the list isn't found); also `PickValuesFrom(index | name, out List<T> values)`. Both hand back that list's shared `PickValues()` list, so copy it. `PickValuesFrom(index | name, List<T> listToFill)` appends to your own list.
- `PickValuesFromAll()` (each list's `PickValues()`), `PickValueFromAll()` (one value per list)
- `RefillList(index | name)`, `RefillAllLists()`

## `IProbabilityItemColorProvider` and `IProbabilityItemInfoProvider`

Optional interfaces for item values, used by the inspector (and usable at runtime):

- `Color ItemColor { get; }`: the item's color in the stripe and rows
- `string ItemInfo { get; }`: extra text shown in the item's row

In v1.2 an exception in these (or in `ToString()` / `InfluenceInfo`) is caught by the inspector, shown as a fallback, and logged once.

## `IProbabilityInfluenceProvider`

Implement:

- `float ProbabilityInfluence { get; }`
- `string InfluenceInfo { get; }`

Return a meaningful `-1..1` influence value and a designer-readable explanation. Influence `-1` moves the item to `InfluenceSpread.x`, `1` moves it to `InfluenceSpread.y`, `0` leaves the base probability.

## `ISelectionMethod`

Implement when built-in selection behavior is not enough.

- `string Identifier { get; }`
- `string Name { get; }`
- `string EditorTooltip { get; }`, declared inside `#if UNITY_EDITOR`, so wrap your implementation in the same `#if`
- `NativeList<int> SelectItems(IProbabilityList probabilityList, int pickCount)` (`Unity.Collections`)

Register it with `RNGNeedsCore.RegisterSelectionMethod(...)`, then set `list.SelectionMethodID` to its identifier.

## `ISeedProvider`

- `uint NewSeed { get; }`

Install with `RNGNeedsCore.SetSeedProvider(...)`; restore with `RNGNeedsCore.ResetSeedProvider()`.

Each pick call (`PickValue`, `PickValues(...)`, `TryPick...`) reads one seed, however many values it returns; selection methods then generate from that seed.

RNGNeeds resets to the default seed provider on every play mode entry (also with Enter Play Mode Options and no domain reload), so set a custom provider from runtime code during play, for example at game start or in a `[RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]` method, not from editor code. EditMode tests never enter play mode, so they can set a provider in their setup and reset it in teardown. Registered selection methods are kept across play sessions; registering the same type again replaces the old instance.

## `RNGNeedsCore`

Useful static entry points:

- `DefaultSelectionMethodID`
- `RegisteredSelectionMethods` returns `List<(string Identifier, string Name)>`
- `NewSeed`
- `SetSeedProvider(ISeedProvider seedProvider)`
- `ResetSeedProvider()`
- `RegisterSelectionMethod(ISelectionMethod selectionMethod)`
- `GetSelectionMethod(string identifier)`
- `WarmupHistoryEntries(int count)`
- `SetLogLevel(LogMessageType level)`, `SetLogAllowColors(bool allowColors)`. `LogMessageType` is a `[Flags]` enum in `StarphaseTools.Core` (`Info`, `Hint`, `Warning`, `Debug`, `All`). The default level (Info and Hint) hides warnings, so use `RNGNeedsCore.SetLogLevel(LogMessageType.All)` while debugging. The level can also be set in Preferences > RNGNeeds.
