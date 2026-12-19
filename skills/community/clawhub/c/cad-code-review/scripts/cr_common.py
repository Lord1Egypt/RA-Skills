#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cr_common.py — cad-code-review 公共底座：契约闸门、AST 白名单求值、加载工具。

隔离候选性质：本模块只读地引用 cad-file-reader 的版本与契约标记，不修改、不覆盖底座。
Python 3.9 语法兼容（无 PEP 604 运行时联合、无 match）。
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------- 冻结基线
BASE_READER_VERSION = "0.65.0"
BASE_READER_COMPAT_RANGE = "0.65.x || 0.66.x"
ACCEPTED_CONTRACT_VERSIONS = ("cad-contract/v1", "cad-contract/v2")
BASE_CONTRACT_VERSION = "cad-contract/v1"
BASE_CONTRACT_SCHEMA = "cad-file-reader/v0"
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
# 底座不得自带/伪造：唯一合法来源是 lis-skill-bus 发现并校验的 cad-file-reader，
# 一律经 resolve_reader_root_via_bus() 获取；取不到即 unavailable，拒跑，不降级自解图。
BUS_ROUTE_REL = Path("scripts") / "cad_reader_route.py"
RULES_DIR = PKG / "rules"


_READER_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:[+.-].*)?$")


def _reader_version_ok(version: Any) -> bool:
    """只接受 0.65.x/0.66.x；后缀（如 +wb-tch-semantic）保留但不参与兼容比较。"""
    if not isinstance(version, str):
        return False
    m = _READER_VERSION_RE.fullmatch(version.strip())
    if not m:
        return False
    major, minor, patch = (int(m.group(i)) for i in (1, 2, 3))
    return (major, minor) in ((0, 65), (0, 66)) and patch >= 0


class ContractMismatch(RuntimeError):
    """底座版本或契约与兼容基线不符，拒绝启动。"""


class UnsafeExpression(ValueError):
    """表达式命中黑名单或语法/节点不在白名单。"""


# ---------------------------------------------------------------- 底座发现（唯一合法来源：lis-skill-bus）
def _bus_route_candidates() -> list[Path]:
    """候选 lis-skill-bus 安装位置：环境变量优先，其次本机固定安装路径。"""
    import os
    out: list[Path] = []
    env = os.environ.get("LIS_SKILL_BUS_HOME")
    if env:
        out.append(Path(env).expanduser())
    home = Path.home()
    out += [
        home / ".workbuddy" / "skills" / "@user_43faedd6" / "lis-skill-bus",
        home / ".workbuddy" / "skills" / "lis-skill-bus",
        home / ".codex" / "mcp_servers" / "lis-skill-bus",
        home / ".codex" / "skills" / "lis-skill-bus",
    ]
    seen: set[str] = set()
    uniq: list[Path] = []
    for p in out:
        key = str(p.resolve()) if p.exists() else str(p)
        if key not in seen:
            seen.add(key)
            uniq.append(p)
    return uniq


def resolve_reader_root_via_bus() -> dict:
    """经 lis-skill-bus 的 cad_reader_route.py check 发现并校验 cad-file-reader。

    返回 {ok, reader_root, path, version, version_ok, ready, bus_route, reasons}。
    不自带、不伪造底座：bus 缺失、底座缺失或版本不达标一律 ok=False，
    由调用方拒跑（如实标 unavailable），不得降级为自带存根或自行解图。
    """
    import subprocess
    import sys

    result: dict[str, Any] = {
        "ok": False, "reader_root": None, "path": None, "version": None,
        "version_ok": False, "ready": False, "bus_route": None, "reasons": [],
    }
    route: Path | None = None
    for bus in _bus_route_candidates():
        candidate = bus / BUS_ROUTE_REL
        if candidate.is_file():
            route = candidate
            break
    if route is None:
        result["reasons"].append("未找到 lis-skill-bus 的 cad_reader_route.py（设 LIS_SKILL_BUS_HOME 或安装 bus）")
        return result
    result["bus_route"] = str(route)
    try:
        proc = subprocess.run(
            [sys.executable, str(route), "check"],
            capture_output=True, text=True, timeout=60,
        )
    except Exception as exc:  # noqa: BLE001
        result["reasons"].append(f"调用 lis-skill-bus check 失败：{exc}")
        return result
    try:
        info = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        result["reasons"].append(f"解析 lis-skill-bus check 输出失败：{exc}；stderr={proc.stderr[:200]}")
        return result
    result["path"] = info.get("path")
    result["version"] = info.get("version")
    result["version_ok"] = bool(info.get("version_ok"))
    result["ready"] = bool(info.get("ready"))
    if proc.returncode != 0 or not result["ready"] or not result["version_ok"]:
        result["reasons"].append(
            f"lis-skill-bus 底座不可用：version={result['version']} "
            f"version_ok={result['version_ok']} ready={result['ready']}")
        return result
    root = Path(str(info.get("path") or ""))
    if not root.is_dir():
        result["reasons"].append(f"bus 返回的底座路径不存在：{root}")
        return result
    result["reader_root"] = str(root)
    result["ok"] = True
    return result


# ---------------------------------------------------------------- 契约闸门
def check_contract(reader_root: str | None = None, strict: bool = True) -> dict:
    """读取底座 manifest.json 与 cad_contract.py，比对兼容基线。

    strict=True 时任一不符即抛 ContractMismatch（拒跑），不等到求值阶段 KeyError。
    """
    # 不得 fallback 到自带/伪造底座：无显式 reader_root 时必须由调用方经
    # resolve_reader_root_via_bus() 提供。此处缺参即拒，杜绝降级路径。
    if not reader_root:
        raise ContractMismatch(
            "未提供底座路径；底座只能由 lis-skill-bus 发现并提供，禁止自带/伪造或默认降级")
    root = Path(reader_root).expanduser().resolve()
    manifest = root / "manifest.json"
    contract_py = root / "scripts" / "cad_contract.py"
    result: dict[str, Any] = {
        "root": str(root), "reader_version": None,
        "reader_version_min": BASE_READER_VERSION,
        "reader_version_policy": BASE_READER_COMPAT_RANGE,
        "accepted_contract_versions": list(ACCEPTED_CONTRACT_VERSIONS),
        "contract_version": None,
        "contract_schema": None, "reasons": [], "ok": False,
    }
    if not manifest.is_file():
        result["reasons"].append("manifest.json 不存在")
    else:
        try:
            result["reader_version"] = str(
                json.loads(manifest.read_text(encoding="utf-8")).get("version") or "")
        except Exception as exc:  # noqa: BLE001
            result["reasons"].append(f"manifest 解析失败：{exc}")
    if not contract_py.is_file():
        result["reasons"].append("cad_contract.py 不存在")
    else:
        text = contract_py.read_text(encoding="utf-8")
        m = re.search(r'CONTRACT_VERSION\s*=\s*["\']([^"\']+)', text)
        m2 = re.search(r'CONTRACT_SCHEMA\s*=\s*["\']([^"\']+)', text)
        result["contract_version"] = m.group(1) if m else None
        result["contract_schema"] = m2.group(1) if m2 else None
        if not m:
            result["reasons"].append("CONTRACT_VERSION 常量未找到")
    if not _reader_version_ok(result["reader_version"]):
        result["reasons"].append(
            f"reader_version={result['reader_version']} 不在兼容基线 {BASE_READER_COMPAT_RANGE}"
            f"（最低 {BASE_READER_VERSION}）")
    if result["contract_version"] not in ACCEPTED_CONTRACT_VERSIONS:
        result["reasons"].append(
            f"contract_version={result['contract_version']} 不在基线 {' || '.join(ACCEPTED_CONTRACT_VERSIONS)}")
    if result["contract_schema"] != BASE_CONTRACT_SCHEMA:
        result["reasons"].append(
            f"contract_schema={result['contract_schema']} != 基线 {BASE_CONTRACT_SCHEMA}")
    result["ok"] = not result["reasons"]
    if strict and not result["ok"]:
        raise ContractMismatch("契约闸门拒绝启动：" + "；".join(result["reasons"]))
    return result


# ---------------------------------------------------------------- AST 白名单
# 三值逻辑：True / False / UNKNOWN。UNKNOWN 表示"前提缺失，不可判"。
class _Unknown:
    __slots__ = ()

    def __repr__(self) -> str:  # pragma: no cover
        return "UNKNOWN"

    def __bool__(self):
        raise TypeError("UNKNOWN 不可直接转 bool，请用 is/is not 判定")


UNKNOWN = _Unknown()

_ALLOWED = (
    ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.USub,
    ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn,
    ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod,
    ast.Constant, ast.Name, ast.Load, ast.List, ast.Tuple,
)
_FORBIDDEN = (
    ast.Call, ast.Attribute, ast.Subscript, ast.Lambda, ast.IfExp, ast.Dict,
    ast.Set, ast.SetComp, ast.ListComp, ast.DictComp, ast.GeneratorExp,
    ast.Import, ast.ImportFrom, ast.Assign, ast.Await, ast.Yield, ast.Starred,
)
_TRUTH = {"true": True, "false": False, "none": None}
_DANGER_RE = re.compile(r"__|(?<![A-Za-z0-9_])(?:import|exec|eval|open|compile|globals|locals)(?![A-Za-z0-9_])")


def compile_whitelist(expr: str) -> ast.Expression:
    """解析并校验表达式；任何越界立即抛 UnsafeExpression。"""
    if not isinstance(expr, str) or not expr.strip():
        raise UnsafeExpression("表达式为空")
    if _DANGER_RE.search(expr):
        raise UnsafeExpression("表达式含危险词（import/__/exec/eval/open/compile/globals/locals）")
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpression(f"语法错误：{exc.msg}") from exc
    for node in ast.walk(tree):
        if isinstance(node, _FORBIDDEN):
            raise UnsafeExpression(f"禁止节点：{type(node).__name__}")
        if isinstance(node, _ALLOWED):
            continue
        if isinstance(node, (ast.operator, ast.boolop, ast.unaryop, ast.cmpop, ast.expr_context)):
            continue
        raise UnsafeExpression(f"未授权节点：{type(node).__name__}")
    return tree


class _Ctx:
    def __init__(self, env: dict):
        self.env = env or {}
        self.missing: list[str] = []

    def lookup(self, name: str):
        if name in self.env:
            return self.env[name]
        if name not in self.missing:
            self.missing.append(name)
        return UNKNOWN


def eval_expr(expr: str, env: dict) -> tuple[Any, list[str]]:
    """白名单求值，返回 (True|False|UNKNOWN, 缺失变量名列表)。

    不抛 MissingVariable：缺变量记为 UNKNOWN，由调用方输出"不可判/前提缺失"。
    """
    tree = compile_whitelist(expr)
    ctx = _Ctx(env)
    value = _eval(tree.body, ctx)
    return value, ctx.missing


def _eval(node, ctx: _Ctx):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in _TRUTH:
            return _TRUTH[node.id]
        return ctx.lookup(node.id)
    if isinstance(node, ast.List):
        return [_eval(e, ctx) for e in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_eval(e, ctx) for e in node.elts)
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, ctx)
        if v is UNKNOWN:
            return UNKNOWN
        if isinstance(node.op, ast.Not):
            return not v
        if isinstance(node.op, ast.USub):
            return -v
        raise UnsafeExpression("禁止的一元运算")
    if isinstance(node, ast.BinOp):
        left = _eval(node.left, ctx)
        right = _eval(node.right, ctx)
        if left is UNKNOWN or right is UNKNOWN:
            return UNKNOWN
        try:
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Mod):
                return left % right
        except (TypeError, ZeroDivisionError) as exc:
            raise UnsafeExpression(f"二元运算失败：{exc}") from exc
        raise UnsafeExpression("禁止的二元运算")
    if isinstance(node, ast.BoolOp):
        saw_unknown = False
        for sub in node.values:
            v = _eval(sub, ctx)
            if isinstance(node.op, ast.And):
                if v is False:
                    return False            # 短路：已可定论
                if v is UNKNOWN:
                    saw_unknown = True
            else:
                if v is True:
                    return True             # 短路：已可定论
                if v is UNKNOWN:
                    saw_unknown = True
        if saw_unknown:
            return UNKNOWN
        return isinstance(node.op, ast.And)
    if isinstance(node, ast.Compare):
        current = _eval(node.left, ctx)
        for op, comp in zip(node.ops, node.comparators):
            other = _eval(comp, ctx)
            if current is UNKNOWN or other is UNKNOWN:
                return UNKNOWN
            if not _compare(current, op, other):
                return False
            current = other
        return True
    raise UnsafeExpression(f"未求值节点：{type(node).__name__}")


def _compare(left, op, right):
    # 比较运算可能因类型不兼容（如 str >= float）抛 TypeError；不得让判定崩溃，
    # 统一升级为 UnsafeExpression，由 judge 捕获后转 MANUAL，绝不默认通过/不满足。
    try:
        if isinstance(op, ast.Eq):
            return left == right
        if isinstance(op, ast.NotEq):
            return left != right
        if isinstance(op, ast.Lt):
            return left < right
        if isinstance(op, ast.LtE):
            return left <= right
        if isinstance(op, ast.Gt):
            return left > right
        if isinstance(op, ast.GtE):
            return left >= right
        if isinstance(op, ast.In):
            return left in right
        if isinstance(op, ast.NotIn):
            return left not in right
    except (TypeError, ValueError, ZeroDivisionError) as exc:
        raise UnsafeExpression(f"比较运算失败：{exc}") from exc
    raise UnsafeExpression("禁止的比较运算")


def missing_vars(expr: str, env: dict) -> list[str]:
    """列出表达式中未绑定的变量（纯 AST 全量遍历，不执行、不短路）。

    关键：短路求值会跳过未访问分支里的前提变量（如 M2 规则 W11 的
    condition_single_door），若用求值结果反推缺失变量会把"前提缺失"误判成
    "不满足"。因此这里必须遍历全部 ast.Name 节点。
    """
    tree = compile_whitelist(expr)
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in _TRUTH and node.id not in (env or {}):
            if node.id not in out:
                out.append(node.id)
    return out


# ---------------------------------------------------------------- 工具
def load_json(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256_file(path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_ruleset(path: str | None = None) -> dict:
    return load_json(path or (RULES_DIR / "rules.json"))


def load_policy(path: str | None = None) -> dict:
    return load_json(path or (RULES_DIR / "local_policy.json"))
