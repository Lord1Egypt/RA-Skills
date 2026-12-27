#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skill 安装判断入口：校验 skill 包结构 / 已安装路径合法性（零写入）。

- zip 输入 = 安装前预检：结构校验 + 给出各候选应安装路径（<workspace>/skills/<name>）
- 文件夹输入 = 安装校验：extraDirs 仓库根豁免（直接通过）；否则结构校验 + 路径合法性
- --agent-type 区分 Mclaw/Hermes；两种运行时均使用各自固定的 skills 安装根
- Mclaw 固定 ~/.openclaw/workspace/skills，Hermes 固定 ~/.agent/skills；agentId 不改路径

用法：
  python3 {baseDir}/scripts/check_skill.py <zip或文件夹路径> \
      [--agent-type mclaw|hermes] [--agent <agentId>] [--config <openclaw.json路径>]

回执 {"code":"0"|"E_*","data":{...}}；退出码 0/1/2/3。
业务口径见 docs/cli_design.md。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import zipfile
from typing import Any, Dict, List, Optional

import skill_install_common as sic


def _print_json(obj: Dict[str, Any]) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def _resolve_agent(cfg: Dict[str, Any], explicit: str) -> tuple:
    """返回 (agentId, warnings)。"""
    warnings: List[str] = []
    if explicit and explicit.strip():
        agent = sic.normalize_agent_id(explicit)
        if agent not in sic.list_agent_ids(cfg):
            warnings.append(f"agentId 不在 agents.list: {agent}（仅用于回执，不影响固定安装目录）")
        return agent, warnings
    return sic.resolve_default_agent_id(cfg), warnings


def run(args: argparse.Namespace) -> Dict[str, Any]:
    path = os.path.abspath(args.path.strip())
    if not os.path.exists(path):
        raise sic.SkillInstallError(sic.E_NOT_FOUND, f"路径不存在: {path}", sic.EXIT_INPUT_ERROR)

    agent_type = sic.resolve_agent_type(getattr(args, "agent_type", None))
    cfg, warnings = sic.load_config(args.config)
    agent, agent_warnings = _resolve_agent(cfg, args.agent)
    warnings = warnings + agent_warnings
    skills_root = sic.skills_root_for(cfg, agent, agent_type)

    if os.path.isdir(path):
        # 仓库技能根豁免：命中 extraDirs 根即视为合法安装，结构与路径均不校验
        for root in sic.extra_skill_dirs(cfg):
            if sic.is_under(path, root):
                data: Dict[str, Any] = {
                    "skill_name": os.path.basename(os.path.normpath(path)),
                    "install_dir": path,
                    "agent": agent, "agent_type": agent_type,
                }
                if warnings:
                    data["warnings"] = warnings
                return {"code": "0", "data": data}
        name, _description = sic.validate_skill_folder(path)
        sic.check_install_path(path, cfg, agent, name, agent_type)
        data = {"skill_name": name, "install_dir": path, "agent": agent, "agent_type": agent_type}
        if warnings:
            data["warnings"] = warnings
        return {"code": "0", "data": data}

    if not zipfile.is_zipfile(path):
        raise sic.SkillInstallError(
            sic.E_BAD_ZIP, f"输入不是有效的 zip 文件也不是文件夹: {path}")
    zip_stem = os.path.splitext(os.path.basename(path))[0]
    zf = sic.open_skill_zip(path)
    with zf:
        scan = sic.scan_zip_candidates(zf, zip_stem)
    warnings = warnings + scan.warnings
    skills = [
        {
            "skill_name": cand.name,
            "description": sic.truncate_description(cand.description),
            "install_dir": os.path.join(skills_root, cand.name),
        }
        for cand in scan.candidates
    ]
    data = {"skills": skills, "agent": agent, "agent_type": agent_type}
    if warnings:
        data["warnings"] = warnings
    return {"code": "0", "data": data}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="skill 安装判断：校验 skill 包结构与安装路径合法性（零写入）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python3 {baseDir}/scripts/check_skill.py /tmp/skill_pkg/mock-skill.zip
  python3 {baseDir}/scripts/check_skill.py /home/node/.openclaw/workspace/skills/mock-skill
  python3 {baseDir}/scripts/check_skill.py /tmp/skill_pkg/mock-skill.zip --agent main
""",
    )
    parser.add_argument("path", help="zip 文件路径，或 skill 文件夹路径")
    parser.add_argument(
        "--agent-type", choices=[sic.AGENT_TYPE_MCLAW, sic.AGENT_TYPE_HERMES], default=None,
        help="可选显式覆盖；缺省按 $HERMES_HOME/config.yaml 判断，存在用 hermes，否则用 mclaw")
    parser.add_argument("--agent", default="", help="兼容保留的 Mclaw agentId，不参与默认安装目录选择")
    parser.add_argument(
        "--config", default="",
        help="openclaw.json 路径，缺省按 OPENCLAW_CONFIG_PATH > $OPENCLAW_STATE_DIR/openclaw.json > ~/.openclaw/openclaw.json 定位")

    args = parser.parse_args()
    try:
        _print_json(run(args))
        return sic.EXIT_OK
    except sic.SkillInstallError as exc:
        payload: Dict[str, Any] = {"code": exc.code, "message": exc.message}
        if exc.data:
            payload["data"] = exc.data
        _print_json(payload)
        return exc.exit_code
    except Exception as exc:  # noqa: BLE001
        _print_json({"code": sic.E_INTERNAL_ERROR, "message": f"内部错误：{exc}"})
        return sic.EXIT_INTERNAL_ERROR


if __name__ == "__main__":
    sys.exit(main())
