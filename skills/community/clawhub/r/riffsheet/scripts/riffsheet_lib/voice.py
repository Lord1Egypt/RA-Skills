"""Where the voice starts and stops: each transcript word's start and end measured on the sound, around the
recognizer's times, which are kept beside them as evidence.

A recognizer's word times are not measurements of the sound, and their errors have a direction: after a pause a
word's start is early (the pause is pushed into the word), a word that ends in an unvoiced sound ends early (a
trailing s is left out), and a word that starts weakly after a cut can start late. So the times are measured:

- the track in two bands, the voice band (100 Hz-4 kHz at 16 kHz: vowels, voiced consonants) and the high band
  (4-24 kHz, the track decoded at 48 kHz: fricatives, whose energy reaches above 8 kHz), as levels of 10 ms
  windows every 1 ms, each standing for its middle;
- in each band a window is sound when its level is nearer, in dB, to the speech's loud level than to the floor:
  the threshold is halfway between the floor (the level the quietest twentieth of the track's windows stays
  under, digital silence left out) and the loud level (the level a tenth of the windows inside the recognizer's
  words exceed); a rise is located where it is half done, and a sharp onset crosses halfway within a few ms. The
  high band holds the voice only in its fricatives, short bursts, so its floor is what lies under the voice there,
  and its threshold also lies at least 7 dB over it: a steady noise's windows rise up to about 4 dB over their
  floor, and a fricative stands out 3 dB over that (the voice band's floor can be the voice itself, in a track it
  fills, and has no such limit);
- stretches of sound: a quiet gap shorter than 20 ms of windows (a silence shorter than about 30 ms, since a
  10 ms window touching the voice on either side is sound) is not a pause, and a stretch shorter than 20 ms is
  not the voice. A window is voiced where the voice band is sound and holds more than the high band (a vowel's
  spectrum falls; a fricative's rises above 4 kHz); a stretch with no voiced window is unvoiced. Weak sound is
  not the voice: a stretch's voiced part counts only when its voice-band peak is within 20 dB of the speech level
  (the median voice-band level inside the words), and an unvoiced stretch or an unvoiced edge of a voiced one only
  when its high-band peak is within 20 dB of the speech level or within 5 dB of the high band's loud level (the
  voice's own fricatives reach that level, so an s weak against its vowels still counts by it). Level cannot tell
  the weak fricatives (f, th, h) from a breath or an exhale: those under both limits are left out;
- an unvoiced edge is set where the fricative's own rise or fall is half done in dB, between the high band's floor
  and the fricative's peak (a fricative louder than the voice's loud level crosses the track's halfway level late
  in its fall; the edge only moves inward);
- the recognizer says which sound is which word: a word belongs to the stretch that holds its recognizer end
  (its ends are early, its starts earlier still), or to the last one ending within 0.2 s before it. A word's
  first syllable can lie in the stretch before (a stop's closure splits a word, 0.2 s at most): where the quiet
  between the two stretches is shorter than that, holds no cut in the picture (a jump cut splices the sound there:
  the words part at it), and the stretch before still sounds voiced 0.1 s (a syllable) or more after the
  recognizer starts the word, the word holds that stretch too and the boundary between the two words stays the
  recognizer's. A voiced stretch whose unvoiced lead (50 ms or more) runs into a voice that starts where the
  recognizer has no word is two sounds (a final s spliced onto a sound no word holds). A stretch that holds no
  word's end is a word's only where the recognizer places it: a voiced one that the word's recognizer span holds
  more than half of, or an unvoiced one of 50 ms or more (a fricative: a click, a tick or a stop's burst is
  shorter) that starts within 0.2 s of the stretch before (the final fricative the recognizer leaves out). Any
  other stretch belongs to no word and is listed. Level and band cannot tell a breath as loud as speech from a
  word's first syllable: one the recognizer's span of a word holds is taken as that word's start. Where a quiet of
  0.2 s or more (longer than any inside one word) parts a word's stretches, only that span gave it the ones beyond
  the quiet from its home (the stretch holding its recognizer end, or the last one ending within 0.2 s before it;
  with neither, the first voiced stretch the span gives it), and the edge standing on one of them (a knock, a tap, a
  note or the end of the word before, as likely as its own voice) keeps the sound's time, marked, with every
  stretch the word holds listed ("parted");
- a word starts where the first stretch it holds starts when that stretch starts with it, and ends where the last
  one ends when that stretch ends with it. Between two words inside one stretch of sound there is no pause to
  measure: the recognizer's time is kept ("joined"). A word no stretch holds keeps the recognizer's times
  ("no_sound"). An edge the sound puts further out than a recognizer errs (a start more than 0.2 s before the
  recognizer's, which starts a word late only by a weak first sound; an end more than 0.4 s after it, which
  leaves out at most a word's last sound, a long final s) is not the voice's alone: another sound touches it, or
  the track starts or ends in it. The recognizer's time is kept ("runs_on") and the stretch is listed;
- where a sound stays up under the voice (music or ambience: in a pause between the words, the first from the
  track's start and the last to its end, 0.03 s in from the words and the track's edges, its quietest 20 ms within
  20 dB of the speech level, as UNDER THE VOICE counts a pause that stays up, and also above -50 dBFS), in at least
  half the pauses between the recognizer's words or between the measured ones (also where there are only one or two
  pauses), it lies under the words too, and an edge of the sound may be its edge rather than the voice's (a beat
  touching a word, music running on after it, a bed ducked under the voice and back up in the pause, or cut 0.06 s
  after the voice stopped). So each edge measured on the sound is set against that sound on both sides of it. Beyond
  the edge, where the voice is absent, it is measured: the pause beyond the edge, from the first window clear of the
  edge's own out to the last clear of the next sound a word holds, or to the track's edge (a sound no word holds lies
  in it). Inside the edge, under the voice, it cannot be, and is taken at the level it holds in the pauses it stays up
  in (the median of their windows, in each band): a bed that falls beyond the edge, ducked or cut, still lies under
  the voice at that level. The edge stands where the voice stands out of both: within one window inside the edge, the
  voice band or the high band is at or above its threshold and 3 dB over both that level and the loudest window of
  the same band in the pause beyond (the voice holds at least as much power as that sound at its loudest); with less
  than a window of pause beyond, over that level alone. Any other edge keeps the recognizer's time ("bed"), so a loud
  bed unsettles only the edges it is as loud as. A pause whose quietest 20 ms lies within 3 dB of either line could
  lie on either side of it (starting the 20 ms blocks a few ms later moves it about so): where counting those pauses
  as staying up or as not gives different answers, whether a sound stays up is unsettled, the edges are set against it
  as if it does, and each edge kept for it alone is listed with the time the sound gives it ("bed_unsettled"), which
  the sound measures take as that word's too (held_spans), so a pause a hair over or under its line moves no time.
  What rises right at an edge over both (music swelling into a word or out of it, a beat, a click or an effect on a
  cut) level cannot tell from the voice: it is taken as the edge. The -50 dBFS is absolute: a quiet recording's own
  room noise, 10 to 20 dB under its voice and under -50 dBFS (phone recordings played back as they were made), is no
  bed here, and the same mix played 20 dB louder is one.
"""

import sys
from array import array

from .audio import (
    BAND_WINDOW_MS,
    BED_UP_DB,
    ONSET_BLOCK_S,
    WORD_EDGE_S,
    WORD_GAP_MIN_S,
    block_levels,
    block_of,
    mono_16k,
    speech_level,
    track_end,
)
from .media import run
from .sound import SR, Track
from .util import fmt_t

VOICE_HZ = (100, 4000)  # the voice band: above room rumble and a bed's bass, up to the vowels' formants
HIGH_HZ = 4000  # the high band: above the vowels' formants, where fricatives (s, sh, f) hold their energy ...
HIGH_SR = 48000  # ... up to 24 kHz: the high band is decoded at 48 kHz (an s holds much of its energy above 8 kHz)
WIN = SR // 100  # a window: 10 ms (a low voice's pitch period is about 12 ms at most; a window does not flicker)
STEP = SR // 1000  # windows every 1 ms
HALF_WIN_S = WIN / 2 / SR  # a window's time is its middle (at): a sound that starts inside it starts up to this after
DIGITAL_SILENCE_DB = -100  # below the 16-bit quantization noise (about -101 dBFS): digital silence, not a floor
FLOOR_SHARE = 0.05  # the floor: the level the quietest twentieth of the track's windows stays under
LOUD_SHARE = 0.10  # the loud level: the level a tenth of the windows inside the words exceed
QUIET_MIN_S = 0.020  # a quiet gap shorter than this is the voice's own flutter, not a pause or a closure
SOUND_MIN_S = 0.020  # a stretch of sound shorter than this is a click, not the voice
WEAK_DB = 20  # a voiced part whose peak is further than this under the speech level is not the voice (a breath)
WEAK_HIGH_DB = 5  # an unvoiced part further than this under the high band's loud level is not the voice
REACH_S = 0.2  # the longest silence inside one word (a stop closure)
SYLLABLE_S = 0.1  # a syllable's voiced part lasts at least this: voiced sound this far into a word is the word's
FRICATIVE_MIN_S = 0.05  # a fricative lasts at least this; a click, a tick or a stop's burst is shorter
MAX_LATE_START_S = 0.2  # a recognizer starts a word late by its weak first sound at most (a prevoiced stop)
MAX_SHORT_END_S = 0.4  # a recognizer ends a word early by its last sound at most (a long final s, 0.3 s)
BED_BLOCK = SR // 50  # UNDER THE VOICE's 20 ms blocks
BED_ABOVE_DBFS = -50  # a pause that stays up also lies above this (see the module's note on a bed)
BED_NEAR_DB = 3  # a pause whose quietest 20 ms lies this near either line (BED_UP_DB under the speech, BED_ABOVE_DBFS)
# could lie on either side of it: starting the 20 ms blocks 1 to 19 ms later (as cutting that much from the track's
# start does) moved it 1.4 dB in the median pause and 3 dB or less in 86 of 101 (the benchmark's ten videos and the two
# examples, between the recognizer's words and between the measured ones, pauses in digital silence left out)
STAND_OUT_DB = 3  # the voice stands out of a sound under it 3 dB over its loudest: at least as much power as it holds
STEADY_REACH_DB = 4  # a steady noise's 10 ms windows in the high band rise up to this over their floor (drawn white,
# pink and brown noise, 4 s at 16 and 48 kHz: 1.5 to 3.6 dB)

# how a word's edge was settled (a word's `by`): by the sound, on a sound only the recognizer's span gives the word
# (PARTED), or kept from the recognizer, and why (KEPT_WORDS)
SOUND, JOINED, BED, NO_SOUND, RUNS_ON = "sound", "joined", "bed", "no_sound", "runs_on"
PARTED = "parted"  # measured on a sound, but on one a quiet of REACH_S or more parts from the rest of the word


class HighTrack(Track):
    """A Track of the high band at HIGH_SR: its power summed in steps of 1 ms (48 samples)."""

    STEP = HIGH_SR // 1000


def band(video, end, af, rate=SR):
    """The first audio stream ended by `end` (audio.track_end) through the filter `af`, as mono 16-bit samples at
    `rate` (an array), or None when it does not decode."""
    r = run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-map", "0:a:0", "-af", (end + "," if end else "") + af]
        + ["-ac", "1", "-ar", str(rate), "-f", "s16le", "-"]
    )
    raw = r.stdout
    if r.returncode != 0 or len(raw) < 2 * rate // 100:
        return None
    s = array("h", raw[: len(raw) // 2 * 2])
    if sys.byteorder == "big":
        s.byteswap()
    return s


VOICE_AF = f"highpass=f={VOICE_HZ[0]},highpass=f={VOICE_HZ[0]},lowpass=f={VOICE_HZ[1]},lowpass=f={VOICE_HZ[1]}"
HIGH_AF = f"highpass=f={HIGH_HZ},highpass=f={HIGH_HZ}"


def window_levels(tr, n):
    """The level in dBFS of n windows of 10 ms every 1 ms of a Track (at its own rate)."""
    st = tr.STEP
    return [tr.level(k * st, k * st + 10 * st) for k in range(n)]


def at(k):
    """The time a window stands for: its middle."""
    return (k * STEP + WIN / 2) / SR


def quantile(vals, q):
    """The q-quantile of vals (sorted here), linearly interpolated; None for no values."""
    if not vals:
        return None
    v = sorted(vals)
    x = q * (len(v) - 1)
    i = int(x)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (x - i)


def inside_words(n, spans):
    """For each of n windows, whether its middle lies inside one of the (start, end) spans."""
    out = [False] * n
    for s, e in spans:
        k0 = max(0, int((s * SR - WIN / 2) / STEP + 1 - 1e-9))
        k1 = min(n - 1, int((e * SR - WIN / 2) / STEP))
        for k in range(k0, k1 + 1):
            out[k] = True
    return out


def stretches(V, H, tV, tH, weak_v, weak_h):
    """The stretches of sound: [k0, k1, voiced] in windows, voiced being (first, last) voiced window or None, each
    counted as the voice by the rules above (`weak_v`, `weak_h`: the level a peak must reach in the voice band and
    in the high band)."""
    n = len(V)
    snd = [V[k] >= tV or H[k] >= tH for k in range(n)]
    gap = round(QUIET_MIN_S * SR / STEP)
    k = 0
    while k < n:  # a quiet gap too short to be a pause, between two windows of sound, is sound
        if snd[k]:
            k += 1
            continue
        j = k
        while j < n and not snd[j]:
            j += 1
        if k > 0 and j < n and j - k < gap:
            snd[k:j] = [True] * (j - k)
        k = j
    out = []
    k = 0
    while k < n:
        if not snd[k]:
            k += 1
            continue
        j = k
        while j + 1 < n and snd[j + 1]:
            j += 1
        a, b, k = k, j, j + 1
        # voiced: sound in the voice band, which holds more of it than the band above 4 kHz (a vowel's spectrum
        # falls; a fricative's rises above 4 kHz)
        voiced = [i for i in range(a, b + 1) if V[i] >= tV and V[i] >= H[i]]
        if voiced:
            v0, v1 = voiced[0], voiced[-1]
            if max(V[v0 : v1 + 1]) < weak_v:
                continue
            # an unvoiced edge of a voiced stretch is the voice when it is as loud as the voice's fricatives
            a = a if v0 > a and max(H[a:v0]) >= weak_h else v0
            b = b if v1 < b and max(H[v1 + 1 : b + 1]) >= weak_h else v1
        elif max(H[a : b + 1]) < weak_h:
            continue
        if (b - a) * STEP / SR >= SOUND_MIN_S:
            out.append([a, b, (v0, v1) if voiced else None])
    return out


def fricative_edges(st, H, floor_h):
    """Each unvoiced edge of a stretch (an unvoiced stretch, or an unvoiced lead or tail of a voiced one) set where
    the fricative's own rise or fall is half done in dB, between the high band's floor and the fricative's peak: a
    fricative louder than the voice's loud level (a final s often is) crosses the track's halfway level late in its
    fall. The edge only moves inward."""
    out = []
    for a, b, v in st:
        lead = (a, b) if v is None else ((a, v[0] - 1) if v[0] > a else None)
        tail = (a, b) if v is None else ((v[1] + 1, b) if v[1] < b else None)
        if lead:
            half = (max(H[lead[0] : lead[1] + 1]) + floor_h) / 2
            a = next(k for k in range(lead[0], lead[1] + 1) if H[k] >= half)
        if tail:
            half = (max(H[tail[0] : tail[1] + 1]) + floor_h) / 2
            b = next(k for k in range(tail[1], tail[0] - 1, -1) if H[k] >= half)
        out.append([a, b, v])
    return out


def split_fricatives(st, spans):
    """A voiced stretch with an unvoiced lead or tail (a fricative: 50 ms or more) that the recognizer puts in another
    word than the voice is two sounds, split where the voice starts or stops: a lead that runs into a voice starting
    where the recognizer has no word (a word's final s spliced onto a sound no word holds), and a tail in which the
    recognizer starts a word and ends none, after a voice in which it ends one (the s of 'sports' run on from
    'weather', its p's closure after it)."""
    out = []
    for a, b, v in st:
        if v and (v[0] - a) * STEP / SR >= FRICATIVE_MIN_S - 1e-9 and not any(s <= at(v[0]) <= e for s, e in spans):
            out.append([a, v[0] - 1, None])
            a = v[0]
        if (
            v
            and (b - v[1]) * STEP / SR >= FRICATIVE_MIN_S - 1e-9
            and any(at(v[1]) < s <= at(b) for s, _ in spans)  # the recognizer starts a word in the tail, ends none
            and not any(at(v[1]) < e <= at(b) for _, e in spans)  # there, and ends one in the voice before it
            and any(at(a) < e <= at(v[1]) for _, e in spans)
        ):
            out += [[a, v[1], v], [v[1] + 1, b, None]]
        else:
            out.append([a, b, v])
    return out


def owners(st, spans, cuts=()):
    """Which word each stretch belongs to: {stretch index: [word indexes]} (see the module's doc). `cuts`: the
    spans [from, to] in which a hard cut of the picture falls (a jump cut splices the sound there too)."""
    return owners_and_homes(st, spans, cuts)[0]


def owners_and_homes(st, spans, cuts=()):
    """owners(), and each word's home: {word index: the stretch holding its recognizer end, or the last one ending
    within REACH_S before it; for a word with neither, the first stretch its recognizer span gives it}."""
    starts = [at(a) for a, _, _ in st]
    ends = [at(b) for _, b, _ in st]
    own, home = {}, {}
    for i, (_, e) in enumerate(spans):  # a word's home: the stretch holding its recognizer end, or the one before
        q = next((q for q in range(len(st)) if starts[q] < e <= ends[q] + 1e-9), None)
        if q is None:
            before = [q for q in range(len(st)) if ends[q] <= e + 1e-9 and e - ends[q] <= REACH_S]
            q = before[-1] if before else None
        if q is not None:
            own.setdefault(q, []).append(i)
            home[i] = q
    # a word whose first syllable the stretch before its home holds (a stop's closure splits the word): the quiet
    # between them is too short to be only a pause and holds no jump cut, and that stretch still sounds voiced a
    # syllable after the recognizer starts the word. The word holds it (and any stretch up to its home) with the
    # word before
    for i in range(len(spans) - 1):
        q, r = home.get(i), home.get(i + 1)
        if q is None or r is None or r <= q or st[q][2] is None or starts[q + 1] - ends[q] >= REACH_S:
            continue
        if any(c0 <= starts[q + 1] and ends[q] <= c1 for c0, c1 in cuts):  # the quiet holds a jump cut
            continue
        if at(st[q][2][1]) - spans[i + 1][0] >= SYLLABLE_S - 1e-9:
            own[q].append(i + 1)
            for p in range(q + 1, r):
                own[p] = [i + 1]

    def fits(q, i):
        """Whether stretch q can be part of word i: not across a neighbor's sound."""
        before = [home[j] for j in range(i) if j in home]
        after = [home[j] for j in range(i + 1, len(spans)) if j in home]
        if (before and before[-1] >= q) or (after and after[0] <= q):
            return False
        h = home.get(i)  # before its home, the word must start it; after it, end it
        return h is None or (q < h and own[h][0] == i) or (q > h and own[h][-1] == i)

    for q, (a, b, voiced) in enumerate(st):
        if q in own:
            continue
        if voiced:  # a voiced stretch the recognizer's span of a word holds more than half of
            half = (ends[q] - starts[q]) / 2
            i = next((i for i, (s, e) in enumerate(spans) if min(e, ends[q]) - max(s, starts[q]) > half), None)
            if i is not None and fits(q, i):
                own[q] = [i]
                home.setdefault(i, q)
            continue
        if (b - a) * STEP / SR < FRICATIVE_MIN_S - 1e-9:  # too short to be a fricative: a click, a tick, a burst
            continue
        # an unvoiced stretch in which the recognizer starts a word: that word's first sound (its first fricative)
        i = next((i for i, (s, _) in enumerate(spans) if starts[q] <= s <= ends[q] and home.get(i, q + 1) > q), None)
        if i is not None and fits(q, i):
            own[q] = [i]
        elif q > 0 and (q - 1) in own and starts[q] - ends[q - 1] <= REACH_S:  # the word's final fricative
            i = own[q - 1][-1]
            if fits(q, i):
                own[q] = [i]
    return own, home


def pause_beyond(st, own, k, side, n):
    """The windows where the voice is absent beyond its edge at window k (a word's first stretch's start, or its last
    one's end): from the first window clear of the edge's own window out to the last clear of the next sound a word
    holds (or to the track's edge), so a sound no word holds lies in it. (lo, hi); hi < lo when none remain."""
    w = WIN // STEP
    if side == "start":
        before = [b for q, (_, b, _) in enumerate(st) if q in own and b < k]
        return (max(before) + w if before else 0), k - w
    after = [a for q, (a, _, _) in enumerate(st) if q in own and a > k]
    return k + w, (min(after) - w if after else n - 1)


def stands_out(V, H, thr, bed, st, own, q, side, n):
    """Whether the voice stands out of the sound under it on both sides of the edge of stretch q on `side` ("start" or
    "end"): within one window inside the edge, the voice band or the high band is at or above its threshold,
    STAND_OUT_DB over the level that sound holds in the pauses it stays up in (`bed`, per band: what lies under the
    voice inside the edge, where it cannot be measured), and STAND_OUT_DB over the loudest window of the same band in
    the pause beyond the edge (pause_beyond), where the voice is absent, when that pause holds a window."""
    k = st[q][0 if side == "start" else 1]
    w = WIN // STEP
    lo, hi = pause_beyond(st, own, k, side, n)
    inner = range(k, min(n, k + w + 1)) if side == "start" else range(max(0, k - w), k + 1)
    for X, name in ((V, "voice"), (H, "high")):
        need = max(thr[name], bed[name] + STAND_OUT_DB)
        if hi - lo + 1 >= w:
            need = max(need, max(X[lo : hi + 1]) + STAND_OUT_DB)
        if any(X[j] >= need for j in inner):
            return True
    return False


def settle(tv, th, words, cuts=(), db=None):
    """The words' measured times: a list of (start, end, start_by, end_by) per word, and the record of the
    measurement (thresholds, levels, stretches assigned to no word, edges kept because the sound runs on, whether a
    sound stays up under the voice). tv, th: Tracks of the voice band (16 kHz) and the high band (HIGH_SR); words: the
    transcript's, with the recognizer's times; db: the whole track's 20 ms levels (BED_BLOCK), to tell whether a sound
    stays up under the voice (None: not told)."""
    n = min((tv.n - WIN) // STEP, (th.n - 10 * th.STEP) // th.STEP) + 1
    spans = [(w["start"], w["end"]) for w in words]
    rec = {"window_s": WIN / SR, "step_s": STEP / SR, "voice_band_hz": list(VOICE_HZ), "high_band_hz": HIGH_HZ}
    rec["high_band_to_hz"] = HIGH_SR // 2
    if n < 2:
        return [(s, e, NO_SOUND, NO_SOUND) for s, e in spans], {**rec, "state": "not_measured", "why": "too short"}
    V, H = window_levels(tv, n), window_levels(th, n)
    inw = inside_words(n, spans)
    th_db, floor, loud = {}, {}, {}
    for name, X in (("voice", V), ("high", H)):
        floor[name] = quantile([x for x in X if x > DIGITAL_SILENCE_DB], FLOOR_SHARE)
        loud[name] = quantile([x for x, i in zip(X, inw) if i and x > DIGITAL_SILENCE_DB], 1 - LOUD_SHARE)
        if floor[name] is None or loud[name] is None:
            why = "no sound inside the words above digital silence"
            return [(s, e, NO_SOUND, NO_SOUND) for s, e in spans], {**rec, "state": "not_measured", "why": why}
        th_db[name] = (floor[name] + loud[name]) / 2
    # the high band holds the voice only in its fricatives, short bursts, so its floor is what lies under the voice
    # there: a fricative stands out of it where it is STAND_OUT_DB over that sound's reach (the voice band's floor can
    # be the voice itself, in a track it fills)
    th_db["high"] = max(th_db["high"], floor["high"] + STEADY_REACH_DB + STAND_OUT_DB)
    sp = quantile([x for x, i in zip(V, inw) if i and x > DIGITAL_SILENCE_DB], 0.5)
    # an unvoiced sound is weak when it is weak against both the speech level and the high band's own loud level
    weak_h = min(sp - WEAK_DB, loud["high"] - WEAK_HIGH_DB)
    st = stretches(V, H, th_db["voice"], th_db["high"], sp - WEAK_DB, weak_h)
    st = fricative_edges(split_fricatives(st, spans), H, floor["high"])
    own, home = owners_and_homes(st, spans, cuts)
    dur = (n - 1) * STEP / SR + WIN / SR

    def start_t(q):
        return 0.0 if st[q][0] == 0 else at(st[q][0])

    def end_t(q):
        return dur if st[q][1] == n - 1 else at(st[q][1])

    held = {}  # word -> its stretches, in order
    for q in sorted(own):
        for i in own[q]:
            held.setdefault(i, []).append(q)
    out, runs_on, edge_q = [], [], []
    for i, (s, e) in enumerate(spans):
        qs = held.get(i)
        if not qs:
            out.append((s, e, NO_SOUND, NO_SOUND))
            edge_q.append((None, None))
            continue
        q0, q1 = qs[0], qs[-1]
        a, sa = s, JOINED
        if own[q0][0] == i:
            a, sa = start_t(q0), SOUND
            if a < s - MAX_LATE_START_S:  # sound before the word further out than a recognizer starts one late
                a, sa = s, RUNS_ON
                runs_on.append([i, "start", round(start_t(q0), 3), round(end_t(q0), 3)])
        b, sb = e, JOINED
        if own[q1][-1] == i:
            b, sb = end_t(q1), SOUND
            if b > e + MAX_SHORT_END_S:  # sound after the word further out than a recognizer ends one early
                b, sb = e, RUNS_ON
                runs_on.append([i, "end", round(start_t(q1), 3), round(end_t(q1), 3)])
        if b < a:  # a measured edge past the recognizer's other one: neither is trusted
            a, b, sa, sb = s, e, JOINED, JOINED
        out.append((a, b, sa, sb))
        edge_q.append((q0, q1))
    # a sound that stays up under the voice (music or ambience) lies under the words too: where it does, each edge
    # measured on the sound stands only where the voice stands out of it on both sides of the edge (stands_out), and the
    # others keep the recognizer's times. It stays up in a pause by UNDER THE VOICE's count (within 20 dB of the speech)
    # and above BED_ABOVE_DBFS, in at least half the pauses between the recognizer's words or between the measured ones,
    # also where there are only one or two pauses (a song over a beat leaves few); under the words it is taken at the
    # level it holds in the pauses it stays up in, per band (the median of their windows). Whether it stays up is
    # unsettled where a pause near its line decides it (bed_state): the edges are then set against it as if it does.
    # Each edge that keeps the recognizer's time for it is listed with the time the sound gives it (where it is
    # unsettled, bed_unsettled; where it stays up, bed_kept)
    under, found, state, bed, kept = [], [], "no", None, []
    if db is not None:
        measured = [{**w, "start": a, "end": b} for w, (a, b, _, _) in zip(words, out)]
        found = [bed_pauses(db, ws) for ws in (words, measured)]
        under = [{"pauses": len(ps), "stay_up": sum(1 for p in ps if p[3])} for ps in found]
        state = bed_state(found)
    if state != "no":
        # the pauses it stays up in, of the first word list in which half or more do (or, unsettled, could)
        ps = next((ps for ps in found if half(ps, lambda p: p[3])), None)
        ps = ps or next(ps for ps in found if half(ps, lambda p: p[2] > -BED_NEAR_DB))
        held_up = inside_words(n, [p[:2] for p in ps if p[3]] or [p[:2] for p in ps if p[2] > -BED_NEAR_DB])
        bed = {name: quantile([x for x, u in zip(X, held_up) if u], 0.5) for name, X in (("voice", V), ("high", H))}
        bed_in = [sum(1 for p in ps if p[3]), len(ps)]
    for i, ((a, b, sa, sb), (q0, q1)) in enumerate(zip(out, edge_q) if state != "no" else ()):
        s, e = spans[i]
        was = ((a, sa), (b, sb))
        if sa == SOUND and st[q0][0] > 0 and not stands_out(V, H, th_db, bed, st, own, q0, "start", n):
            a, sa = s, BED
        if sb == SOUND and st[q1][1] < n - 1 and not stands_out(V, H, th_db, bed, st, own, q1, "end", n):
            b, sb = e, BED
        # a measured edge past the other one, kept: neither is trusted, the measured one for the sound under it
        if b < a:
            a, b = s, e
            sa, sb = (BED if sa == SOUND else sa), (BED if sb == SOUND else sb)
        out[i] = (a, b, sa, sb)
        kept += [[i, side, round(t, 3)] for side, (t, by), now in zip(("start", "end"), was, (sa, sb)) if by != now]
    # a word whose stretches a quiet of REACH_S or more parts (longer than any silence inside one word) is not one
    # voice: only its recognizer span gave it the stretches beyond that quiet from its home (owners_and_homes), and the
    # edge standing on one of them can be a knock, a tap, a note or the end of the word before rather than its voice.
    # Its time stays the stretch's; it is marked, and the word's stretches are listed ("parted")
    parted = []
    for i, (a, b, sa, sb) in enumerate(out):
        qs = held.get(i) or []
        cut = [j for j in range(1, len(qs)) if at(st[qs[j]][0]) - at(st[qs[j - 1]][1]) >= REACH_S - 1e-9]
        if not cut or i not in home:
            continue
        at_home = sum(1 for j in cut if qs[j] <= home[i])  # the group holding the home: 0 is the first
        sides = [
            side
            for side, by, far in (("start", sa, at_home > 0), ("end", sb, at_home < len(cut)))
            if far and by == SOUND
        ]
        sounds = [[round(start_t(q), 3), round(end_t(q), 3), "voiced" if st[q][2] else "unvoiced"] for q in qs]
        for side in sides:
            parted.append([i, side, sounds])
        out[i] = (a, b, PARTED if "start" in sides else sa, PARTED if "end" in sides else sb)
    rec.update(
        {
            "state": "measured",
            "floor_db": {k: round(v, 1) for k, v in floor.items()},
            "loud_db": {k: round(v, 1) for k, v in loud.items()},
            "threshold_db": {k: round(v, 1) for k, v in th_db.items()},
            "speech_db": round(sp, 1),
            "weak_below_db": {"voice": round(sp - WEAK_DB, 1), "high": round(weak_h, 1)},
            "no_word": [
                [round(start_t(q), 3), round(end_t(q), 3), "voiced" if st[q][2] else "unvoiced"]
                for q in range(len(st))
                if q not in own
            ],
            "runs_on": runs_on,
        }
    )
    if db is not None:
        rec["under_voice"] = under
        rec["bed_under_voice"] = state != "no"
    if state != "no":
        rec["bed_in"] = bed_in
        rec["bed_level_db"] = {k: round(v, 1) for k, v in bed.items()}
    if state == "unsettled":
        rec["bed_unsettled"] = {
            "near_db": BED_NEAR_DB,
            "near": [sum(1 for p in ps if -BED_NEAR_DB < p[2] < BED_NEAR_DB) for ps in found],
            "nearest_db": [round(min((p[2] for p in ps), key=abs), 1) if ps else None for ps in found],
            "edges": kept,
        }
    if state == "yes" and kept:
        rec["bed_kept"] = kept
    if parted:
        rec["parted"] = parted
    return out, rec


def measure_voice(video, words, tmeta=None, cuts=(), frame_s=0.0):
    """Measure the words' times on the sound and set them in place: each word's `start` and `end` become the
    measured ones, `rec` keeps the recognizer's [start, end] and `by` says how each edge was settled ([start_by,
    end_by]: SOUND, PARTED, or a key of KEPT_WORDS). The transcriber's lines (tmeta["lines"]) take their words' first
    start and last end, keeping the recognizer's segment times as `rec`. `cuts`: the times of the picture's hard
    cuts, each known to a frame (`frame_s`). Returns the record for index.json."""
    end = track_end(video)
    full = mono_16k(video, end)
    tv = band(video, end, VOICE_AF) if full is not None else None
    th = band(video, end, HIGH_AF, HIGH_SR) if tv is not None else None
    if th is None:
        return {"state": "not_measured", "why": "the audio track did not decode"}
    for w in words:
        w["rec"] = [w["start"], w["end"]]
    cut_spans = [(t - frame_s, t + frame_s) for t in cuts]
    times, rec = settle(Track(tv), HighTrack(th), words, cut_spans, block_levels(full, BED_BLOCK))
    for w, (a, b, sa, sb) in zip(words, times):
        w["start"], w["end"], w["by"] = round(a, 3), round(b, 3), [sa, sb]
    for ln in (tmeta or {}).get("lines", []):
        ws = [w for w in words if w["seg"] == ln["i"]]
        if ws:
            ln["rec"] = [ln["start"], ln["end"]]
            ln["start"], ln["end"] = ws[0]["start"], ws[-1]["end"]
    return rec


def held_spans(words, vr):
    """The words as the sound measures set what they find against them: a moment lies under a word where the
    recognizer's span of it or the measured one holds it, and between words only where neither does. The measured span
    of an edge kept from the recognizer only because whether a sound stays up under the voice is unsettled is the
    time the sound gives it (vr["bed_unsettled"]): so whether the count falls one way or the other moves nothing the
    sound measures find."""
    alt = {(i, side): t for i, side, t in ((vr or {}).get("bed_unsettled") or {}).get("edges", [])}
    return [
        {
            **w,
            "start": min(w["start"], w["rec"][0], alt.get((i, "start"), w["start"])),
            "end": max(w["end"], w["rec"][1], alt.get((i, "end"), w["end"])),
        }
        if "rec" in w
        else w
        for i, w in enumerate(words)
    ]


def bed_pauses(db, words):
    """The pauses between `words` (the first from the track's start, the last to its end), each WORD_EDGE_S in from the
    words and the track's edges and kept when WORD_GAP_MIN_S or more remain, and whether a sound stays up in each: the
    quietest of the 20 ms blocks `db` from the one starting nearest the pause's start to the one nearest its end lies
    within BED_UP_DB of the speech level (the median block inside the words) and above BED_ABOVE_DBFS. [(start, end, how
    far in dB that quietest block lies over the nearer of the two lines (under it: negative), whether it stays up)]."""
    sp = speech_level(db, words)
    dur = len(db) * BED_BLOCK / SR
    spans = [(-1.0, 0.0)] + sorted((w["start"], w["end"]) for w in words) + [(dur, dur + 1)]
    out = []
    end = 0.0
    for (_, a1), (b0, _) in zip(spans, spans[1:]):
        end = max(end, a1)
        g0, g1 = end + WORD_EDGE_S, b0 - WORD_EDGE_S
        v = db[block_of(db, g0) : block_of(db, g1)]
        if sp is not None and g1 - g0 >= WORD_GAP_MIN_S and v:
            q = min(v)
            out.append(
                (g0, g1, min(q - (sp - BED_UP_DB), q - BED_ABOVE_DBFS), q >= sp - BED_UP_DB and q > BED_ABOVE_DBFS)
            )
    return out


def half(pauses, keep):
    """Whether `keep` holds for half or more of the pauses (none: no)."""
    return bool(pauses) and 2 * sum(1 for p in pauses if keep(p)) >= len(pauses)


def bed_state(found):
    """Whether a sound stays up under the voice, from the pauses (bed_pauses) between the recognizer's words and between
    the measured ones: "yes" where, in either list, half or more stay up BED_NEAR_DB or more over their line; "no" where
    in neither could half stay up, those within BED_NEAR_DB under it counted as staying up; else "unsettled" (a pause
    near its line could carry the count either way)."""
    if any(half(ps, lambda p: p[2] >= BED_NEAR_DB) for ps in found):
        return "yes"
    if any(half(ps, lambda p: p[2] > -BED_NEAR_DB) for ps in found):
        return "unsettled"
    return "no"


def edge_counts(words, lines):
    """How the transcriber's lines' edges were settled: {by: count} over each line's first start and last end."""
    out = {}
    for ln in lines:
        ws = [w for w in words if w.get("seg") == ln["i"]]
        if ws and "by" in ws[0]:
            for by in (ws[0]["by"][0], ws[-1]["by"][1]):
                out[by] = out.get(by, 0) + 1
    return out


KEPT_WORDS = {
    JOINED: "the level does not fall between the words",
    RUNS_ON: "the sound runs on further than a recognizer errs: another sound touches the voice",
    BED: "the voice does not stand out of the sound under it there",
    NO_SOUND: "no stretch of the voice holds the word",
}


def voice_lines(ix):
    """The scan summary's lines on how the speech times were measured."""
    vr = ix.get("voice")
    if not vr:
        return []
    if vr.get("state") != "measured":
        return [f"speech times: the recognizer's, not measured on the sound ({vr.get('why') or vr.get('state')})"]
    tm = ix.get("transcript_meta") or {}
    words = ix.get("_words") or []
    n = edge_counts(words, tm.get("lines", []))
    kept = [f"{n[k]} the recognizer's ({KEPT_WORDS[k]})" for k in KEPT_WORDS if n.get(k)]
    if n.get(PARTED):
        kept.append(f"{n[PARTED]} on a sound a quiet of {REACH_S} s or more parts from the rest of the word")
    L = [
        f"speech times measured on the sound: a word starts where the voice rises out of the quiet before it and "
        f"ends where it falls back into the quiet after it (10 ms windows of the band {VOICE_HZ[0]} Hz-"
        f"{VOICE_HZ[1] // 1000} kHz and of the band {HIGH_HZ // 1000}-{HIGH_SR // 2000} kHz, each at the level "
        f"halfway in dB between its floor and the speech's loud level, the high band's at least "
        f"{STEADY_REACH_DB + STAND_OUT_DB} dB over its floor, {vr['threshold_db']['voice']:.0f} and "
        f"{vr['threshold_db']['high']:.0f} dB); the recognizer's own times are kept in index.json. A breath, a beat "
        f"or a click just before or after a word's voice, inside the span the recognizer gives the word or touching "
        f"the voice, reads as the word's start or end. Edges of the lines' first and last words: {n.get(SOUND, 0)} of "
        f"{sum(n.values())} measured" + (f"; {', '.join(kept)}" if kept else "")
    ]
    if vr.get("bed_under_voice"):
        k, m = vr.get("bed_in") or [0, 0]
        lv = vr.get("bed_level_db") or {}
        un = vr.get("bed_unsettled")
        if un:
            lists = ("between the recognizer's words", "between the measured ones")
            counts = " and ".join(f"{u['stay_up']} of {u['pauses']} {of}" for u, of in zip(vr["under_voice"], lists))
            near = " and ".join(str(c) for c in un["near"])
            nearest = " and ".join(
                f"{abs(x):.1f} dB {'over' if x >= 0 else 'under'} it" for x in un["nearest_db"] if x is not None
            )
            first = (
                f"  UNSETTLED whether a sound stays up under the voice: it does where a pause's quietest 20 ms lies "
                f"within {BED_UP_DB} dB of the speech and above {BED_ABOVE_DBFS} dBFS in half the pauses or more, and "
                f"it does so in {counts}, but {near} of those pauses lie within {un['near_db']} dB of that line (the "
                f"nearest {nearest}), as far as a pause's quietest 20 ms moves when the track starts a few ms later, "
                f"so the count could fall either way. The edges are set against the sound as if it stays up"
            )
        else:
            first = (
                f"  a sound stays up under the voice (its quietest 20 ms within {BED_UP_DB} dB of the speech and above "
                f"{BED_ABOVE_DBFS} dBFS) in {k} of {m} pause(s) between the words, so it lies under the words too"
            )
        L.append(
            first + ": an edge "
            f"measured on the sound stands only where the voice stands out of it on both sides of the edge, within one "
            f"10 ms window inside the edge {STAND_OUT_DB} dB (twice the power) over the loudest window of the pause "
            f"beyond it and over the level that sound holds in the pauses it stays up in ({lv.get('voice', 0):.0f} and "
            f"{lv.get('high', 0):.0f} dB in the two bands), in a band at or above its threshold; every other edge is "
            f"the recognizer's, marked ~ (where one matters, measure it yourself). What rises right at an edge over "
            f"both (music swelling into or out of a word, a beat, a click or an effect on a cut) is taken as the "
            f"voice's edge, unmarked"
        )
        if un:
            L.append(
                "  edges kept from the recognizer only because of it, each with the time the sound gives it, which "
                "holds if nothing lies under the voice there (where one matters, judge it on frames): "
                + (given_times(words, un["edges"]) or "none")
            )
        elif vr.get("bed_kept"):
            L.append(
                "  edges kept from the recognizer for the sound under the voice, each with the time the sound gives "
                "it, which bounds nothing: the sound stays up under the voice there, so the voice can lie further in "
                "than that time (where one matters, judge it on frames): " + given_times(words, vr["bed_kept"])
            )
    if vr.get("runs_on"):
        shown = ", ".join(
            f"{words[i]['word'] if i < len(words) else i} {side} (the sound runs {fmt_t(a)}–{fmt_t(b)} s)"
            for i, side, a, b in vr["runs_on"][:8]
        )
        more = f" (+{len(vr['runs_on']) - 8} in index.json)" if len(vr["runs_on"]) > 8 else ""
        L.append(
            f"  edges kept from the recognizer because the sound runs on past them (music, an effect or a click "
            f"touching the voice, or the track's start or end: look on frames): {shown}{more}"
        )
    if vr.get("parted"):
        shown = ", ".join(
            f"{words[i]['word'] if i < len(words) else i} {side} "
            f"{fmt_t(sounds[0][0] if side == 'start' else sounds[-1][1])} s (its sounds "
            + ", ".join(f"{fmt_t(a)}–{fmt_t(b)} s {k}" for a, b, k in sounds)
            + ")"
            for i, side, sounds in vr["parted"][:8]
        )
        more = f" (+{len(vr['parted']) - 8} in index.json)" if len(vr["parted"]) > 8 else ""
        L.append(
            f"  edges on a sound that a quiet of {REACH_S} s or more (longer than any inside one word) parts from the "
            f"rest of the word: only the recognizer's span gives the word that sound, which can be a knock, a tap, a "
            f"note or the end of the word before rather than its voice (look on frames; its voice is one of the word's "
            f"sounds): {shown}{more}"
        )
    if vr["no_word"]:
        shown = ", ".join(f"{fmt_t(a)}–{fmt_t(b)} s {k}" for a, b, k in vr["no_word"][:8])
        more = f" (+{len(vr['no_word']) - 8} in index.json)" if len(vr["no_word"]) > 8 else ""
        L.append(
            f"  sound held by no word (a breath, a hum, a click or a stop's burst, a beat, an effect, or words the "
            f"transcript does not have: look before naming it): {shown}{more}"
        )
    return L


def given_times(words, edges):
    """Edges kept from the recognizer, [[word index, side, the time the sound gives it], ...], as the summary lists
    them: "Hello start 0.480 s (~0.300)", the first 8."""
    shown = ", ".join(
        f"{words[i]['word'] if i < len(words) else i} {side} {fmt_t(t)} s"
        + (f" (~{fmt_t(words[i][side])})" if i < len(words) else "")
        for i, side, t in edges[:8]
    )
    return shown + (f" (+{len(edges) - 8} in index.json)" if len(edges) > 8 else "")


def word_mark(w, side):
    """'~' for an edge the sound did not settle on the voice: kept from the recognizer (between two words with no
    quiet between them, where the voice does not stand out of a sound under it, where a sound runs on past the
    recognizer's reach, where no stretch of the voice holds the word, or with the voice not measured at all), or on a
    sound a quiet of REACH_S or more parts from the rest of the word (PARTED); '' for one measured on the voice."""
    by = (w.get("by") or [None, None])[0 if side == "start" else 1]
    return "" if by == SOUND else "~"


def sound_note(vr, words, w, side, show=lambda t: f"{t:.2f}", audio=None):
    """What the sound gives a '~' edge of word w (one of `words`, index.json's _words, or a line's word taken from
    it), after its time: " (sound 0.71)" for an edge kept from the recognizer only for a sound under the voice
    (bed_kept, bed_unsettled), with what that time falls on where it falls on a rise or band peak the scan lists with
    no word under it (audio: index.json's; sounds_at), " (sound 0.71: on the rise 0.66–0.74 s (low +23), with no word
    under it)"; " (sounds 0.71–1.01, 1.64–1.82)" for one on a sound a quiet parts from the rest of the word, every
    sound the word holds (parted); '' otherwise."""
    vr = vr or {}
    if not word_mark(w, side) or not (vr.get("parted") or vr.get("bed_kept") or vr.get("bed_unsettled")):
        return ""
    i = next(
        (k for k, x in enumerate(words) if x is w or all(x.get(f) == w.get(f) for f in ("word", "start", "end"))),
        None,
    )
    for j, s, sounds in vr.get("parted") or []:
        if (j, s) == (i, side):
            return " (sounds " + ", ".join(f"{show(a)}–{show(b)}" for a, b, _ in sounds) + ")"
    t = kept_time(vr, i, side)
    if t is None:
        return ""
    on = sounds_at(audio, t)
    return f" (sound {show(t)}" + (f": {on}" if on else "") + ")"


def kept_time(vr, i, side):
    """The time the sound gives the edge `side` of word i where it was kept from the recognizer only for a sound under
    the voice (vr: the voice record's bed_kept or bed_unsettled), or None."""
    for j, s, t in (vr.get("bed_kept") or []) + ((vr.get("bed_unsettled") or {}).get("edges") or []):
        if (j, s) == (i, side):
            return t
    return None


def sounds_at(audio, t):
    """The rises and band peaks the scan lists with no word under them (audio: index.json's) that time t falls on, in
    words, "on the rise 15.85–15.96 s (low +23), with no word under it", or ''. A rise covers its climb, from the 10 ms
    step it is timed at to the end of its loudest 10 ms (until_t), printed so; as t is a window's middle (at), it can
    lie up to HALF_WIN_S before the onset its window holds, so a rise is taken from that much before its step. A band's
    peak covers the window its level is taken over (BAND_WINDOW_MS, ending with its 10 ms step). Neither says whether
    it is the voice: a voice's own onset can be a rise with no recognized word under it."""
    on = []
    for e in (audio or {}).get("events") or []:
        if e["type"] != "cliff_rise" or e["during_speech"]:
            continue
        a, b = e["t"], max(e["t"], e.get("until_t") or e["t"]) + ONSET_BLOCK_S
        if a - HALF_WIN_S - 1e-9 <= t <= b + 1e-9:
            bands = ", ".join(f"{k} {v[0]:+.0f}" for k, v in e["bands"].items())
            on.append(f"the rise {a:.2f}–{b:.2f} s ({bands})")
    for band, peaks in ((audio or {}).get("band_peaks") or {}).items():
        for p, _, under in peaks:
            if not under and p + ONSET_BLOCK_S - BAND_WINDOW_MS[band] / 1000 - 1e-9 <= t <= p + ONSET_BLOCK_S + 1e-9:
                on.append(f"the {band} band's peak at {p:.2f} s")
    if not on:
        return ""
    listed = on[0] if len(on) == 1 else ", ".join(on[:-1]) + " and " + on[-1]
    return f"on {listed}, with no word under {'it' if len(on) == 1 else 'them'}"
