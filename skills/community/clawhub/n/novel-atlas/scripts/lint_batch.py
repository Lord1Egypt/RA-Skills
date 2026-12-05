#!/usr/bin/env python3
"""lint_batch.py — 写完一批立刻校验，不等到 merge 才发现格式/引用/证据错误。

用法：
    python scripts/lint_batch.py --book output/某书 --batch batch-08
    python scripts/lint_batch.py --book output/某书 --all

`--batch` 给批次名（batch-08）或现成路径；`--all` 一次查 out/ 下所有批次。
章节目录与 chunk-meta.json 由书目录自动找到，不用再一个个传。
证据坐标与 quote 的规则和 validate.py 共用 novel_atlas.evidence。

失败会追加一条运行记录到 `<书>/out/failures.jsonl`（`--no-log` 关闭）：
每次失败一行，带批次名、内容 sha、同一份内容被拒的次数，以及每条错误的
稳定错误码。这份台账不是日志，是**样本**——错误分布决定下一步该加哪条规则，
而不是靠拍脑袋；`failures.py stats/export` 消费它。merge 的门禁不写台账，
只有显式跑 lint 才写，避免同一次失败被记两遍。

退出码：0 通过（可带 warning） / 1 有 error。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import (CONFIDENCE_RANK, add_book, add_json, batch_file,  # noqa: E402
                              book_of, chunk_meta, emit_json)
from novel_atlas.batches import load_batches  # noqa: E402
from novel_atlas.evidence import EvidenceChecker  # noqa: E402
from novel_atlas.names import is_generic_alias  # noqa: E402

ENTITY_TYPES = {"character", "org", "item", "creature"}
CONFIDENCE_LEVELS = set(CONFIDENCE_RANK)
ID_RE = re.compile(r"^[a-z0-9_]+$")
CH_RE = re.compile(r"ch(\d+)")
FAILURE_LOG = "failures.jsonl"


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _chapter_of(msg: str):
    """从错误文案里取章号，取不到就 None（只用于台账归类，不参与判定）。"""
    m = CH_RE.search(str(msg))
    return int(m.group(1)) if m else None


def check(batch, meta, chapters_dir, records=None, known_ids=None):
    """返回 (errors, warnings)；records 给定时顺带收集带错误码的明细。

    known_ids 是「目录里已有的实体 id」：关系端点允许引用前面批次建立的实体，
    与 batch_template 的「本批 entities 或目录里的 id」一致。单批校验时可以不传，
    此时只认本批 id。
    """
    errors, warnings = [], []

    def add(level, code, msg):
        (errors if level == "error" else warnings).append(msg)
        if records is not None:
            # 坐标写错时消息里的 ch420 是 agent 声称的章号，不是真章号，不记。
            chapter = None if code == "evidence_coord_format" else _chapter_of(msg)
            records.append({"code": code, "level": level,
                            "message": msg, "chapter": chapter})

    def err(code, msg):
        add("error", code, msg)

    def warn(code, msg):
        add("warning", code, msg)

    if not isinstance(batch, dict):
        err("batch_not_object", "批次不是 JSON 对象")
        return errors, warnings

    ids = set()
    for key in ("entities", "foreshadows", "places", "concepts", "volumes"):
        for item in batch.get(key) or []:
            if not isinstance(item, dict):
                err("item_not_object", f"{key} 有非对象条目")
                continue
            ident = item.get("id")
            if not ident or not ID_RE.fullmatch(str(ident)):
                err("id_format", f"{key} 的 id 不符合 ^[a-z0-9_]+$：{ident}")
            elif ident in ids:
                err("id_duplicate", f"id 重复：{ident}")
            else:
                ids.add(ident)
            if key == "entities":
                if item.get("type") not in ENTITY_TYPES:
                    err("entity_type_invalid", f"实体 {ident} 的 type 越界：{item.get('type')}")
                if len(item.get("desc") or "") > 100:
                    warn("entity_desc_too_long", f"实体 {ident} 简介超过 100 字")
                # 职务/称谓不是这个人的名字：两个不同角色都可能被叫「大长老」，
                # 共用它归并会把两个人并成一条，属性随之张冠李戴。抽取阶段就提醒。
                for alias in item.get("aliases") or []:
                    if is_generic_alias(alias):
                        warn("entity_alias_generic",
                             f"实体 {ident} 的别名「{alias}」是职务/泛称，不指向具体的人："
                             "merge 不会用它并簇，不同角色共用时会被并成一个人。"
                             "只保留原文里的专称")

    known = ids | {str(i) for i in (known_ids or ())}
    for r in batch.get("relations") or []:
        for side in ("s", "t"):
            if not r.get(side):
                err("relation_endpoint_missing", f"关系缺少 {side}")
            elif str(r[side]) not in known:
                msg = f"关系 {side}={r[side]} 不在本批实体中"
                if known_ids is not None:
                    msg += "（目录里也没有这个 id）"
                err("relation_endpoint_unknown", msg)
        if r.get("weight") is not None and not 0 <= r["weight"] <= 1:
            err("relation_weight_range",
                f"关系 {r.get('s')}→{r.get('t')} 的 weight 越界：{r['weight']}")
        # confidence 只用于分流人工复核，不进任何校验条件；但写错枚举等于没写。
        if r.get("confidence") is not None and r["confidence"] not in CONFIDENCE_LEVELS:
            err("relation_confidence_invalid",
                f"关系 {r.get('s')}→{r.get('t')} 的 confidence 越界：{r['confidence']}"
                "（只允许 high / medium / low）")

    expected = {int(c["ch"]): c for c in (meta.get("chapters") or [])
                if str(c.get("ch", "")).isdigit()}
    for ch in batch.get("chapters") or []:
        num = ch.get("ch")
        if not isinstance(num, int):
            err("chapter_ch_not_int", f"chapters[].ch 不是整数：{num}")
            continue
        if expected and num not in expected:
            err("chapter_out_of_meta", f"chapters[].ch={num} 不在 chunk-meta 的章段内")
        if chapters_dir and not (chapters_dir / f"ch-{num:04d}.txt").exists():
            err("chapter_file_missing", f"找不到章节文件 chapters/ch-{num:04d}.txt")
        ref = expected.get(num)
        if ref and isinstance(ch.get("words"), int):
            want = ref.get("words") or 0
            if want and abs(ch["words"] - want) / want > 0.05:
                err("chapter_words_mismatch",
                    f"ch{num} words={ch['words']} 与 chunk-meta {want} 差异 >5%")
        elif not isinstance(ch.get("words"), int):
            warn("chapter_words_missing", f"ch{num} 缺少 words，无法与 chunk-meta 核对")
        if len(ch.get("summary") or "") > 80:
            err("chapter_summary_too_long", f"ch{num} summary 超过 80 字")
        if len(ch.get("hook") or "") > 30:
            err("chapter_hook_too_long", f"ch{num} hook 超过 30 字")
        if ch.get("tension") is not None and not 0 <= ch["tension"] <= 1:
            err("chapter_tension_range", f"ch{num} tension 越界：{ch['tension']}")
        for ref_id in (ch.get("new_entities") or []) + (ch.get("new_foreshadows") or []):
            if str(ref_id) not in ids:
                err("chapter_ref_unknown", f"ch{num} 引用了本批不存在的 id：{ref_id}")
        for b in ch.get("battles") or []:
            for side in ("a", "b"):
                if b.get(side) and str(b[side]) not in ids:
                    err("chapter_battle_unknown",
                        f"ch{num} battles 引用了本批不存在的实体：{b[side]}")

    # level / branch 不是剧情，但也不是随便能补的：缺了会让地点志退化成平铺、
    # 地图分层掉到骨架（1.2.9 的 800 章重跑就这么丢过一次）。批次里就提醒。
    no_tax = [p for p in batch.get("places") or []
              if isinstance(p, dict) and (p.get("level") is None or not p.get("branch"))]
    if no_tax:
        names = "、".join(str(p.get("name") or p.get("id") or "?") for p in no_tax[:6])
        warn("place_taxonomy_missing",
             f"{len(no_tax)} 个地点缺 level / branch（{names}"
             + ("…" if len(no_tax) > 6 else "")
             + "）：地点志 L1–L4 与地图分层会退化，按 references/place-taxonomy.md 补")

    # 只查「缺字段」不够：L2+ 没有 parent 是结构错误，merge 不会修，
    # 到 validate.py 规则9 才报错就太晚了（批次阶段就该拦住）。
    for p in batch.get("places") or []:
        if (isinstance(p, dict) and isinstance(p.get("level"), int)
                and not isinstance(p.get("level"), bool)
                and p["level"] > 1 and not p.get("parent")):
            err("place_parent_missing",
                f"地点 {p.get('name') or p.get('id')} 是 L{p['level']} 但没有 parent"
                "（L1 才能为空），按 references/place-taxonomy.md 补")

    # 名称类型能收窄层级：坊市、山脉、城池按 taxonomy 是 L3，判成 L4 会把
    # 地点志和地图层往深里推一级。只查「判高」这一侧，避免把谷中宗门误判。
    L3_HINTS = ("坊市", "集市", "山脉", "山", "峰", "岭", "谷", "岛", "湖", "河")
    for p in batch.get("places") or []:
        if not isinstance(p, dict):
            continue
        lv, name = p.get("level"), str(p.get("name") or "")
        if isinstance(lv, int) and not isinstance(lv, bool) and lv > 3 \
                and any(w in name for w in L3_HINTS):
            warn("place_level_conflict",
                 f"地点 {name} 判为 L{lv}，但名称类型（山/谷/坊市等）按 "
                 "references/place-taxonomy.md 应为 L3；确认后改成 L3 或补原文依据")

    for f in batch.get("foreshadows") or []:
        if f.get("importance") is not None and not 0 <= f["importance"] <= 1:
            err("foreshadow_importance_range",
                f"伏笔 {f.get('id')} importance 越界：{f['importance']}")
        if f.get("confidence") is not None and f["confidence"] not in CONFIDENCE_LEVELS:
            err("foreshadow_confidence_invalid",
                f"伏笔 {f.get('id')} 的 confidence 越界：{f['confidence']}"
                "（只允许 high / medium / low）")

    # 证据规则与 validate.py 共用一份实现：坐标写法、段落越界、quote 形状/命中，
    # 写完批次当场发现，不用等 merge 后的 validate。
    class _LintReport:
        def err(self, _rule, msg, code=""):
            err(code or "evidence", msg)

        def warn(self, _rule, msg, code=""):
            warn(code or "evidence", msg)

    chapters_total = meta.get("chapters_found")
    if not isinstance(chapters_total, int):
        chapters_total = len(meta.get("chapters") or []) or None
    EvidenceChecker(_LintReport(), chapters_total=chapters_total,
                    chapters_dir=chapters_dir).check(batch)
    return errors, warnings


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def _tail_entries(log_path: Path):
    if not log_path.exists():
        return []
    out = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


class FailureLog:
    """out/failures.jsonl 的追加写入器。

    台账只在一次运行开始时读一次，之后在内存里累加——`--all` 时几十个批次都
    失败，逐条重读整个文件会变成 O(n²)（80 批次 × 多轮重试就上千行）。
    """

    def __init__(self, book: Path, enabled: bool = True):
        self.enabled = enabled
        self.path = Path(book) / "out" / FAILURE_LOG
        self.entries = _tail_entries(self.path) if enabled else []

    def append(self, name: str, path, records):
        """记一次失败；返回写入的记录，未启用时返回 None。"""
        if not self.enabled:
            return None
        self.path.parent.mkdir(parents=True, exist_ok=True)
        sha = _sha(path) if path and Path(path).exists() else ""
        runs = sum(1 for e in self.entries if e.get("batch") == name) + 1
        # 同一份内容被拒了几次：内容一改 sha 就变，attempt 归 1。
        # 这个数比 runs 有用——它区分「改了还没修对」和「没改就重跑」。
        attempt = sum(1 for e in self.entries
                      if e.get("batch") == name and e.get("sha") == sha) + 1
        entry = {
            "schema": 1,
            "ts": datetime.now().astimezone().isoformat(timespec="seconds"),
            "batch": name,
            "sha": sha,
            "runs": runs,
            "attempt": attempt,
            "errors": [r for r in records if r["level"] == "error"],
            "warnings": [r for r in records if r["level"] == "warning"],
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.entries.append(entry)
        return entry


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(description="抽取批次校验（单批或全部批次）")
    add_book(ap)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--batch", help="批次名（batch-08）或批次文件路径")
    group.add_argument("--all", action="store_true",
                       help="校验书目录 out/ 下所有 batch-*.json（逐批汇总）")
    ap.add_argument("--no-log", action="store_true",
                    help="不往 out/failures.jsonl 追加失败记录（调试用）")
    add_json(ap)
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()

    book = book_of(args.book)
    cm = chunk_meta(book)
    meta = load_json(cm) if cm else {}
    chapters_dir = book / "chapters" if (book / "chapters").is_dir() else None

    if args.all:
        pairs = load_batches(book / "out")
        # 关系端点可以引用前面批次建立的实体：先收集全部 id，再逐批校验。
        known = set()
        for _, b in pairs:
            for key in ("entities", "places", "concepts", "foreshadows", "volumes"):
                for item in b.get(key) or []:
                    if isinstance(item, dict) and item.get("id"):
                        known.add(str(item["id"]))
        log = FailureLog(book, enabled=not args.no_log)
        all_errors, all_warnings, rows = [], [], []
        for name, batch in pairs:
            records = []
            errs, warns = check(batch, meta, chapters_dir, records, known_ids=known)
            if errs:
                # 台账里用不带扩展名的批次名，和 --batch batch-02 口径一致
                batch_id = name[:-5] if name.endswith(".json") else name
                log.append(batch_id, book / "out" / name, records)
            all_errors.extend(f"{name}: {e}" for e in errs)
            all_warnings.extend(f"{name}: {w}" for w in warns)
            rows.append({"batch": name, "errors": len(errs), "warnings": len(warns)})
        code = 1 if all_errors else 0

        if args.json:
            emit_json("lint_batch", book, code, mode="all", batches=rows,
                      summary={"batches": len(rows), "errors": len(all_errors),
                               "warnings": len(all_warnings)},
                      errors=all_errors, warnings=all_warnings)
            return code

        for row in rows:
            print(f"  {row['batch']}: 错误 {row['errors']} · 警告 {row['warnings']}")
        for msg in all_warnings:
            print(f"  ! [warning] {msg}")
        for msg in all_errors:
            print(f"  ✗ [error] {msg}")
        print(f"全部批次 {len(rows)}：错误 {len(all_errors)} · 警告 {len(all_warnings)}")
        return code

    path = batch_file(book, args.batch)
    batch = load_json(path)
    records = []
    errors, warnings = check(batch, meta, chapters_dir, records)
    code = 1 if errors else 0

    if args.json:
        emit_json("lint_batch", book, code, mode="batch", batch=path.name,
                  summary={"errors": len(errors), "warnings": len(warnings)},
                  errors=list(errors), warnings=list(warnings))
    else:
        for msg in warnings:
            print(f"  ! [warning] {msg}")
        for msg in errors:
            print(f"  ✗ [error] {msg}")
        print(f"批次 {path.name}：错误 {len(errors)} · 警告 {len(warnings)}")

    if errors:
        entry = FailureLog(book, enabled=not args.no_log).append(path.stem, path, records)
        if entry and not args.json:
            print(f"  已记入 out/{FAILURE_LOG}（第 {entry['attempt']} 次拒绝同一份内容）")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
