#!/usr/bin/env python3
"""土方算量输入契约（earthwork-contract/v1）生成与校验。

职责边界：只做输入契约的组装与校验，不算土方量。
算量由 volume_calc.py 消费本契约完成，两者通过 JSON 契约通信。

退出码
  0   契约就绪
  22  契约无效（结构错、基准缺失、两面不可相减）
  24  证据不足（无地勘无测绘，只能出缺数据清单）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from datetime import datetime
from pathlib import Path

SKILL_NAME = "tufang-suanliang"
SKILL_VERSION = "0.1.0"
SPEC = "earthwork-contract/v1"

EXIT_OK = 0
EXIT_BAD_CONTRACT = 22
EXIT_INSUFFICIENT = 24

DENSE_POINT_PER_100M2 = 1.0
MIN_BOREHOLES = 3
POST_GRADING_STD_M = 0.3
POST_GRADING_MIN_N = 8
INTERP_RATIO_LIMIT = 0.3
EXTRAPOLATED_LIMIT = 0.1
BOREHOLE_SURVEY_CONFLICT_M = 0.3


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: str | Path) -> dict:
    with Path(path).open(encoding="utf-8") as fh:
        return json.load(fh)


def _solve3(a: list[list[float]], b: list[float]) -> list[float] | None:
    """3x3 线性方程组，高斯消元（列主元）。"""
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    n = 3
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-12:
            return None
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(col + 1, n):
            factor = m[r][col] / m[col][col]
            for c in range(col, n + 1):
                m[r][c] -= factor * m[col][c]
    out = [0.0] * n
    for r in range(n - 1, -1, -1):
        acc = m[r][n] - sum(m[r][c] * out[c] for c in range(r + 1, n))
        out[r] = acc / m[r][r]
    return out


def fit_plane(points: list[tuple[float, float, float]]) -> tuple[float, float, float] | None:
    """最小二乘拟合 z = a + b*x + c*y。点不足返回 None。"""
    n = len(points)
    if n < 3:
        return None
    s = [0.0] * 9
    t = [0.0] * 3
    for x, y, z in points:
        s[0] += 1.0
        s[1] += x
        s[2] += y
        s[3] += x * x
        s[4] += x * y
        s[5] += y * y
        t[0] += z
        t[1] += x * z
        t[2] += y * z
    mat = [[s[0], s[1], s[2]], [s[1], s[3], s[4]], [s[2], s[4], s[5]]]
    sol = _solve3(mat, t)
    if sol is None:
        return None
    return sol[0], sol[1], sol[2]


def loo_validate(
    holes: list[dict],
) -> dict:
    """留孔交叉验证：用 N-1 孔拟合趋势面，预测被留出的孔。

    返回真实插值误差（RMSE），而不是拍脑袋的经验值。
    """
    usable = [h for h in holes if h.get("x") is not None and h.get("y") is not None]
    if len(usable) < 4:
        return {
            "n": len(usable),
            "loo_rmse_m": None,
            "loo_max_residual_m": None,
            "loo_outlier_id": None,
            "note": "孔数不足 4，无法留一验证",
        }
    residuals: list[tuple[str, float]] = []
    for i, held in enumerate(usable):
        train = [
            (h["x"], h["y"], h["collar_z"])
            for j, h in enumerate(usable)
            if j != i
        ]
        plane = fit_plane(train)
        if plane is None:
            continue
        a, b, c = plane
        pred = a + b * held["x"] + c * held["y"]
        residuals.append((str(held.get("id", "")), held["collar_z"] - pred))
    if not residuals:
        return {
            "n": len(usable),
            "loo_rmse_m": None,
            "loo_max_residual_m": None,
            "loo_outlier_id": None,
            "note": "趋势面拟合失败（孔位可能共线）",
        }
    rmse = math.sqrt(sum(r * r for _, r in residuals) / len(residuals))
    worst_id, worst_res = max(residuals, key=lambda p: abs(p[1]))
    return {
        "n": len(usable),
        "loo_rmse_m": round(rmse, 3),
        "loo_max_residual_m": round(worst_res, 3),
        "loo_outlier_id": worst_id,
        "note": "",
    }


def detect_post_grading(holes: list[dict]) -> dict:
    """孔口高程过于集中 → 疑似场地整平后补充勘察。

    这是最贵的量级错误：把整平后的面当原始地貌，挖方会算成零甚至负数。
    """
    zs = [h["collar_z"] for h in holes if h.get("collar_z") is not None]
    if len(zs) < POST_GRADING_MIN_N:
        return {
            "suspected": False,
            "std": round(statistics.pstdev(zs), 3) if len(zs) > 1 else None,
            "n": len(zs),
            "evidence": [],
        }
    std = statistics.pstdev(zs)
    evidence: list[str] = []
    if std < POST_GRADING_STD_M:
        evidence.append(
            f"孔口高程标准差仅 {std:.3f}m（<{POST_GRADING_STD_M}m），原始地貌通常起伏更大"
        )
        evidence.append("请核对地勘勘察日期与场地移交/整平时间先后")
        evidence.append("请核对地勘「地形地貌」章节是否写明「现已整平」")
    return {
        "suspected": bool(evidence),
        "std": round(std, 3),
        "n": len(zs),
        "evidence": evidence,
    }


def grade_precision(
    *,
    point_count: int,
    area_m2: float | None,
    boreholes_with_coords: int,
    interpolated_ratio: float | None,
    datum_ok: bool,
) -> dict:
    """精度分档。A 精算 / B 断面概算 / C 参数概算 / insufficient。"""
    density = None
    if area_m2 and area_m2 > 0:
        density = point_count / (area_m2 / 100.0)
    dense = point_count > 0 and density is not None and density >= DENSE_POINT_PER_100M2

    if dense:
        level, basis = "A", f"实测点 {point_count} 个，密度 {density:.2f} 点/100㎡，达密集标准"
    elif point_count > 0 and boreholes_with_coords >= MIN_BOREHOLES:
        level, basis = (
            "B",
            f"实测点 {point_count} 个（密度不足或场地面积未知）+ 有坐标钻孔 {boreholes_with_coords} 个，孔点融合插值",
        )
    elif boreholes_with_coords >= MIN_BOREHOLES:
        level, basis = (
            "B",
            f"无测绘点，仅凭 {boreholes_with_coords} 个钻孔孔口标高作趋势面拟合",
        )
    elif boreholes_with_coords > 0 or point_count > 0:
        level, basis = (
            "C",
            f"数据稀疏（有坐标孔 {boreholes_with_coords} 个，实测点 {point_count} 个），勉强可拟合",
        )
    else:
        level, basis = "insufficient", "既无测绘点，也无带坐标的地勘孔口标高，无法建原地面"

    downgraded = None
    if level == "A" and interpolated_ratio and interpolated_ratio > INTERP_RATIO_LIMIT:
        level = "B"
        downgraded = f"内插点占比 {interpolated_ratio:.0%} 超过 {INTERP_RATIO_LIMIT:.0%}，A 档降为 B 档"
        basis += "；" + downgraded

    if not datum_ok and level != "insufficient":
        basis += "；基准未通过，档位不可用于正式量"

    error_band = {"A": [2, 3], "B": [5, 10], "C": [15, 25]}.get(level)
    return {
        "level": level,
        "basis": basis,
        "err": error_band,
        "density": round(density, 3) if density is not None else None,
        "downgraded": downgraded,
    }


def check_datum(datum: dict) -> tuple[list[str], list[str]]:
    blocking: list[str] = []
    warnings: list[str] = []
    crs = datum.get("crs", {})
    height = datum.get("height", {})

    if crs.get("type") == "unknown":
        blocking.append("坐标系类型未知：无法确认图纸与测绘点是否同一坐标系")
    if height.get("system") == "未知":
        blocking.append("高程系统未知：无法确认地勘绝对高程与图纸标高是否同一基准")
    if height.get("system") == "假定" and height.get("design_zero_abs") is None:
        blocking.append(
            "图纸采用假定标高但未提供 ±0.000 对应绝对标高：原地面（绝对高程）与设计面（假定）不可相减"
        )
    if height.get("system") == "假定" and height.get("design_zero_abs") is not None:
        if not height.get("zero_source"):
            warnings.append("假定标高换算值已给，但未记出处；建议补「结构设计总说明」条目号")
    for check in datum.get("checks", []):
        if check.get("status") == "fail":
            blocking.append(f"基准校验未通过：{check.get('id')} {check.get('detail','')}")
    return blocking, warnings


def build_missing(
    *,
    has_geotech: bool,
    has_survey: bool,
    boreholes_with_coords: int,
    datum_blocking: list[str],
) -> list[dict]:
    missing: list[dict] = []
    if not has_geotech:
        missing.append(
            {
                "what": "电子版地勘报告",
                "why_needed": "孔口标高是原地面唯一实测来源；土石分层与地下水位决定换填量与单价档",
                "how_to_supply": "提供 PDF/Word 原件，扫描版需 OCR（精度降级并标注）",
            }
        )
    if not has_survey:
        missing.append(
            {
                "what": "GPS/RTK 或全站仪测量数据",
                "why_needed": "决定原地面建模精度，无测量点时只能趋势面拟合，场地边缘须外推",
                "how_to_supply": "导出 .dat/.csv/.txt 点文件，含点号、东坐标、北坐标、高程",
            }
        )
    if has_geotech and boreholes_with_coords < MIN_BOREHOLES:
        missing.append(
            {
                "what": "带平面坐标的钻孔（至少 3 个）",
                "why_needed": "缺坐标的孔只能用于土层分层，无法参与原地面建模",
                "how_to_supply": "补地勘报告中的「勘探点一览表」，含孔号与 X/Y",
            }
        )
    for item in datum_blocking:
        missing.append(
            {
                "what": "基准信息",
                "why_needed": item,
                "how_to_supply": "补图纸总说明的 ±0.000 绝对标高、坐标带号或测量控制点成果",
            }
        )
    return missing


def cmd_build(args: argparse.Namespace) -> int:
    warnings: list[str] = []
    assumptions: list[dict] = []

    geotech = load_json(args.geotech) if args.geotech else None
    survey = load_json(args.survey) if args.survey else None
    holes = (geotech or {}).get("boreholes", []) or []
    points = (survey or {}).get("points", []) or []
    point_count = (survey or {}).get("point_count", len(points)) or 0

    hard_holes = [h for h in holes if h.get("collar_z") is not None]
    holes_with_coords = [
        h for h in hard_holes if h.get("x") is not None and h.get("y") is not None
    ]
    coord_ids = {h.get("id") for h in holes_with_coords}
    holes_no_coords = [h for h in hard_holes if h.get("id") not in coord_ids]

    datum = {
        "crs": {
            "type": args.crs_type,
            "name": args.crs_name or "",
            "epsg": args.epsg,
            "zone": args.crs_zone,
            "with_zone_prefix": args.zone_prefix,
            "origin_note": args.crs_origin or "",
        },
        "height": {
            "system": args.height_system,
            "design_zero_abs": args.design_zero_abs,
            "zero_source": args.zero_source,
        },
        "unit": "m",
        "checks": [],
    }
    datum_blocking, datum_warnings = check_datum(datum)
    warnings.extend(datum_warnings)
    datum["checks"].append(
        {
            "id": "datum.two_surface_subtractable",
            "status": "fail" if datum_blocking else "pass",
            "detail": "；".join(datum_blocking) if datum_blocking else "两面基准一致，可相减",
        }
    )

    grading = detect_post_grading(hard_holes)
    if grading["suspected"]:
        warnings.append(
            f"疑似场地整平后才勘察：{grading['evidence'][0]}。若属实，孔口标高不能代表原始地貌"
        )
        assumptions.append(
            {
                "item": "孔口高程是否代表原始地貌",
                "value": False,
                "source": "孔口高程标准差自动检测",
                "level": "derived",
                "impact_note": "若整平后勘察而直接使用，挖方量会偏小甚至为负",
            }
        )

    loo = loo_validate(holes_with_coords)
    if loo["loo_rmse_m"] is not None:
        assumptions.append(
            {
                "item": "原地面插值误差（留孔交叉验证 RMSE）",
                "value": loo["loo_rmse_m"],
                "source": f"{loo['n']} 孔留一验证，最差残差孔 {loo['loo_outlier_id']}",
                "level": "derived",
                "impact_note": "用于替代经验误差，直接反映本场地孔间起伏",
            }
        )

    if holes_no_coords:
        warnings.append(
            f"{len(holes_no_coords)} 个孔缺平面坐标（{', '.join(str(h.get('id')) for h in holes_no_coords[:5])}），"
            "仅参与土层分层，不参与原地面建模"
        )

    if holes_with_coords and point_count == 0:
        warnings.append(
            "无测绘点：原地面仅由孔口标高趋势面拟合，场地边缘与钻孔稀疏区为外推，"
            "该区域挖填量须单独标注，不宜直接用于报价"
        )

    for pf in (survey or {}).get("source_files", []) or []:
        if pf.get("column_order_confirmed") is False:
            warnings.append(f"{pf.get('path')} 列序为自动识别，未经用户确认，需复核")
        if pf.get("zone_prefix_applied"):
            warnings.append(f"{pf.get('path')} 已剥离坐标带号前缀，需确认与图纸一致")

    grade = grade_precision(
        point_count=point_count,
        area_m2=args.area_m2,
        boreholes_with_coords=len(holes_with_coords),
        interpolated_ratio=args.interpolated_ratio,
        datum_ok=not datum_blocking,
    )
    if grade["downgraded"]:
        warnings.append(grade["downgraded"])

    has_geotech = bool(holes)
    has_survey = point_count > 0
    missing = build_missing(
        has_geotech=has_geotech,
        has_survey=has_survey,
        boreholes_with_coords=len(holes_with_coords),
        datum_blocking=datum_blocking,
    )

    if grade["level"] == "insufficient":
        status = "insufficient"
    elif datum_blocking:
        status = "insufficient"
    elif warnings or missing:
        status = "review_required"
    else:
        status = "ok"

    for w in missing:
        assumptions.append(
            {
                "item": f"缺项：{w['what']}",
                "value": None,
                "source": "缺数据清单",
                "level": "assumed",
                "impact_note": w["why_needed"],
            }
        )

    original_surface = {
        "source": "borehole" if holes_with_coords and not points else ("measured" if points else "none"),
        "method": "tin" if grade["level"] == "A" else ("trend" if holes_with_coords else "none"),
        "control_points": len(holes_with_coords) + (point_count if points else 0),
        "interpolated_ratio": args.interpolated_ratio,
        "extrapolated_area_ratio": args.extrapolated_area_ratio,
        "loo_rmse_m": loo["loo_rmse_m"],
        "loo_max_residual_m": loo["loo_max_residual_m"],
        "loo_outlier_id": loo["loo_outlier_id"],
        "assumption": "原地面由孔口标高与测绘点融合建模" if holes_with_coords or points else "无原地面数据",
    }
    if not points and holes_with_coords:
        original_surface["assumption"] += "；无测绘点，场地边缘为趋势面外推"

    contract = {
        "spec": SPEC,
        "version": "1.0.0",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "producer": {
            "skill": SKILL_NAME,
            "skill_version": SKILL_VERSION,
            "cmd": "earthwork_contract.py build",
            "python": sys.version.split()[0],
        },
        "project_key": {
            "project": args.project,
            "building": args.building or "",
            "zone": args.zone,
            "specialty": args.specialty,
            "source": "explicit",
            "review_required": status != "ok",
            "source_evidence": None,
        },
        "upstream": {
            "cad_contract": (
                {"path": args.cad_contract, "sha256": sha256_file(Path(args.cad_contract))}
                if args.cad_contract
                else None
            ),
            "geotech_report": (
                {
                    "path": args.geotech,
                    "sha256": sha256_file(Path(args.geotech)),
                    "format": args.geotech_format,
                    "parse_method": args.geotech_parse,
                    "parse_confidence": args.geotech_confidence,
                    "ocr_degraded": args.geotech_parse == "ocr",
                }
                if args.geotech
                else None
            ),
            "survey_files": (survey or {}).get("source_files", []),
        },
        "datum": datum,
        "surfaces": {
            "original": original_surface,
            "design": {
                "source": "drawing",
                "method": "none",
                "ref": args.design_ref,
                "assumption": "设计面待由 cad-file-reader 契约补齐（基底/场平标高）",
            },
        },
        "geotech": (
            {
                "boreholes": hard_holes,
                "groundwater": (geotech or {}).get("groundwater"),
                "site_history": {
                    "description": ((geotech or {}).get("site_history") or {}).get("description", ""),
                    "survey_date": ((geotech or {}).get("site_history") or {}).get("survey_date"),
                    "post_grading_suspected": grading["suspected"],
                    "post_grading_evidence": grading["evidence"],
                    "collar_z_std": grading["std"],
                },
            }
            if geotech
            else None
        ),
        "survey": (
            {
                "source_type": (survey or {}).get("source_type", "unknown"),
                "point_count": point_count,
                "density_per_100m2": grade["density"],
                "coverage_note": args.coverage_note or "",
                "points": [],
                "points_file": (
                    {
                        "path": args.survey,
                        "count": point_count,
                        "sha256": sha256_file(Path(args.survey)),
                    }
                    if args.survey
                    else None
                ),
            }
            if survey
            else None
        ),
        "precision_level": {
            "level": grade["level"],
            "basis": grade["basis"],
            "expected_error_pct": grade["err"],
            "final_quantity": grade["level"] == "A" and not datum_blocking,
        },
        "assumption_log": assumptions,
        "review": {
            "status": status,
            "blocking": datum_blocking,
            "warnings": warnings,
            "missing": missing,
        },
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(contract, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"契约已生成：{out}")
    print(f"精度档位：{grade['level']}（{grade['basis']}）")
    if grade["err"]:
        print(f"经验误差带：±{grade['err'][0]}~{grade['err'][1]}%")
    print(f"原地面：{original_surface['source']} / {original_surface['method']} / "
          f"控制点 {original_surface['control_points']}")
    if loo["loo_rmse_m"] is not None:
        print(f"留孔验证 RMSE：{loo['loo_rmse_m']}m（最差孔 {loo['loo_outlier_id']} {loo['loo_max_residual_m']}m）")
    print(f"final_quantity：{contract['precision_level']['final_quantity']}")
    print(f"状态：{status}")
    for b in datum_blocking:
        print(f"  [阻断] {b}")
    for w in warnings:
        print(f"  [警告] {w}")
    for m in missing:
        if any(m["why_needed"] == b for b in datum_blocking):
            continue  # 阻断项已单独打印，不重复列
        print(f"  [缺数据] {m['what']} —— {m['why_needed']}")

    # 基准缺失属于「配置可修」，优先于数据不足报出，便于定位
    if datum_blocking:
        return EXIT_BAD_CONTRACT
    if status == "insufficient":
        print("\n本契约不足以出量：请补上述缺数据项后重跑。")
        return EXIT_INSUFFICIENT
    return EXIT_OK


def validate_rules(c: dict) -> tuple[list[str], list[str], list[dict]]:
    blocking: list[str] = []
    warnings: list[str] = []
    missing: list[dict] = []

    for key in ("spec", "datum", "surfaces", "precision_level", "review"):
        if key not in c:
            blocking.append(f"契约缺字段：{key}")
    if blocking:
        return blocking, warnings, missing

    if c["spec"] != SPEC:
        blocking.append(f"契约 spec 不符：{c['spec']}（应为 {SPEC}）")

    datum = c["datum"]
    if datum.get("unit") != "m":
        blocking.append("单位必须为 m")
    d_block, d_warn = check_datum(datum)
    blocking.extend(d_block)
    warnings.extend(d_warn)

    for name in ("original", "design"):
        s = c["surfaces"].get(name)
        if not s:
            blocking.append(f"缺 {name} 面")
            continue
        if name == "original" and s.get("source") == "assumed":
            warnings.append("原地面标签为 assumed：该量只能用于方案比选，不可作为报价依据")
        if name == "original" and s.get("method") == "flat":
            blocking.append("原地面被当作平面（method=flat）：等价于假设挖填为零，禁止出量")
        ratio = s.get("interpolated_ratio")
        if ratio is not None and ratio > INTERP_RATIO_LIMIT:
            warnings.append(
                f"{name} 面内插点占比 {ratio:.0%} 超过 {INTERP_RATIO_LIMIT:.0%}，精度应降档"
            )
        era = s.get("extrapolated_area_ratio")
        if era is not None and era > EXTRAPOLATED_LIMIT:
            warnings.append(
                f"{name} 面外推面积占比 {era:.0%} 超过 {EXTRAPOLATED_LIMIT:.0%}，边缘量须单独标注"
            )

    level = c["precision_level"].get("level")
    if level == "insufficient":
        missing.append(
            {
                "what": "原地面数据（测绘点或地勘孔口标高）",
                "why_needed": "无原地面则挖方量无从谈起",
                "how_to_supply": "提供 GPS/RTK 点文件或含孔口坐标高程的地勘报告",
            }
        )
    expected = {"A": (2, 3), "B": (5, 10), "C": (15, 25)}.get(level)
    band = c["precision_level"].get("expected_error_pct")
    if expected and band and (band[0] < expected[0] or band[1] > expected[1]):
        warnings.append(
            f"声明的误差带 {band} 宽于 {level} 档经验区间 {list(expected)}，可能存在过度承诺"
        )

    geo = c.get("geotech")
    if geo:
        hist = geo.get("site_history") or {}
        if hist.get("post_grading_suspected"):
            warnings.append("疑似整平后勘察：孔口标高可能不代表原始地貌，需人工确认")
        holes = geo.get("boreholes") or []
        no_coords = [h for h in holes if h.get("x") is None or h.get("y") is None]
        if no_coords and level in ("A", "B"):
            warnings.append(
                f"{len(no_coords)} 个钻孔缺坐标，已从建模中剔除；确认是否影响场地边缘覆盖"
            )
        for h in holes:
            for st in (h.get("strata") or []):
                if st.get("soil_class") == "未分类":
                    warnings.append(f"孔 {h.get('id')} 存在未分类土层，土石比与换填量不可定")
                    break

    if c["surfaces"].get("design", {}).get("method") == "none":
        warnings.append("设计面未接入：需 cad-file-reader 契约提供基底/场平标高后才能出挖填量")

    for pf in (c.get("upstream") or {}).get("survey_files") or []:
        if pf.get("column_order_confirmed") is False:
            warnings.append(
                f"{pf.get('path')} 列序为自动识别未经确认，坐标可能东、北颠倒"
            )
        if pf.get("zone_prefix_applied"):
            warnings.append(f"{pf.get('path')} 已剥离坐标带号，需与图纸坐标核对")

    final = c["precision_level"].get("final_quantity")
    if final and (blocking or level != "A"):
        blocking.append("final_quantity=true 与精度档位或阻断项矛盾：仅 A 档且基准全通过才允许")
    if level in ("B", "C") and final:
        blocking.append(f"{level} 档不得置 final_quantity=true")

    return blocking, warnings, missing


def cmd_validate(args: argparse.Namespace) -> int:
    c = load_json(args.contract)
    blocking, warnings, missing = validate_rules(c)
    level = c.get("precision_level", {}).get("level")
    if blocking:
        status = "invalid"
    elif level == "insufficient":
        status = "insufficient"
    elif warnings or missing:
        status = "review"
    else:
        status = "ok"

    if args.json:
        print(
            json.dumps(
                {"status": status, "blocking": blocking, "warnings": warnings, "missing": missing},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"契约：{args.contract}")
        print(f"结论：{status}")
        for b in blocking:
            print(f"  [阻断] {b}")
        for w in warnings:
            print(f"  [警告] {w}")
        for m in missing:
            print(f"  [缺数据] {m['what']}")

    if blocking:
        return EXIT_BAD_CONTRACT
    if c.get("precision_level", {}).get("level") == "insufficient":
        return EXIT_INSUFFICIENT
    return EXIT_OK


def main() -> int:
    parser = argparse.ArgumentParser(description="土方算量输入契约生成与校验")
    sub = parser.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="从测绘点与地勘生成契约")
    b.add_argument("--out", required=True)
    b.add_argument("--project", required=True)
    b.add_argument("--zone", default="全场")
    b.add_argument("--building", default="")
    b.add_argument(
        "--specialty",
        default="土建",
        choices=["土建", "市政", "园林", "新能源", "水利", "通用"],
    )
    b.add_argument("--geotech", help="地勘结构化 JSON（孔位四元组 + 分层）")
    b.add_argument("--geotech-format", default="pdf-text",
                   choices=["pdf-text", "pdf-scan", "docx", "xlsx", "manual"])
    b.add_argument("--geotech-parse", default="text",
                   choices=["text", "ocr", "manual", "mixed"])
    b.add_argument("--geotech-confidence", type=float, default=None)
    b.add_argument("--survey", help="survey_ingest.py 产出的统一点位 JSON")
    b.add_argument("--cad-contract", help="cad-file-reader 契约路径（引用不内嵌）")
    b.add_argument("--design-ref", default="待补：竖向设计图/结构总说明")
    b.add_argument("--area-m2", type=float, default=None, help="计算区域面积，用于点位密度")
    b.add_argument("--interpolated-ratio", type=float, default=None)
    b.add_argument("--extrapolated-area-ratio", type=float, default=None)
    b.add_argument("--coverage-note", default="")
    b.add_argument("--crs-type", default="projected",
                   choices=["projected", "local", "unknown"])
    b.add_argument("--crs-name", default="")
    b.add_argument("--epsg", type=int, default=None)
    b.add_argument("--crs-zone", type=int, default=None, help="3度带/6度带带号")
    b.add_argument("--zone-prefix", dest="zone_prefix", action="store_true",
                   help="坐标含带号前缀")
    b.add_argument("--no-zone-prefix", dest="zone_prefix", action="store_false")
    b.set_defaults(zone_prefix=None)
    b.add_argument("--crs-origin", default="")
    b.add_argument("--height-system", default="1985国家高程",
                   choices=["1985国家高程", "1956黄海高程", "假定", "未知"])
    b.add_argument("--design-zero-abs", type=float, default=None,
                   help="设计 ±0.000 对应绝对标高")
    b.add_argument("--zero-source", default=None, help="该换算值的原文出处")
    b.set_defaults(func=cmd_build)

    v = sub.add_parser("validate", help="校验已有契约")
    v.add_argument("contract")
    v.add_argument("--json", action="store_true")
    v.set_defaults(func=cmd_validate)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
