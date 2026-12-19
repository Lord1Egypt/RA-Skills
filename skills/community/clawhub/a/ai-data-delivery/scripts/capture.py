#!/usr/bin/env python3
"""Capture a scoped ontology from an FDE's JSON notes using the normal model editor.

Names in @table.column and quote locators are resolved at one immutable revision.
No extra model format is stored. No database query or model inference is run.
"""
import argparse
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workbench.authoring_inspect import inspect_model
from workbench.citation import check_object, locate, text
from workbench.knowledge import KnowledgeService, containers
from workbench.semantic_package import PackageError
from workbench.store import Conflict, Store


def unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"Duplicate JSON key / JSON 键重复，请合并或改名：{key}")
        data[key] = value
    return data


def strings(value, path):
    if not isinstance(value, list):
        raise ValueError(f"{path} requires a list / 需要文字列表")
    return [text(x, path) for x in value]


def physical(asset):
    return asset.get("kind") in {"dataset", "field"} or asset.get("relation_type") == "physical_fk"


def expand(notes, sem, know, confirm):
    check_object(notes, "capture", {"domain", "scope", "evidence", "physical", "assets", "patch"})
    additions = check_object(notes.get("assets", {}), "assets")
    patches = check_object(notes.get("patch", {}), "patch")
    if additions.keys() & patches.keys():
        raise ValueError("An ID appears in both assets and patch / 新建与修改的身份不能重叠")
    citations = {text(k, "evidence"): locate(k, v, know["sources"])
                 for k, v in check_object(notes.get("evidence", {}), "evidence").items()}
    existing = {a["id"]: a for a in sem["assets"]}
    by_name = defaultdict(list)
    for aid, row in existing.items():
        if physical(row) and row["status"] != "retired":
            by_name[row["name"]].append(aid)
    bindings = {}

    def resolve(value):
        if not value.startswith("@"):
            return value
        matches = by_name[value[1:]]
        if len(matches) != 1:
            raise PackageError("PHYSICAL_SELECTION", f"{value}: {len(matches)} physical matches. "
                               "Use an exact name or ID / 核对 state --summary，使用完整物理名称或实际 ID",
                               candidates=matches[:10])
        bindings[value] = matches[0]
        return matches[0]

    rows = []
    selected = [resolve(x) for x in strings(notes.get("physical", []), "physical")]
    for aid in dict.fromkeys(selected):
        row = existing.get(aid)
        if not row or not physical(row) or row["status"] not in {"draft", "confirmed"}:
            raise ValueError(f"physical: {aid} is not an active table, field or FK / 请先核对原结构及其状态")
        if confirm and row["status"] != "confirmed":
            rows.append(row)
    used = []
    defaults = {k: notes[k] for k in ("domain", "scope") if k in notes}
    allowed = {"kind", "name", "definition", "scope", "domain", "effective_from", "effective_to",
               "refs", "aliases", "properties", "from", "to", "predicate", "relation_type", "cite"}
    for aid, edit in {**additions, **patches}.items():
        patch = aid in patches
        path = ("patch." if patch else "assets.") + text(aid, "asset ID")
        check_object(edit, path, allowed | ({"replace_cite"} if patch else set()))
        if patch:
            old = existing.get(aid)
            if not old or physical(old) or old["status"] == "retired":
                raise ValueError(f"{path}: choose a current business ID / 请核对现有业务对象身份")
            if old["status"] != "draft" and not confirm:
                raise ValueError(f"{path}: would downgrade reviewed knowledge. Use --preview --confirm "
                                 "for a dry run / 已审核对象不能在此降为草稿，请先预览，获授权后再确认")
            if old["status"] == "needs_review" and not edit.get("replace_cite"):
                raise ValueError(f"{path}: review changed sources and supply replace_cite / 请复核并重选依据")
            row = deepcopy(old)
            if old["status"] == "needs_review":
                row.pop("review_reason", None)
        else:
            if aid in existing or aid in sem.get("redirects", {}):
                raise Conflict(f"{path}: identity already exists. Compare first, then patch / 身份已存在，请核对后用 patch")
            row = {"id": aid, **defaults}
        row.update({k: v for k, v in edit.items() if k not in {"properties", "cite", "replace_cite"}})
        if physical(row):
            raise ValueError(f"{path}: import physical structure first / 请先导入表结构，再用 physical 引用")
        row.setdefault("properties", {}).update(check_object(edit.get("properties", {}), path + ".properties"))
        if "refs" in edit:
            row["refs"] = [resolve(x) for x in strings(edit["refs"], path + ".refs")]
        if row.get("kind") in {"relation", "mapping"}:
            row.setdefault("relation_type", "maps_to" if row["kind"] == "mapping" else "business")
            if row["kind"] == "mapping" and row["relation_type"] != "maps_to":
                raise ValueError(f"{path}: use maps_to from business to data / 数据映射请使用 maps_to")
            row.setdefault("predicate", row.get("name", ""))
            for key in ("from", "to"):
                row[key] = resolve(text(row.get(key), path + "." + key))
        elif {"from", "to", "predicate", "relation_type"} & edit.keys():
            raise ValueError(f"{path}: only relation and mapping have endpoints / 请使用关系或映射")
        if "replace_cite" in edit:
            if "cite" in edit or not edit["replace_cite"]:
                raise ValueError(f"{path}: replace_cite requires a nonempty list and no cite / 请单独指定完整依据")
            row["evidence"] = []
        for key in strings(edit.get("replace_cite", edit.get("cite", [])), path + ".cite"):
            if key not in citations:
                raise ValueError(f"{path}: unknown evidence / 请在 evidence 中声明依据 {key}")
            used.append(key)
            ev = citations[key]
            if not any(all(item.get(k) == v for k, v in ev.items()) for item in row.setdefault("evidence", [])):
                row["evidence"].append(ev)
        rows.append(row)
    if not rows:
        raise ValueError("No assets to edit / 请添加业务对象或选中待确认的结构草稿")
    return rows, {"physical_ids": bindings, "citation_uses": len(used), "distinct_citations": len(set(used)),
                  "unused_citations": sorted(set(citations) - set(used)), "expanded_assets": len(rows)}


class Preview:
    """Run normal edit guards on an isolated in-memory document. No DB callback is needed for edit."""
    def __init__(self, document):
        self.document = document

    def knowledge_change(self, req, summary, mutate):
        result = mutate(self.document, None)
        sem, know = containers(self.document)
        inspection = inspect_model(sem["assets"], know["sources"], asset_ids=result["asset_ids"])
        from workbench.replay import applicable, context_boundaries
        contexts = {}
        for asset in sem["assets"]:
            if asset["kind"] == "metric" and asset["id"] in result["asset_ids"]:
                notes = context_boundaries(applicable(sem, asset["id"]))
                if any(notes.values()):
                    contexts[asset["id"]] = notes
        return {"revision": req["revision"], "asset_ids": result["asset_ids"], "inspection": inspection,
                **({"metric_context": contexts} if contexts else {}),
                **({"replay_checks": result["replay_checks"]} if result.get("replay_checks") else {}),
                "would_affect": result.get("change_impact", {}).get("impacted_questions", [])}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project", required=True)
    parser.add_argument("--file", required=True, help="UTF-8 JSON. See references/capture.md")
    parser.add_argument("--revision", type=int, help="Original project revision. Required for confirmation or patch")
    parser.add_argument("--preview", action="store_true", help="Check this batch without committing it")
    parser.add_argument("--confirm", action="store_true", help="Use only with authorization. With --preview, simulate confirmation")
    parser.add_argument("--operation-id", help="Reuse with the original --revision and input to recover a write")
    parser.add_argument("--expect-grain", help="Independently known counting grain of the single metric")
    args = parser.parse_args(argv)
    operation = None if args.preview else (args.operation_id or uuid.uuid4().hex)
    try:
        if not (Path(args.project) / "project.sqlite").is_file():
            raise ValueError("Project missing. Import your materials first / 请先导入材料或核对项目路径")
        notes = check_object(json.loads(Path(args.file).read_text(encoding="utf-8-sig"), object_pairs_hook=unique), "capture")
        if not args.preview and args.revision is None and (args.confirm or notes.get("patch") or args.operation_id):
            raise ValueError("Use --revision from the original read or --preview / 请使用原读取或预览时的项目修订号")
        store = Store(args.project)
        state = store.read(args.revision)
        sem, know = containers(state["document"])
        rows, summary = expand(notes, sem, know, args.confirm)
        req = {"revision": state["revision"], "operation_id": operation, "asset": rows, "confirm": args.confirm}
        if args.expect_grain is not None:
            req["expected_grain"] = args.expect_grain
        backend = Preview(state["document"]) if args.preview else store
        result = KnowledgeService(backend).edit(req)
        print(json.dumps({"ok": True, "mode": "preview" if args.preview else "saved", "operation_id": operation,
                          "revision": result["revision"], "capture": summary, "result": result}, ensure_ascii=False))
        return 0
    except (ValueError, OSError, TypeError) as error:
        print(json.dumps({"ok": False, "status": "conflict" if isinstance(error, Conflict) else "error",
                          "operation_id": operation, "error": str(error),
                          **({"details": error.as_dict()} if isinstance(error, PackageError) else {})}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
