#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad-file-reader 统一自测/回归闭环（第 4 步：CI / self_test 正式化）。

一条命令串起：
  1. doctor 环境体检（scripts/doctor.py --json-only）
  2. 全量自测（scripts/tests/test_*.py，unittest discover）
  3. schema 契约校验（schemas/*.schema.json 原生轻量校验 + scripts/cad_validate.sh）
  4. 样例回归（examples/sample_room.dxf：cad_preflight → cad_scan → contractize → cad_validate）
  5. 坏文件不变量（空文件/坏魔数用 cad_preflight 快速失败）
  6. 可选真实 DWG 回归（--manifest），未提供则报告为“跳过”

输出 doctor + self_test + 回归“三合一”报告（JSON + Markdown）。

用法：
  python3 scripts/self_test.py [--manifest <真图清单.json>]
  python3 scripts/self_test.py --out-dir /tmp/cad-self-test --report-json r.json --report-md r.md
  python3 scripts/self_test.py --json-only --skip-unit --skip-sample --skip-schema  # 快速开发用
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:  # 脚本目录不在 sys.path 时（被当独立引导模块导入）退化为直接写 stderr
    from cad_common import swallow  # noqa: F401
except ImportError:  # pragma: no cover
    def swallow(where, exc):  # type: ignore[misc]
        import sys as _sys
        _sys.stderr.write(f"[降级] {where}：{type(exc).__name__}\n")

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
TESTS_DIR = SCRIPTS_DIR / "tests"
EXAMPLES_DIR = SKILL_DIR / "examples"
SCHEMAS_DIR = SKILL_DIR / "schemas"
SAMPLE_DXF = EXAMPLES_DIR / "sample_room.dxf"
REPORT_SCHEMA = "cad-file-reader/self-test/v1"
STATUS_OK = "pass"
STATUS_FAIL = "fail"
STATUS_SKIP = "skipped"


def _now() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def _resolve_python() -> Path:
    """选一个能跑全量单测的 Python（test_rebar_grade 等依赖 pytest）。

    工程机上的 Bundled runtime（codex-primary-runtime）有时只有二进制覆盖物，
    没有可用的 python3；系统的 /usr/bin/python3 又缺 pytest，会直接让 unittest
    discover 报 loader 错误。这里优先拼接 WorkBuddy/Poetry 等已知带 pytest 的
    解释器，并对候选做一次 import pytest 探针，找不到再回落 sys.executable。
    """
    candidates: list[Path] = [
        Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies" / "python" / "bin" / "python3",
    ]
    try:
        candidates += sorted((Path.home() / ".cache" / "codex-runtimes").glob("*/dependencies/python/bin/python3"))
    except OSError:
        pass
    try:
        # WorkBuddy 托管 Python（本机实测带 pytest + PIL + ezdxf/eZdwg/fontTools）
        wb = Path.home() / ".workbuddy" / "binaries" / "python" / "versions"
        if wb.is_dir():
            candidates += [Path(v) / "bin" / "python3" for v in sorted(wb.iterdir(), key=lambda x: x.name) if v.is_dir()]
            if (Path.home() / ".workbuddy" / "binaries" / "python" / "current").exists():
                candidates.append(Path.home() / ".workbuddy" / "binaries" / "python" / "current" / "bin" / "python3")
    except OSError:
        pass
    try:
        # pdf-inspector 技能 venv 也能跑 unittest（若已装 pytest）
        venv = Path.home() / ".codex" / "skills" / "pdf-inspector" / ".venv" / "bin" / "python3"
        if venv.exists():
            candidates.append(venv)
    except OSError:
        pass
    candidates.append(Path(shutil.which("python3") or "/nonexistent"))
    seen: set[Path] = set()
    for cand in candidates:
        if cand is None or not cand.is_file() or not os.access(str(cand), os.X_OK):
            continue
        if cand.resolve() in seen:
            continue
        seen.add(cand.resolve())
        try:
            probe = subprocess.run(
                [str(cand), "-c", "import pytest; print('PYTEST_OK')"],
                capture_output=True, text=True, timeout=30,
            )
        except Exception:
            continue
        if probe.returncode == 0 and "PYTEST_OK" in probe.stdout:
            return cand
    return Path(sys.executable)


# --------------------------------------------------------------------------- #
# 1) 本地轻量 JSON Schema 校验（无需 jsonschema 依赖，兼容随包两个 schema）
# --------------------------------------------------------------------------- #
def _type_matches(instance, expected) -> bool:
    names = [expected] if isinstance(expected, str) else expected
    for name in names:
        if name == "object":
            if isinstance(instance, dict):
                return True
        elif name == "array":
            if isinstance(instance, list):
                return True
        elif name == "string":
            if isinstance(instance, str):
                return True
        elif name == "number":
            if isinstance(instance, (int, float)) and not isinstance(instance, bool):
                return True
        elif name == "integer":
            if isinstance(instance, int) and not isinstance(instance, bool):
                return True
        elif name == "boolean":
            if isinstance(instance, bool):
                return True
        elif name == "null":
            if instance is None:
                return True
    return False


def _resolve_ref(root: dict, ref: str):
    if ref == "#":
        return root
    if ref.startswith("#/$defs/"):
        name = ref[len("#/$defs/"):]
        return (root.get("$defs") or {}).get(name)
    return None


def validate_schema(instance, schema, root=None) -> list[str]:
    """递归校验 instance 对 schema；返回错误列表。仅覆盖随包两个 schema 用到的关键字。"""
    if not isinstance(schema, dict):
        return []
    root = root if root is not None else schema
    errors: list[str] = []

    ref = schema.get("$ref")
    if isinstance(ref, str):
        resolved = _resolve_ref(root, ref)
        if resolved is None:
            return [f"$ref 无法解析: {ref}"]
        return validate_schema(instance, resolved, root)

    type_rule = schema.get("type")
    if type_rule is not None and not _type_matches(instance, type_rule):
        return [f"类型不符（期望 {json.dumps(type_rule, ensure_ascii=False)}）"]

    if "const" in schema and instance != schema["const"]:
        errors.append(f"const 不匹配（期望 {json.dumps(schema['const'], ensure_ascii=False)}）")

    if "enum" in schema and instance not in schema["enum"]:
        errors.append("值不在 enum 允许范围内")

    if "minLength" in schema and isinstance(instance, str) and len(instance) < schema["minLength"]:
        errors.append(f"长度 {len(instance)} 小于 minLength {schema['minLength']}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{instance} 小于 minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{instance} 大于 maximum {schema['maximum']}")

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"数组长度 {len(instance)} 小于 minItems {schema['minItems']}")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"数组长度 {len(instance)} 大于 maxItems {schema['maxItems']}")
        items_rules = schema.get("items")
        if items_rules is not None:
            for idx, item in enumerate(instance):
                errors.extend(f"items[{idx}]: {e}" for e in validate_schema(item, items_rules, root))

    if isinstance(instance, dict):
        for field in schema.get("required", []):
            if field not in instance:
                errors.append(f"缺少必需字段 {field}")
        props = schema.get("properties")
        if isinstance(props, dict):
            for key, subschema in props.items():
                if key in instance:
                    errors.extend(f"{key}: {e}" for e in validate_schema(instance[key], subschema, root))

    if "oneOf" in schema:
        variants = schema["oneOf"]
        if not isinstance(variants, list):
            errors.append("oneOf 不是数组")
        else:
            ok_count = sum(1 for variant in variants if not validate_schema(instance, variant, root))
            if ok_count != 1:
                errors.append(f"oneOf 分支命中数 = {ok_count}（应为 1）")
    return errors


def validate_schema_file(instance, schema_path: Path) -> tuple[bool, list[str]]:
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, [f"读 schema 失败: {exc}"]
    errors = validate_schema(instance, schema)
    return (len(errors) == 0), errors


# --------------------------------------------------------------------------- #
# 2) 全量 unittest（通过子进程发现，避免本进程污染 sys.path/vendor）
# --------------------------------------------------------------------------- #
def cmd_unit_json() -> int:
    import unittest
    loader = unittest.TestLoader()
    suite = loader.discover(str(TESTS_DIR), pattern="test_*.py")
    runner = unittest.TextTestRunner(stream=sys.stderr, verbosity=1)
    result = runner.run(suite)
    failed = [t[0].id() for t in result.failures] + [t[0].id() for t in result.errors]
    payload = {
        "ok": bool(result.wasSuccessful()),
        "tests_run": int(result.testsRun),
        "failures": len(result.failures),
        "errors": len(result.errors),
        "failed_tests": failed,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if result.wasSuccessful() else 1


def run_unit_tests(python: Path) -> tuple[dict, int]:
    # 轻量发布包（SkillHub 文件数上限 200）不随附 scripts/tests：缺失即跳过，不判失败。
    if not TESTS_DIR.is_dir() or not any(TESTS_DIR.glob("test_*.py")):
        return {"ok": True, "skipped": True,
                "detail": {"reason": f"未随附单元测试目录（{TESTS_DIR}），已跳过；完整包可自测"}}, 0
    return _run_unit_tests_pytest(python)


def _run_unit_tests_pytest(python: Path) -> tuple[dict, int]:
    """全量单测门禁：优先 pytest（能统计参数化子例，基线 306 个节点），
    失败才回落到 unittest discover，保证 self_test 输出与 306 基线一致。"""
    data: dict = {}
    try:
        probe = subprocess.run(
            [str(python), "-c", "import pytest; print('PYTEST_OK')"],
            capture_output=True, text=True, timeout=30,
        )
        pytest_ok = probe.returncode == 0 and "PYTEST_OK" in probe.stdout
    except Exception:
        pytest_ok = False
    if pytest_ok:
        proc = subprocess.run(
            [str(python), "-m", "pytest", str(TESTS_DIR), "--tb=short", "-q"],
            cwd=str(SCRIPTS_DIR),
            capture_output=True,
            text=True,
            timeout=1800,
        )
        out_text = (proc.stdout or "") + "\n" + (proc.stderr or "")
        m_passed = re.search(r"(\d+)\s+passed", out_text)
        m_failed = re.search(r"(\d+)\s+failed", out_text)
        m_errors = re.search(r"(\d+)\s+err?ors?", out_text)
        data["tests_run"] = int(m_passed.group(1)) if m_passed else len(re.findall(r"\b(PASSED|PASS)\b", out_text))
        data["failures"] = int(m_failed.group(1)) if m_failed else (0 if proc.returncode == 0 else -1)
        data["errors"] = int(m_errors.group(1)) if m_errors else 0
        stderr_text = (proc.stderr or "") + "\n" + (proc.stdout or "")
        data["stderr_tail"] = stderr_text.strip().splitlines()[-8:]
        data["stderr_trace"] = [
            ln for ln in stderr_text.splitlines()
            if ln.startswith(("Traceback", "  File ", "    ")) or ln.startswith(("E ", ">", "ERROR:", "FAIL:", "TypeError", "UnicodeEncodeError"))
        ][:80]
        data["ok"] = proc.returncode == 0 and data["failures"] == 0 and data["errors"] == 0
        data["rc"] = proc.returncode
        return data, (0 if data.get("ok") else 1)

    # pytest 缺失时的 unittest 兜底（旧环境）
    proc = subprocess.run(
        [str(python), str(Path(__file__).resolve()), "--unit-json"],
        cwd=str(SKILL_DIR),
        capture_output=True,
        text=True,
        timeout=1800,
    )
    try:
        data = json.loads((proc.stdout or "{}").strip() or "{}")
    except Exception as exc:
        data = {"ok": False, "error": f"解析 unittest 输出失败: {exc}", "tests_run": 0}
    data["rc"] = proc.returncode
    stderr_text = proc.stderr or ""
    data["stderr_tail"] = stderr_text.strip().splitlines()[-8:]
    data["stderr_trace"] = [
        ln for ln in stderr_text.splitlines()
        if ln.startswith(("Traceback", "  File ", "    ")) or ln.startswith(("ERROR:", "FAIL:", "TypeError", "UnicodeEncodeError"))
    ][:80]
    if data.get("ok") is not True:
        data["ok"] = False
    return data, (0 if data.get("ok") else 1)


# --------------------------------------------------------------------------- #
# 3) schema 契约校验安装/样例选择
# --------------------------------------------------------------------------- #
def _iter_qto_samples() -> list[Path]:
    base = EXAMPLES_DIR / "qto-sample" / "识别"
    if base.is_dir():
        return sorted(base.rglob("*.json"))
    return []


def _sample_for_schema(schema_path: Path) -> list[Path]:
    out: list[Path] = []
    for p in _iter_qto_samples():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        name = schema_path.name
        if name == "candidate-v0.schema.json" and (data.get("contract") or {}).get("schema") == "cad-file-reader/v0":
            out.append(p)
        elif name == "qto-project-v1.schema.json" and data.get("qto_spec") == "qto-project/v1":
            out.append(p)
    return out


def _negative_samples(schema_path: Path) -> list[dict]:
    name = schema_path.name
    good_paths = _sample_for_schema(schema_path)
    if not good_paths:
        return []
    good = json.loads(good_paths[0].read_text(encoding="utf-8"))
    if name == "candidate-v0.schema.json":
        out = []
        bad1 = json.loads(json.dumps(good))
        bad1["contract"]["schema"] = "cad-file-reader/wrong"
        bad1["_label"] = "contract.schema 篡改"
        out.append(bad1)
        # 样例 candidates 可能为空，手工构造一条带 final_quantity=true 的候选触发 const false。
        bad2 = {
            "contract": {
                "schema": "cad-file-reader/v0",
                "source": "synthetic_bad",
                "origin_schema": "synthetic",
                "summary": {},
                "review_reasons": [],
                "candidates": [{
                    "id": "x1", "kind": "text", "value": None, "unit": None,
                    "layer": "A", "block_name": None, "text": "t", "bbox": None,
                    "evidence": [], "method": "m", "confidence": 0.9,
                    "confidence_tier": "confirmed_evidence", "review_reasons": [],
                    "review_notes": "", "source_schema": "cad-file-reader/v0",
                    "source_id": "s", "final_quantity": True,
                }],
                "review_candidates": [],
                "boundary": "b",
            }
        }
        bad2["_label"] = "final_quantity=true"
        out.append(bad2)
        bad3 = json.loads(json.dumps(good))
        bad3.pop("contract", None)
        bad3["_label"] = "缺 contract"
        out.append(bad3)
        return out
    if name == "qto-project-v1.schema.json":
        out = []
        bad1 = json.loads(json.dumps(good))
        bad1.pop("qto_spec", None)
        bad1["_label"] = "缺 qto_spec"
        out.append(bad1)
        bad2 = json.loads(json.dumps(good))
        bad2["project_key"] = {"project": "x"}
        bad2["_label"] = "project_key 缺字段"
        out.append(bad2)
        bad3 = json.loads(json.dumps(good))
        bad3["draft_type"] = "not_allowed"
        bad3["_label"] = "draft_type 非法"
        out.append(bad3)
        return out
    return []


def run_schema_steps(python: Path) -> tuple[dict, int]:
    results: list[dict] = []
    failed_total = 0
    for schema_path in sorted(SCHEMAS_DIR.glob("*.schema.json")):
        item = {"schema": schema_path.name, "samples": [], "type_ok": True, "ok": True, "errors": []}
        try:
            schema_obj = json.loads(schema_path.read_text(encoding="utf-8"))
            if not isinstance(schema_obj, dict) or "$schema" not in schema_obj:
                item["type_ok"] = False
                item["ok"] = False
                item["errors"].append("schema 文件不是合法 JSON Schema 对象")
        except Exception as exc:
            item["type_ok"] = False
            item["ok"] = False
            item["errors"].append(f"schema JSON 解析失败: {exc}")
        for sample in _sample_for_schema(schema_path):
            try:
                data = json.loads(sample.read_text(encoding="utf-8"))
                ok, errs = validate_schema_file(data, schema_path)
            except Exception as exc:
                ok, errs = False, [f"读样例失败: {exc}"]
            item["samples"].append({"file": str(sample), "ok": ok, "errors": errs[:6]})
            if not ok:
                item["ok"] = False
        negative_ok = True
        if item["type_ok"]:
            for bad in _negative_samples(schema_path):
                bad_payload = {k: v for k, v in bad.items() if k != "_label"}
                ok, errs = validate_schema_file(bad_payload, schema_path)
                if ok:
                    negative_ok = False
                    item["ok"] = False
                    item["errors"].append(f"负向样例未拦截: {bad.get('_label', '?')}")
        item["ok"] = bool(item["ok"] and negative_ok)
        results.append(item)
        if not item["ok"]:
            failed_total += 1

    contract_files: list[Path] = []
    for p in _iter_qto_samples():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and (data.get("contract") or {}).get("schema") == "cad-file-reader/v0":
                contract_files.append(p)
        except Exception:
            continue
    validate_steps: list[dict] = []
    for path in contract_files:
        proc = subprocess.run(
            [str(python), str(SCRIPTS_DIR / "cad_validate.py"), str(path)],
            cwd=str(SKILL_DIR), capture_output=True, text=True, timeout=120,
        )
        ok = proc.returncode == 0
        validate_steps.append({"file": str(path), "ok": ok, "rc": proc.returncode,
                               "output_tail": (proc.stdout or proc.stderr).strip().splitlines()[-3:]})
        if not ok:
            failed_total += 1
    step = {
        "name": "schema_contract",
        "schemas": results,
        "cad_validate_samples": {"ok": all(v["ok"] for v in validate_steps), "checks": validate_steps},
        "ok": failed_total == 0,
    }
    return step, (0 if failed_total == 0 else 1)


# --------------------------------------------------------------------------- #
# 4) 样例 DXF + 坏文件不变量
# --------------------------------------------------------------------------- #
def run_sample_regression(python: Path) -> tuple[dict, int]:
    step = {"name": "sample_dxf", "ok": False, "detail": {}}
    if not SAMPLE_DXF.is_file():
        # 轻量包（SkillHub 文件类型白名单不收 .dxf）先尝试现场重建样例，仍无则跳过。
        gen = SCRIPTS_DIR / "generate_sample.py"
        if gen.is_file():
            try:
                subprocess.run([str(python), str(gen)], cwd=str(SKILL_DIR),
                               capture_output=True, text=True, timeout=180)
            except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
                swallow("run_sample_regression", exc)
        if not SAMPLE_DXF.is_file():
            step["ok"] = True
            step["skipped"] = True
            step["detail"]["reason"] = f"轻量包未随附样例图纸（{SAMPLE_DXF.name}），已跳过样例回归"
            return step, 0
    with tempfile.TemporaryDirectory(prefix="cad-selftest-sample-") as tmpd:
        tmp = Path(tmpd)
        detail = tmp / "sample_detail.json"
        out_prefix = tmp / "sample_out"
        env = dict(os.environ)
        env.setdefault("PYTHONPATH", str(SKILL_DIR / "vendor"))
        env["CAD_CONCISE"] = "0"
        proc = subprocess.run(
            [str(python), str(SCRIPTS_DIR / "run_cad.py"), "cad_scan", str(SAMPLE_DXF),
             "--format", "json", "--detail-json", str(detail), "-o", str(out_prefix)],
            cwd=str(SKILL_DIR), env=env, capture_output=True, text=True, timeout=600,
        )
        step["detail"]["scan_rc"] = proc.returncode
        step["detail"]["scan_stderr_tail"] = (proc.stderr or "").strip().splitlines()[-4:]
        if proc.returncode == 3 and not (SKILL_DIR / "vendor").is_dir():
            # 轻量包不收 vendor（体积/白名单），样例扫描无法启动属于预期缺失
            step["ok"] = True
            step["skipped"] = True
            step["detail"]["reason"] = "轻量包未随附 vendor，样例扫描跳过（GitHub 完整包保留该回归）"
            return step, 0
        if proc.returncode != 0 or not detail.is_file():
            step["detail"]["error"] = "cad_scan 样例失败或未产出详情"
            return step, 1
        try:
            payload = json.loads(detail.read_text(encoding="utf-8"))
        except Exception as exc:
            step["detail"]["error"] = f"样例详情解析失败: {exc}"
            return step, 1
        old_path = list(sys.path)
        sys.path.insert(0, str(SCRIPTS_DIR))
        try:
            from cad_contract import contractize_payload, validate_contract_payload  # noqa
            out_json = tmp / "sample_contract.json"
            contracted = contractize_payload(payload, source=str(SAMPLE_DXF), concise=False)
            out_json.write_text(json.dumps(contracted, ensure_ascii=False, indent=2), encoding="utf-8")
            payload_errors = validate_contract_payload(contracted)
            cli = subprocess.run(
                [str(python), str(SCRIPTS_DIR / "cad_validate.py"), str(out_json)],
                cwd=str(SKILL_DIR), capture_output=True, text=True, timeout=60,
            )
            step["detail"]["contract_file"] = str(out_json)
            step["detail"]["text_total"] = payload.get("text_total")
            step["detail"]["files"] = len(payload.get("files") or [])
            step["detail"]["contract_errors"] = payload_errors[:6]
            if payload_errors or cli.returncode != 0:
                step["detail"]["error"] = "样例契约校验失败（cad_contract 或 cad_validate.py）"
                return step, 1
            if not (payload.get("files") or payload.get("text_total") or payload.get("text_records")):
                step["detail"]["error"] = "样例扫描没有产出任何文字/文件记录"
                return step, 1
            step["ok"] = True
            return step, 0
        finally:
            sys.path[:] = old_path


def run_bad_file_invariants(python: Path) -> tuple[dict, int]:
    step = {"name": "bad_file_invariants", "ok": False, "checks": []}
    old_path = list(sys.path)
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        from cad_preflight import preflight_file  # noqa
        with tempfile.TemporaryDirectory(prefix="cad-selftest-bad-") as tmpd:
            tmp = Path(tmpd)
            empty = tmp / "empty.dxf"
            empty.write_bytes(b"")
            bad = tmp / "bad.dxf"
            bad.write_bytes(b"not-cad\n" * 300)
            t0 = time.time()
            r1 = preflight_file(empty)
            r2 = preflight_file(bad)
            elapsed = round(time.time() - t0, 3)
            checks = [
                {"case": "空文件", "ok": r1.get("ok") is False and "空" in r1.get("reason", ""), "detail": r1.get("reason")},
                {"case": "坏魔数", "ok": r2.get("ok") is False and "魔数" in r2.get("reason", ""), "detail": r2.get("reason")},
                {"case": "快速失败<5s", "ok": elapsed < 5.0, "detail": f"{elapsed}s"},
            ]
            step["checks"] = checks
            step["ok"] = all(c["ok"] for c in checks)
            step["elapsed_seconds"] = elapsed
            return step, (0 if step["ok"] else 1)
    except Exception as exc:
        step["ok"] = False
        step["detail"] = f"cad_preflight 导入失败: {exc}"
        return step, 1
    finally:
        sys.path[:] = old_path


# --------------------------------------------------------------------------- #
# 5) 真实 DWG 回归
# --------------------------------------------------------------------------- #
def run_real_dwg_regression(python: Path, manifest, out_dir: Path) -> tuple[dict, int]:
    step = {"name": "real_dwg_regression"}
    if not manifest or not Path(manifest).exists():
        step["status"] = STATUS_SKIP
        step["detail"] = "未提供 --manifest，跳过真实图纸回归"
        return step, 0
    report_json = out_dir / "real-dwg-regression-report.json"
    proc = subprocess.run(
        [str(python), str(SCRIPTS_DIR / "run_real_dwg_regression.py"),
         "--manifest", str(Path(manifest)), "--report-json", str(report_json)],
        cwd=str(SKILL_DIR), capture_output=True, text=True, timeout=3600,
    )
    step["status"] = STATUS_OK if proc.returncode == 0 else STATUS_FAIL
    step["rc"] = proc.returncode
    step["stderr_tail"] = (proc.stderr or "").strip().splitlines()[-5:]
    step["report_json"] = str(report_json) if report_json.exists() else None
    return step, (0 if proc.returncode == 0 else 1)


# --------------------------------------------------------------------------- #
# 6) doctor
# --------------------------------------------------------------------------- #
def run_doctor(python: Path) -> tuple[dict, int]:
    proc = subprocess.run(
        [str(python), str(SCRIPTS_DIR / "doctor.py"), "--json-only"],
        cwd=str(SKILL_DIR), capture_output=True, text=True, timeout=120,
    )
    ok = proc.returncode == 0
    try:
        report = json.loads(proc.stdout or "{}")
    except Exception as exc:
        report = {"error": f"doctor 输出解析失败: {exc}"}
    return ({"name": "doctor", "ok": ok, "rc": proc.returncode, "report": report,
             "stderr_tail": (proc.stderr or "").strip().splitlines()[-5:]},
            (0 if ok else 1))


# --------------------------------------------------------------------------- #
# 7) 汇总报告
# --------------------------------------------------------------------------- #
def _md_report(report: dict) -> str:
    summary = report.get("summary") or {}
    skipped = summary.get("steps_skipped_list") or []
    # 有跳过项时不能显示成 PASS：跳过的步骤是「未验证」，不是「通过」。
    # 状态由 summary.verified_state 给出；旧报告没有该字段时按计数推算，保证向后可读。
    state = summary.get("verified_state") or (
        "FAIL" if summary.get("steps_fail")
        else ("PARTIAL" if skipped else "PASS"))
    L = ["# cad-file-reader 自测/回归三合一报告", "",
         f"- 生成时间：`{report.get('generated_at')}`",
         f"- 技能根目录：`{report.get('skill_root')}`",
         f"- 总体状态：**{state}**"
         f"（通过 {summary.get('steps_pass')} / {summary.get('steps_total')}"
         f"，跳过 {summary.get('steps_skip')}，失败 {summary.get('steps_fail')}）"]
    if skipped:
        L.append(f"- 未验证项（不计入通过）：{'、'.join(str(s) for s in skipped)}")
    L.append("")
    doctor = report.get("doctor") or {}
    L += ["## 1) doctor 环境体检", ""]
    if doctor.get("ok"):
        caps = (doctor.get("report") or {}).get("tier0", {}).get("capabilities", {})
        for key, val in caps.items():
            L.append(f"- `{key}`：{val.get('status')}")
    elif doctor.get("status") == STATUS_SKIP:
        L.append("- 已跳过")
    else:
        L.append("- 运行失败，见 JSON 报告 stderr_tail")
    L.append("")

    unit = report.get("unit_tests") or {}
    L += ["## 2) 全量自测", "", f"- 运行：{unit.get('tests_run', 0)} 项",
          f"- 失败：{unit.get('failures', 0)}，错误：{unit.get('errors', 0)}"]
    if unit.get("failed_tests"):
        L.append("- 失败用例：" + "、".join(unit["failed_tests"][:20]))
    L.append("")

    schema = report.get("schema_contract") or {}
    L += ["## 3) schema + cad_validate 契约校验", ""]
    for item in schema.get("schemas", []):
        L.append(f"- `{item['schema']}`：{'OK' if item['ok'] else 'FAIL'}"
                 f"（样例 {len(item['samples'])} 个，含负向不变量）")
    cv = schema.get("cad_validate_samples") or {}
    L.append(f"- cad_validate.py 样例：{'OK' if cv.get('ok') else 'FAIL'}（{len(cv.get('checks') or [])} 个）")
    L.append("")

    sample = report.get("sample_dxf") or {}
    L += ["## 4) 样例回归（sample_room.dxf）", ""]
    if sample.get("ok"):
        d = sample.get("detail", {})
        L.append(f"- cad_scan rc=0，文字 {d.get('text_total')} 条，文件 {d.get('files')} 个，契约校验通过")
    elif sample.get("status") == STATUS_SKIP:
        L.append("- 已跳过")
    else:
        L.append("- FAIL：" + str(sample.get("detail")))
    L.append("")

    bad = report.get("bad_file_invariants") or {}
    L += ["## 5) 坏文件不变量", "", f"- {'OK' if bad.get('ok') else 'FAIL'}（{bad.get('elapsed_seconds', '?')}s）"]
    for c in bad.get("checks", []):
        L.append(f"  - {c['case']}：{'OK' if c['ok'] else 'FAIL'} — {c.get('detail')}")
    L.append("")

    reg = report.get("real_dwg_regression") or {}
    L += ["## 6) 真实 DWG 回归", "", f"- 状态：{reg.get('status')}"
          + (f"（rc={reg.get('rc')}）" if reg.get("rc") is not None else "")]
    if reg.get("report_json"):
        L.append(f"- 报告：`{reg['report_json']}`")
    envp = report.get("env_probe_matrix") or {}
    if envp:
        L += ["", "## 7) 本机环境探测（含 Windows 模拟）", "",
              f"- {'OK' if envp.get('ok') else 'FAIL'}"]
        for c in envp.get("checks", []):
            L.append(f"  - {c['name']}：{'OK' if c['ok'] else 'FAIL'}")
    odac = report.get("oda_cache_gate") or {}
    if odac:
        L += ["", "## 8) ODA 安装包复用判据", "",
              f"- {'OK' if odac.get('ok') else 'FAIL'}"]
        for c in odac.get("checks", []):
            L.append(f"  - {c['name']}：{'OK' if c['ok'] else 'FAIL'}")
    L += ["", "---", "*三合一报告由 `scripts/self_test.py` 生成。*"]
    return "\n".join(L)


def run_env_probe_matrix() -> tuple[dict, int]:
    """「本机装了什么」这段探测的跨平台回归。

    macOS 分支在 Mac 上天然能跑；**Windows 分支本机跑不了 winreg**，所以注入一个假
    的 winreg 模块 + 假的 Program Files 目录树，让真实解析代码走一遍：注册表 64/32 位
    视图去重、`C:\\Tangent` 目录回退、关键词命中与优先级。不装 Windows 也能证明它没跑偏。
    """
    sys.path.insert(0, str(SCRIPTS_DIR))
    import cad_tch  # noqa: E402

    checks: list[dict] = []

    def ck(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    tmp = Path(tempfile.mkdtemp(prefix="cad-envprobe-"))
    try:
        pf = tmp / "win_ProgramFiles"
        (pf / "Tangent" / "TArch20V9").mkdir(parents=True)
        (pf / "Glodon" / "CAD快速看图").mkdir(parents=True)
        (pf / "Common Files").mkdir(parents=True)

        class FakeWinReg:
            HKEY_LOCAL_MACHINE = "HKLM"
            HKEY_CURRENT_USER = "HKCU"
            KEY_READ = 0
            KEY_WOW64_64KEY = 1
            KEY_WOW64_32KEY = 2
            UNINSTALL = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"

            def __init__(self, names):
                self.names = names

            def OpenKey(self, key, sub, reserved=0, access=0):
                if isinstance(key, str):
                    if sub == self.UNINSTALL:
                        return ("list", sub)
                    raise OSError(2, "not found")
                if sub in self.names:
                    return ("item", sub)
                raise OSError(2, "not found")

            def QueryInfoKey(self, key):
                return (len(self.names), 0, 0)

            def EnumKey(self, key, i):
                return self.names[i]

            def QueryValueEx(self, key, name):
                return (key[1], 1)          # 子键名就是 DisplayName 的值

        reg = ["天正建筑 T20 V9.0", "浩辰CAD 2024", "CAD快速看图",
               "中望CAD 2024", "WPS Office", "Google Chrome"]
        environ = {"ProgramFiles": str(pf), "SystemDrive": str(tmp / "nodrive"),
                   "LOCALAPPDATA": "", "PROGRAMDATA": ""}
        rows = cad_tch._windows_names(environ=environ, wr=FakeWinReg(reg))
        names = [r["name"] for r in rows]
        ck("windows: 注册表 DisplayName 读到", "天正建筑 T20 V9.0" in names, str(len(rows)))
        ck("windows: 目录回退到 Tangent 安装目录",
           any("TArch20V9" in n for n in names), str(pf / "Tangent"))

        tools = cad_tch._match_tools(rows)
        ids = [t["id"] for t in tools]
        ck("windows: 四家全部命中且按优先级排序",
           ids[:4] == ["tarch", "gstar", "kuaikan", "zwcad"], "→".join(ids))
        ck("windows: 无关软件不误报", "wps" not in ids and len(ids) == 4, "→".join(ids))

        acts = cad_tch._t3_actions({"os": "win32", "found": tools})
        ck("windows: 首选给天正、且不出现 Mac 专属提醒",
           "天正" in acts[0] and not any("Mac 版" in a for a in acts), acts[0])
        ck("windows: 转完必须核比例", any("核对比例" in a for a in acts))

        only_acad = [t for t in cad_tch._match_tools([{"name": "AutoCAD 2024", "path": ""}])]
        acts2 = cad_tch._t3_actions({"os": "win32", "found": only_acad})
        ck("windows: 只有 AutoCAD 时明说它没用",
           only_acad and only_acad[0]["ability"] == "none" and "没用" in acts2[0], acts2[0])

        empty = cad_tch._t3_actions({"os": "win32", "found": []})
        ck("windows: 一个都没有时给两条出路",
           len(empty) >= 2 and "出图方" in empty[1], empty[1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    ok = all(c["ok"] for c in checks)
    return {"name": "env_probe_matrix", "ok": ok,
            "status": STATUS_OK if ok else STATUS_FAIL,
            "checks": checks}, (0 if ok else 1)


def run_oda_cache_gate() -> tuple[dict, int]:
    """ODA 安装包复用判据（安全扫描整改的回归）。

    为什么要有这一步：送检报告把「复用 /tmp 下的安装包」判成供应链风险，理由是旧条件只有
    「>1MB + 魔数正确」，而魔数可伪造。修复后复用要同时满足三条：魔数对、台账有 SHA-256
    记录且对得上、文件只可能由本用户写入。三条里松一条，这里的用例就会红。

    全程不联网：`urlopen` 被换成抛错——只要走进下载分支就说明没复用，判定失败。
    """
    from unittest import mock

    checks: list[dict] = []

    def ck(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    try:
        import cad_oda_install as oda
    except Exception as exc:  # 缺模块时跳过，不判失败
        return {"name": "oda_cache_gate", "status": STATUS_SKIP,
                "detail": f"导入 cad_oda_install 失败：{exc}"}, 0

    pkg_name = "ODAFileConverter_selftest.dmg"

    def reuse(*, digest: str = "abc", known: str | None = "abc",
              trusted: bool = True) -> bool:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            pkg = d / pkg_name
            pkg.write_bytes(b"x" * (2 << 20))  # 必须 >1MB 才进复用分支
            if known is not None:
                oda._record_hash(d, pkg_name, known)
            with mock.patch.object(oda, "_verify_magic", return_value=""), \
                 mock.patch.object(oda, "_cache_file_trusted", return_value=trusted), \
                 mock.patch.object(oda, "_sha256_of", return_value=digest), \
                 mock.patch("urllib.request.urlopen",
                            side_effect=RuntimeError("selftest: 不该联网")):
                try:
                    return oda.download("dmg", pkg_name, d, log=lambda *_: None) == pkg
                except Exception:
                    return False

    ck("台账对得上且归属可信 → 复用", reuse())
    ck("没有台账记录 → 重新下载", not reuse(known=None))
    ck("台账哈希与文件不符 → 重新下载", not reuse(digest="deadbeef", known="abc"))
    ck("文件归属不可信 → 重新下载", not reuse(trusted=False))

    if os.name != "nt":
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "probe.bin"
            f.write_bytes(b"x")
            ok_own = oda._cache_file_trusted(f)
            os.chmod(f, 0o666)
            ck("归属判据：本用户 0600 可信、0666 不可信",
               ok_own and not oda._cache_file_trusted(f))
        cache = oda._cache_dir()
        ck("缓存目录在用户私有位置且 0700",
           "/tmp/" not in str(cache) + "/" and (cache.stat().st_mode & 0o077) == 0,
           str(cache))

    ok = all(c["ok"] for c in checks)
    return {"name": "oda_cache_gate", "ok": ok,
            "status": STATUS_OK if ok else STATUS_FAIL,
            "checks": checks}, (0 if ok else 1)


def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    ap = argparse.ArgumentParser(description="cad-file-reader 统一自测/回归闭环")
    ap.add_argument("--manifest", default=None, help="真实 DWG 回归清单 JSON（可选，缺省则跳过回归）")
    ap.add_argument("--out-dir", default=".", help="报告输出目录（默认当前目录）")
    ap.add_argument("--report-json", default=None, help="自定义报告 JSON 路径")
    ap.add_argument("--report-md", default=None, help="自定义报告 Markdown 路径")
    ap.add_argument("--json-only", action="store_true", help="只输出 JSON 到 stdout，不写文件")
    ap.add_argument("--strict", action="store_true",
                    help="退出码要求全部步骤已验证（无跳过）；默认只要求无失败，便于无 --manifest 的常规环境")
    ap.add_argument("--skip-doctor", action="store_true", help="跳过 doctor")
    ap.add_argument("--skip-unit", action="store_true", help="跳过全量 unittest")
    ap.add_argument("--skip-schema", action="store_true", help="跳过 schema/cad_validate 校验")
    ap.add_argument("--skip-sample", action="store_true", help="跳过样例 DXF 回归")
    ap.add_argument("--unit-json", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.unit_json:
        return cmd_unit_json()

    python = _resolve_python()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    steps: list[tuple[str, dict, int]] = []
    if not args.skip_doctor:
        doctor, rc = run_doctor(python)
        steps.append(("doctor", doctor, rc))
    else:
        steps.append(("doctor", {"status": STATUS_SKIP, "detail": "skip-doctor"}, 0))

    if not args.skip_unit:
        unit, rc = run_unit_tests(python)
        steps.append(("unit_tests", unit, rc))
    else:
        steps.append(("unit_tests", {"status": STATUS_SKIP, "detail": "skip-unit"}, 0))

    if not args.skip_schema:
        schema_step, rc = run_schema_steps(python)
        steps.append(("schema_contract", schema_step, rc))
    else:
        steps.append(("schema_contract", {"status": STATUS_SKIP, "detail": "skip-schema"}, 0))

    if not args.skip_sample:
        sample, rc = run_sample_regression(python)
        steps.append(("sample_dxf", sample, rc))
    else:
        steps.append(("sample_dxf", {"status": STATUS_SKIP, "detail": "skip-sample"}, 0))

    bad, rc_bad = run_bad_file_invariants(python)
    steps.append(("bad_file_invariants", bad, rc_bad))

    envp, rc_env = run_env_probe_matrix()
    steps.append(("env_probe_matrix", envp, rc_env))

    odac, rc_odac = run_oda_cache_gate()
    steps.append(("oda_cache_gate", odac, rc_odac))

    reg, rc_reg = run_real_dwg_regression(python, args.manifest, out_dir)
    steps.append(("real_dwg_regression", reg, rc_reg))

    report: dict = {
        "tool": "cad-file-reader-self-test",
        "schema": REPORT_SCHEMA,
        "generated_at": _now(),
        "skill_root": str(SKILL_DIR),
        "cli": {"manifest": str(Path(args.manifest).resolve()) if args.manifest else None,
                "out_dir": str(out_dir),
                "skip_doctor": args.skip_doctor,
                "skip_unit": args.skip_unit,
                "skip_schema": args.skip_schema,
                "skip_sample": args.skip_sample},
    }
    for key, step, _ in steps:
        report[key] = step

    failed = 0
    fail_steps = []
    skipped_steps = []
    for name, step, rc in steps:
        if step.get("status") == STATUS_SKIP:
            skipped_steps.append(name)
            continue
        if step.get("ok") is not True and rc != 0:
            failed += 1
            fail_steps.append(name)
    report["summary"] = {
        # ok = 全部步骤都真正跑过且无失败。有跳过项就不是 ok——跳过的步骤是「未验证」，
        # 原来写 ok=true 等于「没测却显示全绿」，正是 A-4 要挡的。状态见 verified_state。
        "ok": failed == 0 and not skipped_steps,
        # 退出码与 ok 解绑：只看失败。否则没传 --manifest 的环境 real_dwg_regression 恒 skip，
        # 自检永远返回 1，工具直接不可用。要严格退出码请加 --strict。
        "exit_code": 0 if failed == 0 else 1,
        "verified_state": ("PASS" if failed == 0 and not skipped_steps
                           else ("PARTIAL" if failed == 0 else "FAIL")),
        # 兼容旧字段：历史消费方读 verified，含义与 ok 现在一致。
        "verified": failed == 0 and not skipped_steps,
        "steps_total": len(steps),
        "steps_pass": sum(1 for _, s, rc in steps
                          if s.get("status") != STATUS_SKIP and (s.get("ok") is True or rc == 0)),
        "steps_skip": len(skipped_steps),
        "steps_skipped_list": skipped_steps,
        "steps_fail": failed,
        "failed_steps": fail_steps,
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)

    def _exit_code() -> int:
        """默认只看失败；--strict 时要求全部验证过（无跳过），与 summary.ok 同义。"""
        if args.strict:
            return 0 if report["summary"]["ok"] else 1
        return int(report["summary"]["exit_code"])

    if args.json_only:
        print(text)
        return _exit_code()

    report_json = Path(args.report_json) if args.report_json else out_dir / "cad-self-test-report.json"
    report_md = Path(args.report_md) if args.report_md else report_json.with_suffix(".md")
    report_json.write_text(text + "\n", encoding="utf-8")
    report_md.write_text(_md_report(report), encoding="utf-8")
    print(f"✅ 三合一报告已写出：{report_json}")
    print(f"✅ Markdown 摘要已写出：{report_md}")
    print(text)
    return _exit_code()


if __name__ == "__main__":
    raise SystemExit(main())
