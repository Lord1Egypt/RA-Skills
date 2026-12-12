"""riffsheet.md: the agent's account, with the measured tables put where its placeholders stand.

The account is the agent's own words and goes out as written: nothing here reads it. Each placeholder, `{{shots}}`,
`{{lines}}`, `{{captions}}`, `{{graphics}}` or `{{sound}}`, becomes a table of what was measured (and what the
agent read where it gave its own value, said so); a table whose placeholder the account lacks is put at the end.
A value the tool could not settle is written as not measured."""

import os
import re

from .audio import SOUND_WORDS
from .capabilities import stage_lines, untested_lines
from .constants import CLOSING_QUOTES, LINE_PAUSE_S
from .sound import apart_text, event_text
from .util import mmss
from .voice import sound_note, word_mark

PLACEHOLDERS = ("shots", "lines", "captions", "graphics", "sound")
PAUSES_LISTED = 8  # past this many pauses under the voice, the sound table gives their floors' range, not each one
HEADINGS = {
    "shots": "Shots",
    "lines": "Spoken lines",
    "captions": "On-screen text",
    "graphics": "Graphics",
    "sound": "Sound",
}
FORMAT_WORDS = {
    "single_shot": "one picture at a time",
    "split_screen_left_right": "split screen, left and right",
    "split_screen_top_bottom": "split screen, top and bottom",
    "picture_in_picture": "picture in picture",
    "multi_grid_2x2": "grid of four pictures",
    "multi_grid_other": "grid of pictures",
}
SPEAKING_WORDS = {
    "none": "no speech",
    "on_camera": "spoken on camera",
    "voiceover": "spoken as voiceover",
    "mixed": "spoken on camera and as voiceover",
    "not given": "speech",
}
MODE_WORDS = {"on_camera_dialogue": "on camera", "voiceover": "voiceover", "no_dialogue": "not dialogue"}
UNDER_WORDS = {
    "no_continuous_bed": "no continuous bed",
    "something_continues": "something continues under the voice",
    "unclear": "unclear",
    "too_few_pauses": "not measured (too few pauses)",
}
END_WORDS = {
    "digital_silence": "in digital silence",
    "quiet": "in a quiet stretch",
    "sound": "with sound",
    "low": "low, with no quiet stretch at its end",
    "channels_cancel": "with its two channels cancelling in the mono mix",
}


def clock(t):
    """t as mm:ss.ss: the times of spoken lines and their words, to the hundredth."""
    t = round(max(0.0, t), 2)
    m = int(t // 60)
    return f"{m:02d}:{t - 60 * m:05.2f}"


def ms(t):
    """A time to the millisecond, as the tables give picture times."""
    return f"{t:.3f}"


def cell(x):
    """Text for a table cell: one line, no bar."""
    return " ".join(str(x).split()).replace("|", "/")


def headline(m, n_shots, n_lines):
    """Length, shots, layout, speech and its language. With the speech not transcribed, whether anyone speaks is not
    known, and the line says so instead of "no speech"."""
    lang = m.get("language")
    speech = SPEAKING_WORDS.get(m["speaking_mode"], m["speaking_mode"])
    if (m.get("_src") or {}).get("speaking_mode") == "not_measured":
        speech = "speech not transcribed"
    if m["speaking_mode"] != "none":
        speech += f" ({lang})" if lang else ""
    elif lang and (m.get("_src") or {}).get("language") == "seen":
        speech += f" · on-screen text in {lang}"
    return (
        f"{m['duration_seconds']} s · {n_shots} shot{'s' if n_shots != 1 else ''} · "
        f"{FORMAT_WORDS.get(m['video_format'], m['video_format'])} · {speech}"
        + (f" · {n_lines} spoken line{'s' if n_lines != 1 else ''}" if n_lines else "")
    )


# ----------------------------------------------------------------------------- shots
def framing_brief(rec):
    """A shot change's framing in a few words: what the fit of the frame after against the frame before found."""
    if not rec or rec.get("same_framing") is None:
        return "framing not measured"
    if not rec["same_framing"]:
        return "another picture"
    if rec.get("change") == "same size":
        return "same framing, same size (the background in place)"
    box = ",".join(f"{v:.2f}" for v in rec["crop"])
    whose = "before" if rec["change"] == "pushed in" else "after"
    return f"same framing {rec['change']} {max(rec['scale'], 1 / rec['scale']):.2f}x (box {box} of the frame {whose})"


def came_in(e):
    """How a shot change brings its picture in, in a few words."""
    a, b = e.get("span") or [e["t"], e["t"]]
    word = {"fade": "fade", "dissolve": "dissolve"}.get(e.get("transition"))
    if e.get("jump_cut"):
        box = ",".join(f"{x:.2f}" for x in e["box"])
        out = f"jump cut: only box {box} changed ({e['changed_fraction']:.2f} of the frame)"
    elif e.get("onset") == "abrupt":
        out = "cut"
    elif word:
        out = f"{word} {ms(a)}–{ms(b)} s"
    elif e.get("switch"):
        out = f"cut at {ms(e['switch']['t'])} s inside a gradual change {ms(a)}–{ms(b)} s"
    else:
        out = f"gradual change {ms(a)}–{ms(b)} s, no switch frame measured"
    if e.get("framing"):
        out += "; " + framing_brief(e["framing"])
    return out


def sound_on(c):
    """What a sound event does at a picture change (sound_at_cuts), in a few words."""
    if c is None:
        return "not measured"
    if c["on"]:
        return ", ".join(f"on a {SOUND_WORDS[x['type']]} {x['t']:.2f} s ({x['dt']:+.2f} s)" for x in c["on"])
    if c.get("nearest"):
        x = c["nearest"]
        return f"none on it; nearest {SOUND_WORDS[x['type']]} {x['t']:.2f} s ({x['dt']:+.2f} s)"
    return "none within 1 s"


def shots_md(idx, A):
    sc = idx.get("sound_at_cuts")
    snd = {c["id"]: c for c in (sc or {}).get("changes", []) + ((sc or {}).get("flashes") or {}).get("changes", [])}
    gone = {w["event"]: w for w in A["_local"].get("withdrawn") or []}
    rows = []
    for k, sh in enumerate(idx["shots"]):
        ev = (
            next((e for e in idx["events"] if e["kind"] == "cut" and e["frame"] == sh["frames"][0]), None)
            if k
            else None
        )
        if ev is not None and ev["id"] in gone:
            rows[-1]["end"] = sh["end"]
            rows[-1]["ids"].append(sh["id"])
            continue
        rows.append(
            {
                "ids": [sh["id"]],
                "start": sh["start"],
                "end": sh["end"],
                "how": came_in(ev) if ev else "the video's start",
                "sound": sound_on(snd.get(ev["id"])) if ev and sc else "",
            }
        )
    head = "| Shot | Time | How it comes in |" + (" Sound at the change |" if sc else "")
    L = [head, "|---|---|---|" + ("---|" if sc else "")]
    for r in rows:
        who = r["ids"][0] + (f" (with {', '.join(r['ids'][1:])})" if len(r["ids"]) > 1 else "")
        L.append(
            f"| {who} | {ms(r['start'])}–{ms(r['end'])} s | {cell(r['how'])} |"
            + (f" {cell(r['sound'])} |" if sc else "")
        )
    flashes = [e for e in idx["events"] if e["kind"] in ("flash", "dip") and e["id"] not in gone]
    if flashes:
        L += [
            "",
            "Flashes and dips (the whole picture turns lighter or darker and the same framing comes back: no new "
            "shot): "
            + "; ".join(
                f"{e['kind']} {ms(e['t'])} s" + (f" ({sound_on(snd.get(e['id']))})" if sc else "") for e in flashes
            )
            + ".",
        ]
    if gone:
        L += [
            "",
            "Withdrawn by the analysis: "
            + "; ".join(
                f"the {w['kind']} at {ms(w['t'])} s"
                + (f" into {w['shot']}" if w["shot"] else "")
                + f" ({w['why'].rstrip('.')})"
                for w in gone.values()
            )
            + ".",
        ]
    return L


# ----------------------------------------------------------------------------- spoken lines
def pauses_in(ws):
    """The pauses between a line's words, LINE_PAUSE_S or longer, as start–end, an edge the sound did not settle on the
    voice marked '~'."""
    return [
        f"{word_mark(a, 'end')}{a['end']:.2f}–{word_mark(b, 'start')}{b['start']:.2f}"
        for a, b in zip(ws, ws[1:])
        if b["start"] - a["end"] >= LINE_PAUSE_S - 1e-9
    ]


def lines_md(idx, A):
    stages = A["_local"].get("stages") or {}
    L = []
    gaps = stage_lines(stages, idx["facts"])
    if gaps:
        L.append("Not in this analysis: " + " ".join(gaps))
    other = untested_lines(stages)
    if other:
        L += ([""] if L else []) + ["Outside the tool's tested path: " + " ".join(other)]
    vsegs = A["audio"]["voice_segments"]
    if not vsegs and not gaps:
        L += ([""] if L else []) + ["No spoken lines."]
    if vsegs:
        L += [""] if L else []
        L += lines_table(vsegs, idx)
    music = A["_local"].get("dropped_as_music") or []
    if music:
        words = idx.get("_words") or []
        told = []
        for x in music:
            a_, _, b_ = str(x["words"]).partition("-")
            span = f"{mmss(words[int(a_)]['start'])}–{mmss(words[int(b_ or a_)]['end'])}"
            why = " ".join(str(x.get("why") or "").split()).rstrip(".")
            told.append(f"“{' '.join(x['text'].split())}” ({span})" + (f": {why}" if why else ""))
        said = "; ".join(told)
        stop = "" if said.rstrip(CLOSING_QUOTES).endswith((".", "!", "?")) else "."
        L += ["", "Set aside as not speech by the analysis (words the speech recognizer returned): " + said + stop]
    return L


def lines_table(vsegs, idx=None):
    """The spoken lines: their times, speaker, mode, rate, pauses and words, then each line word by word (idx: the
    scan's index, whose voice record and sound measures give a '~' edge what the sound gives it)."""
    vr, words, au = (idx or {}).get("voice"), (idx or {}).get("_words") or [], (idx or {}).get("audio")
    L = []
    L += [
        "Times to 0.01 s, measured on the voice (~ = not settled on the voice: the speech recognizer's time, where the "
        "sound did not settle the edge, with no quiet between two words or a sound under or touching the voice; or the "
        "time of a sound a quiet of 0.2 s or more parts from the rest of its word; read = the analysis's own, read on "
        "frames). Rate over each line's words, counted on the line as it reads.",
        "",
        "| Line | Time | Speaker | Mode | Rate | Pauses | Words |",
        "|---|---|---|---|---|---|---|",
    ]
    for v in vsegs:
        ws = v.get("_words") or []
        a, b = v["time_range"]
        if v["_src"].get("time_range") == "seen":
            when = f"{clock(a)}–{clock(b)} (read)"
        else:
            ma = word_mark(ws[0], "start") if ws else ""
            mb = word_mark(ws[-1], "end") if ws else ""
            when = f"{ma}{clock(a)}–{mb}{clock(b)}"
        p = v["_pace"]
        rate = f"{p['per_s']} {p['unit']}/s, {p['band']}" + (
            f", {p['trend']}" if p["trend"] and p["trend"] != "even" else ""
        )
        L.append(
            f"| {v['id']} | {when} | {cell(v.get('speaker') or 'not given')} | "
            f"{MODE_WORDS.get(v.get('mode'), 'not given')} | {rate} | {', '.join(pauses_in(ws)) or 'none'} | "
            f"“{cell(v['text'])}” |"
        )
    L += [
        "",
        "Word by word, as the speech recognizer heard them (start times; ~ = not settled on the voice: the "
        "recognizer's time, followed by the time the sound gives it where only a sound under the voice kept it "
        "(where a sound stays up, the voice can lie further in than that time); where that time falls on a rise or "
        "band peak the scan lists with no word under it, what it falls on follows (the voice's own start or another "
        "sound); or the time of a sound a quiet of 0.2 s or more parts from the rest of the word, followed by every "
        "sound the word holds):",
    ]
    for v in vsegs:
        ws = v.get("_words") or []
        L.append(
            f"- {v['id']}: "
            + " · ".join(
                f"{w['word'].strip()} {word_mark(w, 'start')}{w['start']:.2f}"
                + sound_note(vr, words, w, "start", audio=au)
                for w in ws
            )
        )
    return L


# ----------------------------------------------------------------------------- captions and graphics
def style_words(e):
    """A caption's style: each value measured, read by the analysis, or taken from a caption of the same region."""
    p, src = e["params"], e["_src"]

    def val(k, show=str):
        if k not in p:
            return "not measured"
        tag = {"seen": " (read)", "inferred": " (from a caption of the same region)"}.get(src.get("params." + k), "")
        return show(p[k]) + tag

    ms = e["_measured_style"]
    # states measured, but no value agreed on by half of them or more (a 1-2 px outline, a box behind captions that
    # follow each other with no gap can fail to separate from the picture), or not measured at all
    none = "not found" if ms.get("states_measured") else "not measured"

    def edge(k):  # an outline or a box: its value; none read by the analysis (`null` in the readings); or as above
        return val(k) if k in p else "none (read)" if src.get("params." + k) == "seen" else none

    fill = (
        val("color")
        if "color" in p
        else "white"
        if ms.get("fill")
        else "white (from a caption of the same region)"
        if src.get("params.color") == "inferred"
        else "not measured"
    )
    out = (
        f"y {val('position_y_ratio')}"
        + (f", x {val('position_x_ratio')}" if "position_x_ratio" in p else "")
        + f", size {val('approximate_size', lambda s: s.replace('_', ' '))}, fill {fill}, "
        f"outline {edge('outline_color')}, box {edge('box_color')}, "
        + (f"shadow {ms['shadow_color']}, " if ms.get("shadow_color") else "")
        + (
            f"at most {p['cue_max_words']} word{'s' * (p['cue_max_words'] != 1)} at a time"
            + {"seen": " (read)"}.get(src.get("params.cue_max_words"), "")
            if "cue_max_words" in p
            else "words at a time not measured"
        )
    )
    if p.get("highlight_words"):
        out += f", highlighted {p['highlight_words']} in {p.get('highlight_color', 'another color')}"
    return out


def entrance_words(p):
    """A measured entrance in a few words, or None."""
    if "enter_dur" not in p:
        return None
    at = []
    if abs(p["enter_scale"] - 1) > 0.005:
        at.append(f"{p['enter_scale']:.2f}x its size")
    if abs(p["enter_opacity"] - 1) > 0.02:
        at.append(f"opacity {p['enter_opacity']:.2f}")
    if abs(p["enter_dx"]) > 0.002 or abs(p["enter_dy"]) > 0.002:
        at.append(f"moved {p['enter_dx']:+.3f},{p['enter_dy']:+.3f} of the frame")
    style = f" ({p['enter_style']})" if p.get("enter_style") else ""
    return f"comes in{style} over {p['enter_dur']:.3f} s" + (", at first " + ", ".join(at) if at else "")


def captions_md(idx, A):
    caps = [e for e in A["scene_entities"] if e["kind"] == "subtitle"]
    if not caps:
        return ["No captions read."]
    L = ["| Caption | Words | On | Off | Times from |", "|---|---|---|---|---|"]
    for e in caps:
        for c in e.get("_cues") or [{"text": e["params"]["text"], "time_range": e["time_range"], "from": ""}]:
            frm = "read on frames" if c.get("from") == "read" else f"measured ({c.get('from')})"
            L.append(
                f"| {e['id']} | “{cell(c['text'])}” | {ms(c['time_range'][0])} s | {ms(c['time_range'][1])} s | {frm} |"
            )
    L.append("")
    for e in caps:
        of = f" (the caption of {e['params']['voice_anchor']})" if e["params"].get("voice_anchor") else ""
        enter = entrance_words(e["params"])
        L.append(f"- {e['id']}{of}: {style_words(e)}" + (f"; {enter}" if enter else "") + ".")
    return L


def graphics_md(idx, A):
    grs = [e for e in A["scene_entities"] if e["kind"] == "graphic"]
    if not grs:
        return ["No graphics read."]
    L = ["| Graphic | What | Box | On | Off | Times from |", "|---|---|---|---|---|---|"]
    for e in grs:
        p, src = e["params"], e["_src"]
        if "x_ratio" in p:
            box = f"{p['x_ratio']:.3f},{p['y_ratio']:.3f},{p['x_ratio'] + p['width_ratio']:.3f},"
            box += f"{p['y_ratio'] + p['height_ratio']:.3f}" + (
                " (read)" if src.get("params.x_ratio") == "seen" else ""
            )
        else:
            box = "not measured"
        frm = "read on frames" if src.get("time_range") == "seen" else "measured"
        a, b = e["time_range"]
        L.append(f"| {e['id']} | {cell(e.get('what') or '')} | {box} | {ms(a)} s | {ms(b)} s | {frm} |")
    L.append("")
    for e in grs:
        p = e["params"]
        said = [str(v).strip() for v in (p.get("inline_text") or {}).values() if str(v).strip()]
        enter = entrance_words(p)
        bits = [p.get("description", "").strip().rstrip(".")]
        bits += ["the words on it: " + ", ".join(f"“{x}”" for x in said)] if said else []
        bits += [enter] if enter else []
        bits += ["one pane of a split screen"] if p.get("split") else []
        bits = [x for x in bits if x]
        if bits:
            L.append(f"- {e['id']}: " + "; ".join(bits) + ".")
    return L


# ----------------------------------------------------------------------------- sound
def sound_md(idx, A):
    au = A["audio"].get("sound")
    if not au:
        return ["The video has no audio track." if not idx["facts"].get("has_audio") else "Not measured."]
    heard = (A["_local"].get("stages") or {}).get("speech_recognition", {}).get("state") == "ran"
    L = ["Measured on the mixed track: numbers, not what the sound is."]
    lo = au.get("loudness") or {}
    parts = [
        f"{what} {lo[k]:.1f} {unit}"
        for k, what, unit in (
            ("integrated_lufs", "integrated", "LUFS"),
            ("range_lu", "loudness range", "LU"),
            ("true_peak_dbtp", "true peak", "dBTP"),
        )
        if lo.get(k) is not None
    ]
    lt = lo.get("loudest_10ms")
    if lt:
        band = max(lt[2], key=lt[2].get)
        per = lt[3] if len(lt) > 3 else None
        parts.append(
            f"the loudest 10 ms {lt[1]:.0f} dB at {lt[0]:.2f} s, most of it in the {band} band"
            + (f" (a 40 ms frame over it repeats at {per[0]} Hz)" if per else "")
        )
    L.append("- Loudness: " + ("; ".join(parts) if parts else "not measured") + ".")
    uv = au.get("under_voice") or {}
    if uv.get("pauses") is not None and "speech_db" in uv:
        fl = [f for _, _, f, _ in uv["pauses"]]
        reach = []
        if len(fl) > PAUSES_LISTED:  # the range and the median; every pause is in riffsheet.json
            floors = f"from {min(fl):.0f} to {max(fl):.0f} dB, median {sorted(fl)[len(fl) // 2]:.0f} dB"
            # and, last on the line, where each kind lies, from its earliest pause to its latest: the verdict covers
            # only their time
            kinds = (("continues", "stay up"), ("silent", "fall to near silence"), ("between", "stay in between"))
            for kind, what in kinds:
                ps = [(a, b) for a, b, _, k in uv["pauses"] if k == kind]
                if ps:
                    at = f"from {min(a for a, _ in ps):.2f} to {max(b for _, b in ps):.2f} s"
                    reach.append(f"{'the pauses that' if not reach else 'those that'} {what} lie {at}")
        else:
            floors = ", ".join(f"{a:.2f}–{b:.2f} s {f:.0f} dB" for a, b, f, _ in uv["pauses"]) or "none"
        bq = au.get("bands_in_quiet")
        together = (
            f"; in them together {bq['full']:.0f} dB ({uv['speech_db'] - bq['full']:.0f} dB under the speech): sub "
            f"{bq['sub']:.0f}, low {bq['low']:.0f}, mid {bq['mid']:.0f}, high {bq['high']:.0f} dB"
            if bq
            else ""
        )
        pw = au.get("pause_windows")
        held = (
            "; over their windows, "
            + " and ".join(
                f"{what} {pw[k][0]:.2f} to {pw[k][2]:.2f} (median {pw[k][1]:.2f})"
                for k, what in (("pitch_stability", "pitch stability"), ("harmonic_ratio", "harmonic ratio"))
                if k in pw
            )
            if pw
            else ""
        )
        L.append(
            f"- Speech: median {uv['speech_db']:.0f} dB. Under the voice: {UNDER_WORDS[uv['verdict']]} ("
            f"{uv.get('continues', 0)} of {len(uv['pauses'])} pauses stay within 20 dB of the speech, "
            f"{uv.get('silent', 0)} fall to near silence{apart_text(uv['pauses'])}); the quietest 20 ms of each pause: "
            f"{floors}{together}{held}" + ("; " + ", ".join(reach) if reach else "") + "."
        )
    elif heard:
        L.append("- Under the voice: not measured (no pause between the words to measure it in).")
    if "no_word" in au:
        nw = ", ".join(f"{a:.2f}–{b:.2f} s {k}" for a, b, k in au["no_word"]) or "none"
        L.append(f"- Sound no word holds (a breath, a hum, a click, an effect, or words the transcript lacks): {nw}.")
    ev = au.get("events_no_word") or []
    # set against the spoken lines' words only (build.events_no_word): said so where other words were left out
    lined = sum(len(v.get("_words") or []) for v in A["audio"]["voice_segments"])
    what = (
        "Rises and drops (the words are not known)"
        if not heard
        else "Rises and drops with no word of a spoken line under them"
        if lined < len(idx.get("_words") or [])
        else "Rises and drops with no word under them"
    )
    L.append(f"- {what}: " + (", ".join(event_text(e) for e in ev) or "none") + ".")
    p = au.get("pulse")
    if p is not None:
        if "why" in p:
            L.append(f"- Pulse: not measured: {p['why']}.")
        else:
            verdict = "repeats more than chance" if p["score"] > p["chance"] else "no period repeats more than chance"
            L.append(
                f"- Pulse (onsets repeating at one period): strongest every {p['period_s']:.2f} s in the {p['band']} "
                f"band, {p['score']:.2f} against a chance of {p['chance']:.2f}: {verdict}."
            )
    e = au.get("end")
    if e:
        frm = f" from {e['from_s']:.2f} s" if e["state"] == "quiet" and e.get("from_s") is not None else ""
        L.append(
            f"- End: the track ends at {e['end_s']:.3f} s {END_WORDS.get(e['state'], e['state'])}{frm}; its last "
            f"20 ms {e['last_20ms_db']:.0f} dB."
        )
    if "mono" in au:
        L.append(
            "- Channels: one, or two the same."
            if au["mono"]
            else f"- Channels: two; what differs between them is {au['side_under_mix_db']:.0f} dB under the mix."
        )
    sp = A["_local"].get("sound_at_picture")
    if sp:
        for key, what in (
            ("cuts", "At the shot changes"),
            ("flashes", "At the flashes and dips"),
            ("captions", "At caption appearances"),
        ):
            g = sp.get(key)
            if g and g["changes"]:
                L.append(f"- {what}: {g['summary']}.")
    return L


TABLES = {"shots": shots_md, "lines": lines_md, "captions": captions_md, "graphics": graphics_md, "sound": sound_md}


def checks_md(A):
    """The times the analysis read that the tool's edges do not agree with, or could not check."""
    cs = A["_local"].get("checks") or []
    if not cs:
        return []
    n = A["_local"]["check_counts"]
    L = [
        "## Checks",
        "",
        f"Times the analysis read on frames, set against the same item's measured edge (the reading stands): "
        f"{n['agrees']} agree, {n['differs']} differ, {n['not measured']} not measured.",
    ]
    rows = [c for c in cs if c["state"] != "agrees"]
    if rows:
        L.append("")
    for c in rows:
        if c["state"] == "not measured":
            L.append(f"- {c['item']} {c['what']}: read {ms(c['read'])} s; not measured ({c['why']}).")
        else:
            way = "later" if c["measured"] > c["read"] else "earlier"
            L.append(
                f"- {c['item']} {c['what']}: read {ms(c['read'])} s; measured {ms(c['measured'])} s ({c['edge']}), "
                f"{c['frames']} frame{'s' * (c['frames'] != 1)} {way}."
            )
    return L


def report_md(idx, A):
    """riffsheet.md: a title and the headline, the account with each placeholder replaced by its table, the tables
    its placeholders lack, and the time checks."""
    title = os.path.splitext(os.path.basename(idx["video"]))[0]
    tables = {k: "\n".join(fn(idx, A)) for k, fn in TABLES.items()}
    body = A.get("account") or ""
    found = set()

    def put(m):
        found.add(m.group(1))
        return tables[m.group(1)]

    body = re.sub(r"\{\{(" + "|".join(PLACEHOLDERS) + r")\}\}", put, body).strip()
    shots = len(idx["shots"]) - sum(1 for w in A["_local"].get("withdrawn") or [] if w.get("shot"))  # as the table
    L = [f"# {title}", "", headline(A["metadata"], shots, len(A["audio"]["voice_segments"]))]
    if body:
        L += ["", body]
    for k in PLACEHOLDERS:
        if k not in found:
            L += ["", f"## {HEADINGS[k]}", "", tables[k]]
    checks = checks_md(A)
    if checks:
        L += [""] + checks
    return "\n".join(L) + "\n"
