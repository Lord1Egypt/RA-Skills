"""Produce a reviewable source-speed cue list, never overwrite a rendered timeline."""
import argparse
import json
from pathlib import Path

from review_board import clip_seconds, load_plan, relative_media


def build(plan, directory):
    clips = {clip["id"]: clip for clip in plan["candidates"]}
    paths = {c["asset_id"]: c["source"] for c in plan["candidates"]}
    cursor = 0.0
    cues = []
    changed = []
    for beat in plan["beats"]:
        if beat.get("review_required"):
            changed.append(beat["id"])
        for sid in beat["selected"]:
            c = clips[sid]
            seconds = clip_seconds(c)
            row = dict(beat=beat["id"], clip=sid, timeline_in=round(cursor, 6),
                       duration=round(seconds, 6), asset_id=c["asset_id"],
                       picture=relative_media(c["source"], directory))
            if c["kind"] == "video":
                row.update(source_in=c["source_in"], source_out=c["source_out"],
                           speed=c.get("speed", 1))
            sound = c.get("audio_source")
            if sound is None:
                row["mode"] = "check_original_or_silent" if c["kind"] == "video" else "photo"
            else:
                source = sound.get("source") or paths[sound["asset_id"]]
                row.update(mode="replace_original", mute_original=True,
                           audio=dict(asset_id=sound["asset_id"],
                                      source=relative_media(source, directory),
                                      source_in=sound["source_in"], source_out=sound["source_out"],
                                      speed=sound.get("speed", 1)))
                # Only suggest a direct track for straight cuts at source speed.
                if sound.get("speed", 1) == 1 and abs(sound["source_out"]-sound["source_in"]-seconds)<1e-5:
                    row["track"] = dict(source=row["audio"]["source"], role="original",
                                        source_in=sound["source_in"], duration=round(seconds, 6),
                                        timeline_in=row["timeline_in"])
                else:
                    row["needs_retime"] = True
            cues.append(row)
            cursor += seconds
    return dict(schema="vlog-sound-cues/2", version=plan["version"], edition=plan["edition"],
                timing="selection_straight_cuts_only", duration=round(cursor, 6),
                needs_review=changed, cues=cues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".json":
            raise ValueError("Use a new JSON file for the cue sheet")
        result = build(load_plan(args.plan.absolute()), args.output.absolute().parent)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2, ensure_ascii=False)
            out.write("\n")
        print(json.dumps({"clips":len(result["cues"]), "duration":result["duration"],
                          "needs_review":result["needs_review"]}))
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    main()
