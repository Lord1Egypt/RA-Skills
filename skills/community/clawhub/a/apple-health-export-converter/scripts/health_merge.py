"""De-duplication between sources and day/night grouping for the Apple Health converter (standard library only).

Cumulative samples (steps, distance, energy...) from several sources are merged by source priority: a sample counts
only for the part of its time that no more trusted source covers, and its value is spread evenly over its time, so
a sample that crosses midnight is split between the two days. Sleep samples are grouped into nights."""
from bisect import bisect_right
from collections import defaultdict
from datetime import date, timedelta

NIGHT_GAP = 4 * 3600  # sleep samples closer than this belong to the same night
EPOCH = date(1970, 1, 1)


def priority(sources, prefer):
    def rank(s):
        for i, p in enumerate(prefer):
            if p.lower() in s.lower():
                return (0, i, s)
        if "watch" in s.lower():
            return (1, 0, s)
        if "iphone" in s.lower() or "phone" in s.lower():
            return (2, 0, s)
        return (3, 0, s)
    return sorted(sources, key=rank)


def merge_intervals(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def local_day(t, off):
    """Calendar date of UTC seconds t at a UTC offset of off seconds."""
    return EPOCH + timedelta(days=int((t + off) // 86400))


def split_days(a, b, off, v):
    """Spread v evenly over [a, b] (UTC seconds), cut at local midnights: yields (day, share)."""
    if b <= a:
        yield local_day(a, off), v
        return
    t = a
    while t < b:
        nxt = min(b, ((t + off) // 86400 + 1) * 86400 - off)
        yield local_day(t, off), v * (nxt - t) / (b - a)
        t = nxt


def gaps(a, b, starts, ends):
    """Parts of [a, b] outside the merged, sorted intervals (starts[i], ends[i])."""
    i, t = bisect_right(ends, a), a
    while i < len(starts) and starts[i] < b:
        if starts[i] > t:
            yield t, starts[i]
        t = max(t, ends[i])
        i += 1
    if t < b:
        yield t, b


def dedupe_days(records, prefer):
    """records: [(source, start, end, value, utc_offset)] of one quantity, in UTC seconds. Sources are taken in order
    of trust; a sample counts only for the part of its time no more trusted source covers, spread evenly over that
    time and split at local midnight. -> ({day: counted}, {day: {source: as recorded}})"""
    by_src = defaultdict(list)
    for r in records:
        by_src[r[0]].append(r)
    tot, raw = defaultdict(float), defaultdict(lambda: defaultdict(float))
    starts, ends = [], []
    for src in priority(by_src, prefer):
        rs = by_src[src]
        for _, a, b, v, off in rs:
            for d, part in split_days(a, b, off, v):
                raw[d][src] += part
            if b <= a:  # instantaneous sample: count it if no better source covers that moment
                i = bisect_right(starts, a) - 1
                if i < 0 or ends[i] < a:
                    tot[local_day(a, off)] += v
                continue
            for x, y in gaps(a, b, starts, ends):
                for d, part in split_days(x, y, off, v * (y - x) / (b - a)):
                    tot[d] += part
        merged = merge_intervals(list(zip(starts, ends)) + [(a, b) for _, a, b, _, _ in rs if b > a])
        starts, ends = [m[0] for m in merged], [m[1] for m in merged]
    return {d: tot.get(d, 0.0) for d in raw}, raw


def dedupe(records, prefer):
    """records: [(source, start, end, value)] -> (total counted, {source: total as recorded})."""
    tot, raw = dedupe_days([tuple(r[:4]) + (0,) for r in records], prefer)
    per = defaultdict(float)
    for by_src in raw.values():
        for src, v in by_src.items():
            per[src] += v
    return sum(tot.values()), dict(per)


def sleep_nights(recs, prefer):
    """recs: [(source, start, end, stages, end_offset)]. Samples from any source less than NIGHT_GAP apart form one
    night, counted on the local date its last sample ends; each stage comes from the most trusted source that
    recorded it that night. -> {day: {stage: hours}}"""
    nights, out = [], defaultdict(lambda: defaultdict(float))
    for r in sorted(recs, key=lambda x: x[1]):
        if nights and r[1] - nights[-1][0] < NIGHT_GAP:
            nights[-1][0] = max(nights[-1][0], r[2])
            nights[-1][1].append(r)
        else:
            nights.append([r[2], [r]])
    for _, night in nights:
        last = max(night, key=lambda x: x[2])
        day = local_day(last[2], last[4])
        for stage in {st for r in night for st in r[3]}:
            rs = [r for r in night if stage in r[3]]
            top = priority({r[0] for r in rs}, prefer)[0]
            out[day][stage] += sum(y - x for x, y in merge_intervals([(r[1], r[2]) for r in rs if r[0] == top])) / 3600
    return out
