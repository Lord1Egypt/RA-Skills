"""合并管线：把批次组装成 schema v2.0 的 data.json。

这里只负责编排；实体、关系、章节、伏笔、地点、设定、境界各自的规则
放在同目录下的独立模块，CLI 由 `scripts/merge.py` 负责。
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from ..batches import load_batches
from ..sources import count_chars, find_source_file, parse_source_name
from .chapters import build_volumes, merge_chapters
from .cleanup import drop_dangling_relations, drop_unknown_chapter_refs, repair_entity_parents
from .concepts import merge_concepts, prune_concept_duplicates
from .entities import merge_entities, normalize_groups
from .foreshadows import apply_status, attach_mentions, merge_foreshadows
from .places import merge_places
from .realms import apply_power_history, load_realms
from .relations import merge_relations
from .spatial import load_spatial


def _ch_range(batch):
    chs = [c.get("ch") for c in (batch.get("chapters") or [])
           if isinstance(c.get("ch"), int)]
    return [min(chs), max(chs)] if chs else None


def _write_progress(root, batch_dir, batches, cm):
    """记录每批状态，供 agent 判断续跑点，不再靠 ls out/。"""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    done = {name: _ch_range(b) for name, b in batches}
    rows = []
    for f in sorted(batch_dir.glob("batch-*.json")):
        status = "failed" if f.name.endswith(".failed.json") else (
            "done" if f.name in done else "pending")
        rng = done.get(f.name)
        if rng is None and status == "pending":
            try:
                rng = _ch_range(json.loads(f.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                rng = None
        rows.append({"batch": f.stem, "ch_range": rng, "status": status,
                     "at": now if status == "done" else None})
    # chunk-meta 里有全部章号时，把尚未写出的批次也列为 pending。
    all_ch = [c.get("ch") for c in (cm.get("chapters") or [])
              if isinstance(c.get("ch"), int)]
    covered = set()
    for row in rows:
        if row["ch_range"]:
            covered.update(range(row["ch_range"][0], row["ch_range"][1] + 1))
    for start in range(0, len(all_ch), 10):
        chunk = all_ch[start:start + 10]
        if any(ch in covered for ch in chunk):
            continue
        idx = start // 10 + 1
        rows.append({"batch": f"batch-{idx:02d}",
                     "ch_range": [chunk[0], chunk[-1]], "status": "pending", "at": None})
    rows.sort(key=lambda r: r["batch"])
    (root / "progress.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


def merge_book(root, *, out="", batches="", title="", author="", genre="未标注",
               platform="", status="完结", elapsed=0, allow_lint_errors=False):
    """读取批次并写出 data.json / merge-log.json，返回 (data, log, out, stats)。"""
    root = Path(root)
    if batches:
        bd = Path(batches)
        batch_dir = bd if bd.is_absolute() else root / bd
    else:
        batch_dir = root / "out"
    batches = load_batches(batch_dir)
    print(f"读入 {len(batches)} 个批次（{batch_dir}）")

    cm_path = root / "chunk-meta.json"
    cm = json.loads(cm_path.read_text(encoding="utf-8")) if cm_path.exists() else {}

    # 合并前复查每批：lint_batch 的 error 直接拒绝合并（--allow-lint-errors 才放行）。
    # 只报 error，warning 不拦。
    try:
        from lint_batch import check as _lint_check
    except ImportError:                      # 包内路径异常时退回不做门禁
        _lint_check = None
    if _lint_check:
        chapters_dir = root / "chapters"
        # 关系端点允许引用前面批次建立的实体（batch_template 的口径）：先收全集。
        known_ids = set()
        for _, batch in batches:
            for key in ("entities", "places", "concepts", "foreshadows", "volumes"):
                for item in batch.get(key) or []:
                    if isinstance(item, dict) and item.get("id"):
                        known_ids.add(str(item["id"]))
        problems = []
        for name, batch in batches:
            errs, _ = _lint_check(
                batch, cm, chapters_dir if chapters_dir.is_dir() else None,
                None, known_ids=known_ids)
            if errs:
                problems.append((name, errs))
        if problems:
            if allow_lint_errors:
                print(f"批次复查：{len(problems)} 个批次有 lint error，"
                      "按 --allow-lint-errors 继续合并")
            else:
                print(f"合并前复查：{len(problems)} 个批次有 lint error，已拒绝合并")
                for name, errs in problems:
                    print(f"  {name}")
                    for e in errs[:5]:
                        print(f"    - {e}")
                print("  修好批次后重跑；确需强行合并加 --allow-lint-errors")
                raise SystemExit(1)
    ov_path = root / "merge_overrides.json"
    overrides = json.loads(ov_path.read_text(encoding="utf-8")) if ov_path.exists() else {}
    if overrides:
        print(f"读入归并覆盖 {ov_path.name}")

    ents, id_map, merge_log = merge_entities(batches, overrides)
    ents = normalize_groups(ents)
    rels = merge_relations(batches, id_map)
    chaps = merge_chapters(batches, cm, id_map)
    fores = merge_foreshadows(batches, taken_ids={e["id"] for e in ents})
    places = merge_places(
        batches,
        taken_ids={e["id"] for e in ents} | {f["id"] for f in fores},
        entity_names={e["id"]: e["name"] for e in ents},
    )

    # 人工证据化空间数据：补充地点（id 已存在则跳过，不覆盖批次抽取结果），
    # 空间关系原样挂到顶层；无 spatial.json 时关系为空 list，字段保持存在。
    extra_places, spatial_relations, map_layout = load_spatial(root)
    place_ids = {p["id"] for p in places}
    spatial_places_added = 0
    for p in extra_places:
        pid = p.get("id")
        if not pid:
            print(f"  空间地点缺少 id，已跳过：{str(p)[:60]}")
            continue
        if pid in place_ids:
            print(f"  空间地点冲突跳过：{pid} 已存在，不覆盖已有地点")
            continue
        places.append(dict(p))
        place_ids.add(pid)
        spatial_places_added += 1

    concepts = merge_concepts(
        batches,
        taken_ids={e["id"] for e in ents} | {f["id"] for f in fores}
        | {p["id"] for p in places},
    )
    ents, pruned = prune_concept_duplicates(ents, rels, concepts)
    if pruned:
        print(f"  清理与设定重复的器物 {pruned} 个")
    merge_log["summary"]["entity_merge_output"] = merge_log["summary"]["output_entities"]
    merge_log["summary"]["pruned_item_concepts"] = pruned
    merge_log["summary"]["output_entities"] = len(ents)
    realms, realm_ph = load_realms(root, batches)
    apply_power_history(ents, id_map, realms, realm_ph)

    alive = {e["id"] for e in ents}
    rels = drop_dangling_relations(rels, alive)
    drop_unknown_chapter_refs(chaps, alive, {f["id"] for f in fores})
    repair_entity_parents(ents, alive)

    source_title, source_author = parse_source_name(cm.get("source", ""))
    title = title or source_title
    author = author or source_author or "未知"
    source_file = cm.get("source", "")
    src_path = find_source_file(root, source_file)
    book_chars = count_chars(src_path) if src_path else None

    total_chapters = cm.get("chapters_found") or len(chaps)
    data = {
        "meta": {
            "schema_version": "2.0",
            "title": title,
            "author": author,
            "genre": genre,
            "platform": platform,
            "status": status,
            "source_file": source_file,
            # chars = 已分析部分；chars_full = 源文件全文（找不到源文件时与 chars 相同）
            "chars": cm.get("total_chars", 0),
            "chars_full": book_chars if book_chars else cm.get("total_chars", 0),
            "chapters": total_chapters,
            "analyzed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "model": "manual",
            "cost_cny": 0,
            "elapsed_sec": elapsed,
            "coverage": {"chapters_done": len(chaps),
                         "chapters_skipped": max(total_chapters - len(chaps), 0)},
            "note": (f"分批抽取后合并；{len(ents)} 个实体经名称/别名归并"
                     + "；原生抽取"
                     + ("；chars 为已分析部分，chars_full 为全书" if book_chars
                        else "；未找到源文件，chars/chars_full 均为已切分章节字数")),
        },
        "volumes": build_volumes(cm, chaps),
        "realms": realms,
        "entities": ents,
        "relations": rels,
        "chapters": chaps,
        "foreshadows": fores,
        "knowledge": [],
        "places": places,
        "concepts": concepts,
        "spatial_relations": spatial_relations,
    }
    # map_layout 缺省时不写该键，视图回退拓扑；提供时原样挂到顶层。
    if map_layout is not None:
        data["map_layout"] = map_layout

    n_m = attach_mentions(root, fores)
    if n_m:
        print(f"  提及轨迹 {n_m} 条（来自 mentions.json）")

    thr, changed = apply_status(data)

    out_path = Path(out) if out else root / "data.json"
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    merge_log["summary"]["chapters_done"] = len(chaps)
    merge_log["summary"]["relations_out"] = len(rels)
    merge_log["summary"]["foreshadows_out"] = len(fores)
    (out_path.parent / "merge-log.json").write_text(
        json.dumps(merge_log, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_progress(root, batch_dir, batches, cm)

    stats = {
        "entities_in": sum(len(b.get("entities", [])) for _, b in batches),
        "relations_in": sum(len(b.get("relations", [])) for _, b in batches),
        "foreshadows_in": sum(len(b.get("foreshadows", [])) for _, b in batches),
        "entities_out": len(ents),
        "relations_out": len(rels),
        "chapters_out": len(chaps),
        "chapters_total": total_chapters,
        "foreshadows_out": len(fores),
        "threshold": thr,
        "realms": len(realms),
        "places": len(places),
        "concepts": len(concepts),
        "spatial": len(spatial_relations),
        "spatial_places": spatial_places_added,
        "spatial_nodes": len(map_layout.get("nodes", [])) if map_layout else 0,
        "spatial_regions": len(map_layout.get("regions", [])) if map_layout else 0,
        "chars": data["meta"]["chars"],
        "status_changed": changed,
    }
    return data, merge_log, out_path, stats
