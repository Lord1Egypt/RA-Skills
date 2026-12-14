#!/usr/bin/env python3
"""Perceptual fold: fold subsystem outputs into one honest report.

Config JSON: {"systems":[{"name":"scene","path":"scene.md","max_age_s":300}],
 "previous_fold":"fold.json","max_fold_age_s":300}
Paths are relative to the config file.

Freshness is judged from the source's OWN observation timestamp, not
from file modification time: a process that copies an old observation
into a freshly written file must not read as alive. Per system, the
observation timestamp is read from, in order:
  - "timestamp_field": dotted field in a JSON source, e.g. "observed_at"
    or "meta.observed_at";
  - "timestamp_pattern": regex over a text source (named group "ts",
    else first group);
  - a top-level "observed_at" / "observation_time" / "timestamp" /
    "folded_at" field in a JSON source;
  - an "observed_at: <ISO-8601>" / "observed_at=<ISO-8601>" line in text.
The timestamp must parse, carry a timezone, and not lie implausibly in
the future ("max_future_skew_s", default 300). A configured-but-missing
or invalid observation timestamp impairs the system; it never silently
falls back to mtime. Only when no observation timestamp is configured
or discoverable does freshness fall back to file mtime, and then the
report marks it explicitly: freshness_source="file_mtime_fallback"
(weak evidence: the file was touched, the world may not have been
observed). Set "require_observation_timestamp": true on a system to
make that fallback impair it instead.

Continuity: if "previous_fold" is configured but the file is missing,
the fold is impaired ("previous-fold-missing") -- missing continuity
evidence is not wholeness. A legitimate first boot declares itself:
"first_boot": true (alias "allow_missing_previous_fold": true), which
reports continuity="first-boot-declared" without impairment. With no
previous_fold configured at all, continuity="not-configured".

Evidence JSONL (optional): {"system":"scene","event":"shutdown|startup|restart",
 "ts":"2026-01-01T00:00:00+00:00"} -- naps are inferred post-hoc by pairing
shutdown->next startup, so deaths the fold itself shared still get counted.
Ledger counts JSON (optional): {"scene": 3} -- diagnose-vs-ledger agreement,
compared over the UNION of inferred and ledger system names, so a system
present only in the ledger cannot pass unexamined.
Usage: fold.py --config fold.json [--evidence ev.jsonl] [--ledger-counts c.json]
       fold.py --selftest
"""
import argparse, json, re, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

OBSERVED_KEYS = ("observed_at", "observation_time", "timestamp", "folded_at")
_TEXT_TS = re.compile(r"observed_at\s*[:=]\s*([0-9T:+\-.Zz]+)")


def parse_ts(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def infer_naps(evidence):
    """Pair shutdown->next startup per system; a lone restart = 1 inferred nap."""
    naps, open_down = {}, {}
    for e in sorted(evidence, key=lambda x: x["ts"]):
        sysname, kind, ts = e["system"], e["event"], parse_ts(e["ts"])
        naps.setdefault(sysname, {"count": 0, "downtime_s": 0.0,
                                  "unknown_duration": 0})
        if kind == "shutdown":
            open_down[sysname] = ts
        elif kind == "startup" and sysname in open_down:
            naps[sysname]["count"] += 1
            naps[sysname]["downtime_s"] += (ts - open_down.pop(sysname)).total_seconds()
        elif kind == "restart":
            naps[sysname]["count"] += 1
            naps[sysname]["unknown_duration"] += 1
    for sysname in open_down:  # still down at end of evidence
        naps[sysname]["count"] += 1
        naps[sysname]["unknown_duration"] += 1
    return naps


def _observation_timestamp(system_cfg, path):
    """Return (raw_value, configured) for the source's observation time.
    raw_value is None when none was found; configured is True when the
    operator named where it should be (so absence is a defect)."""
    text = path.read_text(errors="replace")
    field = system_cfg.get("timestamp_field")
    if field:
        try:
            val = json.loads(text)
            for k in field.split("."):
                val = val[k]
            return val, True
        except Exception:
            return None, True
    pattern = system_cfg.get("timestamp_pattern")
    if pattern:
        m = re.search(pattern, text)
        if not m:
            return None, True
        return (m.groupdict().get("ts") or m.group(1)), True
    try:
        data = json.loads(text)
    except Exception:
        data = None
    if isinstance(data, dict):
        for key in OBSERVED_KEYS:
            if data.get(key) is not None:
                return data[key], False
    m = _TEXT_TS.search(text)
    if m:
        return m.group(1), False
    return None, False


def _system_report(s, base, now):
    p = base / s["path"]
    prov = {"source": str(p), "source_mtime": None, "observed_at": None,
            "freshness_source": None}
    if not p.exists():
        return {"name": s["name"], "alive": False, "output_age_s": None,
                "max_age_s": s["max_age_s"], "freshness_source": "missing",
                "observed_at": None, "provenance": prov}
    mtime = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)
    prov["source_mtime"] = mtime.isoformat()
    raw, configured = _observation_timestamp(s, p)
    if raw is not None or configured:
        # An observation timestamp is claimed or configured: judge by it
        # alone. Invalid evidence impairs; mtime does not rescue it.
        try:
            observed = parse_ts(raw)
            if observed.tzinfo is None:
                raise ValueError("observation timestamp has no timezone")
        except Exception as e:
            prov["freshness_source"] = "observation_timestamp_invalid"
            return {"name": s["name"], "alive": False, "output_age_s": None,
                    "max_age_s": s["max_age_s"],
                    "freshness_source": "observation_timestamp_invalid",
                    "freshness_detail": str(e), "observed_at": raw,
                    "provenance": prov}
        age = (now - observed).total_seconds()
        prov.update(observed_at=observed.isoformat(),
                    freshness_source="observation_timestamp")
        skew = s.get("max_future_skew_s", 300)
        alive = -skew <= age <= s["max_age_s"]
        detail = None if age >= -skew else \
            f"observation timestamp {-age:.0f}s in the future (skew limit {skew}s)"
        return {"name": s["name"], "alive": alive, "output_age_s": age,
                "max_age_s": s["max_age_s"],
                "freshness_source": "observation_timestamp",
                "freshness_detail": detail,
                "observed_at": observed.isoformat(), "provenance": prov}
    # No observation timestamp anywhere: mtime fallback, explicitly weak.
    age = (now - mtime).total_seconds()
    prov["freshness_source"] = "file_mtime_fallback"
    alive = age <= s["max_age_s"] and not s.get("require_observation_timestamp")
    return {"name": s["name"], "alive": alive, "output_age_s": age,
            "max_age_s": s["max_age_s"],
            "freshness_source": "file_mtime_fallback",
            "freshness_detail": "no observation timestamp in source; "
                                "age is file-touch time, not observation time",
            "observed_at": None, "provenance": prov}


def fold(config_path, evidence_path=None, ledger_path=None, now=None):
    cfg_p = Path(config_path)
    cfg = json.loads(cfg_p.read_text())
    now = now or datetime.now(timezone.utc)
    systems, impaired = [], []
    for s in cfg["systems"]:
        rep = _system_report(s, cfg_p.parent, now)
        if not rep["alive"]:
            impaired.append(s["name"])
        systems.append(rep)
    fold_age, continuity = None, "not-configured"
    prev = cfg.get("previous_fold")
    if prev:
        prev_p = cfg_p.parent / prev
        if prev_p.exists():
            try:
                prev_ts = parse_ts(json.loads(prev_p.read_text())["folded_at"])
                if prev_ts.tzinfo is None:
                    raise ValueError("previous fold timestamp has no timezone")
                fold_age = (now - prev_ts).total_seconds()
                continuity = "present"
                if fold_age > cfg.get("max_fold_age_s", 300):
                    impaired.append("fold-itself")
            except Exception:
                continuity = "unreadable"
                impaired.append("fold-itself-unreadable")
        elif cfg.get("first_boot") or cfg.get("allow_missing_previous_fold"):
            continuity = "first-boot-declared"
        else:
            continuity = "missing"
            impaired.append("previous-fold-missing")
    report = {"folded_at": now.isoformat(), "fold_age_s": fold_age,
              "continuity": continuity,
              "overall": "whole" if not impaired else "impaired",
              "impaired": impaired, "systems": systems}
    if evidence_path:
        ev = [json.loads(l) for l in Path(evidence_path).read_text().splitlines()
              if l.strip()]
        report["inferred_naps"] = infer_naps(ev)
        if ledger_path:
            ledger = json.loads(Path(ledger_path).read_text())
            inferred = report["inferred_naps"]
            disagree = {}
            for k in sorted(set(inferred) | set(ledger)):
                inf_count = inferred[k]["count"] if k in inferred else 0
                if ledger.get(k) != inf_count:
                    disagree[k] = {"inferred": inf_count,
                                   "inferred_present": k in inferred,
                                   "ledger": ledger.get(k),
                                   "ledger_present": k in ledger}
            report["diagnose_ledger_agreement"] = {
                "agree": not disagree, "disagreements": disagree}
    return report


def selftest():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "scene.md").write_text("synthetic")
        (d / "fold.json").write_text(json.dumps(
            {"systems": [{"name": "scene", "path": "scene.md", "max_age_s": 99999},
                         {"name": "gone", "path": "nope.md", "max_age_s": 60}]}))
        (d / "ev.jsonl").write_text("\n".join(json.dumps(e) for e in [
            {"system": "scene", "event": "shutdown", "ts": "2026-01-01T00:00:00+00:00"},
            {"system": "scene", "event": "startup", "ts": "2026-01-01T00:10:00+00:00"},
            {"system": "gone", "event": "restart", "ts": "2026-01-01T01:00:00+00:00"}]))
        (d / "counts.json").write_text(json.dumps({"scene": 1, "gone": 1}))
        r = fold(d / "fold.json", d / "ev.jsonl", d / "counts.json")
        assert r["overall"] == "impaired" and r["impaired"] == ["gone"], r
        assert r["inferred_naps"]["scene"] == {"count": 1, "downtime_s": 600.0,
                                               "unknown_duration": 0}
        assert r["inferred_naps"]["gone"]["unknown_duration"] == 1
        assert r["diagnose_ledger_agreement"]["agree"] is True
        assert all("provenance" in s for s in r["systems"])
        # scene.md has no observation timestamp: mtime fallback, marked.
        assert r["systems"][0]["freshness_source"] == "file_mtime_fallback"
        assert r["continuity"] == "not-configured"

        now = datetime(2026, 1, 2, tzinfo=timezone.utc)
        # Configured-but-missing previous fold must not read whole...
        (d / "cfg2.json").write_text(json.dumps(
            {"systems": [{"name": "scene", "path": "scene.md", "max_age_s": 99999}],
             "previous_fold": "prev.json"}))
        r = fold(d / "cfg2.json", now=now)
        assert r["overall"] == "impaired" and "previous-fold-missing" in r["impaired"]
        assert r["continuity"] == "missing"
        # ...unless first boot is explicitly declared.
        (d / "cfg3.json").write_text(json.dumps(
            {"systems": [{"name": "scene", "path": "scene.md", "max_age_s": 99999999}],
             "previous_fold": "prev.json", "first_boot": True}))
        r = fold(d / "cfg3.json", now=now)
        assert r["continuity"] == "first-boot-declared" and r["overall"] == "whole", r
        # Fresh mtime, stale observation: impaired. Yesterday's world,
        # copied into today's file, is not alive.
        (d / "state.json").write_text(json.dumps(
            {"observed_at": "2026-01-01T00:00:00+00:00", "value": 1}))
        (d / "cfg4.json").write_text(json.dumps(
            {"systems": [{"name": "state", "path": "state.json", "max_age_s": 300}]}))
        r = fold(d / "cfg4.json", now=now)
        assert r["overall"] == "impaired" and r["systems"][0]["alive"] is False
        assert r["systems"][0]["freshness_source"] == "observation_timestamp"
        assert r["systems"][0]["output_age_s"] == 86400
        # Ledger-only system appears in the comparison (union of names).
        (d / "counts2.json").write_text(json.dumps({"scene": 1, "gone": 1,
                                                   "ledger-only": 2}))
        r = fold(d / "fold.json", d / "ev.jsonl", d / "counts2.json")
        agree = r["diagnose_ledger_agreement"]
        assert agree["agree"] is False
        assert agree["disagreements"]["ledger-only"]["ledger"] == 2
        assert agree["disagreements"]["ledger-only"]["inferred_present"] is False
    print("fold selftest PASS")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config")
    ap.add_argument("--evidence")
    ap.add_argument("--ledger-counts")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not a.config:
        ap.error("--config required (or --selftest)")
    print(json.dumps(fold(a.config, a.evidence, a.ledger_counts), indent=2))
