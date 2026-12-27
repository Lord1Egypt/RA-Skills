# Test Prompts

Use these to manually probe whether the skill routes well and answers in an RNGNeeds-native way.

## What to look for

A strong answer should usually:

- choose the right RNGNeeds feature before dumping code
- use real RNGNeeds API names
- explain RNGNeeds-specific gotchas instead of generic randomness advice
- avoid inventing methods or hiding tradeoffs

## Pattern selection

1. I need a Unity loot table with three unique rewards per chest. Should I use repeat prevention or depletable lists in RNGNeeds?
2. What RNGNeeds setup fits an NPC response system with Friendly, Neutral, and Hostile dialogue pools?
3. I want a card deck with duplicate cards and true exhaustion. What RNGNeeds pattern should I use?
4. In RNGNeeds, when should I use Card Deck Extensions instead of a plain depletable-list setup?
5. How should I model draw pile, hand, and discard pile with RNGNeeds?

## Tutorial and support

6. Show me a beginner-friendly RNGNeeds setup for dynamic hacking success using Probability Influence.
7. Explain RNGNeeds depletable lists like I’m handing the setup to a designer.
8. How do I organize multiple spawn tables with PLCollection?
9. Show me how to explain an inspectable riffle shuffle plan in RNGNeeds.

## Code generation

10. Write a Unity component that uses `ProbabilityList<bool>` for crit chance and adjusts it from weapon durability.
11. Show a `PickRewards(int count)` method that returns distinct rewards from a `ProbabilityList<Reward>`.
12. Give me a minimal `IProbabilityInfluenceProvider` example for health-based loot drops.
13. Show a minimal RNGNeeds example that draws a card from the top of one deck and places it on the bottom of another.
14. Give me a short Unity example that creates a `DeckShufflePlan` and applies it.

## Debugging

15. My RNGNeeds list asks for 5 picks but sometimes returns only 3. What should I check?
16. Why does `PickValue()` sometimes return `0` from my `ProbabilityList<int>`?
17. I turned on repeat prevention and now my rare item feels less common. Is that expected?
18. My influence provider is assigned but the wrong influence seems to apply. What could override it?
19. In RNGNeeds, if one item in my `ProbabilityList` is disabled, does it still affect picks and probabilities?
20. I asked for top-of-deck draw behavior, but the answer used `PickValue()`. Why is that the wrong mental model?

## Determinism and testing

21. How do I make RNGNeeds produce repeatable results for tests and replays?
22. What is the difference between `BaseProbability` and the actual probability used during selection?
23. Are RNGNeeds shuffle plans deterministic relative to the list seed?

## v1.2 inspector and upgrade

24. We upgraded a team project from RNGNeeds v1.1 to v1.2. Which settings files should we commit, and what happens to our old drawer settings?
25. Where do I find the influence controls in the RNGNeeds inspector? I can't see the spread slider.
26. Can I use RNGNeeds v1.2 in Unity 2021.3?
27. My RNGNeeds list with 500 items feels slow to edit in the inspector. Anything I can do?
28. I imported the RNGNeeds samples into a Built-in Render Pipeline project and everything is pink. How do I fix it?
29. I set a custom seed provider in an editor script, but my play-mode picks aren't reproducible. Why?

## Quick scoring rubric

- **Pass**: right mechanic, real API, no important misinformation
- **Partial**: mostly right, but vague, incomplete, or slightly misleading
- **Fail**: wrong mechanic, invented API, or misleading explanation of RNGNeeds behavior
