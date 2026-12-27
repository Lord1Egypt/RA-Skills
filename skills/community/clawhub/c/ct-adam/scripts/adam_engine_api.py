#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ct-adam 原生引擎单入口（V2 /run 方言 A 调用）。

设计纪律：
  - 只复用 ct-adam 自身 scripts/ 与 references/，不读取任何 外部镜像目录；
  - 入参沿用工作台现有 action/params 形态（无新协议）；
  - 出错明确 status=error，不伪造空结果、不静默降级。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from typing import Any, Dict

_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
_SKILL = os.path.dirname(_SCRIPTS)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import adam_build  # noqa: E402
import define_xml  # noqa: E402
import p21_check  # noqa: E402

_RULES = os.path.join(_SKILL, "references", "pinnacle21_validation_rules", "ADaM.json")
_DEF_RULES = os.path.join(_SKILL, "references", "pinnacle21_validation_rules", "Define-XML.json")

ACTIONS = (
    "adam_validate", "adam_define_lint", "adam_variable_info",
    "adam_list_datasets", "adam_study_report", "adam_dataset_preview",
    "adam_sas2r_migrate",
)
_MARKETS = ("all", "fda", "pmda", "nmpa")
_DS_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{1,24}$")
_MAX_DATASETS = 24
_MAX_INLINE_BYTES = 4 * 1024 * 1024
_MAX_TOTAL_BYTES = 8 * 1024 * 1024
_MAX_DEFINE_BYTES = 2 * 1024 * 1024
#: 二进制 SAS 数据集扩展名（与 dataset_viewer / p21_check 同口径）
_BINARY_EXT = (".xpt", ".v8xpt", ".sas7bdat")


def _err(reason: str) -> Dict[str, Any]:
    return {"status": "error", "error": reason}


def _import_dataset_viewer():
    """临时把本引擎 scripts/ 挂入 sys.path 加载共享件 dataset_viewer，用后恢复。

    背景：V2 后端 native_engines 加载本模块后会恢复 sys.path，函数内直接
    import dataset_viewer 会 ImportError（ct-base §21 外部端契约）。
    """
    _d = os.path.dirname(os.path.abspath(__file__))
    added = _d not in sys.path
    if added:
        sys.path.insert(0, _d)
    try:
        import dataset_viewer as dv
    finally:
        if added:
            try:
                sys.path.remove(_d)
            except ValueError:
                pass
    return dv


def _write_inline_datasets(datasets_in: dict, tmpdir: str) -> Dict[str, str]:
    if not isinstance(datasets_in, dict) or not datasets_in:
        raise ValueError("datasets 缺失或为空（需 {数据集名: CSV 文本}；"
                         "二进制 .xpt/.sas7bdat 请用 files=[{name,b64}]）")
    if len(datasets_in) > _MAX_DATASETS:
        raise ValueError("数据集数量超限（>%d）" % _MAX_DATASETS)
    written, total = {}, 0
    for key, text in datasets_in.items():
        if not isinstance(key, str) or not _DS_KEY_RE.match(key):
            raise ValueError("数据集名含非法字符: %r" % (key,))
        if not isinstance(text, str) or not text.strip():
            raise ValueError("数据集 %s 内容为空" % key)
        n = len(text.encode("utf-8"))
        if n > _MAX_INLINE_BYTES:
            raise ValueError("数据集 %s 超体积上限" % key)
        total += n
        if total > _MAX_TOTAL_BYTES:
            raise ValueError("数据集总体积超限")
        path = os.path.join(tmpdir, key + ".csv")
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        written[key.upper()] = path
    return written


def _write_binary_datasets(files_in: list, tmpdir: str) -> Dict[str, str]:
    """files=[{name,b64}] → 落盘为 <DS>.<ext>，返回 {DS: path}。

    外部端/Web 二进制通道（§21 dataset_viewer）：base64 原始字节按扩展名落盘，
    交 p21_check.load_datasets_dir 统一读取（CSV 与二进制同入口）。
    缺共享件 / pyreadstat 时 fail-closed 抛 RuntimeError，不静默降级。
    """
    import base64 as _b64
    if not isinstance(files_in, list) or not files_in:
        raise ValueError("缺少 files（需 [{name, b64}|{name, csv}]）")
    try:
        dv = _import_dataset_viewer()
    except ImportError:
        raise RuntimeError(
            "二进制数据集读取需要 ct-base 共享件 dataset_viewer.py"
            "（应随发布注入本目录）；缺失请检查技能包完整性。")
    if len(files_in) > _MAX_DATASETS:
        raise ValueError("数据集数量超限（>%d）" % _MAX_DATASETS)
    written, total = {}, 0
    for item in files_in:
        if not isinstance(item, dict):
            continue
        name = os.path.basename(str(item.get("name") or ""))
        ext = os.path.splitext(name)[1].lower()
        if ext not in _BINARY_EXT:
            raise ValueError("不支持的文件类型：%s（仅 %s）"
                             % (name or "(空)", "/".join(_BINARY_EXT)))
        b64 = str(item.get("b64") or "")
        if not b64:
            raise ValueError("数据集 %s 缺少 b64 载荷" % name)
        try:
            raw = _b64.b64decode(dv._strip_b64_prefix(b64))
        except Exception as exc:  # noqa: BLE001
            raise ValueError("数据集 %s base64 解码失败：%s"
                             % (name, type(exc).__name__))
        if not raw:
            raise ValueError("数据集 %s 为空" % name)
        n = len(raw)
        if n > _MAX_INLINE_BYTES:
            raise ValueError("数据集 %s 超体积上限" % name)
        total += n
        if total > _MAX_TOTAL_BYTES:
            raise ValueError("数据集总体积超限")
        ds = p21_check._ds_name_from_file(name)
        if not _DS_KEY_RE.match(ds):
            raise ValueError("数据集名含非法字符: %r" % (name,))
        path = os.path.join(tmpdir, ds + ext)
        with open(path, "wb") as fh:
            fh.write(raw)
        if ds in written:
            raise ValueError("数据集 %s 重复定义（%s）" % (ds, name))
        written[ds] = path
    if not written:
        raise ValueError("没有可解析的二进制数据集")
    return written


def _dataset_catalog() -> list:
    """数据集目录由 adam_build.DATASET_FIELDS 真源生成（不复制镜像文档）。"""
    out = []
    for code, fields in (adam_build.DATASET_FIELDS or {}).items():
        names = []
        for f in (fields or []):
            names.append(f.get("name") if isinstance(f, dict) else str(f))
        names = [n for n in names if n]
        out.append({"code": str(code).upper(), "name": str(code),
                    "structure": "BDS" if str(code).upper() not in ("ADSL", "ADAE") else "ADaM",
                    "variables": names, "variable_count": len(names)})
    return out


def _load_rules(path: str) -> list:
    if not os.path.isfile(path):
        raise ValueError("规则快照缺失（部署包不完整）")
    rules = p21_check.load_rules(path)
    if not rules:
        raise ValueError("规则库为空")
    return rules


def adam_validate(params: dict) -> Dict[str, Any]:
    tmpdir = tempfile.mkdtemp(prefix="adamval_")
    try:
        files_in = params.get("files")
        if isinstance(files_in, list) and files_in:
            _write_binary_datasets(files_in, tmpdir)
        else:
            _write_inline_datasets(params.get("datasets"), tmpdir)
        datasets = p21_check.load_datasets_dir(tmpdir)
        if not datasets:
            return _err("未读取到任何数据集（CSV 需含表头行）")
        only = params.get("only")
        if isinstance(only, list) and only:
            keep = {str(d).upper() for d in only}
            datasets = {k: v for k, v in datasets.items() if k in keep}
            if not datasets:
                return _err("only 过滤后无匹配数据集")
        market = str(params.get("market") or "all").lower()
        if market not in _MARKETS:
            return _err("未知 market（可选 %s）" % "/".join(_MARKETS))
        rules = _load_rules(_RULES)
        findings, coverage = p21_check.run_checks(datasets, rules, market)
        score, grade, grade_label, by_sev, capped = p21_check.fitness_score(findings)
        return {
            "status": "ok", "findings": findings, "coverage": coverage,
            "fitness": {"score": score, "grade": grade, "grade_label": grade_label,
                        "by_sev": by_sev, "capped": capped},
            "gate": "blocked" if by_sev.get("Reject", 0) > 0 else "clear",
            "meta": {
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "market": market, "rule_source": p21_check.RULE_SOURCE,
                "rule_snapshot_date": p21_check.RULE_SNAPSHOT_DATE,
                "datasets_checked": sorted(datasets.keys()),
            },
        }
    except ValueError as e:
        return _err(str(e))
    except Exception:  # noqa: BLE001
        return _err("校验执行失败")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def adam_define_lint(params: dict) -> Dict[str, Any]:
    text = params.get("define_xml")
    if not isinstance(text, str) or not text.strip():
        return _err("define_xml 缺失或为空")
    if len(text.encode("utf-8")) > _MAX_DEFINE_BYTES:
        return _err("define_xml 超体积上限")
    tmpdir = tempfile.mkdtemp(prefix="adamdef_")
    try:
        path = os.path.join(tmpdir, "define.xml")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        rules = define_xml.load_def_rules(_DEF_RULES)
        findings, coverage = define_xml.check_define_xml(path, rules)
        return {"status": "ok", "findings": findings, "coverage": coverage,
                "meta": {"rule_source": "ct-adam Define T1 自校验",
                         "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}}
    except Exception:  # noqa: BLE001
        return _err("Define 校验执行失败")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def adam_variable_info(params: dict) -> Dict[str, Any]:
    code = str(params.get("dataset") or "").strip().upper()
    for ds in _dataset_catalog():
        if ds["code"] == code:
            return {"status": "ok", "dataset": code, **ds}
    return _err("未知数据集: %s" % (code or "(empty)"))


def adam_list_datasets(params: dict) -> Dict[str, Any]:
    items = _dataset_catalog()
    return {"status": "ok", "datasets": items, "total": len(items)}


def adam_dataset_preview(params: dict) -> Dict[str, Any]:
    """核对视图（§21 dataset_viewer 六条语义纪律）：二进制 .xpt/.sas7bdat 内存直读。

    入参：files=[{name, b64}|{name, csv}]；可选 where / cols / limit / raw_values / encoding。
    出参：views[] 与 dataset_payload 同构 {meta, columns, rows, missing_counts[, raw_rows]}。
    """
    files_in = params.get("files")
    if not isinstance(files_in, list) or not files_in:
        return _err("缺少 files（需 [{name, b64}|{name, csv}]）")
    try:
        dv = _import_dataset_viewer()
    except ImportError:
        return _err("核对视图需要 ct-base 共享件 dataset_viewer.py（技能包不完整）")
    views = []
    for item in files_in:
        if not isinstance(item, dict):
            continue
        name = os.path.basename(str(item.get("name") or ""))
        b64 = str(item.get("b64") or "")
        csv_text = item.get("csv")
        if not b64 and csv_text is None:
            return _err("数据集 %s 缺少 b64 或 csv 载荷" % (name or "(空)"))
        raw_payload = b64 if b64 else str(csv_text).encode("utf-8")
        try:
            view = dv.dataset_payload(
                raw_payload, name,
                encoding=str(params.get("encoding") or "auto"),
                where=params.get("where"),
                cols=([c.strip() for c in str(params["cols"]).split(",")]
                      if params.get("cols") else None),
                limit=int(params.get("limit") or 100),
                raw_values=bool(params.get("raw_values")),
                user_missing=True)
        except ValueError as exc:
            return _err("%s：%s" % (name or "(空)", str(exc)[:200]))
        except Exception as exc:  # noqa: BLE001
            return _err("%s 读取失败：%s: %s"
                        % (name or "(空)", type(exc).__name__, str(exc)[:160]))
        views.append({'name': name, 'payload': view})
    if not views:
        return _err("没有可解析的二进制数据集")
    return {"status": "ok", "action": "adam_dataset_preview",
            "engine": "adam-native", "views": views,
            "summary": {"n_datasets": len(views),
                        "rows": sum(int(v["payload"]["meta"].get("row_count") or 0)
                                    for v in views)}}


def adam_study_report(params: dict) -> Dict[str, Any]:
    """研究级验收摘要：复用 adam_validate + 本地数据集目录，不做二次引擎。"""
    r = adam_validate(params)
    if r.get("status") != "ok":
        return r
    return {
        "status": "ok",
        "summary": {
            "datasets_checked": r["meta"]["datasets_checked"],
            "fitness": r["fitness"], "gate": r["gate"],
            "coverage": r["coverage"],
        },
        "findings": r["findings"],
        "meta": r["meta"],
    }



def adam_sas2r_migrate(params: dict) -> Dict[str, Any]:
    """SAS 来源 -> ct-sas2r 枢纽翻译（迁移契约的服务端入口）。

    按 ct-base §6.2.1：本函数是服务端原生引擎 action，由 V2 `/run` 分发调用；
    工作台前端只发 V2 五键信封，不直调本函数、不直调桥接脚本。
    桥接脚本是枢纽单一真源的 CLI 包装，服务端 subprocess 调用它不违反规范
    （规范禁的是「客户端工作台进程内直调 scripts/」）。
    """
    unit = params.get("unit")
    benchmark = params.get("benchmark")
    units = params.get("units")
    bridge_args: list[str] = []
    if isinstance(units, list) and units:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                        encoding="utf-8") as fh:
            for u in units:
                if str(u).strip():
                    fh.write(str(u).rstrip("\n") + "\n")
            units_file = fh.name
        try:
            bridge_args = ["--units-file", units_file]
            return _call_bridge(bridge_args)
        finally:
            try:
                os.unlink(units_file)
            except OSError:
                pass
    if isinstance(benchmark, str) and benchmark.strip():
        bridge_args = ["--benchmark", benchmark.strip()]
    elif isinstance(unit, str) and unit.strip():
        bridge_args = ["--unit", unit.strip()]
    else:
        return _err("需提供 unit / benchmark / units 之一")
    return _call_bridge(bridge_args)


def _call_bridge(bridge_args: list[str]) -> Dict[str, Any]:
    """调用 ct-sas2r 桥接 CLI，返回其 JSON；失败显式 error，不伪造。"""
    py = sys.executable
    skills_root = os.path.dirname(_SKILL)
    bridge = os.path.join(skills_root, "ct-sas2r", "scripts", "sas2r_bridge.py")
    if not os.path.isfile(bridge):
        bridge = os.path.join(os.path.expanduser("~"), ".workbuddy", "skills",
                              "ct-sas2r", "scripts", "sas2r_bridge.py")
    if not os.path.isfile(bridge):
        return _err("ct-sas2r 桥接脚本不可用（设置 CT_SAS2R_ROOT 或安装 ct-sas2r）")
    env = dict(os.environ)
    env["CT_PYBACKEND_ROOT"] = os.path.join(skills_root, "ct-py-backend")
    try:
        cp = subprocess.run([py, bridge] + bridge_args, capture_output=True,
                            text=True, timeout=180, env=env)
    except subprocess.TimeoutExpired:
        return _err("桥接调用超时（180s）")
    except Exception as exc:  # noqa: BLE001
        return _err("桥接调用失败：%s: %s" % (type(exc).__name__, exc))
    if cp.returncode != 0:
        return _err("桥接退出码 %d：%s" % (cp.returncode, cp.stderr[-300:]))
    try:
        payload = json.loads(cp.stdout)
    except Exception as exc:  # noqa: BLE001
        return _err("桥接返回非 JSON：%s" % exc)
    if isinstance(payload, dict):
        payload.setdefault("engine_source", "hub-bridge")
        payload.setdefault("bridge", "ct-sas2r/scripts/sas2r_bridge.py")
    return payload


_DISPATCH = {
    "adam_validate": adam_validate,
    "adam_define_lint": adam_define_lint,
    "adam_variable_info": adam_variable_info,
    "adam_list_datasets": adam_list_datasets,
    "adam_study_report": adam_study_report,
    "adam_dataset_preview": adam_dataset_preview,
    "adam_sas2r_migrate": adam_sas2r_migrate,
}

def run_envelope(envelope: dict) -> Dict[str, Any]:
    if not isinstance(envelope, dict):
        return _err("信封应为 JSON 对象")
    action = str(envelope.get("action") or "")
    if action not in _DISPATCH:
        return _err("未知 action：%s" % action)
    params = envelope.get("params") or {}
    if not isinstance(params, dict):
        return _err("params 应为对象")
    try:
        result = _DISPATCH[action](params)
    except ValueError as exc:
        return _err(str(exc))
    except RuntimeError as exc:
        return _err(str(exc))
    except Exception:  # noqa: BLE001
        return _err("引擎内部错误")
    if isinstance(result, dict):
        result.setdefault("engine", "adam-native")
        result.setdefault("engine_version", "0.9.9")
    return result


if __name__ == "__main__":
    import json
    json.dump(run_envelope(json.load(sys.stdin)), sys.stdout, ensure_ascii=False, indent=2)
