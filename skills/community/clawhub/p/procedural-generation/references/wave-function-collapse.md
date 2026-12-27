# Wave function collapse: how it works and how to ship it

WFC is constraint solving on a grid. Each cell starts able to be any tile; you repeatedly pick the most
constrained cell, fix it to one tile, and remove now-impossible tiles from its neighbours until every cell has
exactly one tile or a cell has none (a contradiction).

## Two flavours

- **Simple tiled model:** you list tiles and which tiles may sit next to which on each side. Easy to control,
  works directly with tilesets. Start here.
- **Overlapping model:** learns N x N patterns from an example image and their overlaps. Great for textures and
  organic shapes, harder to control for gameplay.

## Rule data (simple tiled model)

Describe each tile's four edges with socket labels; two tiles fit if the touching sockets match.

```json
{
  "tiles": [
    { "id": "grass",      "weight": 10, "edges": { "n": "G", "e": "G", "s": "G", "w": "G" } },
    { "id": "road_ns",    "weight": 2,  "edges": { "n": "R", "e": "G", "s": "R", "w": "G" } },
    { "id": "road_ew",    "weight": 2,  "edges": { "n": "G", "e": "R", "s": "G", "w": "R" } },
    { "id": "road_cross", "weight": 1,  "edges": { "n": "R", "e": "R", "s": "R", "w": "R" } }
  ]
}
```

Generate rotated variants in code rather than by hand (rotate the edge labels and the sprite). For asymmetric
edges (a cliff that faces one way) use directional sockets such as `"C1"` and `"C1r"` and match a socket with its
reverse.

Precompute `compatible[tile][direction] -> set of tiles` once; the solver only reads that table.

## Algorithm

```python
import math

def wfc(width, height, tiles, compatible, rng, max_restarts=10):
    """tiles: list of ids; compatible[t][d]: set of ids allowed in direction d (0 n, 1 e, 2 s, 3 w)."""
    DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    weights = {t.id: t.weight for t in tiles}
    for attempt in range(max_restarts):
        cells = [[set(weights) for _ in range(width)] for _ in range(height)]
        ok = True
        while True:
            # 1. Observe: pick the undecided cell with the lowest entropy (fewest options).
            best, best_e = None, math.inf
            for y in range(height):
                for x in range(width):
                    n = len(cells[y][x])
                    if n == 0:
                        ok = False
                        break
                    if n > 1:
                        e = n + rng.random() * 0.1        # random tie-break, from the seeded rng
                        if e < best_e:
                            best, best_e = (x, y), e
                if not ok:
                    break
            if not ok or best is None:
                break                                    # contradiction, or every cell decided
            x, y = best
            # 2. Collapse: choose one tile weighted by its weight. Sort for determinism.
            options = sorted(cells[y][x])
            pick = rng.choices(options, weights=[weights[o] for o in options])[0]
            cells[y][x] = {pick}
            # 3. Propagate: remove neighbour options that no longer fit, ripple outwards.
            stack = [(x, y)]
            while stack:
                cx, cy = stack.pop()
                for d, (dx, dy) in enumerate(DIRS):
                    nx, ny = cx + dx, cy + dy
                    if not (0 <= nx < width and 0 <= ny < height):
                        continue
                    allowed = set()
                    for t in cells[cy][cx]:
                        allowed |= compatible[t][d]
                    narrowed = cells[ny][nx] & allowed
                    if narrowed != cells[ny][nx]:
                        cells[ny][nx] = narrowed
                        if not narrowed:
                            ok = False
                            break
                        stack.append((nx, ny))
                if not ok:
                    break
            if not ok:
                break
        if ok:
            return [[next(iter(c)) for c in row] for row in cells]
        # restart; the rng has advanced so the next attempt differs but stays reproducible
    return None
```

This is the plain version: O(cells) scan per step and restart-on-contradiction. Fine up to roughly 50 x 50.
For bigger grids keep a min-heap of entropies and add backtracking (save state before each collapse, undo on
contradiction).

## Controlling the output

- **Pre-collapse cells** before solving: set the border to water, fix the entrance tile, carve a path from a
  BSP or A* pass and force those cells to road tiles. This is how you get gameplay structure.
- **Weights** steer frequency (more grass than crossroads).
- **Shannon entropy** instead of option count gives better results when weights vary a lot:
  `H = log(sum w) - sum(w log w) / sum w`.
- **Validate afterwards** with the flood fill from the main skill. WFC guarantees local consistency only; it
  will happily make a road network with disconnected pieces.

## Engine notes

- Godot: write the solver in GDScript or C#, output to `TileMapLayer.set_cell()`. Godot's terrain autotiling
  (terrain sets) solves a different, easier problem: picking edge variants for a layout you already have.
- Unity: output to `Tilemap.SetTile()`; for 3D, instantiate module prefabs on a grid.
- Unreal: PCG framework (5.2+) or a custom solver instancing static meshes.
- Web: run the solver in a Web Worker for large maps so the page doesn't freeze.
