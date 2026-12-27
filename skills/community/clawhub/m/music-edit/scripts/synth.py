"""Compile an editable synth source into 48 kHz stereo audio and a source cue sheet."""

from instruments import SR, Rack

# Optional parameters and unscaled instrument levels. Timing is common to all voices.
VOICES = {
    "kick": (1, set()),
    "snare": (1, {"ghost"}),
    "hat": (1, {"pan", "humanize", "length"}),
    "rim": (0.4, {"pan"}),
    "ride": (0.16, set()),
    "stab": (1, {"note", "beats", "length"}),
    "reese": (0.123, {"note", "beats", "length", "slide"}),
    "ping": (0.15, {"note", "pan", "bright", "length", "beats"}),
    "wash": (0.06, {"notes", "beats", "length"}),
    "riser": (1, {"beats", "length"}),
    "down": (1, set()),
    "click": (0.13, {"note", "pan"}),
    "impact": (1, {"note"}),
}
TIME = {"bar", "beat", "seconds", "frame"}


def fields(obj, allowed):
    if not isinstance(obj, dict):
        raise TypeError("Expected an object in synth score")
    extra = set(obj) - allowed
    if extra:
        raise ValueError(f"Unknown synth fields: {sorted(extra)}")


def number(value, name, low, high, *, integer=False):
    types = (int,) if integer else (int, float)
    if type(value) not in types or not low <= value <= high:
        raise ValueError(f"Check synth {name} ({low} to {high})")
    return value


def boolean(value, name):
    if type(value) is not bool:
        raise ValueError(f"{name} must be true or false")
    return value


def compile_score(source):
    score = source["synth"]
    fields(
        score,
        {
            "seed",
            "loop",
            "bars",
            "seconds",
            "frames",
            "fps",
            "transpose",
            "levels",
            "patterns",
            "sequence",
        },
    )
    bpm = number(source.get("bpm"), "bpm", 1, 1000)
    meter = number(source.get("meter", 4), "meter", 1, 32, integer=True)
    beat = 60 / bpm
    if source.get("zero", 0) != 0:
        raise ValueError("Synth sources start on beat zero")
    fps = number(score.get("fps", 0), "fps", 1, 1000) if "fps" in score else None
    seed = number(score.get("seed", 0), "seed", 0, 2**64 - 1, integer=True)
    loop = boolean(score.get("loop", False), "loop")
    transpose = number(score.get("transpose", 0), "transpose", -48, 48)
    levels = score.get("levels", {})
    fields(levels, set(VOICES))
    gains = {
        k: (0.0 if db is None else 10 ** (number(db, "level in dB", -96, 12) / 20))
        for k, db in levels.items()
    }

    def video(frame):
        if fps is None:
            raise ValueError("Supply synth fps for video frame positions")
        return number(frame, "frame", 0, 1000000, integer=True) / fps

    if len({"bars", "seconds", "frames"} & set(score)) != 1:
        raise ValueError("Choose one synth length in bars, seconds or frames")
    if "frames" in score:
        duration = video(score["frames"])
    elif "bars" in score:
        duration = beat * meter * number(score["bars"], "bars", 0, 10000)
    else:
        duration = number(score["seconds"], "seconds", 0, 120)
    samples = round(duration * SR)
    if not SR // 4 <= samples <= SR * 120:
        raise ValueError(
            "Each synth source needs 0.25 to 120 seconds. Sequence longer edits as clips."
        )

    def position(event):
        if (
            len({"frame", "seconds"} & set(event))
            + int("bar" in event or "beat" in event)
            > 1
        ):
            raise ValueError("Choose bar/beat, seconds or frame for each event")
        if "frame" in event:
            return video(event["frame"])
        if "seconds" in event:
            return number(event["seconds"], "seconds", 0, 120)
        return (
            meter * number(event.get("bar", 0), "bar", 0, 10000)
            + number(event.get("beat", 0), "beat", 0, 10000)
        ) * beat

    patterns = score.get("patterns", {})
    if not isinstance(patterns, dict):
        raise TypeError("Synth patterns must be named lists")
    seq = score.get("sequence")
    if not isinstance(seq, list) or not seq:
        raise ValueError("Supply a nonempty synth sequence")
    events = []

    def add(ev, base):
        if (
            not isinstance(ev, dict)
            or not isinstance(ev.get("voice"), str)
            or ev["voice"] not in VOICES
        ):
            raise ValueError(f"Choose a synth voice from {', '.join(VOICES)}")
        voice = ev["voice"]
        default, params = VOICES[voice]
        fields(ev, TIME | params | {"voice", "velocity", "name"})
        start = base + position(ev)
        if round(start * SR) >= samples:
            raise ValueError(f"{voice} at {start:.6f}s exceeds synth length")
        if len(events) >= 4096:
            raise ValueError("More than 4096 notes in one synth source")
        if "name" in ev and not isinstance(ev["name"], str):
            raise ValueError("Expected a text cue name")
        if "length" in ev and "beats" in ev:
            raise ValueError("Choose note length in seconds or beats")
        length = ev.get("length")
        if "beats" in ev:
            length = number(ev["beats"], "beats", 0, 512) * beat
        elif "length" not in ev:
            if voice in ("stab", "reese"):
                length = beat
            elif voice == "wash":
                length = meter * beat
        if length is not None or "length" in ev:
            number(length, "note length", 0.005, 0.42 if voice == "hat" else 16)
        pan = number(ev.get("pan", 0.31 if voice == "rim" else 0), "pan", -1, 1)
        level = default * number(ev.get("velocity", 1), "velocity", 0, 3)

        def note(m):
            return number(
                number(m, "MIDI note", 0, 127) + transpose,
                "transposed MIDI note",
                0,
                127,
            )

        opts = {
            "name": ev.get("name", ""),
            "length": length,
            "pan": pan,
            "level": level,
        }
        if "note" in params:
            opts["note"] = note(ev.get("note", 89 if voice == "click" else None))
        if voice == "wash":
            chord = ev.get("notes")
            if not isinstance(chord, list) or not 1 <= len(chord) <= 12:
                raise ValueError("Use 1 to 12 MIDI notes in a wash")
            opts["notes"] = [note(m) for m in chord]
        if "bright" in params:
            opts["bright"] = number(ev.get("bright", 0), "brightness", -1, 2)
        if "slide" in params:
            opts["slide"] = number(ev.get("slide", 0), "slide", -24, 24)
        for flag in params & {"ghost", "humanize"}:
            opts[flag] = boolean(ev.get(flag, False), flag)
        events.append((voice, start, opts))

    for item in seq:
        if not isinstance(item, dict) or "pattern" not in item:
            add(item, 0)
            continue
        fields(item, TIME | {"pattern", "repeat", "every"})
        name = item["pattern"]
        pattern = patterns.get(name) if isinstance(name, str) else None
        if not isinstance(pattern, list) or not pattern:
            raise ValueError(f"Missing or empty pattern {name}")
        count = number(item.get("repeat", 1), "repeat", 1, 4096, integer=True)
        step = beat * number(
            item.get("every", meter), "pattern spacing in beats", 0.001, 10000
        )
        start = position(item)
        for i in range(count):
            for ev in pattern:
                add(ev, start + i * step)
    return (samples, bpm, seed, loop), gains, events


def synthesize(source):
    """Emit audio plus nominal trigger times in this source's own timebase."""
    rack_args, gains, events = compile_score(source)
    rack = Rack(*rack_args)
    marks = []
    for voice, at, o in events:
        rack.gain = gains.get(voice, 1.0)
        v = o["level"]
        pan = o["pan"]
        note = o.get("note")
        length = o["length"]
        if voice == "kick":
            rack.kick(at, v)
        elif voice == "snare":
            rack.snare(at, v, o["ghost"])
        elif voice == "hat":
            if o["humanize"]:
                at += rack.rng.random() * 0.0017
                v *= 0.9 + 0.35 * rack.rng.random()
                at = min(at, (rack.frames - 1) / SR)
            rack.hat(at, v, pan, length or 0.031)
        elif voice == "rim":
            rack.rim(at, v, pan)
        elif voice == "ride":
            rack.ride(at, v)
        elif voice == "stab":
            rack.stab(note, at, length, v)
        elif voice == "ping":
            rack.ping(note, at, v, pan, o["bright"], length or 1.5)
        elif voice == "wash":
            rack.wash(o["notes"], at, length, v)
        elif voice == "riser":
            rack.riser(at, length or 0.5, v)
        elif voice == "down":
            rack.down(at, v)
        elif voice == "click":
            rack.click(at, v, pan, note)
        elif voice == "reese":
            rack.reese(at, note, length, v, o["slide"])
        elif voice == "impact":
            rack.impact(at, note, v)
        else:
            raise ValueError(f"Unknown voice {voice}")
        i = round(at * SR)
        marks.append(
            {
                "name": o["name"],
                "voice": voice,
                "sample": i,
                "seconds": round(i / SR, 8),
                "notes": " ".join(
                    map(str, o.get("notes", [note] if note is not None else []))
                ),
            }
        )
    return rack.mix(), sorted(marks, key=lambda row: row["sample"])
