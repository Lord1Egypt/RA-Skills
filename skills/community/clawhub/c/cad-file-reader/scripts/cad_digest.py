#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_digest.py — 交图清单：一份图跑完几个识图域，合成一页「能交什么」。

只汇总，不重算：内部顺序调用 cad_survey / cad_coords / cad_elevation /
cad_earthwork /（命中时）cad_new_energy_site，读它们写出的 JSON，把结论拼成一页。
本脚本自己只直接数 detail 里的文字与图层，不做任何几何推断。

用法：
    cad_digest.sh 图纸_detail.json --out-dir out [--dwg 图纸.dwg] [--project 关键词]

给了 --dwg 才做脏数据体检（那个域要原始 DWG/DXF，detail JSON 里没有块定义与空间簇）。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# 域 → (脚本, 说明)。顺序即执行顺序，贵的放后面。
STEPS = [
    ("survey", "cad_survey.py", "测绘识读：坐标系/基准/比例尺声明、坐标标注、点位"),
    ("coords", "cad_coords.py", "坐标表：三类坐标源成表"),
    ("elevation", "cad_elevation.py", "高程判定：Z 能不能当地形用"),
    ("earthwork", "cad_earthwork.py", "土方要素：方格网/等高线/断面/点云 + 断面成果表"),
]


def run_step(script: str, detail: Path, out_dir: Path, prefix: str,
             with_prefix: bool = True, timeout: int = 900) -> tuple[bool, str]:
    cmd = [sys.executable, str(HERE / script), str(detail), "--out-dir", str(out_dir)]
    if with_prefix:
        cmd += ["--prefix", prefix]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"{script} 超时（{timeout}s）"
    if p.returncode != 0:
        tail = (p.stderr or p.stdout or "").strip().splitlines()[-1:]
        return False, f"{script} 退出码 {p.returncode}：{tail[0] if tail else '无输出'}"
    return True, ""


def hit_new_energy(detail: dict) -> bool:
    """只有出现「能源系统」特征词才跑那个域。

    不能拿 view_rules 的图名去认——「道路」「断面图」这两个词在市政、土方图上到处都是，
    拿它判会把每张断面图都当新能源图跑一遍，白跑还误导。
    """
    rules_path = ROOT / "packs" / "new-energy-site" / "rules.json"
    try:
        rules = json.loads(rules_path.read_text(encoding="utf-8"))
    except Exception:
        return False
    words = []
    for s in rules.get("system_rules") or []:
        if s.get("energy"):          # 只认光伏/风电/储能，不认「道路」「基础」这类通用词
            words += s.get("patterns") or []
    blob = " ".join(str(t.get("text") or "") for t in detail.get("text_records") or [])
    return any(w and w in blob for w in words)


def decl_text(v) -> str:
    """declaration 里同一项可能是字符串、数字或 {text, denominator} 这种 dict。"""
    if v is None:
        return ""
    if isinstance(v, dict):
        return str(v.get("text") or v.get("value") or v.get("denominator") or "")
    return str(v)


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def fmt(v, nd: int = 2) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.{nd}f}".rstrip("0").rstrip(".")
    return str(v)


def build(detail_path: Path, out_dir: Path, prefix: str, dwg: Path | None,
          project: str | None, results: dict, errors: list[str]) -> tuple[dict, str]:
    detail = load(detail_path)
    sv = results.get("survey") or {}
    co = results.get("coords") or {}
    el = results.get("elevation") or {}
    ew = results.get("earthwork") or {}
    ne = results.get("newenergy") or {}

    texts = detail.get("text_records") or []
    layers = detail.get("layers") or []
    src = (detail.get("source_paths") or [detail_path.stem])[0]

    deliver, caveats, needs = [], [], []

    # ---------- 坐标表 ----------
    cpts = co.get("points")
    if cpts:
        tf = co.get("transform") or {}
        direct = bool(tf.get("direct")) or str(tf.get("kind") or "") == "direct"
        if direct:
            grade, why = "可直接交", "图就是按这套坐标画的，图元坐标直接取"
            if str(tf.get("kind") or "") == "graticule":
                why += "（标注是图幅格网注记，只用它校核、不当点位）"
        elif tf:
            res_mm = tf.get("residual_median")
            grade = "需抽核"
            why = (f"经换算：比例 {fmt(tf.get('scale'), 4)}、旋转 {fmt(tf.get('rotation_deg'), 3)}°"
                   + (f"、残差中位 {fmt(res_mm, 3)}" if res_mm is not None else ""))
        else:
            grade, why = "需抽核", "图上无坐标标注可校核，图元坐标按原样输出"
        srcs = co.get("sources") or {}
        if isinstance(srcs, dict) and srcs:
            why += "；来源 " + "、".join(f"{k} {v}" for k, v in srcs.items())
        # 覆盖率优先于变换类型：整张表一半是空的，"可直接交"就是假话
        cov = co.get("coverage") or {}
        ratio = cov.get("ratio")
        if isinstance(ratio, (int, float)) and cov.get("rows"):
            if ratio < 0.6:
                grade = "仅参考"
                why += f"；**只有 {ratio:.0%} 的点给出了坐标**（{cov.get('blank')} 个留空），不能整张交"
            elif ratio < 0.9:
                grade = "需抽核" if grade == "可直接交" else grade
                why += f"；{ratio:.0%} 的点给出了坐标，其余留空"
        deliver.append({
            "item": "坐标表", "detail": why,
            "count": (f"{cpts} 行" if co.get("csv_rows", cpts) == cpts
                      else f"{cpts} 行（CSV {co.get('csv_rows')} 行）"),
            "grade": grade, "file": f"{prefix}.coords.csv",
        })
    elif co:
        caveats.append({"item": "坐标表（这张图没有）", "what": "0 点",
                        "why": "图元与标注里都没抽出可用坐标；横断/剖面类图属于正常"})

    # ---------- 断面成果表 ----------
    lg = ((ew.get("section") or {}).get("ledger") or {})
    if lg.get("found"):
        dup = lg.get("dup_stations") or []
        dcl = lg.get("declared") or {}
        chk = lg.get("declared_check") or {}
        grade = "需抽核" if (dup or lg.get("conflicts")) else "可直接交"
        detail_txt = (f"{lg['unique_stations']} 个不同桩号、{lg['count']} 个断面；"
                      f"字段 {'、'.join(lg['fields_seen'])}")
        if chk:
            detail_txt += (f"；图上自述 {chk['declared']} 个断面，实读 {chk['read']} 个，"
                           + {"ok": "对得上", "超出": "实读偏多", "不足": "实读偏少"}.get(chk["status"], ""))
        deliver.append({"item": "断面成果表", "detail": detail_txt,
                        "count": f"{lg['count']} 行", "grade": grade,
                        "file": f"{prefix}.earthwork.sections.csv"})
        if dcl.get("found") and (dcl.get("fill_total_m3") or dcl.get("cut_total_m3")):
            caveats.append({"item": "图上已写的填挖总量",
                            "what": f"填 {fmt(dcl.get('fill_total_m3'), 3)} / 挖 {fmt(dcl.get('cut_total_m3'), 3)} m³",
                            "why": "这是图上写着的计算结果，本工具只抄不算、也没有验算；要复核就回去看原图的土石方计算表"})
        if dup:
            routes = dcl.get("route_names") or []
            why = ("同一桩号数值各不相同，图上没有把断面挂到具体路上，无法判断属于哪条断面序列；表里全保留、不合并"
                   if routes else
                   "同一桩号数值各不相同，图上没有线路号，无法判断属于哪条断面序列；表里全保留、不合并")
            caveats.append({"item": "断面桩号重复",
                            "what": "、".join(f"{d['station']}×{d['times']}" for d in dup[:5]),
                            "why": why})
        if lg.get("sign_flags"):
            caveats.append({"item": "填挖高度与面积打架",
                            "what": f"{len(lg['sign_flags'])} 处",
                            "why": "符号约定各家不同，只提示不判错；要算量先与设计确认正负含义"})

    # ---------- 土方要素 ----------
    grid = ew.get("grid") or {}
    pc = ew.get("point_cloud") or {}
    if grid.get("is_grid"):
        gd = grid.get("detail") or {}
        deliver.append({"item": "方格网",
                        "detail": "、".join(f"{k} {v}" for k, v in list(gd.items())[:3])[:90],
                        "count": f"{gd.get('交点数') or gd.get('intersections') or '—'} 个交点",
                        "grade": "可直接交", "file": f"{prefix}.earthwork.md"})
    if pc.get("count") and pc.get("kind") != "terrain-points":
        # 有高程数字但不成地形（点太少/太散/曲面自检没过）→ 不能进"能交什么"
        zr = pc.get("z_range") or [0, 0]
        caveats.append({"item": "零散高程点",
                        "what": f"{pc['count']} 个，高程 {zr[0]:.2f}~{zr[1]:.2f} m",
                        "why": (pc.get("reason") or "点太少或太散，不成地形")[:90]
                               + "；只能当个别高程参考，不能当地形/土方依据"})
    elif pc.get("count"):
        zr = pc.get("z_range") or [0, 0]
        conf = ((el.get("verdict") or {}).get("confidence") or "")
        deliver.append({"item": "高程点（原地形）",
                        "detail": f"{' + '.join(pc.get('sources') or [])}，高程 {zr[0]:.2f}~{zr[1]:.2f} m",
                        "count": f"{pc['count']} 个",
                        "grade": ("可直接交" if (conf == "high"
                                                and not (ew.get("interface_hits") or []))
                                  else "需抽核"),
                        "file": f"{prefix}.earthwork.md"})
    if (ew.get("contour") or {}).get("found"):
        deliver.append({"item": "等高线", "detail": (ew.get("contour") or {}).get("reason", ""),
                        "count": "有", "grade": "需抽核", "file": f"{prefix}.earthwork.md"})

    # ---------- 高程判定 ----------
    if el:
        ev = el.get("verdict") or {}
        if ev.get("can_terrain_analysis"):
            # 置信度只说明「这是不是地形」，不说明「这批标高能不能直接用」：
            # 土石分界图的点云置信度也是 high，但标高是分界面，得降档。
            grade = "可直接交" if (ev.get("confidence") == "high"
                                   and not (ew.get("interface_hits") or [])) else "需抽核"
            deliver.append({"item": "地形可用性",
                            "detail": ev.get("reason", ""),
                            "count": f"置信度 {ev.get('confidence', '—')}",
                            "grade": grade,
                            "file": f"{prefix}.elevation.md"})
        # 高程域的 need 不并进「缺什么」：它讲的是「要设计标高、要确认基准」，
        # 土方体检那边按同一张图给得更具体，两边一起列就是一串同义反复。

    # ---------- 测绘声明 ----------
    decl = sv.get("declaration") or {}
    if decl:
        bits = []
        crs_decl = decl.get("crs") or {}
        crs_line = str((crs_decl.get("text") if isinstance(crs_decl, dict) else crs_decl) or "")
        if not crs_line:
            # 图签里没写、但正文写了「本图采用 2000 坐标系」——survey 的 crs 已经抽到了
            crs_line = str((sv.get("crs") or {}).get("text") or "")
        if crs_line:
            bits.append("坐标系 " + crs_line.rstrip("。."))
        for k, label in (("datum", "高程基准"), ("scale", "比例尺"),
                         ("contour_interval", "等高距"), ("map_symbol", "图式")):
            node = decl.get(k)
            if isinstance(node, dict) and node.get("value_m") is not None:
                bits.append(f"{label} {fmt(node['value_m'])} m")
                continue
            v = decl_text(node)
            if v and not (k == "contour_interval" and "等高距" in str(decl_text(decl.get("datum")))):
                bits.append(f"{label} {v.rstrip('。.')[:44]}")
        if bits:
            deliver.append({"item": "图面声明", "detail": "；".join(bits),
                            "count": f"{len(bits)} 项", "grade": "可直接交",
                            "file": f"{prefix}.survey.md"})

    # ---------- 不可直接用 ----------
    labs = ew.get("elev_label_stats") or {}
    if labs.get("plausible") is False:
        caveats.append({"item": "高程标注", "what": f"{labs.get('count')} 个",
                        "why": labs.get("reason", "离散度太大，不当高程用")})
    for h in (ew.get("interface_hits") or [])[:2]:
        caveats.append({"item": "土石分界", "what": h[:50],
                        "why": "图上标高是土石分界面，不是自然地面；总挖方还要原地面"})
    if co.get("merged_duplicates"):
        caveats.append({"item": "同位置重复解",
                        "what": f"{co['merged_duplicates']} 个",
                        "why": "同一点被 POINT 与符号块各解一次，去重后保留一个"})
    if cpts and pc.get("count") and cpts != pc["count"]:
        n_lab = (co.get("sources") or {}).get("LABEL", 0) or 0
        diff = abs(cpts - int(pc["count"]))
        # 差得少是口径（标注行 + 界址点）；差得多说明两个入口取的不是同一类点，别硬解释
        if diff <= max(n_lab + 20, cpts * 0.05):
            why = (f"差 {diff} 行不是丢点：坐标表收的是「能放样的点」（含界址点/控制点），"
                   f"高程点只数带 z 的高程点，另有 {n_lab} 行是图上写着的坐标标注")
        else:
            why = (f"差 {diff} 行：坐标表收了界址点/控制点等无高程的点，"
                   f"高程点只数带 z 的——两者用途不同，不是同一份清单，别互相核对总数")
        caveats.append({"item": "点数差异",
                        "what": f"坐标表 {cpts} 行 / 高程点 {pc['count']} 个",
                        "why": why})

    # ---------- 缺什么 ----------
    for n in ((ew.get("verdict") or {}).get("need") or []):
        needs.append(n)
    if lg.get("found") and (lg.get("declared") or {}).get("routes", 0) > 1:
        needs.append(f"断面与路名的对应关系——图上有 {lg['declared']['routes']} 条路，"
                     "桩号各自从 0+000 起算，图面没把断面挂到具体路上")
    if not dwg:
        needs.append("原始 DWG/DXF —— 没给就做不了脏数据体检（空间簇、乱码、脏块名）")

    # ---------- 新能源 ----------
    if ne:
        systems = ne.get("systems") or {}
        energy = [v.get("label") for v in systems.values() if v.get("energy")]
        cap = (ne.get("capacity") or {})
        if energy:
            deliver.append({"item": "场站设备",
                            "detail": "能源类型 " + " / ".join(energy)
                                      + ("；" + "；".join(
                                          f"{c.get('check')} {c.get('status')}"
                                          for c in (ne.get("checks") or [])[:3])
                                         if ne.get("checks") else ""),
                            "count": f"{len({c.get('component') or c.get('label') for c in (ne.get('components') or [])})} 类构件",
                            "grade": "需抽核", "file": f"{prefix}.newenergy.md"})

    # ---------- 脏数据 ----------
    hy = results.get("hygiene") or {}
    if hy:
        cl = hy.get("clusters") or []
        gar = hy.get("garbage_text") or []
        deg = hy.get("degenerate") or 0
        dirty = hy.get("dirty_blocks") or []
        deliver.append({"item": "图纸卫生",
                        "detail": f"{hy.get('entities', '—')} 个实体分 {len(cl)} 个空间簇"
                                  + (f"；退化实体 {deg}" if deg else "")
                                  + (f"；脏块名 {len(dirty)}" if dirty else ""),
                        "count": f"乱码 {len(gar)} 处",
                        "grade": ("可直接交" if (len(cl) <= 1 and not gar
                                                and not any(str(c.get("verdict")) == "review" for c in cl))
                                  else "需抽核"),
                        "file": f"{prefix}.hygiene.json"})
        if any(str(c.get("verdict")) == "review" for c in cl):
            caveats.append({"item": "簇归属未判",
                            "what": f"{sum(1 for c in cl if c.get('verdict') == 'review')} 个簇是 review",
                            "why": "没给 --project 关键词时判不出哪个簇属于本项目，最大簇不一定是本项目的；要删先看台账再给 --keep"})

    # ---------- 一句话 ----------
    doc_kind = "其他图"
    if lg.get("found"):
        doc_kind = "断面/横断类图"
    elif grid.get("is_grid"):
        doc_kind = "场平方格网图"
    elif cpts and (bool((co.get("transform") or {}).get("direct"))
                   or str((co.get("transform") or {}).get("kind") or "") == "direct"):
        doc_kind = "按坐标绘制的图"
    elif pc.get("count"):
        doc_kind = "带高程点的地形图"
    head = []
    if decl_text(decl.get("crs")) or str((sv.get("crs") or {}).get("kind") or "") not in ("", "unknown"):
        head.append("有坐标系声明")
    if cpts:
        head.append(f"坐标表 {cpts} 行")
    if lg.get("found"):
        head.append(f"断面 {lg['count']} 个")
    if pc.get("count"):
        head.append(f"高程点 {pc['count']} 个" if pc.get("kind") == "terrain-points"
                    else f"零散高程点 {pc['count']} 个（不成地形）")
    if grid.get("is_grid"):
        head.append("方格网可读")
    summary = doc_kind + ("：" + "；".join(head) if head else "：没读出可用于交付的成果")
    if not head:
        summary += "（可能是说明页、目录或纯示意图）"

    payload = {
        "input": str(detail_path),
        "source": src,
        "texts": len(texts),
        "layers": len(layers),
        "summary": summary,
        "deliver": deliver,
        "caveats": caveats,
        "needs": list(dict.fromkeys(needs)),
        "errors": errors,
        "steps": {k: bool(v) for k, v in results.items()},
    }

    L = ["# 交图清单", ""]
    L.append(f"> 输入：`{src}`")
    L.append(f"> 体量：文字 {len(texts)} 条、图层 {len(layers)} 个")
    L.append(f"> **一句话**：{summary}")
    if errors:
        L.append(f"> ⚠️ 有 {len(errors)} 个域没跑成，见文末")
    L.append("")
    L.append("## 一、能交什么")
    L.append("")
    if deliver:
        L.append("| 成果 | 内容 | 数量 | 可信度 | 文件 |")
        L.append("|---|---|---|---|---|")
        for d in deliver:
            L.append(f"| {d['item']} | {d['detail']} | {d['count']} | {d['grade']} | `{d['file']}` |")
    else:
        L.append("- 没有可交付的成果。先确认这张 detail 是用 `--with-mtext --with-geom --with-z --with-points --with-insert` 扫出来的。")
    L.append("")
    L.append("## 二、读到了但要留意")
    L.append("")
    if caveats:
        L.append("| 项 | 情况 | 为什么 |")
        L.append("|---|---|---|")
        for c in caveats:
            L.append(f"| {c['item']} | {c['what']} | {c['why']} |")
    else:
        L.append("- 无。")
    L.append("")
    L.append("## 三、缺什么")
    L.append("")
    if payload["needs"]:
        for n in payload["needs"]:
            L.append(f"- {n}")
    else:
        L.append("- 按当前识图目标，图上不缺。")
    L.append("")
    L.append("## 四、分项报告")
    L.append("")
    L.append("| 域 | 文件 | 说明 |")
    L.append("|---|---|---|")
    for key, script, desc in STEPS:
        ok = bool(results.get(key))
        L.append(f"| {desc.split('：')[0]} | `{prefix}.{key}.md` "
                 f"| {'已出' if ok else '**未出**'} · {desc} |")
    if results.get("newenergy"):
        L.append(f"| 场站设备 | `{prefix}.newenergy.md` | 已出 · 新能源识图 |")
    if results.get("hygiene"):
        L.append(f"| 图纸卫生 | `{prefix}.hygiene.json` | 已出 · 空间簇/乱码/脏块名 |")
    L.append("")
    L.append("> 本清单只做识图：列出图上读到了什么、缺什么、哪些值不能直接用。"
             "不算土方量、面积、材料量，不判精度等级，不做导线平差与跨带换算。")
    if errors:
        L.append("")
        L.append("## 附：没跑成的域")
        L.append("")
        for e in errors:
            L.append(f"- {e}")
    return payload, "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="交图清单：一次跑完几个识图域，合成一页结论")
    ap.add_argument("detail_json", help="cad_scan 写出的 detail JSON；也可以直接给 DWG/DXF，会自动先扫一遍")
    ap.add_argument("--out-dir", help="输出目录，默认 detail 所在目录")
    ap.add_argument("--prefix", help="输出文件名前缀，默认取 detail 文件名")
    ap.add_argument("--dwg", help="原始 DWG/DXF（给了才做脏数据体检）")
    ap.add_argument("--project", help="本项目关键词（传给脏数据体检判 keep/extern）")
    ap.add_argument("--skip", default="", help="跳过的域，逗号分隔，如 hygiene,newenergy")
    args = ap.parse_args()

    detail_path = Path(args.detail_json).expanduser().resolve()
    if not detail_path.exists():
        print(f"找不到 {detail_path}", file=sys.stderr)
        return 2
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else detail_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    # 直接给图纸也算：先把图扫成 detail JSON 再走后面的域。
    # 不这么做的话，用户拿到「UnicodeDecodeError: 0xc0 in position 13」这种报错，
    # 根本看不出「你给的是 DWG，我要的是 detail JSON」。
    if detail_path.suffix.lower() in (".dwg", ".dxf", ".dwt"):
        src_dwg = detail_path
        scan_out = out_dir / f"{src_dwg.stem}_detail.json"
        print(f"[digest] 先扫一遍图纸（{src_dwg.suffix.upper()}）…", file=sys.stderr)
        cmd = [sys.executable, str(HERE / "cad_scan.py"), str(src_dwg),
               "--with-mtext", "--with-points", "--with-insert",
               "--with-geom", "--with-geom-layer", "--with-z",
               "--detail-json", str(scan_out), "--format", "json",
               "-o", str(out_dir / f"{src_dwg.stem}.scan.json")]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        if not scan_out.exists():
            tail = (r.stderr or "").strip().splitlines()[-3:]
            print("[digest] 扫描没出 detail JSON：" + " / ".join(tail), file=sys.stderr)
            return 2
        detail_path = scan_out
        if not args.dwg:
            args.dwg = str(src_dwg)

    prefix = args.prefix or detail_path.stem.replace("_detail", "")
    skip = {s.strip() for s in args.skip.split(",") if s.strip()}

    results: dict[str, dict] = {}
    errors: list[str] = []

    for key, script, desc in STEPS:
        if key in skip:
            continue
        print(f"[digest] {desc} …", file=sys.stderr)
        t0 = time.time()
        ok, err = run_step(script, detail_path, out_dir, prefix)
        if ok:
            results[key] = load(out_dir / f"{prefix}.{key}.json")
            print(f"[digest]   ok {time.time() - t0:.1f}s", file=sys.stderr)
        else:
            errors.append(err)
            print(f"[digest]   失败：{err}", file=sys.stderr)

    if "newenergy" not in skip and hit_new_energy(load(detail_path)):
        print("[digest] 新能源识图 …", file=sys.stderr)
        stem = detail_path.stem.replace("_detail", "")
        ok, err = run_step("cad_new_energy_site.py", detail_path, out_dir, stem,
                           with_prefix=False)
        if ok:
            results["newenergy"] = load(out_dir / f"{stem}.newenergy.json")
        else:
            errors.append(err)

    if "hygiene" not in skip and args.dwg:
        print("[digest] 脏数据体检 …", file=sys.stderr)
        hy_json = out_dir / f"{prefix}.hygiene.json"
        cmd = [sys.executable, str(HERE / "cad_hygiene.py"), args.dwg, "--report", str(hy_json)]
        if args.project:
            cmd += ["--project", args.project]
        # 必须带超时：脏数据体检会自己再转一次 DWG，大图（十几 MB）碰上慢转换
        # 能挂十几分钟，整页清单就卡在这一步，用户看不到任何输出。
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired:
            errors.append("cad_hygiene.py 超过 900 秒未完成，已跳过（可用 --skip hygiene 或单独跑）")
            p = None
        if p is not None:
            if p.returncode == 0:
                results["hygiene"] = load(hy_json)
            else:
                tail = (p.stderr or p.stdout or "").strip().splitlines()[-2:]
                errors.append(f"cad_hygiene.py 退出码 {p.returncode}：{' / '.join(tail)}")

    payload, md = build(detail_path, out_dir, prefix, Path(args.dwg) if args.dwg else None,
                        args.project, results, errors)
    (out_dir / f"{prefix}.digest.md").write_text(md, encoding="utf-8")
    (out_dir / f"{prefix}.digest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(md)
    print(f"\n已写出 {out_dir}/{prefix}.digest.md / .json", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
