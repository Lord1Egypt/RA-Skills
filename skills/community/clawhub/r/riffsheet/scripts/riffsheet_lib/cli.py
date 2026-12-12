"""riffsheet: measure a short video and lay out the pictures a reading agent needs.

Needs ffmpeg + ffprobe on PATH and the Python standard library. No network, except for
`transcribe --download`, which fetches the speech model when asked. Only the optional
`transcribe` command needs a package (faster-whisper) and a speech model on this machine; `check`
says whether they are here and what getting them costs.

  check  [VIDEO] [--json]                        facts: what this machine has for an analysis (no network)
  transcribe VIDEO --out T.json [--hint TEXT]    word-timed transcript (optional; needs faster-whisper)
  scan   VIDEO --out DIR [--transcript T.json]   everything up front (run first)
  text   DIR --box x0,y0,x1,y1 [--from S --to E] each distinct state of a region, once, with on/off times
  element DIR --box ROUGH --at T                 measured box and on/off times of a drawn element or pane
  track  DIR --from S --to E --box ... [--ref T] a region frame by frame: place, size, turn and opacity;
                                                 its entrance, holds, moves and exit
  camera DIR [--shot SN | --from S --to E] [--leave-out x0,y0,x1,y1[@S-E] ...]
                                                 each shot's camera and each shot change's framing
                                                 (all the video, a window or one shot) on the
                                                 background: the boxes left out
  zoom   DIR --at T [--at T ...] [--box ...]     sharp, large view of moments / a region
  frames DIR --from S --to E [--box ...] [--every K]   every real frame of a window, tiled
  mouth  DIR --box ... (--words A-B | --line N | --from S --to E)
                                                 the mouth at each word and pause (--every-frame: all)
  color  DIR --at T --box ...                    measured main colors of a box, with plain names
  build  DIR                                     the measured sheet: words, pace, regions read so far
  build  DIR --readings R.json --account A.md [--out O]
                                                 riffsheet.json + riffsheet.md: the account with the measured
                                                 tables in place, and each time you read checked
  compare RESULT REMAKE_DIR [--read R.json] [--out C]
                                                 a remake's scan against a riffsheet: shot changes, shots,
                                                 captions, graphics and cuts on loudness, paired and timed

Boxes are fractions of the frame: x0,y0,x1,y1 with 0,0 = top-left. Overview cells carry a 10% grid.
Every label shows the true timestamp of the frame it sits under (from the decoder, not a resampler).
Runs on Python 3.9 or newer; needs ffmpeg 7.0 or newer (filter scripts are passed as -/filter_complex).

Exit status: 0 done; 1 an error (one line on stderr; for `build`, problems in the readings' structure, each
listed, nothing written); 2 a usage error. A time you read that differs from the tool's edge, and what is left to
do, never stop `build`: it prints them and writes the riffsheet.
"""

import argparse
import sys

from . import FORMAT_VERSION, VERSION
from .build import cmd_build
from .camerafollow import cmd_camera
from .capabilities import cmd_check
from .compare import PAIR_WITHIN_S, cmd_compare
from .elements import cmd_element
from .scan import cmd_scan
from .scandir import remove_scratch
from .text import cmd_text
from .track import cmd_track
from .transcript import TRANSCRIBE_MODEL, cmd_transcribe
from .util import die, set_entry
from .views import cmd_color, cmd_zoom, dense


# ----------------------------------------------------------------------------- main
def main(argv=None, entry=None):
    if entry:
        set_entry(entry)
    ap = argparse.ArgumentParser(
        prog="riffsheet", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--version", action="version", version=f"riffsheet {VERSION} (analysis format_version {FORMAT_VERSION})"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check", help="what this machine can do for an analysis (no network)")
    p.add_argument("video", nargs="?", help="a video: also report its length and whether it has an audio track")
    p.add_argument("--json", action="store_true", help="the report as JSON")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("transcribe", help="word-timed transcript (needs faster-whisper; optional)")
    p.add_argument("video")
    p.add_argument("--out", required=True, help="transcript JSON to write")
    p.add_argument("--model", default=TRANSCRIBE_MODEL, help=f"model size or folder (default {TRANSCRIBE_MODEL})")
    p.add_argument("--model-dir", help="model cache folder (default: the Hugging Face cache)")
    p.add_argument("--download", action="store_true", help="allow fetching the model over the network")
    p.add_argument("--language", help="language code; default: detected")
    p.add_argument(
        "--hint",
        help="words to bias spelling toward: names and terms written on screen (brand, product), the whole text "
        "of the captions that transcribe lines, or a line as the transcript has it with a word as you read it",
    )
    p.add_argument(
        "--compare",
        help="an earlier transcript JSON: print the words that differ, and both runs' segments by stretch with the "
        "recognizer's avg_logprob and temperature",
    )
    p.set_defaults(fn=cmd_transcribe)
    p = sub.add_parser("scan", help="measure + default pictures")
    p.add_argument("video")
    p.add_argument("--out", required=True)
    p.add_argument("--transcript", help="faster-whisper style JSON (segments[].words[] start/end/word)")
    p.add_argument(
        "--transcript-by",
        help="what made the transcript, when it was not `transcribe` (a recognizer and model, or the person)",
    )
    p.set_defaults(fn=cmd_scan)
    p = sub.add_parser("text", help="distinct states of a region with on/off times")
    p.add_argument("dir")
    p.add_argument("--box", required=True)
    p.add_argument("--from", dest="start", type=float)
    p.add_argument("--to", dest="end", type=float)
    p.add_argument("--name")
    p.set_defaults(fn=cmd_text)
    p = sub.add_parser("element", help="measured box and on/off times of a drawn element you point at")
    p.add_argument("dir")
    p.add_argument("--box", required=True, help="rough box around the element")
    p.add_argument("--at", type=float, required=True, help="a moment when it is on screen")
    p.add_argument("--name")
    p.set_defaults(fn=cmd_element)
    p = sub.add_parser("track", help="a region frame by frame: place, size, turn, opacity")
    p.add_argument("dir")
    p.add_argument("--box", required=True, help="the region, as fractions; the camera: `camera`")
    p.add_argument("--from", dest="start", type=float, required=True)
    p.add_argument("--to", dest="end", type=float, required=True)
    p.add_argument("--ref", type=float, help="a moment the region holds fully on (default: the longest hold)")
    p.add_argument("--name")
    p.set_defaults(fn=cmd_track)
    p = sub.add_parser(
        "camera",
        help="each shot's camera and each shot change's framing on the background: what is not background left out",
    )
    p.add_argument("dir")
    p.add_argument("--shot", help="one shot, as SHOTS names it (S2): its frames after any gradual change into it")
    p.add_argument("--from", dest="start", type=float, help="a window, across shot changes or not: its start")
    p.add_argument("--to", dest="end", type=float, help="... and its end (neither --shot nor a window: all the video)")
    p.add_argument(
        "--leave-out",
        action="append",
        help="a box to leave out, as fractions (captions, a person, a pane), with @S-E for the frames from S up to E s "
        "only (not the frame at E, as a shot's span A-B holds its frames up to the next shot's at B); one per box",
    )
    p.add_argument("--name")
    p.set_defaults(fn=cmd_camera)
    p = sub.add_parser("zoom", help="large sharp view of moments (optionally a region)")
    p.add_argument("dir")
    p.add_argument("--at", type=float, action="append")
    p.add_argument("--frame", type=int, action="append")
    p.add_argument("--box")
    p.add_argument("--max-upscale", type=float, default=2.0)
    p.add_argument("--name")
    p.set_defaults(fn=cmd_zoom)
    p = sub.add_parser("color", help="measured main colors of a small box at one moment, with plain names")
    p.add_argument("dir")
    p.add_argument("--at", type=float, required=True)
    p.add_argument("--box", required=True)
    p.add_argument(
        "--ref",
        help="box on something known to be white or neutral gray in the same frame: "
        "colors are also given as if that thing were neutral (corrects the light)",
    )
    p.set_defaults(fn=cmd_color)
    for nm, mouth in (("frames", False), ("mouth", True)):
        p = sub.add_parser(nm, help=("mouth crops aligned with words" if mouth else "every real frame of a window"))
        p.add_argument("dir")
        p.add_argument("--box", required=mouth)
        p.add_argument("--from", dest="start", type=float)
        p.add_argument("--to", dest="end", type=float)
        if mouth:
            p.add_argument("--line", type=int, help="the transcriber's line N (L N on the build sheet)")
            p.add_argument("--words", help="word index range A-B: one of your own lines, as in the readings file")
        p.add_argument("--every", type=int, default=1, help="keep every Kth real frame")
        if mouth:
            p.add_argument(
                "--every-frame",
                action="store_true",
                help="every real frame of the line (default: one frame per word and per pause)",
            )
        p.add_argument("--size", type=int, help="cell long side in px")
        p.add_argument("--name")
        p.set_defaults(fn=(lambda a, m=mouth: dense(a, m)))
    p = sub.add_parser("build", help="riffsheet.json + riffsheet.md from the scan, your readings and your account")
    p.add_argument("dir")
    p.add_argument(
        "--readings", help="your readings JSON: lines, captions, graphics, withdrawn rows (omit both for the sheet)"
    )
    p.add_argument("--account", help="your account, Markdown with the placeholders {{shots}}, {{lines}} ...")
    p.add_argument("--out", help="output folder (default DIR/out)")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("compare", help="a remake's scan against a riffsheet: structure and times, paired")
    p.add_argument("result", help="the original's riffsheet.json, or the folder `build` wrote it to")
    p.add_argument("remake", help="the remake's scan folder (after `scan`, and the `text` and `element` runs on it)")
    p.add_argument(
        "--read",
        help="the remake's captions (and graphics) as you read them: "
        '{"captions": [{"region": "NAME", "read": [["T4", "words"], [1.2, 1.5, "words"]]}], '
        '"graphics": [{"region": "NAME"}]}',
    )
    p.add_argument("--original-scan", help="the scan folder the riffsheet was built from (default: as it records)")
    p.add_argument(
        "--within",
        type=float,
        help=f"pair items at most this many seconds apart (default {PAIR_WITHIN_S})",
    )
    p.add_argument("--out", help="folder for compare.json (default REMAKE_DIR/compare)")
    p.set_defaults(fn=cmd_compare)
    a = ap.parse_args(argv)
    try:
        a.fn(a)
    except KeyboardInterrupt:
        sys.stderr.write("riffsheet: interrupted\n")
        raise SystemExit(130) from None
    except OSError as e:  # a folder that cannot be made or written, a disk that is full
        die(f"{e.strerror or e}: {e.filename}" if getattr(e, "filename", None) else str(e))
    finally:
        remove_scratch()
