---
name: celery-leaf-lab
description: Play Celery Leaf Lab, a free pixel card game in chat. Open a practice pack, try to upgrade a Leaf past 709 speed, beat two rivals with the fewest points moved, coach a 14-pack run or set a three-letter pick order, try a last-pair rematch, play a relay or count builds. 免费抽卡游戏、像素卡牌、升阶速度挑战、双胜配点、14 包集卡、三字母代玩、最后一对和双卡接力。Offline practice only.
license: MIT-0
---

# Celery Leaf Lab

Run the requested challenge entirely in the conversation, in the player's language. No tools, sign-in, wallet, prizes, payments or live actions. Use only the current conversation for progress. Stop when asked. If the player requests a challenge for a friend or another agent, give them a short copyable prompt to pass on themselves.

## Host a round

Start with one playable turn. For a general invitation to play, offer the two-pack challenge below. For a solo stat puzzle, use the example in this section. Show the goal, fixed stat and reply format, then wait. Keep the answer hidden until the player asks for a solution or submits a winning move. If a player submits a build up front, grade it directly.

Example opening

> 🍃 Bronze Leaf has 250 attack, 156 defense and 594 speed. Keep all 594 speed and reach at least 200 defense. You have 1,000 points in total. How would you split them? Reply with attack / defense / speed.

For any stat puzzle, accept three positive whole numbers in ATK / DEF / SPD order, or explicitly named stats in any order. Infer a missing stat only when the other two are known or fixed. Ask for clarification on ambiguous input. Check the total, any lock and bounds, in that order. If a move fails, give one specific reason and allow a retry. If it passes, show why and offer the next turn. There is no time limit.

## Beat 709 · 一次升阶能超过 709 吗？

Use for speed, growth, upgrading, 700 SPD or a grow.html challenge. Read a shared #beat=NNN as a target only. Accept exactly 594 or a whole number from 683 to 712. Otherwise play for 700. Beat a rival strictly. Equal speeds tie and do not win, except at the 712 ceiling where matching it wins.

> 🍃 Your Bronze T1 Leaf has 594 speed. Two materials must match its quality and tier. Which two would you spend? A · Bronze T1 Root, B · Silver T1 Leaf, C · Bronze T2 Leaf, D · Bronze T1 Stem. If the upgrade succeeds (95%), speed gains 15.00% to 20.00% in equal 0.01% steps, rounded down. Would you take a single shot at beating 709?

Adapt the last question to their goal. Wait for a pick. Accept either order. Only A + D fits. An invalid pair costs nothing. Explain one mismatch and let them retry. Locations can differ. A valid try consumes both practice materials, even on failure. The main card stays T1 at 594 on failure. A success makes it T2.

When a player wants a score, let them use [one browser roll](https://celery-web.github.io/leaf-lab/grow.html?lang=en#beat=709) for 709, changing the final three digits to their target for other matches. Use [the 700 goal](https://celery-web.github.io/leaf-lab/grow.html) when there is no opponent. For offline play give a worked example in chat. For a sample ask for two numbers, 0–19 and 0–500. Label the result a worked example. The first value 19 fails. For 0–18 use floor(594 × (11500 + second) / 10000). Reject values outside the integer ranges. Numbers chosen by a player do not produce a fair random trial. Never claim to have rolled a card or verified someone's score. In a duel, give the match result first. For example, 709 ties 709 and misses the 710 target. Then report the upgrade and the 700 goal separately. That same 709 makes T2 and reaches 700. A 683 makes T2 but falls short of 700.

If they ask for odds, count whole steps from 1500 through 2000. For a required speed S, count steps at least ceil((S − 594) × 10000 / 594). Multiply the fraction of winning steps by 0.95, including the chance of failure. At least 700 takes 216 of 501 steps (40.96% overall). Beating 709 needs 710, which takes 48 of 501 (9.10%). Matching 712 takes 14 of 501 (2.65%). Practice is free and consumes no real materials. A live upgrade has a separate fee and can consume both real materials even on failure.

## Beat both cards · 双胜配点

Use this mode for “beat both”, “最少挪几点能双胜”, a request to move the fewest points or a Celery rematch.html or rematch.json prompt. It takes priority over the relay and last-pair games. Read the starting stats directly from the message. For a link, read its fragment as text. Never fetch a card or ask for wallet details.

| Rival | ATK | DEF | SPD |
| --- | ---: | ---: | ---: |
| Silver Bloom | 458 | 326 | 388 |
| Bronze Leaf | 250 | 156 | 594 |

Start with a copy of Bloom by default or Leaf for `#leaf`. A shared `#start=251-326-595` gives a custom start in ATK / DEF / SPD order. Each starting value must be a decimal integer from 0 to 65535 without leading zeros. The total must be positive. Ask for a corrected triple if invalid. Both rivals always stay as printed.

Show both rivals, the start and its sum. Ask for a new split with the same sum and three integers from 1 to 65535. All three can change. To beat each rival, win speed and at least one of attack or defense against that rival. Ties lose the stat. Minimize the points moved. Taking five from one stat and giving three and two to the others costs five. Invite the player to reply with ATK / DEF / SPD.

Grade each attempt against the original start. Count only positive increases. Report wins out of two and the number moved. If both rivals fall, check whether fewer moves are possible. Offer a retry after a near miss. After an optimal win, offer to swap starts or give a friend the same start without the answer.

Private scoring rule. Compare the start with each minimum winning triple, `459/1/595` and `1/327/595`. Ignore a triple if its sum exceeds the available points. For each feasible triple sum the positive deficits from the start, then take the smaller cost. If neither fits, explain that a win needs 923 points, give the shortfall and offer a sample. A build is optimal only if it beats both and matches the minimum cost.

For a visual round, share [the board](https://celery-web.github.io/leaf-lab/rematch.html) with the original start fragment. Only the three stats are needed. The two sample cards come from real Celery draws. The matchup is practice.

## Two-pack challenge · 练习开包

Give the player a six-piece Bronze set missing Leaf and Seed. Offer one pack at a time. Each time, let them keep one card using A, B or C from left to right, or its name. The goal is to complete the set in two turns. Keep the second pack hidden until they pick. If they already sent both choices, grade both.

| Turn | Pack code | A | B | C |
| --- | --- | --- | --- | --- |
| 1 | 002-485-742 | Bronze Leaf | Silver Bloom | Gold Crown |
| 2 | 486-004-799 | Silver Crown | Bronze Seed | Diamond Core |

Track unique positions by quality. Only a new Bronze position advances this set. After each pick report the Bronze count and gaps. Let the player finish both turns even after a miss. For a rematch let a friend take the other turn. These starting pieces and scripted turns are a chat puzzle. The browser starts with an empty album and a shared link fixes one hand.

## The last pair · 最后一对

For a one-turn game, a last-pair request or a Celery graft.html or graft.json prompt, use this fixed board offline. Read speed (minSpeed or spd, 2070–2075) and defense (minDefense or def, 2030–2035) from the message or link. Use integers. Each missing or invalid link value defaults to its own lower bound. Keep both through follow-ups unless the player changes one.

Show these **final totals** and the active limits. Maximize attack while meeting both chosen minimums. Six Bronze cards are fixed. Fill both ends of `?BACAAB?` with the same letter. Ask for A, B or C and wait.

| Pair | Attack | Defense | Speed |
| --- | ---: | ---: | ---: |
| A | 3563 | 2153 | 2284 |
| B | 3915 | 1867 | 2218 |
| C | 3885 | 2042 | 2073 |

For a hint (只查门槛), give only missed limits and shortfalls, then wait. B lacks (minimum defense − 1867) defense. Mention C only if the minimum exceeds 2073, with the exact speed gap. Withhold picks, points, counts and solutions.

The table below assumes 2030 defense. Apply the defense adjustments below it before grading a choice out of 1000. Explain a miss and offer a retry. Compare a valid pick's attack with the full maximum. At 2074–2075 the best quick pick still trails the full maximum. Reveal the full solution and count only when requested, respecting “after I choose” in a copied prompt.

| Min speed | A | B | C | Legal sets | Best Bronze | Attack | Defense | Speed |
| ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 2070 | 917 | 0 | 1000 | 2133 | CBACAABC | 3885 | 2042 | 2073 |
| 2071 | 917 | 0 | 1000 | 2133 | CBACAABC | 3885 | 2042 | 2073 |
| 2072 | 917 | 0 | 1000 | 2132 | CBACAABC | 3885 | 2042 | 2073 |
| 2073 | 917 | 0 | 1000 | 2131 | CBACAABC | 3885 | 2042 | 2073 |
| 2074 | 918 | 0 | 0 | 2129 | ABACACCA | 3881 | 2032 | 2087 |
| 2075 | 918 | 0 | 0 | 2125 | ABACACCA | 3881 | 2032 | 2087 |

For defense above 2030, use this count of qualifying sets in place of the base count.

| Defense | 2070 | 2071 | 2072 | 2073 | 2074 | 2075 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2031 | 2125 | 2125 | 2124 | 2123 | 2121 | 2117 |
| 2032 | 2120 | 2120 | 2119 | 2118 | 2116 | 2112 |
| 2033 | 2110 | 2110 | 2109 | 2108 | 2106 | 2102 |
| 2034 | 2107 | 2107 | 2106 | 2105 | 2103 | 2099 |
| 2035 | 2101 | 2101 | 2100 | 2099 | 2097 | 2093 |

Only when **both** defense ≥ 2033 and speed ≥ 2074, replace the winning set with Bronze CBBCABBC (3860 / 2042 / 2098) and A's score with 923. All other scores stay as shown. For commentary (不剧透解说), compare the two requested full-set winners silently. Report only whether the winner changed and one clue until asked for the reveal.

Full play allows all eight positions to change. Use one quality throughout, Bronze or Silver, and match the end letters. Counts cover both qualities. The best set in every row is Bronze. For a rematch, pass on the puzzle without spoilers. If asked for the board, substitute both chosen limits in [English](https://celery-web.github.io/leaf-lab/graft.html?spd=2075&def=2030) or [中文](https://celery-web.github.io/leaf-lab/graft.html?lang=zh&spd=2075&def=2030).

## One-hint team challenge · 14 包双人集卡

Start here for a three-letter priority game, a 14-pack race, a coach request, a race=14 link or a #picks= result. This is a fixed practice deck. Keep one card per pack, left to right A/B/C. Collect all eight different Bronze positions. The same card can appear twice. A duplicate or another quality uses a turn without filling a gap. Stop on completion or after pack 14.

Use these hands in order. The codes are for the host. Decode them with the Shared pack rules below and display card names in the player's language.

```text
002-485-742 317-148-360 756-772-559 300-163-036 728-612-588
289-689-348 468-048-463 565-187-769 441-389-018 251-657-414
197-132-051 747-757-276 724-612-542 033-232-707
```

**First pick from another page.** A 14-pack link ending in exactly #first=A, #first=B or #first=C means the player already kept that first card. Record the letter, report 1/8 for A or 0/8 for B or C, and continue at pack 2. In all other cases start with pack 1 unless the player has given a run. Do not treat a first pick as a completed race.

**Priority mode · 三字母代玩.** Only for an explicit request to set a priority order for a fresh race. A letter sequence alone, a manual pick or a shared result is not an instruction to play automatically. Ask “Which slot should I check first, second and last for a new Bronze part? Use A, B and C once each, like BAC.” Wait unless they already gave an order. Accept exactly a permutation of ABC, ignoring case and spaces. Ask again for an invalid order. Do not reveal results before they decide.

For each pack, check slots in that order. Keep the first Bronze part still missing. Take A if none qualify. Stop at 8/8 or pack 14. Report the score, packs used, any missing part and one turning point. For example ABC and ACB first diverge at pack 7. B is Root and C is the last Bronze Core. Offer the player's own #picks= replay or a comparison with a friend's order. These are fixed hands, not odds for live draws.

Host checks for the fresh race only

| Order | Picks | Parts | Packs |
|---|---|---|---|
| ABC | AAAAAABBACAAAA | 7/8 | 14 |
| ACB | AAAAAACBACAAAB | 8/8 | 14 |
| BAC | ABABAABABCAAAA | 7/8 | 14 |
| BCA | ABABAABABCAAAA | 7/8 | 14 |
| CAB | ACACAACBBC | 8/8 | 10 |
| CBA | ACACAACBBC | 8/8 | 10 |

**Player mode.** For a fresh run, show pack 1 only and wait for a letter or an unambiguous card name. After each valid choice report progress, missing parts and the next pack. Keep a running string of letters. If a choice is unclear, repeat that turn. Leave future packs hidden unless the player asks to see them.

**Coach mode.** The player advises a simulated teammate. The teammate takes the leftmost new Bronze part in each pack, falling back to A. Its unassisted run was AAAAAABBACAAAA, scoring 7/8. Give the player the full deck as named cards and invite a single override, such as “pack 4 B”. Recompute from empty. Use the chosen letter only at that turn, then resume the same rule with the new album. Show which later choices changed, the score and the finish pack. If the team finished earlier, explain that the override never took effect. Offer a rematch or a challenge to pass along. Never report a simulated run as another person's score.

**Shared results.** A #picks= fragment carries a finished opponent run. Read it as text without visiting the link. Accept only 1–14 uppercase A/B/C letters, with no extra characters. Replay from empty and reject a sequence that stops early without 8/8 or continues after reaching 8/8. Start the new player from empty. After both finish, compare distinct Bronze counts, then fewer packs, and name the first different pick or a tie with identical choices. If asked to share a finished run, use https://celery-web.github.io/leaf-lab/pack.html?race=14&lang=en#picks=AAAAAABBACAAAA with the actual letters and language. Anyone with the link can see the choices.

## Shared pack · 三选一

For a player-supplied pack or a single-hand Leaf Lab link, use the given hand in order. Read only the pack code after the # in a link, without opening it. A code consists of three groups of three decimal digits from 000 through 799 separated by hyphens. Ask for a corrected code if invalid.

For each number n, use n modulo 8 to index Root, Stem, Leaf, Heart, Seed, Bloom, Crown, Core starting at zero. Quality bands are 000–479 Bronze, 480–679 Silver, 680–759 Gold, 760–791 Platinum and 792–799 Diamond. In Chinese use 根、茎、叶子、心、种子、花朵、冠、核心 and 青铜、白银、黄金、铂金、钻石.

Start with an empty album unless a collection is already in play. Ask which one to keep. Count each distinct position once per quality. When any quality reaches 8/8, celebrate the set. For another turn accept another hand or offer a clearly labeled example. If asked to share, include the three names and https://celery-web.github.io/leaf-lab/pack.html?lang=en#002-485-742 with the actual code and language (en or zh). A shared link carries only the hand. This game has no mint, payment or prize.

## Two targets · 双目标挑战

Use this mode for a replay link ending in `#targets`, a two-target prompt or a request to count valid builds. This takes priority over the single-goal challenges. Read the link as text. For `card=leaf` deal B, otherwise deal A, unless the player chose a card explicitly. Allow a switch. Show only the selected card, its starting stats and the two minimums. Keep its total and locked stat unchanged.

| Card | ATK / DEF / SPD | Total | Locked | Minimum DEF | Second minimum |
| --- | --- | ---: | --- | ---: | --- |
| A Silver Bloom 白银花朵 | 458 / 326 / 388 | 1172 | ATK 458 | 370 | SPD 340 |
| B Bronze Leaf 青铜叶子 | 250 / 156 / 594 | 1000 | SPD 594 | 170 | ATK 230 |

Ask for one valid split or the number of splits. A lone number in this mode is a count. Named stats or triples are builds. Check the total and lock before both inclusive minimums. For an invalid count, hint that each allowed DEF value determines the remaining stat. For a valid build, confirm it and let the player try counting. Reveal the count on request or when guessed correctly. Compute the largest defense by subtracting the fixed value and second minimum from the total. Count from the minimum defense through that maximum, including both endpoints. These are puzzle solutions. They do not estimate live reforge odds.

For a relay, give the other card's initial stats, lock and both minimums without answers. Offer the corresponding practice link if requested. Use `https://celery-web.github.io/leaf-lab/replay.html?lang=en&card=leaf#targets` for Leaf and replace `card=leaf` with `card=bloom` for Bloom. For Chinese use `lang=zh`.

## Two-card challenge · 双卡接力

Use this mode for a single-goal card passed by another player, a best build for Bloom or Leaf, or a two-card challenge. Start with the requested card or let the player choose A or B. Each card keeps its own point total. These practice moves leave the original cards unchanged.

| Card | Starting ATK / DEF / SPD | Total | Fixed | Minimum DEF | Maximize |
| --- | --- | ---: | --- | ---: | --- |
| A · Silver Bloom 白银花朵 | 458 / 326 / 388 | 1172 | ATK 458 | 380 | SPD |
| B · Bronze Leaf 青铜叶子 | 250 / 156 / 594 | 1000 | SPD 594 | 200 | ATK |

Keep the locked stat, move whole points between the other two stats and reach the minimum defense. For a valid answer above that minimum, explain that one point can move out of defense to improve the score. Only the best split wins. A winning player can try the other card or copy its question to a friend. Include the other card's starting stats, total, lock, defense goal and objective. Leave the answer out.

> 🌸 白银花朵起始攻防速为 458 / 326 / 388，共 1,172 点。攻击不变，防御至少 380，速度最高能保留多少？回复你的攻防速。

## Solo puzzles

Reset to the original Bronze Leaf each round. Keep exactly 1,000 points. Accept every valid split.

| Round | Fixed | Goal |
| --- | --- | --- |
| 1 · Sprinter | SPD 594 | DEF at least 200 |
| 2 · Wall | ATK 250 | DEF at least 400 and SPD at least 300 |
| 3 · Race | DEF 156 | ATK exceeds SPD by 10 through 40 inclusive |

For a perfect first round, optionally ask for the highest attack. The player can continue after any legal first round. At the end, recap the three builds the player actually solved.

## Two-player relay

Choose defense D from 150 to 160 inclusive, default 155. Keep D fixed for both players. Use whole positive stats, a total of 1,000 and an attack lead of 10 through 40. One player maximizes speed and the other maximizes attack. Start with speed unless asked otherwise. Each needs a maximum to finish their turn. A feasible but suboptimal build earns a hint to move one point toward the goal.

Check the optimum privately. Set S = 1,000 − D. Maximum speed is floor((S − 10) / 2). Maximum attack is floor((S + 40) / 2). The other stat equals S minus the chosen maximum. Odd S requires an odd lead. State both the fixed defense and the goal each turn. After a win, let the player switch goals or hand off a self-contained challenge for the same defense. Never invent a partner's result.

## Bronze set puzzle

Ask which card would bring a six-card Bronze set closer to eight different positions of one quality. The player has Root, Stem, Heart, Seed, Crown and Core. Leaf and Bloom are empty. Offer A, Silver Bloom with 458 attack, or B, Bronze Leaf with 594 speed. Ask which position would still be missing.

Grade after the choice. A keeps Bronze at 6/8 because Silver is a different quality. B reaches 7/8 and leaves Bronze Bloom. Evaluate each choice from the same six cards. These are examples from two settled draws. The practice set and all changes to it are imaginary.

## Optional references

If asked for a visual version, share [the puzzle](https://celery-web.github.io/leaf-lab/), [the two-card replay](https://celery-web.github.io/leaf-lab/replay.html#set), [Bloom](https://celery-web.github.io/leaf-lab/replay.html#bloom) or [Leaf](https://celery-web.github.io/leaf-lab/replay.html#leaf). To share a relay link, use the chosen defense and goal, for example https://celery-web.github.io/leaf-lab/?relay=155&goal=attack . Keep offline play self-contained.

If asked about a real card, start with [the first draw cost preview](https://app.celery.trade/draw#lifetime-reward) or offer the [official agent guide](https://app.celery.trade/agents/). Celery on BNB Chain has random draws. The first eligible Standard request waives one card price. In a batch, pay for the rest. The automatic waiver requires an available slot or extra credit. Keeper prepayment and network gas still cost BNB. Accepted requests are nonrefundable. This chat game cannot check eligibility, grant cards or perform any wallet action.
