"""na_schema.py — 把各脚本的 ``build_parser()`` 反射成 JSON Schema。

参数只有一处真源：脚本里的 argparse。这里不重复声明任何参数，只做
「argparse Action → JSON Schema」的翻译，所以 CLI 与将来的 MCP tool 定义
不可能漂移——谁改了参数，schema 自动跟着变。

用法（当库用，不是 CLI）：

    from novel_atlas.schema import all_tools, tools_for
    all_tools()          # → [{"name": "chunk", "description": ..., "inputSchema": {...}}, ...]
    tools_for("audit")   # → 6 个 tool，每个动作一个

三个刻意的取舍：

- **位置参数**（``realms check`` 的 ``spec``）在 MCP 里没有对应概念，转成
  required 属性。
- **SUPPRESS 隐藏的参数**（子 parser 上的 ``--json``）不进 schema：它已由主
  parser 提供，重复出现只会让模型以为要传两次。
- **子命令拆成独立 tool**：``audit_list`` / ``realms_check`` 这种粒度，每个
  tool 只带自己那几个字段，而不是把 15 个子命令的参数平铺到一个 tool 上。
- **绝对路径的默认值不进 schema**：它随安装位置变，发出去等于给客户端一个
  错的固定值（``build --template`` 的默认值就是 ``<skill>/template/viewer.html``）。
"""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

#: 六个流程里实际会跑的脚本（对应 SKILL.md 的最短路径）
FLOW_SCRIPTS = ("chunk", "catalog", "lint_batch", "merge", "realms", "mentions",
                "place_levels", "validate", "build", "audit")
#: 其余用户可见脚本
#: accuracy 是仓库侧的评测工具（需要 gold set，且只对已标注的书有意义），不随包分发。
EXTRA_SCRIPTS = ("anomalies", "compare", "export", "failures", "project",
                 "seek", "atlas_map", "map_levels", "snapshot")
#: 对外暴露成 tool 的脚本。pack_skill / sync_skills 是仓库维护工具，不在此列。
TOOL_SCRIPTS = FLOW_SCRIPTS + EXTRA_SCRIPTS


def load_parser(script: str) -> argparse.ArgumentParser:
    """导入 ``<script>.py`` 并调用它的 ``build_parser()``。"""
    module = importlib.import_module(script)
    build = getattr(module, "build_parser", None)
    if build is None:
        raise AttributeError(f"{script}.py 没有 build_parser()，无法反射参数")
    return build()


def is_hidden(action: argparse.Action) -> bool:
    """``help=SUPPRESS`` 的参数不对外暴露（如子 parser 上重复的 ``--json``）。"""
    return action.help is argparse.SUPPRESS or action.dest == "help"


def subparsers_of(parser: argparse.ArgumentParser) -> dict:
    for action in parser._actions:  # noqa: SLF001  argparse 没有公开的枚举接口
        if isinstance(action, argparse._SubParsersAction):  # noqa: SLF001
            return dict(action.choices)
    return {}


def subcommand_helps(parser: argparse.ArgumentParser) -> dict:
    """``add_parser(name, help=...)`` 的文案落在父 parser 的 _choices_actions 上，
    不在子 parser 的 description 里。不取出来，每个 tool 的描述就只剩名字。"""
    for action in parser._actions:  # noqa: SLF001
        if isinstance(action, argparse._SubParsersAction):  # noqa: SLF001
            return {c.dest: c.help for c in action._choices_actions
                    if getattr(c, "help", None)}
    return {}


def action_schema(action: argparse.Action) -> dict:
    """把一个 Action 翻成 JSON Schema 片段。"""
    spec: dict = {}
    nargs = action.nargs
    if isinstance(action, (argparse._StoreTrueAction, argparse._StoreFalseAction)):  # noqa: SLF001
        spec["type"] = "boolean"
    elif action.choices:
        spec["type"] = "string"
        spec["enum"] = [str(c) for c in action.choices]
    elif isinstance(nargs, int) and nargs > 1:
        # 固定长度多值（snapshot --diff A B）
        item = "integer" if action.type is int else "string"
        spec["type"] = "array"
        spec["items"] = {"type": item}
        spec["minItems"] = spec["maxItems"] = nargs
    elif nargs in ("*", "+"):
        spec["type"] = "array"
        spec["items"] = {"type": "integer" if action.type is int else "string"}
    elif action.type is int:
        spec["type"] = "integer"
        spec = {**spec, **({"default": action.default}
                           if isinstance(action.default, int) else {})}
    else:
        spec["type"] = "string"

    if action.help and action.help is not argparse.SUPPRESS:
        spec["description"] = action.help
    default = action.default
    if ("default" not in spec and default not in (None, argparse.SUPPRESS)
            and not isinstance(default, bool)
            # 绝对路径的默认值不进 schema：它随安装位置变（build --template 就是
            # <skill>/template/viewer.html），写进去等于给客户端一个错的固定值
            and not (isinstance(default, str) and Path(default).is_absolute())):
        spec["default"] = default
    return spec


def parser_schema(parser: argparse.ArgumentParser) -> dict:
    """一个 parser 的参数 → ``{"type": "object", "properties": ...}``。"""
    props, required = {}, []
    for action in parser._actions:  # noqa: SLF001
        if isinstance(action, argparse._SubParsersAction) or is_hidden(action):  # noqa: SLF001
            continue
        props[action.dest] = action_schema(action)
        if action.required:
            required.append(action.dest)
    schema: dict = {"type": "object", "properties": props,
                    "additionalProperties": False}
    if required:
        schema["required"] = sorted(required)
    return schema


def tools_for(script: str) -> list[dict]:
    """一个脚本 → 一到多个 tool 定义。有子命令就按子命令拆开。"""
    parser = load_parser(script)
    base = parser_schema(parser)
    subs = subparsers_of(parser)
    if not subs:
        return [{"name": script, "description": parser.description or script,
                 "inputSchema": base}]

    tools = []
    helps = subcommand_helps(parser)
    for name, sub in subs.items():
        schema = parser_schema(sub)
        # 主 parser 上的 --book / --json 对每个子命令都成立，继承下去
        for key, value in base["properties"].items():
            schema["properties"].setdefault(key, value)
        if base.get("required"):
            schema["required"] = sorted(
                set(schema.get("required") or []) | set(base["required"]))
        # tool 名里的连字符换成下划线：`audit_web-plan` 在各家客户端上都能用，
        # 但混着两种分隔符没必要
        tools.append({
            "name": f"{script}_{name.replace('-', '_')}",
            "description": helps.get(name) or sub.description or f"{script} {name}",
            "inputSchema": schema,
        })
    return tools


def all_tools(scripts=None) -> list[dict]:
    """默认把 TOOL_SCRIPTS 全部展开成 tool 定义。"""
    tools = []
    for script in (scripts or TOOL_SCRIPTS):
        tools.extend(tools_for(script))
    return tools


def total_fields(tools) -> int:
    """所有 tool 的字段总数，用来估算常驻 context 体积。"""
    return sum(len(t["inputSchema"]["properties"]) for t in tools)
