# -*- coding: utf-8 -*-
"""
敏感规则包加载器 v5.6.0
=========================
对齐 skill-security-checker 的 YAML 规则包热插拔模式（极简 YAML 解析，零 PyYAML 依赖）：
  - 从 references/redact_rules/*.yaml 加载规则包，放文件即生效，改规则不改代码
  - schema 校验：必填字段/类型/正则合法性，非法规则拒绝并给出中文原因
  - 规则包带版本号与更新日期，--rules-check 可查当前版本（可审计、可回滚）

社区扩展：把新规则包 .yaml 丢进 rules_dir 即可热插拔；校验不通过的包会被隔离并报中文原因。

死规则合规：
  - 规则9：纯本地自研，零外部 API
  - 规则10：极简解析，无额外进程、无常驻监听
  - 规则13：不生成禁止文件类型（仅读写 .yaml/.json）
  - 规则16：无子进程，超时约束由调用方 wps.py 负责
"""
import re
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

try:
    from wps_error import emit_json
except ImportError:
    def emit_json(ok, error_id=None, elapsed=None, data=None, exit_code=None):
        print(json.dumps({"ok": bool(ok), "error_id": error_id,
                          "elapsed": elapsed, "data": data}, ensure_ascii=False))
        if exit_code is not None:
            sys.exit(exit_code)


DEFAULT_RULES_DIR = Path(__file__).resolve().parent.parent / "references" / "redact_rules"


# ==================== 极简 YAML 解析（对齐 skill-security-checker） ====================

def parse_rules_yaml(text: str) -> Dict[str, Any]:
    """解析规则包 YAML：key: value 与 '- ' 列表项。零依赖。
    正则建议用单引号包裹，首尾引号会被自动剥离。"""
    result: Dict[str, Any] = {}
    current_key = None
    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            item = stripped[2:].strip()
            if len(item) >= 2 and item[0] == item[-1] and item[0] in ("'", '"'):
                item = item[1:-1]
            if current_key is not None and isinstance(result.get(current_key), list):
                result[current_key].append(item)
            continue
        if ":" in stripped:
            key, _, val = stripped.partition(":")
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            if val == "":
                result[key] = []
                current_key = key
            else:
                result[key] = val
                current_key = None
    return result


# ==================== Schema 定义（带版本与更新日期） ====================

RULE_SCHEMA = {
    "name": {"type": "str", "required": True, "pattern": r"^[a-z][a-z0-9_]*$"},
    "display_name": {"type": "str", "required": True, "max_len": 30},
    "version": {"type": "str", "required": True, "pattern": r"^\d+\.\d+\.\d+$"},
    "updated": {"type": "str", "required": True, "pattern": r"^\d{4}-\d{2}-\d{2}$"},
    "description": {"type": "str", "required": True, "max_len": 200},
    "category": {"type": "str", "required": False, "max_len": 30},
    "severity": {"type": "str", "required": False,
                 "choices": ["high", "medium", "low", "info"]},
    "source": {"type": "str", "required": False,
               "choices": ["static", "community", "custom"]},
    "patterns": {"type": "list", "required": True, "min_items": 0, "max_items": 100},
    "suggestion": {"type": "str", "required": False, "max_len": 200},
    "priority": {"type": "str", "required": False, "max_len": 4},
}


# ==================== Schema 校验（中文原因） ====================

def validate_rule_pack(data: Dict[str, Any]) -> Tuple[bool, List[str], List[str]]:
    """校验单个规则包数据，返回 (是否通过, 错误中文列表, 警告中文列表)。"""
    errors: List[str] = []
    warnings: List[str] = []

    for field, rule in RULE_SCHEMA.items():
        value = data.get(field)
        if rule.get("required") and (value is None or value == "" or value == [] and field == "patterns" and field not in data):
            errors.append(f"缺少必填字段：{field}")
            continue
        if rule.get("required") and field == "patterns" and field not in data:
            errors.append("缺少必填字段：patterns")
            continue
        if value is None or value == "":
            continue
        if rule["type"] == "str" and not isinstance(value, str):
            errors.append(f"字段 {field} 必须是字符串")
            continue
        if rule["type"] == "list" and not isinstance(value, list):
            errors.append(f"字段 {field} 必须是列表（每行一个 '- 正则'）")
            continue
        if rule["type"] == "str" and isinstance(value, str):
            if "max_len" in rule and len(value) > rule["max_len"]:
                warnings.append(f"字段 {field} 超过建议长度 {rule['max_len']}（当前 {len(value)}）")
            if "pattern" in rule and not re.match(rule["pattern"], value):
                label = {
                    "name": "name 只能小写字母/数字/下划线且以字母开头",
                    "version": "version 必须是 x.y.z 三段数字（如 1.0.0）",
                    "updated": "updated 必须是 YYYY-MM-DD 日期",
                }.get(field, f"字段 {field} 格式不合法")
                errors.append(f"{label}（当前值：{value}）")
            if "choices" in rule and value not in rule["choices"]:
                errors.append(f"字段 {field} 只能是 {', '.join(rule['choices'])} 之一（当前值：{value}）")
        if rule["type"] == "list" and isinstance(value, list):
            if "min_items" in rule and len(value) < rule["min_items"]:
                errors.append(f"字段 {field} 至少 {rule['min_items']} 项")
            if "max_items" in rule and len(value) > rule["max_items"]:
                errors.append(f"字段 {field} 最多 {rule['max_items']} 项")

    # 正则合法性（逐条编译，给中文原因）
    patterns = data.get("patterns", [])
    if isinstance(patterns, list):
        for i, pat in enumerate(patterns):
            if not isinstance(pat, str) or not pat.strip():
                errors.append(f"第 {i + 1} 条正则为空或不是字符串")
                continue
            try:
                re.compile(pat)
            except re.error as e:
                errors.append(f"第 {i + 1} 条正则非法：{pat}（原因：{e}）")

    return len(errors) == 0, errors, warnings


# ==================== 规则包对象 ====================

class RulePack:
    """单个规则包：加载 + 编译正则 + 匹配。"""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.name = ""
        self.display_name = ""
        self.version = ""
        self.updated = ""
        self.category = ""
        self.severity = ""
        self.source = ""
        self.description = ""
        self.suggestion = ""
        self.priority = 50
        self.patterns: List[str] = []
        self._compiled: List[re.Pattern] = []
        self._load()

    def _load(self):
        try:
            data = parse_rules_yaml(self.path.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            return
        self.name = str(data.get("name", ""))
        self.display_name = str(data.get("display_name", self.name))
        self.version = str(data.get("version", ""))
        self.updated = str(data.get("updated", ""))
        self.category = str(data.get("category", ""))
        self.severity = str(data.get("severity", ""))
        self.source = str(data.get("source", "static"))
        self.description = str(data.get("description", ""))
        self.suggestion = str(data.get("suggestion", ""))
        try:
            self.priority = int(data.get("priority", 50))
        except (ValueError, TypeError):
            self.priority = 50
        self.patterns = data.get("patterns", []) or []
        for pat in self.patterns:
            try:
                self._compiled.append(re.compile(pat))
            except re.error:
                pass

    @property
    def label(self) -> str:
        return self.display_name or self.name

    def match(self, text: str) -> List[Dict[str, Any]]:
        hits: List[Dict[str, Any]] = []
        for regex in self._compiled:
            for m in regex.finditer(text):
                hits.append({
                    "category": self.name,
                    "label": self.label,
                    "value": m.group(0),
                    "start": m.start(),
                    "end": m.end(),
                    "track": "rule_pack",
                    "priority": self.priority,
                })
        return hits


# ==================== 规则引擎（热插拔加载 + 合并） ====================

class RedactRules:
    """规则引擎：加载目录下所有规则包，提供统一匹配与版本审计。"""

    def __init__(self, rules_dir: Optional[str] = None):
        self.rules_dir = Path(rules_dir) if rules_dir else DEFAULT_RULES_DIR
        self.packs: List[RulePack] = []
        self.failed: List[Dict[str, Any]] = []
        self.load_all()

    def load_all(self):
        self.packs = []
        self.failed = []
        if not self.rules_dir.exists():
            return
        for yaml_file in sorted(self.rules_dir.glob("*.yaml")):
            data = parse_rules_yaml(yaml_file.read_text(encoding="utf-8", errors="ignore"))
            ok, errors, warnings = validate_rule_pack(data)
            if not ok and data.get("patterns"):
                # 有正则且校验不过 → 隔离并记中文原因
                self.failed.append({"file": yaml_file.name, "errors": errors, "warnings": warnings})
                continue
            pack = RulePack(yaml_file)
            if pack._compiled or data.get("name"):
                self.packs.append(pack)

    def find_matches(self, text: str) -> List[Dict[str, Any]]:
        """合并所有规则包命中，重叠保留最长。"""
        matches: List[Dict[str, Any]] = []
        for pack in self.packs:
            matches.extend(pack.match(text))
        # 重叠时：起点靠前 > 覆盖更长 > 优先级更高（priority 数字小者优先）
        matches.sort(key=lambda x: (x["start"], -(x["end"] - x["start"]),
                                    x.get("priority", 50)))
        merged: List[Dict[str, Any]] = []
        last_end = -1
        for m in matches:
            if m["start"] >= last_end:
                merged.append(m)
                last_end = m["end"]
        return merged

    def rules_check(self) -> Dict[str, Any]:
        """规则包版本审计：输出每包版本/更新日期 + 汇总。"""
        packs_info = []
        for p in self.packs:
            packs_info.append({
                "name": p.name,
                "display_name": p.display_name,
                "version": p.version,
                "updated": p.updated,
                "source": p.source,
                "pattern_count": len(p.patterns),
            })
        return {
            "ok": True,
            "rules_dir": str(self.rules_dir),
            "rule_pack_count": len(packs_info),
            "total_patterns": sum(x["pattern_count"] for x in packs_info),
            "rule_packs": packs_info,
            "failed_packs": self.failed,
            "engine_version": "5.6.0",
        }

    @staticmethod
    def validate_file(path: str) -> Dict[str, Any]:
        p = Path(path)
        if not p.exists():
            return {"ok": False, "error": f"规则包文件不存在：{path}"}
        data = parse_rules_yaml(p.read_text(encoding="utf-8", errors="ignore"))
        ok, errors, warnings = validate_rule_pack(data)
        return {
            "ok": ok,
            "file": p.name,
            "name": data.get("name", ""),
            "version": data.get("version", ""),
            "updated": data.get("updated", ""),
            "errors": errors,
            "warnings": warnings,
            "error_id": None if ok else "E014",
        }


# ==================== CLI ====================

def main():
    parser = argparse.ArgumentParser(description="敏感规则包加载器 v5.6.0")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("rules-check", help="查看当前规则包版本与更新日期")
    p_check.add_argument("--rules-dir", default="", help="规则包目录（默认 references/redact_rules）")

    p_val = sub.add_parser("validate", help="校验一个规则包是否符合 schema（含中文原因）")
    p_val.add_argument("--file", required=True, help="规则包 .yaml 路径")

    sub.add_parser("list", help="列出已加载的规则包")

    args = parser.parse_args()

    if args.command == "rules-check":
        engine = RedactRules(args.rules_dir or None)
        emit_json(True, None, None, engine.rules_check())
    elif args.command == "validate":
        result = RedactRules.validate_file(args.file)
        emit_json(result.get("ok", False), result.get("error_id"), None, result)
    elif args.command == "list":
        engine = RedactRules()
        emit_json(True, None, None, {
            "rules": [{"name": p.name, "label": p.label, "version": p.version,
                       "pattern_count": len(p.patterns)} for p in engine.packs]
        })


if __name__ == "__main__":
    main()
