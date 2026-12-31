"""
Beat Saber map linter v5. A drop-in upgrade for bs_engine.lint_map (v4).

    from bs_linter_v5 import lint_map          # same arguments, same report keys
    rep = lint_map(bm, SONG_DUR, audio_path="maps/dhurandhar/song.egg")

    python bs_linter_v5.py maps/nadiyon_paar   # lint every level of a built map, with audio

bs_engine.py is not modified. v5 runs the v4 linter, keeps the checks that hold up
against human maps, replaces the ones that don't, and adds the missing ones.

REPLACED
  parity_resets   v4 guessed parity one swing at a time and lost track. v5 finds the
                  forehand/backhand assignment that fits the whole map with least strain.
                  Too fast is an error. Slow but with no bomb cue is a warning.
  angle_flow      Speed floor is still an error. Fast 90 degree turns are a warning.
  shrado_angles   BSMG defines these as spanning 3 lanes or more. v4 flagged 2. Now a warning.
  crouch_leadin   Measured in ms, for top-row notes, and includes corner crouches.
  bomb_hazards    Measured in ms instead of beats.
  triangles       Now a warning (human maps use this shape freely).

ADDED errors:   off_grid, audio_offset, audio_drift, chain_overlap, chain_recovery
ADDED warnings: weak_audio_support, audio_unclear, crouch_exit, crouch_density, face_bombs,
                arc_through_wall, hands_converge, flams, fast_90_turns, triangles, shrado_angles,
                uncued_resets, low_variety

Thresholds were set by running 12 human Expert+ maps from benchmarks/. Rules that good human
maps break often are warnings. Nothing here proves that a map feels good: playtest it.
The audio reading is good to about 8 ms on real songs, so confirm the final trim by ear.
Needs numpy. The audio checks also need ffmpeg on PATH.
"""
import json
import math
import os
import subprocess
import sys
from collections import Counter

import numpy as np

import bs_engine as v4
from bs_engine import ANG, DOT, DOWN, DOWN_DIRS, UP, UP_DIRS, VEC, DL, DR, HORIZ_DIRS

# ---------------------------------------------------------------- settings
GRID_DENOMINATORS = (4, 6, 8, 16)  # allowed beat fractions: 1/4, 1/6 (covers 1/3), 1/8, 1/16
GRID_TOL_BEATS = 0.006
AUDIO_MAX_ERROR_MS = 12.0          # BeatLeader R2A tolerance
AUDIO_MAX_DRIFT_MS = 15.0
AUDIO_MIN_SHARPNESS = 3.5          # below this the beat is too soft to measure
SUPPORT_MIN_RATIO = 1.5            # onset strength at notes / at random times
CROUCH_EXIT_MS = 300.0             # top-row note after a crouch
CROUCH_LEAD_ERROR_MS, CROUCH_LEAD_WARN_MS = 200.0, 300.0
CROUCH_MIN_GAP_S = 2.0             # BSMG: under 2 s is extremely challenging
BOMB_SAME_CELL_MS = 90.0
RESET_COST, BAD_STRAIN_COST = 100, 400

REPLACED = ("parity_resets", "angle_flow", "shrado_angles", "triangles", "crouch_leadin", "bomb_hazards")


# ---------------------------------------------------------------- parity
def _strain_cost(swing, color, forehand):
    worst = 0
    for n in swing:
        if n["d"] == DOT:
            continue
        s = v4.wrist_strain(n["d"], color, forehand)
        worst = max(worst, 0 if s <= 68 else 25 if s <= 113 else BAD_STRAIN_COST)
    return worst


def assign_parity(swings, color):
    """Least-strain forehand (True) / backhand (False) for every swing of one hand (Viterbi)."""
    if not swings:
        return []
    table = [{p: (_strain_cost(swings[0], color, p), None) for p in (True, False)}]
    for s in swings[1:]:
        row = {}
        for p in (True, False):
            cost, prev = min(
                ((table[-1][q][0] + (RESET_COST if q == p else 0), q) for q in (True, False)),
                key=lambda t: t[0],
            )
            row[p] = (cost + _strain_cost(s, color, p), prev)
        table.append(row)
    p = min((True, False), key=lambda k: table[-1][k][0])
    out = []
    for row in reversed(table):
        out.append(p)
        if row[p][1] is not None:
            p = row[p][1]
    return out[::-1]


def _check_hands(notes, bombs, spb, level, issues, warnings):
    g0, g90, g_reset = v4.GAP_MS[level]
    n_swings = 0
    for c in (0, 1):
        swings = v4._group_swings([n for n in notes if n["c"] == c], spb)
        n_swings += len(swings)
        parity = assign_parity(swings, c)
        turns = []
        for i in range(1, len(swings)):
            a, b = swings[i - 1][-1], swings[i][0]
            gap_b = b["b"] - a["b"]
            gap = gap_b * spb * 1000.0
            where = f"c={c} b={a['b']}->{b['b']}"
            if gap < g0 - 0.5:
                issues["angle_flow"].append(f"{where} hand too fast {gap:.0f}ms (<{g0}ms)")
            if parity[i] == parity[i - 1]:
                turns.clear()
                cued = any(a["b"] < m["b"] < b["b"] for m in bombs)
                if gap < g_reset - 0.5 and not cued:
                    issues["parity_resets"].append(f"{where} reset with only {gap:.0f}ms (<{g_reset}ms)")
                elif not cued and gap_b < 2.25 and level in ("Hard", "Expert", "ExpertPlus"):
                    warnings["uncued_resets"].append(f"{where} reset with no bomb cue ({gap:.0f}ms)")
                continue
            if DOT in (a["d"], b["d"]):
                turns.clear()
                continue
            rot = v4.signed_adiff((ANG[a["d"]] + 180.0) % 360.0, ANG[b["d"]])
            if 89.0 <= abs(rot) and gap < g90 - 0.5:
                warnings["fast_90_turns"].append(f"{where} {abs(rot):.0f} degree turn in {gap:.0f}ms (<{g90}ms)")
            if 44.0 <= abs(rot) <= 91.0 and gap < 650.0:
                turns.append(rot > 0)
                if len(turns) >= 3 and len(set(turns[-3:])) == 1:
                    warnings["triangles"].append(f"c={c} b={b['b']} third turn in a row the same way")
            else:
                turns.clear()
            far, outward = (0, DL) if c == 0 else (3, DR)
            if a["x"] == far and a["d"] == outward and b["d"] == UP and abs(b["x"] - a["x"]) >= 2 and gap < 350.0:
                warnings["shrado_angles"].append(f"{where} shrado angle {gap:.0f}ms")
    return n_swings


# ---------------------------------------------------------------- timing
def _off_grid(b):
    return min(abs(b * q - round(b * q)) / q for q in GRID_DENOMINATORS) > GRID_TOL_BEATS


def _excused(b, exceptions):
    return any((e[0] - 1e-3 <= b <= e[1] + 1e-3) if isinstance(e, (tuple, list)) else abs(e - b) < 0.01
               for e in exceptions)


def _swing_heads(notes, spb):
    return sorted({s[0]["b"] for c in (0, 1)
                   for s in v4._group_swings([n for n in notes if n["c"] == c], spb)})


_AUDIO_CACHE = {}


def onset_envelope(audio_path, sr=22050, hop=64, n_fft=1024, bands=40):
    """
    How strongly new sound starts at each moment: the median rise in dB over log-spaced bands,
    so a hit across the spectrum counts and a single gliding voice does not.
    Returns (envelope with mean 1, frames per second, seconds of frame 0).
    """
    key = (os.path.abspath(audio_path), os.path.getmtime(audio_path))
    if key not in _AUDIO_CACHE:
        raw = subprocess.run(
            ["ffmpeg", "-v", "fatal", "-i", audio_path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
            check=True, stdout=subprocess.PIPE).stdout
        y = np.frombuffer(raw, dtype=np.float32)
        count = 1 + (len(y) - n_fft) // hop
        if count < 100:
            raise ValueError("audio too short")
        win = np.hanning(n_fft).astype(np.float32)
        edges = np.unique(np.round(np.geomspace(2, n_fft // 2, bands + 1)).astype(int))
        prev, flux = None, np.zeros(count, dtype=np.float32)
        for i in range(0, count, 4096):
            idx = np.arange(i, min(i + 4096, count))[:, None] * hop + np.arange(n_fft)
            power = np.abs(np.fft.rfft(y[idx] * win, axis=1)) ** 2
            band = np.add.reduceat(power, edges[:-1], axis=1)
            db = 10.0 * np.log10(band + 1e-4)
            full = db if prev is None else np.vstack([prev, db])
            flux[i + (1 if prev is None else 0): i + len(db)] = np.median(np.maximum(0, np.diff(full, axis=0)), axis=1)
            prev = db[-1:]
        _AUDIO_CACHE[key] = (flux / max(float(flux.mean()), 1e-9), sr / hop, LATENCY_S)
    return _AUDIO_CACHE[key]


LATENCY_S = 0.0415          # measured with synthetic clicks, see test_bs_linter_v5.py


def beat_phase(audio_path, bpm, t0=None, t1=None):
    """
    How far the song's beats sit from the map grid, in ms, and how sharp the beat is.
    Negative: the audio beat comes before the grid line, so notes play late.
    Folded on half beats: it does not say which beat is the downbeat.
    """
    env, fps, lat = onset_envelope(audio_path)
    half = 30.0 / bpm
    end = len(env) / fps + lat
    t0, t1 = t0 or 0.0, t1 or end
    phases = np.arange(0.0, half, 0.001)
    k = np.arange(math.ceil(t0 / half), int(t1 / half))
    means = []
    for ph in phases:
        idx = np.round((k * half + ph - lat) * fps).astype(int)
        idx = idx[(idx >= 0) & (idx < len(env))]
        means.append(env[idx].mean() if len(idx) else 0.0)
    means = np.array(means)
    ker = np.ones(5) / 5.0
    means = np.convolve(np.r_[means[-2:], means, means[:2]], ker, "valid")
    ph = float(phases[int(means.argmax())])
    if ph > half / 2:
        ph -= half
    return ph * 1000.0, float(means.max() / max(means.mean(), 1e-9))


def note_support(audio_path, times_s):
    """Mean onset strength at note times divided by the mean at random times nearby."""
    env, fps, lat = onset_envelope(audio_path)
    w = max(1, int(0.012 * fps))

    def score(ts):
        i = np.round((np.asarray(ts) - lat) * fps).astype(int)
        i = np.clip(i, w, len(env) - w - 1)
        return np.array([env[j - w: j + w + 1].max() for j in i])

    rng = np.random.default_rng(0)
    t = np.asarray(times_s)
    rand = np.concatenate([score(t + rng.uniform(-0.3, 0.3, len(t))) for _ in range(8)])
    s = score(t)
    return float(s.mean() / max(rand.mean(), 1e-9)), s, float(np.median(rand))


def _check_audio(notes, spb, bpm, audio_path, issues, warnings, report):
    env, fps, _ = onset_envelope(audio_path)
    dur = len(env) / fps
    ms, sharp = beat_phase(audio_path, bpm)
    thirds = [beat_phase(audio_path, bpm, dur * i / 3, dur * (i + 1) / 3) for i in range(3)]
    half_ms = 30000.0 / bpm
    spread = max(abs((a[0] - b[0] + half_ms / 2) % half_ms - half_ms / 2) for a in thirds for b in thirds)
    report["audio"] = {"offset_ms": round(ms, 1), "sharpness": round(sharp, 1),
                       "thirds_ms": [round(t[0], 1) for t in thirds]}
    if sharp < AUDIO_MIN_SHARPNESS:
        warnings["audio_unclear"].append(
            f"Beat too soft to measure (sharpness {sharp:.1f}, reads {ms:+.0f}ms). Check with a click track")
    elif spread > AUDIO_MAX_DRIFT_MS:
        issues["audio_drift"].append(
            f"Beat phase moves {spread:.0f}ms across the song {report['audio']['thirds_ms']}: check BPM or add BPM events")
    elif abs(ms) > AUDIO_MAX_ERROR_MS:
        issues["audio_offset"].append(
            f"Notes play {abs(ms):.0f}ms {'late' if ms < 0 else 'early'}. "
            f"{'Trim less from' if ms < 0 else 'Trim more off'} the start of the audio, by {abs(ms) / 1000:.3f}s")
    heads = np.array(_swing_heads(notes, spb))
    if len(heads):
        ratio, each, typical = note_support(audio_path, heads * spb)
        report["audio"]["note_support"] = round(ratio, 2)
        if ratio < SUPPORT_MIN_RATIO:
            weak = [float(heads[i]) for i in np.argsort(each)[:12]]
            warnings["weak_audio_support"].append(
                f"Notes hit onsets only {ratio:.2f}x as strong as random times (want >{SUPPORT_MIN_RATIO}). "
                f"Weakest beats: {sorted(weak)}")


# ---------------------------------------------------------------- walls, bombs, chains, arcs
def _in_grid(w):
    return w["x"] <= 3 and w["x"] + w["w"] > 0


def _crouches(walls):
    """Beats where the head must go down, corner crouches (quarter_open) included: [start, end]."""
    out = {}
    for w in walls:
        if w["y"] >= 2 and w["w"] >= 2 and _in_grid(w):
            k = round(w["b"], 2)
            out[k] = max(out.get(k, 0.0), w["b"] + w["d"])
    merged = []
    for b, e in sorted(out.items()):
        if merged and b <= merged[-1][1] + 0.25:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([b, e])
    return merged


def _check_objects(d, spb, vb_max_ms, issues, warnings):
    notes, bombs, walls = d["colorNotes"], d["bombNotes"], d["obstacles"]
    ducks = _crouches(walls)
    top = [n for n in notes if n["y"] == 2]
    for b, e in ducks:
        after = [n for n in top if n["b"] > e and (n["b"] - e) * spb * 1000 < CROUCH_EXIT_MS]
        if after:
            warnings["crouch_exit"].append(
                f"Top-row note b={after[0]['b']} only {(after[0]['b'] - e) * spb * 1000:.0f}ms after crouch b={b}")
        before = [n for n in top if n["b"] < b and n["d"] in UP_DIRS and (b - n["b"]) * spb * 1000 < CROUCH_LEAD_WARN_MS]
        if before:
            ms = (b - before[-1]["b"]) * spb * 1000
            (issues if ms < CROUCH_LEAD_ERROR_MS else warnings)["crouch_leadin"].append(
                f"Top-row up cut b={before[-1]['b']} {ms:.0f}ms before crouch b={b}")
    tight = [(a[0], b[0]) for a, b in zip(ducks, ducks[1:]) if (b[0] - a[1]) * spb < CROUCH_MIN_GAP_S]
    if tight:
        warnings["crouch_density"].append(
            f"{len(tight)} of {len(ducks)} crouches come under {CROUCH_MIN_GAP_S:.0f}s after the last (first at b={tight[0][1]})")

    for m in bombs:
        for n in notes:
            ms = (n["b"] - m["b"]) * spb * 1000
            if abs(ms) < BOMB_SAME_CELL_MS and (n["x"], n["y"]) == (m["x"], m["y"]):
                issues["bomb_hazards"].append(f"Bomb and note share cell ({m['x']},{m['y']}) at b={m['b']}, {abs(ms):.0f}ms apart")
            if m["y"] == 1 and m["x"] in (1, 2) and 100 <= ms <= vb_max_ms and (n["x"] < 2) == (m["x"] < 2):
                warnings["face_bombs"].append(f"Face bomb b={m['b']} hides note b={n['b']} ({ms:.0f}ms later)")
                break

    for ch in d["burstSliders"]:
        dur = ch["tb"] - ch["b"]
        for n in notes:
            if (n["x"], n["y"]) == (ch["tx"], ch["ty"]) and ch["b"] - 0.01 <= n["b"] <= ch["tb"] + 0.01 \
                    and not (abs(n["b"] - ch["b"]) < 0.01 and (n["x"], n["y"]) == (ch["x"], ch["y"])):
                issues["chain_overlap"].append(f"Chain b={ch['b']} ends in the cell of note b={n['b']} ({n['x']},{n['y']})")
        nxt = min((n["b"] for n in notes if n["c"] == ch["c"] and n["b"] > ch["b"] + 0.01), default=None)
        if nxt is not None and nxt - ch["tb"] < dur - 1e-3:
            issues["chain_recovery"].append(
                f"Chain b={ch['b']}: next same-hand note {(nxt - ch['tb']) * spb * 1000:.0f}ms after the tail (BeatLeader wants {dur * spb * 1000:.0f}ms)")

    dodge = [w for w in walls if w["y"] == 0 and w["h"] >= 3 and _in_grid(w)]
    for a in d["sliders"]:
        for w in dodge:
            if not a["b"] + 0.02 < w["b"] < a["tb"] - 0.02:
                continue
            k = (w["b"] - a["b"]) / (a["tb"] - a["b"])
            x = a["x"] + k * (a["tx"] - a["x"])
            if w["x"] - 0.5 < x < w["x"] + w["w"] - 0.5:
                warnings["arc_through_wall"].append(f"Arc b={a['b']}->{a['tb']} passes through the wall at b={w['b']}")
                break


def _check_doubles(notes, spb, warnings):
    by_beat = {}
    for n in notes:
        by_beat.setdefault(round(n["b"], 3), ([], []))[n["c"]].append(n)
    for b, hands in sorted(by_beat.items()):
        ends = []
        for hand in hands:
            cuts = [n for n in hand if n["d"] != DOT]
            if not cuts:
                break
            vx, vy = VEC[cuts[0]["d"]]
            last = max(cuts, key=lambda n: n["x"] * vx + n["y"] * vy)
            ends.append((last["x"] + vx / math.hypot(vx, vy), last["y"] + vy / math.hypot(vx, vy)))
        if len(ends) == 2 and math.dist(*ends) < 0.6:
            warnings["hands_converge"].append(f"b={b} both hands finish in the same spot. Try it in the headset")
    heads = [(s[0]["b"], c) for c in (0, 1) for s in v4._group_swings([n for n in notes if n["c"] == c], spb)]
    heads.sort()
    for (a, ca), (b, cb) in zip(heads, heads[1:]):
        if ca != cb and 25.0 < (b - a) * spb * 1000 < 90.0:
            warnings["flams"].append(f"b={a}->{b} hands {(b - a) * spb * 1000:.0f}ms apart: double or typo?")


def _variety(notes, spb, level, warnings, report):
    grams = Counter()
    for c in (0, 1):
        k = [(s[0]["x"], s[0]["y"], s[0]["d"]) for s in v4._group_swings([n for n in notes if n["c"] == c], spb)]
        for i in range(len(k) - 3):
            grams[(c,) + tuple(k[i:i + 4])] += 1
    total = max(len(notes), 1)
    v = {
        "distinct_shapes": len({(n["c"], n["x"], n["y"], n["d"]) for n in notes}),
        "unique_4swing_pct": round(100.0 * len(grams) / max(sum(grams.values()), 1)),
        "straight_down_pct": round(100.0 * sum(n["d"] == DOWN for n in notes) / total),
        "horizontal_pct": round(100.0 * sum(n["d"] in HORIZ_DIRS for n in notes) / total, 1),
    }
    report["variety"] = v
    if level != "ExpertPlus" or len(notes) < 300:
        return
    for key, bad, human in (
        ("distinct_shapes", v["distinct_shapes"] < 60, "80 to 128"),
        ("unique_4swing_pct", v["unique_4swing_pct"] < 50, "60 to 92"),
        ("straight_down_pct", v["straight_down_pct"] > 30, "5 to 23"),
        ("horizontal_pct", v["horizontal_pct"] < 3, "5 to 36"),
    ):
        if bad:
            warnings["low_variety"].append(f"{key} is {v[key]} (human Expert+ maps: {human})")


# ---------------------------------------------------------------- entry points
def lint_map(bm, song_duration_sec, audio_path=None, grid_exceptions=()):
    """
    Same report as v4, plus `audio`, `variety`, `sps` and the new checks.
    grid_exceptions: beats or (start, end) ranges allowed off the grid. Only list a beat
    after hearing the sound it follows.
    """
    rep = v4.lint_map(bm, song_duration_sec)
    issues = {k: v for k, v in rep["issues"].items() if k not in REPLACED}
    warnings = dict(rep["warnings"])
    for k in REPLACED + ("off_grid", "audio_offset", "audio_drift", "chain_overlap", "chain_recovery"):
        issues[k] = []
    for k in ("weak_audio_support", "audio_unclear", "crouch_exit", "crouch_leadin", "crouch_density", "face_bombs",
              "arc_through_wall", "hands_converge", "flams", "fast_90_turns", "triangles", "shrado_angles", "uncued_resets", "low_variety"):
        warnings[k] = []

    d = bm.to_dict()
    spb = 60.0 / bm.bpm
    level = bm.difficulty if bm.difficulty in v4.GAP_MS else "ExpertPlus"
    notes = d["colorNotes"]
    vb_max = min(v4.VB_MS[level], rep["rt_ms"])

    heads = _swing_heads(notes, spb)
    for b in heads:
        if _off_grid(b) and not _excused(b, grid_exceptions):
            near = round(b * 4) / 4
            issues["off_grid"].append(f"b={b} is off the grid (nearest 1/4 is b={near:g}, {(b - near) * spb * 1000:+.0f}ms)")
    swings = _check_hands(notes, d["bombNotes"], spb, level, issues, warnings)
    _check_objects(d, spb, vb_max, issues, warnings)
    _check_doubles(notes, spb, warnings)
    _variety(notes, spb, level, warnings, rep)
    if audio_path:
        _check_audio(notes, spb, bm.bpm, audio_path, issues, warnings, rep)

    span = max((heads[-1] - heads[0]) * spb, 1.0) if heads else 1.0
    rep.update(
        linter="v5", sps=round(swings / span, 2), issues=issues, warnings=warnings,
        issue_counts={k: len(v) for k, v in issues.items() if v},
        total_issues=sum(len(v) for v in issues.values()),
        warning_counts={k: len(v) for k, v in warnings.items() if v},
    )
    return rep


def lint_set(bms):
    """Compare levels, easiest first: swings per second steps and shared rhythm. Returns notes."""
    out, info = [], []
    for bm in bms:
        spb = 60.0 / bm.bpm
        notes = bm.to_dict()["colorNotes"]
        n = sum(len(v4._group_swings([x for x in notes if x["c"] == c], spb)) for c in (0, 1))
        h = _swing_heads(notes, spb)
        info.append((bm.difficulty, n / max((h[-1] - h[0]) * spb, 1.0), h))
    for (la, sa, ha), (lb, sb, hb) in zip(info, info[1:]):
        drop = 100.0 * (1 - sa / sb)
        if not 10.0 <= drop <= 40.0:
            out.append(f"{lb} -> {la}: {drop:.0f}% fewer swings per second (ScoreSaber wants 10 to 40)")
        grid = np.array(hb)
        shared = 100.0 * np.mean([np.abs(grid - b).min() < 0.01 for b in ha])
        if shared < 80:
            out.append(f"Only {shared:.0f}% of {la} note times exist in {lb}: they follow different rhythms")
    return out


def load_dat(path, bpm, njs, offset, difficulty):
    """Read a v2 or v3 difficulty file into a BeatmapV3, filling in omitted defaults."""
    with open(path, encoding="utf-8-sig") as f:
        raw = json.load(f)
    bm = v4.BeatmapV3(bpm=bpm, njs=njs, offset=offset, difficulty=difficulty)

    def rows(key, **defaults):
        return [{**defaults, **r} for r in raw.get(key, [])]

    if "_notes" in raw:
        for n in raw["_notes"]:
            r = {"b": n["_time"], "x": n["_lineIndex"], "y": n["_lineLayer"]}
            if n["_type"] in (0, 1):
                bm.notes.append({**r, "c": n["_type"], "d": n["_cutDirection"], "a": 0})
            elif n["_type"] == 3:
                bm.bombs.append(r)
        for w in raw.get("_obstacles", []):
            if w["_type"] in (0, 1):
                bm.walls.append({"b": w["_time"], "x": w["_lineIndex"], "y": 2 * w["_type"], "d": w["_duration"],
                                 "w": w["_width"], "h": 5 - 2 * w["_type"]})
        bm.events = [{"b": e["_time"], "et": e["_type"], "i": e.get("_value", 0), "f": 1.0} for e in raw.get("_events", [])]
        return bm
    bm.notes = rows("colorNotes", b=0, x=0, y=0, c=0, d=0, a=0)
    bm.bombs = rows("bombNotes", b=0, x=0, y=0)
    bm.walls = rows("obstacles", b=0, x=0, y=0, d=0, w=0, h=0)
    bm.arcs = rows("sliders", b=0, c=0, x=0, y=0, d=0, tb=0, tx=0, ty=0, tc=0)
    bm.chains = rows("burstSliders", b=0, c=0, x=0, y=0, d=0, tb=0, tx=0, ty=0)
    bm.events = rows("basicBeatmapEvents", b=0, et=0, i=0, f=0)
    bm.boosts = rows("colorBoostBeatmapEvents", b=0, o=False)
    return bm


def lint_dat_file(dat_path, bpm, njs, offset, difficulty, song_duration_sec, audio_path=None, grid_exceptions=()):
    return lint_map(load_dat(dat_path, bpm, njs, offset, difficulty), song_duration_sec, audio_path, grid_exceptions)


def lint_folder(map_dir, use_audio=True):
    """Lint every Standard level in a built map folder. Yields (difficulty, report)."""
    with open(os.path.join(map_dir, "Info.dat"), encoding="utf-8-sig") as f:
        info = json.load(f)
    audio = os.path.join(map_dir, info["_songFilename"])
    have = use_audio and os.path.exists(audio)
    dur = len(onset_envelope(audio)[0]) / onset_envelope(audio)[1] if have else None
    bms = []
    for s in info["_difficultyBeatmapSets"]:
        if s["_beatmapCharacteristicName"] != "Standard":
            continue
        for d in s["_difficultyBeatmaps"]:
            p = os.path.join(map_dir, d["_beatmapFilename"])
            if os.path.exists(p):
                bm = load_dat(p, info["_beatsPerMinute"], d["_noteJumpMovementSpeed"], d["_noteJumpStartBeatOffset"], d["_difficulty"])
                bms.append(bm)
    reports = []
    for bm in bms:
        length = dur or (max(n["b"] for n in bm.notes) * 60.0 / bm.bpm + 5.0)
        reports.append((bm.difficulty, lint_map(bm, length, audio if have else None)))
    return reports, lint_set(bms)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    verbose = "-v" in argv
    bad = 0
    for folder in (a for a in argv if not a.startswith("-")):
        reports, set_notes = lint_folder(folder)
        print(f"\n=== {folder}")
        for level, r in reports:
            bad += r["total_issues"]
            print(f"[{level}] {r['total_issues']} errors, {sum(r['warning_counts'].values())} warnings | "
                  f"{r['sps']} swings/s | audio {r.get('audio')} | variety {r['variety']}")
            for kind, table in (("ERROR", r["issues"]), ("warn ", r["warnings"])):
                for name, items in table.items():
                    if items:
                        print(f"  {kind} {name}: {len(items)}")
                        for line in items[: None if verbose else 3]:
                            print(f"        {line}")
        for line in set_notes:
            print(f"  SPREAD {line}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
