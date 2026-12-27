#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skill 安装包统一下载解压脚本（--url Mclaw downloadUrl / --zip 本地包）。

- 自动定位 zip 内的 skill 文件夹（多层包裹自动剥层；zip 根即 skill 也支持）
- zip 内含多个 skill 时逐个安装；任一失败回滚本次已创建的全部目录
- 安装结构校验对齐 openclaw 运行时（SKILL.md frontmatter description 非空等）
- 默认安装根按 --agent-type 固定路由：Mclaw 使用 ~/.openclaw/workspace/skills，
  Hermes 使用 ~/.agent/skills；显式 --skills-dir 优先，但命中 managed 覆盖根会被拒绝

用法：
  python3 {baseDir}/scripts/download_install.py \
      (--url "<downloadUrl>" --name "<skill_name>" | --zip "<本地zip路径>") \
      [--skills-dir <dir>] [--agent-type mclaw|hermes]
      [--agent <agentId>] [--config <路径>] [--force]

退出码（与 skill_center.py 保持一致）：
  0  成功
  1  输入参数错误
  2  业务失败（下载/解压/校验失败）
  3  内部错误

业务口径见 docs/cli_design.md。
"""

import argparse
import json
import os
import shutil
import sys
import tempfile
from typing import Any, Dict

import requests

import skill_install_common as sic

DOWNLOAD_TIMEOUT = int(os.getenv("MCLAW_DOWNLOAD_TIMEOUT", "120"))

EXIT_OK = sic.EXIT_OK
EXIT_INPUT_ERROR = sic.EXIT_INPUT_ERROR
EXIT_BUSINESS_ERROR = sic.EXIT_BUSINESS_ERROR
EXIT_INTERNAL_ERROR = sic.EXIT_INTERNAL_ERROR

E_MISSING_URL = "E_MISSING_URL"
E_MISSING_NAME = "E_MISSING_NAME"
E_INVALID_NAME = "E_INVALID_NAME"
E_MISSING_SOURCE = "E_MISSING_SOURCE"
E_INSTALL_FAILED = "E_INSTALL_FAILED"
E_INTERNAL_ERROR = "E_INTERNAL_ERROR"


class CliError(Exception):
    """网络下载失败等既有错误语义（E_INSTALL_FAILED）。"""

    def __init__(self, message: str, exit_code: int = EXIT_BUSINESS_ERROR):
        super().__init__(message)
        self.exit_code = exit_code


def _print_json(obj: Dict[str, Any]) -> None:
    """输出 JSON，确保中文字符不被转义。"""
    print(json.dumps(obj, ensure_ascii=False))


def _download_zip(url: str) -> str:
    """下载 zip 到临时文件，返回临时文件路径（用后删除）。"""
    try:
        resp = requests.get(url, stream=True, timeout=DOWNLOAD_TIMEOUT)
        resp.raise_for_status()
    except requests.exceptions.Timeout as exc:
        raise CliError(f"下载超时: {url}") from exc
    except requests.exceptions.RequestException as exc:
        raise CliError(f"下载失败: {exc}") from exc

    try:
        fd, tmp_path = tempfile.mkstemp(prefix="mclaw_skill_", suffix=".zip")
        with os.fdopen(fd, "wb") as f:
            for chunk in resp.iter_content(64 * 1024):
                if chunk:
                    f.write(chunk)
    except OSError as exc:
        raise CliError(f"写入临时文件失败: {exc}", EXIT_INTERNAL_ERROR) from exc
    return tmp_path


def _resolve_skills_dir(args: argparse.Namespace, cfg: Dict[str, Any]) -> str:
    """显式目录优先；否则按 Mclaw/Hermes 运行时解析 skills 根。"""
    agent_type = sic.resolve_agent_type(getattr(args, "agent_type", None))
    if args.skills_dir and args.skills_dir.strip():
        skills_dir = os.path.abspath(sic.expand_tilde(args.skills_dir.strip()))
        managed = sic.managed_skills_root()
        if sic.is_under(skills_dir, managed):
            agent = sic.normalize_agent_id(args.agent or None)
            correct = sic.skills_root_for(cfg, agent, agent_type)
            raise sic.SkillInstallError(
                sic.E_INVALID_PATH,
                f"--skills-dir 命中 managed 覆盖根（{managed}），个人 skill 不应安装在此；应安装到: {correct}",
                EXIT_BUSINESS_ERROR,
                {"install_dir": correct},
            )
        return skills_dir
    agent = sic.normalize_agent_id(args.agent or None)
    return sic.skills_root_for(cfg, agent, agent_type)


def cmd_install(args: argparse.Namespace) -> int:
    url = (args.url or "").strip()
    zip_arg = (args.zip or "").strip()
    name = (args.name or "").strip()

    if url and zip_arg:
        _print_json({"code": E_MISSING_SOURCE, "message": "--url 与 --zip 只能二选一"})
        return EXIT_INPUT_ERROR
    if not url and not zip_arg:
        _print_json({
            "code": E_MISSING_SOURCE,
            "message": "必须提供 --url（Mclaw downloadUrl）或 --zip（本地 zip 路径）"})
        return EXIT_INPUT_ERROR
    if url and not name:
        _print_json({"code": E_MISSING_NAME, "message": "必须提供 --name（skill 目录名）"})
        return EXIT_INPUT_ERROR
    if name:
        try:
            sic.validate_skill_dir_name(name)
        except sic.SkillInstallError:
            _print_json({"code": E_INVALID_NAME, "message": f"非法的 skill 目录名: {name}"})
            return EXIT_INPUT_ERROR

    try:
        agent_type = sic.resolve_agent_type(getattr(args, "agent_type", None))
        cfg, _warnings = sic.load_config(args.config)
        skills_dir = _resolve_skills_dir(args, cfg)
    except sic.SkillInstallError as exc:
        _print_json({"code": exc.code, "message": exc.message,
                     **({"data": exc.data} if exc.data else {})})
        return exc.exit_code

    tmp_zip = ""
    try:
        if url:
            zip_src = tmp_zip = _download_zip(url)
        else:
            zip_src = zip_arg
            if not os.path.isfile(zip_arg):
                _print_json({"code": sic.E_NOT_FOUND, "message": f"路径不存在: {zip_arg}"})
                return EXIT_INPUT_ERROR

        zip_stem = os.path.splitext(os.path.basename(zip_src))[0]
        zf = sic.open_skill_zip(zip_src)
        with zf:
            scan = sic.scan_zip_candidates(zf, zip_stem)
            if name and len(scan.candidates) > 1:
                _print_json({
                    "code": E_INVALID_NAME,
                    "message": "zip 内含多个 skill，--name 仅支持单候选；如需一次装多个请用 --zip 且不传 --name"})
                return EXIT_INPUT_ERROR
            if name:
                sic.rename_candidate(scan, name)
            installed = sic.install_zip_candidates(zf, scan, skills_dir, args.force)

        if url:
            single = installed[0]
            stripped_root = scan.candidates[0].prefix or None
            _print_json({
                "code": "0",
                "data": {
                    "status": "success",
                    "skill_name": single["skill_name"],
                    "install_dir": single["install_dir"],
                    "agent_type": agent_type,
                    "stripped_root": stripped_root,
                    "message": f"安装成功：{single['skill_name']} -> {single['install_dir']}",
                },
            })
        else:
            skills = [
                {"skill_name": i["skill_name"], "install_dir": i["install_dir"],
                 "message": i["message"]}
                for i in installed
            ]
            names = ", ".join(i["skill_name"] for i in installed)
            _print_json({
                "code": "0",
                "data": {
                    "status": "success",
                    "agent_type": agent_type,
                    "skills": skills,
                    "message": f"安装成功：{names} -> {skills_dir}",
                },
            })
        return EXIT_OK
    except sic.SkillInstallError as exc:
        _print_json({"code": exc.code, "message": exc.message,
                     **({"data": exc.data} if exc.data else {})})
        return exc.exit_code
    except CliError as exc:
        _print_json({"code": E_INSTALL_FAILED, "message": str(exc)})
        return exc.exit_code
    except Exception as exc:  # noqa: BLE001
        _print_json({"code": E_INTERNAL_ERROR, "message": f"内部错误：{exc}"})
        return EXIT_INTERNAL_ERROR
    finally:
        if tmp_zip:
            try:
                os.remove(tmp_zip)
            except OSError:
                pass


def main() -> int:
    # 保证 stdout 使用 UTF-8 编码，避免 Windows 终端下中文乱码
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="skill 安装包统一下载解压（自动定位 zip 内 skill 文件夹，多个 skill 可一次装完）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  # Mclaw 渠道（downloadUrl 下载安装，--name 必填）
  python3 {baseDir}/scripts/download_install.py \\
      --url "https://example.com/pkg/ai-photo-retouch.zip" \\
      --name "ai-photo-retouch"

  # 本地 zip（中国移动云盘自传 skill，下载后安装；--name 缺省取 frontmatter name）
  python3 {baseDir}/scripts/download_install.py --zip "/tmp/skill_pkg/mock-skill.zip"
  python3 {baseDir}/scripts/download_install.py --zip "/tmp/skill_pkg/mock-skill.zip" --force
  python3 {baseDir}/scripts/download_install.py --zip "/tmp/skill_pkg/mock-skill.zip" --agent-type hermes
""",
    )
    parser.add_argument("--url", default="",
                        help="Mclaw 详情接口返回的 downloadUrl（与 --zip 二选一）")
    parser.add_argument("--zip", default="",
                        help="本地 zip 路径（与 --url 二选一）")
    parser.add_argument("--name", default="",
                        help="skill 目录名；--url 模式必填，--zip 模式缺省取 frontmatter name")
    parser.add_argument(
        "--skills-dir", default="",
        help="skills 根目录；缺省按 agent-type 解析（命中 managed 覆盖根会被拒绝）")
    parser.add_argument(
        "--agent-type", choices=[sic.AGENT_TYPE_MCLAW, sic.AGENT_TYPE_HERMES], default=None,
        help="可选显式覆盖；缺省按 $HERMES_HOME/config.yaml 判断，存在用 hermes，否则用 mclaw")
    parser.add_argument("--agent", default="",
                        help="兼容保留的 Mclaw agentId，不参与默认安装目录选择")
    parser.add_argument(
        "--config", default="",
        help="openclaw.json 路径，缺省按 OPENCLAW_CONFIG_PATH > $OPENCLAW_STATE_DIR/openclaw.json"
             " > ~/.openclaw/openclaw.json 定位")
    parser.add_argument("--force", action="store_true", help="目标目录已存在时先删除再安装")

    args = parser.parse_args()
    try:
        return cmd_install(args)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else EXIT_INPUT_ERROR
    except Exception as exc:  # noqa: BLE001
        _print_json({"code": E_INTERNAL_ERROR, "message": f"内部错误：{exc}"})
        return EXIT_INTERNAL_ERROR


if __name__ == "__main__":
    sys.exit(main())
