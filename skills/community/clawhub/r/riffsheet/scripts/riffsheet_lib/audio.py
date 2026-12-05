"""Audio levels, silences, sound events on 10 ms levels in bands, quiet stretches, a pulse, how the track ends,
and what lies under the voice."""

import array
import json
import math
import operator
import os
import random
import re
import statistics
import struct
import sys
from itertools import accumulate

from .media import run

# ----------------------------------------------------------------------------- audio
# Levels are the RMS of the mixed track in 100 ms blocks, in dBFS (0 = full scale).
SILENT_DB = -40  # below this a block is silence (speech and music sit well above it)
LOW_DB = -25  # up to this a block is low; also the floor a peak must rise from
NORMAL_DB = -15  # up to this a block is normal speech or music level; above it, high
SILENCE_MIN_S = 0.3  # a silence lasts at least this long (shorter dips are gaps between words)
CLIFF_DB = 15  # a level change this large (a 30-fold change of power) is a rise or drop: a sound starts or stops
PEAK_HOLD_DB = 3  # a peak runs while the level stays within this of its top
PEAK_MIN_S = 0.1  # ... for at least one more block
PEAK_RISE_DB = 6  # ... and stands this far above the quieter of its two sides
PEAK_SIDE_S = 0.3  # the sides are this long either side of it
MOMENTARY_OVER_DB = 3  # a momentary-loudness peak is this far above the clip's mean loudness
MOMENTARY_GAP_S = 0.8  # ... and at least this far from the one before
SPEECH_SLACK_S = 0.05  # a moment this close to a word counts as during speech
# A peak's time on the 100 ms curve is only good to a block or more (its time is the middle of its loud run), so
# its onset is refined on 10 ms levels of the decoded track (refine_onsets); rises and drops are found on 10 ms
# levels in the first place (band_events)
ONSET_BLOCK_S = 0.01
ONSET_SAME_S = 0.03  # two onsets this close are one moment (a peak and the rise into it, or two bands rising)
# Before steps are measured, each band's 10 ms levels are floored at that band's own floor (onset_floor: what the band
# holds where the track is quiet): a step within the band's own noise (a 10 ms fade of noise and back), or out of
# digital silence into the codec's faint smear before an attack, is not the attack. The floor is the track's own, so
# the same mix played quieter or louder has the same rises
ONSET_RANGE_DB = 60  # the codec's smear before an attack lies about this far under it: a band's floor is never put
# lower than this under the track's loudest 10 ms (a band that is digital silence a tenth of the time has no floor
# of its own)
NEAREST_S = 1.0  # a picture change with no sound event on it names the nearest one this close


def track_end(video):
    """The filter that ends the first audio stream where its container says it ends (its duration times
    its sample rate, from ffprobe), or None when the container does not say. ffmpeg 9 stops decoding
    there; ffmpeg 7 and 8 also decode the encoder's padding in the last packet (in an MP4, up to one AAC
    frame past the end), so the levels went on past the stream's end, and a sound that runs to the end
    dropped into the padding there. Every level below is measured on the stream ended by it."""
    r = run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate,duration"]
        + ["-of", "json", video]
    )
    try:
        s = json.loads(r.stdout)["streams"][0]
        n = round(float(s["duration"]) * int(s["sample_rate"]))
    except (ValueError, LookupError, TypeError):
        return None
    return f"atrim=end_sample={n}" if n > 0 else None


def rms_series(video, end):
    """The RMS level of each 100 ms block of the first audio stream, ended by `end` (track_end):
    (times, dB)."""
    r = run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-i",
            video,
            "-map",
            "0:a:0",
            "-af",
            (end + "," if end else "") + "aresample=44100,asetnsamples=4410,astats=metadata=1:reset=1,"
            "ametadata=print:key=lavfi.astats.Overall.RMS_level",
            "-f",
            "null",
            "-",
        ]
    )
    # the exit status is not checked here or for ebur128 below: both print levels as they go, so audio
    # that fails part-way keeps the levels up to the failure, and audio that gives none is measured as
    # no levels rather than stopping the scan
    times, db = [], []
    t = None
    for line in r.stderr.decode("utf-8", "ignore").splitlines():
        m = re.search(r"pts_time:([0-9.]+)", line)
        if m:
            t = float(m.group(1))
        m = re.search(r"RMS_level=(-?[0-9.]+|-inf)", line)
        if m and t is not None:
            times.append(round(t, 2))
            db.append(-120.0 if m.group(1) == "-inf" else float(m.group(1)))
    return times, db


def speech_test(words):
    """A function telling whether time t falls inside a word (with a little slack)."""
    spans = [(w["start"], w["end"]) for w in words]

    def speech(t):
        return any(s - SPEECH_SLACK_S <= t <= e + SPEECH_SLACK_S for s, e in spans)

    return speech


def silences(times, db):
    """Stretches of at least 0.3 s below -40 dB: [start, end]."""
    out, run_start = [], None
    for t, d in zip(times + [times[-1] + 0.1 if times else 0], db + [0.0]):
        if d < SILENT_DB and run_start is None:
            run_start = t
        elif d >= SILENT_DB and run_start is not None:
            if t - run_start >= SILENCE_MIN_S:
                out.append([run_start, round(t, 2)])
            run_start = None
    return out


def peaks(times, db, speech):
    """Short loud stretches above -25 dB that stand 6 dB or more above both sides."""
    events = []
    i = 0
    while i < len(db):
        if db[i] < LOW_DB:
            i += 1
            continue
        pv, j = db[i], i
        while j + 1 < len(db) and db[j + 1] >= pv - PEAK_HOLD_DB:
            pv = max(pv, db[j + 1])
            j += 1
        if times[j] - times[i] >= PEAK_MIN_S:

            def side(ks):
                return min([db[k] for k in ks] + [float(LOW_DB)])

            left = side([k for k in range(i) if times[i] - times[k] <= PEAK_SIDE_S])
            right = side([k for k in range(j + 1, len(db)) if times[k] - times[j] <= PEAK_SIDE_S])
            if pv - max(left, right) >= PEAK_RISE_DB:
                tc = round((times[i] + times[j]) / 2, 2)
                events.append(
                    {
                        "t": tc,
                        "type": "peak",
                        "db": round(pv, 1),
                        "delta_db": round(pv - max(left, right), 1),
                        "during_speech": speech(tc),
                        "_win": (times[i], times[j] + 0.1),
                    }
                )
        i = j + 1
    return events


def level_word(d):
    return "silent" if d <= SILENT_DB else "low" if d <= LOW_DB else "normal" if d <= NORMAL_DB else "high"


def energy_segments(times, db):
    """Runs of blocks at one level word, with their mean level."""
    energy = []
    for t, d in zip(times, db):
        if energy and energy[-1]["level"] == level_word(d):
            energy[-1]["end"] = t + 0.1
            energy[-1]["_v"].append(d)
        else:
            energy.append({"start": t, "end": t + 0.1, "level": level_word(d), "_v": [d]})
    for e in energy:
        vals = e.pop("_v")
        e["rms_db"] = round(sum(vals) / len(vals), 1)
        e["end"] = round(e["end"], 2)
    return energy


def momentary_loudness(video, end):
    """EBU R128 momentary loudness of the first audio stream ended by `end` (track_end), reported every
    100 ms: ([(t, LUFS)], the lines after it, its summary with the sample and true peaks)."""
    r = run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-i", video, "-map", "0:a:0"]
        + ["-af", (end + "," if end else "") + "ebur128=peak=sample+true", "-f", "null", "-"]
    )
    mom, rest = [], []
    for line in r.stderr.decode("utf-8", "ignore").splitlines():
        m = re.search(r"t:\s*([0-9.]+)\s+.*M:\s*(-?[0-9.]+)", line)
        if m:
            mom.append((float(m.group(1)), float(m.group(2))))
            rest = []
        else:
            rest.append(line)
    return mom, rest


def momentary_peaks(mom):
    """Local maxima of momentary loudness 3 LU above the clip's mean, at least 0.8 s apart."""
    out = []
    vals = [x[1] for x in mom if x[1] > -70]
    if vals:
        mean = sum(vals) / len(vals)
        for k in range(1, len(mom) - 1):
            t, m_ = mom[k]
            if (
                m_ > mean + MOMENTARY_OVER_DB
                and m_ >= mom[k - 1][1]
                and m_ >= mom[k + 1][1]
                and (not out or t - out[-1] > MOMENTARY_GAP_S)
            ):
                out.append(round(t, 2))
    return out


def half_second_levels(times, db):
    """Mean power in dB for every half second (the summary's level line)."""
    if not times:
        return []
    nb = int(times[-1] / 0.5) + 1
    acc = [[] for _ in range(nb)]
    for t, d in zip(times, db):
        acc[min(nb - 1, int(t / 0.5))].append(10 ** (d / 10))
    return [round(10 * math.log10(sum(a) / len(a))) if a and sum(a) > 0 else -120 for a in acc]


def channels(video):
    """How many channels the first audio stream has (1 when ffprobe does not say)."""
    r = run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "json", video]
    )
    try:
        return max(1, int(json.loads(r.stdout)["streams"][0]["channels"]))
    except (ValueError, LookupError, TypeError):
        return 1


def mono_mix(video):
    """The filter that mixes the first audio stream's channels to one, each weighed alike (for two channels the
    mix ffmpeg's `-ac 1` makes: a channel's level when both are the same)."""
    n = channels(video)
    return "anull" if n == 1 else "pan=mono|c0=" + "+".join(f"{1 / n:.6g}*c{k}" for k in range(n))


def mono_16k(video, end):
    """The first audio stream ended by `end` (track_end) as 16 kHz mono samples (mono_mix), or None when it does
    not decode."""
    r = run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-map", "0:a:0"]
        + ["-af", (end + "," if end else "") + mono_mix(video) + ",aresample=16000"]
        + ["-f", "s16le", "-"]
    )
    raw = r.stdout
    if r.returncode != 0 or len(raw) < 640:
        return None
    return struct.unpack("<%dh" % (len(raw) // 2), raw[: len(raw) // 2 * 2])


def block_levels(s, W):
    """The RMS level in dBFS of each block of W samples."""
    db = []
    for i in range(0, len(s) - W + 1, W):
        e = sum(x * x for x in s[i : i + W]) / W
        db.append(10 * math.log10(e / 32768**2) if e > 0 else -120.0)
    return db


def refine_onsets(events, samples, quiet=()):
    """Each peak's `onset_t`, on 10 ms levels floored at their onset_floor (`quiet`: the quiet stretches): the first
    10 ms of the unbroken stretch that stays within 6 dB of its loudest 10 ms (where it got loud), going back at most
    to the 100 ms block before its run. None when the track does not decode."""
    lv = block_levels(samples, round(16000 * ONSET_BLOCK_S)) if samples else []
    lv = floored(lv, onset_floor(lv, max(lv, default=-120.0), quiet))
    for e in events:
        a, b = e.pop("_win")
        ka = max(1, int(round(a / ONSET_BLOCK_S)))
        kb = min(len(lv), int(round(b / ONSET_BLOCK_S)) + 1)  # through the block that starts at b
        if kb <= ka:
            e["onset_t"] = None
            continue
        top = max(range(ka, kb), key=lambda k: lv[k])
        k = top
        while k > max(0, ka - 10) and lv[k - 1] >= lv[top] - PEAK_RISE_DB:
            k -= 1
        e["onset_t"] = round(k * ONSET_BLOCK_S, 2)


def onset_floor(levels, top, quiet=()):
    """The floor a band's 10 ms levels (one per 10 ms from the start) are measured from: their median inside the quiet
    stretches `quiet` (what the band holds where the track is quiet: its own noise, whose 10 ms fades below that
    median and back are no sound), but no lower than ONSET_RANGE_DB under `top`, the track's loudest 10 ms; with no
    quiet stretch (a track whose level stays under the threshold for no 0.1 s), that bound alone."""
    inside = [levels[k] for q in quiet for k in range(round(q["from"] * 100), min(len(levels), round(q["to"] * 100)))]
    return max(statistics.median(inside), top - ONSET_RANGE_DB) if inside else top - ONSET_RANGE_DB


def floored(levels, floor):
    """The levels, none below `floor`."""
    return [max(floor, x) for x in levels]


# ----------------------------------------------------------------------------- bands
# The track in bands, so that a sound the whole track's level hides is found where its energy is: a low boom under
# music, a tone over a voice. Each band is ffmpeg's two-pole filter applied twice (24 dB per octave).
SR = 16000
STEP = SR // 1000  # each channel's power is kept summed per 1 ms (16 samples): a level over any whole ms is exact
FULL_POWER = 32768.0**2  # the power of a full-scale 16-bit sample
BANDS = ("full", "side", "sub", "low", "mid", "high")  # the channels decoded, in this order
BAND_FILTERS = {
    "sub": "lowpass=f=60,lowpass=f=60",  # under any speaking voice's fundamental (85 Hz and up): rumble, hum,
    # a kick's or a boom's body, a microphone's plosive pop
    "low": "highpass=f=60,highpass=f=60,lowpass=f=250,lowpass=f=250",  # voices' fundamentals, bass notes, a boom
    "mid": "highpass=f=250,highpass=f=250,lowpass=f=4000,lowpass=f=4000",  # the voice's formants, most notes
    "high": "highpass=f=4000,highpass=f=4000",  # sibilants, breath, cymbals, clicks, hiss
}
BAND_RANGES = {"sub": "below 60 Hz", "low": "60-250 Hz", "mid": "250-4000 Hz", "high": "above 4000 Hz"}
# a band's level at a 10 ms step is its power over the window that ends with that step (so a rise is timed at the
# step it starts in); the window holds at least one period of the band's lowest frequency: 40 ms for the sub band
# (about 25 Hz: a 10 ms block of it holds less than one cycle, and its level would swing with the wave's phase),
# 20 ms for the low band (50 Hz), 10 ms for the rest. The side, (left - right) / 2, is what is not the same in both
# channels: nothing for a voice mixed or recorded to the center, or a mono track
BAND_WINDOW_MS = {"full": 10, "side": 10, "sub": 40, "low": 20, "mid": 10, "high": 10}
EVENT_BANDS = ("full", "sub", "low", "mid", "high")
ABOVE_SUB = ("low", "mid", "high")  # the track above 60 Hz: what a quiet stretch is measured on


class Bands:
    """The first audio stream in BANDS, each channel's power summed per 1 ms."""

    def __init__(self, cum):
        self.cum = cum  # band -> [0, power of ms 0, ... of ms 0 and 1, ...]
        self.ms = min(len(c) for c in cum.values()) - 1

    def power(self, names, a, b):
        """The mean power per sample of these bands together over ms a..b (kept inside the track)."""
        a, b = max(0, a), min(self.ms, b)
        if b <= a:
            return 0.0
        return sum(self.cum[n][b] - self.cum[n][a] for n in names) / ((b - a) * STEP)

    def level(self, name, a, b):
        """A band's (or a tuple of bands') level in dBFS over ms a..b."""
        return db_of(self.power((name,) if isinstance(name, str) else name, a, b))

    def levels(self, name, window_ms=None):
        """A band's level at each 10 ms step, over the window ending with the step (BAND_WINDOW_MS)."""
        w = window_ms or BAND_WINDOW_MS.get(name, 10)
        return [self.level(name, e - w, e) for e in range(10, self.ms + 1, 10)]

    def has(self, name):
        return self.cum[name][-1] > 0


def db_of(power):
    return 10 * math.log10(power / FULL_POWER) if power > 0 else -120.0


def _ms_power(x):
    """The running sum of a channel's power, per whole ms."""
    n = len(x) // STEP * STEP

    def one(i):
        b = x[i : i + STEP]
        return sum(map(operator.mul, b, b))

    return list(accumulate((one(i) for i in range(0, n, STEP)), initial=0))


_LAST_BANDS = {}  # the last track band_power decoded (the SOUND block and the sound windows read the same one)


def band_power(video, end):
    """The first audio stream ended by `end` (track_end), at 16 kHz in BANDS (the mono mix as mono_16k decodes it,
    the side of its first two channels, and the four bands of the mono mix), as Bands; None when it does not
    decode. The last track decoded is kept, so a scan decodes it once."""
    try:
        st = os.stat(video)
        key = (os.path.abspath(video), end, st.st_size, st.st_mtime_ns)
    except OSError:
        key = None
    if key is not None and key in _LAST_BANDS:
        return _LAST_BANDS[key]
    _LAST_BANDS.clear()
    bands = _decode_bands(video, end)
    if key is not None:
        _LAST_BANDS[key] = bands
    return bands


def _decode_bands(video, end):
    fc = (
        # each branch converts on its own: a layout asked for after a split would be asked of the split's input,
        # and the stereo branch would get the mono mix back
        f"[0:a:0]{end + ',' if end else 'anull,'}asplit=2[m][st];"
        f"[m]{mono_mix(video)},aresample={SR},aformat=channel_layouts=mono,asplit=5[full][b0][b1][b2][b3];"
        f"[st]aresample={SR},aformat=channel_layouts=stereo,pan=mono|c0=0.5*c0-0.5*c1[side];"
        + "".join(f"[b{k}]{BAND_FILTERS[n]}[{n}];" for k, n in enumerate(("sub", "low", "mid", "high")))
        + "".join(f"[{n}]" for n in BANDS)
        + f"amerge=inputs={len(BANDS)}[out]"
    )
    out = ["-map", "[out]", "-f", "s16le", "-"]
    r = run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-filter_complex", fc] + out)
    C = len(BANDS)
    raw = r.stdout
    if r.returncode != 0 or len(raw) < 640 * C:
        return None
    a = array.array("h")
    a.frombytes(raw[: len(raw) // (2 * C) * (2 * C)])
    if sys.byteorder == "big":
        a.byteswap()
    return Bands({n: _ms_power(a[k::C]) for k, n in enumerate(BANDS)})


# ----------------------------------------------------------------------------- rises and drops
ATTACK_WITHIN = 3  # 10 ms steps: an attack climbs within 30 ms (a hit, a voice starting: 10-30 ms), even out of a
# louder sound than the one before it (a pop over a word that has just begun) ...
RISE_WITHIN = 10  # ... and a swell within 0.1 s (a boom swells so; a slower climb is a fade-in, which END and the
# 0.5 s levels show): a climb (fall) is measured from that long before a step to that long from it
END_DB = 1  # a climb ends at its first 10 ms within this of its top (a steady sound's 10 ms levels vary about so)
SHARE_DB = 10  # a band's change counts when the band holds a tenth of the whole track's power at its loud end ...
OVER_DB = 1  # ... and no more than all of it (to 1 dB, the filters' delay of a few ms within a 10 ms step): a band
# louder than the whole track it is part of holds what its filter rang on with after the sound stopped (a band rings on
# for a few ms when a sound stops at once, the click of a tone cut off), not a sound. That test holds only while the
# whole track falls silent with the stop: where something goes on under it (a room's noise, a codec's smear), the click
# is within the track's level, so a climb is also no rise where the whole track drops by CLIFF_DB at its step and the
# band is back down by CLIFF_DB one window of its own later (a sound that starts as another stops goes on)


def band_changes(L, full, stops=(), window=1):
    """In one band's 10 ms levels L (floored at its onset_floor), every climb of CLIFF_DB or more from the quietest
    level of the 30 ms before a step to the loudest of the 30 ms from it (an attack), or of the 0.1 s before and from
    it (a swell), and every such fall, the band at its
    loud end within SHARE_DB under the whole track's level there and at most OVER_DB over it (`full`, read over the
    band's window): (step, sign, change, the step its climb or fall ends at), at the step where it climbs (falls)
    most; of two within 30 ms, the larger. A climb at one of `stops` (the steps where the whole track drops by
    CLIFF_DB) that is back down by CLIFF_DB `window` steps (the band's window) after its loud end is the stop's click
    (OVER_DB), not a rise."""
    n = len(L)
    found = {}
    for k, w in ((k, w) for k in range(1, n) for w in (ATTACK_WITHIN, RISE_WITHIN)):
        d = L[k] - L[k - 1]
        if d == 0:
            continue
        sign = 1 if d > 0 else -1
        before, after = range(max(0, k - w), k), range(k, min(n, k + w))
        pick = (min, max) if sign > 0 else (max, min)
        f = pick[0](before, key=L.__getitem__)
        t = pick[1](after, key=L.__getitem__)
        change = sign * (L[t] - L[f])
        loud = t if sign > 0 else f
        if change < CLIFF_DB or not full[loud] - SHARE_DB <= L[loud] <= full[loud] + OVER_DB:
            continue
        j = max(range(f + 1, t + 1), key=lambda j: sign * (L[j] - L[j - 1]))
        if sign > 0 and j in stops and L[min(n - 1, loud + window)] <= L[loud] - CLIFF_DB:
            continue
        # where the climb (fall) ends: the first step within END_DB of its loudest (quietest) level
        t = next(i for i in range(j, t + 1) if sign * (L[i] - L[t]) >= -END_DB)
        if (j, sign) not in found or change > found[(j, sign)][0]:
            found[(j, sign)] = (change, t)
    out = []
    for (j, sign), (change, t) in sorted(found.items()):
        near = [o for o in out if o[1] == sign and j - o[0] <= round(ONSET_SAME_S / ONSET_BLOCK_S)]
        if near and near[-1][2] >= change:
            continue
        if near:
            out.remove(near[-1])
        out.append((j, sign, change, t))
    return out


def band_events(bands, speech, quiet=()):
    """Rises and drops on the bands' 10 ms levels (band_changes), each band on its own; bands that change the same way
    within 30 ms of one another are one event, at the earliest. `bands` gives each band's change and its level at the
    change's end (dB, unfloored); `db` is the whole track's loudest (for a drop: quietest) 10 ms in the 0.1 s from
    the step."""
    raw = {b: bands.levels(b) for b in EVENT_BANDS}
    raw_full = raw["full"]
    n = min(len(v) for v in raw.values())
    top = max(raw_full, default=-120.0)
    L = {b: floored(raw[b], onset_floor(raw[b], top, quiet))[:n] for b in EVENT_BANDS}
    f10 = L["full"]
    stops = {
        k for k in range(1, n) if max(f10[max(0, k - ATTACK_WITHIN) : k]) - min(f10[k : k + ATTACK_WITHIN]) >= CLIFF_DB
    }
    found = []
    for b in EVENT_BANDS:
        # the band's share is taken against the whole track over the band's own window: a band read over 40 ms holds
        # what the last 10 ms of the whole track may not (the click as a tone stops)
        fw = bands.levels("full", BAND_WINDOW_MS[b])
        full = floored(fw, onset_floor(fw, top, quiet))[:n]
        for j, sign, change, t in band_changes(L[b], full, stops, BAND_WINDOW_MS[b] // 10):
            found.append((j, sign, b, round(sign * change, 1), round(raw[b][t], 1), t))
    events = []
    for sign, typ in ((1, "cliff_rise"), (-1, "cliff_drop")):
        group = None
        for j, _, b, change, lev, t in sorted(x for x in found if x[1] == sign):
            if group and j - group[0] <= round(ONSET_SAME_S / ONSET_BLOCK_S):
                if b not in group[1] or abs(change) > abs(group[1][b][0]):
                    group[1][b] = [change, lev, t]
                continue
            group = (j, {b: [change, lev, t]})
            events.append((typ, group))
    out = []
    for typ, (j, bs) in events:
        # the step's time: the start of the 10 ms block it ends at (block j covers j*10..(j+1)*10 ms)
        t = round(j * ONSET_BLOCK_S, 2)
        after = raw_full[j : j + RISE_WITHIN] or [raw_full[-1]]
        top = max(after) if typ == "cliff_rise" else min(after)
        big = max(bs, key=lambda b: abs(bs[b][0]))
        out.append(
            {
                "t": t,
                "type": typ,
                "db": round(top, 1),
                "delta_db": bs[big][0],
                "during_speech": speech(t),
                "onset_t": t,
                "until_t": round(bs[big][2] * ONSET_BLOCK_S, 2),
                "bands": {b: bs[b][:2] for b in EVENT_BANDS if b in bs},
            }
        )
    return out


# ----------------------------------------------------------------------------- quiet stretches
QUIET_MIN_S = 0.1  # a quiet stretch lasts this long or more (a gap between words; shorter dips are inside words)
FLOOR_PCT = 10  # the track's floor: this percentile of its 10 ms levels above 60 Hz (digital silence left out)


def percentile(xs, q):
    """The q-th percentile of xs (nearest rank)."""
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, math.ceil(q / 100 * len(s)) - 1))]


def quiet_stretches(bands, words):
    """Stretches of QUIET_MIN_S or more where the track's level above 60 Hz (10 ms steps; a rumble or hum below it
    does not hide the voice's absence) stays nearer its floor than its speech level: below their midpoint. Floor: the
    FLOOR_PCT percentile of the 10 ms levels, digital silence left out (a silent lead-in or tail does not pull it
    down); speech level: the median inside the transcriber's words, or with no words the median of all. However near
    the two lie, the threshold lies midway between them: there is no other way of finding the stretches to switch to.
    The nearer they lie, the less a stretch says that the voice is absent (a dip in a bed or between notes is as quiet),
    which the two levels, given, let the agent judge. A 10 ms step is quiet as its level lies under the threshold, so
    as the threshold moves the steps it passes join or leave the stretches, and pauses at one level do so together. The
    floor and the speech level are a percentile and a median: where the levels split into two groups, one holding
    about that share (a quiet tail about a tenth of the track; notes and the rests after them about half each word),
    either moves from one group to the other on a hair. Only a track of digital silence alone has no threshold: its
    stretches are that silence (`why` says so).
    A gap between words that a breath or a sound fills is no quiet stretch: the level says it is not quiet there; it is
    listed under `gaps` (open_gaps), with the same numbers.
    Each stretch also gives the band above 4 kHz over it (`high_db`) against that band's own floor (`high_floor_db`):
    a quiet consonant's hiss or a breath stands there though the level above 60 Hz, which a rumble's low band holds
    up, hides it. `speech_span` is the first word's start and the last word's end.
    {"floor_db", "speech_db",
    "threshold_db", "high_floor_db", "speech_span", "stretches": [{"from", "to", "level_db" (the whole track's, over
    it), "high_db", "in_word" (the transcriber's word that spans its middle, or None)}]}."""
    lv = bands.levels(ABOVE_SUB, 10)
    alive = [x for x in lv if x > -120]
    res = {}
    thr = None
    if not alive:
        res["why"] = "the track holds digital silence only" + (
            ": its two channels cancel in the mono mix (one is the other inverted), and the side holds the sound"
            if bands.has("side")
            else ""
        )
    else:
        floor = percentile(alive, FLOOR_PCT)
        inw = [lv[k] for w in words for k in range(round(w["start"] * 100), min(len(lv), round(w["end"] * 100)))]
        inw = [x for x in inw if x > -120]
        sp = statistics.median(inw) if inw else statistics.median(alive)
        res = {"floor_db": round(floor, 1), "speech_db": round(sp, 1), "speech_from": "words" if inw else "all"}
        thr = (floor + sp) / 2
        res["threshold_db"] = round(thr, 1)
    hi = [x for x in bands.levels("high", 10) if x > -120]
    if hi:
        res["high_floor_db"] = round(percentile(hi, FLOOR_PCT), 1)
    if words:
        res["speech_span"] = [min(w["start"] for w in words), max(w["end"] for w in words)]

    def stretch(a, b, in_word):
        ka, kb = round(a * 1000), round(b * 1000)
        lev, high = round(bands.level("full", ka, kb), 1), round(bands.level("high", ka, kb), 1)
        return {"from": round(a, 2), "to": round(b, 2), "level_db": lev, "high_db": high, "in_word": in_word}

    out, k, n = [], 0, len(lv)

    def quiet(x):
        return x <= -120 if thr is None else x < thr

    while k < n:
        if not quiet(lv[k]):
            k += 1
            continue
        j = k
        while j < n and quiet(lv[j]):
            j += 1
        if (j - k) * ONSET_BLOCK_S >= QUIET_MIN_S - 1e-9:
            a, b = round(k * ONSET_BLOCK_S, 2), round(j * ONSET_BLOCK_S, 2)
            mid = (a + b) / 2
            w = next((w for w in words if w["start"] <= mid <= w["end"]), None)
            out.append(stretch(a, b, w.get("word", "").strip() if w else None))
        k = j
    res["stretches"] = out
    res["gaps"] = [stretch(a, b, None) | {"gap": True} for a, b in open_gaps(words, bands.ms / 1000, out)]
    return res


WORD_EDGE_S = 0.03  # a gap between the transcriber's words is taken this far in from each word (a word's own tail
# and onset run past the times it gives)
WORD_GAP_MIN_S = 0.12  # ... and kept when this much remains


def open_gaps(words, dur, stretches):
    """The gaps between the transcriber's words (word_gaps) that hold no quiet stretch: the voice is absent by the
    words, and the level does not fall there for QUIET_MIN_S (a breath, a bed, or words the recognizer missed hold it
    up). None without words."""
    gaps = word_gaps(words, dur) if words else []
    return [g for g in gaps if not any(q["from"] < g[1] and q["to"] > g[0] for q in stretches)]


def word_gaps(words, dur):
    """The gaps between the transcriber's words (and before the first and after the last, in a track of `dur`
    seconds), each WORD_EDGE_S in from the words on either side, kept when WORD_GAP_MIN_S or more remain."""
    spans = [(-1.0, -WORD_EDGE_S)] + sorted((w["start"], w["end"]) for w in words) + [(dur + WORD_EDGE_S, dur + 1)]
    out = []
    end_so_far = -WORD_EDGE_S
    for (_, a1), (b0, _) in zip(spans, spans[1:]):  # the track's edges are no word: a gap runs to them
        end_so_far = max(end_so_far, a1)
        g0, g1 = max(0.0, end_so_far + WORD_EDGE_S), min(dur, b0 - WORD_EDGE_S)
        if g1 - g0 >= WORD_GAP_MIN_S:
            out.append((g0, g1))
    return out


# ----------------------------------------------------------------------------- pulse
PULSE_MIN_S, PULSE_MAX_S = 0.3, 1.5  # periods looked for: 40 to 200 a minute, the range of musical tempo (a
# faster pulse repeats at twice its period too); a voice's syllables come 3 to 7 a second, faster than this
PULSE_MULTIPLES = 3  # a period scores the least autocorrelation of its onsets at 1, 2 and 3 times it: a beat
# repeats at its multiples, one lucky lag does not
PULSE_SHUFFLE_BLOCK_S = 0.2  # the chance level: the same onsets cut into blocks this long (a syllable or a hit
# stays whole) and shuffled, which leaves no repeat longer than a block
PULSE_SHUFFLES = 20  # ... this many times (seed fixed): the real score beats chance when it beats all of them
PULSE_LONGEST_S = 60  # measured over the first minute at most


def _onset_strength(L):
    """Each 10 ms step's rise of a band's floored levels, where it rises more than END_DB (a steady sound's own 10 ms
    levels move about that much; a held tone's ripple is no onset)."""
    return [b - a if b - a > END_DB else 0.0 for a, b in zip(L, L[1:])]


def _comb(x, lo, hi):
    """The best period from lo to hi steps: (its score, the period, the autocorrelation at its multiples, the
    autocorrelation as a function of the lag), the score being the least autocorrelation of x (its mean taken out) at
    the period's PULSE_MULTIPLES multiples."""
    m = sum(x) / len(x)
    y = [v - m for v in x]
    n = len(y)
    den = sum(map(operator.mul, y, y))
    if den <= 0:
        return None
    r = {}

    def ac(lag):
        if lag not in r:
            r[lag] = sum(map(operator.mul, y, y[lag:])) / den * n / (n - lag)
        return r[lag]

    best = None
    # a period's score is at most its autocorrelation at itself: the periods are tried from the highest of those
    # down, and the rest skipped once none can beat the best score found
    for P in sorted(range(lo, hi + 1), key=lambda P: -ac(P)):
        if best is not None and ac(P) <= best[0]:
            break
        at = [ac(k * P) for k in range(1, PULSE_MULTIPLES + 1)]
        if best is None or min(at) > best[0] or (min(at) == best[0] and P < best[1]):
            best = (min(at), P, at)
    return best and best + (ac,)


def _shortest(score, P, at, ac, lo, chance):
    """A beat every P also repeats every 2P and 3P, so the best period can be a multiple of the beat: of the best period
    and its third and half, the shortest that repeats above chance by at least half as much as the best is the beat
    (as a pitch's period is the shortest lag that fits). (score, period, autocorrelation at its multiples)."""
    for d in (3, 2):
        for Q in sorted({P // d, -(-P // d)}):
            if lo <= Q < P:
                aq = [ac(k * Q) for k in range(1, PULSE_MULTIPLES + 1)]
                if min(aq) - chance >= (score - chance) / 2:
                    return min(aq), Q, aq
    return score, P, at


def pulse(bands, quiet=()):
    """Whether the onsets repeat at one period, per band: the best period from PULSE_MIN_S to PULSE_MAX_S (at most a
    sixth of the track, so its third multiple falls within half of it), with the chance level from the same onsets
    shuffled."""
    n = min(bands.ms // 10, round(PULSE_LONGEST_S * 100))
    lo, hi = round(PULSE_MIN_S * 100), min(round(PULSE_MAX_S * 100), n // (2 * PULSE_MULTIPLES))
    if hi < lo:
        return {"why": f"the track is shorter than {2 * PULSE_MULTIPLES * PULSE_MIN_S:.1f} s"}
    series = {}
    top = max(bands.levels("full"), default=-120.0)
    for b in BANDS:
        if bands.has(b):
            lv = bands.levels(b)
            x = _onset_strength(floored(lv, onset_floor(lv, top, quiet))[:n])
            if any(x):
                series[b] = x
    real = {b: c for b, c in ((b, _comb(x, lo, hi)) for b, x in series.items()) if c}
    if not real:
        return {"why": "no band of the track rises anywhere"}
    band = max(real, key=lambda b: real[b][0])
    score, P, at, ac = real[band]
    rng = random.Random(0)
    blk = round(PULSE_SHUFFLE_BLOCK_S * 100)
    chance = 0.0
    for _ in range(PULSE_SHUFFLES):
        best = -1.0
        for x in series.values():
            blocks = [x[i : i + blk] for i in range(0, len(x), blk)]
            rng.shuffle(blocks)
            c = _comb([v for bl in blocks for v in bl], lo, hi)
            best = max(best, c[0] if c else -1.0)
        chance = max(chance, best)
    if score > chance:
        score, P, at = _shortest(score, P, at, ac, lo, chance)
    return {
        "band": band,
        "period_s": round(P * ONSET_BLOCK_S, 2),
        "score": round(score, 2),
        "autocorrelation": [round(v, 2) for v in at],
        "chance": round(chance, 2),
        "shuffles": PULSE_SHUFFLES,
        "measured_s": round(n * ONSET_BLOCK_S, 2),
        "periods_s": [lo * ONSET_BLOCK_S, round(hi * ONSET_BLOCK_S, 2)],
    }


# ----------------------------------------------------------------------------- how the track ends, its loudness
END_LEVELS = 5  # the 100 ms levels over the track's last half second


def ending(bands, quiet, events):
    """How the track ends: in digital silence (from the last ms with sound), in the last quiet stretch, or with sound
    (its last 20 ms above the quiet stretches' threshold, or no threshold to judge by); with its last 20 ms, the last
    rise, and the 100 ms levels over its last half second."""
    ms = bands.ms
    c, side = bands.cum["full"], bands.cum["side"]
    last = ms
    while last > 0 and c[last] == c[last - 1] and side[last] == side[last - 1]:
        last -= 1
    out = {
        "end_s": round(ms / 1000, 3),
        "last_20ms_db": round(bands.level("full", ms - 20, ms), 1),
        "last_100ms_db": [round(bands.level("full", ms - 100 * (k + 1), ms - 100 * k), 1) for k in range(END_LEVELS)][
            ::-1
        ],
    }
    rises = [e for e in events if e["type"] == "cliff_rise"]
    if rises:
        out["last_rise"] = {"t": rises[-1]["t"], "delta_db": rises[-1]["delta_db"], "db": rises[-1]["db"]}
    st = quiet.get("stretches") or []
    if last < ms - 10:
        out["state"] = "digital_silence"
        out["from_s"] = round(last / 1000, 3)
    elif not bands.has("full"):
        out["state"] = "channels_cancel"  # the mono mix is digital silence, the side is not
    elif st and st[-1]["to"] * 1000 >= ms - 10:
        out["state"] = "quiet"
        out["from_s"] = st[-1]["from"]
    elif "threshold_db" in quiet:
        above = bands.level(ABOVE_SUB, ms - 20, ms)
        out["state"] = "sound" if above >= quiet["threshold_db"] else "low"
    else:
        out["state"] = "sound"
    return out


def loudness_summary(lines):
    """Integrated loudness, loudness range, sample and true peak from the end of ebur128's output, each None when it
    does not print one."""
    text = "\n".join(lines)
    out = {}
    for key, pat in (
        ("integrated_lufs", r"I:\s+(-?[0-9.]+) LUFS"),
        ("range_lu", r"LRA:\s+(-?[0-9.]+) LU\n"),
        ("sample_peak_dbfs", r"Sample peak:\s*\n\s*Peak:\s+(-?[0-9.]+|-inf)"),
        ("true_peak_dbtp", r"True peak:\s*\n\s*Peak:\s+(-?[0-9.]+|-inf)"),
    ):
        found = re.findall(pat, text)
        out[key] = (None if found[-1] == "-inf" else float(found[-1])) if found else None
    return out


BAND_PEAKS = 3  # the summary names each band's loudest moments, this many
BAND_PEAK_GAP_S = 0.5  # ... this far apart


def band_peaks(bands, speech):
    """Each band's BAND_PEAKS loudest 10 ms steps, BAND_PEAK_GAP_S apart: [t, dB, under a word]."""
    out = {}
    gap = round(BAND_PEAK_GAP_S * 100)
    for b in ("sub", "low", "mid", "high", "side"):
        if not bands.has(b):
            continue
        L = bands.levels(b)
        picked = []
        for k in sorted(range(len(L)), key=lambda k: -L[k]):
            if all(abs(k - j) >= gap for j in picked):
                picked.append(k)
            if len(picked) == BAND_PEAKS:
                break
        out[b] = [
            [round(k * ONSET_BLOCK_S, 2), round(L[k], 1), speech(k * ONSET_BLOCK_S)]
            for k in sorted(picked)
            if L[k] > -120
        ]
    return out


def measure_audio(video, words, at_onsets=False):
    """The SOUND block's measures. With `at_onsets` (the words' times measured on the sound, voice.py), a loudness peak
    is set against the words at its refined onset: such a word can start inside the 100 ms block the peak is listed
    at (a rise or drop is set against them at its own 10 ms)."""
    end = track_end(video)
    times, db = rms_series(video, end)
    speech = speech_test(words)
    samples = mono_16k(video, end)
    bands = band_power(video, end)
    quiet = quiet_stretches(bands, words) if bands else {"why": "the track did not decode in bands", "stretches": []}
    events = peaks(times, db, speech)
    refine_onsets(events, samples, quiet["stretches"])
    for e in events if at_onsets else ():
        if e["onset_t"] is not None:
            e["during_speech"] = speech(e["onset_t"])
    if bands:
        events += band_events(bands, speech, quiet["stretches"])
    events.sort(key=lambda e: e["t"])
    mom, summary = momentary_loudness(video, end)
    out = {
        "rms_100ms": {"t": times, "db": db},
        "silences": silences(times, db),
        "events": events,
        "energy_segments": energy_segments(times, db),
        "loudness_peaks_momentary": momentary_peaks(mom),
        "loudness": loudness_summary(summary),
        "rms_db_per_0_5s": half_second_levels(times, db),
        "facts": loudness_facts(times, db, speech, events),
        "quiet": quiet,
        "under_voice": under_voice(samples, words, under_voice_stretches(quiet)),
    }
    if bands:
        full = bands.levels("full")
        k = max(range(len(full)), key=full.__getitem__, default=None)
        if k is not None and full[k] > -120:
            out["loudness"]["loudest_10ms"] = [
                round(k * ONSET_BLOCK_S, 2),
                round(full[k], 1),
                {b: round(bands.level(b, k * 10, k * 10 + 10), 1) for b in ("sub", "low", "mid", "high")},
                loudest_period(samples, k * ONSET_BLOCK_S),
            ]
        # the bands of what lies under the voice, over the quiet stretches alone: a gap can hold a breath or words the
        # recognizer missed, which its quietest 20 ms leaves out but its power does not
        out["bands_in_quiet"] = bands_over(bands, [x for x in under_voice_stretches(quiet) if not x.get("gap")])
        out["mono"] = not bands.has("side")
        out["side_under_mix_db"] = (
            None if out["mono"] else round(bands.level("full", 0, bands.ms) - bands.level("side", 0, bands.ms), 1)
        )
        out["band_peaks"] = band_peaks(bands, speech)
        out["pulse"] = pulse(bands, quiet["stretches"])
        out["end"] = ending(bands, quiet, events)
    return out


LOUDEST_FRAMES = 3  # the loudest moment's period: the 40 ms pitch frames (every 20 ms) that overlap its 10 ms


def loudest_period(samples, t):
    """The period of the pitch frames (sound.pitch_frames: 40 ms, every 20 ms) that overlap the 10 ms from t, as
    [Hz, normalized autocorrelation] of the frame that holds one most strongly, or None when none holds one."""
    from .sound import Track, pitch_frames  # sound reads this module's measures; this is the one way back

    if samples is None:
        return None
    a = max(0, round((t - 0.1) * SR) // 2 * 2)
    seg = samples[a : a + round(0.24 * SR)]
    best = None
    for ft, hz, r in pitch_frames(Track(seg)):
        start = a / SR + ft
        if hz and start < t + ONSET_BLOCK_S and start + 0.04 > t and (best is None or r > best[1]):
            best = [round(hz), round(r, 2)]
    return best


UNDER_VOICE_MIN = 3  # quiet stretches between the transcriber's words enough to measure under the voice on alone


def under_voice_stretches(quiet):
    """The stretches UNDER THE VOICE measures, where the voice is absent: the quiet stretches, and the gaps between the
    transcriber's words that hold none (`gaps`: the level does not fall there, and how far it falls is what lies under
    the voice), those that lie while the voice speaks, from the first word's start to the last word's end (a lead-in
    before the voice and a tail after it are not under it; when fewer than UNDER_VOICE_MIN lie there, all of them, the
    lead-in and tail too, which show what the track holds without the voice); and of those the ones between the
    transcriber's words,
    when there are UNDER_VOICE_MIN of them or more (a quiet stretch inside a word can be a closure or a soft
    consonant), otherwise all of them (a recognizer that stretches its words over every pause leaves none between
    them)."""
    st = sorted((quiet.get("stretches") or []) + (quiet.get("gaps") or []), key=lambda x: x["from"])
    if quiet.get("speech_span"):
        a, b = quiet["speech_span"]
        inside = [x for x in st if x["from"] >= a - 1e-9 and x["to"] <= b + 1e-9]
        st = inside if len(inside) >= UNDER_VOICE_MIN else st  # too few: the lead-in and tail are measured too
    between = [x for x in st if not x.get("in_word")]
    return between if len(between) >= UNDER_VOICE_MIN else st


def bands_over(bands, spans):
    """Each band's level over these stretches together (their power, averaged over their time), or None."""
    if not spans:
        return None
    t = sum(round(s["to"] * 1000) - round(s["from"] * 1000) for s in spans)
    out = {}
    for b in ("full", "sub", "low", "mid", "high", "side"):
        p = sum(
            bands.power((b,), round(s["from"] * 1000), round(s["to"] * 1000))
            * (round(s["to"] * 1000) - round(s["from"] * 1000))
            for s in spans
        )
        out[b] = round(db_of(p / t), 1) if t else None
    return out


BED_SILENT_DB = 25  # a pause this far below the speech level is near silence
BED_UP_DB = 20  # a pause within this of the speech level is a sound that continues
# Both are against the speech level alone: the same mix played quieter or louder gets the same verdict
BED_BLOCK_S = 0.02  # a pause's floor is its quietest 20 ms block


def under_voice(samples, words, stretches):
    """Is there continuous sound (music, room sound, ambience or hiss) under the voice? Measured in the quiet
    stretches (quiet_stretches: where the level says the voice pauses, whatever the transcriber's word times say):
    with nothing under the voice the level falls to near silence there; a bed, or a recording's own noise, keeps it
    up. A music bed is usually mixed 10-20 dB under the voice; a clean recording's pauses fall 30 dB or more. Per
    pause: the quietest 20 ms block wholly inside it, against the median 20 ms level inside words. The tool cannot
    tell music from room sound or hiss. `samples` is the track as 16 kHz mono (mono_16k)."""
    if not words:
        return {"verdict": "no transcript", "pauses": []}
    if samples is None:
        return {"verdict": "no audio decoded", "pauses": []}
    return pause_verdict(block_levels(samples, 320), words, [(st["from"], st["to"]) for st in stretches])


def block_of(db, t, step=0.02):
    """The index of the block of `db` (blocks of `step` seconds) that starts nearest time t, kept inside db."""
    return max(0, min(len(db), int(round(t / step))))


def blocks_inside(db, a, b, step=0.02):
    """The levels of the blocks of `db` (blocks of `step` seconds) that lie wholly inside a..b."""
    return db[max(0, math.ceil(a / step - 1e-9)) : max(0, min(len(db), math.floor(b / step + 1e-9)))]


def speech_level(db, words):
    """The median 20 ms level inside the words (20 ms levels `db`), or None when no block lies inside one."""
    inw = [db[k] for w in words for k in range(block_of(db, w["start"]), block_of(db, w["end"]))]
    return statistics.median(inw) if inw else None


def bed_kind(floor, sp):
    """A pause's floor (its quietest 20 ms) against the speech level `sp`: "silent" (near silence, BED_SILENT_DB or
    more under it), "continues" (a sound stays up, within BED_UP_DB of it) or "between"."""
    if floor <= sp - BED_SILENT_DB:
        return "silent"
    if floor >= sp - BED_UP_DB:
        return "continues"
    return "between"


def median_level(db):
    """The median of 20 ms levels `db`, digital silence left out, or None: what a window's bed is set against when
    no words are known."""
    alive = [x for x in db if x > -120]
    return statistics.median(alive) if alive else None


def pause_verdict(db, words, spans):
    """under_voice on 20 ms levels `db`: each pause's floor against the median level inside words."""
    sp = speech_level(db, words)
    if sp is None:
        return {"verdict": "no audio under the words", "pauses": []}
    pauses = []
    for g0, g1 in spans:
        v = blocks_inside(db, g0, g1)
        if v:
            fl = min(v)
            pauses.append([round(g0, 2), round(g1, 2), round(fl, 1), bed_kind(fl, sp)])
    n = len(pauses)
    ns = sum(1 for p in pauses if p[3] == "silent")
    n_cont = sum(1 for p in pauses if p[3] == "continues")
    res = {"speech_db": round(sp, 1), "pauses": pauses, "silent": ns, "continues": n_cont}
    if n < 3:
        res["verdict"] = "too_few_pauses"
    elif n_cont == 0 and ns * 2 >= n:
        res["verdict"] = "no_continuous_bed"
    elif n_cont * 2 >= n:
        res["verdict"] = "something_continues"
    else:
        res["verdict"] = "unclear"
    fl = [p[2] for p in pauses]
    res["median_pause_floor_db"] = round(statistics.median(fl), 1) if fl else None
    return res


def loudness_facts(times, db, speech, events):
    """The few loudness facts an analysis quotes, stated once so nobody quotes them from memory:
    the level's range, the quietest stretches, the deepest drops, and sound with no word under it."""
    if not times:
        return {}
    pw = [10 ** (d / 10) for d in db]
    lo = min(range(len(db)), key=lambda i: db[i])
    hi = max(range(len(db)), key=lambda i: db[i])
    out = {"min": [times[lo], round(db[lo], 1)], "max": [times[hi], round(db[hi], 1)]}
    # quietest 0.3 s stretches (mean power), not overlapping, lowest three
    win = [(round(10 * math.log10(max(1e-12, sum(pw[i : i + 3]) / 3)), 1), i) for i in range(max(1, len(db) - 2))]
    quiet, used = [], set()
    for v, i in sorted(win):
        if any(j in used for j in range(i - 2, i + 3)):
            continue
        used.update(range(i, i + 3))
        quiet.append(
            [
                times[i],
                round(times[min(len(times) - 1, i + 2)] + 0.1, 2),
                v,
                any(speech(times[k]) for k in range(i, min(len(times), i + 3))),
            ]
        )
        if len(quiet) == 3:
            break
    out["quietest"] = sorted(quiet)
    drops = sorted((e for e in events if e["type"] == "cliff_drop"), key=lambda e: e["db"])[:3]
    out["deepest_drops"] = [[e["t"], e["db"], e["delta_db"], e["during_speech"]] for e in drops]
    # sound with no word under it: >= 0.3 s above -40 dB with no word within 0.05 s
    runs, st = [], None
    for k, (t, d) in enumerate(zip(times + [None], db + [-120.0])):
        on = t is not None and d > SILENT_DB and not speech(t)
        if on and st is None:
            st = k
        elif not on and st is not None:
            if times[k - 1] + 0.1 - times[st] >= 0.3:
                v = db[st:k]
                runs.append(
                    [
                        times[st],
                        round(times[k - 1] + 0.1, 2),
                        round(10 * math.log10(sum(10 ** (x / 10) for x in v) / len(v)), 1),
                    ]
                )
            st = None
    out["sound_without_words"] = runs
    return out


# ----------------------------------------------------------------------------- sound at picture changes
SOUND_WORDS = {"peak": "loudness peak", "cliff_rise": "rise", "cliff_drop": "drop"}
RISES = ("peak", "cliff_rise")


def onsets(events):
    """The events with an onset, one per moment: a peak and the rise into it, or bands rising together, come a block
    or so apart, and an onset within 30 ms of the first of a moment, of the same way (a peak or a rise; a drop), is
    the same one (its climb runs to the later end). A moment that holds a rise is given as that rise, at its own
    onset (it carries each band's change); a peak alone as the peak. A rise's `until_t` is where its climb ends (its
    loudest 10 ms)."""
    out = []
    for way in (RISES, ("cliff_drop",)):
        last, first = None, None
        for e in sorted((e for e in events if e.get("onset_t") is not None and e["type"] in way), key=onset_key):
            if last is not None and e["onset_t"] - first <= ONSET_SAME_S + 1e-9:
                end = max(until(last), e.get("until_t") or 0.0)
                if last["type"] == "peak" and e["type"] == "cliff_rise":
                    last.clear()
                    last.update(e)
                if end > last["onset_t"]:
                    last["until_t"] = end
                continue
            last, first = dict(e), e["onset_t"]
            out.append(last)
    return sorted(out, key=onset_key)


def onset_key(e):
    return e["onset_t"]


def until(e):
    """Where a rise's climb ends (its `until_t`), or the event's onset when it has none."""
    return max(e["onset_t"], e.get("until_t") or e["onset_t"])


def sound_at(changes, events, tol):
    """For each picture change ({"id", "kind", "span": [first, last]}): the sound events whose onset falls within
    `tol` of its span (`on`); the rises that start before it and are still climbing within `tol` of it (`inside`: a
    cut in the middle of a swell); and when nothing is on it, the nearest event within NEAREST_S. dt = onset minus
    the change's first frame. Measured times only: it does not say what the sound is."""
    ons = onsets(events)
    out = []
    for c in changes:
        a, b = c["span"]
        gap = [max(a - e["onset_t"], 0.0, e["onset_t"] - b) for e in ons]
        recs = [
            {"type": e["type"], "t": e["onset_t"], "dt": round(e["onset_t"] - a, 2), "db": e["db"]}
            | ({"until": until(e)} if e["type"] == "cliff_rise" and until(e) > e["onset_t"] else {})
            | ({"bands": e["bands"]} if e.get("bands") else {})
            for e in ons
        ]
        on = [r for r, g in zip(recs, gap) if g <= tol + 1e-9]
        inside = [
            r
            for r, g, e in zip(recs, gap, ons)
            if g > tol + 1e-9 and e["type"] == "cliff_rise" and e["onset_t"] < a and until(e) >= a - tol - 1e-9
        ]
        near = min(range(len(ons)), key=lambda k: gap[k], default=None)
        nearest = recs[near] if not on and near is not None and gap[near] <= NEAREST_S else None
        out.append({**c, "on": on, "inside": inside, "nearest": nearest})
    return out


def chance_on(spans, events, tol, dur):
    """How many of these changes would have a peak or rise within `tol` if they fell at random times:
    for each, the share of the clip where its span would reach one, summed."""
    ons = sorted(e["onset_t"] for e in onsets(events) if e["type"] in RISES)
    if dur <= 0:
        return 0.0
    total = 0.0
    for a, b in spans:
        L, covered, end = b - a, 0.0, 0.0
        for o in ons:  # union of the start times that put the span within tol of o
            lo, hi = max(0.0, o - tol - L, end), min(dur, o + tol)
            if hi > lo:
                covered += hi - lo
                end = hi
        total += covered / dur
    return total


def sound_at_picture(changes, events, tol, dur):
    """sound_at for these changes, with what the one-line summary needs: the tolerance, how many peaks
    and rises there are, and how many of the changes would land on one by chance."""
    return {
        "tolerance_s": tol,
        "duration_s": dur,
        "rises": sum(1 for e in onsets(events) if e["type"] in RISES),
        "by_chance": round(chance_on([c["span"] for c in changes], events, tol, dur), 2),
        "changes": sound_at(changes, events, tol),
    }


PLURALS = {"cut": "cuts", "fade": "fades", "dissolve": "dissolves", "flash": "flashes", "dip": "dips"}


def change_noun(changes, empty, mixed):
    """What a summary line calls these picture changes: the plural of their one kind ("cuts"), or `mixed`
    with the count of each kind ("shot changes (1 cut, 1 fade)"); `empty` when there are none."""
    kinds = [k for k in PLURALS if any(c["kind"] == k for c in changes)]
    if len(kinds) <= 1:
        return PLURALS[kinds[0]] if kinds else empty
    n = {k: sum(1 for c in changes if c["kind"] == k) for k in kinds}
    return f"{mixed} (" + ", ".join(f"{n[k]} {k if n[k] == 1 else PLURALS[k]}" for k in kinds) + ")"


def sound_at_summary(res, what="cuts"):
    """One line: how many of the changes land on a peak or rise, against chance."""
    n = len(res["changes"])
    if not n:
        return f"no {what} to compare"
    k = sum(1 for c in res["changes"] if any(x["type"] in RISES for x in c["on"]))
    return (
        f"{k} of {n} {what} land on a loudness peak or rise (within {res['tolerance_s']:.3f} s); "
        f"about {res['by_chance']:.1f} would by chance, with {res['rises']} peaks and rises in "
        f"{res['duration_s']:.1f} s"
    )
