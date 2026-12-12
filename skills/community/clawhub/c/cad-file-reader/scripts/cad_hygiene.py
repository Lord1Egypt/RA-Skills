#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_hygiene.py — 图纸卫生体检：脏数据识别、残留区块审计、编号唯一化，可选输出干净副本。

为什么是通用层而不是专业包
--------------------------
脏数据（乱码占位文字、套图遗留的外项目图签、零长度实体、脏块名）与专业无关，
任何专业的图纸都会遇到；且它必须是识图的第一步，跑在 cad_scan 之前。
所以本入口与 cad_scan / cad_compare / cad_validate 同级放在核心层，
规则单独落在 rules/hygiene.json，专业包只负责引用结论。

红线
----
- 绝不修改原 DWG / DXF；只写 `*_clean.dxf` 副本。
- 只凭「名字脏」不删任何对象；脏块名只告警。
- `--apply` 必须先有明确的保留依据（--keep 或 --project），否则拒绝执行。
- 输出候选与证据，不替代人工确认，也不出量。

用法
----
  cad_hygiene.sh 图.dxf                          # 只体检，出报告
  cad_hygiene.sh 图.dxf --list                   # 只列空间簇
  cad_hygiene.sh 图.dwg --project 慧儒,储能       # 按本项目关键词判 keep/extern
  cad_hygiene.sh 图.dxf --keep 4 --apply         # 手动指定保留簇并写出干净副本
  cad_hygiene.sh 图.dxf --ids                    # 编号唯一化计数
"""
from __future__ import annotations


import argparse
import collections
import csv
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from cad_common import common_pattern, swallow

SKILL_DIR = Path(__file__).resolve().parent.parent
VENDOR = SKILL_DIR / "vendor"
if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))

try:
    import ezdxf
except Exception as exc:  # pragma: no cover - 依赖缺失时给出可执行提示
    sys.stderr.write(
        f"[cad_hygiene] 缺少 ezdxf：{exc}\n"
        f"  → 运行 scripts/ensure_runtime.sh 或 scripts/install_vendor.sh\n"
    )
    raise SystemExit(3)

RULES_PATH = SKILL_DIR / "rules" / "hygiene.json"

DEFAULT_RULES = {
    "cluster": {"cell": 50000, "min_entities_review": 10},
    "garbage_text": {"tokens": [], "heuristic": {"min_len": 10, "max_vowel_ratio": 0.12},
                     "identifier_pattern": "^[A-Z0-9][A-Z0-9\\-_/.()#]{3,}$"},
    "degenerate": {"min_line_length": 0.001, "min_arc_radius": 0.001},
    "sheet_signature": {"keywords": ["设计", "图名", "图号", "比例", "日期"],
                        "block_name_patterns": ["TITLE", "BORDER", "图框", "图签"]},
    "project_denoter": {"suffixes": ["变电站", "高速公路", "光伏电站", "风电场", "储能电站"]},
    "institution": {"pattern": ""},
    "numbering": {"patterns": [], "min_group_size": 2},
    "dirty_block": {"min_geometry_entities": 3, "suspect_name_patterns": [],
                    "ignore_name_patterns": ["^\\{", "^\\*"]},
}


def load_rules() -> dict:
    """读取 rules/hygiene.json；缺失或损坏时退回内置最小规则，保证入口不中断。"""
    rules = json.loads(json.dumps(DEFAULT_RULES))  # 深拷贝
    if RULES_PATH.is_file():
        try:
            disk = json.loads(RULES_PATH.read_text(encoding="utf-8"))
            for key, val in disk.items():
                if isinstance(val, dict) and isinstance(rules.get(key), dict):
                    rules[key].update(val)
                else:
                    rules[key] = val
        except Exception as exc:
            sys.stderr.write(f"[cad_hygiene] 规则文件解析失败，使用内置规则：{exc}\n")
    return rules


# ---------------------------------------------------------------- 实体读取

def rep_point(entity) -> tuple[float, float] | None:
    """取实体代表点，只用于空间分簇，不参与测量。"""
    kind = entity.dxftype()
    d = entity.dxf
    try:
        if kind == "LINE":
            return d.start.x, d.start.y
        if kind in ("ARC", "CIRCLE", "ELLIPSE"):
            return d.center.x, d.center.y
        if kind == "LWPOLYLINE":
            pts = list(entity.get_points("xy"))
            return (pts[0][0], pts[0][1]) if pts else None
        if kind in ("TEXT", "MTEXT", "INSERT", "ATTRIB"):
            return d.insert.x, d.insert.y
        if kind == "POINT":
            return d.location.x, d.location.y
        if kind == "SPLINE":
            cp = entity.control_points
            return (cp[0][0], cp[0][1]) if len(cp) else None
        if kind == "HATCH":
            p = entity.dxf.elevation if entity.dxf.hasattr("elevation") else None
            if p is not None:
                return 0.0, float(p)
    except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
        swallow("rep_point", exc)
    return None


def entity_text(entity) -> str:
    """只取实体自身的文字；块内文字未展开（需要时用 cad_scan --with-block-expand）。"""
    kind = entity.dxftype()
    try:
        if kind == "TEXT":
            return (entity.dxf.text or "").strip()
        if kind == "MTEXT":
            return (entity.plain_text() or "").strip()
        if kind == "ATTRIB":
            return (entity.dxf.text or "").strip()
    except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
        swallow("entity_text", exc)
    return ""


def line_length(entity) -> float:
    try:
        return math.hypot(entity.dxf.end.x - entity.dxf.start.x,
                          entity.dxf.end.y - entity.dxf.start.y)
    except Exception:
        return float("inf")


# ---------------------------------------------------------------- 空间分簇

def build_clusters(entities, cell: int):
    """按网格并集查集把图纸切成互不相连的空间块，用于识别套图残留。"""
    parent: dict = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    cell_entities: dict = collections.defaultdict(list)
    for idx, entity in enumerate(entities):
        point = rep_point(entity)
        if point is None or point[0] is None:
            continue
        cell_entities[(int(point[0] // cell), int(point[1] // cell))].append(idx)

    for cx, cy in list(cell_entities):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (cx + dx, cy + dy) in cell_entities:
                    union((cx, cy), (cx + dx, cy + dy))

    grouped: dict = collections.defaultdict(list)
    for cell_key in cell_entities:
        grouped[find(cell_key)].append(cell_key)

    clusters, entity_to_cluster = [], {}
    for cells in grouped.values():
        idxs: set[int] = set()
        for cell_key in cells:
            idxs.update(cell_entities[cell_key])
        xs, ys, texts = [], [], collections.Counter()
        for i in idxs:
            point = rep_point(entities[i])
            if point and point[0] is not None:
                xs.append(point[0])
                ys.append(point[1])
            t = entity_text(entities[i])
            if t:
                texts[t] += 1
        clusters.append({
            "idxs": idxs,
            "bbox": [min(xs), min(ys), max(xs), max(ys)],
            "texts": texts,
            "count": len(idxs),
        })

    clusters.sort(key=lambda c: -c["count"])
    for order, cluster in enumerate(clusters, 1):
        cluster["no"] = order
        for i in cluster["idxs"]:
            entity_to_cluster[i] = order
    return clusters, entity_to_cluster


# ---------------------------------------------------------------- 各项检查

def classify_text(text: str, rules: dict) -> tuple[str | None, str]:
    """脏文字分两档，避免删掉图签栏的合法英文。

    confirmed —— 命中脏词表，可直接剔除；
    suspect   —— 仅启发式命中（纯字母、无空格、低元音占比），只报告；
    None      —— 不判脏，其中工程编号/型号形态（ZG2025-AHHRTB-T、PCS-01）一律放行。
    """
    t = text.strip()
    if not t:
        return None, ""
    low = t.lower()
    for token in rules["garbage_text"].get("tokens", []):
        if token and token in low:
            return "confirmed", f"命中脏词表 token={token}"

    id_pattern = rules["garbage_text"].get("identifier_pattern")
    if id_pattern:
        try:
            if re.match(id_pattern, t):
                return None, ""
        except re.error:
            pass

    heur = rules["garbage_text"].get("heuristic", {})
    min_len = int(heur.get("min_len", 10))
    max_vowel = float(heur.get("max_vowel_ratio", 0.12))
    if re.fullmatch(rf"[A-Za-z]{{{min_len},}}", t):
        vowels = sum(1 for c in t if c in "aeiouAEIOU")
        ratio = vowels / len(t)
        if ratio < max_vowel:
            return "suspect", f"{len(t)} 位纯字母且元音占比 {ratio:.0%}，疑键盘乱打"
    return None, ""


# 兼容旧名，供外部脚本直接引用
def is_garbage_text(text: str, rules: dict) -> tuple[bool, str]:
    level, why = classify_text(text, rules)
    return level == "confirmed", why


def classify_block_name(name: str, rules: dict) -> tuple[str | None, str]:
    """块名独立判据：文字规则会放行工程编号形态，对块名太宽，这里补纯数字与小写缩写形态。"""
    cfg = rules.get("dirty_block", {})
    for pattern in cfg.get("ignore_name_patterns", []):
        try:
            if re.match(pattern, name):
                return None, ""
        except re.error:
            continue
    level, why = classify_text(name, rules)
    if level:
        return level, why
    for pattern in cfg.get("suspect_name_patterns", []):
        try:
            if re.match(pattern, name):
                return "suspect", f"块名形态可疑（匹配 {pattern}）"
        except re.error:
            continue
    return None, ""


def find_institutions(texts, rules: dict) -> list[str]:
    cfg = rules.get("institution", {})
    pattern = cfg.get("pattern")
    if not pattern:
        return []
    try:
        regex = re.compile(pattern)
    except re.error:
        return []
    rejects = cfg.get("reject_contains", [])
    found: list[str] = []
    for t in texts:
        for match in regex.findall(t):
            # 说明句常被正则误抓（如『应及时通知设计院』），按拒绝词过滤
            if any(word and word in match for word in rejects):
                continue
            if match not in found:
                found.append(match)
    return found


def find_drawing_titles(texts, rules: dict) -> tuple[list[str], list[str]]:
    """找出『图名 + 比例』，用于识别自成一张、不重复写项目名的详图。"""
    cfg = rules.get("drawing_title", {})
    suffixes = cfg.get("title_suffixes", [])
    scale_re = cfg.get("scale_pattern") or common_pattern("scale_pattern_strict")
    titles, scales = [], []
    for t in texts:
        clean = t.strip()
        if any(s and s in clean for s in suffixes) and len(clean) <= 24:
            if clean not in titles:
                titles.append(clean)
        if scale_re:
            try:
                if re.match(scale_re, clean) and clean not in scales:
                    scales.append(clean)
            except re.error:
                pass
    return titles[:8], scales[:5]


def find_project_denoters(texts, rules: dict) -> list[str]:
    suffixes = rules.get("project_denoter", {}).get("suffixes", [])
    found: list[str] = []
    for t in texts:
        for suffix in suffixes:
            if suffix and suffix in t and t not in found:
                found.append(t if len(t) <= 40 else t[:40])
    return found[:12]


def count_numbering(texts, rules: dict) -> dict:
    """编号唯一化：同前缀按序号归并，输出台数与原文出现次数两套口径。"""
    patterns = rules.get("numbering", {}).get("patterns", [])
    min_group = int(rules.get("numbering", {}).get("min_group_size", 2))
    groups: dict[str, dict] = {}
    for raw, occurrences in texts.items():
        t = raw.strip()
        for pattern in patterns:
            try:
                match = re.match(pattern, t, re.IGNORECASE)
            except re.error:
                continue
            if not match:
                continue
            prefix, number = match.group(1), int(match.group(2))
            slot = groups.setdefault(prefix, {"numbers": set(), "occurrences": 0, "samples": []})
            slot["numbers"].add(number)
            slot["occurrences"] += occurrences
            if raw.strip() not in slot["samples"] and len(slot["samples"]) < 4:
                slot["samples"].append(raw.strip())
            break
    result = {}
    for prefix, slot in groups.items():
        if len(slot["numbers"]) < min_group:
            continue
        numbers = sorted(slot["numbers"])
        result[prefix] = {
            "count": len(numbers),
            "range": f"{numbers[0]}~{numbers[-1]}",
            "missing": [n for n in range(numbers[0], numbers[-1] + 1) if n not in slot["numbers"]],
            "occurrences": slot["occurrences"],
            "samples": slot["samples"],
        }
    return result


# ---------------------------------------------------------------- 输入准备

def to_dxf(src: Path, workdir: Path) -> Path:
    """DWG 先转 DXF 副本；DXF 直接用。原始文件不落任何写操作。"""
    if src.suffix.lower() in (".dxf",):
        return src
    if src.suffix.lower() != ".dwg":
        raise SystemExit(f"[cad_hygiene] 只接受 .dwg / .dxf，收到：{src.suffix}")
    out = workdir / (src.stem + "_hygiene_src.dxf")
    converter = SKILL_DIR / "scripts" / "convert_dwg.sh"
    proc = subprocess.run(["bash", str(converter), str(src), "--out", str(out), "--overwrite"],
                          capture_output=True, text=True)
    if proc.returncode != 0 or not out.is_file():
        raise SystemExit(f"[cad_hygiene] DWG 转 DXF 失败：\n{proc.stdout}\n{proc.stderr}")
    return out


# ---------------------------------------------------------------- 主流程

def main() -> int:
    ap = argparse.ArgumentParser(description="图纸卫生体检与脏数据剔除（通用层）")
    ap.add_argument("src", help=".dwg 或 .dxf 路径（DWG 会先转 DXF 副本）")
    ap.add_argument("--project", help="本项目关键词，逗号分隔，如『慧儒,储能』；用于判 keep/extern")
    ap.add_argument("--institution", help="本工程设计单位名关键词，用于识别外项目图签")
    ap.add_argument("--keep", help="手动指定保留的簇号，逗号分隔，如 4 或 4,8")
    ap.add_argument("--apply", action="store_true", help="写出干净副本（不传则只体检）")
    ap.add_argument("--out", help="干净副本输出路径，默认 <原名>_clean.dxf")
    ap.add_argument("--ledger", help="剔除台账 CSV 路径")
    ap.add_argument("--report", help="体检报告路径（.md 或 .json，按扩展名）")
    ap.add_argument("--list", action="store_true", help="只列空间簇")
    ap.add_argument("--ids", action="store_true", help="输出编号唯一化计数")
    ap.add_argument("--drop-garbage", action="store_true", help="剔除确定级乱码文字（词表命中）")
    ap.add_argument("--drop-garbage-aggressive", action="store_true",
                    help="连可疑级乱码一起剔除（启发式命中，风险自担）")
    ap.add_argument("--drop-degenerate", action="store_true", help="剔除零长度线/零半径圆弧")
    ap.add_argument("--cell", type=int, help="覆盖分簇网格边长")
    args = ap.parse_args()

    rules = load_rules()
    if args.cell:
        rules["cluster"]["cell"] = args.cell

    src = Path(args.src).expanduser().resolve()
    if not src.is_file():
        raise SystemExit(f"[cad_hygiene] 找不到文件：{src}")

    with tempfile.TemporaryDirectory(prefix="cad_hygiene_") as tmp:
        dxf_path = to_dxf(src, Path(tmp))
        doc = ezdxf.readfile(str(dxf_path))
        msp = doc.modelspace()
        entities = list(msp)

        cell = int(rules["cluster"].get("cell", 50000))
        clusters, entity_to_cluster = build_clusters(entities, cell)

        project_keywords = [k.strip() for k in (args.project or "").replace("，", ",").split(",") if k.strip()]
        institution_kw = (args.institution or "").strip()

        # ---- 逐簇取证
        for cluster in clusters:
            texts = cluster["texts"]
            joined = "\n".join(texts.keys())
            cluster["institutions"] = find_institutions(texts.keys(), rules)
            cluster["denoters"] = find_project_denoters(texts.keys(), rules)
            cluster["titles"], cluster["scales"] = find_drawing_titles(texts.keys(), rules)
            cluster["self_contained"] = bool(cluster["titles"] and cluster["scales"])
            signature_hits = [k for k in rules["sheet_signature"].get("keywords", []) if k in joined]
            cluster["signature_hits"] = signature_hits
            cluster["has_sheet_frame"] = len(signature_hits) >= 2
            cluster["project_hit"] = [k for k in project_keywords if k in joined]
            cluster["foreign_institution"] = [
                inst for inst in cluster["institutions"]
                if institution_kw and institution_kw not in inst
            ]

        # ---- 判定
        manual_keep = set()
        if args.keep:
            manual_keep = {int(x) for x in args.keep.replace("，", ",").split(",") if x.strip()}

        for cluster in clusters:
            no = cluster["no"]
            if cluster["count"] < int(rules["cluster"].get("min_entities_review", 10)):
                cluster["verdict"] = "noise"
                cluster["reason"] = f"实体仅 {cluster['count']} 个，低于复核阈值"
                continue
            if no in manual_keep:
                cluster["verdict"] = "keep"
                cluster["reason"] = "手动 --keep 指定"
                continue
            if manual_keep:
                # 给了 --keep 就是明确划定范围：keep 之外整簇剔除（与 cad_compare 的手选语义一致）
                cluster["verdict"] = "extern"
                cluster["reason"] = f"手动 --keep 只保留 {sorted(manual_keep)}，本簇不在其中"
                continue
            if project_keywords:
                hit = bool(cluster["project_hit"])
                mixed = hit and (cluster["foreign_institution"] or
                                 (len(cluster["institutions"]) > 1 and institution_kw))
                if mixed:
                    cluster["verdict"] = "mixed"
                    cluster["reason"] = (f"命中本项目词 {cluster['project_hit']}，"
                                         f"但同时含其他机构 {cluster['foreign_institution']}")
                elif hit:
                    cluster["verdict"] = "keep"
                    cluster["reason"] = f"命中本项目关键词 {cluster['project_hit']}"
                else:
                    evidence = []
                    if cluster["foreign_institution"]:
                        evidence.append(f"外机构 {cluster['foreign_institution'][:2]}")
                    if cluster["denoters"]:
                        evidence.append(f"项目名候选 {cluster['denoters'][:2]}")
                    # 自成一张的详图（图名+比例）不重复写项目名，不能据此判外项目
                    if cluster["self_contained"] and not cluster["foreign_institution"]:
                        cluster["verdict"] = "review"
                        cluster["reason"] = (
                            f"自成图纸（{'、'.join(cluster['titles'][:2])} / "
                            f"{cluster['scales'][0]}），缺项目关键词，保留待确认")
                    else:
                        cluster["verdict"] = "extern"
                        cluster["reason"] = "未命中本项目关键词" + (
                            f"；{'; '.join(evidence)}" if evidence else "")
            else:
                # 不给 --project 就不猜：实测过「实体最多的簇反而是外项目变电站」，
                # 按最大簇默认保留会直接删错本工程图纸。
                cluster["verdict"] = "review"
                cluster["reason"] = "未给 --project，无法判定归属（最大簇不一定是本项目）"

        # ---- 乱码文字 / 退化实体
        garbage_hits = []
        for idx, entity in enumerate(entities):
            text = entity_text(entity)
            if not text:
                continue
            level, why = classify_text(text, rules)
            if level:
                garbage_hits.append({"idx": idx, "text": text, "level": level,
                                     "why": why, "cluster": entity_to_cluster.get(idx)})

        degenerate_hits = []
        min_line = float(rules["degenerate"].get("min_line_length", 0.001))
        min_arc = float(rules["degenerate"].get("min_arc_radius", 0.001))
        for idx, entity in enumerate(entities):
            kind = entity.dxftype()
            if kind == "LINE" and line_length(entity) < min_line:
                degenerate_hits.append({"idx": idx, "kind": kind,
                                        "cluster": entity_to_cluster.get(idx)})
            elif kind in ("CIRCLE", "ARC"):
                try:
                    if float(entity.dxf.radius) < min_arc:
                        degenerate_hits.append({"idx": idx, "kind": kind,
                                                "cluster": entity_to_cluster.get(idx)})
                except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
                    swallow("main", exc)

        # ---- 脏块名（只告警）
        dirty_blocks = []
        for block in doc.blocks:
            name = block.name
            level, why = classify_block_name(name, rules)
            if not level:
                continue
            geom = sum(1 for e in block if e.dxftype() not in ("TEXT", "MTEXT", "ATTDEF"))
            dirty_blocks.append({
                "name": name,
                "level": level,
                "entities": len(block),
                "geometry": geom,
                "why": why,
                "action": "保留（块内有几何，可能是真符号被改名）"
                if geom >= int(rules["dirty_block"].get("min_geometry_entities", 3))
                else "可考虑剔除（块内几乎无几何）",
            })

        # ---- 编号唯一化
        numbering = {}
        if args.ids:
            all_texts = collections.Counter()
            for entity in entities:
                text = entity_text(entity)
                if text:
                    all_texts[text] += 1
            numbering = count_numbering(all_texts, rules)

        # ---- 只列簇
        if args.list:
            print(f"{src.name}: {len(entities)} 实体 / {len(clusters)} 个簇")
            for cluster in clusters:
                x0, y0, x1, y1 = cluster["bbox"]
                sample = " / ".join(list(cluster["texts"])[:4]) or "（无文字）"
                print(f"  簇{cluster['no']:>2} 实体{cluster['count']:>6} "
                      f"X{x0:.0f}~{x1:.0f} Y{y0:.0f}~{y1:.0f} [{cluster['verdict']}] {sample}")
            return 0

        # ---- 报告
        lines = [
            f"# 图纸卫生体检 · {src.name}",
            "",
            f"- 文件：`{src}`",
            f"- 实体：{len(entities)}；空间簇：{len(clusters)}（网格 {cell}）",
            f"- 本项目关键词：{'、'.join(project_keywords) if project_keywords else '未提供'}",
            f"- 本工程设计单位：{institution_kw or '未提供'}",
            "",
            "## 一、空间簇与归属判定",
            "",
            "| 簇 | 实体 | 范围 X | 范围 Y | 图签栏 | 判定 | 依据 |",
            "|---|---|---|---|---|---|---|",
        ]
        for cluster in clusters:
            x0, y0, x1, y1 = cluster["bbox"]
            lines.append(
                f"| {cluster['no']} | {cluster['count']} | {x0:.0f}~{x1:.0f} | "
                f"{y0:.0f}~{y1:.0f} | {'是' if cluster['has_sheet_frame'] else '否'} | "
                f"{cluster['verdict']} | {cluster['reason']} |"
            )

        lines += ["", "## 二、簇内文字证据", ""]
        for cluster in clusters:
            if cluster["verdict"] == "noise":
                continue
            lines.append(f"### 簇 {cluster['no']}（{cluster['verdict']}）")
            if cluster["institutions"]:
                lines.append(f"- 机构名候选：{'；'.join(cluster['institutions'][:5])}")
            if cluster["denoters"]:
                lines.append(f"- 项目名候选：{'；'.join(cluster['denoters'][:6])}")
            if cluster["signature_hits"]:
                lines.append(f"- 图签栏字段命中：{'、'.join(cluster['signature_hits'][:8])}")
            if cluster["titles"]:
                lines.append(f"- 图名候选：{'、'.join(cluster['titles'][:6])}")
            if cluster["scales"]:
                lines.append(f"- 比例：{'、'.join(cluster['scales'][:3])}")
            sample = " / ".join(list(cluster["texts"])[:10])
            lines.append(f"- 文字样本：{sample or '（无）'}")
            lines.append("")

        lines += ["", "## 三、乱码/占位文字", ""]
        confirmed = [h for h in garbage_hits if h["level"] == "confirmed"]
        suspect = [h for h in garbage_hits if h["level"] == "suspect"]
        lines.append(f"确定级 {len(confirmed)} 条（词表命中）；可疑级 {len(suspect)} 条（启发式，需人工判）。")
        if args.drop_garbage:
            lines.append("")
            lines.append("`--drop-garbage` 只剔除确定级；可疑级需 `--drop-garbage-aggressive`。")
        lines.append("")
        for hit in confirmed[:40]:
            lines.append(f"- [确定] 簇{hit['cluster']} `{hit['text'][:50]}` — {hit['why']}")
        if len(confirmed) > 40:
            lines.append(f"- …另有 {len(confirmed) - 40} 条确定级，见台账")
        for hit in suspect[:40]:
            lines.append(f"- [可疑] 簇{hit['cluster']} `{hit['text'][:50]}` — {hit['why']}")
        if len(suspect) > 40:
            lines.append(f"- …另有 {len(suspect) - 40} 条可疑级")

        lines += ["", "## 四、退化实体", "",
                  f"零长度线/零半径圆弧共 {len(degenerate_hits)} 个。"
                  + ("（--drop-degenerate 时剔除）" if args.drop_degenerate else "（仅报告，未剔除）")]

        lines += ["", "## 五、脏块名（只告警，不自动删）", ""]
        if dirty_blocks:
            for blk in dirty_blocks:
                tag = "确定" if blk["level"] == "confirmed" else "可疑"
                lines.append(f"- [{tag}] `{blk['name']}`：{blk['entities']} 实体 / "
                             f"{blk['geometry']} 几何 → {blk['action']}（{blk['why']}）")
        else:
            lines.append("- 无")

        if args.ids:
            lines += ["", "## 六、编号唯一化", ""]
            if numbering:
                lines.append("| 前缀 | 台数 | 序号范围 | 缺号 | 原文出现次数 |")
                lines.append("|---|---|---|---|---|")
                for prefix, info in sorted(numbering.items()):
                    lines.append(f"| {prefix} | {info['count']} | {info['range']} | "
                                 f"{','.join(map(str, info['missing'])) or '无'} | {info['occurrences']} |")
            else:
                lines.append("- 未识别到成组的编号（前缀+序号）标注")

        lines += ["", "---", "", "边界：本报告只给候选与证据，不改原图、不出量、不替代人工确认。"]

        report_text = "\n".join(lines)
        if args.report:
            report_path = Path(args.report)
            report_path.parent.mkdir(parents=True, exist_ok=True)
            if report_path.suffix.lower() == ".json":
                payload = {
                    "source": str(src),
                    "entities": len(entities),
                    "cell": cell,
                    "clusters": [
                        {k: (sorted(v) if isinstance(v, set) else v)
                         for k, v in c.items() if k != "texts"} | {"texts": dict(list(c["texts"].items())[:12])}
                        for c in clusters
                    ],
                    "garbage_text": [{"text": h["text"], "level": h["level"],
                                      "why": h["why"], "cluster": h["cluster"]}
                                     for h in garbage_hits],
                    "degenerate": len(degenerate_hits),
                    "dirty_blocks": dirty_blocks,
                    "numbering": numbering,
                }
                report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            else:
                report_path.write_text(report_text, encoding="utf-8")
            print(f"报告 → {report_path}")
        else:
            print(report_text)

        # ---- 写出干净副本
        if not args.apply:
            return 0

        drop_clusters = {c["no"] for c in clusters if c["verdict"] in ("extern",)
                         and c["count"] >= int(rules["cluster"].get("min_entities_review", 10))}
        if not drop_clusters and not args.drop_garbage and not args.drop_garbage_aggressive \
                and not args.drop_degenerate:
            sys.stderr.write(
                "[cad_hygiene] 没有可剔除的对象，未写副本。\n"
                "  若判定不出 extern，请补 --project 『本项目关键词』或 --keep 『簇号』。\n"
            )
            return 2

        to_delete, drop_counter = [], collections.Counter()
        for idx, entity in enumerate(entities):
            cluster_no = entity_to_cluster.get(idx)
            if cluster_no in drop_clusters:
                to_delete.append(entity)
                drop_counter[cluster_no] += 1
                continue
            text = entity_text(entity)
            if text:
                level, _ = classify_text(text, rules)
                drop_it = (args.drop_garbage and level == "confirmed") or \
                          (args.drop_garbage_aggressive and level in ("confirmed", "suspect"))
                if drop_it:
                    to_delete.append(entity)
                    drop_counter["乱码文字"] += 1
                    continue
            if args.drop_degenerate and any(h["idx"] == idx for h in degenerate_hits):
                to_delete.append(entity)
                drop_counter["退化实体"] += 1

        for entity in to_delete:
            try:
                msp.delete_entity(entity)
            except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
                swallow("main", exc)

        out_path = Path(args.out) if args.out else src.with_name(src.stem + "_clean.dxf")
        doc.saveas(str(out_path))
        print(f"\n剔除 {len(to_delete)} 个实体 → {out_path}")
        for key, value in drop_counter.items():
            print(f"  {key}: {value}")

        ledger_path = Path(args.ledger) if args.ledger else out_path.with_name(out_path.stem + "_ledger.csv")
        with open(ledger_path, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            writer.writerow(["簇号", "实体数", "X0", "Y0", "X1", "Y1",
                             "判定", "处置", "剔除数", "机构名候选", "项目名候选", "文字样本"])
            for cluster in clusters:
                x0, y0, x1, y1 = cluster["bbox"]
                dropped = drop_counter.get(cluster["no"], 0)
                writer.writerow([
                    cluster["no"], cluster["count"],
                    *[round(v) for v in (x0, y0, x1, y1)],
                    cluster["verdict"],
                    "剔除" if cluster["verdict"] == "extern" else "保留",
                    dropped,
                    "；".join(cluster["institutions"][:3]),
                    "；".join(cluster["denoters"][:3]),
                    " / ".join(list(cluster["texts"])[:5]),
                ])
            if drop_counter.get("乱码文字"):
                writer.writerow(["—", drop_counter["乱码文字"], "", "", "", "", "乱码文字",
                                 "剔除", drop_counter["乱码文字"], "", "", ""])
            if drop_counter.get("退化实体"):
                writer.writerow(["—", drop_counter["退化实体"], "", "", "", "", "退化实体",
                                 "剔除", drop_counter["退化实体"], "", "", ""])
        print(f"台账 → {ledger_path}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
