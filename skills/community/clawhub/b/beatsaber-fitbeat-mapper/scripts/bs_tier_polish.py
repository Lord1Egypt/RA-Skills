"""
bs_tier_polish.py — Surgical post-build tier polish for Hard & Expert FitBeat ONLY.
NEVER touches ExpertPlus!
  1. smooth_expert_climax(ex_bm, bpm):
       - Preserves Expert speed, walls, ribbons (sliders), chains, and windows.
       - Uncrosses non-dodge cross-lane notes (L in x>=2 or R in x<=1 without an active dodge wall)
         back to natural home lanes (L in 0..1, R in 2..3), avoiding collisions & vision blocks.
       - Smooths fast horizontal (LEFT/RIGHT) and cross-body diagonal swings in high-speed/climax
         sections into crisp, readable forehand/backhand flow while preserving exact hand parity
         and zero handclaps / zero fast_90_turns.
  2. fill_hard_gaps(hard_bm, ex_bm, bpm):
       - Finds every Hard-only active gap >= 1.35s where Expert has notes inside.
       - Inserts parity-preserving UP->DOWN (or DOWN->UP) note pairs strictly at existing Expert
         beat timestamps (guarantees 100% Hard <= Expert <= ExpertPlus beat-time nesting!),
         respecting walls, bombs, crouch lead-in rules, and Hard speed/vision-block floors.
"""
from collections import defaultdict
import math

UP, DOWN, LEFT, RIGHT, UL, UR, DL, DR = 0, 1, 2, 3, 4, 5, 6, 7
UP_GROUP = {UP, UL, UR}
DOWN_GROUP = {DOWN, DL, DR}
HORIZ_GROUP = {LEFT, RIGHT}

DIR_DEG = {
    UP: 90, UR: 45, RIGHT: 0, DR: 315,
    DOWN: 270, DL: 225, LEFT: 180, UL: 135,
}


def _ang_diff(d1, d2):
    if d1 is None or d2 is None or d1 == 8 or d2 == 8:
        return 180
    diff = abs(DIR_DEG[d1] - DIR_DEG[d2]) % 360
    return min(diff, 360 - diff)


def _is_handclap(n0, n1):
    """Conservative handclap / converging-hands check for simultaneous notes."""
    if n0["c"] == n1["c"]:
        return False
    a, b = (n0, n1) if n0["x"] <= n1["x"] else (n1, n0)
    if a["x"] == b["x"] and a["y"] == b["y"]:
        return True
    if abs(a["x"] - b["x"]) <= 1 and abs(a["y"] - b["y"]) <= 1:
        # Check if either points into the other or tails converge
        if a["d"] in (RIGHT, UR, DR) and b["d"] in (LEFT, UL, DL):
            return True
        if a["y"] == b["y"] and a["d"] == UL and b["d"] == UR and a["x"] + 1 == b["x"]:
            return True
        if a["y"] == b["y"] and a["d"] == DR and b["d"] == DL and a["x"] + 1 == b["x"]:
            return True
    return False


def _near_side_wall(b, walls):
    """True if an interactive side-dodge wall is active near beat b."""
    for w in walls:
        if w["y"] == 0 and w["h"] >= 4 and w["x"] in (0, 1, 2, 3) and w["w"] <= 2:
            if w["b"] - 0.25 <= b <= w["b"] + w["d"] + 2.5:
                return True
    return False


def _wall_blocks_cell(b, x, y, walls, bpm):
    """True if cell (x, y) is inside or too close to any interactive wall at beat b."""
    for w in walls:
        wx0, wx1 = w["x"], w["x"] + w["w"] - 1
        wy0, wy1 = w["y"], w["y"] + w["h"] - 1
        # Ignore cosmetic outer pillars outside lanes 0..3
        if wx1 < 0 or wx0 > 3:
            continue
        # Crouch wall (y == 2; y >= 3 is cosmetic overhead tunnel roof!)
        if w["y"] == 2:
            if w["b"] - 0.65 <= b <= w["b"] + w["d"] + 0.55:
                return True
        elif w["y"] < 2:
            # Side / interactive wall
            if w["b"] - 0.45 <= b <= w["b"] + w["d"] + 0.45:
                if wx0 <= x <= wx1 and wy0 <= y <= wy1:
                    return True
                # Also don't place notes right on top of a dodge wall trigger moment
                if abs(b - w["b"]) < 0.35:
                    return True
    return False


def _near_bomb(b, bombs):
    for bm in bombs:
        if abs(bm["b"] - b) <= 0.75:
            return True
    return False


def _locked_keys(bm):
    """Notes locked by sliders (arcs), burstSliders (chains), or same-hand stacks/windows."""
    locked = set()
    for s in bm.arcs:
        locked.add((round(s["b"], 3), s["c"], s["x"], s["y"]))
        locked.add((round(s["tb"], 3), s["c"], s["tx"], s["ty"]))
    for ch in bm.chains:
        locked.add((round(ch["b"], 3), ch["c"], ch["x"], ch["y"]))
    # Lock same-hand simultaneous notes (stacks & diagonal windows)
    by_bc = defaultdict(list)
    for n in bm.notes:
        by_bc[(round(n["b"], 3), n["c"])].append(n)
    for key, grp in by_bc.items():
        if len(grp) > 1:
            for n in grp:
                locked.add((round(n["b"], 3), n["c"], n["x"], n["y"]))
    return locked


def _is_face_cell(x, y):
    return y == 1 and x in (1, 2)


def smooth_expert_climax(ex_bm, bpm):
    """
    Smooth Expert FitBeat (tid==1) cognitive load in climaxes & fast sections:
      - Uncrosses non-dodge cross-lane notes back to home lanes (L in 0..1, R in 2..3).
      - Replaces awkward fast horizontal & cross-body diagonal swings with clean forehand/backhand flow.
      - Keeps Expert speed, walls, arcs, chains, and windows 100% intact!
    """
    notes = ex_bm.notes
    walls = ex_bm.walls
    locked = _locked_keys(ex_bm)
    spb = 60.0 / bpm

    # Sort notes by (b, c)
    notes.sort(key=lambda n: (n["b"], n["c"], n["x"], n["y"]))

    # Index notes by beat and by hand
    by_beat = defaultdict(list)
    by_hand = {0: [], 1: []}
    for idx, n in enumerate(notes):
        by_beat[round(n["b"], 3)].append(idx)
        by_hand[n["c"]].append(idx)

    # Precompute local 8-beat NPS for each note
    local_nps = {}
    for idx, n in enumerate(notes):
        b = n["b"]
        cnt = sum(1 for m in notes if b - 4.0 <= m["b"] <= b + 4.0)
        local_nps[idx] = cnt / (8.0 * spb)

    uncrossed = 0
    smoothed_dir = 0

    for c in (0, 1):
        h_idxs = by_hand[c]
        for pos, idx in enumerate(h_idxs):
            n = notes[idx]
            key = (round(n["b"], 3), n["c"], n["x"], n["y"])
            if key in locked:
                continue

            prev_n = notes[h_idxs[pos - 1]] if pos > 0 else None
            next_n = notes[h_idxs[pos + 1]] if pos + 1 < len(h_idxs) else None
            prev_dt = (n["b"] - prev_n["b"]) * spb if prev_n else 9.9
            next_dt = (next_n["b"] - n["b"]) * spb if next_n else 9.9
            is_fast_or_climax = (local_nps[idx] >= 3.5) or (prev_dt < 0.42) or (next_dt < 0.42)

            bkey = round(n["b"], 3)
            others = [notes[j] for j in by_beat[bkey] if j != idx]
            other_xy = {(o["x"], o["y"]) for o in others}

            cand_x, cand_y, cand_d = n["x"], n["y"], n["d"]

            # --- 1. Uncross non-dodge cross-lane notes ---
            is_cross = (c == 0 and cand_x >= 2) or (c == 1 and cand_x <= 1)
            if is_cross and not _near_side_wall(n["b"], walls):
                # Prefer outer lane (0 for L, 3 for R) if y==1 to avoid face cells, else natural home lane
                home_xs = [0, 1] if c == 0 else [3, 2]
                for hx in home_xs:
                    if (hx, cand_y) in other_xy:
                        continue
                    if _is_face_cell(hx, cand_y):
                        continue
                    if _wall_blocks_cell(n["b"], hx, cand_y, walls, bpm):
                        continue
                    # Also ensure no inverted horizontal cross with other hand (L right of R)
                    bad_order = any((c == 0 and o["c"] == 1 and hx >= o["x"]) or (c == 1 and o["c"] == 0 and hx <= o["x"]) for o in others)
                    if bad_order:
                        continue
                    cand_x = hx
                    break

            # --- 2. Smooth difficult angles in fast / climax zones ---
            if is_fast_or_climax:
                # Determine expected vertical parity from prev & next
                p_d = prev_n["d"] if prev_n else None
                nx_d = next_n["d"] if next_n else None

                # Natural forehand/backhand replacements (preserve vertical parity!)
                # Cross-body / awkward diagonals: L={UR(5), DL(6)}, R={UL(4), DR(7)}
                is_awk_diag = (c == 0 and cand_d in (UR, DL)) or (c == 1 and cand_d in (UL, DR))
                is_horiz = cand_d in HORIZ_GROUP

                new_d_cands = []
                if is_awk_diag:
                    if cand_d in UP_GROUP:
                        new_d_cands = [UL, UP] if c == 0 else [UR, UP]
                    else:
                        new_d_cands = [DR, DOWN] if c == 0 else [DL, DOWN]
                elif is_horiz and (prev_dt < 0.36 or next_dt < 0.36 or local_nps[idx] >= 4.2):
                    # Determine whether this horizontal acts as an UP or DOWN step in parity
                    if p_d in DOWN_GROUP and (nx_d is None or nx_d in DOWN_GROUP):
                        new_d_cands = [UL, UP] if c == 0 else [UR, UP]
                    elif p_d in UP_GROUP and (nx_d is None or nx_d in UP_GROUP):
                        new_d_cands = [DR, DOWN] if c == 0 else [DL, DOWN]

                for nd in new_d_cands:
                    # Keep >= 135 deg flow with both prev and next (never create fast_90_turns or resets!)
                    if p_d is not None and prev_dt < 0.65 and _ang_diff(p_d, nd) < 135:
                        continue
                    if nx_d is not None and next_dt < 0.65 and _ang_diff(nd, nx_d) < 135:
                        continue
                    # Adjust y cleanly if moving from y=1 horizontal to y=2 UP or y=0 DOWN
                    ny = cand_y
                    if nd in UP_GROUP and ny == 0:
                        ny = 2
                    elif nd in DOWN_GROUP and ny == 2:
                        ny = 0
                    if (cand_x, ny) in other_xy or _is_face_cell(cand_x, ny):
                        continue
                    test_note = {"b": n["b"], "c": c, "x": cand_x, "y": ny, "d": nd, "a": 0}
                    if any(_is_handclap(test_note, o) for o in others):
                        continue
                    cand_d = nd
                    cand_y = ny
                    break

            # Final safety check before committing edit
            if (cand_x, cand_y, cand_d) != (n["x"], n["y"], n["d"]):
                test_note = {"b": n["b"], "c": c, "x": cand_x, "y": cand_y, "d": cand_d, "a": 0}
                if not any(_is_handclap(test_note, o) for o in others):
                    # Also ensure no fast 90 turn introduced
                    p_d = prev_n["d"] if prev_n else None
                    nx_d = next_n["d"] if next_n else None
                    ok_prev = (p_d is None) or (prev_dt >= 0.45) or (_ang_diff(p_d, cand_d) >= 135)
                    ok_next = (nx_d is None) or (next_dt >= 0.45) or (_ang_diff(cand_d, nx_d) >= 135)
                    if ok_prev and ok_next:
                        if cand_x != n["x"]:
                            uncrossed += 1
                        if cand_d != n["d"]:
                            smoothed_dir += 1
                        n["x"], n["y"], n["d"] = cand_x, cand_y, cand_d

    return {"uncrossed": uncrossed, "smoothed_dir": smoothed_dir}


def fill_hard_gaps(hard_bm, ex_bm, bpm, max_gap_sec=1.35):
    """
    Fill any Hard-only gap >= max_gap_sec where Expert has active notes inside.
    Inserts parity-preserving 2-beat (or alternating L/R) pairs strictly at existing Expert beat
    timestamps -> guarantees 100% Hard <= Expert <= ExpertPlus beat-time nesting and 0 parity breaks!
    """
    spb = 60.0 / bpm
    min_hand_gap_b = max(0.5, math.ceil((0.25 / spb) * 4.0) / 4.0)  # ALWAYS >= 250ms (safely above Hard's 225ms floor!)

    walls = hard_bm.walls
    bombs = hard_bm.bombs

    # Group Expert notes by beat
    ex_by_beat = defaultdict(list)
    for n in ex_bm.notes:
        ex_by_beat[round(n["b"], 3)].append(n)
    ex_beats = sorted(ex_by_beat.keys())

    # Locked Hard notes
    hard_bm.notes.sort(key=lambda n: (n["b"], n["c"]))

    def last_note_before(hand, b):
        best = None
        for n in hard_bm.notes:
            if n["c"] == hand and n["b"] < b - 1e-4:
                best = n
        return best

    def first_note_after(hand, b):
        for n in hard_bm.notes:
            if n["c"] == hand and n["b"] > b + 1e-4:
                return n
        return None

    def pick_lane_for_hand(b, c, y, used_xy):
        # Respect side dodge walls!
        # Check if a side dodge wall restricts lanes near b
        blocked_xs = set()
        for w in walls:
            if w["y"] == 0 and w["h"] >= 4 and w["b"] - 0.5 <= b <= w["b"] + w["d"] + 0.6:
                for wx in range(w["x"], w["x"] + w["w"]):
                    blocked_xs.add(wx)
        prefs = ([0, 1, 2, 3] if c == 0 else [3, 2, 1, 0])
        for x in prefs:
            if x in blocked_xs or (x, y) in used_xy or _is_face_cell(x, y):
                continue
            if _wall_blocks_cell(b, x, y, walls, bpm):
                continue
            return x
        return None

    added = 0
    # Iterate until no fillable gap remains (at most 2 passes)
    for _pass in range(2):
        hard_bm.notes.sort(key=lambda n: (n["b"], n["c"]))
        h_beats = sorted(set(round(n["b"], 3) for n in hard_bm.notes))
        new_notes = []

        for gap_idx, (b1, b2) in enumerate(zip(h_beats, h_beats[1:])):
            dt_sec = (b2 - b1) * spb
            if dt_sec < max_gap_sec:
                continue

            # Candidate Expert beats strictly inside (b1, b2) safely away from crouch/dodge walls & bombs
            # (Per-hand speed clearance >= 250ms is checked per hand below!)
            cands = []
            for eb in ex_beats:
                if b1 + 0.24 <= eb <= b2 - 0.24:
                    if _near_bomb(eb, bombs):
                        continue
                    # Don't place right inside a crouch wall (y==2) or dodge trigger (y==0, h>=4)
                    if any(w["y"] == 2 and (w["x"] + w["w"] - 1 >= 0 and w["x"] <= 3) and (w["b"] - 0.65 <= eb <= w["b"] + w["d"] + 0.55) for w in walls):
                        continue
                    if any(w["y"] == 0 and w["h"] >= 4 and (w["x"] + w["w"] - 1 >= 0 and w["x"] <= 3) and abs(eb - w["b"]) < 0.45 for w in walls):
                        continue
                    cands.append(eb)
            if len(cands) < 2:
                continue

            pair_found = None
            target_mid1 = b1 + (b2 - b1) * 0.35
            target_mid2 = b1 + (b2 - b1) * 0.70

            c_sorted_1 = sorted(cands, key=lambda x: abs(x - target_mid1))
            hand_order = (0, 1) if (gap_idx % 2 == 0) else (1, 0)
            for ta in c_sorted_1[:6]:
                valid_tb = [tb for tb in cands if tb - ta >= min_hand_gap_b]
                if not valid_tb:
                    continue
                tb = min(valid_tb, key=lambda x: abs(x - target_mid2))
                for c in hand_order:
                    pn = last_note_before(c, ta)
                    nn = first_note_after(c, tb)
                    # Check clearance on this hand (>= 250ms > Hard's 225ms floor!)
                    if pn and (ta - pn["b"]) * spb < 0.25:
                        continue
                    if nn and (nn["b"] - tb) * spb < 0.25:
                        continue
                    # Determine parity cycle (d_a, y_a) -> (d_b, y_b)
                    p_is_down = (pn is None) or (pn["d"] in DOWN_GROUP) or (pn["d"] in HORIZ_GROUP)
                    n_is_up = (nn is None) or (nn["d"] in UP_GROUP) or (nn["d"] in HORIZ_GROUP)
                    if p_is_down and n_is_up:
                        # DOWN -> [UP -> DOWN] -> UP (100% parity-clean!)
                        da, ya = (UL, 2) if c == 0 else (UR, 2)
                        db, yb = (DR, 0) if c == 0 else (DL, 0)
                    elif (not p_is_down) and (not n_is_up):
                        # UP -> [DOWN -> UP] -> DOWN (check no crouch right after tb!)
                        if any(w["y"] == 2 and (w["x"] + w["w"] - 1 >= 0 and w["x"] <= 3) and 0.0 <= w["b"] - tb <= 0.85 for w in walls):
                            continue
                        da, ya = (DR, 0) if c == 0 else (DL, 0)
                        db, yb = (UL, 2) if c == 0 else (UR, 2)
                    else:
                        continue
                    # Verify flow angles with pn and nn (avoid 90 deg turns < 400ms on Hard)
                    if pn and (ta - pn["b"]) * spb < 0.45 and _ang_diff(pn["d"], da) < 135:
                        da = UP if da in UP_GROUP else DOWN
                    if nn and (nn["b"] - tb) * spb < 0.45 and _ang_diff(db, nn["d"]) < 135:
                        db = UP if db in UP_GROUP else DOWN
                    xa = pick_lane_for_hand(ta, c, ya, set())
                    xb = pick_lane_for_hand(tb, c, yb, set())
                    if xa is None or xb is None:
                        continue
                    pair_found = [
                        {"b": round(ta, 4), "c": c, "x": xa, "y": ya, "d": da, "a": 0},
                        {"b": round(tb, 4), "c": c, "x": xb, "y": yb, "d": db, "a": 0},
                    ]
                    break
                if pair_found:
                    break

            if pair_found:
                new_notes.extend(pair_found)

        if not new_notes:
            break
        hard_bm.notes.extend(new_notes)
        added += len(new_notes)

    hard_bm.notes.sort(key=lambda n: (n["b"], n["c"]))
    return {"hard_notes_added": added}


def straighten_diagonals(bm, bpm, target_diag_pct=26.0, is_hard=True):
    """
    Straighten routine diagonal swings (UL/UR -> UP, DL/DR -> DOWN) down to target_diag_pct
    for clean human-like difficulty progression (Hard ~26%, Expert ~40%, Expert+ untouched!).
      - NEVER touches notes locked by arcs/ribbons, chains, or same-hand stacks/windows.
      - NEVER turns a smooth 45-deg transition into a fast 90-deg turn against adjacent horizontals.
      - Straightens doubles symmetrically (both hands together -> UP+UP or DOWN+DOWN).
      - Preserves 100% exact parity, zero handclaps, and 100% beat-time nesting.
    """
    notes = bm.notes
    if not notes:
        return {"before_pct": 0.0, "after_pct": 0.0, "straightened": 0}

    notes.sort(key=lambda n: (n["b"], n["c"], n["x"], n["y"]))
    locked = _locked_keys(bm)
    spb = 60.0 / bpm
    fast_90_sec = 0.45 if is_hard else 0.34

    diag_set = {UL, UR, DL, DR}
    tot = len(notes)
    cur_diag = sum(1 for n in notes if n["d"] in diag_set)
    before_pct = 100.0 * cur_diag / tot
    if before_pct <= target_diag_pct:
        return {"before_pct": round(before_pct, 1), "after_pct": round(before_pct, 1), "straightened": 0}

    # Index by hand and by beat
    by_hand = {0: [], 1: []}
    by_beat = defaultdict(list)
    for idx, n in enumerate(notes):
        by_hand[n["c"]].append(idx)
        by_beat[round(n["b"], 3)].append(idx)

    hand_pos = {}
    for c in (0, 1):
        for pos, idx in enumerate(by_hand[c]):
            hand_pos[idx] = pos

    # Precompute local 8-beat NPS so we preserve diagonals in climax peaks first and straighten lower-NPS / routine bars first!
    local_nps = {}
    for idx, n in enumerate(notes):
        b = n["b"]
        cnt = sum(1 for m in notes if b - 4.0 <= m["b"] <= b + 4.0)
        local_nps[idx] = cnt / (8.0 * spb)

    def can_straighten_idx(idx):
        n = notes[idx]
        if n["d"] not in diag_set:
            return False
        key = (round(n["b"], 3), n["c"], n["x"], n["y"])
        if key in locked:
            return False
        cand_d = UP if n["d"] in UP_GROUP else DOWN
        c = n["c"]
        pos = hand_pos[idx]
        h_list = by_hand[c]
        if pos > 0:
            pn = notes[h_list[pos - 1]]
            dt = (n["b"] - pn["b"]) * spb
            if dt < fast_90_sec and _ang_diff(pn["d"], cand_d) < 135:
                return False
        if pos + 1 < len(h_list):
            nn = notes[h_list[pos + 1]]
            dt = (nn["b"] - n["b"]) * spb
            if dt < fast_90_sec and _ang_diff(cand_d, nn["d"]) < 135:
                return False
        return True

    # Group eligible beats into units: single notes first (lower NPS first), then symmetric doubles (lower NPS first)
    single_units = []
    double_units = []
    for bkey, idxs in sorted(by_beat.items()):
        if len(idxs) == 1:
            idx = idxs[0]
            if can_straighten_idx(idx):
                single_units.append((local_nps[idx], bkey, [idx]))
        elif len(idxs) == 2:
            i0, i1 = idxs
            # Straighten both hands symmetrically if both are diagonals & eligible, or straighten the diagonal hand if the other is already UP/DOWN
            d0, d1 = notes[i0]["d"], notes[i1]["d"]
            if d0 in diag_set and d1 in diag_set:
                if can_straighten_idx(i0) and can_straighten_idx(i1):
                    double_units.append((max(local_nps[i0], local_nps[i1]), bkey, [i0, i1]))
            elif d0 in diag_set and d1 in (UP, DOWN) and can_straighten_idx(i0):
                single_units.append((local_nps[i0], bkey, [i0]))
            elif d1 in diag_set and d0 in (UP, DOWN) and can_straighten_idx(i1):
                single_units.append((local_nps[i1], bkey, [i1]))

    # Sort lower-NPS routine bars first, alternating beats nicely so variety stays high
    single_units.sort(key=lambda u: (round(u[0], 1), u[1]))
    double_units.sort(key=lambda u: (round(u[0], 1), u[1]))

    target_count = int(round(tot * target_diag_pct / 100.0))
    straightened = 0

    for pool in (single_units, double_units):
        for _nps, _bkey, unit_idxs in pool:
            if cur_diag <= target_count:
                break
            # Re-verify safety dynamically (neighbor may have changed)
            if not all(can_straighten_idx(i) for i in unit_idxs):
                continue
            for i in unit_idxs:
                notes[i]["d"] = UP if notes[i]["d"] in UP_GROUP else DOWN
                cur_diag -= 1
                straightened += 1

    after_pct = 100.0 * cur_diag / tot
    return {"before_pct": round(before_pct, 1), "after_pct": round(after_pct, 1), "straightened": straightened}

