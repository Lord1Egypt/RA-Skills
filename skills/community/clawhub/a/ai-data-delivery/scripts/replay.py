#!/usr/bin/env python3
"""Correct an existing grouped distinct-count metric and replay it on authorized local data."""
import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workbench.knowledge import KnowledgeService, containers
from workbench.replay import (ENGINE, canonical, check_period, checks, context_boundaries,
                              difference, fingerprint, members, prepare)
from workbench.scenario_contract import closure
from workbench.semantic_package import PackageError, read_package
from workbench.store import Conflict, Store


def pairs(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError(f"JSON 重复键 {k}")
        result[k] = v
    return result


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)


def read_csv(raw):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    head = next(reader, [])
    if not head or len(head) != len(set(head)) or any(not h.strip() for h in head):
        raise ValueError("CSV 需要不重复的非空表头")
    rows = []
    for i, row in enumerate(reader, 2):
        if not row:
            continue
        if len(row) != len(head):
            raise ValueError(f"CSV 第 {i} 条列数不符")
        rows.append(dict(zip(head, row)))
    return rows


def run(args):
    package = read_package(args.package)
    if package.manifest["draft"] or not package.verify()["complete"]:
        raise ValueError("请先解决知识缺口，使用已确认的完整包")
    if args.id not in package.index:
        raise ValueError("本包不含指定指标，请核对范围和 ID")
    a = package.index[args.id]
    plan = a.get("properties", {}).get("replay")
    if a["kind"] != "metric" or not plan:
        raise ValueError(f"{args.id} 没有可复算的指标定义，请先明确绑定并校正")
    required, missing = package._required([args.id])
    if missing:
        raise ValueError("所选指标缺少必要依赖")
    check_period((package.index[aid] for aid in required), args.start, args.end)
    warnings = set()
    for offset in range(0, len(required), 500):
        context = package.context([args.id], detail="summary", limit=500, offset=offset)
        gaps = [g for g in context.get("gaps", []) if g["code"] != "CONTEXT_TRUNCATED"]
        if gaps:
            raise PackageError("REVIEW_CONTEXT", "请先核对来源与口径缺口", gaps=gaps)
        warnings.update(w["asset_id"] for w in context.get("source_warnings", []))
    raw = Path(args.csv).read_bytes()
    rows = read_csv(raw)
    groups = members(plan, rows, args.start, args.end)
    result = {"engine": ENGINE, "metric": args.id, "project": package.manifest["project_id"],
              "scope": a["scope"], "domain": a["domain"], "snapshot": package.manifest["snapshot_id"],
              "period": [args.start, args.end], "input_sha256": hashlib.sha256(raw).hexdigest(),
              "model_sha256": package.manifest["model_sha256"], "plan_sha256": fingerprint(plan),
              "rows": len(rows), "members": groups, "counts": {k: len(v) for k, v in groups.items()},
              "source_warning_ids": sorted(warnings),
              "scope_limits": context_boundaries(package.index[i] for i in sorted(required))["scope_limits"],
              "answer_verified": False, "is_latest": "unknown_offline",
              "boundary": "仅复算所给本地数据，未核验数据完整性、外部执行或业务适用性"}
    if args.baseline:
        old = load(args.baseline)
        if not isinstance(old, dict) or any(old.get(k) != result[k] for k in
                ("engine", "project", "metric", "domain", "scope", "period")):
            raise ValueError("请选同一项目、指标、适用范围及期间的原始结果")
        prior = canonical(old.get("members"))
        if (not isinstance(old.get("snapshot"), str) or not old["snapshot"].strip() or
                any(not isinstance(old.get(k), str) or not re.fullmatch("[0-9a-f]{64}", old[k])
                    for k in ("input_sha256", "plan_sha256", "model_sha256"))):
            raise ValueError("原结果缺少快照或有效的输入、模型与计划指纹")
        if (not isinstance(old.get("counts"), dict) or any(type(v) is not int for v in old["counts"].values())
                or old["counts"] != {k: len(v) for k, v in prior.items()}):
            raise ValueError("原结果的分组计数和明细不一致")
        result["comparison"] = {"baseline": old.get("snapshot"), "same_input": old.get("input_sha256") == result["input_sha256"],
                                "same_plan": old.get("plan_sha256") == result["plan_sha256"],
                                "changed_groups": difference(prior, groups)}
    if args.observed:
        # A separate system's supplied member sets, never an assertion of provenance.
        actual = canonical(load(args.observed))
        delta = difference(groups, actual)
        result["observed"] = {"status": "mismatch" if delta else "matched", "against_plan": delta}
    if args.out:
        with Path(args.out).open("x", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    targets = parser.add_mutually_exclusive_group(required=True)
    targets.add_argument("--project", help="Existing authoring directory")
    targets.add_argument("--package", help="Verified exported model or question package")
    parser.add_argument("--revision", type=int, help="Reviewed project revision for apply")
    parser.add_argument("--operation-id", help="Reuse for retry with identical input")
    sub = parser.add_subparsers(required=True, dest="command")
    for cmd in ("preview", "apply"):
        edit = sub.add_parser(cmd, help="Check a proposed correction" if cmd == "preview" else "Save an authorized correction and its private examples")
        edit.add_argument("--file", required=True, help="Correction JSON")
        if cmd == "apply":
            edit.add_argument("--confirm", action="store_true", required=True)
    check = sub.add_parser("check", help="Recompute stored local examples without changing them")
    check.add_argument("--id")
    compute = sub.add_parser("run", help="Read a confirmed package and a supplied UTF-8 CSV locally")
    for k in ("id", "csv", "start", "end"):
        compute.add_argument("--" + k, required=True, help="end exclusive" if k == "end" else None)
    compute.add_argument("--out", help="New JSON file with member sets and counts")
    compute.add_argument("--baseline", help="Previous run JSON to compare by ID")
    compute.add_argument("--observed", help="Independent result JSON mapping groups to object IDs")
    args = parser.parse_args()
    if bool(args.package) != (args.command == "run"):
        parser.error("run uses --package. preview, apply and check use --project")
    op = args.operation_id or uuid.uuid4().hex
    try:
        ok = True
        if args.command == "run":
            result = run(args)
            ok = result.get("observed", {}).get("status") != "mismatch"
        else:
            if not (Path(args.project) / "project.sqlite").is_file():
                raise ValueError("未找到项目，请核对 --project")
            store = Store(args.project)
            state = store.read()
            sem, know = containers(state["document"])
            if args.command == "check":
                reports = checks(sem, know, {args.id} if args.id else None, detail=True)
                ok = bool(reports) and all(r["status"] == "matched" for r in reports)
                result = {"revision": state["revision"], "checks": reports}
                if not reports:
                    result["message"] = "未找到已登记的复算样例，请核对指标并提供独立预期"
            elif args.command == "preview":
                updates, _, diff = prepare(sem, know, load(args.file))
                scope = closure(sem, [diff["metric"]])
                changed = {a["id"] for a in updates}
                result = {"revision": state["revision"], "diff": diff, "written": False,
                          "current_dependencies": list(scope), "proposed_ids": sorted(changed),
                          "affected_questions": [s["id"] for s in know["scenarios"]
                                                 if changed.intersection(closure(sem, s["asset_ids"]))]}
                ok = diff["ready"]
            else:
                if args.revision is None:
                    raise ValueError("请先 preview，核对逐笔差异后使用原 --revision")
                correction = load(args.file)
                if not isinstance(correction, dict):
                    raise ValueError("校正文件须为 JSON 对象")
                result = KnowledgeService(store).edit({"revision": args.revision, "operation_id": op, "confirm": True},
                                                      correction=correction)
        print(json.dumps({"ok": ok, "result": result, **({"operation_id": op} if args.command == "apply" else {})}, ensure_ascii=False))
        return 0 if ok else 1
    except (OSError, Conflict, ValueError, TypeError, csv.Error) as exc:
        print(json.dumps({"ok": False, "error": str(exc), "operation_id": op,
                          "status": "conflict" if isinstance(exc, Conflict) else "error",
                          **({"details": exc.as_dict()} if isinstance(exc, PackageError) else {})}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
