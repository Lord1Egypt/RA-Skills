#!/usr/bin/env python3
"""Check a fixed-duration video generation plan locally; no network or packages."""

import argparse
import json
import math
import re
import sys
from urllib.parse import urlparse


EPS = 0.000001
MODES = {"master_rebuild", "source_reference", "hybrid", "approximate"}
JOB_MODES = {"master_rebuild", "source_reference", "approximate"}
ASSET_USAGES = {"source_structure", "identity", "product", "brand", "keyframe", "continuity", "audio"}
SOURCE_ORIGINS = {"user_source", "generated_output", "sanitized_guide"}
SOURCE_SAFETY = {"clean", "isolated", "controlled_conflict"}
QC_REQUIRED_USAGES = {"brand", "keyframe"}
FIDELITY_TARGETS = {"strict", "standard", "approximate"}
SUBSECOND_RE = re.compile(r"(?<![\d.])(0(?:\.\d+)?)(?=\s*(?:秒|s\b))", re.IGNORECASE)
HIDDEN_CUT_RE = re.compile(
    r"卡间硬切|段间硬切|每(?:张|卡).{0,16}硬切|"
    r"(?:[二三四五六七八九十2-9]|×\s*[2-9]).{0,12}(?:张|段|卡).{0,20}(?:硬切|快切|轮播|穿屏)"
)


def number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def integer_number(value):
    return isinstance(value, int) and not isinstance(value, bool)


def nonempty_string_list(value):
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and item.strip() for item in value)
    )


def media_reference(value):
    if not isinstance(value, str) or not value or re.search(r"\{\{.*?\}\}", value):
        return False
    parsed = urlparse(value)
    if parsed.scheme in ("http", "https"):
        return bool(parsed.netloc) and not any(c.isspace() for c in value)
    if parsed.scheme == "asset":
        return bool(parsed.netloc or parsed.path)
    return value.startswith("data:") and ";base64," in value and bool(value.split(",", 1)[1])


def validate(plan):
    errors, warnings = [], []
    if not isinstance(plan, dict):
        return ["plan must be an object"], warnings
    if plan.get("schema_version") != "2.0":
        errors.append("schema_version must be 2.0")

    strategy = plan.get("replication_strategy")
    mode = None
    if not isinstance(strategy, dict):
        errors.append("replication_strategy must be an object")
        strategy = {}
    else:
        mode = strategy.get("mode")
        if mode not in MODES:
            errors.append("replication_strategy.mode is invalid")
        fidelity_target = strategy.get("fidelity_target")
        if fidelity_target not in FIDELITY_TARGETS:
            errors.append("replication_strategy.fidelity_target is invalid")
        if not isinstance(strategy.get("reason"), str) or not strategy["reason"].strip():
            errors.append("replication_strategy.reason is required")
        signatures = strategy.get("signature_features")
        if (
            not isinstance(signatures, list)
            or not 3 <= len(signatures) <= 8
            or any(not isinstance(item, str) or not item.strip() for item in signatures)
        ):
            errors.append("replication_strategy.signature_features must contain 3 to 8 nonempty strings")
        analyzed = strategy.get("source_video_used_for_analysis")
        passed = strategy.get("source_video_passed_to_generation")
        if not isinstance(analyzed, bool) or not isinstance(passed, bool):
            errors.append("replication_strategy source-video flags must be booleans")
        if mode == "master_rebuild" and not (
            analyzed is True
            or isinstance(strategy.get("template_id"), str) and strategy["template_id"].strip()
        ):
            errors.append("master_rebuild requires analyzed source video or a template_id")
        if mode in {"source_reference", "hybrid"} and analyzed is not True:
            errors.append(mode + " requires source video analysis")
        if mode == "source_reference" and passed is not True:
            errors.append("source_reference must pass source video to generation")
        if mode == "approximate":
            losses = strategy.get("approximate_losses")
            if strategy.get("user_accepted_approximation") is not True:
                errors.append("approximate mode requires explicit user acceptance")
            if not isinstance(losses, list) or not losses:
                errors.append("approximate mode must list expected losses")

    reference_assets = plan.get("reference_assets")
    asset_ids, asset_sources, asset_usages, asset_shots = set(), {}, {}, {}
    if not isinstance(reference_assets, list):
        errors.append("reference_assets must be an array")
        reference_assets = []
    for i, asset in enumerate(reference_assets):
        label = f"reference_assets[{i}]"
        if not isinstance(asset, dict):
            errors.append(label + " must be an object")
            continue
        asset_id = asset.get("id")
        if not isinstance(asset_id, str) or not asset_id or asset_id in asset_ids:
            errors.append(label + " must have a unique nonempty id")
        else:
            asset_ids.add(asset_id)
        kind = asset.get("kind")
        if kind not in {"image", "video", "audio"}:
            errors.append(label + ".kind must be image, video, or audio")
        usage = asset.get("usage")
        if usage not in ASSET_USAGES:
            errors.append(label + ".usage is invalid")
        elif isinstance(asset_id, str) and asset_id:
            asset_usages[asset_id] = usage
        assigned_shots = asset.get("shots", [])
        if not isinstance(assigned_shots, list) or any(
            not isinstance(item, str) or not item.strip() for item in assigned_shots
        ):
            errors.append(label + ".shots must be an array of nonempty strings")
            assigned_shots = []
        if isinstance(asset_id, str) and asset_id:
            asset_shots[asset_id] = set(assigned_shots)
        if usage == "source_structure" and kind != "video":
            errors.append(label + " source_structure must be a video")
        if usage == "source_structure":
            origin = asset.get("origin")
            source_safety = asset.get("source_safety")
            if origin not in SOURCE_ORIGINS:
                errors.append(label + ".origin is invalid for source_structure")
            if source_safety not in SOURCE_SAFETY:
                errors.append(label + ".source_safety must be clean, isolated, or controlled_conflict")
            if source_safety == "controlled_conflict":
                if not nonempty_string_list(asset.get("conflict_items")):
                    errors.append(label + ".conflict_items must list the visible source conflicts")
                if not nonempty_string_list(asset.get("mitigations")):
                    errors.append(label + ".mitigations must list source-conflict controls")
                if asset.get("user_confirmed_risk") is not True:
                    errors.append(label + " controlled conflict requires explicit user confirmation")
            if origin == "generated_output" and asset.get("qc_status") != "passed":
                errors.append(label + " generated output must pass P0 before reuse")
        if usage in QC_REQUIRED_USAGES:
            if asset.get("qc_status") != "passed":
                errors.append(label + ".qc_status must be passed")
            if not nonempty_string_list(asset.get("qc_evidence")):
                errors.append(label + ".qc_evidence must contain checked facts")
        if usage == "continuity":
            if asset.get("origin") != "generated_output":
                errors.append(label + " continuity asset must identify generated_output origin")
            if asset.get("qc_status") != "passed":
                errors.append(label + " continuity asset must pass P0 before reuse")
            if not nonempty_string_list(asset.get("qc_evidence")):
                errors.append(label + ".qc_evidence must contain P0 checks")
        source = asset.get("source")
        if not media_reference(source):
            errors.append(label + ".source is not a valid media reference")
        else:
            if source in asset_sources:
                errors.append(label + ".source duplicates another reference asset")
            asset_sources[source] = asset_id
        if not isinstance(asset.get("role"), str) or not asset["role"].strip():
            errors.append(label + ".role is required")
        inherit = asset.get("inherit")
        ignore = asset.get("ignore")
        if not isinstance(inherit, list) or not inherit:
            errors.append(label + ".inherit must be a nonempty array")
        if not isinstance(ignore, list):
            errors.append(label + ".ignore must be an array")

    total = plan.get("duration_seconds")
    limits = plan.get("limits", {})
    if not integer_number(total) or total <= 0:
        return ["duration_seconds must be a positive integer"], warnings
    source_total = plan.get("source_duration_seconds")
    if source_total is not None and (not number(source_total) or source_total <= 0):
        errors.append("source_duration_seconds must be a positive finite number")
    if number(source_total) and abs(source_total - total) > EPS:
        normalization = plan.get("duration_normalization")
        if not isinstance(normalization, dict):
            errors.append("duration_normalization is required when source and target durations differ")
        else:
            if normalization.get("method") != "nearest_integer_half_up":
                errors.append("duration_normalization.method must be nearest_integer_half_up")
            if normalization.get("user_confirmed") is not True:
                errors.append("duration normalization requires explicit user confirmation")
            delta = normalization.get("delta_seconds")
            if not number(delta) or abs(delta - (total - source_total)) > EPS:
                errors.append("duration_normalization.delta_seconds does not match target minus source")
            expected_total = math.floor(source_total + 0.5)
            if total != expected_total:
                errors.append("duration_seconds must be the nearest integer using half-up rounding")
    if not isinstance(limits, dict):
        return ["limits must be an object from the current tool schema"], warnings
    lower, upper, model = (limits.get(k) for k in ("min_seconds", "max_seconds", "model"))
    if not number(lower) or not number(upper) or not 0 < lower <= upper:
        return ["invalid model duration limits"], warnings
    if not isinstance(model, str) or not model.strip():
        errors.append("limits.model is required")
    if total < lower:
        errors.append("target duration is below the model minimum")

    evidence_precision = plan.get("evidence_precision")
    visual_sampling_fps = None
    timing_tolerance = None
    subsecond_confirmed = False
    timing_sources = []
    if not isinstance(evidence_precision, dict):
        errors.append("evidence_precision must be an object")
    else:
        visual_sampling_fps = evidence_precision.get("visual_sampling_fps")
        timing_tolerance = evidence_precision.get("timing_tolerance_seconds")
        subsecond_confirmed = evidence_precision.get("subsecond_timing_confirmed")
        timing_sources = evidence_precision.get("timing_sources")
        if not number(visual_sampling_fps) or visual_sampling_fps <= 0:
            errors.append("evidence_precision.visual_sampling_fps must be positive")
        if not number(timing_tolerance) or timing_tolerance < 0:
            errors.append("evidence_precision.timing_tolerance_seconds must be nonnegative")
        if not isinstance(subsecond_confirmed, bool):
            errors.append("evidence_precision.subsecond_timing_confirmed must be boolean")
            subsecond_confirmed = False
        if not nonempty_string_list(timing_sources):
            errors.append("evidence_precision.timing_sources must contain evidence labels")
            timing_sources = []
        if (
            subsecond_confirmed
            and number(visual_sampling_fps)
            and visual_sampling_fps < 4
            and not {"high_fps_frames", "audio_beat_map"}.intersection(timing_sources)
        ):
            errors.append("subsecond timing needs high_fps_frames or audio_beat_map evidence")

    def timeline(key):
        rows = plan.get(key)
        if not isinstance(rows, list) or not rows:
            errors.append(key + " must be a nonempty array")
            return []
        cursor, seen = 0, set()
        for i, row in enumerate(rows):
            label = f"{key}[{i}]"
            if not isinstance(row, dict):
                errors.append(label + " must be an object")
                continue
            rid = row.get("id")
            if not isinstance(rid, str) or not rid or rid in seen:
                errors.append(label + " must have a unique nonempty id")
            else:
                seen.add(rid)
            start, end = row.get("start"), row.get("end")
            if not number(start) or not number(end) or start < 0 or end <= start:
                errors.append(label + " must have 0 <= start < end")
                continue
            if abs(start - cursor) > EPS:
                errors.append(label + " has a timeline gap or overlap")
            if end > total + EPS:
                errors.append(label + " extends beyond target duration")
            cursor = end
        if abs(cursor - total) > EPS:
            errors.append(key + " must cover the full target duration")
        return rows

    shots = timeline("shots")
    shot_ids = set()
    shot_rows = {}
    required_shot_fields = ("purpose", "start_state", "camera", "action", "end_state", "transition")
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            continue
        shot_ids.add(shot.get("id"))
        shot_rows[shot.get("id")] = shot
        for field in required_shot_fields:
            if not isinstance(shot.get(field), str) or not shot[field].strip():
                errors.append(f"shots[{i}].{field} is required")
        shot_text = " ".join(
            str(shot.get(field, ""))
            for field in ("purpose", "start_state", "camera", "action", "end_state", "transition")
        )
        if HIDDEN_CUT_RE.search(shot_text):
            errors.append(f"shots[{i}] collapses multiple hard-cut units; split them into atomic shots")

    source_shot_map = plan.get("source_shot_map")
    mapped_targets, target_counts = set(), {}
    if not isinstance(source_shot_map, list) or not source_shot_map:
        errors.append("source_shot_map must be a nonempty array")
        source_shot_map = []
    for i, mapping in enumerate(source_shot_map):
        label = f"source_shot_map[{i}]"
        if not isinstance(mapping, dict):
            errors.append(label + " must be an object")
            continue
        source_ids = mapping.get("source_shot_ids")
        if (
            not isinstance(source_ids, list)
            or not source_ids
            or any(not isinstance(item, str) or not item.strip() for item in source_ids)
        ):
            errors.append(label + ".source_shot_ids must be a nonempty array")
        targets = mapping.get("target_shot_ids")
        if not isinstance(targets, list) or not targets:
            errors.append(label + ".target_shot_ids must be a nonempty array")
        else:
            for target in targets:
                if target not in shot_ids:
                    errors.append(label + " references an unknown target shot")
                mapped_targets.add(target)
                target_counts[target] = target_counts.get(target, 0) + 1
        preserve = mapping.get("preserve")
        replace = mapping.get("replace")
        if not isinstance(preserve, list) or not preserve:
            errors.append(label + ".preserve must be a nonempty array")
        if not isinstance(replace, list):
            errors.append(label + ".replace must be an array")
    if shot_ids and mapped_targets != shot_ids:
        errors.append("source_shot_map must cover every target shot")
    if any(count != 1 for count in target_counts.values()):
        errors.append("each target shot must appear exactly once in source_shot_map")

    jobs = timeline("jobs")
    if total <= upper and len(jobs) > 1:
        reason = plan.get("segmentation_reason")
        if not isinstance(reason, str) or not reason.strip():
            errors.append("multiple jobs within one-call duration require segmentation_reason")
    elif jobs and len(jobs) > math.ceil(total / upper):
        warnings.append("more jobs than the minimum; consider longer legal segments")
    job_ids = []
    has_source_reference_job = False
    prompt_hygiene = plan.get("prompt_hygiene")
    source_terms_for_qc = []
    if not isinstance(prompt_hygiene, dict):
        errors.append("prompt_hygiene must be an object")
    else:
        if prompt_hygiene.get("policy") != "target_only":
            errors.append("prompt_hygiene.policy must be target_only")
        source_terms_for_qc = prompt_hygiene.get("source_terms_for_qc")
        if not isinstance(source_terms_for_qc, list) or any(
            not isinstance(item, str) or not item.strip() for item in source_terms_for_qc
        ):
            errors.append("prompt_hygiene.source_terms_for_qc must be an array of nonempty strings")
            source_terms_for_qc = []
    for i, job in enumerate(jobs):
        if not isinstance(job, dict):
            continue
        label = f"jobs[{i}]"
        request = job.get("request")
        if not isinstance(request, dict):
            errors.append(label + ".request must be an object")
            job_ids.append(job.get("id"))
            continue
        if request.get("model") != model:
            errors.append(label + " model does not match limits.model")
        duration = request.get("duration")
        if not integer_number(duration):
            errors.append(label + " request.duration must be an integer")
        elif not lower <= duration <= upper:
            errors.append(label + " duration is outside model limits")
        elif number(job.get("start")) and number(job.get("end")):
            if abs(duration - (job["end"] - job["start"])) > EPS:
                errors.append(label + " request duration does not match its timeline span")
        prompt = request.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            errors.append(label + " prompt must be a nonempty string")
        elif re.search(r"\{\{[\s\S]*?\}\}|\$\{[^}]+\}", prompt):
            errors.append(label + " prompt contains unresolved variables")
        elif source_terms_for_qc:
            normalized_prompt = prompt.casefold()
            for source_term in source_terms_for_qc:
                if source_term.casefold() in normalized_prompt:
                    errors.append(label + ".prompt leaks source-only QC term: " + source_term)
        if isinstance(prompt, str) and not subsecond_confirmed:
            subsecond_values = [float(match) for match in SUBSECOND_RE.findall(prompt)]
            if subsecond_values:
                errors.append(label + " contains subsecond timing without confirmed timing evidence")
        for field, maximum in (("images", 30), ("videos", 10), ("audios", 10)):
            refs = request.get(field)
            if refs is not None and (
                not isinstance(refs, list)
                or len(refs) > maximum
                or any(not media_reference(ref) for ref in refs)
            ):
                errors.append(label + "." + field + " contains invalid or excessive references")
            elif isinstance(refs, list):
                for ref in refs:
                    if ref not in asset_sources:
                        errors.append(label + "." + field + " contains an unassigned reference")
        reference_ids = job.get("reference_ids")
        if not isinstance(reference_ids, list):
            errors.append(label + ".reference_ids must be an array")
            reference_ids = []
        if len(reference_ids) != len(set(reference_ids)) or any(ref not in asset_ids for ref in reference_ids):
            errors.append(label + ".reference_ids contains duplicates or unknown ids")
        request_refs = []
        for field in ("images", "videos", "audios"):
            if isinstance(request.get(field), list):
                request_refs.extend(request[field])
        expected_ids = {asset_sources[ref] for ref in request_refs if ref in asset_sources}
        if set(reference_ids) != expected_ids:
            errors.append(label + ".reference_ids must exactly match request media")

        job_mode = job.get("strategy_mode", mode)
        if job_mode not in JOB_MODES:
            errors.append(label + ".strategy_mode is invalid")
        if mode == "hybrid" and "strategy_mode" not in job:
            errors.append(label + ".strategy_mode is required for hybrid plans")
        if job_mode == "source_reference" and not request.get("videos"):
            errors.append(label + " source_reference job must include request.videos")
        if job_mode == "source_reference":
            has_source_reference_job = True
            if not any(asset_usages.get(ref) == "source_structure" for ref in reference_ids):
                errors.append(label + " source_reference job must bind a source_structure asset")
        if job_mode == "approximate" and strategy.get("user_accepted_approximation") is not True:
            errors.append(label + " approximate job lacks user acceptance")

        target_shot_ids = job.get("target_shot_ids")
        if not isinstance(target_shot_ids, list) or not target_shot_ids or any(
            not isinstance(item, str) or item not in shot_ids for item in target_shot_ids
        ):
            errors.append(label + ".target_shot_ids must list known target shots")
            target_shot_ids = []
        elif len(target_shot_ids) != len(set(target_shot_ids)):
            errors.append(label + ".target_shot_ids contains duplicates")
        job_start, job_end = job.get("start"), job.get("end")
        covered_shots = set()
        if number(job_start) and number(job_end):
            covered_shots = {
                shot_id
                for shot_id, shot in shot_rows.items()
                if number(shot.get("start"))
                and number(shot.get("end"))
                and shot["start"] >= job_start - EPS
                and shot["end"] <= job_end + EPS
            }
        if target_shot_ids and set(target_shot_ids) != covered_shots:
            errors.append(label + ".target_shot_ids must exactly match shots inside the job span")

        keyframe_ids = [ref for ref in reference_ids if asset_usages.get(ref) == "keyframe"]
        brand_or_keyframe_ids = [
            ref for ref in reference_ids if asset_usages.get(ref) in {"brand", "keyframe"}
        ]
        if strategy.get("fidelity_target") == "strict":
            if len(target_shot_ids) > 3:
                errors.append(label + " strict replication allows at most 3 atomic shots per generation job")
            if integer_number(duration) and duration > 8:
                errors.append(label + " strict replication generation jobs must be 8 seconds or shorter")
            if job_mode == "master_rebuild":
                if not keyframe_ids:
                    errors.append(label + " strict master_rebuild requires checked keyframe references")
                else:
                    for shot_id in target_shot_ids:
                        if not any(shot_id in asset_shots.get(ref, set()) for ref in keyframe_ids):
                            errors.append(label + " lacks keyframe coverage for target shot: " + shot_id)

        locks = job.get("exact_text_locks", [])
        if not isinstance(locks, list) or any(not isinstance(item, str) or not item for item in locks):
            errors.append(label + ".exact_text_locks must be an array of nonempty strings")
        elif isinstance(prompt, str):
            for locked_text in locks:
                if locked_text not in prompt:
                    errors.append(label + ".prompt is missing exact text lock: " + locked_text)
        if strategy.get("fidelity_target") == "strict" and len(locks) > 4:
            errors.append(label + " strict replication allows at most 4 exact text locks per job")
        if locks and not brand_or_keyframe_ids:
            errors.append(label + " exact text locks require a brand or keyframe reference")
        controlled_sources = [
            ref
            for ref in reference_ids
            if asset_usages.get(ref) == "source_structure"
            and next(
                (
                    asset.get("source_safety")
                    for asset in reference_assets
                    if isinstance(asset, dict) and asset.get("id") == ref
                ),
                None,
            )
            == "controlled_conflict"
        ]
        if controlled_sources:
            if job_mode != "source_reference":
                errors.append(label + " controlled-conflict source is only valid for source_reference jobs")
            if not keyframe_ids:
                errors.append(label + " controlled-conflict source requires target keyframes")
            for shot_id in target_shot_ids:
                if not any(shot_id in asset_shots.get(ref, set()) for ref in keyframe_ids):
                    errors.append(label + " controlled-conflict source lacks target keyframe for: " + shot_id)
        dependency = job.get("depends_on")
        if dependency is not None:
            if not job_ids or dependency != job_ids[-1]:
                errors.append(label + " continuity dependency must be the preceding job")
            if not request.get("videos") and not request.get("images"):
                errors.append(label + " continuation reference has not been bound yet")
        job_ids.append(job.get("id"))
    if has_source_reference_job and strategy.get("source_video_passed_to_generation") is not True:
        errors.append("replication_strategy must record that source video was passed to generation")
    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="04-generation-plan.json")
    args = parser.parse_args()
    try:
        with open(args.plan, encoding="utf-8") as handle:
            plan = json.load(handle)
        errors, warnings = validate(plan)
    except (OSError, ValueError, TypeError) as exc:
        errors, warnings = [str(exc)], []
    print(json.dumps({"valid": not errors, "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
