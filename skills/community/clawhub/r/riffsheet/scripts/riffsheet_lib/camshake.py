"""How far a shot's path strays from its smooth course (its shake), with a frame-rate cadence measured and taken
out first: a picture made at one frame rate and shown at another moves on unevenly but regularly.
"""

import cmath
import math
import statistics

from .campath import CHANNELS, EDGE, SMOOTH_S, runs_of

# a frame-rate cadence: a picture made at one frame rate and shown at another moves on unevenly but regularly, one
# step in each period longer or shorter than the others (a frame left out, or shown twice), the period a whole number
# of frames or between two (the two rates in no whole ratio). Each step is compared with the typical step around it
# (the median of the 9 around it) where that moves the picture MEASURABLE_STEP or more (share of the frame), and a
# period and a phase are looked for whose steps stand apart from the others in size
MEASURABLE_STEP = 0.001
CADENCE_PERIODS = (2.0, 6.0)  # the periods looked for, in frames: the common changes of rate repeat every 2 frames
# (30 shown at 60) to every 6 (25 shown at 30)
CADENCE_DRIFT = 1.0  # periods are tried so close together that, over the shot's steps, the frames they pick drift
# by at most this many frames from one period to the next
CADENCE_CHANCE = 0.001  # a cadence is found when steps with no cadence would stand apart as far, at some period and
# phase, at most this likely (each period and phase counted: a bound)
CADENCE_PERIOD_CHANCE = 0.05  # once a cadence is found, its period is the shortest its steps repeat over: steps one
# period apart that differ at most this likely by chance do not repeat (a choice among a few periods, not a finding: on
# a real walking shot the steps of a period of 2 differ every other period at z 3.1 to 3.8 by every entrance, the
# pattern every 4 frames that the frame differences show)
CADENCE_TOP = 6  # the periods tried are those of this many highest peaks of the steps' spectrum over the whole shot
# (and the periods each is a harmonic of), each found again as closely as all the steps need
CADENCE_LAGS = int(2 * CADENCE_PERIODS[1])  # the chance allows for the steps' own correlation up to this many frames
# apart (twice the longest period looked for, weighed down linearly with the lag): a picture that jitters about its
# course makes each step pull against the next, and jitter smoothed over a few frames moves steps a few frames apart
# together. On 8,000 drawn smooth-jitter pans with no cadence, allowing for 2 frames only found one at a chance of 0.01
# or under on 78; allowing for 12, on 34


def _quad_dev(t, v, m, h):
    """How far v[m] lies from the quadratic in t fitted (least squares) to v[m-h .. m+h] (with t evenly spaced,
    Savitzky-Golay's center weights), or None where the times do not fix a quadratic."""
    S = [0.0] * 5
    B = [0.0] * 3
    for k in range(m - h, m + h + 1):
        x, q = t[k] - t[m], 1.0
        for e in range(5):
            S[e] += q
            if e < 3:
                B[e] += q * v[k]
            q *= x

    def det(a, b, c):  # of the 3 x 3 matrix with columns a, b, c
        x = a[0] * (b[1] * c[2] - b[2] * c[1]) - b[0] * (a[1] * c[2] - a[2] * c[1])
        return x + c[0] * (a[1] * b[2] - a[2] * b[1])

    D = det(S[0:3], S[1:4], S[2:5])
    if abs(D) <= 1e-9 * S[0] * S[2] * S[4]:
        return None
    return v[m] - det(B, S[1:4], S[2:5]) / D


def step_ratios(ch, r0, r1):
    """Each step of a run of fitted steps (path indices r0 .. r1 of the channels ch) against the typical step around
    it (the median of the 9 steps around it, across, down and EDGE times the scale's log, each on its own): {step: the
    step's length along the typical step, in typical steps}, for the steps whose typical step moves the picture
    MEASURABLE_STEP or more."""
    x, y, z = ch["x"], ch["y"], ch["z"]
    V = [(x[i + 1] - x[i], y[i + 1] - y[i], EDGE * (z[i + 1] - z[i])) for i in range(r0, r1)]
    out = {}
    for k in range(len(V)):
        typ = [statistics.median(c) for c in zip(*V[max(0, k - 4) : k + 5])]
        LL = sum(c * c for c in typ)
        if LL >= MEASURABLE_STEP**2:
            out[r0 + k] = sum(x * t for x, t in zip(V[k], typ)) / LL
    return out


def _ranks(vals):
    """Each value's rank among them, from 1, ties sharing their mean rank."""
    order = sorted(range(len(vals)), key=lambda k: vals[k])
    rank = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        for q in range(i, j + 1):
            rank[order[q]] = (i + j) / 2 + 1
        i = j + 1
    return rank


def _classes(keys, rank, P0, P1, span):
    """The phase classes of the steps (path indices `keys`, their ranks `rank`) for each period from P0 to P1, tried so
    close that over `span` frames the steps they pick drift by at most CADENCE_DRIFT frames from one period to the
    next, and each phase: the steps within a frame of the phase in each period, by the rank-sum test against the
    others (Mann-Whitney's z, the steps taken as independent). Returns the class that stands apart most, as (z, period,
    phase), or None."""
    n = len(keys)
    best = None
    P = P0
    while P <= P1 + 1e-9:
        pos = sorted(((i - keys[0]) % P, r) for i, r in zip(keys, rank))
        xs = [x for x, _ in pos] + [x + P for x, _ in pos]
        cum = [0.0]
        for _, r in pos + pos:
            cum.append(cum[-1] + r)
        hi = 0
        for lo in range(n):
            if lo and xs[lo] - xs[lo - 1] < 1e-9:
                continue  # the steps at one phase are picked together
            hi = max(hi, lo)
            while hi < lo + n and xs[hi] < xs[lo] + 1 - 1e-9:
                hi += 1
            n1 = hi - lo
            if n1 < 2 or n - n1 < 2:
                continue
            z = (cum[hi] - cum[lo] - n1 * (n1 + 1) / 2 - n1 * (n - n1) / 2) / math.sqrt(n1 * (n - n1) * (n + 1) / 12)
            if best is None or abs(z) > abs(best[0]):
                best = (z, P, (keys[0] + xs[lo]) % P)
        P += CADENCE_DRIFT * P / span
    return best


def _fft(a):
    """The discrete Fourier transform of the list a of complex numbers (its length a power of 2), in place."""
    n = len(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    m = 2
    while m <= n:
        h = m // 2
        ws = [cmath.exp(-2j * math.pi * t / m) for t in range(h)]
        for k in range(0, n, m):
            for t in range(h):
                u, v = a[k + t], a[k + t + h] * ws[t]
                a[k + t], a[k + t + h] = u + v, u - v
        m <<= 1
    return a


def _proposals(keys, rank, top):
    """The periods worth trying, from all the steps: the `top` highest peaks of the spectrum of their ranks (path
    indices `keys`; sampled twice as finely as the steps' span) between one cycle in CADENCE_PERIODS' longest period
    and one in 2 frames, each with the periods it is the second or third harmonic of, up to the longest."""
    P0, P1 = CADENCE_PERIODS
    k0, span = keys[0], keys[-1] - keys[0] + 1
    mu = sum(rank) / len(rank)
    N = 1
    while N < 2 * span:
        N *= 2
    a = [0j] * N
    for i, r in zip(keys, rank):
        a[i - k0] = complex(r - mu)
    power = [abs(v) ** 2 for v in _fft(a)[: N // 2 + 1]]
    lo = int(math.ceil(N / P1))
    peaks = [q for q in range(lo, N // 2 + 1) if power[q] >= power[q - 1] and (q == N // 2 or power[q] >= power[q + 1])]
    out = []
    for q in sorted(peaks, key=lambda q: -power[q])[:top]:
        for m in (1, 2, 3):
            P = m * N / q
            if P0 - 1e-9 <= P <= P1 + 1e-9 and all(abs(P - x) > 1e-6 for x in out):
                out.append(P)
    return out


def _z(keys, rank, member, groups=None):
    """The rank-sum z of the steps `member` picks (path indices `keys`, their ranks `rank`) against the others,
    allowing for the steps' own correlation: its variance is that of independent steps or, when larger, that of steps
    correlated as the ranks are with each other up to CADENCE_LAGS frames apart (each lag weighed down linearly, so the
    variance stays positive), once the pattern being tested is
    taken out: what is left of each rank after the mean of its group (`groups`, each step's: by default the two the
    test sets against each other; for a cadence, each frame of its period, so the rest of its pattern is not taken
    for correlation)."""
    n = len(keys)
    n1 = sum(member)
    n2 = n - n1
    if n1 < 2 or n2 < 2:
        return 0.0
    groups = member if groups is None else groups
    sums = {}
    for r, g in zip(rank, groups):
        t = sums.setdefault(g, [0.0, 0])
        t[0] += r
        t[1] += 1
    e = [r - sums[g][0] / sums[g][1] for r, g in zip(rank, groups)]
    w = [n2 / n if x else -n1 / n for x in member]
    at = {k: q for q, k in enumerate(keys)}
    g0 = sum(v * v for v in e)
    var = 1.0
    if g0 > 0:
        cw0 = sum(v * v for v in w)
        for h in range(1, CADENCE_LAGS + 1):
            pairs = [(q, at[k + h]) for q, k in enumerate(keys) if k + h in at]
            ce = sum(e[p] * e[q] for p, q in pairs) / g0
            var += 2 * (1 - h / (CADENCE_LAGS + 1)) * ce * sum(w[p] * w[q] for p, q in pairs) / cw0
    d = sum(r for r, x in zip(rank, member) if x) - n1 * (n + 1) / 2
    return d / math.sqrt(n1 * n2 * (n + 1) / 12 * max(1.0, var))


def _tail(z):
    return 1 - statistics.NormalDist().cdf(abs(z))


def _repeats(keys, vals, Q, phase, m):
    """Whether the steps repeat every Q frames over m * Q: at each phase of Q (the steps within a frame of `phase`,
    and the others), the m groups they make at period m * Q are alike: none of them, against the others of its phase
    (_z), stands apart at a chance of at most CADENCE_PERIOD_CHANCE (twice the normal tail for each group tried)."""
    tries, z = 0, 0.0
    for mine in (True, False):
        group = [(i, v) for i, v in zip(keys, vals) if ((i - phase) % Q < 1 - 1e-9) == mine]
        gk = [i for i, _ in group]
        rank = _ranks([v for _, v in group])
        for j in range(m):
            tries += 1
            z = max(z, abs(_z(gk, rank, [int((i - phase) % (m * Q) // Q) == j for i in gk])))
    return 2 * tries * _tail(z) > CADENCE_PERIOD_CHANCE


def _period(keys, vals, P, phase):
    """The period a cadence found at P (its phase `phase`) repeats over, the same whichever of its steps stood apart
    most: P / m (m 2 or 3, down to CADENCE_PERIODS' shortest) when the steps repeat every P / m frames, else m * P (up
    to CADENCE_PERIODS' longest) when they do not repeat every P frames, else P (_repeats)."""
    lo, hi = CADENCE_PERIODS
    for m in (2, 3):
        if P / m >= lo - 1e-9 and _repeats(keys, vals, P / m, phase, m):
            return P / m
    for m in (2, 3):
        if m * P <= hi + 1e-9 and not _repeats(keys, vals, P, phase, m):
            return m * P
    return P


def cadence(ch, runs):
    """A frame-rate cadence in the runs of fitted steps: a picture made at one frame rate and shown at another moves
    on unevenly but regularly, one step in each period (a whole or a broken number of frames) longer or shorter than
    the others. Of the measurable steps (step_ratios), the periods the spectrum of their ranks over the whole shot
    proposes (_proposals) are each tried as closely as all the steps need, every phase (_classes); each period's class
    that stands apart most is taken again allowing for the steps' own correlation (_z), and the one that stands apart
    most is the cadence when the chance of a class standing apart as far is at most CADENCE_CHANCE: twice the normal
    tail at that z for each class a search of every period and phase over all the steps could try (a bound: the
    classes overlap). Its period is the one its steps repeat over (_period: the same frames give the same period
    whichever of their steps stand apart most), kept when its own class's chance is at most CADENCE_CHANCE too; the
    chance given is that class's. Returns {period (frames), ratio (the median of its steps against the others'), steps
    (how many of them are measured), measured (steps measured), chance} with `phase` and `pick` (whether a path index
    is one of its steps), or None."""
    ratios = {}
    for r0, r1 in runs:
        ratios.update(step_ratios(ch, r0, r1))
    keys = sorted(ratios)
    n = len(keys)
    if n < 4:
        return None
    vals = [ratios[i] for i in keys]
    rank = _ranks(vals)
    P0, P1 = CADENCE_PERIODS
    span = keys[-1] - keys[0] + 1
    classes = n * (math.log(P1 / P0) / math.log(1 + CADENCE_DRIFT / span) + 1)

    def best(P):  # near the period P (as closely as all the steps need), the class that stands apart most: its z
        # with the allowance (_z), its period and phase
        found = _classes(keys, rank, max(P0, P - P * P / span), min(P1, P + P * P / span), span)
        if found:
            _, P, ph = found
            return _z(keys, rank, [(i - ph) % P < 1 - 1e-9 for i in keys], [int((i - ph) % P) for i in keys]), P, ph

    def chance(z):  # twice the normal tail at z for each class a search of every period and phase could try
        return min(1.0, 2 * classes * _tail(z))

    tried = [c for c in map(best, _proposals(keys, rank, CADENCE_TOP)) if c]
    z, P, phase = max(tried, key=lambda c: abs(c[0]), default=(0.0, 0, 0))
    if not tried or chance(z) > CADENCE_CHANCE:
        return None
    other = _period(keys, vals, P, phase)
    if other != P:  # the steps repeat over another period: near it, the class that stands apart most, when found
        got = best(other)
        if got and chance(got[0]) <= CADENCE_CHANCE:
            z, P, phase = got

    def pick(i):
        return (i - phase) % P < 1 - 1e-9

    odd = [v for i, v in zip(keys, vals) if pick(i)]
    rest = [v for i, v in zip(keys, vals) if not pick(i)]
    return {
        "period": round(P, 3),
        "ratio": round(max(0.0, statistics.median(odd) / statistics.median(rest)), 2),
        "steps": len(odd),
        "measured": n,
        "chance": float(f"{chance(z):.2g}"),
        "phase": phase,
        "pick": pick,
    }


def shake_of(ch, known, dt):
    """How far the path strays from its smooth course (a quadratic in time fitted over SMOOTH_S around each frame,
    which follows a move's easing), only where every step around the frame is fitted, as a robust spread (1.4826 x
    the median deviation, so a short burst such as a whip or the start of a fast zoom does not count): the place (a
    share of the frame) and the size (the scale's log). Each step takes a frame's time, but under a measured
    frame-rate cadence (cadence()) the cadence's steps take its ratio of one (the time the picture moved on in them);
    nowhere else is any unevenness allowed for. Returns (shake, cadence, with its period also in seconds)."""
    runs = runs_of(known, lambda k: k == "step")
    cad = cadence(ch, runs)
    h = max(5, int(round(SMOOTH_S / dt)) | 1) // 2
    dev_t, dev_z = [], []
    for r0, r1 in runs:
        t = [0.0]
        for i in range(r0, r1):
            t.append(t[-1] + (cad["ratio"] if cad and cad["pick"](i) else 1.0))
        chans = [ch[c][r0 : r1 + 1] for c in CHANNELS]
        for m in range(h, r1 - r0 + 1 - h):
            w = [_quad_dev(t, v, m, h) for v in chans]  # across, down, the scale's log
            if None not in w:
                dev_t.append(math.hypot(w[0], w[1]))
                dev_z.append(abs(w[2]))
    enough = len(dev_t) >= 3
    shake = {
        "place": round(1.4826 * statistics.median(dev_t), 5) if enough else None,
        "scale": round(1.4826 * statistics.median(dev_z), 5) if enough else None,
    }
    if cad:
        cad = {k: v for k, v in cad.items() if k not in ("phase", "pick")}
        cad["period_s"] = round(cad["period"] * dt, 3)
    return shake, cad
