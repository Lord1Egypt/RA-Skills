#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
轻量 YAML 读取层（v4.6.0）

目的：
- 优先使用 PyYAML（若已安装），缺失时降级到内置零依赖解析器 mini_yaml_load。
- 内置解析器在 risk_detector.py 的 mini_yaml 基础上增强：支持「内联字典 {k: v, ...}」，
  从而可直接读取 dgngjx-skill 的 tax_2026.yaml（其社保上下限、税率表大量使用内联字典），
  实现「数据包格式互通、独立维护」（死规则 #9 自研优先 + 降级）。

设计边界：
- 只覆盖配置/数据包常用语法：映射、块列表、内联列表、内联字典、标量、行尾注释。
- 不支持多行块（|/>）、锚点、复杂类型；这些场景请安装 PyYAML。
"""

from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional


def _strip_comment(text: str) -> str:
    """去掉行尾注释；引号内、内联结构内的 # 不误删"""
    quote = None
    depth = 0
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth = max(0, depth - 1)
        elif ch == "#" and depth == 0 and (i == 0 or text[i - 1].isspace()):
            return text[:i].rstrip()
    return text.rstrip()


def _split_top(text: str, sep: str = ",") -> List[str]:
    """按顶层分隔符切分，忽略引号/嵌套结构内的分隔符"""
    parts: List[str] = []
    buf: List[str] = []
    quote = None
    depth = 0
    for ch in text:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
        elif ch in "[{":
            depth += 1
            buf.append(ch)
        elif ch in "]}":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == sep and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _scalar(text: str) -> Any:
    """解析标量：内联字典 / 内联列表 / 引号串 / 数字 / 布尔 / 空"""
    text = _strip_comment(text).strip()
    if not text:
        return None
    # 内联字典 {k: v, ...}
    if text.startswith("{") and text.endswith("}"):
        inner = text[1:-1].strip()
        out: Dict[str, Any] = {}
        if not inner:
            return out
        for part in _split_top(inner):
            if ":" not in part:
                continue
            k, _, v = part.partition(":")
            out[_scalar(k.strip())] = _scalar(v.strip())
        return out
    # 内联列表 [a, b, c]
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        return [_scalar(x) for x in _split_top(inner)] if inner else []
    # 引号字符串
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        return text[1:-1]
    low = text.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if low in ("null", "~"):
        return None
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    return text


def _parse_block(lines: List[Tuple[int, str]], i: int, indent: int):
    """解析同一缩进层级的内容，返回 (值, 下一行索引)"""
    if i < len(lines) and lines[i][1].startswith("- ") and lines[i][0] == indent:
        result: List[Any] = []
        while i < len(lines) and lines[i][0] == indent and lines[i][1].startswith("- "):
            item = lines[i][1][2:].strip()
            i += 1
            if not item:
                if i < len(lines) and lines[i][0] > indent:
                    sub, i = _parse_block(lines, i, lines[i][0])
                    result.append(sub)
                else:
                    result.append(None)
            elif ":" in item and not item.startswith(("{", "[", '"', "'")):
                # 列表项为内联映射（如 "- { limit: 36000, rate: 0.03 }" 已在 _scalar 处理；
                # 这里处理 "- limit: 36000" 后跟缩进行 的块映射写法）
                node: Dict[str, Any] = {}
                k, _, v = item.partition(":")
                node[k.strip()] = _scalar(v.strip())
                if i < len(lines) and lines[i][0] > indent:
                    sub, i = _parse_block(lines, i, lines[i][0])
                    if isinstance(sub, dict):
                        node.update(sub)
                result.append(node)
            else:
                result.append(_scalar(item))
        return result, i

    result: Dict[str, Any] = {}
    while i < len(lines) and lines[i][0] == indent:
        content = lines[i][1]
        if content.startswith("- "):
            break
        if ":" not in content:
            i += 1
            continue
        key, _, rest = content.partition(":")
        key = key.strip()
        i += 1
        rest = rest.strip()
        if rest:
            result[key] = _scalar(rest)
        else:
            if i < len(lines) and lines[i][0] > indent:
                sub, i = _parse_block(lines, i, lines[i][0])
                result[key] = sub
            else:
                result[key] = {}
    return result, i


def mini_yaml_load(text: str) -> Dict[str, Any]:
    """零依赖 YAML 解析：映射/块列表/内联列表/内联字典/标量"""
    lines: List[Tuple[int, str]] = []
    for raw in text.splitlines():
        cleaned = _strip_comment(raw)
        if not cleaned.strip():
            continue
        lines.append((len(cleaned) - len(cleaned.lstrip(" ")), cleaned.strip()))
    if not lines:
        return {}
    value, _ = _parse_block(lines, 0, lines[0][0])
    return value if isinstance(value, dict) else {}


def load_yaml(path: Optional[str]) -> Dict[str, Any]:
    """读取 YAML：优先 PyYAML，缺失/异常降级 mini_yaml_load"""
    if not path:
        return {}
    p = Path(path)
    if not p.exists():
        return {}
    text = p.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
        return yaml.safe_load(text) or {}
    except ImportError:
        return mini_yaml_load(text)
    except Exception:
        return mini_yaml_load(text)


if __name__ == "__main__":
    import json
    import sys
    src = sys.argv[1] if len(sys.argv) > 1 else str(
        Path(__file__).resolve().parent.parent / "references" / "payroll_tax_rules.yaml")
    print(json.dumps(load_yaml(src), ensure_ascii=False, indent=2))
