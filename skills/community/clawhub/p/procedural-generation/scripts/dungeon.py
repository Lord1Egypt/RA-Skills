#!/usr/bin/env python3
"""Seeded BSP room-and-corridor dungeon generator with a connectivity check.

The same --seed and size always produce the same map (all randomness comes from one
random.Random instance; nothing reads the global RNG, the clock or set ordering).
After generating, a flood fill from the first room verifies that every room is reachable.

Examples:
  python3 dungeon.py --seed 42
  python3 dungeon.py --seed 42 --width 80 --height 40 --min-leaf 8
  python3 dungeon.py --check-seeds 0-499        # verify many seeds, print only a summary
  python3 dungeon.py --self-test

Output legend: # wall, . floor, + room centre of the first room (flood-fill origin).
Exit codes: 0 ok, 1 a map failed the connectivity check, 2 bad arguments.
Standard library only (Python 3.9+).
"""
import argparse
import hashlib
import random
import sys
from collections import deque
from typing import List, Optional, Tuple

WALL, FLOOR = "#", "."


class Rect:
    __slots__ = ("x", "y", "w", "h")

    def __init__(self, x: int, y: int, w: int, h: int):
        self.x, self.y, self.w, self.h = x, y, w, h

    def center(self) -> Tuple[int, int]:
        return self.x + self.w // 2, self.y + self.h // 2


class Leaf:
    def __init__(self, rect: Rect):
        self.rect = rect
        self.left: Optional["Leaf"] = None
        self.right: Optional["Leaf"] = None
        self.room: Optional[Rect] = None

    def split(self, rng: random.Random, min_leaf: int) -> bool:
        r = self.rect
        # Split across the longer side so leaves stay roughly square.
        if r.w > r.h * 1.25:
            horizontal = False
        elif r.h > r.w * 1.25:
            horizontal = True
        else:
            horizontal = rng.random() < 0.5
        span = r.h if horizontal else r.w
        if span < min_leaf * 2:
            return False
        cut = rng.randint(min_leaf, span - min_leaf)
        if horizontal:
            self.left = Leaf(Rect(r.x, r.y, r.w, cut))
            self.right = Leaf(Rect(r.x, r.y + cut, r.w, r.h - cut))
        else:
            self.left = Leaf(Rect(r.x, r.y, cut, r.h))
            self.right = Leaf(Rect(r.x + cut, r.y, r.w - cut, r.h))
        return True

    def any_room(self, rng: random.Random) -> Rect:
        """A room somewhere inside this subtree (used as a corridor endpoint)."""
        if self.room is not None:
            return self.room
        assert self.left is not None and self.right is not None
        return (self.left if rng.random() < 0.5 else self.right).any_room(rng)


def generate(seed: int, width: int, height: int, min_leaf: int,
             min_room: int = 4) -> Tuple[List[List[str]], List[Rect]]:
    rng = random.Random(seed)
    grid = [[WALL] * width for _ in range(height)]
    # Keep a 1-cell solid border so nothing touches the map edge.
    root = Leaf(Rect(1, 1, width - 2, height - 2))

    # 1. Partition breadth-first (deterministic order).
    queue = deque([root])
    leaves: List[Leaf] = []
    while queue:
        leaf = queue.popleft()
        if leaf.split(rng, min_leaf):
            queue.append(leaf.left)
            queue.append(leaf.right)
        else:
            leaves.append(leaf)

    # 2. One room per leaf, with a 1-cell margin inside the leaf.
    rooms: List[Rect] = []
    for leaf in leaves:
        r = leaf.rect
        max_w, max_h = r.w - 2, r.h - 2
        if max_w < min_room or max_h < min_room:
            # Leaf too small for a proper room: carve a tiny one so the tree stays connected.
            w, h = max(1, max_w), max(1, max_h)
        else:
            w = rng.randint(min_room, max_w)
            h = rng.randint(min_room, max_h)
        x = r.x + 1 + rng.randint(0, max(0, max_w - w))
        y = r.y + 1 + rng.randint(0, max(0, max_h - h))
        leaf.room = Rect(x, y, w, h)
        rooms.append(leaf.room)
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                grid[yy][xx] = FLOOR

    # 3. Join sibling subtrees bottom-up. Every split gets exactly one corridor,
    #    so the room graph is a spanning tree: connected by construction.
    def connect(leaf: Leaf):
        if leaf.left is None or leaf.right is None:
            return
        connect(leaf.left)
        connect(leaf.right)
        a = leaf.left.any_room(rng).center()
        b = leaf.right.any_room(rng).center()
        carve_l_corridor(grid, a, b, rng)

    connect(root)

    # 4. Optional loops: a few extra corridors make maps less tree-like (start: 10% of rooms).
    for _ in range(len(rooms) // 10):
        a, b = rng.sample(rooms, 2)
        carve_l_corridor(grid, a.center(), b.center(), rng)

    return grid, rooms


def carve_l_corridor(grid: List[List[str]], a: Tuple[int, int], b: Tuple[int, int],
                     rng: random.Random):
    (x1, y1), (x2, y2) = a, b
    if rng.random() < 0.5:
        carve_h(grid, x1, x2, y1)
        carve_v(grid, y1, y2, x2)
    else:
        carve_v(grid, y1, y2, x1)
        carve_h(grid, x1, x2, y2)


def carve_h(grid, x1, x2, y):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        grid[y][x] = FLOOR


def carve_v(grid, y1, y2, x):
    for y in range(min(y1, y2), max(y1, y2) + 1):
        grid[y][x] = FLOOR


def flood_fill(grid: List[List[str]], start: Tuple[int, int]) -> set:
    seen = {start}
    q = deque([start])
    h, w = len(grid), len(grid[0])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # 4-way: matches how actors walk
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and grid[ny][nx] == FLOOR:
                seen.add((nx, ny))
                q.append((nx, ny))
    return seen


def verify(grid: List[List[str]], rooms: List[Rect]) -> Tuple[bool, List[int]]:
    """True if every room centre is reachable from room 0. Returns unreachable room indices."""
    reach = flood_fill(grid, rooms[0].center())
    missing = [i for i, r in enumerate(rooms) if r.center() not in reach]
    return not missing, missing


def digest(grid: List[List[str]]) -> str:
    return hashlib.sha256("\n".join("".join(r) for r in grid).encode()).hexdigest()[:12]


def render(grid: List[List[str]], rooms: List[Rect]) -> str:
    out = [row[:] for row in grid]
    cx, cy = rooms[0].center()
    out[cy][cx] = "+"
    return "\n".join("".join(r) for r in out)


def parse_range(text: str) -> range:
    try:
        if "-" in text:
            lo, hi = text.split("-", 1)
            return range(int(lo), int(hi) + 1)
        return range(int(text), int(text) + 1)
    except ValueError:
        raise argparse.ArgumentTypeError("expected N or A-B, e.g. 0-499")


def self_test() -> int:
    ok = True
    g1, _ = generate(7, 60, 30, 8)
    g2, _ = generate(7, 60, 30, 8)
    same = digest(g1) == digest(g2)
    print(("PASS" if same else "FAIL") + " same seed gives identical map")
    ok &= same
    differ = digest(generate(7, 60, 30, 8)[0]) != digest(generate(8, 60, 30, 8)[0])
    print(("PASS" if differ else "FAIL") + " different seeds give different maps")
    ok &= differ
    bad = []
    for seed in range(300):
        for (w, h, leaf) in ((40, 20, 6), (60, 30, 8), (100, 50, 10)):
            grid, rooms = generate(seed, w, h, leaf)
            good, _ = verify(grid, rooms)
            if not good:
                bad.append((seed, w, h, leaf))
    print(("PASS" if not bad else "FAIL") + " 900 maps (300 seeds x 3 sizes) fully connected"
          + ("" if not bad else ": %r" % bad[:5]))
    ok &= not bad
    print("all tests passed" if ok else "tests failed")
    return 0 if ok else 1


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Seeded BSP dungeon generator. Prints ASCII and verifies all rooms connect.")
    ap.add_argument("--seed", type=int, default=1, help="RNG seed (default 1)")
    ap.add_argument("--width", type=int, default=60, help="map width in cells (default 60)")
    ap.add_argument("--height", type=int, default=30, help="map height in cells (default 30)")
    ap.add_argument("--min-leaf", type=int, default=8,
                    help="smallest BSP leaf side; bigger = fewer, larger rooms (default 8)")
    ap.add_argument("--check-seeds", type=parse_range, metavar="A-B",
                    help="generate every seed in the range and report connectivity only")
    ap.add_argument("--self-test", action="store_true", help="run built-in tests and exit")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.width < 12 or args.height < 12 or args.min_leaf < 5:
        print("error: width/height must be >= 12 and --min-leaf >= 5", file=sys.stderr)
        return 2

    if args.check_seeds is not None:
        failed = []
        for s in args.check_seeds:
            grid, rooms = generate(s, args.width, args.height, args.min_leaf)
            good, _ = verify(grid, rooms)
            if not good:
                failed.append(s)
        n = len(args.check_seeds)
        print("checked %d seeds: %d connected, %d failed%s" % (
            n, n - len(failed), len(failed), (" " + str(failed[:20])) if failed else ""))
        return 0 if not failed else 1

    grid, rooms = generate(args.seed, args.width, args.height, args.min_leaf)
    good, missing = verify(grid, rooms)
    print(render(grid, rooms))
    print("seed %d  size %dx%d  rooms %d  digest %s  connected: %s" % (
        args.seed, args.width, args.height, len(rooms), digest(grid),
        "yes" if good else "NO, unreachable rooms %s" % missing))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
