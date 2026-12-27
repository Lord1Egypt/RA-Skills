---
name: procedural-generation
description: Generate levels, caves, terrain and loot that are reproducible from a seed and always playable - seeded RNG discipline, BSP room-and-corridor dungeons, cellular automata caves, layered noise terrain, wave function collapse, and reachability checks with flood fill. Use when making a roguelike dungeon generator, "random map", "procedural caves", Perlin or simplex noise terrain, daily seed challenges, "same seed gives different levels", or levels that sometimes spawn unreachable rooms.
---

# Procedural generation

A generator is a function `seed -> content` that must be repeatable and must never ship an unplayable result.
Get those two properties right first (RNG discipline and a validation pass), then make the output interesting.
Every technique here follows the same shape: generate, validate, repair or retry with a derived seed.

## Check first

- Engine-neutral; examples are Python and TypeScript. Engine notes checked against Godot 4.4, Unity 6,
  Unreal 5.5.
- Find every random call in the generator path: `grep -rn "random\|Random\|rand(" src/`. Global RNG calls
  (`Math.random`, `random.random`, `UnityEngine.Random`, `randi()`) are the usual reason seeds don't reproduce.
- Decide what must be reproducible: only the layout, or also loot and enemy placement? Shared seeds, daily
  challenges and bug reports need all of it.
- Grid or continuous? Tile games: work on a 2D array, then hand it to the tilemap (Godot `TileMapLayer`, Unity
  `Tilemap`, Phaser tilemaps). 3D: generate a grid or graph, then place modules.
- Load the engine skill for tilemap and mesh APIs: `godot-*`, `unity-*`, `unreal-*`, `phaser-*`,
  `canvas-game-loop`, `bevy-ecs`, `pygame-ce`, `love2d`.

## Playbook

### 1. Seeded RNG discipline

```python
import random, hashlib

def derive_seed(master: int, *labels) -> int:
    """Stable sub-seed per system/level. Same master + labels -> same seed on every platform."""
    h = hashlib.sha256(repr((master, labels)).encode()).digest()
    return int.from_bytes(h[:8], "little")

layout_rng = random.Random(derive_seed(run_seed, "layout", depth))
loot_rng   = random.Random(derive_seed(run_seed, "loot", depth))
fx_rng     = random.Random()        # cosmetic only: never affects gameplay
```

Rules:
1. Pass an RNG instance into every generator function. No global RNG anywhere in the generator.
2. One stream per system (layout, loot, enemies). Then adding a new enemy type doesn't reshuffle every map.
3. Derive per-level seeds from the master seed plus a label, not by drawing from a shared stream.
4. Iterate in stable order: sorted lists, not sets or hash-map order (Python `set`, C# `HashSet`, Lua `pairs`).
5. Do not mix in time, frame count, object addresses or float-sensitive math in the generator.
6. Show the seed to players and in bug reports; accept a typed seed (hash strings: `derive_seed(0, "DAILY-2026-12-21")`).
7. Language RNGs differ. Python's `random` and C#'s `System.Random` produce different sequences; if a seed must
   match across languages (server and client), implement one small RNG yourself (PCG32 or xorshift128+) on both.

Engine equivalents: Godot `RandomNumberGenerator` with `.seed`; Unity `new System.Random(seed)` or
`Unity.Mathematics.Random(seed)` (not the static `UnityEngine.Random` in generators); Unreal `FRandomStream`;
JS has no seedable RNG built in, so write one:

```ts
// mulberry32: small, fast, good enough for level generation (not cryptographic)
function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;      // [0, 1)
  };
}
```

### 2. BSP room-and-corridor dungeons

Best for classic roguelike floors: rectangular rooms, guaranteed connectivity by construction.

1. Start with the map rectangle; split it recursively (along the longer side) until leaves reach a minimum
   size.
2. Place one room inside each leaf with a margin.
3. Walk the tree bottom-up: for each split, connect a room from the left subtree to one in the right subtree
   with an L-shaped corridor. One corridor per split means the rooms form a spanning tree: always connected.
4. Optionally add a few extra corridors for loops (starting value: 10% of room count) so the map isn't a pure
   tree with long backtracks.
5. Verify with flood fill anyway, because later steps (doors, hazards, decoration) can break connectivity.

`scripts/dungeon.py` is a tested, seeded implementation that prints ASCII and checks every room is reachable:

```
python3 scripts/dungeon.py --seed 42                       # 60x30 map, prints digest and "connected: yes"
python3 scripts/dungeon.py --seed 7 --width 80 --height 40 --min-leaf 10
python3 scripts/dungeon.py --check-seeds 0-999             # batch-verify 1000 seeds
python3 scripts/dungeon.py --self-test                     # determinism + 900 maps connected
```

The printed `digest` is a hash of the map: use the same idea in your port to assert determinism in a unit test.

### 3. Cellular automata caves

Organic caves in a few lines. Starting values: 45% initial walls, 5 iterations of the "4-5 rule": a floor cell
becomes wall with 5+ wall neighbours (of 8), a wall cell stays wall with 4+. (Plain "5+ means wall" erodes the
map into one open hall.)

```python
def cave(w, h, rng, fill=0.45, steps=5):
    g = [[1 if (x in (0, w-1) or y in (0, h-1) or rng.random() < fill) else 0
          for x in range(w)] for y in range(h)]           # 1 = wall; border always wall
    for _ in range(steps):
        n = [[0]*w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                walls = sum(g[y+dy][x+dx] if 0 <= x+dx < w and 0 <= y+dy < h else 1
                            for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy)
                n[y][x] = 1 if walls >= 5 or (g[y][x] and walls >= 4) else 0   # new grid, never in place
        g = n
    return g
```

Caves come out as several disconnected pockets. Fix with step 6: keep the largest region and fill the rest, or
tunnel between regions. With the values above the largest region is typically 25-55% of the map; reject maps
under ~25% (starting value) and retry with `derive_seed(seed, "retry", n)`.

### 4. Noise terrain

Noise gives smooth, continuous randomness: height maps, biomes, ore density, wind.

```ts
// Fractal Brownian motion over any 2D noise(x, y) in [-1, 1]
function fbm(noise: (x: number, y: number) => number, x: number, y: number,
             octaves = 5, lacunarity = 2.0, gain = 0.5, scale = 0.01) {
  let amp = 1, freq = scale, sum = 0, norm = 0;
  for (let i = 0; i < octaves; i++) {
    sum += amp * noise(x * freq, y * freq);
    norm += amp;
    amp *= gain;            // each octave contributes less
    freq *= lacunarity;     // and has finer detail
  }
  return sum / norm;        // back to [-1, 1]
}
```

- Starting values above: 5 octaves, scale 0.01 per world unit (features about 100 units across).
- Biomes: sample two independent noise fields (temperature, moisture) with different seeds/offsets and look
  up a biome table. Don't threshold one field into many biomes, it makes concentric rings.
- Islands: multiply height by a falloff from the map centre so edges become ocean.
- Seed noise by offsetting coordinates (`x + seedOffsetX`) or by seeding the permutation table.
- Built-ins: Godot `FastNoiseLite` (resource, `seed` property, Simplex/Perlin/Cellular); Unity
  `Mathf.PerlinNoise` (0..1, not seedable, so offset inputs) or `Unity.Mathematics.noise.snoise`; Unreal
  `FMath::PerlinNoise2D`; JS: write simplex or use an npm package the project already has.
- Chunked worlds: sample noise from world coordinates, never chunk-local ones, or seams appear.

### 5. Wave function collapse (overview)

WFC fills a grid with tiles so that every neighbour pair is allowed by adjacency rules, either written by hand
or learned from an example image. It produces locally coherent content (towns, pipes, cliff tiles) but no
large-scale structure. Use it for decoration and texture inside a layout made by BSP or a graph, not as the
only generator. Algorithm, rule format and contradiction handling:
[references/wave-function-collapse.md](references/wave-function-collapse.md).

### 6. Guarantee reachability

Every generator ends with validation. Flood fill is the workhorse:

```python
from collections import deque

def regions(grid, passable):
    """Label connected passable regions (4-way). Returns list of cell lists, largest first."""
    h, w = len(grid), len(grid[0])
    seen, out = set(), []
    for sy in range(h):
        for sx in range(w):
            if (sx, sy) in seen or not passable(grid[sy][sx]):
                continue
            q, cells = deque([(sx, sy)]), []
            seen.add((sx, sy))
            while q:
                x, y = q.popleft()
                cells.append((x, y))
                for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and passable(grid[ny][nx]):
                        seen.add((nx, ny))
                        q.append((nx, ny))
            out.append(cells)
    return sorted(out, key=len, reverse=True)
```

Checks to run, in this order:
1. Start, exit and every required item/room are in the same region as the player spawn.
2. Use the movement rules the player actually has: 4-way vs 8-way, jump height and gap width for platformers
   (validate with a simple jump-reach graph, not plain flood fill).
3. Locks and keys: each key must be reachable without passing its own lock. Place keys by walking the graph from
   the start with only the doors already unlocked.
4. Pacing limits: path length from start to exit within a range, no dead end longer than N cells.

Repair or retry? Repair (tunnel, remove the blocking tile) when cheap and invisible; otherwise retry with a
derived seed. Cap retries (starting value: 20) and log the failing seed so you can fix the generator.

### 7. Make it feel designed

- Generate structure, then place authored pieces (prefab rooms, vaults, set pieces) into it.
- Use distance-from-start maps (Dijkstra) to place difficulty: easy enemies near the start, treasure in dead
  ends, the boss at the farthest room.
- Weighted tables for loot with "pity" counters so bad streaks are capped.

## Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| Same seed, different level | Global RNG, set/dict iteration, time or float drift in generator | Section 1 rules; hash the output in a test |
| Adding an enemy type changed every map | One shared RNG stream for all systems | Separate derived streams per system |
| Rooms unreachable | Corridors carved before rooms overwritten, or decoration blocks a corridor | Flood-fill validation as the final step |
| Caves full of tiny isolated pockets | CA output not post-processed | Keep largest region, connect or fill the rest |
| Terrain looks like stretched blobs | One octave, or scale too large | fbm with 4-6 octaves; tune scale |
| Visible seams between chunks | Noise sampled in local chunk coordinates | Sample with world coordinates |
| Biomes in concentric rings | Many thresholds on one noise field | Two independent fields plus a lookup table |
| WFC gets stuck | Contradiction with no backtracking | Restart with a derived seed or add backtracking; loosen rules |
| Generator sometimes hangs | Unbounded retry loop | Cap retries; fall back to a known-good seed |

## Done when

- [ ] Generator takes a seed and an RNG instance; no global RNG calls remain (`grep` proves it).
- [ ] A unit test generates the same seed twice and compares a hash of the output.
- [ ] Every generated level passes reachability for spawn, exit and required items using the player's real
      movement rules.
- [ ] A batch run over at least 1000 seeds reports zero invalid levels and no hangs.
- [ ] The seed is visible in debug UI and bug reports, and a typed seed reproduces the level.
