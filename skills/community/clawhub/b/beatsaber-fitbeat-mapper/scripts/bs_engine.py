"""
Beat Saber v3.3.0 FitBeat & Dance-Tech Choreography Engine + v4 Automated Ergonomics Linter.
v4 Upgrade:
  - Exact offset_for_rt() HJD calculator (never copy offsets across BPMs)
  - ScoreSaber/BeatLeader-safe >=20ms minimum laser-gate wall duration
  - Full v4 Linter combining MapCheck, BSMG, BeatLeader, ScoreSaber & Playtest checks:
      * True BeatLeader strain() & wrist rotation() parity + post-horizontal vertical state
      * All 7 BSMG banned patterns: handclaps, preswing_blocked, hammer_hits, shrado_angles,
        staircases, triangles, HJD-aware vision blocks (+ crouch-wall bottom-center VB)
      * Multi-note >45 deg spread, same-cell <0.5m hitbox inline overlap, wall legality (>=15ms,
        no double-center full-height block), wall whiplash, crouch lead-in, face punchers
      * Start/end edge margins (>=1.5s hard / >=2.0s target; outro >=2.0s)
      * Soft design warnings: chest-mine scarcity (>8 center bombs), consecutive identical 4b bars,
        low lighting (<1/beat), strobe risk (<1/4b toggle), excessive doubles (>50%)
"""
import json
import math
import os
import zipfile
from collections import Counter
from contextlib import contextmanager

# Cut direction constants (Beat Saber v3)
UP, DOWN, LEFT, RIGHT = 0, 1, 2, 3
UL, UR, DL, DR, DOT = 4, 5, 6, 7, 8

MIRROR_DIR = {UP: UP, DOWN: DOWN, LEFT: RIGHT, RIGHT: LEFT, UL: UR, UR: UL, DL: DR, DR: DL, DOT: DOT}
UP_DIRS = {UP, UL, UR}
DOWN_DIRS = {DOWN, DL, DR}
HORIZ_DIRS = {LEFT, RIGHT}

# Cut vector & angle lookup (0=right, 90=up, CCW) — adapted from MIT-licensed beat-saber-agent / MapCheck
VEC = {0: (0, 1), 1: (0, -1), 2: (-1, 0), 3: (1, 0), 4: (-1, 1), 5: (1, 1), 6: (-1, -1), 7: (1, -1)}
ANG = {d: math.degrees(math.atan2(v[1], v[0])) % 360.0 for d, v in VEC.items()}

# Minimum same-hand gaps in ms: (0/45 deg flow, 90 deg turn, reset)
GAP_MS = {
    "Easy": (480, 700, 900),
    "Normal": (430, 500, 800),
    "Hard": (225, 400, 600),
    "Expert": (200, 290, 480),
    "ExpertPlus": (150, 245, 420),
}
VB_MS = {"Easy": 1200, "Normal": 1000, "Hard": 750, "Expert": 625, "ExpertPlus": 500}
VB_MIN_MS = {"Easy": 25, "Normal": 50, "Hard": 80, "Expert": 100, "ExpertPlus": 100}


def _r(val):
    return round(float(val), 4)


def _rgba(r, g, b, a=1.0):
    return {"r": _r(r), "g": _r(g), "b": _r(b), "a": _r(a)}


def _rgb(r, g, b):
    return {"r": _r(r), "g": _r(g), "b": _r(b)}


def adiff(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def signed_adiff(a, b):
    """Signed shortest angle from a to b in (-180, 180]."""
    d = (b - a + 180.0) % 360.0 - 180.0
    return d


def wrist_strain(d, color, forehand):
    """Degrees away from natural cut axis (right forehand 247.5, backhand 67.5; left mirrors)."""
    if d == DOT:
        return 22.5
    a = ANG[MIRROR_DIR[d] if color == 0 else d]
    return adiff(a, 247.5 if forehand else 67.5)


def wrist_rotation(d_prev, d_cur):
    """Wrist rotation between consecutive swings of one hand when parity alternates (0=straight back)."""
    return adiff(ANG[d_prev] + 180.0, ANG[d_cur])


def _dist_cells(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def _points_at(a, b, tol):
    if a["d"] == DOT or (a["x"] == b["x"] and a["y"] == b["y"]):
        return False
    ang = math.degrees(math.atan2(b["y"] - a["y"], b["x"] - a["x"])) % 360.0
    return adiff(ANG[a["d"]], ang) <= tol


def is_handclap(a, b):
    """MapCheck handclap check for opposite-color notes on the same beat."""
    if DOT in (a["d"], b["d"]):
        return False
    D = _dist_cells(a, b)
    P = lambda t: _points_at(a, b, t) and _points_at(b, a, t)
    A = lambda t: (not _points_at(a, b, t)) and (not _points_at(b, a, t))
    return (
        (D <= 1.001 and P(45.0))
        or (D <= 1.501 and P(30.0))
        or (D <= 2.001 and P(15.0))
        or (D <= 1.001 and A(134.999))
        or (D <= 1.501 and A(159.999))
    )


def is_preswing_blocked(a, b):
    """True if opposite-color note b sits in the approach path of arrow a on the same beat."""
    if a["d"] == DOT:
        return False
    return _dist_cells(a, b) <= 2.001 and not _points_at(a, b, 150.0)


def compute_base_hjd(bpm, njs):
    beat_sec = 60.0 / float(bpm)
    hjd = 4.0
    while float(njs) * beat_sec * hjd > 17.999:
        hjd /= 2.0
    return hjd


def offset_for_rt(bpm, njs, target_rt_ms):
    """Compute exact _noteJumpStartBeatOffset for a desired reaction time in ms."""
    base_hjd = compute_base_hjd(bpm, njs)
    desired_hjd = (float(target_rt_ms) / 1000.0) * float(bpm) / 60.0
    return round(desired_hjd - base_hjd, 3)


def compute_reaction_time_ms(bpm, njs, offset):
    beat_sec = 60.0 / float(bpm)
    hjd = max(0.25, compute_base_hjd(bpm, njs) + float(offset))
    rt_ms = hjd * beat_sec * 1000.0
    jd = float(njs) * beat_sec * hjd * 2.0
    return round(rt_ms, 1), round(jd, 2)


class BeatmapV3:
    """Composable v3.3.0 Beat Saber map builder with FitBeat, Dance-Tech & Power-Move primitives."""

    def __init__(self, bpm: float, njs: float = 18.0, offset: float = -0.35, difficulty: str = "ExpertPlus"):
        self.bpm = float(bpm)
        self.njs = float(njs)
        self.offset = float(offset)
        self.difficulty = difficulty
        self.notes = []
        self.bombs = []
        self.walls = []
        self.arcs = []
        self.chains = []
        self.events = []
        self.boosts = []
        self._mirror = False

    def min_wall_beats(self, dur=0.05, is_crouch=False):
        """Give interactive FitBeat walls real physical thickness so players must truly dodge/duck!
          - Side dodge walls (y==0): ~140ms (~2.5m slab, ~5.5x thicker than paper laser sheets)
          - Crouch walls (y==2):     ~65ms  (~1.2m slab, ~3x thicker, leading in 45ms early so exit/lead-in stay 100% clean!)
        """
        sec = 0.065 if is_crouch else 0.140
        return max(float(dur), round(sec * self.bpm / 60.0, 4))

    @contextmanager
    def mirrored(self, enabled=True):
        prev = self._mirror
        self._mirror = enabled
        try:
            yield
        finally:
            self._mirror = prev

    def _tx_x(self, x):
        return (3 - int(x)) if self._mirror else int(x)

    def _tx_c(self, c):
        return (1 - int(c)) if self._mirror else int(c)

    def _tx_d(self, d):
        return MIRROR_DIR[int(d)] if self._mirror else int(d)

    # --- Core Primitives (all mirror-aware!) ---
    def note(self, b, c, x, y, d, a=0):
        mc = self._tx_c(c)
        mx = max(0, min(3, self._tx_x(x)))
        my = max(0, min(2, int(y)))
        md = self._tx_d(d)
        self.notes.append({"b": _r(b), "x": mx, "y": my, "c": mc, "d": md, "a": int(a)})
        return self.notes[-1]

    def left(self, b, x, y, d, a=0):
        return self.note(b, 0, x, y, d, a)

    def right(self, b, x, y, d, a=0):
        return self.note(b, 1, x, y, d, a)

    def double(self, b, lx, ly, ld, rx, ry, rd):
        self.left(b, lx, ly, ld)
        self.right(b, rx, ry, rd)

    def bomb(self, b, x, y):
        mx = max(0, min(3, self._tx_x(x)))
        my = max(0, min(2, int(y)))
        self.bombs.append({"b": _r(b), "x": mx, "y": my})

    def wall(self, b, x, y, w, h, d=0.05):
        mx = (4 - int(x) - int(w)) if self._mirror else int(x)
        in_grid = (0 <= mx <= 3 or 0 <= mx + int(w) - 1 <= 3)
        is_crouch = in_grid and int(y) == 2
        if in_grid and int(y) < 3:
            safe_d = self.min_wall_beats(d, is_crouch=is_crouch)
            # For thin crouch walls widened to ~65ms, lead in 45ms earlier so post-crouch exit stays generous!
            wb = float(b) - (round(0.045 * self.bpm / 60.0, 4) if (is_crouch and float(d) < safe_d) else 0.0)
        else:
            safe_d = float(d)
            wb = float(b)
        self.walls.append({
            "b": _r(wb), "x": mx, "y": int(y), "d": _r(safe_d), "w": int(w), "h": int(h)
        })

    def arc(self, b, c, x, y, d, tb, tx, ty, tc, mu=1.0, tmu=1.0, m=0):
        self.arcs.append({
            "b": _r(b), "c": self._tx_c(c),
            "x": self._tx_x(x), "y": int(y), "d": self._tx_d(d), "mu": _r(mu),
            "tb": _r(tb), "tx": self._tx_x(tx), "ty": int(ty), "tc": self._tx_d(tc),
            "tmu": _r(tmu), "m": int(m),
        })

    def chain(self, b, c, x, y, d, tx, ty, dur=0.125, sc=4, s=1.0, add_head=True):
        if add_head:
            self.note(b, c, x, y, d)
        self.chains.append({
            "b": _r(b), "c": self._tx_c(c),
            "x": self._tx_x(x), "y": int(y), "d": self._tx_d(d),
            "tb": _r(b + dur), "tx": self._tx_x(tx), "ty": int(ty),
            "sc": int(sc), "s": _r(s),
        })

    def light(self, b, et, i, f=1.0):
        self.events.append({"b": _r(b), "et": int(et), "i": int(i), "f": _r(f)})

    def boost(self, b, on: bool):
        self.boosts.append({"b": _r(b), "o": bool(on)})

    # --- FitBeat Wall Primitives ---
    def crouch_gate(self, b, dur=0.05):
        self.wall(b, 0, 2, 4, 3, dur)

    def dodge_left(self, b, dur=0.05):
        self.wall(b, 2, 0, 2, 5, dur)

    def dodge_right(self, b, dur=0.05):
        self.wall(b, 0, 0, 2, 5, dur)

    def quarter_open_left(self, b, dur=0.05):
        self.wall(b, 2, 0, 2, 5, dur)
        self.wall(b, 0, 2, 2, 3, dur)

    def quarter_open_right(self, b, dur=0.05):
        self.wall(b, 0, 0, 2, 5, dur)
        self.wall(b, 2, 2, 2, 3, dur)

    def outer_pillars(self, b, dur=0.5, cosmetic=False):
        if cosmetic:
            self.wall(b, -1, 0, 1, 5, dur)
            self.wall(b, 4, 0, 1, 5, dur)
        else:
            self.wall(b, 0, 0, 1, 5, dur)
            self.wall(b, 3, 0, 1, 5, dur)

    def tunnel_hype(self, b_start, b_end, step=2.0, dur=0.35):
        b = b_start
        side = 0
        while b < b_end - 0.01:
            self.wall(b, -1 if side == 0 else 4, 0, 1, 5, dur)
            b += step
            side ^= 1

    # --- Signature Power Moves (Stacks, Windows, Center Mines, Amaranth Tracers!) ---
    def stack(self, b, c, x, d):
        """Same-color vertical 2-note power stack (y=0 & y=2) for heavy impact!"""
        self.note(b, c, x, 0, d)
        self.note(b, c, x, 2, d)

    def double_stack(self, b, lx=0, ld=DOWN, rx=3, rd=DOWN):
        """Both hands smash 2-note vertical power stacks simultaneously!"""
        self.stack(b, 0, lx, ld)
        self.stack(b, 1, rx, rd)

    def window_diag(self, b, c, x0, y0, x1, y1, d):
        """Same-color wide diagonal Window cleave across open space (reserve for cracking drops!)."""
        self.note(b, c, x0, y0, d)
        self.note(b, c, x1, y1, d)

    def center_mine_gauntlet(self, b, y=0):
        """SCARCE signature: khatarnaak center-lane mines forcing wide outer sweeps (use 1-2x max!)."""
        self.bomb(b, 1, y)
        self.bomb(b, 2, y)

    def amaranth_opposing_sweep(self, b0, span=1.5):
        """
        Amaranth Power Move #1: Opposing Bow-Draw / Sword-Pull!
        REQUIRES clean entry posture: Left hand ended LOW (ready to pull UP) AND
        Right hand ended HIGH (ready to slash DOWN)!
        """
        self.left(b0, 0, 0, UP)
        self.right(b0, 3, 2, DOWN)
        self.left(b0 + span, 0, 2, DL)
        self.right(b0 + span, 3, 0, UR)
        self.arc(b0, 0, 0, 0, UP, b0 + span, 0, 2, DL, mu=1.4, tmu=1.4)
        self.arc(b0, 1, 3, 2, DOWN, b0 + span, 3, 0, UR, mu=1.4, tmu=1.4)

    def amaranth_4node_ribbon(self, b0, step=0.75, with_window_finish=False):
        """
        Amaranth Power Move #2 (FitBeat Signature!): 4-Part Connected Glowing Tracer Ribbon!
        Reserve for full-harmony climax rhythms that DROP right after!
        REQUIRES prior hands ended LOW/DOWN! Ends UP at b0 + 3*step!
        """
        t0, t1, t2, t3 = b0, b0 + step, b0 + 2 * step, b0 + 3 * step
        self.double(t0, 0, 2, UL, 3, 2, UR)
        self.double(t1, 0, 1, RIGHT, 3, 1, LEFT)
        self.double(t2, 1, 0, DL, 2, 0, DR)
        if with_window_finish:
            self.window_diag(t3, 0, 0, 0, 1, 2, UR)
            self.window_diag(t3, 1, 3, 0, 2, 2, UL)
            self.arc(t2, 0, 1, 0, DL, t3, 0, 0, UR, mu=1.3, tmu=1.3)
            self.arc(t2, 1, 2, 0, DR, t3, 3, 0, UL, mu=1.3, tmu=1.3)
        else:
            self.double(t3, 0, 2, UL, 3, 2, UR)
            self.arc(t2, 0, 1, 0, DL, t3, 0, 2, UL, mu=1.3, tmu=1.3)
            self.arc(t2, 1, 2, 0, DR, t3, 3, 2, UR, mu=1.3, tmu=1.3)
        self.arc(t0, 0, 0, 2, UL, t1, 0, 1, RIGHT, mu=1.2, tmu=1.2)
        self.arc(t1, 0, 0, 1, RIGHT, t2, 1, 0, DL, mu=1.2, tmu=1.2)
        self.arc(t0, 1, 3, 2, UR, t1, 3, 1, LEFT, mu=1.2, tmu=1.2)
        self.arc(t1, 1, 3, 1, LEFT, t2, 2, 0, DR, mu=1.2, tmu=1.2)

    def amaranth_execution_slam(self, b_rise, b_slam, use_chain=True):
        """
        Amaranth Power Move #3: Final Full-Force Overhead Execution Slam!
        Glowing Arcs pull BOTH arms high overhead -> dramatic wind-up ->
        SIMULTANEOUS FULL-FORCE DOWNWARD OVERHEAD SLAM THROUGH THE FLOOR!
        v5 Fix: uses EITHER a 5-link overhead-to-floor Chain (no overlapping bottom stack note!)
        OR a pure double_stack (when use_chain=False), so chain_overlap is always 0.
        Starts UP at b_rise, ends DOWN at b_slam!
        """
        self.double(b_rise, 0, 2, UP, 3, 2, UP)
        if use_chain:
            self.chain(b_slam, 0, 0, 2, DOWN, 0, 0, dur=0.125, sc=5, add_head=True)
            self.chain(b_slam, 1, 3, 2, DOWN, 3, 0, dur=0.125, sc=5, add_head=True)
        else:
            self.double_stack(b_slam, lx=0, ld=DOWN, rx=3, rd=DOWN)
        self.arc(b_rise, 0, 0, 2, UP, b_slam, 0, 2, DOWN, mu=1.5, tmu=1.5)
        self.arc(b_rise, 1, 3, 2, UP, b_slam, 3, 2, DOWN, mu=1.5, tmu=1.5)

    # --- Hand-Made Vanilla v3 Lighting Helpers ---
    def light_blackout(self, b):
        """Deliberate full-stage blackout (place 0.5-1.0b before a massive drop)."""
        for lane in (0, 1, 2, 3, 4):
            self.light(b, lane, 0, 1.0)

    def light_drop_stagger(self, b, primary_red=True):
        """1/16-beat back-to-front drop burst (center -> back -> side lasers -> rings + spin/zoom)."""
        val = 6 if primary_red else 2
        self.boost(b, True)
        self.light(b, 12, 5, 1.0)
        self.light(b, 13, 5, 1.0)
        self.light(b, 4, val, 1.0)
        self.light(b + 0.0625, 0, val, 1.0)
        self.light(b + 0.125, 2, val, 1.0)
        self.light(b + 0.125, 3, val, 1.0)
        self.light(b + 0.1875, 1, val, 1.0)
        self.light(b + 0.1875, 8, 1, 1.0)
        self.light(b + 0.1875, 9, 1, 1.0)

    def add_section_lights(self, b_start, b_end, mode="groove", dominant="red"):
        """Hand-crafted section lighting with 68% color dominance, deliberate OFFs, and zero strobes."""
        b = b_start
        idx = 0
        # Primary (red): 5=on, 6=flash, 7=fade; Secondary (blue): 1=on, 2=flash, 3=fade
        p_on, p_fl, p_fd = (5, 6, 7) if dominant == "red" else (1, 2, 3)
        s_on, s_fl, s_fd = (1, 2, 3) if dominant == "red" else (5, 6, 7)

        if mode == "intro":
            self.boost(b_start, False)
            self.light(b_start, 12, 1, 1.0)
            self.light(b_start, 13, 1, 1.0)
            while b < b_end - 0.01:
                self.light(b, 0, p_fd, 0.8)
                self.light(b, 4, p_on, 0.65)
                if idx % 2 == 1:
                    self.light(b, 1, s_fd, 0.7)
                    self.light(b + 0.25, 4, 0, 1.0)
                b += 1.0
                idx += 1
        elif mode == "build":
            self.boost(b_start, True)
            self.light(b_start, 12, 3, 1.0)
            self.light(b_start, 13, 3, 1.0)
            while b < b_end - 0.51:
                step = 1.0 if (b_end - b) > 4 else 0.5
                self.light(b, 4, p_fl, 0.9)
                self.light(b, 2 if idx % 2 == 0 else 3, p_fd, 1.0)
                if idx % 2 == 0:
                    self.light(b, 1, s_fl, 0.9)
                    self.light(b, 8, 1, 1.0)
                if step >= 1.0:
                    self.light(b + 0.25, 4, 0, 1.0)
                b += step
                idx += 1
            # Clean 0.5b blackout right before the drop!
            self.light_blackout(max(b_start, b_end - 0.5))
        elif mode == "groove":
            self.boost(b_start, False)
            self.light(b_start, 12, 2, 1.0)
            self.light(b_start, 13, 2, 1.0)
            while b < b_end - 0.01:
                if idx % 2 == 0:
                    self.light(b, 4, p_fl, 0.85)
                    self.light(b, 0, p_fd, 0.8)
                    self.light(b, 2, p_fd, 0.9)
                    self.light(b + 0.25, 4, 0, 1.0)
                else:
                    self.light(b, 1, s_fl, 0.85)
                    self.light(b, 3, p_fd, 0.9)
                    self.light(b + 0.25, 1, 0, 1.0)
                if idx % 4 == 0:
                    self.light(b, 8, 1, 1.0)
                b += 1.0
                idx += 1
        elif mode == "drop":
            self.light_drop_stagger(b_start, primary_red=(dominant == "red"))
            b = b_start + 0.5
            idx = 1
            while b < b_end - 0.01:
                if idx % 2 == 0:
                    self.light(b, 4, p_fl, 1.0)
                    self.light(b, 2, p_fd, 1.0)
                    self.light(b, 3, s_fd, 1.0)
                    self.light(b + 0.25, 4, 0, 1.0)
                else:
                    self.light(b, 1, s_fl, 1.0)
                    self.light(b, 0, p_fd, 0.9)
                    self.light(b + 0.25, 1, 0, 1.0)
                if idx % 4 == 0:
                    self.light(b, 8, 1, 1.0)
                    self.light(b, 12, 4, 1.0)
                    self.light(b, 13, 4, 1.0)
                if idx % 16 == 0:
                    self.light(b, 9, 1, 1.0)
                b += 0.5
                idx += 1
        elif mode == "chords":
            self.boost(b_start, True)
            self.light(b_start, 12, 2, 1.0)
            self.light(b_start, 13, 2, 1.0)
            while b < b_end - 0.01:
                self.light(b, 0, p_fd if idx % 2 == 0 else s_fd, 0.9)
                self.light(b, 1, p_on if idx % 2 == 0 else s_on, 0.8)
                self.light(b, 4, p_fd, 0.8)
                if idx % 2 == 0:
                    self.light(b, 8, 1, 1.0)
                b += 1.0
                idx += 1

    # --- Export v3.3.0 JSON ---
    def to_dict(self):
        seen = set()
        clean_notes = []
        for n in sorted(self.notes, key=lambda k: (k["b"], k["c"], k["x"], k["y"])):
            key = (round(n["b"], 3), n["x"], n["y"])
            if key not in seen:
                seen.add(key)
                clean_notes.append(n)

        return {
            "version": "3.3.0",
            "bpmEvents": [],
            "rotationEvents": [],
            "colorNotes": clean_notes,
            "bombNotes": sorted(self.bombs, key=lambda k: (k["b"], k["x"], k["y"])),
            "obstacles": sorted(self.walls, key=lambda k: (k["b"], k["x"], k["y"])),
            "sliders": sorted(self.arcs, key=lambda k: k["b"]),
            "burstSliders": sorted(self.chains, key=lambda k: k["b"]),
            "waypoints": [],
            "basicBeatmapEvents": sorted(self.events, key=lambda k: (k["b"], k["et"])),
            "colorBoostBeatmapEvents": sorted(self.boosts, key=lambda k: k["b"]),
            "lightColorEventBoxGroups": [],
            "lightRotationEventBoxGroups": [],
            "lightTranslationEventBoxGroups": [],
            "vfxEventBoxGroups": [],
            "_fxEventsCollection": {"_fl": [], "_il": []},
            "basicEventTypesWithKeywords": {"d": []},
            "useNormalEventsAsCompatibleEvents": True,
        }


def _group_swings(hand_notes, spb, gap_sec=0.07):
    """Group same-color stacks/windows/sliders (within 70ms) into single physical swings."""
    out = []
    for n in sorted(hand_notes, key=lambda k: (k["b"], k["x"], k["y"])):
        if out and (n["b"] - out[-1][-1]["b"]) * spb <= gap_sec and not any(
            m["x"] == n["x"] and m["y"] == n["y"] for m in out[-1]
        ):
            out[-1].append(n)
        else:
            out.append([n])
    return out


def lint_map(bm: BeatmapV3, song_duration_sec: float):
    """
    v4 Comprehensive Beat Saber v3.3 Ergonomics, BSMG, MapCheck, BeatLeader & FitBeat Linter.
    Returns hard `issues` (must be 0 before shipping) + soft `warnings` (design/craft feedback).
    """
    d = bm.to_dict()
    notes = d["colorNotes"]
    bombs = d["bombNotes"]
    walls = d["obstacles"]
    arcs = d["sliders"]
    chains = d["burstSliders"]
    events = d["basicBeatmapEvents"]

    spb = 60.0 / bm.bpm
    level = bm.difficulty if bm.difficulty in GAP_MS else "ExpertPlus"
    g0, g90, gr = GAP_MS[level]
    rt_ms, jd = compute_reaction_time_ms(bm.bpm, bm.njs, bm.offset)
    vb_max_ms = min(VB_MS[level], rt_ms)
    vb_min_ms = VB_MIN_MS[level]

    issues = {
        "parity_resets": [],
        "angle_flow": [],
        "handclaps": [],
        "preswing_blocked": [],
        "hammer_hits": [],
        "shrado_angles": [],
        "staircases": [],
        "triangles": [],
        "crouch_leadin": [],
        "vision_blocks": [],
        "same_cell_inlines": [],
        "wall_note_collisions": [],
        "wall_legality": [],
        "wall_whiplash": [],
        "bomb_hazards": [],
        "bad_crossovers": [],
        "multi_note_angles": [],
        "timing_edges": [],
        "orphan_arcs": [],
        "orphan_chains": [],
    }
    warnings = {
        "hot_start_under_2s": [],
        "chest_mine_spam": [],
        "identical_bar_streak": [],
        "low_lighting": [],
        "strobe_risk": [],
        "excessive_doubles": [],
    }

    # --- 1. Per-Hand Parity, BeatLeader Strain, Angle-Change Flow, Shrado & Triangles ---
    by_hand = {0: [], 1: []}
    for n in notes:
        by_hand[n["c"]].append(n)

    for c in (0, 1):
        swings = _group_swings(by_hand[c], spb)
        fore = None
        prev_d = None
        vert_state = None
        last_vert_b = -99.0
        rot_signs = []

        for i, s in enumerate(swings):
            ds = [n["d"] for n in s if n["d"] != DOT]
            # Multi-note swing angle spread > 45 deg ([SS] / [BL R4B])
            for dd in ds[1:]:
                if adiff(ANG[ds[0]], ANG[dd]) > 45.0:
                    issues["multi_note_angles"].append(
                        f"c={c} b={s[0]['b']} multi-note spread >45 ({ds[0]} vs {dd})"
                    )

            head = s[0]
            cd = ds[0] if ds else DOT
            if i > 0:
                prev_swing = swings[i - 1]
                prev_tail = prev_swing[-1]
                gap_b = head["b"] - prev_tail["b"]
                gap_ms = gap_b * spb * 1000.0
                dt_vert = head["b"] - last_vert_b

                # 1a. Hand speed floor
                if gap_ms < g0 - 0.5:
                    issues["angle_flow"].append(
                        f"c={c} b={head['b']} hand too fast {gap_ms:.0f}ms (<{g0}ms)"
                    )

                # 1b. Post-horizontal vertical wrist-state check (catches DOWN -> HORIZ -> DOWN!)
                if cd != DOT:
                    if prev_tail["d"] in HORIZ_DIRS and cd == prev_tail["d"] and gap_b < 1.5:
                        issues["parity_resets"].append(
                            f"c={c} b={prev_tail['b']}->{head['b']} same-horiz {prev_tail['d']}->{cd}"
                        )
                    if cd in DOWN_DIRS and vert_state == "low" and dt_vert < 2.25:
                        issues["parity_resets"].append(
                            f"c={c} b={last_vert_b}->{head['b']} (dt={dt_vert:.2f}b) low->DOWN({cd}) [via prev={prev_tail['d']}]"
                        )
                    elif cd in UP_DIRS and vert_state == "high" and dt_vert < 2.25:
                        issues["parity_resets"].append(
                            f"c={c} b={last_vert_b}->{head['b']} (dt={dt_vert:.2f}b) high->UP({cd}) [via prev={prev_tail['d']}]"
                        )

                # 1c. BeatLeader strain + MapCheck wrist rotation parity
                if cd != DOT and prev_d is not None:
                    r = wrist_rotation(prev_d, cd)
                    has_bomb = any(prev_tail["b"] < bm_n["b"] < head["b"] for bm_n in bombs)
                    nat = wrist_strain(cd, c, True) <= wrist_strain(cd, c, False)
                    if r > 90.0 or wrist_strain(cd, c, not fore) > 113.0:
                        fore = nat
                        if gap_ms < gr - 0.5:
                            issues["parity_resets"].append(
                                f"c={c} b={prev_tail['b']}->{head['b']} reset too fast {gap_ms:.0f}ms (rot={r:.0f}deg)"
                            )
                        elif level in ("Hard", "Expert", "ExpertPlus") and not has_bomb and gap_b < 2.25:
                            issues["parity_resets"].append(
                                f"c={c} b={prev_tail['b']}->{head['b']} unsignalled reset ({prev_d}->{cd}, rot={r:.0f}deg)"
                            )
                    else:
                        fore = not fore
                        if r == 90.0 and gap_ms < g90 - 0.5:
                            issues["angle_flow"].append(
                                f"c={c} b={prev_tail['b']}->{head['b']} 90deg turn too fast {gap_ms:.0f}ms (<{g90}ms)"
                            )

                    # 1d. Shrado angle: outward down-diag in far lane -> same-color UP in closer lane <350ms
                    is_outward_far = (
                        (c == 0 and prev_tail["x"] == 0 and prev_d == DL and head["x"] >= 1 and cd == UP)
                        or (c == 1 and prev_tail["x"] == 3 and prev_d == DR and head["x"] <= 2 and cd == UP)
                    )
                    if is_outward_far and gap_ms < 350.0:
                        issues["shrado_angles"].append(
                            f"c={c} b={prev_tail['b']}->{head['b']} shrado ({prev_tail['x']},{prev_d})->({head['x']},UP) {gap_ms:.0f}ms"
                        )

                    # 1e. Triangles: 3+ consecutive same-hand swings rotating monotonically one way
                    s_rot = signed_adiff((ANG[prev_d] + 180.0) % 360.0, ANG[cd])
                    if gap_ms < 650.0 and abs(s_rot) >= 44.0 and abs(s_rot) <= 91.0:
                        sgn = 1 if s_rot > 0 else -1
                        rot_signs.append((sgn, head["b"]))
                        if len(rot_signs) >= 3 and len({x[0] for x in rot_signs[-3:]}) == 1:
                            issues["triangles"].append(
                                f"c={c} b={head['b']} 3 consecutive one-way wrist rotations"
                            )
                    else:
                        rot_signs.clear()
                elif cd == DOT:
                    fore = None if fore is None else (not fore)
                    rot_signs.clear()
            else:
                if cd != DOT:
                    fore = wrist_strain(cd, c, True) <= wrist_strain(cd, c, False)

            if cd in DOWN_DIRS:
                vert_state = "low"
                last_vert_b = head["b"]
            elif cd in UP_DIRS:
                vert_state = "high"
                last_vert_b = head["b"]
            prev_d = ds[-1] if ds else None

    # --- 2. Same-Beat & Follow-Through Geometry: Handclaps, Pre-Swing Blocked, Staircases, Crossovers, Inlines ---
    for i, a in enumerate(notes):
        # Face puncher: diagonal-up crossed into far top corner
        if (a["c"] == 0 and a["x"] == 3 and a["y"] == 2 and a["d"] in (UP, UR)) or (
            a["c"] == 1 and a["x"] == 0 and a["y"] == 2 and a["d"] in (UP, UL)
        ):
            issues["bad_crossovers"].append(f"Face puncher c={a['c']} b={a['b']} ({a['x']},{a['y']},d={a['d']})")

        for b in notes[i + 1:]:
            dt_b = b["b"] - a["b"]
            dt_s = dt_b * spb
            if dt_s > 0.25:
                break
            if dt_b <= 1e-3:
                if a["c"] != b["c"]:
                    if is_handclap(a, b):
                        issues["handclaps"].append(
                            f"Handclap b={a['b']} ({a['x']},{a['y']},d={a['d']}) vs ({b['x']},{b['y']},d={b['d']})"
                        )
                    if is_preswing_blocked(a, b) or is_preswing_blocked(b, a):
                        issues["preswing_blocked"].append(
                            f"Pre-swing blocked b={a['b']} ({a['x']},{a['y']},d={a['d']}) vs ({b['x']},{b['y']},d={b['d']})"
                        )
                    ln, rn = (a, b) if a["c"] == 0 else (b, a)
                    if ln["x"] == 3 and rn["x"] == 0:
                        issues["bad_crossovers"].append(f"Extreme crossover b={a['b']}")
            else:
                # Same-cell hitbox inline overlap (< 0.5m per [BL R3A])
                if a["x"] == b["x"] and a["y"] == b["y"] and dt_s * bm.njs < 0.5:
                    issues["same_cell_inlines"].append(
                        f"Same-cell inline b={a['b']}->{b['b']} ({a['x']},{a['y']}) dist={dt_s*bm.njs:.2f}m"
                    )
                # Staircase: opposite color note sitting directly in follow-through <150ms
                if a["c"] != b["c"] and dt_s < 0.15 and _dist_cells(a, b) <= 1.501 and _points_at(a, b, 30.0):
                    issues["staircases"].append(
                        f"Staircase b={a['b']}({a['x']},{a['y']},d={a['d']}) -> b={b['b']}({b['x']},{b['y']})"
                    )

    # --- 3. Hammer Hits & Bomb Hazards ---
    for bm_n in bombs:
        for n in notes:
            dt_b = abs(bm_n["b"] - n["b"])
            if dt_b < 0.45 and bm_n["x"] == n["x"] and bm_n["y"] == n["y"]:
                issues["bomb_hazards"].append(f"Bomb b={bm_n['b']} ({bm_n['x']},{bm_n['y']}) collides note b={n['b']}")
            dt_s = (bm_n["b"] - n["b"]) * spb
            if -0.125 <= dt_s <= 0.075 and n["d"] != DOT and _dist_cells(n, bm_n) <= 2.001:
                if _points_at(n, bm_n, 15.0) or (not _points_at(n, bm_n, 164.999)):
                    issues["hammer_hits"].append(
                        f"Hammer hit note b={n['b']}({n['x']},{n['y']},d={n['d']}) -> bomb b={bm_n['b']}({bm_n['x']},{bm_n['y']})"
                    )

    # --- 4. Vision Blocks (Per-Half Face Notes + Crouch-Wall Bottom-Center VB [BL R8D]) ---
    last_face = {0: None, 1: None}
    for n in notes:
        half = 0 if n["x"] < 2 else 1
        t_ms = n["b"] * spb * 1000.0
        if last_face[half] is not None and vb_min_ms <= (t_ms - last_face[half]) <= vb_max_ms:
            issues["vision_blocks"].append(
                f"VB half={half} b={n['b']} ({n['x']},{n['y']}) {t_ms - last_face[half]:.0f}ms after face note"
            )
        if n["y"] == 1 and n["x"] in (1, 2):
            last_face[half] = t_ms

    # Crouch-wall bottom-center VB check ([BL R8D])
    crouch_walls = [w for w in walls if w["y"] >= 2 and 0 <= w["x"] <= 3 and w["w"] >= 3]
    for w in crouch_walls:
        for n in notes:
            # Crouch lead-in check (no UP < 0.65b before crouch)
            dt_before = w["b"] - n["b"]
            if 0.05 < dt_before < 0.65 and n["d"] in UP_DIRS:
                issues["crouch_leadin"].append(
                    f"UP note b={n['b']} (d={n['d']}) {dt_before:.2f}b before crouch b={w['b']}"
                )
            # Bottom-center (1,0)/(2,0) during crouch acts as VB for follow-up in same half
            if w["b"] - 0.05 <= n["b"] <= w["b"] + w["d"] + 0.5 and n["y"] == 0 and n["x"] in (1, 2):
                half = 0 if n["x"] < 2 else 1
                t0 = n["b"] * spb * 1000.0
                for nxt in notes:
                    if nxt["b"] <= n["b"] + 0.01:
                        continue
                    dt_ms = nxt["b"] * spb * 1000.0 - t0
                    if dt_ms > vb_max_ms:
                        break
                    if (0 if nxt["x"] < 2 else 1) == half and dt_ms >= vb_min_ms:
                        issues["vision_blocks"].append(
                            f"Crouch-VB b={n['b']}({n['x']},0) blocking b={nxt['b']} ({dt_ms:.0f}ms)"
                        )
                        break

    # --- 5. Wall Legality, Wall-Note Collisions & Wall Whiplash ---
    side_events = []
    for w in walls:
        wx0, wx1 = w["x"], w["x"] + w["w"] - 1
        wy0, wy1 = w["y"], w["y"] + w["h"] - 1
        wb0, wb1 = w["b"] - 0.02, w["b"] + w["d"] + 0.05
        dur_ms = w["d"] * spb * 1000.0
        interactive = not (wx1 < 0 or wx0 > 3)

        if w["w"] <= 0 or w["h"] <= 0 or w["d"] <= 0:
            issues["wall_legality"].append(f"Degenerate wall b={w['b']} w={w['w']} h={w['h']} d={w['d']}")
        if interactive and dur_ms < 15.0:
            issues["wall_legality"].append(f"Wall too short ({dur_ms:.1f}ms < 15ms) at b={w['b']}")
        if w["y"] == 0 and w["h"] >= 4 and wx0 <= 1 and wx1 >= 2:
            issues["wall_legality"].append(f"Wall covers both middle lanes full-height at b={w['b']} (x={w['x']},w={w['w']})")

        if interactive:
            for n in notes:
                if wb0 <= n["b"] <= wb1 and wx0 <= n["x"] <= wx1 and wy0 <= n["y"] <= wy1:
                    issues["wall_note_collisions"].append(
                        f"Note b={n['b']} ({n['x']},{n['y']}) inside wall b={w['b']} (x={w['x']},y={w['y']},w={w['w']},h={w['h']})"
                    )
        if w["y"] == 0 and w["h"] >= 4 and w["w"] == 2:
            if w["x"] == 0:
                side_events.append((w["b"], "R"))
            elif w["x"] == 2:
                side_events.append((w["b"], "L"))

    side_events.sort()
    for i in range(1, len(side_events)):
        if side_events[i][1] != side_events[i - 1][1]:
            dt_b = side_events[i][0] - side_events[i - 1][0]
            dt_ms = dt_b * spb * 1000.0
            if dt_b < 0.85 or dt_ms < 500.0:
                issues["wall_whiplash"].append(
                    f"Side flip {side_events[i-1][1]}->{side_events[i][1]} at b={side_events[i-1][0]}->{side_events[i][0]} ({dt_b:.2f}b / {dt_ms:.0f}ms)"
                )

    # --- 6. Start / End Timing Margins ([SS] / [BL] / [CUR]) ---
    interactive_times_s = (
        [n["b"] * spb for n in notes]
        + [bm_n["b"] * spb for bm_n in bombs]
        + [w["b"] * spb for w in walls if 0 <= w["x"] <= 3]
    )
    if interactive_times_s:
        first_s = min(interactive_times_s)
        last_s = max(interactive_times_s)
        tail_s = song_duration_sec - last_s
        if first_s < 1.5:
            issues["timing_edges"].append(f"Hot start: first object at {first_s:.2f}s (<1.5s hard floor)")
        elif first_s < 2.0:
            warnings["hot_start_under_2s"].append(f"First object at {first_s:.2f}s (recommend >=2.0s)")
        if tail_s < 2.0:
            issues["timing_edges"].append(f"Outro too short: {tail_s:.2f}s after last object (<2.0s)")

    # --- 7. Arc & Chain Integrity ---
    note_keys = {(round(n["b"], 3), n["c"], n["x"], n["y"]) for n in notes}
    for a in arcs:
        hk = (round(a["b"], 3), a["c"], a["x"], a["y"])
        tk = (round(a["tb"], 3), a["c"], a["tx"], a["ty"])
        if hk not in note_keys or tk not in note_keys:
            issues["orphan_arcs"].append(f"Arc b={a['b']}->{a['tb']} missing head/tail note")
    for ch in chains:
        hk = (round(ch["b"], 3), ch["c"], ch["x"], ch["y"])
        if hk not in note_keys:
            issues["orphan_chains"].append(f"Chain b={ch['b']} missing head note")

    # --- 8. Soft Craft & Playtest Warnings ---
    # 8a. Chest-mine scarcity warning ([Playtest])
    center_bombs = [bm_n for bm_n in bombs if bm_n["x"] in (1, 2)]
    if len(center_bombs) > 8:
        warnings["chest_mine_spam"].append(
            f"{len(center_bombs)} center-lane bombs (>8 kills the scary magic; keep 1-2 iconic peaks!)"
        )

    # 8b. Lighting density & strobe check
    total_beats = max(song_duration_sec / spb, 1.0)
    if len(events) / total_beats < 1.0:
        warnings["low_lighting"].append(
            f"{len(events)/total_beats:.2f} light events/beat (<1.0 BeatLeader floor)"
        )
    by_lane = {}
    for ev in events:
        if ev["et"] in (0, 1, 2, 3, 4):
            by_lane.setdefault(ev["et"], []).append(ev)
    for lane, levs in by_lane.items():
        for i in range(2, len(levs)):
            dt1 = levs[i]["b"] - levs[i - 1]["b"]
            dt2 = levs[i - 1]["b"] - levs[i - 2]["b"]
            if 0.01 < dt1 < 0.24 and 0.01 < dt2 < 0.24 and (levs[i]["i"] == 0 or levs[i - 1]["i"] == 0):
                warnings["strobe_risk"].append(f"Lane {lane} fast strobe at b={levs[i]['b']}")
                break

    # --- Rich Analytics ---
    by_beat = {}
    for n in notes:
        by_beat.setdefault(round(n["b"], 3), []).append(n)

    n_lines = Counter(n["x"] for n in notes)
    n_layers = Counter(n["y"] for n in notes)
    n_dirs = Counter(n["d"] for n in notes)
    outer_pct = (n_lines[0] + n_lines[3]) / max(len(notes), 1) * 100.0
    vert_pct = (n_dirs[UP] + n_dirs[DOWN]) / max(len(notes), 1) * 100.0
    diag_pct = (n_dirs[UL] + n_dirs[UR] + n_dirs[DL] + n_dirs[DR]) / max(len(notes), 1) * 100.0
    horiz_pct = (n_dirs[LEFT] + n_dirs[RIGHT]) / max(len(notes), 1) * 100.0

    stacks = sum(1 for g in by_beat.values() if len(g) >= 2 and len({x["c"] for x in g}) < len(g))
    doubles = sum(1 for g in by_beat.values() if len(g) >= 2 and len({x["c"] for x in g}) == 2)
    double_pct = doubles / max(len(by_beat), 1) * 100.0
    if double_pct > 50.0:
        warnings["excessive_doubles"].append(f"{double_pct:.1f}% of hit beats are doubles (>50% dilutes accents)")

    max_b = int(max((n["b"] for n in notes), default=1))
    win_nps = [sum(1 for n in notes if b0 <= n["b"] < b0 + 8) / (8 * spb) for b0 in range(0, max_b, 8)]
    peak_nps = round(max(win_nps), 2) if win_nps else 0.0

    # 4-beat exact, mirrored & consecutive identical bar streak check ([Corpus-77])
    bar_sigs = {}
    exact_rep, mir_rep = 0, 0
    prev_bn = None
    for bar in range(max_b // 4):
        b0 = bar * 4
        bn = tuple((round(n["b"] - b0, 2), n["c"], n["x"], n["y"], n["d"]) for n in notes if b0 <= n["b"] < b0 + 4)
        if len(bn) < 4:
            prev_bn = None
            continue
        if bn == prev_bn:
            warnings["identical_bar_streak"].append(f"Consecutive identical 4-beat bar at b={b0}")
        bn_m = tuple(sorted((t, 1 - c, 3 - x, y, MIRROR_DIR[dd]) for t, c, x, y, dd in bn))
        if bn in bar_sigs:
            exact_rep += 1
        elif bn_m in bar_sigs:
            mir_rep += 1
        bar_sigs[bn] = bar_sigs.get(bn, 0) + 1
        prev_bn = bn

    crouches = len(crouch_walls)
    w_by_b = {}
    for w in walls:
        if 0 <= w["x"] <= 3:
            w_by_b.setdefault(round(w["b"], 2), []).append(w)
    quarter_opens = sum(
        1 for grp in w_by_b.values()
        if any(w["y"] >= 2 for w in grp) and any(w["y"] == 0 and w["w"] == 2 for w in grp)
    )
    nps = len(notes) / max(song_duration_sec, 1.0)

    return {
        "difficulty": bm.difficulty,
        "bpm": bm.bpm,
        "njs": bm.njs,
        "offset": bm.offset,
        "rt_ms": rt_ms,
        "jump_dist": jd,
        "notes": len(notes),
        "nps": round(nps, 2),
        "peak_nps": peak_nps,
        "outer_lane_pct": round(outer_pct, 1),
        "angles": {"vert": round(vert_pct, 1), "diag": round(diag_pct, 1), "horiz": round(horiz_pct, 1)},
        "doubles": doubles,
        "double_pct": round(double_pct, 1),
        "stacks_windows": stacks,
        "repeats": {"exact": exact_rep, "mirrored": mir_rep},
        "bombs": len(bombs),
        "center_bombs": len(center_bombs),
        "walls_total": len(walls),
        "crouches": crouches,
        "side_dodges": len(side_events),
        "quarter_opens": quarter_opens,
        "arcs": len(arcs),
        "chains": len(chains),
        "lights": len(events),
        "lights_per_beat": round(len(events) / total_beats, 2),
        "layers": dict(sorted(n_layers.items())),
        "lines": dict(sorted(n_lines.items())),
        "issue_counts": {k: len(v) for k, v in issues.items() if len(v) > 0},
        "total_issues": sum(len(v) for v in issues.values()),
        "warning_counts": {k: len(v) for k, v in warnings.items() if len(v) > 0},
        "issues": issues,
        "warnings": warnings,
    }


def lint_dat_file(dat_path: str, bpm: float, njs: float, offset: float, difficulty: str, song_duration_sec: float):
    """Run the v4 linter directly on an existing v3.3.0 .dat file on disk."""
    with open(dat_path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    bm = BeatmapV3(bpm=bpm, njs=njs, offset=offset, difficulty=difficulty)
    bm.notes = raw.get("colorNotes", [])
    bm.bombs = raw.get("bombNotes", [])
    bm.walls = raw.get("obstacles", [])
    bm.arcs = raw.get("sliders", [])
    bm.chains = raw.get("burstSliders", [])
    bm.events = raw.get("basicBeatmapEvents", [])
    bm.boosts = raw.get("colorBoostBeatmapEvents", [])
    return lint_map(bm, song_duration_sec)


def write_song_package(out_dir, zip_path, meta, beatmaps):
    """
    Write Info.dat (v2.1.0 with native _colorSchemes + _customData colors for Quest 3 SongCore)
    and all v3.3.0 difficulty .dat files, then zip cleanly at root.
    """
    os.makedirs(out_dir, exist_ok=True)
    diff_ranks = {"Easy": 1, "Normal": 3, "Hard": 5, "Expert": 7, "ExpertPlus": 9}

    palette = meta.get("palette")
    color_schemes = []
    cd_colors = {}
    if palette:
        sA = palette["saberA"]
        sB = palette["saberB"]
        e0 = palette.get("env0", sA)
        e1 = palette.get("env1", sB)
        e0b = palette.get("env0Boost", e0)
        e1b = palette.get("env1Boost", e1)
        obs = palette.get("obstacle", sA)
        color_schemes.append({
            "useOverride": True,
            "colorScheme": {
                "colorSchemeId": palette.get("id", "RoxyCustomPalette"),
                "saberAColor": _rgba(*sA),
                "saberBColor": _rgba(*sB),
                "environmentColor0": _rgba(*e0),
                "environmentColor1": _rgba(*e1),
                "obstaclesColor": _rgba(*obs),
                "environmentColor0Boost": _rgba(*e0b),
                "environmentColor1Boost": _rgba(*e1b),
            },
        })
        cd_colors = {
            "_colorLeft": _rgb(*sA),
            "_colorRight": _rgb(*sB),
            "_envColorLeft": _rgb(*e0),
            "_envColorRight": _rgb(*e1),
            "_envColorLeftBoost": _rgb(*e0b),
            "_envColorRightBoost": _rgb(*e1b),
            "_obstacleColor": _rgb(*obs),
        }

    diff_entries = []
    for bm in beatmaps:
        fname = f"{bm.difficulty}Standard.dat"
        dat_path = os.path.join(out_dir, fname)
        with open(dat_path, "w", encoding="utf-8") as f:
            json.dump(bm.to_dict(), f, separators=(",", ":"))
        cd = {"_difficultyLabel": meta.get("diff_labels", {}).get(bm.difficulty, bm.difficulty)}
        cd.update(cd_colors)
        diff_entries.append({
            "_difficulty": bm.difficulty,
            "_difficultyRank": diff_ranks[bm.difficulty],
            "_beatmapFilename": fname,
            "_noteJumpMovementSpeed": bm.njs,
            "_noteJumpStartBeatOffset": bm.offset,
            "_beatmapColorSchemeIdx": 0 if color_schemes else -1,
            "_environmentNameIdx": 0,
            "_customData": cd,
        })

    info = {
        "_version": "2.1.0",
        "_songName": meta["songName"],
        "_songSubName": meta.get("songSubName", "FitBeat"),
        "_songAuthorName": meta["songAuthorName"],
        "_levelAuthorName": meta.get("levelAuthorName", "Sabrewalle"),
        "_beatsPerMinute": meta["bpm"],
        "_shuffle": 0.0,
        "_shufflePeriod": 0.5,
        "_previewStartTime": meta["previewStartTime"],
        "_previewDuration": meta.get("previewDuration", 14.0),
        "_songTimeOffset": 0.0,
        "_songFilename": "song.egg",
        "_coverImageFilename": "cover.jpg",
        "_environmentName": meta.get("environmentName", "BigMirrorEnvironment"),
        "_allDirectionsEnvironmentName": "GlassDesertEnvironment",
        "_environmentNames": [],
        "_colorSchemes": color_schemes,
        "_customData": {
            "_editors": {
                "_lastEditedBy": "RoxyFitBeatEngine",
                "RoxyFitBeatEngine": {"version": "5.0.0"},
            }
        },
        "_difficultyBeatmapSets": [
            {
                "_beatmapCharacteristicName": "Standard",
                "_difficultyBeatmaps": diff_entries,
            }
        ],
    }

    with open(os.path.join(out_dir, "Info.dat"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)

    os.makedirs(os.path.dirname(zip_path), exist_ok=True)
    files_to_zip = ["Info.dat", "song.egg", "cover.jpg"] + [f"{bm.difficulty}Standard.dat" for bm in beatmaps]
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in files_to_zip:
            zf.write(os.path.join(out_dir, fn), arcname=fn)
    return zip_path
