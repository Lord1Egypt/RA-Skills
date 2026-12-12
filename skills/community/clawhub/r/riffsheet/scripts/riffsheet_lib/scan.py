"""`scan`: everything up front, and summary.txt."""

import math
import os
import shlex
import shutil
import statistics
import time

from . import VERSION, util
from .audio import (
    ONSET_BLOCK_S,
    SOUND_WORDS,
    change_noun,
    measure_audio,
    sound_at_picture,
    sound_at_summary,
)
from .camera import HOLD_S, MOVE_MIN, SHAKE, TURN, camera_words, measure_camera
from .capabilities import STAGE_RECORDS, model_option, stage_lines, stages_of, untested_lines
from .constants import LONG_VIDEO_S, REGION_SETTLE_MIN, STEP_X, STILL_LOCKED
from .elements import element_candidates, element_line, element_record, find_panes
from .framing import LINE_MARGIN, LINE_MIN, PLACE_ROWS, framing_words
from .media import extract_cells, probe, run, run_timeout_for, set_timeout
from .picture import (
    FIX_MOVING,
    FLASHES,
    STEP_SIDE,
    between_frames,
    between_line,
    find_events,
    fixed_layers,
    flat_line,
    inside_frames,
    jump_cuts,
    measure_picture,
    name_changes,
    region_settles,
    still_of_shot,
    text_regions,
)
from .scandir import forget_followups, label_word, nearest_frame, scratch_dir
from .sheets import cell_dims, compose, fit_cell, label_fs, wrap
from .sound import load_sound, measure_sound, record_sound, sound_block
from .transcript import join_words, load_words, speech_doubt, words_in
from .util import InThread, die, even, fmt_t, warn, write_json, write_text
from .voice import held_spans, measure_voice, voice_lines

# ----------------------------------------------------------------------------- scan
OVERVIEW_STEP_S = 0.5  # the overview shows a frame every half second ...
OVERVIEW_CELLS = 54  # ... up to this many cells (27 s); longer clips step further, in quarter seconds
OVERVIEW_LONG_SIDE = (427, 400)  # overview cell long side, portrait and landscape: 3 sheets of 18 fit the cap
REP_FROM, REP_TO = 0.2, 0.8  # a shot's frame is picked from this part of it, away from its edges
SHOT_FONT = 22  # label font size on the one large frame per shot
EVENT_LONG_SIDE = 256  # cell long side on the change-events sheet
EVENT_CELLS_MAX = 6  # a change over more frames is shown by the frame before, 4 across it, and the frame after
JUMP_LONG_SIDE = 560  # cell long side on the possible-jump-cuts sheet (before and after side by side)
# scan time, roughly: this many seconds per second of 720x1280 video (used only to warn on long clips)
SCAN_S_PER_S = 0.35


def overview_step(dur):
    return OVERVIEW_STEP_S if dur <= OVERVIEW_STEP_S * OVERVIEW_CELLS else math.ceil(dur / OVERVIEW_CELLS / 0.25) * 0.25


def long_video_warning(info):
    dur = info["duration_s"]
    est = max(1, round(dur * SCAN_S_PER_S * info["width"] * info["height"] / (720 * 1280) / 60))
    warn(
        f"{dur:.0f} s video; riffsheet is made for short clips (up to about a minute). scan decodes "
        f"every frame several times (expect roughly {est} min or more); the overview samples every "
        f"{overview_step(dur):g} s instead of 0.5 s; `text`, `element`, `frames` and "
        f"`mouth` hold every frame of their area in memory (give `text` and `frames` --from/--to to "
        f"cover only the part you need)"
    )


def frame_facts(info, pts):
    """Frame count, interval range, variable frame rate and the video's duration from the true timestamps."""
    N = len(pts)
    info["frames"] = N
    ints = [round(pts[i] - pts[i - 1], 4) for i in range(1, N)]
    info["frame_interval_s"] = {"min": min(ints), "max": max(ints)} if ints else None
    info["variable_frame_rate"] = bool(ints) and (max(ints) - min(ints) > 0.002)
    info["duration_video_s"] = round(pts[-1] + (statistics.median(ints) if ints else 0), 3)


MOVES_SHOWN = 4  # moves per shot on the SHOTS line (the largest; all of them are in index.json)


def framing_line(rec):
    """A shot change's framing on the SHOTS line."""
    words = framing_words(rec)
    if rec.get("same_framing") and rec["change"] != "same size":
        box = ",".join(f"{v:.2f}" for v in rec["crop"])
        whose = "before" if rec["change"] == "pushed in" else "after"
        words += f" (box {box} of the frame {whose})"
    elif rec.get("same_framing"):
        words += f" (moved {rec['offset'][0]:+.3f},{rec['offset'][1]:+.3f})"
    return words


def find_shots(M, events, info):
    """Shots = spans between whole-picture changes of picture (a flash or dip over one framing starts
    none), each with how it comes in (`in_by`: cut, fade or dissolve), a representative frame (the
    stillest one in its middle part) and how still its camera is."""
    pts, g = M["pts"], M["g"]
    N = len(pts)
    cuts = [e for e in events if e["kind"] == "cut"]
    bounds = [0] + [e["frame"] for e in cuts] + [N]
    shots = []
    for k in range(len(bounds) - 1):
        s, e = bounds[k], bounds[k + 1]  # frames s .. e-1
        if k > 0:
            ce = cuts[k - 1]
            s_eff = ce["span_frames"][1] + 1 if ce["onset"] == "gradual" else s
        else:
            s_eff = s
        s_eff = min(s_eff, e - 1)
        # a gradual change into the next shot is its own: with a switch frame inside it (picture.switch_frame) the next
        # shot starts there, and this shot's frames of the change, before it, are left out as the next shot's are
        nxt = cuts[k] if k < len(cuts) else None
        e_clean = max(s_eff + 1, nxt["span_frames"][0]) if nxt and nxt["onset"] == "gradual" else e
        L = e_clean - s_eff
        lo, hi = s_eff + int(L * REP_FROM), s_eff + max(1, int(L * REP_TO))
        rng = range(lo, max(lo + 1, hi))
        rep = min(rng, key=lambda i: g[i] + (g[i + 1] if i + 1 < N else 0) + (abs(i - (lo + hi) / 2) * 1e-6))
        end_t = pts[e] if e < N else info["duration_video_s"]
        shots.append(
            {
                "id": f"S{k + 1}",
                "start": round(pts[s], 3),
                "end": round(end_t, 3),
                **({"in_by": cuts[k - 1]["transition"]} if k > 0 else {}),
                "frames": [s, e - 1],
                "rep_frame": rep,
                "rep_t": round(pts[rep], 3),
                "inner_events": [x["id"] for x in events if x["kind"] != "cut" and s <= x["frame"] < e],
                **still_of_shot(M, s_eff + 2, e_clean - 1),
            }
        )
    return shots


def flash_words(e, box):
    """A flash or dip's row under the changes that are not cuts: its own frames (the lighter or darker
    ones), the share of the picture that changed across it, and what that means."""
    rows = e["between"]
    a, b = rows[0], rows[-1]
    own = (
        f"{fmt_t(a['t'])} s #{a['frame']}"
        if a is b
        else f"{fmt_t(a['t'])}–{fmt_t(b['t'])} s #{a['frame']}–#{b['frame']}"
    )
    across = f"{own}, {e['changed_across']:.2f} of the picture changed from the frame before to the frame after"
    back = "the same framing comes back" + (", the box changed" if e["box"] else "")
    turns = "lighter" if e["kind"] == "flash" else "darker"
    return (
        across + (f", {box}" if e["box"] else ""),
        f"the whole picture turns {turns} and {back}: not a cut, no new shot",
    )


def jump_words(e):
    """How a jump cut inside one framing is described in the summary."""
    b = ",".join(f"{x:.2f}" for x in e["box"])
    alone = "; " + one_frame_words(e) + ";" if e.get("one_frame") else ","
    return (
        f"jump cut (only box {b} changed, {e['changed_fraction']:.2f} of the frame{alone} its colors "
        f"{e['jump_cut']['same_colors']:.2f} alike: the same scene rearranged, check on events.jpg)"
    )


def one_frame_words(e):
    """What a change found by the region that changes in one frame (picture.step_events) measured there."""
    of = e["one_frame"]
    b = ",".join(f"{x:.2f}" for x in of["box"])
    x = f"at least {of['x']:g}x its change" if of["x"] is not None else "with no change"
    return (
        f"in that frame alone {of['share']:.2f} of the frame (box {b}), {x} into each of the {STEP_SIDE} frames before "
        f"and after it; the rest of the picture {e['rest_still']:.2f} still"
    )


def gradual_words(e):
    """How a gradual change named a cut comes in: where the picture switches inside it (picture.switch_frame), or
    that no switch frame is measured."""
    a, b = e["span"]
    sw = e.get("switch")
    if sw:
        x = f"{sw['x']:g}x the largest" if sw["x"] is not None else "with none"
        return (
            f"cut at {fmt_t(sw['t'])} s #{sw['frame']} inside a gradual change {fmt_t(a)}–{fmt_t(b)} s (the "
            f"picture's change into it {x} into the {STEP_SIDE} frames before and after it; the change's frames before "
            f"it end the shot before, and neither shot's camera measures the change's frames)"
        )
    steps = e.get("switch_steps") or []
    which = "no frame of it changes" if not steps else "frames " + ", ".join(f"#{p}" for p in steps) + " each change"
    return (
        f"gradual change {fmt_t(a)}–{fmt_t(b)} s, peak {fmt_t(e['peak_t'])} s, no switch frame measured ({which} "
        f"{STEP_X:g}x as much as each of the {STEP_SIDE} frames before and after it)"
    )


def sound_at_cuts(audio, events, info, pts):
    """Which shot changes (cuts, fades, dissolves) a sound event falls on (audio.sound_at), and under
    `flashes` the same for the flashes and dips, within one frame interval plus the 10 ms the onsets are
    refined to: a change is known to the frame, an onset to 10 ms."""
    if not audio:
        return None
    fi = statistics.median(pts[i] - pts[i - 1] for i in range(1, len(pts)))
    tol, dur = round(fi + ONSET_BLOCK_S, 3), info["duration_video_s"]
    cuts = [{"id": e["id"], "kind": e["transition"], "span": e["span"]} for e in events if e["kind"] == "cut"]
    flashes = [{"id": e["id"], "kind": e["kind"], "span": e["span"]} for e in events if e["kind"] in FLASHES]
    res = sound_at_picture(cuts, audio["events"], tol, dur)
    res["flashes"] = sound_at_picture(flashes, audio["events"], tol, dur)
    return res


def sound_at_how(x):
    """How far an event on a change lies from its first frame, and for a rise or drop each band's change."""
    bands = x.get("bands")
    return (
        f"{x['dt']:+.2f} s"
        + (f", climbing until {x['until']:.2f} s" if x.get("until") else "")
        + ("; " + ", ".join(f"{b} {v[0]:+.0f} dB" for b, v in bands.items()) if bands else "")
    )


def sound_at_lines(res):
    """The scan summary's lines for sound_at_cuts."""
    fl = res.get("flashes") or {"changes": []}
    L = [
        "SOUND AT THE CUTS (measured: a sound event's onset, on 10 ms levels, within one frame interval plus "
        "10 ms of the change, with each band's change; `inside the climb of` = a rise still climbing at it, not "
        "counted as on it; times only, not what the sound is)",
        "  " + sound_at_summary(res, change_noun(res["changes"], "cuts", "shot changes")),
    ]
    if fl["changes"]:
        noun = change_noun(fl["changes"], "flashes or dips", "flashes and dips")
        L.append("  " + sound_at_summary(fl, noun) + " (a flash or dip starts no shot)")
    for c in sorted(res["changes"] + fl["changes"], key=lambda c: c["span"][0]):
        a, b = c["span"]
        when = f"{fmt_t(a)} s" if a == b else f"{fmt_t(a)}–{fmt_t(b)} s"
        if c["on"]:
            what = "on " + ", ".join(f"{SOUND_WORDS[x['type']]} {x['t']:.2f} s ({sound_at_how(x)})" for x in c["on"])
        elif c["nearest"]:
            x = c["nearest"]
            what = f"no sound event on it; nearest {SOUND_WORDS[x['type']]} {x['t']:.2f} s ({x['dt']:+.2f} s)"
        else:
            what = "no sound event within 1 s"
        if c.get("inside"):
            what += "; inside the climb of " + ", ".join(
                f"rise {x['t']:.2f} s ({sound_at_how(x)})" for x in c["inside"]
            )
        L.append(f"  {c['id']} {c['kind']} {when}: {what}")
    return L


def overview_sheets(video, info, pts, shots, words, out, tmp, step):
    """A frame every `step` seconds (and one per shot shorter than that), labeled with the words said."""
    dur = info["duration_video_s"]
    targets, k = [], 0
    while k * step < dur - 1e-6:
        targets.append(k * step)
        k += 1
    ov = set(nearest_frame(pts, t) for t in targets)
    for sh in shots:  # a shot shorter than the step still gets one cell
        if not any(sh["frames"][0] <= i <= sh["frames"][1] for i in ov):
            ov.add(sh["frames"][0])
    ov = sorted(ov)
    cw, ch, _ = cell_dims(
        info, None, OVERVIEW_LONG_SIDE[0] if info["height"] >= info["width"] else OVERVIEW_LONG_SIDE[1]
    )
    cellmap = extract_cells(video, ov, None, cw, ch, tmp, "ov", info)
    shot_of = {}
    for sh in shots:
        for i in range(sh["frames"][0], sh["frames"][1] + 1):
            shot_of[i] = sh["id"]
    cells = []
    for j, i in enumerate(ov):
        nxt = pts[ov[j + 1]] if j + 1 < len(ov) else dur
        said = join_words(words_in(words, pts[i], nxt)) if words else ""
        first = shot_of.get(i) if any(sh["frames"][0] == i for sh in shots) else None
        head = f"{fmt_t(pts[i])}  #{i}  {shot_of.get(i, '')}" + ("  ◀new shot" if first and i > 0 else "")
        cells.append(
            {"path": cellmap[i], "lines": [head] + wrap(said, cw - 8, label_fs(cw), 2), "hi": bool(first and i > 0)}
        )
    imgs = compose(cells, cw, ch, 3, os.path.join(out, "overview"), tmp, grid=True)
    for im in imgs:
        im["kind"] = "overview"
    return imgs


def shot_frames(video, info, pts, shots, words, out, tmp):
    """One large frame per shot (never upscaled), at shots/shot_NN.jpg."""
    label_big = 2 * round(SHOT_FONT * 1.25) + 6
    cwb = min(fit_cell(info["width"] / info["height"], label_big), even(info["width"]))  # never upscale
    chb = round(cwb * info["height"] / info["width"] / 2) * 2
    cellmap = extract_cells(video, [sh["rep_frame"] for sh in shots], None, cwb, chb, tmp, "shot", info)
    images = []
    for sh in shots:
        i = sh["rep_frame"]
        said = label_word(words, pts[i]) if words else ""
        lines = [f"{sh['id']}  {fmt_t(sh['start'])}–{fmt_t(sh['end'])}   frame {fmt_t(pts[i])}  #{i}   {said}"]
        im = compose(
            [{"path": cellmap[i], "lines": lines}],
            cwb,
            chb,
            1,
            os.path.join(out, "shots", f"shot_{sh['id'][1:].zfill(2)}"),
            tmp,
        )[0]
        im["kind"] = "shot"
        im["shot"] = sh["id"]
        sh["image"] = os.path.relpath(im["path"], out)
        images.append(im)
    return images


def event_frames(ev, N):
    """The frames shown for one change: two before to one after; a long gradual change is shown by the
    frame before, four frames across it (its peak kept) and the frame after."""
    s, e = ev["span_frames"]
    fr = list(range(max(0, s - 2), min(N, e + 2)))
    if len(fr) <= EVENT_CELLS_MAX:
        return fr
    inside = list(range(s, e + 1))
    pick = {inside[round(x * (len(inside) - 1) / 3)] for x in range(4)} | {ev["peak_frame"]}
    pick = sorted(pick)
    while len(pick) > 4:
        pick.remove(
            min(
                (x for x in pick if x != ev["peak_frame"]),
                key=lambda x: min(abs(x - y) for y in pick if y != x),
            )
        )
    return [max(0, s - 1)] + pick + [min(N - 1, e + 1)]


def blank_cell(ew, eh, tmp):
    """A gray cell that pads short rows of the events sheet."""
    blank = os.path.join(tmp, "blank.png")
    r = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color=c=0x3a3a3a:s={ew}x{eh}",
            "-frames:v",
            "1",
            blank,
        ]
    )
    if r.returncode != 0:
        die("blank cell failed: " + r.stderr.decode()[-400:])
    return blank


def event_sheets(video, info, pts, events, words, out, tmp):
    """Change events: one row of frames around each, the change box outlined on its peak frame."""
    if not events:
        return []
    N = len(pts)
    ew, eh, _ = cell_dims(info, None, EVENT_LONG_SIDE)
    rows_cells, need = [], set()
    for ev in events:
        fr = event_frames(ev, N)
        rows_cells.append((ev, fr))
        need.update(fr)
    cellmap = extract_cells(video, sorted(need), None, ew, eh, tmp, "ev", info)
    width = max(len(fr) for _, fr in rows_cells)
    blank = blank_cell(ew, eh, tmp)
    cells = []
    for ev, fr in rows_cells:
        for i in fr:
            mark = i == ev["peak_frame"]
            l1 = f"{fmt_t(pts[i])} #{i}"
            l2 = (
                f"{ev['id']} {ev.get('transition') or ev['kind']}"
                if mark
                else (label_word(words, pts[i]) if words else "")
            )
            cells.append(
                {
                    "path": cellmap[i],
                    "lines": [l1, l2],
                    "hi": mark,
                    "box": ev["box"] if (mark and ev["box"]) else None,
                }
            )
        for _ in range(width - len(fr)):
            cells.append({"path": blank, "lines": []})
    imgs = compose(cells, ew, eh, 2, os.path.join(out, "events"), tmp, cols_hint=width)
    for im in imgs:
        im["kind"] = "events"
    return imgs


def jump_frames(ev):
    """The frame before and the frame after a possible jump cut: around its one changed frame, or, under a
    flash or dip, the frames either side of it."""
    if ev["kind"] in FLASHES:
        return ev["span_frames"][0] - 1, ev["span_frames"][1]
    return max(0, ev["peak_frame"] - 1), ev["peak_frame"]


def jump_sheets(video, info, pts, events, words, out, tmp):
    """Possible jump cuts: a small area changes in one frame (a hand or object jumps) while the rest of
    the picture holds, or part of the picture changed under a flash or dip. Not classified: the agent
    compares the frame before and after."""
    jumps = [
        ev
        for ev in events
        if (ev["kind"] == "local" and ev["onset"] == "abrupt") or (ev["kind"] in FLASHES and ev["box"])
    ]
    for ev in jumps:
        ev["possible_jump_cut"] = True
    if not jumps:
        return []
    jw, jh, _ = cell_dims(info, None, JUMP_LONG_SIDE)
    need = sorted({i for ev in jumps for i in jump_frames(ev)})
    cellmap = extract_cells(video, need, None, jw, jh, tmp, "jc", info)
    cells = []
    for ev in jumps:
        for i, tag in zip(jump_frames(ev), ("before", "after")):
            cells.append(
                {
                    "path": cellmap[i],
                    "box": ev["box"],
                    "hi": tag == "after",
                    "lines": [
                        f"{ev['id']} {tag}  {fmt_t(pts[i])} #{i}",
                        label_word(words, pts[i]) if words else "",
                    ],
                }
            )
    imgs = compose(cells, jw, jh, 2, os.path.join(out, "jumps"), tmp, cols_hint=2)
    for im in imgs:
        im["kind"] = "jumps"
    return imgs


def cmd_scan(a):
    t0 = time.time()
    video = os.path.abspath(a.video)
    # inputs are checked before the output folder is made, so a bad input leaves nothing behind
    info = probe(video)
    words, tmeta = load_words(a.transcript)
    if a.transcript_by and not a.transcript:
        die("--transcript-by says what made the transcript given with --transcript; there is none")
    stages = {k: record(info, tmeta, a.transcript_by) for k, record in STAGE_RECORDS.items()}
    if tmeta and tmeta.get("stage"):  # transcribe's record of why it made no transcript: no words in it
        tmeta = None
    set_timeout(run_timeout_for(info["duration_s"]))
    if info["duration_s"] > LONG_VIDEO_S:
        long_video_warning(info)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    for sub in ("shots", "look"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    tmp = scratch_dir(out, "scan")
    # ---- measure: the picture's changes, then what holds and what sounds
    M = measure_picture(video, info, tmp)
    pts = M["pts"]
    N = len(pts)
    frame_facts(info, pts)
    events, base = find_events(M, info)
    jump_cuts(video, info, events, tmp)
    F = inside_frames(video, info, events, tmp)
    between_frames(M, events, F)
    name_changes(video, info, M, events, F, tmp)
    shots = find_shots(M, events, info)
    # the camera (at each shot change, the same framing shown larger or smaller, or another picture; within each
    # shot, the whole picture's path from frame to frame), measured while the rest waits on ffmpeg
    camera = InThread(measure_camera, video, info, pts, events, shots, os.path.join(tmp, "camera"))
    regions = region_settles(video, info, text_regions(M, events, base, info), N)
    fixed = fixed_layers(video, info, M["pts"], tmp)
    # each word's start and end measured on the sound (the recognizer's kept), before anything is set against them;
    # a cut in one frame marks where a jump cut may splice the sound, known to a frame
    hard = [e["t"] for e in events if e["kind"] == "cut" and e["transition"] == "cut" and e["onset"] == "abrupt"]
    fi = statistics.median(pts[i] - pts[i - 1] for i in range(1, N)) if N > 1 else 0.0
    voice = measure_voice(video, words, tmeta, hard, fi) if words and info["has_audio"] else None
    voice = voice or ({"state": "not_measured", "why": "the clip has no audio track"} if words else None)
    measured = bool(voice) and voice.get("state") == "measured"
    # the sound measures set what they find against the words (voice.held_spans)
    held = held_spans(words, voice)
    audio = measure_audio(video, held, measured) if info["has_audio"] else None
    sound = measure_sound(video, held, audio["quiet"]["stretches"]) if audio else None
    # ---- split layouts and drawn elements, measured (offered to the agent as ready regions)
    panes = find_panes(video, info, pts, events, shots, tmp)
    elements = element_candidates(video, info, pts, shots, events, fixed, tmp, regions=regions, panes=panes)
    # ---- the default pictures
    step = overview_step(info["duration_video_s"])
    images = overview_sheets(video, info, pts, shots, words, out, tmp, step)
    images += shot_frames(video, info, pts, shots, words, out, tmp)
    images += event_sheets(video, info, pts, events, words, out, tmp)
    images += jump_sheets(video, info, pts, events, words, out, tmp)
    for im in images:
        im["path"] = os.path.relpath(im["path"], out)
    framings, cams = camera.result()
    for e in events:
        if e["kind"] == "cut" and e["frame"] in framings:
            e["framing"] = framings[e["frame"]]
    for sh, cam in zip(shots, cams):
        sh["camera"] = cam
    tmeta_out = {"language": tmeta["language"], "words": len(words), "lines": tmeta["lines"]} if tmeta else None
    if tmeta and "language_probability" in tmeta:
        tmeta_out["language_probability"] = tmeta["language_probability"]
    index = {
        "tool": "riffsheet",
        "version": VERSION,
        "video": video,
        "transcript": os.path.abspath(a.transcript) if a.transcript else None,
        "facts": info,
        "transcript_meta": tmeta_out,
        "stages": stages,
        "shots": shots,
        "events": events,
        "text_regions": regions,
        "fixed_layers": fixed,
        "panes": panes,
        "elements": elements,
        "scdet": [{"t": round(t, 3), "score": s} for t, s in M["scdet"]],
        "voice": voice,
        "audio": audio,
        "sound_at_cuts": sound_at_cuts(audio, events, info, pts),
        "images": images,
        "default_image_tokens": sum(im["tokens"] for im in images),
        "overview_step_s": step,
        "_words": words,
    }
    # the records and pictures follow-up commands wrote belong to the video they were made for, and so do the earlier
    # scan's element records and pictures
    forget_followups(out, keep=[im["path"] for im in images])
    for m in elements:  # written after them: an element of this scan may have the id of an earlier one
        write_json(
            os.path.join(out, "look", m["id"] + ".json"), element_record(m, m["id"]), indent=1, ensure_ascii=False
        )
    write_json(os.path.join(out, "frames.json"), {"pts": pts})
    record_sound(out, sound)  # DIR/sound.json (none: no audio)
    index["scan_seconds"] = round(time.time() - t0, 2)
    write_json(os.path.join(out, "index.json"), index, indent=1, ensure_ascii=False)
    summ = summary_text(index, out)
    write_text(os.path.join(out, "summary.txt"), summ)
    shutil.rmtree(tmp, ignore_errors=True)
    print(summ)
    # build's default output is a finished result, kept; said here because until the next build it reads as
    # this scan's (printed only: summary.txt would go on saying it after that build)
    built = [f for f in ("riffsheet.json", "riffsheet.md") if os.path.isfile(os.path.join(out, "out", f))]
    if built:
        print(
            f"EARLIER RESULT: {os.path.join(out, 'out')} holds {' and '.join(built)} built before this scan, not "
            f"from it; a `build` with readings or an account that writes there replaces them, and one that stops "
            f"removes them"
        )


def summary_text(ix, out):
    CMD = util.CMD  # read when called: the entry script sets it after this module is imported
    f = ix["facts"]
    L = []
    L.append(f"riffsheet  {os.path.basename(ix['video'])}  -> {out}")
    vfr = "VARIABLE frame rate" if f["variable_frame_rate"] else "constant frame rate"
    L.append(
        f"{f['duration_video_s']} s, {f['width']}x{f['height']}, {f['frames']} frames, {vfr} "
        f"(avg {f['fps_avg']} fps), audio {'yes' if f['has_audio'] else 'no'}"
    )
    tm = ix.get("transcript_meta")
    if tm:
        L.append(f"transcript: {tm['words']} words, {len(tm['lines'])} lines, language {tm['language']}")
        L += voice_lines(ix)
        for ln in tm["lines"]:
            doubt = speech_doubt(ln, tm)
            ii = [i for i, w in enumerate(ix["_words"]) if w["seg"] == ln["i"]]
            if doubt and ii:
                L.append(
                    f"POSSIBLY NOT SPEECH: words {ii[0]}-{ii[-1]} (L{ln['i']}, {fmt_t(ln['start'])}–"
                    f"{fmt_t(ln['end'])} s), by the recognizer's own estimates (not measurements of the sound): "
                    f"{doubt}. Check the mouth before taking them as speech: {CMD} mouth {shlex.quote(out)} "
                    f"--box x0,y0,x1,y1 --words {ii[0]}-{ii[-1]}; if their language is not the on-screen text's, "
                    f"also run {CMD} transcribe {shlex.quote(ix['video'])} --out T_xx.json --language xx"
                    f"{model_option(ix)} --compare {shlex.quote(ix['transcript'] or 'T.json')} (xx: the on-screen "
                    "text's language code)"
                )
    for line in untested_lines(stages_of(ix)):
        L.append("TRANSCRIPT: " + line)
    heard = stages_of(ix)["speech_recognition"]["state"] == "ran"  # words known: sound is set against them
    for line in stage_lines(stages_of(ix), f):
        L.append("NOT IN THIS SCAN: " + line + " `check VIDEO` says what it needs.")
    L.append("Times are true frame timestamps in seconds; #n = decoder frame number (0-based).")
    L.append("")
    L.append(
        "SHOTS (a shot starts where the whole picture changes to another picture: by a cut; a fade, through a "
        "frame of one level or a frame lighter or darker than both pictures; or a dissolve, each frame inside a "
        "mix of the two; or at a jump cut: in one frame a tenth of the picture or more changes while the rest "
        "holds, and its colors stay alike. A flash or dip after which the same framing comes back starts none: it "
        "is listed with the changes below). Found where the whole picture's change spikes in one frame [spike], by "
        "scene detection [scdet], or where a region changes in that frame alone [step]: at least half of the cells "
        f"that change in that frame change {STEP_X:g}x as much as into each of the {STEP_SIDE} frames before and after "
        "(two, so a frame shown "
        f"twice does not make motion look like a jump), the region is a local change of a tenth of the frame or more "
        f"and the rest of the picture holds ({STILL_LOCKED:.2f} of it or more pixel-still, as a locked camera reads), "
        "then tested as a jump cut. A gradual change named a cut happens at the frame inside it whose "
        f"whole-picture change is {STEP_X:g}x the largest into the {STEP_SIDE} frames before and after it, the switch "
        "(a cut hidden in a whip pan's blur); with none, or more than one, no switch frame is measured. "
        "still = share of the picture whose pixels hold through the shot, and "
        "per second. At each shot change the frame "
        "after is fitted to the frame before as a crop of it, and the other way round (a similarity of the whole "
        "picture): 'same framing pushed in 1.56x' = the picture after is the part of the picture before in the box "
        "given (pulled out: the picture before is that part of the picture after; boxes are shares of the wider "
        "frame and may reach past its edge), measured when at least "
        f"{LINE_MIN} blocks with sharp detail line up to a third of a pixel, {LINE_MARGIN} more than against the "
        "frame turned upside down; 'same framing, same size, N blocks in place in R rows of blocks, at BOXES' = the "
        "parts of the picture that stay in place line up so, where they were or where the whole picture's fit at its "
        "own size places them (a small shift and turn), whichever lines up more (blocks of 16 by 28), in "
        f"{PLACE_ROWS} rows of "
        f"blocks or more (that share of the rows what is left in fills, after `camera` leaves parts out, and never "
        f"fewer than {LINE_MIN}); 'another picture' = neither, with the blocks in "
        f"place when {LINE_MIN} or more are. Each box is "
        "a band of rows the blocks in place lie in: a caption, a mark or a bar held over both pictures lies in place "
        "too, and several of them in different rows can make two other pictures read the same framing; leave them "
        "out with `camera`. camera = the whole picture fitted from frame to frame (not necessarily the camera: "
        "anything large moving in front, or a caption held over a moving picture, pulls it): locked (no move, the "
        f"path within {MOVE_MIN} on each axis), smooth, or handheld (shake: how far the picture strays from its "
        "smoothed path, place as a share of the frame and size as the scale's log, "
        f"{SHAKE} or more in either; a frame-rate cadence, a step every so often longer or shorter than the others "
        "found at a period and phase, is taken out first). The path is measured as the frame's content moves: "
        "across and down, how far the content at each step's point moves from each frame to the next, added up (a "
        "push in or pull out's own point, where its scale grows from; else the frame's center); the "
        "size, the scale. Its moves, each a steady change one way at any "
        f"speed, ended by a hold of {HOLD_S:g} s or a turn back of more than {TURN:g} or the path's own noise, the "
        f"{MOVES_SHOWN} that move the frame's content farthest: push "
        "in / pull out (how much, toward the point its own steps hold still, those no pan goes on during, where its "
        "scale tells that point from the center and it lies in the frame; with no point, about the center; where two "
        f"readings, each its point and its pans, both leave under {MOVE_MIN} of it outside their moves and their "
        "points stay apart, neither point nor any pan during it is measured, and both readings are given), pan / "
        "tilt (the camera's way: the picture moves "
        "the other way; how far the content at the point of the push it goes on during, else the frame's center, "
        "moves from the pan's first frame to its last, a share of the frame), each with its own amount and "
        "time; an across, a down and a size change that each make more than half of their change while the other "
        "goes on are one move ('push in 1.45x toward 0.30,0.50 1.733-3.200 s and pan right 0.20 2.100-3.267 s'). "
        "After each move, the shares of the picture's detail that move with the fit and that hold still "
        "while it moves. outside the moves = how far the path ranges on an axis outside the moves that cover it "
        f"(size as the scale's log), where that passes {MOVE_MIN}: a change no move accounts for. picture = over "
        "the shot, the shares that hold still where they were, move with the fit, or neither, each with the box of "
        "its largest part (shares of the frame). unresolved = where the fit does not follow the picture, with the "
        "reason in index.json"
    )
    evid = {e["id"]: e for e in ix["events"]}
    for k, sh in enumerate(ix["shots"]):
        how = ""
        if k > 0:
            ce = [e for e in ix["events"] if e["kind"] == "cut" and e["frame"] == sh["frames"][0]]
            if ce:
                e = ce[0]
                word = {"fade": "fade", "dissolve": "dissolve"}.get(e.get("transition"))
                came = (
                    jump_words(e)
                    if e.get("jump_cut")
                    else "cut"
                    if e["onset"] == "abrupt"
                    else f"{word} {fmt_t(e['span'][0])}–{fmt_t(e['span'][1])} s, peak {fmt_t(e['peak_t'])} s"
                    if word
                    else gradual_words(e)
                )
                how = f"  in by {came} [{'+'.join(e['found_by'])}]"
                for r in e.get("flat_frames", []):
                    how += "; " + flat_line(r) + " (measured)"
                for r in e.get("between", []):
                    how += "; " + between_line(r) + " (measured)"
                if "changed_across" in e:
                    how += (
                        f"; {e['changed_across']:.2f} of the picture changed from the frame before to the frame "
                        "after, a whole-picture change (measured): another picture"
                    )
                if "mix_residual_max" in e and not e.get("between"):
                    how += (
                        "; every frame inside is a mix of the frames either side, residual "
                        f"{e['mix_residual_max']:.2f} at most (measured)"
                    )
                if e.get("framing"):
                    how += "; " + framing_line(e["framing"])
                    unswitched = e["onset"] == "gradual" and "switch" in e and not e["switch"]
                    if unswitched and e["framing"].get("same_framing"):
                        how += (
                            "; no frame switches and the framing after is the same: a fast push, pull or pan reads "
                            "so too, check on `frames` whether it is a cut"
                        )
        inner = ""
        if sh["inner_events"]:
            inner = "  inner: " + ", ".join(
                f"{x} {evid[x]['kind']} at {fmt_t(evid[x]['t'])} s" for x in sh["inner_events"]
            )
        cam = ""
        if sh.get("still_share") is not None:
            cam = f"  still {sh['still_share']:.2f}"
            if len(sh["still_per_s"]) > 1:
                cam += " per s: " + " ".join(f"{x:.2f}" for x in sh["still_per_s"])
        if sh.get("camera"):
            cam += "  " + camera_words(sh["camera"], MOVES_SHOWN)
        L.append(
            f" {sh['id']:>3} {fmt_t(sh['start'])}–{fmt_t(sh['end'])} s ({sh['end'] - sh['start']:.2f} s)"
            f"  {sh['image']}{how}{inner}{cam}"
        )
    L.append("")
    other = [e for e in ix["events"] if e["kind"] != "cut"]
    L.append("CHANGES THAT ARE NOT WHOLE-PICTURE CUTS (red box on events sheet)")
    meaning = {
        "panel": "a filled rectangle changes, rest holds: cut or page change inside a panel/inset",
        "band": "a wide strip changes: caption, title or graphic line",
        "local": "a small area changes: sticker/graphic, or something jumping inside a still frame",
    }
    if not other:
        L.append("  none")
    for e in other:
        b = e["box"]
        bs = f"box {b[0]:.2f},{b[1]:.2f},{b[2]:.2f},{b[3]:.2f}" if b else ""
        what = meaning.get(e["kind"])
        if e["kind"] in FLASHES:
            bs, what = flash_words(e, bs)
        flag = "  POSSIBLE JUMP CUT, check on jumps.jpg" if e.get("possible_jump_cut") else ""
        if e.get("one_frame"):
            flag += f"  [step] {one_frame_words(e)}"
        L.append(f"  {e['id']} {fmt_t(e['t'])} s {e['kind']:<5} {bs}  ({what}){flag}")
        L += [f"      {between_line(r)} (measured)" for r in e.get("between", [])]
    if any(e.get("possible_jump_cut") for e in other):
        L.append(
            "A POSSIBLE JUMP CUT is a small area that changes completely in one frame while the rest holds: an "
            "edit inside a still frame (a hand or object jumps) or a sticker popping. Not classified: compare "
            "the frames before and after on jumps.jpg (red box = the change) and decide."
            + (
                " On a flash or dip it is the part of the picture that changed from the frame before the flash "
                "to the frame after it: the frames that would show whether it moved or jumped are the flash's own."
                if any(e.get("possible_jump_cut") and e["kind"] in FLASHES for e in other)
                else ""
            )
        )
    L.append(
        "Not found = not proven absent: same-background outfit swaps, composites, slow dissolves and a hard cut inside "
        "fast handheld motion can slip."
    )
    L.append("")
    L.append("TEXT-LIKE REGIONS (areas that keep changing on their own; read them with `text`)")
    if not ix["text_regions"]:
        L.append("  none found")
    for r in ix["text_regions"]:
        b = ",".join(f"{x:.2f}" for x in r["box"])
        st = r.get("settles")
        tag = (
            ""
            if st is None
            else (
                f"  settles {st:.2f}"
                + (
                    "  MOTION ONLY? (what changes here keeps moving; skip unless the overview shows text in it)"
                    if st < REGION_SETTLE_MIN
                    else ""
                )
            )
        )
        L.append(
            f"  {r['id']} {r['shape']:<5} box {b}  ~{r['change_moments']} changes{tag}   "
            f"-> {CMD} text {shlex.quote(out)} --box {b}"
        )
    fl = ix.get("fixed_layers") or {}
    L.append(
        "FIXED LAYERS (strokes that hold while the picture behind moves or cuts: a caption, title, logo "
        "or watermark that stays up; text-like regions above miss these because they never change)"
    )
    if fl.get("note"):
        L.append("  not measurable: " + fl["note"])
    elif not fl.get("layers"):
        L.append(
            f"  none found ({fl.get('blocks_used', 0)} of {fl.get('blocks', 0)} one-second blocks "
            f"had a moving picture to test against)"
        )
    for r in fl.get("layers", []):
        b = ",".join(f"{x:.2f}" for x in r["box"])
        L.append(f"  {r['id']} box {b}  ({r['stroke_px']} held stroke px)   -> {CMD} text {shlex.quote(out)} --box {b}")
    if fl.get("layers"):
        L.append(
            "  Skip one whose box shows no lettering, logo or drawn shape on the overview (leaves, an edge of "
            "furniture, a still object)"
        )
    span = ", ".join(f"{fmt_t(a_)}–{fmt_t(b_)} s" for a_, b_ in fl.get("untested", []))
    if span and fl.get("note"):  # the test did not run
        L.append(
            f"  not tested: {span}, the whole video, since the test did not run: a caption that stays up is not "
            "listed here. A caption the overview shows: take its box from the overview, with a margin, and read it "
            "with `text`"
        )
    elif span:
        L.append(
            f"  not tested: {span}. In each of those seconds less than {FIX_MOVING:.0%} of the picture changed: a "
            f"caption held there cannot be told from the picture that held with it, so it is not listed here. A "
            f"caption the overview shows in those seconds{' and not listed above' if fl.get('layers') else ''}: take "
            f"its box from the overview, with a margin, and read it with `text`"
        )
    L.append("SPLIT LAYOUTS (a straight seam with one side changing while the other holds; boxes measured)")
    if not ix.get("panes"):
        L.append("  none found")
    for P in ix.get("panes") or []:
        L.append(
            f"  {P['id']} {P['axis']} seam at {P['seam']:.4f} ({P['seam_px']} px), "
            f"{fmt_t(P['on'])}–{fmt_t(P['off'])} s; panes "
            + "; ".join(",".join(f"{v:.3f}" for v in b) for b in P["panes"])
            + f"  (evidence: {', '.join(P['evidence'])})"
        )
    if ix.get("panes"):
        L.append(
            "  Decide per pane: camera footage (two camera pictures at once = a split video_format) or a recording, "
            "card or screenshot (a graphic with split: true on single_shot). `element` with a box on a pane "
            "returns the pane."
        )
    L.append(
        "DRAWN ELEMENTS (measured: pixels that appear together, hold while the picture moves or cuts, and "
        'leave together; give a graphic "region": "Gn" to use the box and times)'
    )
    if not ix.get("elements"):
        L.append("  none found (a card, icon or logo the overview shows: `element DIR --box ROUGH --at T` measures it)")
    for m in ix.get("elements") or []:
        L.append("  " + element_line(m, m["id"]).replace("element ", "", 1))
    L.append("")
    au = ix.get("audio")
    if au:
        L += sound_block(au, heard, load_sound(out), ix.get("_words") or [])
        L.append("")
    if ix.get("sound_at_cuts"):
        L += sound_at_lines(ix["sound_at_cuts"])
        L.append("")
    L.append("IMAGES (pixel size, estimated tokens = ceil(w/28) x ceil(h/28))")
    tot = 0
    for im in ix["images"]:
        tot += im["tokens"]
        L.append(f"  {im['path']:<22} {im['w']}x{im['h']}  ~{im['tokens']} tok  [{im['kind']}]")
    L.append(
        f"  total ~{tot} tokens. Read overview first (labels: time, #frame, shot, words spoken "
        f"in that {ix['overview_step_s']} s slot; 10% grid for boxes); shot frames when you need "
        f"detail; events sheets only to check a change."
    )
    L.append("")
    L.append(
        "NEXT (each line is one command: fill in the box, times or words it leaves open and write it out in full, "
        "never from a shell variable)"
    )
    q = shlex.quote(out)
    L.append(f"  {CMD} text {q} --box x0,y0,x1,y1          each caption/region state once, with on/off times")
    L.append(f"  {CMD} element {q} --box x0,y0,x1,y1 --at T  measured box and times of a card, icon, logo, pane")
    L.append(
        f"  {CMD} track {q} --from S --to E --box ...   how a caption, card or sticker comes in, moves and goes, "
        "frame by frame"
    )
    L.append(
        f"  {CMD} camera {q} [--shot SN] --leave-out x0,y0,x1,y1[@S-E] ...   each shot's camera and each shot "
        "change's framing measured on the background (all the video, or one shot): leave out captions, a mark, a "
        "person, a pane"
    )
    L.append(f"  {CMD} zoom {q} --at T [--at T] [--box ...]  sharp large view (clothes, shoes, objects, colors)")
    L.append(f"  {CMD} mouth {q} --box ... --words A-B       the mouth at each word and pause of words A-B (one line)")
    L.append(f"  {CMD} frames {q} --from S --to E [--box ...] every real frame in a window, tiled")
    L.append(f"  {CMD} color {q} --at T --box x0,y0,x1,y1    measured colors of one thing, with plain names")
    return "\n".join(L) + "\n"
