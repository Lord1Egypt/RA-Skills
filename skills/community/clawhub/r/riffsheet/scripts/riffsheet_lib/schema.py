"""The riffsheet.json format as a JSON Schema, and the checker for it."""

import re

from . import FORMAT_VERSION
from .constants import PACE_WORDS, VIDEO_FORMATS

# ----------------------------------------------------------------------------- riffsheet.json format
# The format `build` writes, as a JSON Schema (draft 2020-12). It lives here, in the tool, so that the tool on its own
# still checks its own output; schema/riffsheet.schema.json is this dict written out (the test suite checks the two
# agree). Values the agent supplies verbatim (its account, a graphic's description and inline text) are left open;
# values the tool computes are typed exactly; the sound measurements are index.json's own records, carried over.
_NUM = {"type": "number"}
_PAIR = {"type": "array", "items": _NUM, "minItems": 2, "maxItems": 2}
_BOX = {"type": "array", "items": _NUM, "minItems": 4, "maxItems": 4}
_HEX = {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"}
_STRS = {"type": "array", "items": {"type": "string"}}
_SRC = {
    "type": "object",
    "description": "where a value came from: measured by the tool, seen (read by the agent: on frames, or a word it "
    "fixed), inferred "
    "(taken from a measured caption of the same region), recognizer (a spoken line's times, where the sound did not "
    "settle its start, its end or both on the voice: the speech recognizer's, or a sound's only the recognizer's span "
    "gives the word), default, or not_measured",
    "additionalProperties": {"enum": ["measured", "seen", "inferred", "recognizer", "default", "not_measured"]},
}
_NOTES = {"type": "array", "description": "free notes: corrections, why a value is missing"}
# a caption's or graphic's entrance, measured by the `track` run its readings name (`motion`): all six or none
_ENTER = {
    "enter_dx": {
        "type": "number",
        "description": "the entrance's first frame against where it holds, as a share of the frame's width (right "
        "positive)",
    },
    "enter_dy": {"type": "number", "description": "the same as a share of the frame's height (down positive)"},
    "enter_scale": {"type": "number", "description": "its size at the first frame against its held size"},
    "enter_opacity": {"type": "number", "description": "its opacity at the first frame against its held opacity"},
    "enter_dur": {"type": "number", "description": "seconds from its first frame to the first held one"},
    "enter_ease": {
        "type": "array",
        "items": _NUM,
        "minItems": 4,
        "maxItems": 4,
        "description": "the CSS cubic-bezier [x1, y1, x2, y2] of the entrance; [0, 0, 1, 1] under 4 frames",
    },
}
_SOUND = {
    "type": "object",
    "required": ["type", "t", "dt", "db"],
    "additionalProperties": False,
    "properties": {
        "type": {"enum": ["peak", "cliff_rise", "cliff_drop"]},
        "t": {"type": "number", "description": "the event's onset, refined to 10 ms"},
        "dt": {"type": "number", "description": "onset minus the change's first frame, in seconds"},
        "db": _NUM,
    },
}
_SOUND_AT = {
    "type": "object",
    "required": ["summary", "by_chance", "changes"],
    "additionalProperties": False,
    "properties": {
        "summary": {"type": "string"},
        "by_chance": {"type": "number", "description": "how many of these would land on a peak or rise at random"},
        "changes": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "kind", "span", "on", "nearest"],
                "additionalProperties": False,
                "properties": {
                    "id": {"type": "string"},
                    "kind": {
                        "enum": ["cut", "fade", "dissolve", "flash", "dip", "caption"],
                        "description": "a shot change is a cut, fade or dissolve; a flash or dip over one framing "
                        "starts no shot",
                    },
                    "span": _PAIR,
                    "on": {"type": "array", "items": _SOUND},
                    "nearest": {"anyOf": [_SOUND, {"type": "null"}]},
                },
            },
        },
    },
}

ANALYSIS_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "riffsheet.schema.json",
    "title": "riffsheet analysis",
    "description": "riffsheet.json as written by `riffsheet build`: the agent's account, its readings as the tool "
    "built them (spoken lines, captions, graphics) and the measurements the tables of riffsheet.md show. Keys "
    "starting with _ carry provenance and measurements beside them.",
    "type": "object",
    "required": ["format_version", "account", "audio", "scene_entities", "metadata", "_local"],
    "additionalProperties": False,
    "properties": {
        "format_version": {"const": FORMAT_VERSION},
        "account": {
            "type": "string",
            "description": "the agent's account as it wrote it (Markdown), with its placeholders ({{shots}}, "
            "{{lines}}, {{captions}}, {{graphics}}, {{sound}}) where riffsheet.md puts the measured tables; the tool "
            "does not read it",
        },
        "audio": {
            "type": "object",
            "required": ["voice_segments", "sound"],
            "additionalProperties": False,
            "properties": {
                "voice_segments": {"type": "array", "items": {"$ref": "#/$defs/voice_segment"}},
                "sound": {
                    "description": "tool-measured, as index.json's audio holds it: loudness, the quiet stretches, "
                    "under_voice (the pauses' floors against the speech and the verdict), bands_in_quiet, pulse, end, "
                    "mono and side_under_mix_db; events_no_word, the rises, drops and peaks no word of a spoken line "
                    "lies under (words set aside as music_words or in no line do not count; each keeps scan's "
                    "during_speech, set against every word the transcriber returned); "
                    "no_word, the sounds no word holds by the voice's measure (absent when the voice was not "
                    "measured); pause_windows, the least, median and most pitch stability and harmonic ratio of the "
                    "windows over the quiet stretches under_voice measures, and how many. Numbers, not what the sound "
                    "is. null without an audio track",
                    "anyOf": [{"type": "null"}, {"type": "object"}],
                },
            },
        },
        "scene_entities": {"type": "array", "items": {"$ref": "#/$defs/entity"}},
        "metadata": {"$ref": "#/$defs/metadata"},
        "_local": {"$ref": "#/$defs/local"},
    },
    "$defs": {
        "voice_segment": {
            "type": "object",
            "additionalProperties": False,
            "required": ["id", "time_range", "text", "mode", "speaker", "_src", "_pace", "_words"],
            "properties": {
                "id": {"type": "string", "pattern": "^vs[0-9]+$"},
                "time_range": {
                    **_PAIR,
                    "description": "its first word's start and its last word's end: measured on the voice "
                    "(_src.time_range measured), not settled on the voice where the sound did not settle one of them "
                    "or both (recognizer: the speech recognizer's time, or the time of a sound only the recognizer's "
                    "span gives the word; _words[].by says which and why), or read by the agent (seen, checked under "
                    "_local.checks)",
                },
                "text": {
                    "type": "string",
                    "description": "the transcript's words (_src.text measured), or with the agent's spelling fixes "
                    "(seen; _notes lists each)",
                },
                "mode": {
                    "description": "on_camera_dialogue, voiceover or no_dialogue, as the agent judged it; null: not "
                    "given",
                    "anyOf": [{"enum": ["on_camera_dialogue", "voiceover", "no_dialogue"]}, {"type": "null"}],
                },
                "speaker": {"type": ["string", "null"], "description": "who speaks, in the agent's words"},
                "_src": _SRC,
                "_pace": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["unit", "count", "per_s", "band", "longest_gap_s", "pauses_over_0_4s", "trend"],
                    "properties": {
                        "unit": {"enum": ["words", "characters"]},
                        "count": {"type": "integer"},
                        "per_s": _NUM,
                        "band": {"enum": list(PACE_WORDS)},
                        "longest_gap_s": _NUM,
                        "pauses_over_0_4s": {"type": "array", "items": _PAIR},
                        "trend": {"enum": ["speeds up", "slows down", "even", None]},
                    },
                },
                "_words": {
                    "type": "array",
                    "description": "the line's words as the speech recognizer heard them, each with its start and end "
                    "(by: how each was settled, `sound` measured on the voice; `parted` the time of a sound a quiet "
                    "of 0.2 s or more parts from the rest of the word, which only the recognizer's span gives it; any "
                    "other value the recognizer's time, and why; absent when the voice was not measured)",
                    "items": {
                        "type": "object",
                        "required": ["word", "start", "end"],
                        "additionalProperties": False,
                        "properties": {"word": {"type": "string"}, "start": _NUM, "end": _NUM, "by": _STRS},
                    },
                },
                "_notes": _NOTES,
            },
        },
        "entity": {
            "type": "object",
            "required": ["id", "kind", "time_range", "params", "_src"],
            "properties": {
                "id": {"type": "string"},
                "kind": {"enum": ["subtitle", "graphic"]},
                "what": {"type": "string", "description": "a graphic: what it is, in the agent's words"},
                "time_range": _PAIR,
                "params": {"type": "object"},
                "_src": _SRC,
                "_notes": _NOTES,
                "_measured_style": {"$ref": "#/$defs/measured_style"},
                "_cues": {
                    "type": "array",
                    "description": "a caption's cues in order: the words of each as read, its on and off times, and "
                    "where they came from (`from`: the `text` states it reads, their edges measured; or read, the "
                    "agent's times read on frames)",
                    "items": {
                        "type": "object",
                        "required": ["text", "time_range", "from"],
                        "additionalProperties": False,
                        "properties": {"text": {"type": "string"}, "time_range": _PAIR, "from": {"type": "string"}},
                    },
                },
                "_word_times": {
                    "type": "object",
                    "description": "the caption of a spoken line: each display word (params.text split on "
                    "whitespace) with the time the transcript says it is spoken, in seconds from the line's "
                    "start (null: no spoken word matches it), and the line's length",
                    "required": ["word_starts", "word_span"],
                    "additionalProperties": False,
                    "properties": {
                        "word_starts": {"type": "array", "items": {"type": ["number", "null"]}},
                        "word_span": _NUM,
                    },
                },
                "_word_by_word": {
                    "type": "boolean",
                    "description": "the caption reads a text state inside which its words keep coming in (a reveal "
                    "the `text` split did not separate)",
                },
            },
            "additionalProperties": False,
            "allOf": [
                {
                    "if": {"properties": {"kind": {"const": "subtitle"}}},
                    "then": {
                        "required": ["_measured_style", "_cues"],
                        "properties": {"params": {"$ref": "#/$defs/subtitle_params"}},
                    },
                },
                {
                    "if": {"properties": {"kind": {"const": "graphic"}}},
                    "then": {"required": ["what"], "properties": {"params": {"$ref": "#/$defs/graphic_params"}}},
                },
            ],
        },
        "subtitle_params": {
            "type": "object",
            "required": ["text"],
            "additionalProperties": False,
            "properties": {
                "text": {"type": "string"},
                "position_y_ratio": _NUM,
                "position_x_ratio": _NUM,
                "approximate_size": {
                    "type": "string",
                    "description": "measured: very_small, small, medium, large or very_large",
                },
                "color": {"type": "string"},
                "outline_color": {"type": "string"},
                "box_color": {"type": "string"},
                "cue_max_words": {"type": "integer"},
                "cue_texts": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "the caption's cues in order, each its words as read: how it splits over time",
                },
                "voice_anchor": {"type": "string"},
                "highlight_words": {},
                "highlight_color": {"type": "string"},
                "enter_style": {
                    "enum": ["pop", "fade", "rise"],
                    "description": "how it comes in, by what changes most at its entrance: its size (pop), its "
                    "opacity (fade) or its place (rise); with the six enter_* keys",
                },
                **_ENTER,
            },
        },
        "graphic_params": {
            "type": "object",
            "required": ["description", "split"],
            "additionalProperties": False,
            "properties": {
                "description": {"type": "string"},
                "inline_text": {},
                "x_ratio": _NUM,
                "y_ratio": _NUM,
                "width_ratio": _NUM,
                "height_ratio": _NUM,
                "split": {"type": "boolean"},
                **_ENTER,
            },
        },
        "measured_style": {
            "type": "object",
            "required": ["states_measured", "states"],
            "additionalProperties": False,
            "description": "the caption's layer measurement, voted over its text states (weighted by frames)",
            "properties": {
                "states_measured": {"type": "integer"},
                "states": {"type": "integer"},
                "why": _STRS,
                "fill": _HEX,
                "fill_agree": _NUM,
                "outline_color": _HEX,
                "outline_color_agree": _NUM,
                "shadow_color": _HEX,
                "shadow_color_agree": _NUM,
                "box_color": _HEX,
                "box_color_agree": _NUM,
                "frames_measured_share": _NUM,
                "size_why": _STRS,
                "center": _PAIR,
                "box": _BOX,
                "row_px_1080w": {"type": ["number", "null"]},
                "rows": {"type": "integer"},
            },
        },
        "metadata": {
            "type": "object",
            "additionalProperties": False,
            "required": ["duration_seconds", "video_format", "language", "speaking_mode", "_src"],
            "properties": {
                "duration_seconds": _NUM,
                "video_format": {"enum": list(VIDEO_FORMATS)},
                "language": {"type": ["string", "null"]},
                "speaking_mode": {
                    "enum": ["none", "on_camera", "voiceover", "mixed", "not given"],
                    "description": "from the spoken lines' modes (not given: a line has none); none with "
                    "_src.speaking_mode not_measured means the speech was not transcribed (_local.stages says why): "
                    "the analysis has no spoken lines, and whether anyone speaks is not known; _src.speaking_mode seen "
                    "means the agent set words the transcript holds aside as not speech (_local.dropped_as_music)",
                },
                "_src": _SRC,
            },
        },
        "local": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "method",
                "scan",
                "stages",
                "cuts",
                "non_cut_changes",
                "withdrawn",
                "sound_at_picture",
                "dropped_as_music",
                "followups",
                "checks",
                "check_counts",
                "todo",
            ],
            "properties": {
                "method": {"type": "string"},
                "scan": {"type": "string", "description": "the scan folder, relative to the output folder"},
                "stages": {
                    "type": "object",
                    "description": "tool-written: each optional stage (speech_recognition) and whether it ran "
                    "(by: what made it; tested: whether that was the tool's tested path, `transcribe` with the "
                    "small model, null when nothing says), failed (it was there and stopped while running; why) or "
                    "did not run (why)",
                    "additionalProperties": {
                        "anyOf": [
                            {
                                "type": "object",
                                "required": ["state", "by"],
                                "additionalProperties": False,
                                "properties": {
                                    "state": {"const": "ran"},
                                    "by": {"type": "string"},
                                    "tested": {"type": ["boolean", "null"]},
                                },
                            },
                            {
                                "type": "object",
                                "required": ["state", "why"],
                                "additionalProperties": False,
                                "properties": {
                                    "state": {"enum": ["failed", "not_run"]},
                                    "why": {"type": "string"},
                                },
                            },
                        ]
                    },
                },
                "cuts": {
                    "type": "array",
                    "items": _NUM,
                    "description": "the scan's shot changes: the start of each shot after the first, where a cut, fade "
                    "or dissolve brings another picture (one the agent withdrew is still here: see withdrawn)",
                },
                "non_cut_changes": {
                    "type": "array",
                    "description": "picture changes that start no shot: a change in part of the picture (panel, "
                    "band, local) or a flash or dip of the whole picture over one framing",
                    "items": {
                        "type": "object",
                        "required": ["id", "t", "kind", "box"],
                        "additionalProperties": False,
                        "properties": {
                            "id": {"type": "string"},
                            "t": _NUM,
                            "kind": {"enum": ["panel", "band", "local", "flash", "dip"]},
                            "box": {"anyOf": [_BOX, {"type": "null"}]},
                        },
                    },
                },
                "withdrawn": {
                    "type": "array",
                    "description": "picture changes the agent judged false and took out of riffsheet.md's shot table, "
                    "each with why: id as the agent gave it (a shot, S5, or an event, E4), the scan's event, its time, "
                    "kind and the shot it started",
                    "items": {
                        "type": "object",
                        "required": ["id", "event", "t", "kind", "shot", "why"],
                        "additionalProperties": False,
                        "properties": {
                            "id": {"type": "string"},
                            "event": {"type": "string"},
                            "t": _NUM,
                            "kind": {"type": "string"},
                            "shot": {"type": ["string", "null"]},
                            "why": {"type": "string"},
                        },
                    },
                },
                "sound_at_picture": {
                    "description": "tool-measured: which shot changes (under cuts: the cuts, fades and dissolves), "
                    "flashes and dips over one framing (under flashes) and caption appearances whose times are "
                    "measured a loudness peak, rise or drop falls on, within tolerance_s (one frame interval plus "
                    "10 ms), and how many of each would by chance; times only, not what the sound is; null without "
                    "an audio track",
                    "anyOf": [
                        {"type": "null"},
                        {
                            "type": "object",
                            "required": ["tolerance_s", "peaks_and_rises", "cuts", "captions"],
                            "additionalProperties": False,
                            "properties": {
                                "tolerance_s": _NUM,
                                "peaks_and_rises": {"type": "integer"},
                                "cuts": _SOUND_AT,
                                "flashes": _SOUND_AT,
                                "captions": _SOUND_AT,
                            },
                        },
                    ],
                },
                "dropped_as_music": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["words", "text", "why"],
                        "additionalProperties": False,
                        "properties": {"words": {}, "text": {"type": "string"}, "why": {}},
                    },
                },
                "followups": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {k: {} for k in ("cmd", "json", "window", "box", "frames")},
                    },
                },
                "motion": {
                    "type": "array",
                    "description": "tool-written: each caption and graphic that names the `track` run measuring "
                    "how it moves (`motion` in the readings): whether its entrance went into its params (enter, or "
                    "enter_why), the run's exit (exit_* keys) and its unresolved stretches (absent when none names "
                    "one)",
                    "items": {
                        "type": "object",
                        "required": ["id", "track"],
                        "additionalProperties": False,
                        "properties": {
                            "id": {"type": "string"},
                            "track": {"type": "string"},
                            "enter": {"type": "string"},
                            "enter_why": {"type": "string"},
                            "exit": {"type": "object"},
                            "unresolved": {"type": "array"},
                        },
                    },
                },
                "checks": {
                    "type": "array",
                    "description": "each time the agent read (a caption cue's or graphic's on and off, a line's "
                    "start and end) set against the same item's nearest measured edge: agrees (within one frame "
                    "interval), differs (by frames, up to 0.25 s) or not measured (no edge of that item that near, or "
                    "none: why); the agent's time stands either way",
                    "items": {
                        "type": "object",
                        "required": ["item", "what", "side", "read", "state"],
                        "additionalProperties": False,
                        "properties": {
                            "item": {"type": "string"},
                            "what": {"type": "string"},
                            "side": {"enum": ["on", "off"]},
                            "read": _NUM,
                            "state": {"enum": ["agrees", "differs", "not measured"]},
                            "measured": _NUM,
                            "edge": {"type": "string"},
                            "frames": {"type": "integer"},
                            "why": {"type": "string"},
                        },
                    },
                },
                "check_counts": {
                    "type": "object",
                    "required": ["agrees", "differs", "not measured"],
                    "additionalProperties": False,
                    "properties": {k: {"type": "integer"} for k in ("agrees", "differs", "not measured")},
                },
                "todo": {
                    **_STRS,
                    "description": "what build listed as left to do when it wrote this file (it never stops the build)",
                },
            },
        },
    },
}
SCHEMA_KEYWORDS = {
    "$schema",
    "$id",
    "$defs",
    "$ref",
    "title",
    "description",
    "type",
    "enum",
    "const",
    "properties",
    "required",
    "additionalProperties",
    "items",
    "minItems",
    "maxItems",
    "pattern",
    "anyOf",
    "allOf",
    "if",
    "then",
}


def _type_ok(v, t):
    if t == "null":
        return v is None
    if t == "boolean":
        return isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, {"string": str, "array": list, "object": dict}[t])


def validate(v, sch, root=None, path="$"):
    """Check a value against a schema that uses only SCHEMA_KEYWORDS. Returns a list of problems
    ("path: what is wrong"), empty when the value fits. Standard library only, so a plain Python
    install can check what it writes."""
    root = root or sch
    if "$ref" in sch:
        node = root
        for part in sch["$ref"].lstrip("#/").split("/"):
            node = node[part]
        return validate(v, node, root, path)
    errs = []
    if "type" in sch:
        ts = sch["type"] if isinstance(sch["type"], list) else [sch["type"]]
        if not any(_type_ok(v, t) for t in ts):
            return [f"{path}: expected {' or '.join(ts)}, found {type(v).__name__}"]
    if "const" in sch and v != sch["const"]:
        errs.append(f"{path}: must be {sch['const']!r}")
    if "enum" in sch and v not in sch["enum"]:
        errs.append(f"{path}: {v!r} is not one of {sch['enum']}")
    if "pattern" in sch and isinstance(v, str) and not re.search(sch["pattern"], v):
        errs.append(f"{path}: {v!r} does not match {sch['pattern']}")
    if isinstance(v, list):
        if len(v) < sch.get("minItems", 0) or len(v) > sch.get("maxItems", len(v)):
            errs.append(f"{path}: {len(v)} items")
        if "items" in sch:
            for k, x in enumerate(v):
                errs += validate(x, sch["items"], root, f"{path}[{k}]")
    if isinstance(v, dict):
        props = sch.get("properties", {})
        for k in sch.get("required", []):
            if k not in v:
                errs.append(f"{path}: missing {k}")
        extra = sch.get("additionalProperties", True)
        for k, x in v.items():
            if k in props:
                errs += validate(x, props[k], root, f"{path}.{k}")
            elif extra is False:
                errs.append(f"{path}: unexpected key {k}")
            elif isinstance(extra, dict):
                errs += validate(x, extra, root, f"{path}.{k}")
    if "anyOf" in sch and not any(not validate(v, s, root, path) for s in sch["anyOf"]):
        errs.append(f"{path}: fits none of the allowed forms")
    for s in sch.get("allOf", []):
        errs += validate(v, s, root, path)
    if "if" in sch and not validate(v, sch["if"], root, path):
        errs += validate(v, sch.get("then", {}), root, path)
    return errs
