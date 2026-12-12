"""Word-timed transcripts: loading, lookups by time, script predicates, `transcribe`."""

import os
import re
import sys
import time

from .media import check_video_path, run
from .util import die, read_json, this_python, write_json


# ----------------------------------------------------------------------------- transcript
def load_words(path):
    if not path:
        return [], None
    d = read_json(path, "transcript")
    segs = d.get("segments", []) if isinstance(d, dict) else d
    if not isinstance(segs, list) or not all(isinstance(s, dict) and "start" in s and "end" in s for s in segs):
        die(
            f'transcript {path}: expected {{"segments": [{{"start": s, "end": s, "text": ..., '
            f'"words": [{{"start": s, "end": s, "word": ...}}]}}]}} (faster-whisper\'s format)'
        )
    lang = d.get("language") if isinstance(d, dict) else None
    stage = d.get("stage") if isinstance(d, dict) else None
    if stage is not None and not (
        isinstance(stage, dict) and stage.get("state") in ("failed", "not_run") and isinstance(stage.get("why"), str)
    ):
        die(f'transcript {path}: "stage" must be {{"state": "failed" or "not_run", "why": "..."}}')
    words = []
    for si, s in enumerate(segs):
        ws = s.get("words") or []
        if not ws and "text" in s:  # segment-level transcript: one pseudo-word per segment
            ws = [{"start": s["start"], "end": s["end"], "word": s["text"]}]
        for w in ws:
            words.append(
                {
                    "start": float(w["start"]),
                    "end": float(w["end"]),
                    "word": str(w.get("word", "")).strip(),
                    "seg": si,
                    "prob": w.get("prob", w.get("probability")),
                }
            )
    words.sort(key=lambda x: x["start"])
    lines = []
    for si, s in enumerate(segs):
        ln = {"i": si, "start": float(s["start"]), "end": float(s["end"]), "text": str(s.get("text", "")).strip()}
        if _is_prob(s.get("no_speech_prob")):  # the recognizer's own estimate, when it gives one
            ln["no_speech_prob"] = float(s["no_speech_prob"])
        lines.append(ln)
    meta = {"language": lang, "lines": lines, "model": d.get("model") if isinstance(d, dict) else None}
    if isinstance(d, dict) and _is_prob(d.get("language_probability")):
        meta["language_probability"] = float(d["language_probability"])
    if stage:  # transcribe's record of why it made no transcript (stop): it holds no words
        if words:
            die(f"transcript {path}: a record of a transcription that {stage['state']} holds no words")
        meta["stage"] = stage
    return words, meta


def _is_prob(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1


# A transcript line whose no-speech probability is this or more is flagged POSSIBLY NOT SPEECH. The value is
# the recognizer's own estimate that the stretch it decoded the line from holds no speech: faster-whisper
# computes it once per decode window of up to 30 s and gives it to every segment of that window, so it rates
# the window (in a short video often all of it), not the line, and words over music in a window that also
# holds speech carry the speech's low value (0.04 on 26 such words, measured). Its own
# cutoff, 0.6 (no_speech_threshold), skips the whole window as silence only when the window also decoded with
# an average log probability under -1.0, so the windows it returns are under 0.6 or were decoded confidently:
# the stock phrase it returned over music, in a language it chose wrongly for the vocal, measured 0.41 (small
# model), under that cutoff. Clear
# speech to the camera measured 0.011. Half the cutoff sits under the first with a margin and far over the
# second. Two clips: a starting value, not a calibration; a line flagged in error costs one `mouth` view.
NO_SPEECH_DOUBT = 0.3


def speech_doubt(line, meta):
    """The recognizer's own values for a transcript line from a stretch it rates as possibly holding no
    speech, as words, or None. They are its estimates, not measurements of the sound."""
    p = line.get("no_speech_prob")
    if p is None or p < NO_SPEECH_DOUBT:
        return None
    s = f"no-speech probability {p:.2f}"
    if meta.get("language_probability") is not None:
        s += f"; language {meta.get('language')} detected with probability {meta['language_probability']:.2f}"
    return s


def words_at(words, t):
    return [w["word"] for w in words if w["start"] <= t < w["end"]]


def words_in(words, a, b):
    return [w["word"] for w in words if w["start"] < b and w["end"] > a]


def join_words(ws):
    """Words of a line as written: no space between two characters of a script written without
    spaces (Chinese, Japanese); a space everywhere else, Korean included."""
    s = ""
    for w in ws:
        if s and not (is_unspaced_script(w[:1]) and is_unspaced_script(s[-1:])):
            s += " "
        s += w
    return s


# Three tests on a character's script, each with its own purpose, so their ranges differ on purpose:
# is_wide is for drawing (label widths: everything from the CJK radicals up is drawn about a full em
# wide); is_unspaced_script is for writing words (Han and kana have no spaces between words, Hangul
# does); counts_by_character is for pace (Chinese, Japanese and Korean are counted in characters,
# about one syllable each, Korean included even though it is written with spaces).
def is_wide(ch):
    """Wide characters (for label widths)."""
    return bool(ch) and ord(ch[0]) >= 0x2E80


def is_unspaced_script(ch):
    """A character of a script written without spaces between words: Han, kana, CJK punctuation
    and full-width forms. Hangul is written with spaces."""
    if not ch:
        return False
    o = ord(ch[0])
    return (
        0x3000 <= o <= 0x30FF
        or 0x3400 <= o <= 0x9FFF
        or 0xF900 <= o <= 0xFAFF
        or 0xFF00 <= o <= 0xFFEF
        or 0x20000 <= o <= 0x3FFFF
    )


TRANSCRIBE_MODEL = "small"  # best of base / small / medium on word errors and word times (references/TOOL.md)


def _norm_word(w):
    return re.sub(r"[^\w']", "", w.lower().replace("’", "'"))


def _align(ref, hyp):
    """Word alignment (edit distance); returns [(i or None, j or None)]."""
    n, m = len(ref), len(hyp)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        D[i][0] = i
    for j in range(m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]))
    i, j, out = n, m, []
    while i or j:
        if i and j and D[i][j] == D[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            out.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i and D[i][j] == D[i - 1][j] + 1:
            out.append((i - 1, None))
            i -= 1
        else:
            out.append((None, j - 1))
            j -= 1
    return out[::-1]


def _recognize(WhisperModel, path, audio, a):
    """faster-whisper's segments and words, rounded as the transcript stores them, and its run info."""
    m = WhisperModel(path, device="cpu", compute_type="int8")
    # faster-whisper's own fallback (re-decode at a higher temperature when a decode looks degenerate) stays
    # on: without it sung or music-heavy audio can come back as a stock phrase instead of the words
    segs, info = m.transcribe(audio, word_timestamps=True, language=a.language, hotwords=a.hint or None)
    out = []
    for sg in segs:
        out.append(
            {
                "start": round(sg.start, 2),
                "end": round(sg.end, 2),
                "text": sg.text.strip(),
                # the recognizer's own values for the decode (up to 30 s) the segment came from, the same on every
                # segment of it: its mean log probability per token, and the temperature (0: its first, plain decode
                # passed; above 0: that one looked degenerate and it decoded again, sampling; 1.0 also when every
                # decode looked degenerate and it kept, of those not too repetitive (of all if every one was), the
                # one with the highest avg_logprob, whatever its temperature)
                "no_speech_prob": round(sg.no_speech_prob, 3),
                "avg_logprob": round(sg.avg_logprob, 3),
                "temperature": round(sg.temperature, 2),
                "words": [
                    {
                        "start": round(w.start, 2),
                        "end": round(w.end, 2),
                        "word": w.word,
                        "prob": round(w.probability, 3),
                    }
                    for w in (sg.words or [])
                ],
            }
        )
    return out, info


def stop(out, state, why, msg=None):
    """Stop `transcribe` without a transcript, leaving at --out a record of why: `scan --transcript` reads
    it and the riffsheet says the speech recognition failed or did not run, and why. The record holds no
    segments, so nothing in it can be taken for words."""
    write_json(out, {"segments": [], "stage": {"state": state, "why": why}}, ensure_ascii=False, indent=1)
    die((msg or why) + f" (recorded in {out}: give it to scan --transcript and the riffsheet says why)")


def cmd_transcribe(a):
    """Word-timed transcript with faster-whisper, when it is installed (the only part of riffsheet
    that needs more than the standard library and ffmpeg)."""
    video = os.path.abspath(a.video)
    check_video_path(video)
    r = run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", video]
    )
    if r.returncode != 0:
        die(f"ffprobe cannot read {video}: " + r.stderr.decode("utf-8", "ignore").strip()[-300:])
    if not r.stdout.strip():
        stop(
            a.out,
            "not_run",
            "the video has no audio track",
            "no audio stream in " + video + ": nothing to transcribe (scan works without a transcript)",
        )
    try:
        import numpy as np
        from faster_whisper import WhisperModel, download_model
    except ImportError:
        stop(
            a.out,
            "not_run",
            f"the faster-whisper package is not installed for the Python that ran transcribe ({this_python()})",
            f"transcribe needs the faster-whisper package, which is not importable by this Python "
            f"({sys.executable}). `check` says what installing it costs and prints the commands that put it "
            f"in a virtual environment of its own; then run riffsheet with that environment's Python, for this "
            f"and every other command (every command runs on any Python 3.9 or newer). Or scan without "
            f"--transcript (no spoken lines), or make the transcript elsewhere and give it to scan --transcript. "
            'Format: JSON {"language": "en", "segments": [{"start": s, "end": s, "text": "...", "words": '
            '[{"start": s, "end": s, "word": " word", "prob": 0.97}, ...]}, ...]} (faster-whisper\'s output with '
            "word_timestamps=True; a 'probability' key is read as 'prob' too).",
        )
    # decoded here, not by faster-whisper: its own decoder depends on the PyAV version installed
    r = run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"])
    if r.returncode != 0:
        why = "audio decode failed: " + re.sub(r"\s+", " ", r.stderr.decode("utf-8", "ignore")[-300:]).strip()
        stop(a.out, "failed", why)
    audio = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0
    if len(audio) == 0:
        stop(a.out, "failed", "the audio track decoded to no samples")
    try:  # a model name is resolved to a local folder first: a folder of that name here would be taken
        path = (
            a.model
            if os.path.isfile(os.path.join(a.model, "model.bin"))
            else download_model(a.model, local_files_only=not a.download, cache_dir=a.model_dir)
        )
    except Exception as e:  # the hub raises its own error types (no network, no such model, no cache)
        # not there is "did not run", even when fetching it was tried: "failed" is kept for a recognizer
        # that was there and stopped while running
        how = "is not on this machine, and fetching it failed" if a.download else "is not on this machine"
        stop(
            a.out,
            "not_run",
            f"the speech model ({a.model}) {how} ({type(e).__name__})",
            f"model {a.model!r} {how} ({type(e).__name__}). "
            + (
                "Check the network and run again."
                if a.download
                else "Add --download to fetch it (network; `check` says its size), "
            )
            + ("" if a.download else "or --model-dir DIR if it sits in another cache."),
        )
    t0 = time.time()
    try:
        out, info = _recognize(WhisperModel, path, audio, a)
    except Exception as e:  # the model or its runtime failing (a damaged model file, too little memory)
        stop(a.out, "failed", f"faster-whisper stopped with {type(e).__name__}: {str(e)[:200]}")
    res = {"language": info.language}
    if not a.language:  # detected, not given: how sure the recognizer was of it
        res["language_probability"] = round(info.language_probability, 3)
    res.update({"model": f"faster-whisper {a.model} (int8, cpu)", "hint": a.hint, "segments": out})
    secs = round(time.time() - t0, 1)
    write_json(a.out, res, ensure_ascii=False, indent=1)
    nw = sum(len(sg["words"]) for sg in out)
    print(
        f"transcribe: {a.out}  model {a.model}, language {info.language}, {nw} words, {secs} s"
        + (f", hint {a.hint!r}" if a.hint else "")
    )
    for sg in out:
        print(f"  {sg['start']:6.2f}-{sg['end']:6.2f}  {sg['text']}")
    if a.compare:
        old, _ = load_words(a.compare)
        new, _ = load_words(a.out)
        A = [_norm_word(w["word"]) for w in old]
        B = [_norm_word(w["word"]) for w in new]
        diffs = []
        for i, j in _align(A, B):
            if i is not None and j is not None and A[i] == B[j]:
                continue
            t = new[j]["start"] if j is not None else old[i]["start"]
            diffs.append(
                f"{t:.2f}  {old[i]['word'] if i is not None else '-'} -> {new[j]['word'] if j is not None else '-'}"
            )
        print(
            f"  words that differ from {a.compare} ({len(diffs)}):" + ("".join("\n    " + x for x in diffs) or " none")
        )
        caveat = compare_caveat(res, read_json(a.compare, "transcript"), a.compare)
        if caveat:
            print("  " + caveat)
        print(
            "  segments of both, by stretch of overlapping time (avg_logprob: the recognizer's mean log probability "
            "per token; temperature above 0: it decoded again after a degenerate decode; both its own values for "
            "the decode of up to 30 s each segment came from):"
        )
        print("\n".join(segment_stretches([("this run", segments_of(a.out)), (a.compare, segments_of(a.compare))])))


def compare_caveat(new, old, name):
    """Why the avg_logprob values `--compare` prints do not say which run heard better, or '': the two transcripts
    (new: this run's; old: the earlier one, read from `name`) name different models (`model`), or were made with
    different hints (`hint`, which `transcribe` records, null for none). What the earlier one does not record is not
    said."""
    old = old if isinstance(old, dict) else {}
    model = bool(old.get("model")) and old["model"] != new["model"]
    hint = "hint" in old and (old["hint"] or None) != (new["hint"] or None)
    if not (model or hint):
        return ""
    this, that, why = "this run was made", name, []
    if model:
        this, that = f"{this} by {new['model']}", f"{that} by {old['model']}"
        why.append("avg_logprob compares decodes of one model only")
    if hint:
        this += " with a hint" if new["hint"] else " with no hint"
        that += (" with another" if new["hint"] else " with one") if old["hint"] else " without one"
        why.append("a hint biases the decode toward its words")
    return (
        f"{this} and {that}: {', and '.join(why)}, so these values do not say which run heard better (which words "
        "to take: references/METHOD.md, section 5, rules 2 and 3)"
    )


def segments_of(path):
    """A transcript's segments as `--compare` prints them: times, text and the recognizer's avg_logprob and
    temperature where the transcript gives them (None where it does not). The file was read by load_words first."""
    d = read_json(path, "transcript")
    segs = d.get("segments", []) if isinstance(d, dict) else d
    out = []
    for s in segs:
        ws = s.get("words") or []
        text = str(s.get("text", "")).strip() or join_words([str(w.get("word", "")).strip() for w in ws])
        lp, tp = s.get("avg_logprob"), s.get("temperature")
        num = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (lp, tp))
        out.append((float(s["start"]), float(s["end"]), text, (float(lp), float(tp)) if num else None))
    return out


def segment_stretches(runs):
    """Lines for `--compare`: the segments of runs [(name, segments_of(...)), ...] grouped into stretches, each a run
    of segments of either that overlap in time, with each run's segments in it or `no segment`."""
    tagged = sorted(((s, k) for k, (_, segs) in enumerate(runs) for s in segs), key=lambda x: (x[0][:2], x[1]))
    groups = []
    for s, k in tagged:
        if groups and s[0] < groups[-1][1]:
            groups[-1][1] = max(groups[-1][1], s[1])
            groups[-1][2].append((s, k))
        else:
            groups.append([s[0], s[1], [(s, k)]])
    if not groups:
        return ["    none: neither run has a segment"]
    width = max(len(name) for name, _ in runs)
    L = []
    for a, b, members in groups:
        L.append(f"    {a:.2f}-{b:.2f} s")
        for k, (name, _) in enumerate(runs):
            mine = [s for s, j in members if j == k]
            if not mine:
                L.append(f"      {name:<{width}}  no segment")
            for s0, s1, text, v in mine:
                vals = f"avg_logprob {v[0]:.2f}, temperature {v[1]:.1f}" if v else "avg_logprob, temperature not given"
                L.append(f"      {name:<{width}}  {s0:.2f}-{s1:.2f}  {vals}  {text}")
    return L


def counts_by_character(ch):
    """A character counted one by one for pace: Han, kana and Hangul syllables."""
    o = ord(ch)
    return 0x3040 <= o <= 0x30FF or 0x3400 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF or 0xF900 <= o <= 0xFAFF
