"""Sound features: numbers for each quiet stretch and each stretch of sound between them, for the agent to infer
from, and the summary's SOUND and SOUND WINDOWS blocks.

The windows are the quiet stretches the level finds (audio.quiet_stretches: where the voice pauses, whatever the
transcriber's word times say) and the stretches between them. Per window, measured on the first audio track: its
level, its bed (the quietest 20 ms), whether sound continues there (the rule UNDER THE VOICE uses), each band's
level and the side's, how much of it holds one pitch (autocorrelation), how steady its spectrum stays from frame
to frame (tonal against noise) and its sharp broadband hits, with their times. Numbers and times only: what a sound
is (a voice, music, room sound, an effect) is the agent's inference from them, said to be inferred.
"""

import math
import operator
import os
import re
import statistics
import struct
from itertools import accumulate

from .audio import (
    ATTACK_WITHIN,
    BAND_PEAK_GAP_S,
    BAND_PEAKS,
    BAND_RANGES,
    BED_SILENT_DB,
    BED_UP_DB,
    CLIFF_DB,
    END_LEVELS,
    FLOOR_PCT,
    PULSE_MAX_S,
    PULSE_MIN_S,
    PULSE_MULTIPLES,
    PULSE_SHUFFLE_BLOCK_S,
    QUIET_MIN_S,
    RISE_WITHIN,
    SHARE_DB,
    WORD_EDGE_S,
    WORD_GAP_MIN_S,
    band_power,
    bed_kind,
    blocks_inside,
    median_level,
    mono_16k,
    open_gaps,
    speech_level,
    track_end,
    under_voice_stretches,
)
from .media import run
from .util import read_json, write_json

SOUND = "sound.json"
SR = 16000  # the track is measured as 16 kHz mono (audio.mono_16k), as UNDER THE VOICE is
FULL = 32768.0**2  # full-scale power of 16-bit samples
LEVEL_BLOCK_S = 0.02  # the bed is the quietest 20 ms block, as UNDER THE VOICE measures a pause
SOUNDING_DB = -60  # a frame quieter than this holds too little to measure a pitch or a spectrum on
# pitch: normalized autocorrelation of 40 ms frames every 20 ms, on the track halved to 8 kHz and
# pre-emphasized (so low-frequency rumble, whose samples follow one another closely, does not read as a period)
PITCH_SR = SR // 2
PITCH_SMOOTH = 3  # samples at 8 kHz averaged (pitch_frames): half power at about 1.2 kHz, nothing at 2.67 kHz
PITCH_FRAME_S = 0.04
PITCH_HOP_S = 0.02
PITCH_MIN_HZ, PITCH_MAX_HZ = 50, 1000  # the fundamentals looked for: voices and most instruments' notes
PRE_EMPHASIS = 0.97
PERIODIC_MIN = 0.5  # a frame has a period when its autocorrelation peaks this high at a lag that is a local
# maximum: white noise peaks near 0.15 on 40 ms frames, a held tone near 0.99, voiced speech 0.7-0.95
OCTAVE_SLACK = 0.05  # of peaks this close to the highest, the shortest lag is the period (not twice it)
HOLD_FRAMES = 4  # a pitch is held when this many frames in a row (0.1 s) ...
HOLD_SEMITONES = 0.5  # ... have a period and stay within half a semitone of one another
# spectrum: ffmpeg's aspectralstats on 32 ms frames every 16 ms, of the track pre-emphasized as for the pitch
# (without it the few loudest low bins of a rumble decide alone, and a short stretch of it can read as steady).
# The flux between frames, divided by the frame's power, is about (4 - pi) / 2 for noise of any color (each
# bin's magnitude is new in every frame) and near 0 for a steady tone or chord; harmonic_ratio is 1 minus it
# over that noise value. Measured on drawn sounds (tests/test_sound.py): a chord 1.00; white, pink and brown
# noise 0.02 over 3 s and 0.00-0.09 in pauses of 0.23-0.54 s; a synthesized voice's words 0.00-0.12.
SPECTRUM_WIN = 512
NOISE_FLUX = (4 - math.pi) / 2
# hits: 10 ms levels of the track above 3 kHz (two 2-pole high-passes: 24 dB per octave), where a broadband
# hit keeps much of its energy and a voice's or a tone's partials little. On drawn sounds (clicks, noise bursts
# over a melody, a chord, noise of three colors, a synthesized voice) these values found every click and burst
# and nothing in the steady sounds; in speech they find some consonants
HIT_BLOCK = SR // 100
HIT_HIGHPASS_HZ = 3000
HIT_RISE_DB = 15  # the high band rises this much from the quietest of the 30 ms before ...
HIT_BEFORE = 3  # ... (blocks)
HIT_FLOOR_DB = -50  # ... to at least this level
HIT_SHARE_DB = -10  # and holds a tenth or more of the whole sound's power in that block (broadband)
HIT_GAP_S = 0.05  # hits closer than this are one
HIT_SHOWN = 6  # the summary shows this many hit times per window


def _prefix(xs):
    return list(accumulate(map(operator.mul, xs, xs), initial=0))


def _db(power):
    return 10 * math.log10(power / FULL) if power > 0 else -120.0


class Track:
    """Decoded samples and their power summed in steps of 1 ms (16 samples), which every level below is read
    from: every block, frame and window edge used here falls on a whole step, so the sums are exact (a 20 ms
    block's level is the one UNDER THE VOICE computes)."""

    STEP = SR // 1000

    def __init__(self, samples):
        self.s = samples
        self.n = len(samples)
        st = self.STEP
        steps = (samples[i : i + st] for i in range(0, self.n, st))
        self.cum = list(accumulate((sum(map(operator.mul, b, b)) for b in steps), initial=0))

    def level(self, a, b):
        """The level in dBFS of samples a..b (each rounded to a whole step)."""
        ka, kb = max(0, round(a / self.STEP)), min(len(self.cum) - 1, round(b / self.STEP))
        n = min(self.n, kb * self.STEP) - ka * self.STEP
        return _db((self.cum[kb] - self.cum[ka]) / n) if n > 0 else -120.0

    def blocks(self, step_s):
        W = round(step_s * SR)
        return [self.level(i, i + W) for i in range(0, self.n - W + 1, W)]


def high_band(video, end):
    """The first audio stream ended by `end` (audio.track_end) above HIT_HIGHPASS_HZ, as 16 kHz mono samples
    (as audio.mono_16k decodes it), or None when it does not decode."""
    hp = f"highpass=f={HIT_HIGHPASS_HZ},highpass=f={HIT_HIGHPASS_HZ}"
    r = run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-map", "0:a:0", "-af", (end + "," if end else "") + hp]
        + ["-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    )
    raw = r.stdout
    if r.returncode != 0 or len(raw) < 640:
        return None
    return struct.unpack("<%dh" % (len(raw) // 2), raw[: len(raw) // 2 * 2])


# ----------------------------------------------------------------------------- windows
def windows(words, dur, quiet):
    """The windows measured: [kind, from, to], in order: each quiet stretch (`pause` when the transcriber's words
    are known, `quiet` when they are not); each gap between the transcriber's words (audio.word_gaps) that holds no
    quiet stretch, a `sound` window of its own (no word is found there, and the level is not quiet: a breath, another
    sound, or words the recognizer missed fill it, and its numbers tell which); and each stretch between them
    (`words` when a transcriber's word overlaps it, else `sound`); one window when there is neither. Each is measured
    whole: a quiet stretch's edges are where the level crosses, to 10 ms; a gap's are the words', WORD_EDGE_S in."""

    def between(a, b):
        return "words" if any(w["start"] < b and w["end"] > a for w in words) else "sound"

    gaps = open_gaps(words, dur, quiet)
    marks = sorted(
        [(q["from"], q["to"], "pause" if words else "quiet") for q in quiet] + [g + ("sound",) for g in gaps]
    )
    out, t = [], 0.0
    for a0, b0, kind in marks:
        a, b = max(t, a0), min(dur, b0)
        if b - a <= 1e-9:
            continue
        if a - t > 1e-9:
            out.append([between(t, a), t, a])
        out.append([kind, a, b])
        t = b
    if dur - t > 1e-9 or not out:
        out.append([between(t, dur), t, dur])
    return out


# ----------------------------------------------------------------------------- pitch
def _nacf(f, sq, i, lag):
    """The normalized autocorrelation of frame f (samples i.. of the signal whose running sums of squares are
    sq) at `lag`: the frame against itself `lag` samples later, over the samples both cover."""
    n = len(f)
    e0 = sq[i + n - lag] - sq[i]
    e1 = sq[i + n] - sq[i + lag]
    return sum(map(operator.mul, f, f[lag:])) / math.sqrt(e0 * e1) if e0 > 0 and e1 > 0 else 0.0


def _peak(f, sq, i, r, lag):
    """The autocorrelation peak of frame f near an even `lag` that is higher than the even lags beside it (r holds the
    values read so far, and takes the odd lags read here): (where it lies, how high), from the whole lag it is
    highest at and a parabola through that lag and the two beside it."""

    def at(k):
        if k not in r:
            r[k] = _nacf(f, sq, i, k)
        return r[k]

    k = max((lag - 1, lag, lag + 1), key=at)
    rl, rc, rr = at(k - 1), at(k), at(k + 1)
    den = rl - 2 * rc + rr
    frac = 0.5 * (rl - rr) / den if den < 0 else 0.0  # the parabola's top: where the peak lies ...
    return k + frac, rc - 0.25 * (rl - rr) * frac  # ... and how high


def pitch_frames(tr):
    """Every 40 ms frame every 20 ms: (start time, its period in Hz or None, the autocorrelation at that period,
    or its highest when it has none; None when the frame is quieter than SOUNDING_DB).

    The autocorrelation is read at whole lags of the 8 kHz track, 0.125 ms apart, and its peak at a period lies
    between two of them. A partial whose cycle is a few samples long (a voice's partials near 2-3 kHz, which the
    pre-emphasis lifts) makes that peak narrower than a sample: read at the nearest lag it falls well below the
    peak at twice or three times the period, which can lie on a whole lag, and the period was read an octave or a
    twelfth low (a 150 Hz voice as 50 Hz). So the track is smoothed over PITCH_SMOOTH samples first (which keeps
    the fundamentals looked for and their first partials, to about 1.2 kHz, and takes out what lies above), and each
    peak is placed and its height read from a parabola through its lag and the two beside it before the peaks are
    compared."""
    h = [(a + b) * 0.5 for a, b in zip(tr.s[0::2], tr.s[1::2])]  # 8 kHz (averaging pairs low-passes it)
    c = list(accumulate(h, initial=0))
    h = [(c[i + PITCH_SMOOTH] - c[i]) / PITCH_SMOOTH for i in range(len(h) - PITCH_SMOOTH + 1)]
    del c
    x = [h[0]] + [b - PRE_EMPHASIS * a for a, b in zip(h, h[1:])] if h else []
    del h
    sq = _prefix(x)
    N = round(PITCH_FRAME_S * PITCH_SR)
    hop = round(PITCH_HOP_S * PITCH_SR)
    lo = int(PITCH_SR / PITCH_MAX_HZ)
    hi = int(math.ceil(PITCH_SR / PITCH_MIN_HZ))  # 160 of the frame's 320 samples: half the frame is compared
    out = []
    for i in range(0, len(x) - N + 1, hop):
        t = i / PITCH_SR
        if tr.level(2 * i, 2 * (i + N)) < SOUNDING_DB:
            out.append((t, None, None))
            continue
        f = x[i : i + N]
        r = {lag: _nacf(f, sq, i, lag) for lag in range(lo - 2, hi + 3, 2)}  # every other lag first
        peaks = [
            _peak(f, sq, i, r, lag) for lag in range(lo, hi + 1, 2) if r[lag] > r[lag - 2] and r[lag] >= r[lag + 2]
        ]
        peaks = [p for p in peaks if p[1] >= PERIODIC_MIN and lo <= p[0] <= hi]  # placed inside the range looked for
        if not peaks:
            out.append((t, None, max(r[lag] for lag in range(lo, hi + 1, 2))))
            continue
        best = max(top for _, top in peaks)
        lag, top = min(p for p in peaks if p[1] >= best - OCTAVE_SLACK)
        out.append((t, PITCH_SR / lag, min(1.0, top)))
    return out


def pitch_held(frames):
    """The share of the sounding frames that lie in a held pitch: HOLD_FRAMES frames in a row with a period,
    within HOLD_SEMITONES of one another. None when no frame sounds."""
    sounding = [f for f in frames if f[2] is not None]
    if not sounding:
        return None
    held = set()
    for j in range(len(frames) - HOLD_FRAMES + 1):
        run_ = frames[j : j + HOLD_FRAMES]
        if all(f[1] for f in run_):
            st = [12 * math.log2(f[1]) for f in run_]
            if max(st) - min(st) <= HOLD_SEMITONES:
                held.update(range(j, j + HOLD_FRAMES))
    return len(held) / len(sounding)


# ----------------------------------------------------------------------------- spectrum
def spectrum_frames(video, end):
    """ffmpeg's aspectralstats over the 16 kHz mono track: [(center time, flux / power)] for each 32 ms frame
    every 16 ms (the flux is against the frame before), or (None, why) when ffmpeg gives none."""
    r = run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-i", video, "-map", "0:a:0", "-af"]
        + [
            (end + "," if end else "")
            + f"aresample={SR},aformat=channel_layouts=mono,biquad=b0=1:b1=-{PRE_EMPHASIS}:b2=0:a0=1:a1=0:a2=0,"
            f"aspectralstats=win_size={SPECTRUM_WIN}:overlap=0.5:measure=mean+variance+flux,ametadata=print",
            "-f",
            "null",
            "-",
        ]
    )
    out, t, cur = [], None, {}
    for line in r.stderr.decode("utf-8", "ignore").splitlines():
        m = re.search(r"pts_time:([0-9.]+)", line)
        if m:
            t, cur = float(m.group(1)), {}
            continue
        m = re.search(r"aspectralstats\.1\.(mean|variance|flux)=(\S+)", line)
        if m and t is not None:
            try:
                cur[m.group(1)] = float(m.group(2))
            except ValueError:
                continue
            if len(cur) == 3:
                power = (cur["variance"] + cur["mean"] ** 2) * (SPECTRUM_WIN // 2)
                out.append((t, cur["flux"] ** 2 / power if power > 0 else None))
                t = None
    if not out:
        tail = r.stderr.decode("utf-8", "ignore").strip().splitlines()[-1:] or ["no output"]
        return None, "ffmpeg measured no spectrum: " + tail[0][-200:]
    return out, None


def harmonic_ratio(tr, spec, m0, m1):
    """1 minus the median flux (over NOISE_FLUX) of the sounding spectrum frames inside m0..m1 whose frame
    before is inside too and sounds: 0 for noise, 1 for a spectrum that holds still. None when none sounds."""
    half = SPECTRUM_WIN / 2 / SR
    vals = []
    prev = None
    for t, flux in spec:
        inside = t - half >= m0 - 1e-6 and t + half <= m1 + 1e-6
        sounding = inside and tr.level(round((t - half) * SR), round((t + half) * SR)) >= SOUNDING_DB
        if sounding and prev and flux is not None:
            vals.append(flux)
        prev = sounding
    if not vals:
        return None
    return max(0.0, 1 - statistics.median(vals) / NOISE_FLUX)


# ----------------------------------------------------------------------------- hits
def hits(tr, hp):
    """Sharp broadband hits: a 10 ms block where the track above 3 kHz (`hp`, a Track of high_band) rises
    HIT_RISE_DB or more from the quietest of the HIT_BEFORE blocks before it, to HIT_FLOOR_DB or above, and
    holds HIT_SHARE_DB or more of the whole track's power there (`tr`). Each at the first sample (from the
    block before) that reaches half the largest high-band sample of the hit's first two blocks, with the rise."""
    hf = hp.blocks(0.01)
    lv = tr.blocks(0.01)
    out = []
    last = -1.0
    for k in range(HIT_BEFORE, min(len(hf), len(lv))):
        rise = hf[k] - max(-90.0, min(hf[k - HIT_BEFORE : k]))
        if rise < HIT_RISE_DB or hf[k] < HIT_FLOOR_DB or hf[k] - lv[k] < HIT_SHARE_DB:
            continue
        a, b = (k - 1) * HIT_BLOCK, min(hp.n, (k + 2) * HIT_BLOCK)
        peak = max(abs(v) for v in hp.s[a:b])
        t = next(i for i in range(a, b) if abs(hp.s[i]) * 2 >= peak) / SR
        if t - last < HIT_GAP_S:
            continue
        out.append({"t": round(t, 3), "rise_db": round(rise, 1)})
        last = t
    return out


# ----------------------------------------------------------------------------- the windows' numbers
WINDOW_BANDS = ("sub", "low", "mid", "high", "side")


def measure_sound(video, words, quiet):
    """The sound windows of the first audio track, numbered sound:1.. in time order (sound.json). Words are the
    transcript's (none when there is none), `quiet` the quiet stretches SOUND measures (audio.quiet_stretches). None
    when the track does not decode."""
    end = track_end(video)
    samples = mono_16k(video, end)
    if samples is None:
        return None
    tr = Track(samples)
    db = tr.blocks(LEVEL_BLOCK_S)
    dur = len(db) * LEVEL_BLOCK_S  # as UNDER THE VOICE counts the track
    sp = speech_level(db, words) if words else None
    if words and sp is None:  # words, but no 20 ms block inside one: measured as a track without words
        words = []
    ref = sp if sp is not None else median_level(db)  # a bed is set against the speech, or with no words the median
    bands = band_power(video, end)
    frames = pitch_frames(tr)
    spec, spec_why = spectrum_frames(video, end)
    hp = high_band(video, end)
    found = hits(tr, Track(hp)) if hp else None
    del hp
    wins = windows(words, dur, quiet)
    out = []
    for n, (kind, a, b) in enumerate(wins, 1):
        un = {}
        v = blocks_inside(db, a, b)
        bed = round(min(v), 1) if v else None
        cont = None
        if bed is None:
            un["bed_db"] = "the window holds no whole 20 ms block"
            un["continuous"] = un["bed_db"]
        else:
            state = "silent" if ref is None else bed_kind(bed, ref)  # no reference: the track is digital silence
            cont = {"silent": False, "continues": True}.get(state)
            if cont is None:
                un["continuous"] = (
                    f"its quietest 20 ms ({bed:.0f} dB) lies between near silence ({ref - BED_SILENT_DB:.0f} dB or "
                    f"lower) and a sound that stays up ({ref - BED_UP_DB:.0f} dB or more), "
                    + ("the speech level" if sp is not None else "the median level")
                    + f" less {BED_SILENT_DB} and {BED_UP_DB} dB"
                )
        level = round(tr.level(round(a * SR), round(b * SR)), 1) if b - a >= 0.001 else None
        bl = None
        if bands is None:
            un["bands"] = "the track did not decode in bands"
        else:
            bl = {k: round(bands.level(k, round(a * 1000), round(b * 1000)), 1) for k in WINDOW_BANDS}
        inside = [f for f in frames if f[0] >= a - 1e-6 and f[0] + PITCH_FRAME_S <= b + 1e-6]
        held = pitch_held(inside) if len(inside) >= HOLD_FRAMES else None
        if held is None:
            un["pitch_stability"] = (
                f"the window is shorter than the {(HOLD_FRAMES - 1) * PITCH_HOP_S + PITCH_FRAME_S:.1f} s a held "
                "pitch needs"
                if len(inside) < HOLD_FRAMES
                else f"no 40 ms frame in it reaches {SOUNDING_DB} dB"
            )
        hz = sorted(f[1] for f in inside if f[1])
        if not hz:
            un["pitch_hz"] = "no 40 ms frame in it holds a period"
        hr = harmonic_ratio(tr, spec, a, b) if spec else None
        if hr is None:
            un["harmonic_ratio"] = spec_why or f"no two 32 ms frames in a row in it reach {SOUNDING_DB} dB"
        last = n == len(wins)  # the last window also takes a hit past the end of the 20 ms blocks
        hs = None if found is None else [h for h in found if a - 1e-9 <= h["t"] and (h["t"] < b - 1e-9 or last)]
        if hs is None:
            un["transient"] = "the track above 3 kHz did not decode"
        rec = {
            "id": f"sound:{n}",
            "kind": kind,
            "from": round(a, 2),
            "to": round(b, 2),
            "level_db": level,
            "bed_db": bed,
            "continuous": cont,
            "bands": bl,
            "pitch_stability": None if held is None else round(held, 2),
            "pitch_hz": [round(hz[len(hz) // 2]), len(hz), round(hz[len(hz) // 4]), round(hz[3 * len(hz) // 4])]
            if hz
            else None,
            "harmonic_ratio": None if hr is None else round(hr, 2),
            "transient": hs,
            "unresolved": un,
        }
        if kind == "pause":
            q = next((q for q in quiet if abs(q["from"] - a) < 1e-6 or abs(min(dur, q["to"]) - b) < 1e-6), {})
            rec["in_word"] = q.get("in_word")
        out.append(rec)
    return out


# ----------------------------------------------------------------------------- record, summary
CONTINUOUS_WORDS = {True: "stays up", False: "falls to near silence", None: "in between"}


def _db_text(v):
    return "–" if v is None else f"{v:.0f}"


def bands_text(bl, mono):
    """A window's band levels, in dB; the side left out of a mono track (it is nothing there)."""
    if not bl:
        return "bands –"
    names = [k for k in WINDOW_BANDS if not (k == "side" and mono)]
    return " ".join(f"{k} {_db_text(bl.get(k))}" for k in names)


def window_text(w, mono=False):
    """The numbers of one window, worded as measurements."""
    lev = "level –" if w.get("level_db") is None else f"level {w['level_db']:.0f} dB"
    bed = "bed –" if w["bed_db"] is None else f"bed {w['bed_db']:.0f} dB, {CONTINUOUS_WORDS[w['continuous']]}"
    ps = "–" if w["pitch_stability"] is None else f"{w['pitch_stability']:.2f}"
    if w.get("pitch_hz"):
        p = w["pitch_hz"]
        mid = f", middle half {p[2]}-{p[3]} Hz" if len(p) > 3 else ""
        ps += f" (median period {p[0]} Hz{mid}, over {p[1]} frames)"
    hr = "–" if w["harmonic_ratio"] is None else f"{w['harmonic_ratio']:.2f}"
    hs = w["transient"]
    hit = "sharp hits –" if hs is None else "no sharp hits"
    if hs:
        times = ", ".join(f"{h['t']:.2f} s" for h in hs[:HIT_SHOWN]) + (" …" if len(hs) > HIT_SHOWN else "")
        hit = f"{len(hs)} sharp hit{'s' if len(hs) != 1 else ''} at {times}"
    word = f" (inside the transcriber's word “{w['in_word']}”)" if w.get("in_word") else ""
    return f"{lev}, {bed}; {bands_text(w.get('bands'), mono)}; pitch stability {ps}; harmonic ratio {hr}; {hit}{word}"


def load_sound(out):
    """The windows scan wrote to DIR/sound.json, or None when it wrote none."""
    path = os.path.join(out, SOUND)
    return read_json(path, "sound windows") if os.path.exists(path) else None


def record_sound(out, wins):
    """Write DIR/sound.json, the windows sound:N (replacing an earlier scan's); with no windows (no audio track, or
    a track that does not decode), remove it."""
    path = os.path.join(out, SOUND)
    if wins is None:
        if os.path.exists(path):
            os.remove(path)
        return
    write_json(path, wins, indent=1, ensure_ascii=False)


def sound_lines(wins, mono=False):
    """The scan summary's SOUND WINDOWS block."""
    has_words = any(w["kind"] in ("pause", "words") for w in wins or [])
    L = [
        "SOUND WINDOWS (measured; numbers, not what the sound is: what you infer from them, say is inferred; all "
        "of it in DIR/sound.json)",
        "  windows: each quiet stretch QUIET STRETCHES lists ("
        + ("`pause`; inside a transcriber's word when it says so" if has_words else "`quiet`: no words are known")
        + ")"
        + (
            f", each gap between the transcriber's words ({WORD_EDGE_S:g} s in from each, {WORD_GAP_MIN_S:g} s or "
            "more) that holds no quiet stretch (`sound`: no word, and the level is not quiet there)"
            if has_words
            else ""
        )
        + " and each stretch between them (`words` when a transcriber's word overlaps it, else `sound`), each "
        "measured whole",
        "  level: its power over the window; bed: its quietest 20 ms; stays up (within "
        f"{BED_UP_DB} dB of the {'speech level' if has_words else 'median 20 ms level'}) or falls to near silence "
        f"({BED_SILENT_DB} dB or more under it)"
        + (", the rule of UNDER THE VOICE" if has_words else "")
        + "; in between = neither",
        "  bands: each band's level over the window, dB ("
        + ", ".join(f"{k} {v}" for k, v in BAND_RANGES.items())
        + ("" if mono else "; side = (left - right) / 2, what is not the same in both channels")
        + "): a band 20 dB under another holds a hundredth of its power",
        f"  pitch stability: the share of the window's 40 ms frames (every 20 ms) at {SOUNDING_DB} dB or louder "
        f"that lie in {HOLD_FRAMES} frames in a row (0.1 s) with one period, within {HOLD_SEMITONES} semitone "
        f"({PITCH_MIN_HZ}-{PITCH_MAX_HZ} Hz, normalized autocorrelation {PERIODIC_MIN} or more); with the median "
        "period of the frames that hold one, in Hz, the middle half of them (from the quarter lowest to the quarter "
        "highest: a middle half wider than an octave mixes sounds or octaves), and how many do",
        "  harmonic ratio: 1 minus how much the 32 ms spectrum changes from one frame to the next, over how much "
        "noise changes: 0 for noise of any color, 1 for a spectrum that holds still",
        f"  sharp hits: moments where the sound above {HIT_HIGHPASS_HZ // 1000} kHz rises {HIT_RISE_DB} dB or "
        f"more within 30 ms, to {HIT_FLOOR_DB} dB or louder and a tenth or more of the whole sound's power "
        "(broadband), at the first sample of the rise; – = not measured (too short or too quiet; sound.json "
        "says which)",
    ]
    if wins is None:
        L.append("  not measured: the audio track did not decode")
        return L
    for w in wins:
        L.append(f"  {w['id']:<9} {w['kind']:<7} {w['from']:.2f}–{w['to']:.2f} s  {window_text(w, mono)}")
    return L


# ----------------------------------------------------------------------------- the SOUND block
EVENT_WORDS = {"peak": "loudness peak", "cliff_rise": "rise", "cliff_drop": "drop"}


def event_text(e):
    """One loudness event as the summary lists it: its time, what it is, the level it reaches and, for a rise or a
    drop, each band's change."""
    t = e["t"] if e.get("onset_t") is None else e["onset_t"]
    what = EVENT_WORDS[e["type"]]
    to = "" if e["type"] == "peak" else " to"
    bands = e.get("bands")
    by = (" (" + ", ".join(f"{b} {v[0]:+.0f}" for b, v in bands.items()) + ")") if bands else ""
    return f"{t:.2f} s {what}{to} {e['db']:.0f} dB{by}"


def loudness_line(au):
    lo = au.get("loudness") or {}
    parts = []
    for key, what, unit in (
        ("integrated_lufs", "integrated", "LUFS"),
        ("range_lu", "loudness range", "LU"),
        ("true_peak_dbtp", "true peak", "dBTP"),
        ("sample_peak_dbfs", "sample peak", "dBFS"),
    ):
        if lo.get(key) is not None:
            parts.append(f"{what} {lo[key]:+.1f} {unit}" if "peak" in key else f"{what} {lo[key]:.1f} {unit}")
    lt = lo.get("loudest_10ms")
    if "loudest_10ms" not in lo and "integrated_lufs" in lo and au.get("end", {}).get("state") == "digital_silence":
        parts.append("the mono mix holds digital silence only")
    if lt:
        top = max(lt[2], key=lt[2].get)
        per = lt[3] if len(lt) > 3 else None
        held = (
            f"; a 40 ms frame over it repeats every {1000 / per[0]:.2f} ms, {per[0]} Hz (autocorrelation {per[1]:.2f})"
            if per
            else "; no 40 ms frame over it holds a period"
        )
        parts.append(
            f"loudest 10 ms {lt[1]:.0f} dB at {lt[0]:.2f} s (most of it in the {top} band, {lt[2][top]:.0f} dB{held})"
        )
    return "  loudness (ebur128 on the track): " + ("; ".join(parts) if parts else "not measured")


def high_mark(x, q):
    """A quiet stretch's band above 4 kHz, when it stands CLIFF_DB or more over that band's own floor."""
    if x.get("high_db") is None or q.get("high_floor_db") is None:
        return ""
    over = x["high_db"] - q["high_floor_db"]
    return f" (high +{over:.0f} dB)" if over >= CLIFF_DB else ""


def quiet_lines(au, heard):
    q = au.get("quiet") or {}
    st = q.get("stretches") or []
    high_floor = f", {q['high_floor_db']:.0f} dB" if q.get("high_floor_db") is not None else ""
    head = (
        f"  QUIET STRETCHES ({QUIET_MIN_S:g} s or more where the level above 60 Hz stays nearer the track's floor, the "
        f"{FLOOR_PCT}th percentile of its 10 ms levels without digital silence, than its "
        + ("speech level, the median inside the transcriber's words" if q.get("speech_from") == "words" else "median")
        + "; edges to 10 ms; level = the whole track's power over each; (in a word) = a transcriber's word spans it; "
        f"(high +N dB) = the band above 4 kHz over it stands N dB, {CLIFF_DB} or more, over that band's own floor "
        f"(its {FLOOR_PCT}th percentile{high_floor}): a sound there that the level above 60 Hz does not show, as a "
        "voice's hiss or breath makes; SOUND WINDOWS measures each as a `pause`, or `quiet` with no words; the nearer "
        "the floor and the speech level lie, the less a stretch says the voice is absent: a dip in a bed or between "
        "notes is as quiet)"
    )
    if "threshold_db" in q:
        L = [
            head + f": floor {q['floor_db']:.0f} dB, speech {q['speech_db']:.0f} dB "
            f"({round(q['speech_db']) - round(q['floor_db'])} dB apart), below {q['threshold_db']:.0f} dB"
        ]
    else:
        L = [head + f": {q.get('why', 'not measured')}"]
    if not st:
        L.append("    none")
        return L
    longest = max(st, key=lambda x: x["to"] - x["from"])
    L.append(
        f"    {len(st)}, {sum(x['to'] - x['from'] for x in st):.2f} s in all, the longest {longest['from']:.2f}–"
        f"{longest['to']:.2f} s ({longest['to'] - longest['from']:.2f} s): "
        + ", ".join(
            f"{x['from']:.2f}–{x['to']:.2f} s {x['level_db']:.0f} dB"
            + (" (in a word)" if heard and x["in_word"] else "")
            + high_mark(x, q)
            for x in st
        )
    )
    return L


def under_voice_line(au, wins=None, words=()):
    """The summary's UNDER THE VOICE line (au: index.json's `audio`; wins: the SOUND WINDOWS; words: index.json's
    `_words`, with their own times and how each edge was settled)."""
    uv = au.get("under_voice") or {}
    if uv.get("pauses") is None or "speech_db" not in uv:
        return []
    n = len(uv["pauses"])
    q = au.get("quiet") or {}
    used = under_voice_stretches(q)
    gaps = {(x["from"], x["to"]) for x in q.get("gaps") or []}
    stretches = [x for x in used if not x.get("gap")]
    between = all(not x.get("in_word") for x in used)
    span = q.get("speech_span")
    inside = span and all(x["from"] >= span[0] - 1e-9 and x["to"] <= span[1] + 1e-9 for x in used)
    which = (
        f"measured where the voice is absent: the {n} quiet stretches, and gaps between the transcriber's words "
        "that hold none, marked (gap)"
        + (", between the transcriber's words" if between else " (fewer than 3 lie between words: each one)")
        + (
            ", from the first word's start to the last word's end, not a lead-in or a tail"
            if inside
            else " (fewer than 3 lie from the first word's start to the last word's end: the lead-in and tail too)"
            if span
            else ""
        )
    )
    head = {
        "no_continuous_bed": f"NO CONTINUOUS BED: in {uv['silent']} of {n} the level falls to near silence and none "
        "stays up",
        "something_continues": "SOMETHING CONTINUES under the voice (a bed: the recording's own noise, room sound, "
        "hiss, ambience or music; the tool does not tell which, and the stretches' bands, pitch stability, harmonic "
        f"ratio and PULSE are the evidence): in {uv['continues']} of {n} the level stays up",
        "unclear": f"UNCLEAR: {uv['continues']} of {n} stay up, {uv['silent']} fall to near silence",
        "too_few_pauses": f"NOT MEASURABLE: only {n} quiet stretch(es) or gaps while the voice speaks",
    }[uv["verdict"]] + apart_text(uv["pauses"])
    bq = au.get("bands_in_quiet")
    together = ""
    if bq:
        mono = au.get("mono")
        together = (
            f" In the quiet stretches together: {bq['full']:.0f} dB ({uv['speech_db'] - bq['full']:.0f} dB under the "
            f"speech); " + bands_text(bq, mono) + (" (mono: both channels the same)" if mono else "") + "."
        )
    return [
        f"  UNDER THE VOICE ({which}; quote this): {head}. Speech median {uv['speech_db']:.0f} dB; quietest 20 ms in "
        f"each (near silence = {BED_SILENT_DB} dB or more under the speech; stays up = within {BED_UP_DB} dB of it): "
        + (
            ", ".join(
                f"{a:.2f}-{b:.2f} s {f:.0f} dB" + (" (gap)" if (a, b) in gaps else "") for a, b, f, _ in uv["pauses"]
            )
            or "none"
        )
        + "."
        + together
        + held_text(wins, stretches)
        + reach_text(uv, q, wins, words)
        + gaps_up_text(uv, q, wins)
    ]


APART_MIN = 2  # pauses of each kind: with 1, the s of a last word staying up after pauses that fall reads as a change
APART_WORDS = {"silent": "fall", "continues": "stay up"}


def pauses_apart(pauses):
    """[(kind, n, first start, last end), (kind, n, first start, last end)] in time order when every pause of one kind
    ("silent": it falls to near silence; "continues": it stays up) lies before every pause of the other and each kind
    has APART_MIN or more; else None. Pauses that lie in between are left out. pauses: UNDER THE VOICE's
    [(from, to, quietest 20 ms, kind)]."""
    runs = []
    for a, b, _, kind in sorted(p for p in pauses if p[3] in APART_WORDS):
        if runs and runs[-1][0] == kind:
            runs[-1][1] += 1
            runs[-1][3] = b
        else:
            runs.append([kind, 1, a, b])
    if len(runs) != 2 or min(r[1] for r in runs) < APART_MIN:
        return None
    return [tuple(r) for r in runs]


def apart_text(pauses):
    """The clause that says where the two kinds of pause lie when they lie apart in time (pauses_apart), in the order
    they lie: "; apart in time: the 5 that fall lie from 3.64 to 11.02 s, the 2 that stay up from 13.62 to 18.95 s";
    else ""."""
    runs = pauses_apart(pauses)
    if not runs:
        return ""
    (k1, n1, a1, b1), (k2, n2, a2, b2) = runs
    return (
        f"; apart in time: the {n1} that {APART_WORDS[k1]} lie from {a1:.2f} to {b1:.2f} s, the {n2} that "
        f"{APART_WORDS[k2]} from {a2:.2f} to {b2:.2f} s"
    )


def reach_text(uv, q, wins, words=()):
    """What time the verdict covers: from its first pause to its last, against where the speech runs, and the SOUND
    WINDOWS `words` window (no pause or gap lies in it) whose words run longest, from the first one's start to the last
    one's end inside it (the longer window on a tie), with where they lie, an edge the sound did not settle on the voice
    marked '~' as the summary marks it (voice.word_mark), and its own bed in dB (no new measurement: the verdict says
    nothing of the time between its pauses; inside connected speech a window's quietest 20 ms is often the voice
    itself, so whether it stays up is not said). A window runs from one pause or gap to the next, so it can hold time
    with no word: the time from a quiet stretch to the next word, where that holds no gap of its own (audio.open_gaps
    keeps no gap that overlaps a quiet stretch). words: index.json's `_words`, with their own times and `by`."""
    from .voice import word_mark  # voice imports this module

    out = []
    if uv["pauses"]:
        a, b = min(p[0] for p in uv["pauses"]), max(p[1] for p in uv["pauses"])
        out.append(f"its pauses lie from {a:.2f} to {b:.2f} s")
    if q.get("speech_span"):
        out.append(f"the speech runs from {q['speech_span'][0]:.2f} to {q['speech_span'][1]:.2f} s")

    def run(w):
        """Where the window's words lie in it: (start, end, start text, end text), from the first word's start to the
        last one's end, or the window's edge where a word runs past it, each marked as that word's edge is; None where
        no word lies in it."""
        held = [x for x in words if x["start"] < w["to"] and x["end"] > w["from"]]
        if not held:
            return None
        x0, x1 = min(held, key=lambda x: x["start"]), max(held, key=lambda x: x["end"])
        a, b = max(w["from"], x0["start"]), min(w["to"], x1["end"])
        return a, b, f"{word_mark(x0, 'start')}{a:.2f}", f"{word_mark(x1, 'end')}{b:.2f}"

    said = [(w, run(w)) for w in wins or [] if w["kind"] == "words"]
    if said:
        w, r = max(said, key=lambda x: ((x[1][1] - x[1][0]) if x[1] else 0.0, x[0]["to"] - x[0]["from"]))
        bed = "bed –" if w["bed_db"] is None else f"bed {w['bed_db']:.0f} dB"
        span = f"{w['from']:.2f}-{w['to']:.2f} s" + (f", its words from {r[2]} to {r[3]} s" if r else "")
        out.append(f"the words window whose words run longest (no pause or gap in it): {w['id']} {span}, {bed}")
    if not out:
        return ""
    text = "; ".join(out)
    return " " + text[0].upper() + text[1:] + "."


def gaps_up_text(uv, q, wins):
    """The gaps between the transcriber's words that the verdict counts among the pauses that stay up, each with its
    own window's pitch stability, harmonic ratio and period range, apart from the quiet stretches' (a breath or words
    the recognizer missed can hold a gap up, so their numbers are not pooled with the stretches')."""
    gaps = {x["from"] for x in q.get("gaps") or []}
    up = [(a, b) for a, b, _, k in uv["pauses"] if k == "continues" and a in gaps]
    if not up:
        return ""
    by_from = {w["from"]: w for w in wins or [] if w["kind"] == "sound"}
    parts = []
    for a, b in up:
        w = by_from.get(a)
        if w is None:
            parts.append(f"{a:.2f}-{b:.2f} s (no window: the track did not decode as SOUND WINDOWS measures it)")
            continue
        ps = "–" if w["pitch_stability"] is None else f"{w['pitch_stability']:.2f}"
        hr = "–" if w["harmonic_ratio"] is None else f"{w['harmonic_ratio']:.2f}"
        p = w.get("pitch_hz")
        per = f"period {p[2]}-{p[3]} Hz (middle half)" if p and len(p) > 3 else "no period"
        parts.append(f"{w['id']} {w['from']:.2f}-{w['to']:.2f} s pitch stability {ps}, harmonic ratio {hr}, {per}")
    return (
        " Gaps among the pauses that stay up, apart (a breath or words the recognizer missed can hold a gap up): "
        + "; ".join(parts)
        + "."
    )


def held_text(wins, used):
    """What the pause windows over these quiet stretches hold, from SOUND WINDOWS: the range of their pitch stability
    and harmonic ratio, the evidence that tells a tonal bed (music) from noise (the gaps' windows, which can hold a
    breath or missed words, are left out: SOUND WINDOWS gives each)."""
    spans = {(x["from"], x["to"]) for x in used}
    ws = [w for w in wins or [] if (w["from"], w["to"]) in spans]
    out = []
    for key, what in (("pitch_stability", "pitch stability"), ("harmonic_ratio", "harmonic ratio")):
        v = sorted(w[key] for w in ws if w.get(key) is not None)
        if v:
            out.append(
                f"{what} {v[0]:.2f}" + (f" to {v[-1]:.2f}" if v[-1] != v[0] else "") + f" (median {v[len(v) // 2]:.2f})"
            )
    if not out:
        return ""
    return f" The quiet stretches' windows in SOUND WINDOWS ({len(ws)}): " + "; ".join(out) + "."


def band_peak_line(au, heard):
    bp = au.get("band_peaks")
    if not bp:
        return []
    mark = " (* = no word under it)" if heard else ""
    return [
        f"  BAND PEAKS (each band's {BAND_PEAKS} loudest moments, {BAND_PEAK_GAP_S:g} s apart; sub over 40 ms, low "
        f"over 20 ms, the rest 10 ms){mark}: "
        + "; ".join(
            f"{b} " + ", ".join(f"{t:.2f} s {d:.0f} dB" + ("*" if heard and not sp else "") for t, d, sp in v)
            for b, v in bp.items()
        )
    ]


def pulse_line(au):
    p = au.get("pulse")
    if p is None:
        return []
    lo, hi = p.get("periods_s") or (PULSE_MIN_S, PULSE_MAX_S)
    head = (
        f"  PULSE (how much the onsets, each 10 ms rise of a band, repeat at one period from {lo:g} to {hi:g} s: the "
        f"least autocorrelation at the period and its {PULSE_MULTIPLES - 1} next multiples; chance = the best any "
        f"period scores on the same onsets cut into {PULSE_SHUFFLE_BLOCK_S:g} s blocks and shuffled)"
    )
    if "why" in p:
        return [f"{head}: not measured: {p['why']}"]
    at = ", ".join(f"{v:.2f}" for v in p["autocorrelation"])
    verdict = (
        "it repeats more than chance (a beat, or a voice's own rhythm)"
        if p["score"] > p["chance"]
        else "no period repeats more than chance"
    )
    return [
        f"{head}: strongest every {p['period_s']:.2f} s ({60 / p['period_s']:.0f} a minute) in the {p['band']} band, "
        f"{p['score']:.2f} ({at} at 1, 2 and 3 times it); chance {p['chance']:.2f} ({p['shuffles']} shuffles, over "
        f"{p['measured_s']:.1f} s): {verdict}"
    ]


def end_line(au):
    e = au.get("end")
    if not e:
        return []
    levels = " ".join(f"{v:.0f}" for v in e["last_100ms_db"])
    state = {
        "digital_silence": f"in digital silence: no sample above the 16-bit floor from {e.get('from_s', 0):.3f} s",
        "quiet": f"in a quiet stretch, from {e.get('from_s', 0):.2f} s",
        "sound": "with sound: its last 20 ms are above the quiet stretches' threshold",
        "low": f"with its last 20 ms under the quiet stretches' threshold but no quiet stretch of {QUIET_MIN_S:g} s",
        "channels_cancel": "with its two channels cancelling in the mono mix (one is the other inverted): the side "
        "holds the sound",
    }[e["state"]]
    rise = e.get("last_rise")
    last = f"; the last rise {rise['t']:.2f} s ({rise['delta_db']:+.0f} dB, to {rise['db']:.0f} dB)" if rise else ""
    return [
        f"  END: the track ends at {e['end_s']:.3f} s {state}; its last 20 ms {e['last_20ms_db']:.0f} dB{last}; the "
        f"last {END_LEVELS} tenths of a second, dB: {levels}"
    ]


def channels_line(au):
    if "mono" not in au:
        return "  channels: not measured"
    if au["mono"]:
        return "  channels: one, or two the same (the side, (left - right) / 2, is nothing)"
    return (
        "  channels: two; the side, (left - right) / 2, what is not the same in both, is "
        f"{au['side_under_mix_db']:.0f} dB under the mono mix over the track (each window's bands give it there)"
    )


def sound_block(au, heard, wins, words=()):
    """The scan summary's SOUND block (au: index.json's `audio`; heard: whether the words are known; words: index.json's
    `_words`) and its SOUND WINDOWS block."""
    L = [
        "SOUND (the mixed track, measured: numbers, not what a sound is; what you infer from them about a voice, a "
        "bed, music, room sound or an effect, say is inferred, with the numbers it rests on)",
        loudness_line(au),
        channels_line(au),
        "  silences < -40 dB, >= 0.3 s: " + (", ".join(f"{a:.1f}–{b:.1f} s" for a, b in au["silences"]) or "none"),
    ]
    ev = [event_text(e) for e in au["events"] if not e["during_speech"]]
    ns = sum(1 for e in au["events"] if e["during_speech"])
    how = (
        f"(rise or drop: a band's level climbs or falls {CLIFF_DB} dB or more between the {ATTACK_WITHIN * 10} ms "
        f"before and the {ATTACK_WITHIN * 10} ms from a 10 ms step (an attack) or the {RISE_WITHIN * 10} ms before and "
        f"from it (a swell), measured from the band's own floor (its median level in the quiet stretches), the band "
        f"at its loud end holding a tenth of the power or more ({SHARE_DB} dB of it); timed at the step where it "
        "changes most; bands as given, full = the whole "
        "track; loudness peak: a loud 100 ms run 6 dB over both sides)"
    )
    if heard:
        L.append(
            f"  loudness events with no word under them {how}: "
            + (", ".join(ev) or "none")
            + f"  (+{ns} during speech, in index.json)"
        )
    else:
        L.append(
            f"  loudness events (speech not transcribed: none is set against words) {how}: " + (", ".join(ev) or "none")
        )
    L.append(
        "  momentary loudness peaks: " + (", ".join(f"{t:.1f} s" for t in au["loudness_peaks_momentary"]) or "none")
    )
    fx = au.get("facts") or {}
    if fx:
        L.append("  LOUDNESS FACTS (quote these, not memory; 100 ms RMS of the mixed track):")
        L.append(
            f"    level ranges from {fx['min'][1]:.0f} dB at {fx['min'][0]:.1f} s to {fx['max'][1]:.0f} dB "
            f"at {fx['max'][0]:.1f} s"
        )
        L.append(
            "    quietest 0.3 s stretches: "
            + "; ".join(
                f"{a:.1f}–{b:.1f} s {v:.0f} dB" + ((" (a word overlaps it)" if sp else " (no word)") if heard else "")
                for a, b, v, sp in fx["quietest"]
            )
        )
        L.append(
            "    deepest drops: "
            + (
                "; ".join(
                    f"{t:.2f} s to {d:.0f} dB ({dd:+.0f} dB"
                    + ((", under a word" if sp else ", no word") if heard else "")
                    + ")"
                    for t, d, dd, sp in fx["deepest_drops"]
                )
                or "none"
            )
        )
        L.append(
            (
                "    sound with no word under it (>= 0.3 s above -40 dB): "
                if heard
                else "    sound (>= 0.3 s above -40 dB; speech not transcribed, so words are not known): "
            )
            + ("; ".join(f"{a:.1f}–{b:.1f} s {v:.0f} dB" for a, b, v in fx["sound_without_words"]) or "none")
        )
    L += band_peak_line(au, heard)
    L += quiet_lines(au, heard)
    L += under_voice_line(au, wins, words)
    L += pulse_line(au)
    L += end_line(au)
    L.append("  RMS dB per 0.5 s from 0.0: " + " ".join(str(x) for x in au["rms_db_per_0_5s"]))
    L.append("")
    L += sound_lines(wins, au.get("mono", False))
    return L
