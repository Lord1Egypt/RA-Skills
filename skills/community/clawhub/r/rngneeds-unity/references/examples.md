# Examples

## Simple weighted loot roll

```csharp
using RNGNeeds;
using UnityEngine;

public class LootRoller : MonoBehaviour
{
    public ProbabilityList<Item> loot;

    public Item RollOne() => loot.PickValue();
}
```

## Distinct rewards from a finite pool

```csharp
using System.Collections.Generic;
using RNGNeeds;
using UnityEngine;

public class RewardChest : MonoBehaviour
{
    public ProbabilityList<Item> rewards;

    private void Awake()
    {
        rewards.IsDepletable = true;
        rewards.SetAllItemsDepletableProperties(true, 1, 1);
        rewards.MaintainPickCountIfDisabled = true;
    }

    public List<Item> OpenChest(int count)
    {
        rewards.RefillItems();
        return new List<Item>(rewards.PickValues(count));
    }
}
```

This matches the docs-preferred distinct-reward flow more closely than the older pick-then-disable loop. The `new List<Item>(...)` copy matters: `PickValues(...)` returns a shared list that the next pick overwrites.

## Health-based dynamic drop chance

```csharp
using RNGNeeds;
using UnityEngine;

public class HealthManager : MonoBehaviour, IProbabilityInfluenceProvider
{
    public float maxHealth = 100f;
    public float currentHealth = 100f;

    public float HealthPct => currentHealth / maxHealth;
    public float ProbabilityInfluence => Mathf.Lerp(1f, -1f, HealthPct);
    public string InfluenceInfo => $"Health {HealthPct:P0} -> influence {ProbabilityInfluence:F2}";
}
```

Use this with an influenced item whose spread increases the drop chance when the player is hurt.

```csharp
using RNGNeeds;
using UnityEngine;

public class LootDrops : MonoBehaviour
{
    public HealthManager health;
    public ProbabilityList<Item> loot;

    private void Awake()
    {
        // Item 0 is the drop. Spread is in probability units (0..1) and must contain the
        // base probability: with a 0.2 base, influence -1 gives 0.05 and +1 gives 0.6.
        loot.SetItemInfluenceProvider(0, health);
        loot.SetItemInfluenceSpread(0, new Vector2(0.05f, 0.6f));
    }
}
```

Values outside the base probability are clamped (`x` to `0..BaseProbability`, `y` to `BaseProbability..1`), so `new Vector2(-5f, 20f)` silently becomes `(0, 1)`.

## Prevent repeated voice lines

```csharp
using RNGNeeds;
using UnityEngine;

public class UnitAudio : MonoBehaviour
{
    public ProbabilityList<AudioClip> selectResponses;

    private void Awake()
    {
        selectResponses.PreventRepeat = PreventRepeatMethod.Repick;
    }

    public AudioClip GetResponse() => selectResponses.PickValue();
}
```

## Deterministic test setup

`KeepSeed` plus a fixed `Seed` makes **every** pick use the same seed, so the same call returns the same result each time. That is right for "this roll must always give X" tests:

```csharp
using RNGNeeds;

public static class LootTestSetup
{
    public static void FreezeSeed(ProbabilityList<Item> list, uint seed = 1337)
    {
        list.KeepSeed = true;
        list.Seed = seed; // values below 1 are replaced by a new seed
    }
}
```

For a replay where a run of picks must come out the same way every time, give RNGNeeds a seeded sequence instead:

```csharp
using RNGNeeds;

public class ReplaySeedProvider : ISeedProvider
{
    private readonly System.Random _random;

    public ReplaySeedProvider(int runSeed) => _random = new System.Random(runSeed);

    public uint NewSeed => (uint)_random.Next(1, int.MaxValue);
}

// At the start of a run (in play mode):   RNGNeedsCore.SetSeedProvider(new ReplaySeedProvider(runSeed));
// When the run ends:                      RNGNeedsCore.ResetSeedProvider();
// RNGNeeds itself resets to the default provider on every play mode entry.
```

The provider is global: every list without `KeepSeed` draws from it, so the replay only matches if the same picks happen in the same order.

## Multi-stage chest table

```csharp
using System.Collections.Generic;
using RNGNeeds;
using UnityEngine;

public class ItemCollection : ScriptableObject
{
    public ProbabilityList<Item> items;

    public List<Item> PickItems() => new List<Item>(items.PickValues());
}

public class SimpleChest : MonoBehaviour
{
    public ProbabilityList<ItemCollection> weaponCollections;
    public ProbabilityList<Item> armor;

    public List<Item> Open()
    {
        var picked = new List<Item>();

        foreach (var collection in weaponCollections.PickValues())
            picked.AddRange(collection.PickItems());

        picked.AddRange(armor.PickValues());
        return picked;
    }
}
```

## Top-of-deck draw with finite cards

Use deck extensions first when order matters.

```csharp
using RNGNeeds;

public static class DeckDraw
{
    public static ProbabilityItem<Card> DrawOne(ProbabilityList<Card> drawPile)
    {
        drawPile.TryDrawTopItem(out var drawnItem);
        return drawnItem;
    }
}
```

Use manual index traversal only when you need a custom low-level flow that the built-in deck helpers do not cover.

## Move cards between zones

```csharp
using RNGNeeds;

public static class CardFlow
{
    public static bool DrawToHand(ProbabilityList<Card> drawPile, ProbabilityList<Card> hand)
    {
        if (!drawPile.TryDrawTopItem(out var drawnItem))
            return false;

        if (hand.TryPlaceItemOnBottom(drawnItem))
            return true;

        // The target refused the card (for example, locked probabilities over 100%): put it back.
        drawPile.TryPlaceItemOnTop(drawnItem);
        return false;
    }
}
```

`TryDealItemToDeck(...)` does the same draw-to-bottom move and checks the target first, so prefer it when the card should land on the bottom of the other zone.

## Create and apply a shuffle plan

```csharp
using RNGNeeds;
using UnityEngine;

public class DeckShufflePreview : MonoBehaviour
{
    public ProbabilityList<Card> drawPile;

    public void ApplyRifflePlan()
    {
        var plan = drawPile.CreateShufflePlan(DeckShuffleMethods.Riffle);
        Debug.Log($"{plan.DisplayName}: {plan.Steps.Count} steps");
        drawPile.ApplyShufflePlan(plan);
    }
}
```

## Deal directly from one deck to another

```csharp
using RNGNeeds;

public static class DeckTransfers
{
    // Moves the top card of source to the bottom of target. Fails without changing either deck
    // if source is empty or target can't accept the card.
    public static bool MoveTopCard(ProbabilityList<Card> source, ProbabilityList<Card> target)
    {
        return source.TryDealItemToDeck(target, out _);
    }
}
```

## Custom selection method

Only when the built-in methods can't express the rule.

```csharp
using RNGNeeds;
using Unity.Collections;

public class FirstEnabledMethod : ISelectionMethod
{
    public string Identifier => "my-first-enabled";
    public string Name => "First Enabled";
#if UNITY_EDITOR
    public string EditorTooltip => "Always picks the first enabled item.";
#endif

    // RNGNeeds disposes the returned list.
    public NativeList<int> SelectItems(IProbabilityList list, int pickCount)
    {
        var result = new NativeList<int>(pickCount, Allocator.TempJob);
        for (var n = 0; n < pickCount; n++)
        {
            var index = -1;
            for (var i = 0; i < list.ItemCount; i++)
            {
                var selectable = list.IsDepletable ? list.Item(i).IsSelectable : list.Item(i).Enabled;
                if (selectable) { index = i; break; }
            }
            if (index < 0) break;

            result.Add(index);
            var item = list.Item(index);
            if (list.IsDepletable && item.IsDepletable) item.ConsumeUnit();
        }
        return result;
    }
}

// Register once, for example from [RuntimeInitializeOnLoadMethod]:
//   RNGNeedsCore.RegisterSelectionMethod(new FirstEnabledMethod());
//   list.SelectionMethodID = "my-first-enabled";
```

`EditorTooltip` is part of the interface only in the editor, so the `#if UNITY_EDITOR` is required. The built-in methods handle depletion inside `SelectItems`, so a custom method must check selectability and call `ConsumeUnit()` itself, as above.
