"""`build`: the measured sheet, and riffsheet.json + riffsheet.md from the agent's readings and account.

The agent writes two files. Its account (Markdown) is its own words: build never reads them, it only puts the
measured tables where the account's placeholders stand (report.py). Its readings file holds the numbers, ids and
words the tables and `compare` need: the spoken lines (word ranges, speaker, mode, spelling fixes, a time read on
frames), the captions (the `text` states they read, or times read on frames), the graphics, and the tool rows it
withdraws. build checks the readings' structure (ids, word ranges, states and regions; a problem there stops it and
nothing is written) and checks only numbers: each time the agent read is set against the same item's measured edge
(it agrees, differs by N frames, or is not measured), printing both and keeping the agent's. What is left to do
(states no caption reads, a line with no speaker, a missing placeholder) is listed and never stops it."""

import difflib
import json
import os
import re
import statistics

from . import FORMAT_VERSION
from .audio import PLURALS, change_noun, sound_at_picture, sound_at_summary, speech_test, under_voice_stretches
from .capabilities import model_option, stage_lines, stages_of, untested_lines
from .constants import (
    CLOSING_QUOTES,
    DESCENDERS,
    ENTER_KEYS,
    ENTER_STYLES,
    LINE_PAUSE_S,
    PACE_BANDS,
    PACE_WORDS,
    SENTENCE_ENDS,
    VIDEO_FORMATS,
)
from .layers import _near, withdrawn
from .picture import FLASHES
from .report import PLACEHOLDERS, report_md
from .scandir import frames_between, load_dir, nearest_frame
from .schema import ANALYSIS_SCHEMA, validate
from .sound import APART_WORDS, load_sound, pauses_apart
from .transcript import counts_by_character, is_unspaced_script, join_words, speech_doubt
from .util import die, fmt_t, private, private_doc, read_json, weighted_median, write_json, write_text
from .voice import (
    BED,
    FRICATIVE_MIN_S,
    PARTED,
    REACH_S,
    RUNS_ON,
    SOUND,
    held_spans,
    kept_time,
    sound_note,
    sounds_at,
    word_mark,
)

PAUSE_LISTED_S = 0.4  # pauses longer than this are listed with a line's pace (a breath, not a word gap)
TREND_MIN_WORDS = 7  # a speed-up or slow-down is judged only on lines this long: halves of 3+ words each
TREND_FASTER = 0.75  # the second half's word spacing under this share of the first's: the line speeds up
TREND_SLOWER = 1.33  # over this share (the inverse of 0.75): it slows down
# A time the agent read is set against the nearest measured edge of the same item: within one frame interval it
# agrees; up to this far it differs by so many frames; further, no edge of that item is near enough to be the same
# moment, and the time is not measured. A quarter second holds the gaps seen on the bench clips between the tool's
# edge and where the frames show the item (an arrow's fade tail, 2.433 s against 2.600 s; a logo growing in from
# 5.267 s, measured on at 5.433 s), where the edge is the one that is off: so a time that differs is only flagged.
EDGE_NEAR_S = 0.25
EDGE_SLACK_S = 0.001  # times are written to the millisecond: a read time and an edge this close are one value


def long_pauses(ws):
    """The pauses over PAUSE_LISTED_S between a run's words: (index of the word before, length to 0.01 s), timed by
    the words' times as they are, an edge not settled on the voice among them."""
    gaps = [round(ws[i + 1]["start"] - ws[i]["end"], 2) for i in range(len(ws) - 1)]
    return [(i, g) for i, g in enumerate(gaps) if g > PAUSE_LISTED_S]


def pace_of(ws, text=None):
    """Speaking rate of a run of transcript words. Languages written without spaces are counted
    in characters (about one syllable each), others in words; thresholds per unit. `text` is the line
    as corrected (a spelling fix can join two misheard words into one name): the count is taken from
    it, the time from the words' own start and end."""
    if text is None:
        text = " ".join(w["word"] for w in ws)
    letters = [c for c in text if c.isalnum()]
    cjk = sum(1 for c in letters if counts_by_character(c))
    unit = "characters" if letters and cjk / len(letters) > 0.5 else "words"
    n = cjk if unit == "characters" else sum(1 for tok in text.split() if any(c.isalnum() for c in tok))
    dur = max(0.01, ws[-1]["end"] - ws[0]["start"])
    rate = n / dur
    lo, mid, hi = PACE_BANDS[unit]
    band = (
        PACE_WORDS[0] if rate < lo else PACE_WORDS[1] if rate < mid else PACE_WORDS[2] if rate < hi else PACE_WORDS[3]
    )
    gaps = [round(ws[i + 1]["start"] - ws[i]["end"], 2) for i in range(len(ws) - 1)]
    pauses = [[round(ws[i]["end"], 2), g] for i, g in long_pauses(ws)]
    trend = None
    if len(ws) >= TREND_MIN_WORDS:  # word onsets: a word's own length absorbs pauses and line-final drawl
        on = [w["start"] for w in ws]
        h = len(on) // 2
        a = (on[h] - on[0]) / h
        b = (on[-1] - on[h]) / (len(on) - 1 - h)
        trend = "speeds up" if b < TREND_FASTER * a else "slows down" if b > TREND_SLOWER * a else "even"
    return {
        "unit": unit,
        "count": n,
        "per_s": round(rate, 2),
        "band": band,
        "longest_gap_s": max(gaps) if gaps else 0.0,
        "pauses_over_0_4s": pauses,
        "trend": trend,
    }


def word_range(s, n):
    """'a-b' (or 'a') as two word indices inside 0..n-1, or why it is not one."""
    a, _, b = str(s).strip().partition("-")
    try:
        a = int(a)
        b = int(b) if b else a
    except ValueError:
        return None, f"'{s}' must be 'a-b' (word indices)"
    if not (0 <= a <= b < n):
        return None, f"'{s}' lies outside the words 0..{n - 1}"
    return (a, b), None


def parse_range(s, n, what):
    """A word range for a command (`mouth --words`): stops the command when it is not one."""
    r, why = word_range(s, n)
    if why:
        die(f"{what}: {why}")
    return r


def vote_style(styles):
    """Combine per-state layer measurements (weighted by frames): a color wins when states
    holding most of the measured frames agree on it within 40 levels per channel."""
    # a state's fill that agreed with its region's reference color counts as that color
    ok = [({**s, "fill": s.get("agrees_with", s.get("fill"))}, w) for s, w in styles if s.get("measured")]
    total = sum(w for _, w in styles) or 1
    out = {"states_measured": len(ok), "states": len(styles)}
    if not ok:
        out["why"] = sorted({s.get("why", "") for s, _ in styles})
        return out

    def pick(key):
        votes = []
        for s, w in ok:
            if s.get(key):
                for v in votes:
                    if _near(v[0], s[key]):
                        v[1] += w
                        break
                else:
                    votes.append([s[key], w])
        if not votes:
            return None, 0.0
        best = max(votes, key=lambda v: v[1])
        return best[0], best[1] / sum(w for _, w in ok)

    for key in ("fill", "outline_color", "shadow_color", "box_color"):
        v, share = pick(key)
        if v and share >= 0.5:
            out[key] = v
            out[key + "_agree"] = round(share, 2)
    meas_w = sum(w for _, w in ok)
    out["frames_measured_share"] = round(meas_w / total, 2)
    ok = [(s, w) for s, w in ok if s.get("box")]  # size and place: only where they were kept
    if not ok:
        out["size_why"] = sorted({s.get("size_withdrawn", "") for s, _ in styles if s.get("measured")})
        return out
    cy = sorted((s["center"][1], w) for s, w in ok)
    cx = sorted((s["center"][0], w) for s, w in ok)
    out["center"] = [weighted_median(cx), weighted_median(cy)]
    out["box"] = [
        min(s["box"][0] for s, _ in ok),
        min(s["box"][1] for s, _ in ok),
        max(s["box"][2] for s, _ in ok),
        max(s["box"][3] for s, _ in ok),
    ]
    rp = [(s["row_px_1080w"], w) for s, w in ok if s.get("row_px_1080w")]
    out["row_px_1080w"] = weighted_median(sorted(rp)) if rp else None
    out["rows"] = max(s.get("rows", 1) for s, _ in ok)
    return out


def state_layer(st):
    """A text-region state's layer as `build` uses it: the trusted measurement, or why there is none."""
    return st.get("layer") or {"measured": False, "why": "not measured"}


# letter heights (px on a 1080-wide frame) below which a caption is each size; above the last, very_large
SIZE_BANDS = (("very_small", 30), ("small", 55), ("medium", 80), ("large", 120))


def size_class(row_px, text):
    """Letter height from a measured text-row height: a row with descenders is about 1.4 letter
    heights, lower-case without descenders about 1.2, all capitals 1.0. Bands for a 1080-wide frame:
    medium = 55-80 px letters, the usual vertical-video caption."""
    if not row_px:
        return None
    letters = [c for c in text if c.isalpha()]
    if letters and not any(c.islower() for c in letters):
        k = 1.0
    elif any(c in DESCENDERS for c in text):
        k = 1.4
    else:
        k = 1.2
    h = row_px / k
    for name, top in SIZE_BANDS:
        if h < top:
            return name
    return "very_large"


def box_params(b):
    """A graphic's box as the format's params."""
    return {
        "x_ratio": b[0],
        "y_ratio": b[1],
        "width_ratio": round(b[2] - b[0], 3),
        "height_ratio": round(b[3] - b[1], 3),
    }


def count_words(chunk):
    """Words in a caption chunk: space-separated tokens, each Han or kana character counting as one."""
    n = 0
    for tok in chunk.split():
        cj = sum(1 for c in tok if is_unspaced_script(c) and c.isalnum())
        n += cj if cj else 1
    return n


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


LOW_PROB = 0.5  # a transcript word below this probability is listed as low-probability (shown '?')
CENTERED_TOL = 0.03  # a caption whose center is within this of the frame's middle is centered: no x
NEAR_WHITE = 0xE6  # a fill with every channel at or above this is white, the default: no color written
SPEAKING_MODES = ("on_camera_dialogue", "voiceover", "no_dialogue")
READINGS_KEYS = ("video_format", "language", "lines", "music_words", "captions", "graphics", "withdraw")
LINE_KEYS = ("words", "speaker", "mode", "fix", "time")
CAPTION_READ_KEYS = (
    "color",
    "outline_color",
    "box_color",
    "approximate_size",
    "position_y_ratio",
    "position_x_ratio",
    "cue_max_words",
)
CAPTION_KEYS = ("id", "region", "read", "voice_anchor", "motion", "highlight_words", "highlight_color", "why")
GRAPHIC_KEYS = ("id", "what", "region", "states", "box", "time", "description", "inline_text", "motion", "split")


# ----------------------------------------------------------------------------- the build
class Build:
    """The scan, the readings, and what build finds: errors (structure: nothing is written), the time checks, and what
    is left to do."""

    def __init__(self, d, idx, pts, words, R, account=None):
        self.d, self.idx, self.pts, self.words, self.R = d, idx, pts, words, R
        self.account = account
        self.dur = idx["facts"]["duration_video_s"]
        self.frame_s = statistics.median(b - a for a, b in zip(pts, pts[1:])) if len(pts) > 1 else 1 / 30
        self.cuts = [sh["start"] for sh in idx["shots"][1:]]
        self.errors, self.todo, self.checks, self.prompts = [], [], [], []
        self.vsegs, self.line_words, self.line_facts = [], {}, []
        self.ents, self.ids = [], set()
        self.cap_report, self.motion, self.withdrawn = [], [], []
        self.music = []
        self.records = {}

    # -- reading the scan folder
    def record(self, name, what):
        """A `text`, `element` or `track` record by its name (look/NAME.json), or None with an error."""
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            self.errors.append(f"{what}: {json.dumps(name)} is not the name of a `text` or `element` run")
            return None
        if name not in self.records:
            p = os.path.join(self.d, "look", name + ".json")
            self.records[name] = read_json(p, "record") if os.path.exists(p) else None
        rec = self.records[name]
        if not isinstance(rec, dict):
            self.errors.append(f"{what}: no run named {name} in this scan folder (expected look/{name}.json)")
            return None
        return rec

    def region(self, name, what):
        """A `text` or `element` record (one with states), or None with an error."""
        rec = self.record(name, what)
        if rec is not None and not isinstance(rec.get("states"), list):
            self.errors.append(f"{what}: {name} is a `{rec.get('kind', '?')}` run, not a `text` or `element` run")
            return None
        return rec

    def states(self, reg, spec, what):
        """'T3' or 'T3-T7': those states of a region, in order, or None with an error."""
        ids = [s["id"] for s in reg["states"]]
        a, _, b = str(spec).partition("-")
        b = b or a
        if a not in ids or b not in ids or ids.index(a) > ids.index(b):
            have = f"{ids[0]}..{ids[-1]}" if ids else "none: nothing was measured"
            self.errors.append(f"{what}: states '{spec}' are not in that region (it has {have})")
            return None
        return reg["states"][ids.index(a) : ids.index(b) + 1]

    def time(self, v, what):
        """A time the agent read: seconds inside the video, or 'end'; None with an error."""
        if v == "end":
            return self.dur
        if number(v) and -EDGE_SLACK_S <= v <= self.dur + EDGE_SLACK_S:
            return float(min(max(v, 0.0), self.dur))
        self.errors.append(
            f"{what}: {json.dumps(v)} is not a time in this video (seconds from 0 to {self.dur}, or 'end')"
        )
        return None

    def span(self, v, what):
        """[on, off] read by the agent, or None with an error (one: for the first time that is not one)."""
        if not (isinstance(v, list) and len(v) == 2):
            self.errors.append(f"{what}: give [on, off] in seconds")
            return None
        a = self.time(v[0], what)
        b = self.time(v[1], what) if a is not None else None
        if a is None or b is None:
            return None
        if b <= a:
            self.errors.append(f"{what}: {json.dumps(v)} ends before it starts")
            return None
        return [round(a, 3), round(b, 3)]

    def add(self, e):
        if e["id"] in self.ids:
            self.errors.append(f"id '{e['id']}' used twice")
        self.ids.add(e["id"])
        self.ents.append(e)

    # -- the one number check: a read time against the same item's measured edge
    def check_time(self, item, what, t, side, edges, why="no measured edge of this item"):
        """Set a time the agent read (`side`: on or off) against the nearest of `edges`, [(t, name)], the same item's
        measured edges of that side: agrees within a frame interval, differs by N frames up to EDGE_NEAR_S, else not
        measured (with `why` where there is no edge at all). Recorded with both values; the agent's time stands."""
        near = min(edges, key=lambda x: abs(x[0] - t), default=None)
        rec = {"item": item, "what": what, "side": side, "read": round(t, 3)}
        if near is None:
            rec.update(state="not measured", why=why)
        elif abs(near[0] - t) > EDGE_NEAR_S:
            rec.update(state="not measured", why=f"no measured edge within {EDGE_NEAR_S:g} s (nearest {near[1]})")
        else:
            gap = near[0] - t
            frames = round(abs(gap) / self.frame_s)
            rec.update(measured=round(near[0], 3), edge=near[1])
            if abs(gap) <= self.frame_s + EDGE_SLACK_S:
                rec.update(state="agrees")
            else:
                rec.update(state="differs", frames=frames)
        self.checks.append(rec)
        return rec


def region_edges(reg, side, name, span):
    """The measured edges of a `text` or `element` record on one side that are the edges of the item the agent read
    over `span` ([on, off]), [(t, name)]: each state's arrival (where it begins to come in) and on, or its off; an
    element's own in-place and leaving moments too. An `element` run follows one element, so all its edges are the
    item's; a `text` region shows one display after another, and only the states that lie mostly within the span (more
    than half of each one's own time, from its arrival) are the item's: one that lies mostly outside it is another
    display (the word before or after in a caption shown word by word, whose edges can lie within a few frames of this
    one's). An edge cut by the `text` window, or an element edge left unresolved, is no measured edge."""
    out = []
    for st in reg.get("states") or []:
        a = st.get("appearing_from", st["on"])
        if reg.get("cmd") == "text" and min(span[1], st["off"]) - max(span[0], a) <= 0.5 * (st["off"] - a):
            continue
        if side == "on" and not st.get("on_clipped"):
            out.append((st["on"], f"{name} {st['id']} on"))
            if "appearing_from" in st:
                out.append((st["appearing_from"], f"{name} {st['id']} arriving from"))
        if side == "off" and not st.get("off_clipped"):
            out.append((st["off"], f"{name} {st['id']} off"))
    m = reg.get("measured") if reg.get("cmd") == "element" else None
    if isinstance(m, dict):
        gone = set(m.get("edges_unresolved") or {})
        out = [x for x in out if side not in gone]
        if side == "on" and m.get("settled") is not None:
            out.append((m["settled"], f"{name} in place"))
        if side == "off" and m.get("leaving_from") is not None:
            out.append((m["leaving_from"], f"{name} leaving from"))
    return out


# ----------------------------------------------------------------------------- spoken lines
def sentence_pause_warnings(k, a_, ws):
    """One line is one sentence (references/METHOD.md): a sentence end with a pause after it inside a line is two
    lines in one; a comma with a pause after it may be one too (recognizers often join two sentences with a comma)."""
    out = []
    for j in range(len(ws) - 1):
        gap = ws[j + 1]["start"] - ws[j]["end"]
        end = ws[j]["word"].strip().rstrip(CLOSING_QUOTES)
        if gap >= LINE_PAUSE_S and end.endswith(SENTENCE_ENDS):
            out.append(
                f"vs{k}: '{ws[j]['word'].strip()}' (word {a_ + j}) ends a sentence and a {gap:.2f} s "
                f"pause follows; one line is one sentence: end the line at word {a_ + j}"
            )
        elif gap >= LINE_PAUSE_S and end.endswith((",", "，", "、", ";", "；")):
            out.append(
                f"vs{k}: '{ws[j]['word'].strip()}' (word {a_ + j}) is followed by a {gap:.2f} s pause; "
                f"if the words up to it make a complete sentence, end the line at word {a_ + j}"
            )
    return out


# a `~` line edge with a sound to settle it by (JOINED and NO_SOUND edges have none)
EDGE_CLUES = (RUNS_ON, BED, PARTED)


def unsettled_edge_warnings(k, a_, b_, words, vr, audio=None):
    """For a line with no `time` (words a_ to b_ of `words`; vr, audio: the scan's voice record and sound measures):
    its first word's start and its last word's end where they are `~` for a sound (a sound runs on into the edge, stays
    up under the voice there or may, or a quiet parts it from the rest of the word), with what the sound gives each,
    and a voiced sound no word holds, FRICATIVE_MIN_S or longer, that starts within REACH_S after the line's end or
    ends within REACH_S before its start (its own last or first syllable can lie there); one TO DO line, or none."""
    vr = vr or {}
    parts = []
    for i, side in ((a_, "start"), (b_, "end")):
        w = words[i]
        by = (w.get("by") or [None, None])[0 if side == "start" else 1]
        if by not in EDGE_CLUES:
            continue
        t = kept_time(vr, i, side) if by == BED else None  # the time the sound gives it, and what that falls on
        on = sounds_at(audio, t) if t is not None else ""
        given = "" if t is None else f"sound {fmt_t(t)} s" + (f": {on}" if on else "")
        if by == RUNS_ON:
            x0, x1 = next(((x0, x1) for j, s, x0, x1 in vr.get("runs_on") or [] if (j, s) == (i, side)), (None, None))
            why = (
                "a sound runs on past the recognizer's reach"
                if x0 is None
                else f"a sound runs on {fmt_t(x0)}–{fmt_t(x1)} s into it"
                if side == "start"
                else f"a sound runs on out of it, {fmt_t(x0)}–{fmt_t(x1)} s"
            )
            parts.append(f"its {side} ~{fmt_t(w[side])} s is the recognizer's ({why})")
        elif by == BED and vr.get("bed_unsettled"):  # the edges are set against the sound as if it stays up
            parts.append(
                f"its {side} ~{fmt_t(w[side])} s is the recognizer's ("
                + (
                    f"{given}{'; that time holds' if on else ', which holds'} if nothing lies under the voice there; "
                    if given
                    else ""
                )
                + "whether a sound stays up under the voice is unsettled, and where one does the voice can lie "
                "further in)"
            )
        elif by == BED:
            parts.append(
                f"its {side} ~{fmt_t(w[side])} s is the recognizer's ("
                + (f"{given}; " if given else "")
                + "a sound stays up under the voice there, so the voice can lie further in)"
            )
        else:
            note = sound_note(vr, words, w, side, fmt_t).strip()[1:-1]  # "sounds A–B, C–D"
            parts.append(
                f"its {side} ~{fmt_t(w[side])} s stands on a sound a quiet of {REACH_S} s or more parts from the rest "
                f"of the word" + (f" ({note} s)" if note else "")
            )
    t0, t1 = words[a_]["start"], words[b_]["end"]
    for x0, x1, kind in vr.get("no_word") or []:
        if kind != "voiced" or x1 - x0 < FRICATIVE_MIN_S - 1e-9:
            continue
        if 0 <= x0 - t1 < REACH_S:
            parts.append(
                f"a voiced sound no word holds, {fmt_t(x0)}–{fmt_t(x1)} s, starts {x0 - t1:.3f} s after its end "
                f"({fmt_t(t1)} s): it can be the line's last syllable or consonant, or a breath, a laugh or a click"
            )
        if 0 <= t0 - x1 < REACH_S:
            parts.append(
                f"a voiced sound no word holds, {fmt_t(x0)}–{fmt_t(x1)} s, ends {t0 - x1:.3f} s before its start "
                f"({fmt_t(t0)} s): it can be the line's first syllable or consonant, or a breath, a laugh or a click"
            )
    if not parts:
        return []
    return [
        f"vs{k}: " + "; ".join(parts) + ": settle where the voice starts or ends there on frames or with the sound "
        "times; where the voice's edge lies elsewhere than the printed one, give the line its `time` "
        "(references/METHOD.md, section 5, rule 1). The line stays listed until it has a `time`; where the printed "
        "edge stands, nothing more is needed"
    ]


def marked_pauses(ws):
    """A line's pauses over PAUSE_LISTED_S as LINES prints them, [end of the word before, length] as `_pace` holds
    them, with '~' before the end where that edge is not settled on the voice and before the length where either edge
    is not."""
    shown = []
    for i, g in long_pauses(ws):
        me, ms = word_mark(ws[i], "end"), word_mark(ws[i + 1], "start")
        shown.append(f"[{me}{round(ws[i]['end'], 2)}, {me or ms}{g}]")
    return "[" + ", ".join(shown) + "]"


def line_fact(seg, ws, crossing, low, doubt, span, vr=None, words=(), audio=None):
    """The LINES row `build` prints for one spoken line (vr, words, audio: the scan's voice record, its words and its
    sound measures, which give a '~' edge what the sound gives it)."""
    pace, (a, b) = seg["_pace"], seg["time_range"]
    read = seg["_src"].get("time_range") == "seen"
    ma, na = ("", "") if read else (word_mark(ws[0], "start"), sound_note(vr, words, ws[0], "start", fmt_t, audio))
    mb, nb = ("", "") if read else (word_mark(ws[-1], "end"), sound_note(vr, words, ws[-1], "end", fmt_t, audio))
    return (
        f"  {seg['id']} {ma}{fmt_t(a)}{na}–{mb}{fmt_t(b)}{nb} s{' (read)' if read else ''} {pace['per_s']} "
        f"{pace['unit']}/s = {pace['band']}"
        + (f", {pace['trend']}" if pace["trend"] and pace["trend"] != "even" else "")
        + (f", pauses {marked_pauses(ws)}" if pace["pauses_over_0_4s"] else "")
        + (f", crosses {crossing}" if crossing else "")
        + (f", low-prob: {' '.join(low)}" if low else "")
        + (
            f", POSSIBLY NOT SPEECH by the recognizer's own estimates ({doubt}): check the mouth "
            f"(`mouth --words {span}`) before taking it as speech"
            if doubt
            else ""
        )
        + f"  | {seg['text']}"
    )


def changes_at(idx, times):
    """Shot changes at these times in words: "cut 2.000 s, fade 4.250 s"."""
    word = {sh["start"]: sh.get("in_by", "cut") for sh in idx["shots"][1:]}
    return ", ".join(f"{word.get(c, 'cut')} {fmt_t(c)} s" for c in times)


def line_times_source(ws):
    """Where a line's times came from: `measured` when its first word's start and its last word's end were both
    measured on the voice, `recognizer` when either is not settled on the voice: the speech recognizer's time, or the
    time of a sound only the recognizer's span gives the word (`parted`), marked '~' wherever it is printed;
    `_words[].by` says which."""
    return "recognizer" if word_mark(ws[0], "start") or word_mark(ws[-1], "end") else "measured"


def build_lines(b):
    """Spoken lines: the agent's word ranges with speaker, mode and spelling fixes, their times measured on the voice
    where the sound settles them and, where it does not, the recognizer's or a `parted` sound's, marked '~' (or read
    on frames, checked against the voice's edges), and the pace."""
    words, given = b.words, b.R.get("lines")
    explicit = given is not None
    if given is None:
        tm = b.idx.get("transcript_meta") or {}
        given = []
        for ln in tm.get("lines", []):
            ii = [i for i, w in enumerate(words) if w["seg"] == ln["i"]]
            if ii:
                given.append({"words": f"{ii[0]}-{ii[-1]}"})
        if given:
            b.todo.append(
                "no lines in the readings: the transcriber's lines are written as they are, with no speaker or mode"
            )
    if not isinstance(given, list):
        b.errors.append('lines: give a list, [{"words": "0-7", "speaker": "...", "mode": "..."}, ...]')
        return
    used = {}
    for k, ln in enumerate(given, 1):
        what = f"lines[{k - 1}]"
        if not isinstance(ln, dict):
            b.errors.append(f"{what}: give an object with words, speaker and mode")
            continue
        for key in ln:
            if key not in LINE_KEYS:
                b.errors.append(f"{what}: '{key}' is not a key of a line ({', '.join(LINE_KEYS)})")
        r, why = word_range(ln.get("words", ""), len(words))
        if why:
            b.errors.append(f"{what}.words: {why}")
            continue
        a_, b_ = r
        for i in range(a_, b_ + 1):
            if i in used:
                b.errors.append(f"word {i} is in both {used[i]} and vs{k}")
            used[i] = f"vs{k}"
        ws = words[a_ : b_ + 1]
        text = join_words([w["word"] for w in ws])
        src, notes = {"time_range": line_times_source(ws), "text": "measured"}, []
        fix = ln.get("fix") or {}
        if not isinstance(fix, dict):
            b.errors.append(
                f'{what}.fix: give {{"as the transcript has it": "as the caption writes it, or as you read it"}}'
            )
            fix = {}
        for old, new in fix.items():
            if old not in text:
                b.errors.append(f"vs{k}: fix '{old}' is not in the line's transcript text '{text}'")
                continue
            text = text.replace(old, new, 1)
            src["text"] = "seen"  # the agent's spelling (references/METHOD.md, section 5, rule 2)
            notes.append(f"transcript '{old}' -> '{new}' (the agent's fix)")
        mode = ln.get("mode")
        if mode is not None and mode not in SPEAKING_MODES:
            b.errors.append(f"vs{k}: mode '{mode}' is not one of {', '.join(SPEAKING_MODES)}")
        speaker = ln.get("speaker")
        if speaker is not None and not isinstance(speaker, str):
            b.errors.append(f"vs{k}: speaker is a few words saying who speaks")
            speaker = None
        if explicit and mode != "no_dialogue":
            lack = [x for x, v in (("speaker", (speaker or "").strip()), ("mode", mode)) if not v]
            if lack:
                b.todo.append(f"vs{k}: no {' and no '.join(lack)}")
        pace = pace_of(ws, text)  # counted on the line as corrected, timed on its measured words
        seg = {
            "id": f"vs{k}",
            "time_range": [round(ws[0]["start"], 2), round(ws[-1]["end"], 2)],
            "text": text.strip(),
            "mode": mode,
            "speaker": speaker.strip() if isinstance(speaker, str) and speaker.strip() else None,
            "_src": src,
            "_pace": pace,
            "_words": [{k: w[k] for k in ("word", "start", "end", "by") if k in w} for w in ws],
        }
        if "time" in ln:  # the agent's own times stand, set against the voice's measured edges
            tr = b.span(ln["time"], f"{what}.time")
            if tr:
                seg["time_range"], src["time_range"] = tr, "seen"
                for side, t, w, edge in (("on", tr[0], ws[0], "start"), ("off", tr[1], ws[-1], "end")):
                    measured = (w.get("by") or [None, None])[0 if edge == "start" else 1] == SOUND
                    edges = [(w[edge], f"voice {edge} of “{w['word'].strip()}”")] if measured else []
                    b.check_time(f"vs{k}", edge, t, side, edges)
        low = [w["word"] for w in ws if w.get("prob") is not None and w["prob"] < LOW_PROB]
        crosses = [c for c in b.cuts if ws[0]["start"] < c < ws[-1]["end"]]
        if low:
            notes.append("low-probability words: " + ", ".join(low))
        if crosses:
            notes.append("the line runs across " + changes_at(b.idx, crosses))
        if notes:
            seg["_notes"] = notes
        b.todo += sentence_pause_warnings(k, a_, ws)
        if "time" not in ln:
            b.todo += unsettled_edge_warnings(k, a_, b_, words, b.idx.get("voice"), b.idx.get("audio"))
        b.vsegs.append(seg)
        b.line_words[seg["id"]] = ws
        tm = b.idx.get("transcript_meta") or {}
        doubts = [t for t in tm.get("lines", []) if t["i"] in {w["seg"] for w in ws} and speech_doubt(t, tm)]
        doubt = speech_doubt(max(doubts, key=lambda t: t["no_speech_prob"]), tm) if doubts else None
        crossing = changes_at(b.idx, crosses) if crosses else ""
        b.line_facts.append(
            line_fact(seg, ws, crossing, low, doubt, f"{a_}-{b_}", b.idx.get("voice"), words, b.idx.get("audio"))
        )
    music = b.R.get("music_words") or []
    if not isinstance(music, list):
        b.errors.append('music_words: give a list, [{"words": "40-52", "why": "..."}]')
        music = []
    for k, m in enumerate(music):
        r, why = word_range((m or {}).get("words", "") if isinstance(m, dict) else "", len(words))
        if why:
            b.errors.append(f"music_words[{k}].words: {why}")
            continue
        for i in range(r[0], r[1] + 1):
            if i in used:
                b.errors.append(f"word {i} is both a spoken line ({used[i]}) and music")
                break
            used[i] = "music"
        b.music.append(
            {
                "words": m["words"],
                "text": join_words([w["word"] for w in words[r[0] : r[1] + 1]]),
                "why": m.get("why", ""),
            }
        )
    if b.R.get("lines") is not None and words:
        left = [i for i in range(len(words)) if i not in used]
        if left:
            b.todo.append(
                f"words in no line and not set aside as music: {ranges(left)} (give each to a line, or to music_words "
                "with why)"
            )


def ranges(ii):
    """Indices as runs: 3-5, 9."""
    out, run = [], []
    for i in ii:
        if run and i == run[-1] + 1:
            run.append(i)
        else:
            if run:
                out.append(f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0]))
            run = [i]
    if run:
        out.append(f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0]))
    return ", ".join(out)


def speaking_mode(vsegs):
    modes = {v["mode"] for v in vsegs if v["mode"] != "no_dialogue"}
    if not modes:
        return "none"
    if None in modes:
        return "not given"
    if modes == {"on_camera_dialogue"}:
        return "on_camera"
    if modes == {"voiceover"}:
        return "voiceover"
    return "mixed"


# ----------------------------------------------------------------------------- captions
def caption_chunks(b, c, reg, what):
    """A caption's chunks [text, on, off, from] from what it reads: `text` states (["T4-T5", words]: the times are the
    states' edges, `from` the states) or times read on frames ([on, off, words]: checked against the region's edges,
    `from` "read"). Also the states whose style it takes (those it reads, or those a read chunk spans) and notes on
    chunks trimmed to the states that show a layer."""
    chunks, styles, trim = [], [], []
    read = c.get("read")
    if not (isinstance(read, list) and read):
        b.errors.append(f'{what}: give "read": [["T4", "words"], [1.200, 1.467, "words"], ...]')
        return chunks, styles, trim
    for k, x in enumerate(read):
        where = f"{what} read[{k}]"
        if isinstance(x, list) and len(x) == 3 and isinstance(x[2], str):
            tr = b.span(x[:2], where)
            if not tr:
                continue
            chunks.append([x[2], tr[0], tr[1], "read"])
            if reg is None:
                for side, t in zip(("on", "off"), tr):
                    b.check_time(c["id"], f"“{x[2]}” {side}", t, side, [], "no region: nothing measured it")
            else:
                name = c["region"]
                b.check_time(c["id"], f"“{x[2]}” on", tr[0], "on", region_edges(reg, "on", name, tr))
                b.check_time(c["id"], f"“{x[2]}” off", tr[1], "off", region_edges(reg, "off", name, tr))
                styles += [
                    (state_layer(st), st["frames"])
                    for st in reg["states"]
                    if not st.get("empty") and st["on"] < tr[1] and st["off"] > tr[0]
                ]
            continue
        if not (isinstance(x, list) and len(x) == 2 and isinstance(x[0], str) and isinstance(x[1], str)):
            b.errors.append(f'{where}: give ["T4", "words"] (states and the words shown) or [on, off, "words"]')
            continue
        if reg is None:
            b.errors.append(f"{where}: states read need the caption's region (a `text` run)")
            continue
        sts = b.states(reg, x[0], where)
        if not sts:
            continue
        # a state measured as showing no drawn layer is not part of the caption: a chunk ends before it. Trimmed
        # at either end, with a note; inside a chunk it splits two displays
        gone = [s["id"] for s in sts if s.get("empty")]
        if gone:
            while sts and sts[-1].get("empty"):
                sts = sts[:-1]
            while sts and sts[0].get("empty"):
                sts = sts[1:]
            if not sts or any(s.get("empty") for s in sts):
                b.errors.append(
                    f"{where}: {x[0]} includes {', '.join(gone)}, measured as showing no drawn layer (NO LAYER); "
                    "read the states on either side as separate chunks"
                )
                continue
            trim.append(
                f"chunk {x[0]} taken as {sts[0]['id']}-{sts[-1]['id']} "
                f"({fmt_t(sts[0].get('appearing_from', sts[0]['on']))}–{fmt_t(sts[-1]['off'])}): "
                f"{', '.join(gone)} shows no drawn layer (measured)"
            )
        ids = sts[0]["id"] if len(sts) == 1 else f"{sts[0]['id']}-{sts[-1]['id']}"
        chunks.append([x[1], sts[0].get("appearing_from", sts[0]["on"]), sts[-1]["off"], ids])
        styles += [(state_layer(s), s["frames"]) for s in sts]
        if sts[0].get("on_clipped") or sts[-1].get("off_clipped"):
            b.todo.append(
                f"{what}: {ids} touches the edge of the `text` window, so its time there is the window's: run `text` "
                "again over a window that holds the whole caption (a second past where it leaves, never on a cut)"
            )
    chunks.sort(key=lambda x: x[1])
    return chunks, styles, trim


def moving_states(c, reg, sty, chunks):
    """States read by id in which the layer kept changing across the caption's own text line (a word-by-word reveal
    `text` did not separate): its words per cue are then not measured. Only changes reaching across the caption's own
    line count: a recorded screen changing beside the caption in the same region says nothing about it."""
    if reg is None:
        return []
    cb = sty.get("box")
    cy_ = c.get("position_y_ratio")
    if cb:
        mid, half = (cb[1] + cb[3]) / 2, 0.25 * (cb[3] - cb[1])
    elif number(cy_):
        mid, half = cy_, 0.005
    else:
        mid, half = None, 0
    ids = [s["id"] for s in reg["states"]]
    out = []
    for _, _, _, frm in chunks:
        if frm == "read":
            continue
        a, _, z = frm.partition("-")
        for s in reg["states"][ids.index(a) : ids.index(z or a) + 1]:
            ci = s.get("changes_inside")
            if ci and (mid is None or (ci[1] <= mid - half and ci[3] >= mid + half)):
                out.append(s["id"])
    return out


def build_caption(b, c, k):
    """One caption entity: its cues and times from what it reads, its style from the pixels of its states, with the
    agent's own reading replacing a measurement where it gives one."""
    what = f"captions[{k}]"
    if not isinstance(c, dict):
        b.errors.append(f"{what}: give an object with region and read")
        return
    for key in c:
        if key not in CAPTION_KEYS + CAPTION_READ_KEYS:
            b.errors.append(f"{what}: '{key}' is not a key of a caption")
    c = dict(c, id=str(c.get("id") or f"c{k + 1}"))
    what = f"caption {c['id']}"
    reg = b.region(c["region"], what) if "region" in c else None
    if "region" in c and reg is None:
        return
    chunks, styles, trim = caption_chunks(b, c, reg, what)
    if not chunks:
        return
    sty = vote_style(styles)
    text = " ".join(t for t, *_ in chunks if t)
    params = {"text": text}
    src = {"time_range": "measured" if chunks[0][3] != "read" and chunks[-1][3] != "read" else "seen"}
    if sty.get("center"):
        params["position_y_ratio"] = round(sty["center"][1], 3)
        src["params.position_y_ratio"] = "measured"
        if abs(sty["center"][0] - 0.5) >= CENTERED_TOL:
            params["position_x_ratio"] = round(sty["center"][0], 3)
            src["params.position_x_ratio"] = "measured"
    size = size_class(sty.get("row_px_1080w"), text)
    if size:
        params["approximate_size"] = size
        src["params.approximate_size"] = "measured"
    fill = sty.get("fill")
    if fill and not all(int(fill[i : i + 2], 16) >= NEAR_WHITE for i in (1, 3, 5)):
        params["color"] = fill
        src["params.color"] = "measured"
    for key in ("outline_color", "box_color"):
        if sty.get(key):
            params[key] = sty[key]
            src["params." + key] = "measured"
    notes = list(trim)
    moving = moving_states(c, reg, sty, chunks)
    if moving:
        notes.append(
            f"cue_max_words not measured: the layer kept changing inside {', '.join(moving)} (a reveal the `text` "
            "split did not separate)"
        )
    else:
        params["cue_max_words"] = max(count_words(t) for t, *_ in chunks)
        src["params.cue_max_words"] = "measured" if all(x[3] != "read" for x in chunks) else "seen"
    for key in ("voice_anchor", "highlight_words", "highlight_color"):
        if c.get(key):
            params[key] = c[key]
    if params.get("voice_anchor") and params["voice_anchor"] not in b.line_words:
        b.errors.append(f"{what}: voice_anchor '{params['voice_anchor']}' names no spoken line (vs1, vs2 ...)")
    for key in CAPTION_READ_KEYS:
        if key in c:  # the agent's own reading replaces a measurement
            if key in params and params[key] != c[key]:
                notes.append(f"{key}: measured {params[key]}, set to {c[key]} by reading ({c.get('why', 'see notes')})")
            params[key] = c[key]
            src["params." + key] = "seen"
            if c[key] is None:
                params.pop(key)
    if sty.get("shadow_color") and "outline_color" not in params:
        notes.append(f"measured a shadow {sty['shadow_color']}, not an outline")
    if reg is not None and not sty.get("states_measured"):  # worded as `text` words each state (layers.layer_line)
        for word, was in (("withdrawn", True), ("not measured", False)):
            why = sorted({ly.get("why", "") for ly, _ in styles if withdrawn(ly) == was})
            if why:
                notes.append(f"style {word}: " + "; ".join(why))
    elif sty.get("size_why"):  # each a size and place measured and not kept
        notes.append("size and place withdrawn: " + "; ".join(sty["size_why"]))
    if len(chunks) > 1:  # how the caption split into cues over time, each as its words are read
        params["cue_texts"] = [t for t, *_ in chunks]
    e = {
        "id": c["id"],
        "kind": "subtitle",
        "time_range": [round(chunks[0][1], 3), round(chunks[-1][2], 3)],
        "params": params,
        "_src": src,
        "_measured_style": sty,
        "_cues": [{"text": t, "time_range": [round(a, 3), round(z, 3)], "from": f} for t, a, z, f in chunks],
    }
    if moving:
        e["_word_by_word"] = True  # a state the `text` split did not separate: the words come in inside it
    wt = spoken_word_times(b, params)
    if wt:
        e["_word_times"] = wt
    elif params.get("voice_anchor") in b.line_words:
        notes.append(f"no word of the caption is a word of {params['voice_anchor']}'s transcript: no word times")
    if notes:
        e["_notes"] = notes
    take_motion(b, c, e)
    e["_region"] = c.get("region")
    b.add(e)


def entrance_keys(enter, caption):
    """A `track` record's measured entrance as a caption's or graphic's params: the six keys, all or none (a caption
    also takes enter_style), or None when the record holds no whole entrance."""
    if not isinstance(enter, dict):
        return None
    nums = [enter.get(k) for k in ENTER_KEYS[:5]]
    ease = enter.get("enter_ease")
    if not all(number(x) for x in nums + list(ease or [])):
        return None
    if not (isinstance(ease, list) and len(ease) == 4):
        return None
    out = {k: enter[k] for k in ENTER_KEYS}
    if caption and enter.get("enter_style") in ENTER_STYLES:
        out = {"enter_style": enter["enter_style"], **out}
    return out


def take_motion(b, x, e):
    """A caption's or graphic's `"motion": "NAME"`: the `track` run that measured how it moves. When the run measured
    an entrance that lies at the start of the entity's time, its keys go into the params (ENTER_KEYS, and enter_style
    for a caption), tagged measured; the run's exit and its unresolved stretches go to `_local.motion`, as does why no
    entrance was taken."""
    name = x.get("motion")
    if name is None:
        return
    what = f"{'caption' if e['kind'] == 'subtitle' else 'graphic'} {e['id']}"
    rec = b.record(name, what)
    if rec is None:
        return
    if rec.get("kind") != "track":
        b.errors.append(f"{what}: motion '{name}' is no `track` run (look/{name}.json is another command's)")
        return
    out = {"id": e["id"], "track": name}
    seg = next((g for g in rec.get("segments") or [] if g.get("kind") == "enter"), None)
    keys = entrance_keys(rec.get("enter"), e["kind"] == "subtitle")
    a = e["time_range"][0]
    slack = 0.05
    if keys and seg and not (a - slack - keys["enter_dur"] <= seg["from"] <= a + slack + keys["enter_dur"]):
        b.todo.append(
            f"{what}: the `track` run {name} measured an entrance at {fmt_t(seg['from'])}-{fmt_t(seg['to'])} s, not "
            f"where it comes on ({fmt_t(a)} s): run `track` over its own entrance"
        )
        out["enter_why"] = "the run's entrance is not where it comes on"
    elif keys:
        e["params"].update(keys)
        for k in keys:
            e["_src"]["params." + k] = "measured"
        out["enter"] = "in params" + (f" (from {seg['id']})" if seg and seg.get("id") else "")
    else:
        why = [
            u["why"] for u in rec.get("unresolved") or [] if seg and u["from"] <= seg["to"] and seg["from"] <= u["to"]
        ]
        out["enter_why"] = (
            "; ".join(why) if why else "the run measured no entrance" if not seg else "the entrance was not measured"
        )
    if rec.get("exit"):
        out["exit"] = rec["exit"]
    if rec.get("unresolved"):
        out["unresolved"] = rec["unresolved"]
    b.motion.append(out)


def _plain_word(w):
    return "".join(ch for ch in w.casefold() if ch.isalnum())


def spoken_word_times(b, params):
    """When the caption is the caption of a spoken line: each of its display words (its text split on whitespace) with
    the time the line's transcript says it is spoken, as `word_starts` (seconds from the line's start; null for a
    display word that matches no spoken word) and `word_span` (the line's length). Display words and transcript words
    are matched in order, letters and digits compared without case; a caption whose words the transcript does not
    hold gets none."""
    ws = b.line_words.get(params.get("voice_anchor"))
    if not ws:
        return None
    shown = params["text"].split()
    a = [_plain_word(x) for x in shown]
    z = [_plain_word(w["word"]) for w in ws]
    hit = [None] * len(shown)
    for blk in difflib.SequenceMatcher(None, a, z, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            if a[blk.a + k]:
                hit[blk.a + k] = ws[blk.b + k]
    if not any(hit):
        return None
    t0, t1 = ws[0]["start"], ws[-1]["end"]
    return {
        "word_starts": [None if w is None else round(w["start"] - t0, 3) for w in hit],
        "word_span": round(t1 - t0, 3),
    }


def caption_word_prompts(b):
    """For each caption of a spoken line: the runs of its words that stand where the line, as corrected, has other
    words (letters and digits compared without case), so a misheard word the caption spells can be fixed."""
    lines = {v["id"]: v for v in b.vsegs}
    for e in b.ents:
        v = lines.get(e["params"].get("voice_anchor")) if e["kind"] == "subtitle" else None
        if not v:
            continue
        shown, said = e["params"]["text"].split(), v["text"].split()
        a, z = [_plain_word(x) for x in shown], [_plain_word(x) for x in said]
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, z, autojunk=False).get_opcodes():
            if op == "replace":
                b.prompts.append(
                    f"{e['id']} shows “{' '.join(shown[i1:i2])}” where {v['id']}'s transcript has "
                    f"“{' '.join(said[j1:j2])}”: if the caption writes the line word for word, give {v['id']} a fix"
                )


SIBLING_KEYS = ("position_y_ratio", "approximate_size", "color", "outline_color", "box_color")


def fill_captions_from_siblings(caps):
    """A caption whose states all change on the same frames as the picture behind it (or whose measurement was
    withdrawn) takes what it lacks from a measured caption of the same region."""
    for e in caps:
        ms = e["_measured_style"]
        lack = [
            k
            for k in SIBLING_KEYS
            if k not in e["params"]
            and not e["_src"].get("params." + k)
            and (
                k in ("position_y_ratio", "approximate_size")
                and not ms.get("box")
                or k not in ("position_y_ratio", "approximate_size")
                and not ms.get("states_measured")
            )
        ]
        sib = next(
            (
                x
                for x in caps
                if x is not e
                and x["_region"]
                and x["_region"] == e["_region"]
                and x["_measured_style"].get("states_measured")
                and x["_measured_style"].get("box")
            ),
            None,
        )
        if not lack or not sib:
            continue
        got = [k for k in lack if k in sib["params"] and sib["_src"].get("params." + k) == "measured"]
        for k in got:
            e["params"][k] = sib["params"][k]
            e["_src"]["params." + k] = "inferred"
        if "color" in lack and "color" not in sib["params"] and sib["_measured_style"].get("fill"):
            e["_src"]["params.color"] = "inferred"  # the sibling's fill measured white, the default: no value to take
            got.append("color (white)")
        if got:
            e.setdefault("_notes", []).append(f"{', '.join(got)} taken from {sib['id']} (same region, measured)")


def caption_lines(e):
    """The CAPTIONS rows `build` prints for one caption: values read or taken from another caption are tagged so."""
    p_, ms, sr = e["params"], e["_measured_style"], e["_src"]

    def val(k):
        tag = {"seen": " (read)", "inferred": " (inferred)"}.get(sr.get("params." + k), "")
        return f"{p_.get(k)}{tag}" if k in p_ else "-"

    fill = val("color") if "color" in p_ else ("white" if ms.get("fill") else "-")
    return [
        f"  {e['id']}: {e['time_range'][0]:.3f}–{e['time_range'][1]:.3f} s y {val('position_y_ratio')} "
        f"size {val('approximate_size')} fill {fill} outline {val('outline_color')} "
        f"box {val('box_color')} cue {val('cue_max_words')} "
        f"[{ms.get('states_measured')}/{ms.get('states')} states measured"
        f"{'; shadow ' + ms['shadow_color'] if ms.get('shadow_color') else ''}]  {p_['text']}"
    ] + [f"      {x}" for x in e.get("_notes") or [] if str(x).startswith("chunk ")]


def build_captions(b):
    given = b.R.get("captions") or []
    if not isinstance(given, list):
        b.errors.append('captions: give a list, [{"id": "c1", "region": "cap", "read": [["T1", "words"]]}, ...]')
        return
    for k, c in enumerate(given):
        build_caption(b, c, k)
    caps = [e for e in b.ents if e["kind"] == "subtitle"]
    fill_captions_from_siblings(caps)
    for e in caps:
        b.cap_report += caption_lines(e)


# ----------------------------------------------------------------------------- graphics
def build_graphics(b):
    given = b.R.get("graphics") or []
    if not isinstance(given, list):
        b.errors.append('graphics: give a list, [{"id": "g1", "what": "...", "region": "NAME"}, ...]')
        return
    for k, g in enumerate(given):
        if not isinstance(g, dict):
            b.errors.append(f"graphics[{k}]: give an object with what and region (or box and time)")
            continue
        for key in g:
            if key not in GRAPHIC_KEYS:
                b.errors.append(f"graphics[{k}]: '{key}' is not a key of a graphic ({', '.join(GRAPHIC_KEYS)})")
        gid = str(g.get("id") or f"g{k + 1}")
        what = f"graphic {gid}"
        reg = b.region(g["region"], what) if "region" in g else None
        if "region" in g and reg is None:
            continue
        params = {"description": str(g.get("description") or "")}
        if g.get("inline_text"):
            params["inline_text"] = g["inline_text"]
        src, notes = {}, []
        sts = []
        if reg is not None and reg.get("states"):
            spec = g.get("states", reg["states"][0]["id"] + "-" + reg["states"][-1]["id"])
            sts = b.states(reg, spec, what) or []
            sts = [s for s in sts if not s.get("empty")]
        if "time" in g:  # read on frames: it stands, set against the region's own edges
            tr = b.span(g["time"], f"{what} time")
            if not tr:
                continue
            src["time_range"] = "seen"
            for side, t in zip(("on", "off"), tr):
                edges = region_edges(reg, side, g["region"], tr) if reg is not None else []
                b.check_time(gid, side, t, side, edges, "no region: nothing measured it")
        elif sts:
            tr = [round(sts[0].get("appearing_from", sts[0]["on"]), 3), round(sts[-1]["off"], 3)]
            src["time_range"] = "measured"
            if sts[0].get("on_clipped") or sts[-1].get("off_clipped"):
                b.todo.append(
                    f"{what}: its states touch the edge of the `text` window, so its time there is the window's; "
                    "run `text` again over a window that holds all of it"
                )
        else:
            why = (reg or {}).get("why") or "it has no region"
            b.errors.append(f'{what}: no times measured ({why}): give "time": [on, off] read on frames')
            continue
        if "box" in g:
            bx = g["box"]
            if not (isinstance(bx, list) and len(bx) == 4 and all(number(v) for v in bx)):
                b.errors.append(f"{what}: give box as [x0, y0, x1, y1], shares of the frame")
                continue
            params.update(box_params(bx))
            src.update({f"params.{f}": "seen" for f in ("x_ratio", "y_ratio", "width_ratio", "height_ratio")})
        else:
            sty = vote_style([(state_layer(s), s["frames"]) for s in sts])
            if sty.get("box"):
                params.update(box_params(sty["box"]))
                src.update({f"params.{f}": "measured" for f in ("x_ratio", "y_ratio", "width_ratio", "height_ratio")})
            else:
                why = next((s["layer"].get("why", "") for s in sts if not (s.get("layer") or {}).get("measured")), "")
                notes.append("box not measured" + (f": {why}" if why else ""))
                b.todo.append(f'{what}: no box measured{f" ({why})" if why else ""}: give "box" read on frames')
        params["split"] = bool(g.get("split", False))
        e = {
            "id": gid,
            "kind": "graphic",
            "what": str(g.get("what") or ""),
            "time_range": tr,
            "params": params,
            "_src": src,
        }
        if not e["what"]:
            b.todo.append(f'{what}: no "what" (a few words saying what it is)')
        if notes:
            e["_notes"] = notes
        e["_region"] = g.get("region")
        take_motion(b, g, e)
        b.add(e)


# ----------------------------------------------------------------------------- withdrawn rows, the format
def withdraw_rows(b):
    """Tool rows the agent judges false, taken out of the rendered tables with its reason: a shot change by the shot
    it starts (`S5`) or a picture change by its event id (`E4`, as SHOTS and the changes list print it)."""
    given = b.R.get("withdraw") or []
    if not isinstance(given, list):
        b.errors.append('withdraw: give a list, [{"id": "S5", "why": "..."}, ...]')
        return
    by_shot = {sh["id"]: sh for sh in b.idx["shots"][1:]}
    first = {sh["frames"][0]: sh["id"] for sh in b.idx["shots"][1:]}
    events = {e["id"]: e for e in b.idx["events"]}
    for k, x in enumerate(given):
        if not (isinstance(x, dict) and isinstance(x.get("id"), str) and str(x.get("why") or "").strip()):
            b.errors.append(f'withdraw[{k}]: give {{"id": "S5", "why": "why it is not what the tool says"}}')
            continue
        iid = x["id"]
        if iid in by_shot:
            ev = next(
                (e for e in b.idx["events"] if e["kind"] == "cut" and e["frame"] == by_shot[iid]["frames"][0]), None
            )
        else:
            ev = events.get(iid)
        if ev is None:
            b.errors.append(
                f"withdraw[{k}]: '{iid}' is no shot change (S2 ... S{len(b.idx['shots'])}) or picture change (E1 ...) "
                "of this scan"
            )
            continue
        shot = first.get(ev["frame"]) if ev["kind"] == "cut" else None
        if any(w["event"] == ev["id"] for w in b.withdrawn):
            b.errors.append(f"withdraw[{k}]: '{iid}' is withdrawn twice")
            continue
        b.withdrawn.append(
            {
                "id": iid,
                "event": ev["id"],
                "t": by_shot[shot]["start"] if shot else ev["t"],
                "kind": ev.get("transition", "cut") if shot else ev["kind"],
                "shot": shot,
                "why": x["why"].strip(),
            }
        )


def check_video_format(b):
    """video_format = how the camera picture is divided at one moment, never how many shots. A measured split layout
    is either two camera pictures at once (a split video_format) or a recording, card or screenshot in one pane beside
    camera footage (a graphic with split: true on single_shot)."""
    vf = b.R.get("video_format") or "single_shot"
    if vf not in VIDEO_FORMATS:
        b.errors.append(f"video_format '{vf}' is not one of {', '.join(VIDEO_FORMATS)}")
    split = [e for e in b.ents if e["kind"] == "graphic" and e["params"].get("split")]
    if vf != "single_shot" and split:
        b.errors.append(
            f"video_format {vf} with a split graphic: a recording or card beside camera footage is a split graphic on "
            "single_shot; a split video_format needs two camera pictures at once"
        )
    for P in b.idx.get("panes") or []:
        if vf == "single_shot" and not split:
            b.errors.append(
                f"{P['id']}: the frame is split {P['axis']} at {P['seam']:.3f} from {fmt_t(P['on'])} to "
                f"{fmt_t(P['off'])} s (measured), but video_format is single_shot and no graphic has split: true. Two "
                "camera pictures at once: video_format "
                f"{'split_screen_top_bottom' if P['axis'] == 'top/bottom' else 'split_screen_left_right'}; a "
                f"recording, card or screenshot in one pane: a graphic with split: true (element on region {P['id']})"
            )


def unread_todo(b):
    """`text` states that show a layer no caption or graphic reads (the times read on them, together, cover no more than
    half of the state: a state read word by word is read), and `element` runs, the agent's or the scan's drawn
    elements, that no graphic names."""
    taken = {}
    for e in b.ents:
        name = e.get("_region")
        if not name:
            continue
        spans = taken.setdefault(name, [])
        for c in e.get("_cues") or [{"time_range": e["time_range"]}]:
            spans.append(c["time_range"])
    runs = []
    for f in b.idx.get("followups", []):
        name = os.path.splitext(os.path.basename(f.get("json") or ""))[0]
        if f.get("cmd") in ("text", "element") and name:
            runs.append((f["cmd"], name, "element run"))
    runs += [("element", m["id"], "drawn element") for m in b.idx.get("elements") or [] if m.get("id")]
    for cmd, name, kind in dict(((n, (c, n, k)) for c, n, k in runs)).values():
        p = os.path.join(b.d, "look", name + ".json")
        rec = b.records.get(name) or (read_json(p, "record") if os.path.exists(p) else {})
        sts = [s for s in rec.get("states") or [] if not s.get("empty")]
        if cmd == "element":
            if sts and name not in taken:
                b.todo.append(f"{kind} {name}: no graphic names it as its region")
            continue
        left = [s["id"] for s in sts if 2 * covered(taken.get(name, []), s["on"], s["off"]) <= s["off"] - s["on"]]
        if left:
            b.todo.append(
                f"text region {name}: {len(left)} state(s) no caption or graphic reads ({', '.join(left)}): read each "
                "that shows a caption; leave those that show only the picture behind"
            )


SHORT_UNRESOLVED_FRAMES = 2  # an unresolved stretch this short can be a hard cut inside fast motion (METHOD, section 3)
AROUND_FRAMES = 3  # frames on each side of it to look at


def short_unresolved_todo(b):
    """Each stretch over which the scan's camera fit is unresolved for SHORT_UNRESOLVED_FRAMES frames or fewer, with
    the frames to look at around it (AROUND_FRAMES on each side, within the shot), until a `frames` run shows every
    frame from one frame before it to one after, within the shot. Frames are compared by index, and the times printed
    are rounded outward to the ms, so a run of the printed command shows every frame it names."""
    fi, pts = b.frame_s, b.pts
    runs = [f for f in b.idx.get("followups") or [] if f.get("cmd") == "frames" and f.get("window")]

    def shown(f):
        """The frames a `frames` run showed: every frame of its window, or none where it skipped some (`--every`)."""
        sel = frames_between(pts, *f["window"])
        cells = sum(im.get("cells") or 0 for im in f.get("images") or [] if isinstance(im, dict))
        return set(sel) if cells == len(sel) else set()

    def outward(i, side):
        """Frame i's time rounded to the ms away from the frames it bounds (side -1: before them, 1: after)."""
        t = round(pts[i], 3)
        return t - 0.001 if side < 0 and t > pts[i] + 1e-6 else t + 0.001 if side > 0 and t < pts[i] - 1e-6 else t

    for sh in b.idx["shots"]:
        s0, s1 = sh["frames"]
        for u in (sh.get("camera") or {}).get("unresolved") or []:
            n = round((u["to"] - u["from"]) / fi)
            if n > SHORT_UNRESOLVED_FRAMES:
                continue
            i0, i1 = nearest_frame(pts, u["from"]), nearest_frame(pts, u["to"])
            need = set(range(max(s0, i0 - 1), min(s1, i1 + 1) + 1))
            if any(need <= shown(f) for f in runs):
                continue
            lo = outward(max(s0, i0 - AROUND_FRAMES), -1)
            hi = outward(min(s1, i1 + AROUND_FRAMES), 1)
            b.todo.append(
                f"{sh['id']}: the camera's fit is unresolved over {'two frames' if n == 2 else 'one frame'}, "
                f"{fmt_t(u['from'])}–{fmt_t(u['to'])} s: a hard cut inside fast motion can hide there; look at every "
                f"frame from {fmt_t(lo)} to {fmt_t(hi)} s (`frames DIR --from {fmt_t(lo)} --to {fmt_t(hi)}`, no "
                "`--every`) and decide it as a change inside one shot or a cut (references/METHOD.md, section 3, "
                "Camera; section 4)"
            )


def sound_apart_todo(b):
    """Where UNDER THE VOICE's two kinds of pause lie apart in time (sound.pauses_apart): what lies under the voice is
    said for each part apart. Nothing in the readings or the account settles it, so it stays listed. A pause that stays
    up does so throughout (its quietest 20 ms does), and one that falls does somewhere inside it, so the change lies
    between the start of the last pause that falls and that of the first that stays up, or between the end of the last
    that stays up and that of the first that falls."""
    pauses = ((b.idx.get("audio") or {}).get("under_voice") or {}).get("pauses") or []
    runs = pauses_apart(pauses)
    if not runs:
        return
    (k1, n1, a1, z1), (k2, _, a2, z2) = runs
    last, first = sorted(p for p in pauses if p[3] in APART_WORDS)[n1 - 1 : n1 + 1]
    x, y = (last[0], first[0]) if k1 == "silent" else (last[1], first[1])
    b.todo.append(
        f"sound under the voice: the pauses that {APART_WORDS[k1]} lie from {a1:.2f} to {z1:.2f} s and those that "
        f"{APART_WORDS[k2]} from {a2:.2f} to {z2:.2f} s (UNDER THE VOICE): say in the account's Sound what lies under "
        f"the voice in each part, from the windows of SOUND WINDOWS over that part's pauses and gaps (`pause` and "
        f"`sound`), and that it changes between {x:.2f} and {y:.2f} s, or that the numbers leave a part unsettled; "
        "where the pauses stay up, never write that nothing lies under the voice (references/METHOD.md, section 8; "
        "this line stays listed: it is done when the account's Sound says it)"
    )


def covered(spans, a, z):
    """How much of a to z the spans ([on, off]) cover together."""
    out, end = 0.0, a
    for s0, s1 in sorted(spans):
        s0, s1 = max(s0, end), min(s1, z)
        if s1 > s0:
            out, end = out + s1 - s0, s1
    return out


def build_metadata(b):
    vf = b.R.get("video_format") or "single_shot"
    lang = b.R.get("language") or (b.idx.get("transcript_meta") or {}).get("language")
    unknown = speech_unknown(b)
    b.meta = {
        "duration_seconds": b.dur,
        "video_format": vf,
        "language": lang,
        "speaking_mode": speaking_mode(b.vsegs),
        "_src": {
            "duration_seconds": "measured",
            # with the speech not transcribed nothing measured whether anyone speaks: "none" only means that the
            # analysis has no spoken lines; with words set aside as not speech the value rests on that judgment
            "speaking_mode": "not_measured" if unknown else "seen" if b.music else "measured",
            "video_format": "seen" if b.R.get("video_format") else "default",
            "language": "seen" if b.R.get("language") else "measured",
        },
    }
    if not lang:
        b.todo.append('language unknown: no transcript language; give "language" (the on-screen text\'s)')


def speech_unknown(b):
    """Why the speech is not known (speech recognition failed or did not run on a video with sound), or None."""
    st = stages_of(b.idx)["speech_recognition"]
    return st["why"] if st["state"] != "ran" and b.idx["facts"].get("has_audio") else None


def sound_at_record(c):
    """A change's record under sound_at_picture as riffsheet.json holds it: its events' type, onset, offset from the
    change and level (index.json keeps each band's change and a rise's climb beside them)."""

    def ev(x):
        return {k: x[k] for k in ("type", "t", "dt", "db")}

    return {k: c[k] for k in ("id", "kind", "span")} | {
        "on": [ev(x) for x in c["on"]],
        "nearest": ev(c["nearest"]) if c.get("nearest") else None,
    }


def sound_at_picture_doc(b):
    """Which shot changes, flashes and dips, and caption appearances a sound event falls on, as scan measured for the
    picture changes and the same way for each caption's measured on time (times only, not what the sound is)."""
    sc, au = b.idx.get("sound_at_cuts"), b.idx.get("audio")
    if not sc or not au:
        return None
    caps = [
        {"id": e["id"], "kind": "caption", "span": [e["time_range"][0]] * 2}
        for e in b.ents
        if e["kind"] == "subtitle" and e["_src"].get("time_range") == "measured"
    ]
    cap = sound_at_picture(caps, au["events"], sc["tolerance_s"], sc["duration_s"])
    doc = {
        "tolerance_s": sc["tolerance_s"],
        "peaks_and_rises": sc["rises"],
        "cuts": {
            "summary": sound_at_summary(sc, change_noun(sc["changes"], "cuts", "shot changes")),
            "by_chance": sc["by_chance"],
            "changes": [sound_at_record(c) for c in sc["changes"]],
        },
    }
    fl = sc.get("flashes")
    if fl is not None:
        doc["flashes"] = {
            "summary": sound_at_summary(fl, change_noun(fl["changes"], "flashes or dips", "flashes and dips")),
            "by_chance": fl["by_chance"],
            "changes": [sound_at_record(c) for c in fl["changes"]],
        }
    doc["captions"] = {
        "summary": sound_at_summary(cap, "caption appearances"),
        "by_chance": cap["by_chance"],
        "changes": [sound_at_record(c) for c in cap["changes"]],
    }
    return doc


SOUND_KEYS = ("loudness", "quiet", "under_voice", "bands_in_quiet", "pulse", "end", "mono", "side_under_mix_db")


def events_no_word(b):
    """The loudness events no word of a spoken line lies under. scan set each against every word the transcriber
    returned (`during_speech`); here only the words of the lines count, so words set aside as music_words, or in no
    line, hide none. A moment lies under a word as scan counts it (voice.held_spans, with audio.speech_test's slack),
    at the time scan set it at: a loudness peak's refined onset where the voice was measured, else the event's time.
    With every word in a line, scan's own `during_speech` stands."""
    evs = b.idx["audio"].get("events", [])
    spoken = {id(w) for ws in b.line_words.values() for w in ws}
    keep = [i for i, w in enumerate(b.words) if id(w) in spoken]
    if len(keep) == len(b.words):
        return [e for e in evs if not e.get("during_speech")]
    vr = b.idx.get("voice") or {}
    held = held_spans(b.words, vr)
    speech = speech_test([held[i] for i in keep])
    onset = vr.get("state") == "measured"
    return [
        e
        for e in evs
        if not e.get("during_speech") or not speech(e["onset_t"] if onset and e.get("onset_t") is not None else e["t"])
    ]


def sound_doc(b):
    """The sound measurements riffsheet.md's sound table shows, as index.json holds them, with the loudness events no
    word of a spoken line lies under, the sounds no word holds (voice.py), and the pitch stability and harmonic ratio of
    the windows over the quiet stretches UNDER THE VOICE measures (their least, median and most: what tells a tonal bed
    from noise); None without an audio track."""
    au = b.idx.get("audio")
    if not au:
        return None
    out = {k: au[k] for k in SOUND_KEYS if k in au}
    out["events_no_word"] = events_no_word(b)
    spans = {(x["from"], x["to"]) for x in under_voice_stretches(au.get("quiet") or {}) if not x.get("gap")}
    wins = [w for w in load_sound(b.d) or [] if (w["from"], w["to"]) in spans]
    held = {}
    for key in ("pitch_stability", "harmonic_ratio"):
        v = sorted(w[key] for w in wins if w.get(key) is not None)
        if v:
            held[key] = [v[0], v[len(v) // 2], v[-1]]
    if held:
        out["pause_windows"] = dict(held, windows=len(wins))
    vr = b.idx.get("voice") or {}
    if vr.get("state") == "measured":
        out["no_word"] = vr.get("no_word") or []
    return out


def check_counts(b):
    out = {"agrees": 0, "differs": 0, "not measured": 0}
    for c in b.checks:
        out[c["state"]] += 1
    return out


def analysis_of(b, out_dir):
    """The riffsheet.json document."""
    idx = b.idx
    return {
        "format_version": FORMAT_VERSION,
        "account": b.account or "",
        "audio": {"voice_segments": b.vsegs, "sound": sound_doc(b)},
        "scene_entities": [{k: v for k, v in e.items() if k != "_region"} for e in b.ents],
        "metadata": b.meta,
        "_local": {
            "method": "riffsheet build",
            "scan": os.path.relpath(b.d, out_dir),
            "stages": stages_of(idx),
            "cuts": b.cuts,
            "non_cut_changes": [
                {k: e[k] for k in ("id", "t", "kind", "box")} for e in idx["events"] if e["kind"] != "cut"
            ],
            "withdrawn": b.withdrawn,
            "sound_at_picture": sound_at_picture_doc(b),
            "dropped_as_music": b.music,
            **({"motion": b.motion} if b.motion else {}),
            "followups": [
                {k: f.get(k) for k in ("cmd", "json", "window", "box", "frames")} for f in idx.get("followups", [])
            ],
            "checks": b.checks,
            "check_counts": check_counts(b),
            "todo": b.todo + b.prompts,
        },
    }


STAGES = (build_lines, build_captions, build_graphics, withdraw_rows, check_video_format, build_metadata)


def built(d, idx, pts, words, R, account=None):
    """The build after every stage has run on readings R and the account."""
    b = Build(d, idx, pts, words, R, account)
    if not isinstance(R, dict):
        b.errors.append("the readings file holds no JSON object")
        return b
    for key in R:
        if key not in READINGS_KEYS:
            b.errors.append(f"'{key}' is not a key of the readings file ({', '.join(READINGS_KEYS)})")
    for stage in STAGES:
        stage(b)
    caption_word_prompts(b)
    unread_todo(b)
    short_unresolved_todo(b)
    sound_apart_todo(b)
    if account is None:
        b.todo.append("no account (--account): riffsheet.md holds the measured tables only")
    else:
        found = set(re.findall(r"\{\{(\w+)\}\}", account))
        for p in PLACEHOLDERS:
            if p not in found:
                b.todo.append(f"the account has no {{{{{p}}}}}: its table is put at the end")
        for p in sorted(found - set(PLACEHOLDERS)):
            b.todo.append(f"the account's {{{{{p}}}}} is no table ({', '.join(PLACEHOLDERS)}): left as written")
    return b


def check_line(c):
    """One time check, for the agent: both values and what to do."""
    if c["state"] == "not measured":
        return f"{c['item']} {c['what']} {c['read']:.3f} s: not measured ({c['why']}); yours stands"
    way = "later" if c["measured"] > c["read"] else "earlier"
    return (
        f"{c['item']} {c['what']} {c['read']:.3f} s: the tool's {c['edge']} is {c['measured']:.3f} s, "
        f"{c['frames']} frame{'s' * (c['frames'] != 1)} {way}: look again on frames; keep yours if they show it"
    )


def print_report(b):
    n = check_counts(b)
    print(
        f"  {b.dur} s, {len(b.idx['shots']) - sum(1 for w in b.withdrawn if w['shot'])} shot(s), speaking "
        f"{b.meta['speaking_mode']}"
        + (" (speech not transcribed)" if speech_unknown(b) else "")
        + f", {len(b.vsegs)} line(s), {sum(e['kind'] == 'subtitle' for e in b.ents)} caption(s), "
        f"{sum(e['kind'] == 'graphic' for e in b.ents)} graphic(s), {len(b.withdrawn)} row(s) withdrawn"
    )
    for line in stage_lines(stages_of(b.idx), b.idx["facts"]):
        print("NOT IN THIS ANALYSIS: " + line + " riffsheet.md says so with the spoken lines.")
    for line in untested_lines(stages_of(b.idx)):
        print("OUTSIDE THE TESTED PATH: " + line + " riffsheet.md says so with the spoken lines.")
    if b.line_facts:
        print("LINES (measured: times on the voice, '~' not settled on the voice; pace, shot changes crossed)")
        print("\n".join(b.line_facts))
    if b.cap_report:
        print("CAPTIONS (style measured from pixels; a value of yours replaces it only after looking)")
        print("\n".join(b.cap_report))
    sp = sound_at_picture_doc(b)
    if sp and sp["captions"]["changes"]:
        print("SOUND AT CAPTION APPEARANCES (measured times, not what the sound is): " + sp["captions"]["summary"])
    print(
        f"CHECKS: {len(b.checks)} time(s) you read, set against the same item's measured edge: {n['agrees']} agree, "
        f"{n['differs']} differ, {n['not measured']} not measured"
    )
    for c in b.checks:
        if c["state"] != "agrees":
            print("  - " + check_line(c))
    todo = b.todo + b.prompts
    if todo:
        print(f"TO DO ({len(todo)}; none of it stops the build)")
        for t in todo:
            print("  - " + t)


def cmd_build(a):
    d = os.path.abspath(a.dir)
    idx, pts, words = load_dir(d)
    if not a.readings and not a.account:
        return build_sheet(d, idx, words, [sh["start"] for sh in idx["shots"][1:]])
    out_dir = os.path.abspath(a.out or os.path.join(d, "out"))
    outs = [os.path.join(out_dir, f) for f in ("riffsheet.json", "riffsheet.md")]
    for f in outs:  # never leave an earlier analysis behind as if it were this one: a build that stops writes none
        if os.path.exists(f):
            os.remove(f)
    R = read_json(a.readings, "readings file") if a.readings else {}
    account = None
    if a.account:
        try:
            with open(a.account, encoding="utf-8") as f:
                account = f.read()
        except OSError as e:
            die(f"account {a.account}: {e.strerror}")
    os.makedirs(out_dir, exist_ok=True)
    b = built(d, idx, pts, words, R, account)
    if b.errors:
        print(f"PROBLEMS IN THE READINGS ({len(b.errors)}): fix each and build again")
        for p in b.errors:
            print("  - " + p)
        die(f"build: nothing written: {len(b.errors)} problem(s) in the readings, listed above")
    # files meant to be shared: no home folder in them (it names the person)
    analysis = private_doc(analysis_of(b, out_dir))
    bad = validate(json.loads(json.dumps(analysis)), ANALYSIS_SCHEMA)
    if bad:
        die(
            f"build: nothing written: the analysis does not fit the format (schema/riffsheet.schema.json), "
            f"{len(bad)} problem(s): " + "; ".join(bad[:8]) + (" ..." if len(bad) > 8 else "")
        )
    write_json(outs[0], analysis, indent=1, ensure_ascii=False)
    write_text(outs[1], private(report_md(b.idx, analysis)))
    print(f"build: {out_dir}/riffsheet.json and riffsheet.md")
    print_report(b)


# ----------------------------------------------------------------------------- the build sheet
def changes_line(idx):
    """The build sheet's picture changes: the shot changes by kind (cuts, fades, dissolves), then the flashes and dips,
    which start no shot."""
    at = {}
    for sh in idx["shots"][1:]:
        at.setdefault(sh.get("in_by", "cut"), []).append(sh["start"])
    for e in idx["events"]:
        if e["kind"] in FLASHES:
            at.setdefault(e["kind"], []).append(e["t"])
    out = "cuts at " + (", ".join(f"{fmt_t(c)} s" for c in at.get("cut", [])) or "none")
    for k in ("fade", "dissolve") + FLASHES:
        if at.get(k):
            out += f"; {PLURALS[k]} at " + ", ".join(f"{fmt_t(c)} s" for c in at[k])
    return out + (" (a flash or dip starts no shot)" if any(at.get(k) for k in FLASHES) else "")


def tracked(d, f):
    """Whether look/f is a `track` or `camera` record: the measure of a movement, not a region a caption or graphic
    reads (a file that holds no JSON is someone else's, and is listed as before)."""
    try:
        with open(os.path.join(d, "look", f), encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError):
        return False
    return isinstance(rec, dict) and rec.get("kind") in ("track", "camera")


def build_sheet(d, idx, words, cuts):
    """Without readings or an account: the measured facts the readings are written against."""
    tm = idx.get("transcript_meta") or {}
    print(f"build sheet for {d} (no readings or account given: nothing written)")
    print(f"duration {idx['facts']['duration_video_s']} s; " + changes_line(idx))
    if not words:
        st = stages_of(idx)["speech_recognition"]
        if st["state"] == "ran":
            print(f"no transcript words: speech recognition ({st['by']}) heard none")
        else:
            verb = "failed" if st["state"] == "failed" else "did not run"
            print(
                f"no transcript words: speech recognition {verb}: {st['why']}. The readings have no lines; never "
                "write that nobody speaks: whether anyone does is not known"
            )
    else:
        for line in untested_lines(stages_of(idx)):
            print("TRANSCRIPT: " + line)
        measured = (idx.get("voice") or {}).get("state") == "measured"
        print(
            f"WORDS language {tm.get('language')}: index:word@start (seconds), '?' = probability < 0.5, "
            f"'|gap|' = pause of {LINE_PAUSE_S} s or more ('|~gap|': an edge of it is not settled on the voice), "
            f"'✂' = a new shot. Lines L0, L1 ... are the transcriber's, "
            f"not yours (`mouth --line N` takes N; `mouth --words A-B` takes one of your own lines). PACE below gives "
            f"the measured band for each sentence as the transcript punctuates it"
        )
        if measured:
            print(
                "  Times and pauses are measured on the sound where the voice rises out of a quiet stretch or falls "
                "back into one, or out of a sound that stays up under it. '~' = not settled on the voice: the "
                "recognizer's time, where the sound did not settle the edge (no quiet between two words, the voice "
                "does not stand out of a sound under it there, the sound runs on past the edge further than a "
                "recognizer errs, or no stretch of the voice holds the word), followed by '(sound T)', the time the "
                "sound gives it, where only a sound under the voice kept it (where a sound stays up, the voice can "
                "lie further in than T); where T falls on a rise or band peak the scan lists with no word under it, "
                "what it falls on follows (the voice or another sound: set their bands against the line's words "
                "windows in SOUND WINDOWS); or the time of a sound a quiet of 0.2 s or more parts from the rest of the "
                "word, followed by '(sounds A–B, ...)', every sound the word holds "
                "(one is its voice; another can be a knock, a tap, a note or the end of the word before): measure it "
                "yourself where it matters. "
                "'[no word A–B]' = sound the measure gives no "
                "word to (a breath, a hum, a click, a beat, an effect, or words the transcript lacks: look before "
                "naming it). A breath, a beat or a click just before or after a word's voice, inside the span the "
                "recognizer gives the word or touching the voice, reads as the word's start or end, and so does music "
                "swelling into or out of a word, or an effect on a cut, where a sound stays up under the voice"
            )
        vr, au = idx.get("voice"), idx.get("audio")
        loose = list((vr or {}).get("no_word", []))
        for ln in tm.get("lines", []):
            idxs = [i for i, w in enumerate(words) if w["seg"] == ln["i"]]
            if not idxs:
                continue
            parts = []
            for j, i in enumerate(idxs):
                w = words[i]
                while loose and loose[0][1] <= w["start"] + 1e-9:
                    parts.append(f"[no word {loose[0][0]:.2f}–{loose[0][1]:.2f}]")
                    loose.pop(0)
                if j:
                    p = words[idxs[j - 1]]
                    g = w["start"] - p["end"]
                    if g >= LINE_PAUSE_S:
                        parts.append(f"|{word_mark(p, 'end') or word_mark(w, 'start')}{g:.2f}|")
                for c in cuts:
                    if (words[idxs[j - 1]]["end"] if j else w["start"]) <= c < w["end"] and (j or c > w["start"]):
                        parts.append(f"✂{fmt_t(c)}")
                q = "?" if w.get("prob") is not None and w["prob"] < LOW_PROB else ""
                parts.append(
                    f"{i}:{w['word']}{q}@{word_mark(w, 'start')}{w['start']:.2f}"
                    + sound_note(vr, words, w, "start", audio=au)
                )
            if ln is tm["lines"][-1]:
                parts += [f"[no word {a:.2f}–{z:.2f}]" for a, z, _ in loose]
            a, z = words[idxs[0]], words[idxs[-1]]
            print(
                f" L{ln['i']} {word_mark(a, 'start')}{fmt_t(a['start'])}{sound_note(vr, words, a, 'start', fmt_t, au)}–"
                f"{word_mark(z, 'end')}{fmt_t(z['end'])}{sound_note(vr, words, z, 'end', fmt_t, au)} s  "
                + " ".join(parts)
            )
            doubt = speech_doubt(ln, tm)
            if doubt:
                print(
                    f"    POSSIBLY NOT SPEECH, by the recognizer's own estimates (not measurements of the sound): "
                    f"{doubt}. Check the mouth (`mouth --words {idxs[0]}-{idxs[-1]}`) before taking these words "
                    f"as speech; if their language is not the on-screen text's, also run `transcribe VIDEO --out "
                    f"T_xx.json --language xx{model_option(idx)} --compare T.json` (xx: the on-screen text's language "
                    "code)"
                )
    if words:
        # pace per sentence as the transcript punctuates it: a line is one sentence, so these are usually the lines
        # the readings give
        sents, start = [], 0
        for i, w in enumerate(words):
            end = w["word"].strip().rstrip(CLOSING_QUOTES)
            if end.endswith(SENTENCE_ENDS) or i == len(words) - 1:
                sents.append((start, i))
                start = i + 1
        print(
            "PACE (measured, per sentence as the transcript punctuates it; words A-B: band, rate). A line split "
            "differently gets its own, printed under LINES by build with the readings (counted on the line as "
            "corrected: a spelling fix that joins two misheard words into one changes it)"
        )
        for a_, b_ in sents:
            pc = pace_of(words[a_ : b_ + 1])
            txt = join_words([w["word"].strip() for w in words[a_ : b_ + 1]])
            print(
                f"  {a_}-{b_}: {pc['band']}, {pc['per_s']} {pc['unit']}/s  | {txt[:70]}{'…' if len(txt) > 70 else ''}"
            )
    regs = sorted(f[:-5] for f in os.listdir(os.path.join(d, "look")) if f.endswith(".json") and not tracked(d, f))
    print(
        "TEXT AND ELEMENT RUNS so far (a caption's or graphic's region in the readings): " + (", ".join(regs) or "none")
    )
    for sh in idx["shots"]:
        if sh.get("still_share") is not None:
            print(f"  {sh['id']} {fmt_t(sh['start'])}–{fmt_t(sh['end'])} s still {sh['still_share']}")
