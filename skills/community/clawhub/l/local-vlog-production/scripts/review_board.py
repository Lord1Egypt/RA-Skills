"""Build a local selection page and its script from the same reviewed material."""
import argparse
import copy
import hashlib
import json
import math
import os
import re
import stat
import tempfile
from html import escape
from pathlib import Path
from urllib.parse import quote


REVIEW_NOTE = "画面、旁白、原声落点与后续时点待核对。保留原稿供对照。"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def nonempty(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"缺少文字字段 {key}")
    return value


def index_by_id(records, name):
    if not isinstance(records, list):
        raise ValueError(f"{name} 必须为列表")
    indexed = {}
    for record in records:
        identifier = nonempty(record, "id")
        if identifier in indexed:
            raise ValueError(f"{name} 编号重复 {identifier}")
        indexed[identifier] = record
    return indexed


def number(record, key, default=None):
    value = record.get(key, default)
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError(f"{record['id']} 的 {key} 需要有限数值")
    return value


def interval_seconds(clip):
    start = number(clip, "source_in")
    end = number(clip, "source_out")
    speed = number(clip, "speed", 1)
    if start < 0 or end <= start or speed <= 0:
        raise ValueError(f"{clip['id']} 的原片区间或速度无效")
    return (end - start) / speed


def clip_seconds(clip):
    if clip["kind"] == "photo":
        return number(clip, "duration")
    return interval_seconds(clip)


def check_audio(clip, sources):
    audio = clip.get("audio_source")
    if audio is None:
        return
    key = clip["id"]
    if not isinstance(audio, dict) or clip["kind"] != "video":
        raise ValueError(f"{key} 的 audio_source 需要附在视频上的独立原声区间")
    asset = nonempty(audio, "asset_id")
    duration = interval_seconds(dict(audio, id=key + " 原声"))
    if abs(duration - clip_seconds(clip)) > .080000001:
        raise ValueError(f"{key} 的独立原声与画面变速后时长相差超过 80 毫秒")
    paths = sources.get(asset, set())
    if audio.get("source"):
        if paths and audio["source"] not in paths:
            raise ValueError(f"{key} 的独立原声与已知素材 {asset} 路径不符")
        paths = {audio["source"]}
    elif len(paths) != 1:
        raise ValueError(f"{key} 的独立原声 {asset} 需要唯一来源或明确填写 source")
    if not clip.get("preview") or clip["preview"] in paths or clip["preview"] == clip["source"]:
        raise ValueError(f"{key} 的独立原声需要单独预混的 preview，不能直接播放原片")


def check_selections(beats, clips):
    used = set()
    for beat in beats:
        chosen = beat.get("selected")
        if not isinstance(chosen, list):
            raise ValueError(f"{beat['id']} 需要已选列表，留空用 []")
        for key in chosen:
            if not isinstance(key, str) or key not in clips or key in used:
                raise ValueError(f"{beat['id']} 的候选编号无效或重复 {key}")
            used.add(key)


def reviewed_media(path, clip_id):
    path = Path(os.path.abspath(path))
    # Review only named files. Keep links inside the workspace source tree opaque.
    inside_sources = False
    for component in (*reversed(path.parents), path):
        inside_sources = inside_sources or component.name == "素材"
        if inside_sources:
            info = component.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError(f"{clip_id} 的素材路径经过链接，请引用审阅过的原件 {component}")
    if not path.is_file():
        raise ValueError(f"{clip_id} 缺少本地材料 {path}")
    return path


def load_plan(path):
    plan = read_json(path)
    for key in ("project", "edition", "version"):
        nonempty(plan, key)
    beats = index_by_id(plan["beats"], "段落")
    clips = index_by_id(plan["candidates"], "候选")
    if not beats:
        raise ValueError("至少需要一个脚本段落")
    sources = {}
    for beat in beats.values():
        if type(beat.get("review_required", False)) is not bool:
            raise ValueError(f"{beat['id']} 的 review_required 需要布尔值")
        for key in ("chapter", "title"):
            nonempty(beat, key)
        for key in ("narration", "sound", "edit"):
            if not isinstance(beat.get(key, ""), str):
                raise ValueError(f"{beat['id']} 的 {key} 需要文字")
    for clip in clips.values():
        for key in ("home", "asset_id", "visual", "source"):
            nonempty(clip, key)
        if clip["home"] not in beats or clip.get("kind") not in ("video", "photo"):
            raise ValueError(f"{clip['id']} 的所属段落或媒体类型无效")
        if not 0 < clip_seconds(clip) < math.inf:
            raise ValueError(f"{clip['id']} 的时长需要大于零")
        if "preview_speed" in clip and (not clip.get("preview") or clip["kind"] != "video" or number(clip, "preview_speed") <= 0):
            raise ValueError(f"{clip['id']} 的预览倍速需要视频预览片和正数")
        for key in ("source", "preview", "thumb"):
            if clip.get(key):
                clip[key] = str(reviewed_media(path.parent / clip[key], clip["id"]))
        if clip["kind"] == "video":
            sources.setdefault(clip["asset_id"], set()).add(clip["source"])
        audio = clip.get("audio_source")
        if isinstance(audio, dict) and "source" in audio:
            audio["source"] = str(reviewed_media(path.parent / nonempty(audio, "source"), clip["id"]))
    for clip in clips.values():
        check_audio(clip, sources)
    check_selections(beats.values(), clips)
    return plan


def fingerprint(plan):
    data = json.dumps(plan, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def apply_choices(plan, choices):
    if choices.get("schema") != "vlog-review/1" or choices.get("base") != fingerprint(plan):
        raise ValueError("选择文件来自另一份分镜。请在对应底版合并，再按段落编号带入当前稿。")
    edits = index_by_id(choices["beats"], "选材反馈")
    base = index_by_id(plan["beats"], "段落")
    if edits.keys() != base.keys():
        raise ValueError("选择文件中的段落与底稿不一致")
    check_selections(edits.values(), index_by_id(plan["candidates"], "候选"))
    for key, update in edits.items():
        if not isinstance(update.get("narration"), str):
            raise ValueError(f"{key} 的旁白需要文字")
    for key, beat in base.items():
        update = edits[key]
        # Derive flags from the base, never trust a stale or edited client flag.
        if beat["selected"] != update["selected"] or beat.get("narration", "") != update["narration"]:
            beat["review_required"] = True
        beat.update(selected=list(update["selected"]), narration=update["narration"])


def relative_media(path, output):
    try:
        return Path(os.path.relpath(path, output)).as_posix()
    except ValueError:  # Windows sources on a different volume.
        return Path(path).as_posix()


def media_url(value):
    path = Path(value)
    return path.as_uri() if path.is_absolute() else quote(value, safe="/")


def timecode(seconds):
    tenths = math.floor(seconds * 10 + 0.5)
    return f"{tenths // 600}:{tenths % 600 // 10:02}.{tenths % 10}"


def interval_label(clip):
    speed = clip.get("speed", 1)
    rate = f"，{speed:g} 倍速" if speed != 1 else ""
    return f"{timecode(clip['source_in'])}–{timecode(clip['source_out'])}{rate}"


def source_label(clip):
    if clip["kind"] == "photo":
        return f"照片 {clip['duration']:g} 秒"
    label = "原片 " + interval_label(clip)
    if clip.get("audio_source"):
        audio = clip["audio_source"]
        label += f" · 独立原声 {audio['asset_id']} {interval_label(audio)}"
    return label


def script_text(plan):
    clips = index_by_id(plan["candidates"], "候选")
    rows = [f"# {plan['project']} · {plan['edition']} · {plan['version']}", "",
            "[打开选材与片段预览](index.html)", ""]
    previous = None
    cursor = 0
    for beat in plan["beats"]:
        if beat["chapter"] != previous:
            rows.extend([f"## {beat['chapter']}", ""])
            previous = beat["chapter"]
        chosen = [clips[key] for key in beat["selected"]]
        end = cursor + sum(clip_seconds(clip) for clip in chosen)
        rows.extend([f"### {beat['id']}　{beat['title']}", "",
                     f"选材串联 {timecode(cursor)}–{timecode(end)}", ""])
        for clip in chosen:
            rows.append(f"- {clip['visual']}（{clip['id']} / {clip['asset_id']}，{source_label(clip)}）")
        if not chosen:
            rows.append("本段待选画面。")
        if beat.get("review_required"):
            rows.extend(["", "**待复核**　" + REVIEW_NOTE])
        for key, label in (("narration", "旁白"), ("sound", "声音"), ("edit", "剪辑")):
            if beat.get(key):
                rows.extend(["", f"**{label}**　{beat[key]}"])
        rows.append("")
        cursor = end
    return "\n".join(rows) + "\n"


def write_bundle(plan, output):
    base = fingerprint(plan)
    plan = copy.deepcopy(plan)
    clips = []
    for clip in plan["candidates"]:
        for field in ("source", "preview", "thumb"):
            if clip.get(field):
                clip[field] = relative_media(clip[field], output)
        audio = clip.get("audio_source")
        if audio and audio.get("source"):
            audio["source"] = relative_media(audio["source"], output)
        start = clip.get("source_in", 0) if not clip.get("preview") else 0
        seconds = clip_seconds(clip)
        clips.append({"id": clip["id"], "home": clip["home"], "asset_id": clip["asset_id"],
                      "kind": clip["kind"], "visual": clip["visual"], "sourceLabel": source_label(clip),
                      "src": media_url(clip.get("preview") or clip["source"]),
                      "thumb": media_url(clip["thumb"]) if clip.get("thumb") else "",
                      "start": start, "duration": seconds, "speed": clip.get("preview_speed", clip.get("speed", 1))})
        if audio:
            # The player needs timing and provenance, never the raw sound file path.
            clips[-1]["audio_source"] = {k: audio[k] for k in ("asset_id", "source_in", "source_out")}
            clips[-1]["audio_source"]["speed"] = audio.get("speed", 1)
    data = {key: plan[key] for key in ("project", "edition", "version", "beats")}
    data.update(base=base, clips=clips, reviewNote=REVIEW_NOTE)
    data_json = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    template = Path(__file__).resolve().parents[1] / "assets" / "selection-review.html"
    title = " · ".join([plan["project"], plan["edition"], plan["version"]])
    fields = {"{{TITLE}}": escape(title), "{{PLAN}}": data_json}
    html = re.sub(r"{{(?:TITLE|PLAN)}}", lambda match: fields[match[0]], template.read_text(encoding="utf-8"))
    if output.exists():
        raise ValueError(f"版本目录已有内容，请选用新目录 {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".vlog-review-") as temporary:
        stage = Path(temporary) / "bundle"
        stage.mkdir()
        (stage / "index.html").write_text(html, encoding="utf-8")
        (stage / "分镜脚本.md").write_text(script_text(plan), encoding="utf-8")
        (stage / "分镜选材.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="审阅后的分镜选材 JSON")
    parser.add_argument("output", type=Path, help="新的成对交付目录")
    parser.add_argument("--choices", type=Path, help="从对应底版 HTML 导出的选择")
    parser.add_argument("--version", help="新版本标识")
    args = parser.parse_args()
    try:
        plan = load_plan(args.plan.resolve())
        if args.choices:
            if not args.version or args.version == plan["version"]:
                raise ValueError("合并选材时请给本次修订设置新版本")
            apply_choices(plan, read_json(args.choices))
        if args.version:
            plan["version"] = args.version
        write_bundle(plan, args.output.resolve())
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    print(args.output.resolve() / "index.html")


if __name__ == "__main__":
    main()
