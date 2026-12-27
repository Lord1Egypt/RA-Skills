#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cm-skill-center CLI

搜索、查看并准备安装 Mclaw / ClawHub skills。
当前 Mclaw 侧接口仅开放：
  - POST /richlifeApp/api/openclaw/skill/search
  - POST /richlifeApp/api/openclaw/skill/detail

因此 Mclaw 安装动作不在服务端完成；本 CLI 仅返回详情中的 downloadUrl，
由上层平台或用户自行完成落盘安装。ClawHub 搜索通过公开 HTTP API 完成，
安装仍通过本地 `clawhub` CLI 完成。

用法：
  python3 {baseDir}/scripts/skill_center.py search "<keyword>" \
      [--channel mclaw|clawhub|all] \
      [--page-cursor <cursor>]

  python3 {baseDir}/scripts/skill_center.py detail \
      --skill-id <skillId> \
      --version-id <versionId>

  python3 {baseDir}/scripts/skill_center.py install "<skill-id>" \
      --channel mclaw|clawhub \
      [--skill-name <skillName>] \
      [--version-id <mclaw-version-id>] \
      [--version <clawhub-version>] \
      [--agent-type mclaw|hermes] \
      [--confirm]

退出码：
  0  成功
  1  输入参数错误
  2  业务失败（搜索/安装失败）
  3  内部错误
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional

import requests

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# 使用 append 而非 insert(0)：避免本目录内同名文件抢在标准库/站点包之前被导入
if _SCRIPT_DIR not in sys.path:
    sys.path.append(_SCRIPT_DIR)


def _resolve_lib_root(name: str) -> str:
    """定位平台公共库目录，返回首个存在的候选路径。

    兼容两种安装形态：
    - 平台镜像：<skills>/cm_skill_center/scripts -> <skills>/<name>
    - 独立安装：<workspace>/skills/cm_skill_center/scripts -> 回退到平台固定路径
    """
    candidates = [
        os.path.abspath(os.path.join(_SCRIPT_DIR, "..", "..", name)),
        os.path.abspath(os.path.join(_SCRIPT_DIR, "..", "..", "..", name)),
        f"/opt/openclaw/cmcc/skills/{name}",
    ]
    for path in candidates:
        if os.path.isdir(path):
            return path
    return candidates[-1]


# common 公共库（mclaw.api.auth 所在）与 common_auth（get_kb_auth_header 所在）
# 同样使用 append，防止这些目录中的同名模块遮蔽标准库
_COMMON_ROOT = _resolve_lib_root("common")
if _COMMON_ROOT not in sys.path:
    sys.path.append(_COMMON_ROOT)
_COMMON_AUTH_ROOT = _resolve_lib_root("common_auth")
if _COMMON_AUTH_ROOT not in sys.path:
    sys.path.append(_COMMON_AUTH_ROOT)

import skill_install_common  # noqa: E402
from mclaw.api.auth import get_skill_auth  # noqa: E402

try:  # get_kb_auth_header 在 common_auth 定义；历史版本曾错误地从 mclaw.api.auth 导入
    from cm_cloud_auth import get_kb_auth_header  # noqa: E402
    _KB_AUTH_SOURCE = "cm_cloud_auth"
except ImportError:  # 回退：部分版本在 mclaw.api.auth 中提供
    from mclaw.api.auth import get_kb_auth_header  # type: ignore # noqa: E402
    _KB_AUTH_SOURCE = "mclaw.api.auth"

SUCCESS_CODES = {"0", "0000", "200"}
DEFAULT_TIMEOUT = int(os.getenv("MCLAW_TIMEOUT", "10"))
MAX_PER_CHANNEL = 20
DISPLAY_LIMIT = 10

EXIT_OK = 0
EXIT_INPUT_ERROR = 1
EXIT_BUSINESS_ERROR = 2
EXIT_INTERNAL_ERROR = 3


class CliError(Exception):
    """带语义化退出码的 CLI 异常。"""

    def __init__(self, message: str, exit_code: int = EXIT_BUSINESS_ERROR):
        super().__init__(message)
        self.exit_code = exit_code


def _print_json(obj: Any) -> None:
    """输出 JSON，确保中文字符不被转义。"""
    print(json.dumps(obj, ensure_ascii=False))


def _get_host() -> str:
    """从公共库获取 HOST。"""
    return get_skill_auth().host


def _auth_headers() -> Dict[str, str]:
    """构造 Mclaw 请求头。"""
    headers = dict(get_kb_auth_header())
    headers["x-yun-api-version"] = "v1"
    headers["Content-Type"] = "application/json"
    return headers


def _url(path: str) -> str:
    """拼接 Mclaw API 地址。"""
    return f"{_get_host()}/richlifeApp/api/openclaw/skill/{path.lstrip('/')}"


def _mclaw_request(method: str, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """发送 Mclaw HTTP 请求并校验响应。"""
    try:
        resp = requests.request(
            method=method.upper(),
            url=_url(path),
            json=payload,
            headers=_auth_headers(),
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
    except requests.exceptions.Timeout as exc:
        raise CliError(f"请求超时: {path}", EXIT_BUSINESS_ERROR) from exc
    except requests.exceptions.RequestException as exc:
        raise CliError(f"请求异常: {exc}", EXIT_BUSINESS_ERROR) from exc

    try:
        result = resp.json()
    except ValueError as exc:
        raise CliError(f"响应解析失败: {exc}", EXIT_INTERNAL_ERROR) from exc

    code = str(result.get("code", ""))
    if code not in SUCCESS_CODES:
        raise CliError(
            f"接口错误: code={code}, message={result.get('message', '')}",
            EXIT_BUSINESS_ERROR,
        )

    return result.get("data", {})


def _get_openclaw_id() -> str:
    """读取 OPENCLAW_ID 环境变量，缺失则报错。"""
    openclaw_id = os.getenv("OPENCLAW_ID", "").strip()
    if not openclaw_id:
        raise CliError(
            "未配置 OPENCLAW_ID 环境变量，无法调用 /richlifeApp/api/openclaw/skill/search",
            EXIT_INPUT_ERROR,
        )
    return openclaw_id


def _normalize_mclaw_skill(item: Dict[str, Any]) -> Dict[str, Any]:
    """将 Mclaw 接口字段归一化为内部 skill 结构。"""
    skill_id = item.get("skillId") or ""
    name = item.get("skillName") or skill_id
    display_name = item.get("displayName") or name
    source_type = item.get("sourceType", "OFFICIAL")
    return {
        "skill_id": skill_id,
        "name": name,
        "display_name": display_name,
        "description": item.get("summary") or "",
        "version": item.get("latestVersion") or "latest",
        "author": "cmcc" if source_type == "OFFICIAL" else "clawhub",
        "channel": "mclaw",
        "installed": bool(item.get("installed", False)),
        "source_type": source_type,
        "version_id": item.get("versionId"),
        "category": item.get("category", ""),
        "category_name": item.get("categoryName", ""),
        "download_count": item.get("downloadCount") or 0,
        "stars": item.get("stars", 0),
        "disabled": bool(item.get("disabled", False)),
        "default_install_flag": bool(item.get("defaultInstallFlag", False)),
    }


def _search_mclaw_page(
    keyword: str,
    page_cursor: str,
    page_size: int = 20,
) -> Dict[str, Any]:
    """单次 Mclaw 搜索请求。"""
    payload: Dict[str, Any] = {
        "keyword": keyword or "",
        "pageInfo": {
            "pageSize": page_size,
            "pageCursor": page_cursor or "",
            "needTotalCount": 0,
        },
        "openclawId": _get_openclaw_id(),
    }

    data = _mclaw_request("POST", "/search", payload)
    skills = [_normalize_mclaw_skill(s) for s in data.get("list", [])]
    return {
        "skills": skills,
        "has_more": bool(data.get("nextPageCursor")),
        "next_page_cursor": data.get("nextPageCursor", ""),
    }


def search_mclaw(
    keyword: str = "",
    max_results: int = MAX_PER_CHANNEL,
    page_cursor: str = "",
) -> Dict[str, Any]:
    """Mclaw 技能搜索，游标循环，最多取 max_results 条。"""
    all_skills: List[Dict[str, Any]] = []
    seen_names: set = set()
    has_more = False
    next_cursor = ""
    max_pages = 5  # 安全上限，防止异常情况下无限翻页

    for _ in range(max_pages):
        if len(all_skills) >= max_results:
            break

        result = _search_mclaw_page(keyword, page_cursor)
        for s in result.get("skills", []):
            name = s.get("name", "")
            if name and name in seen_names:
                continue
            if name:
                seen_names.add(name)
            s.setdefault("channel", "mclaw")
            all_skills.append(s)
            if len(all_skills) >= max_results:
                break

        if not result.get("has_more"):
            has_more = False
            next_cursor = ""
            break

        page_cursor = result.get("next_page_cursor", "")
        has_more = True
        next_cursor = page_cursor

    # 接口还有更多页，或本次取回数量超过展示上限，都需要提示用户可查看更多信息
    has_more = len(all_skills) > DISPLAY_LIMIT or (has_more and len(all_skills) >= max_results)
    return {
        "skills": all_skills[:max_results],
        "has_more": has_more,
        "next_page_cursor": next_cursor if has_more else "",
    }


def detail_mclaw(skill_id: str, version_id: Any) -> Dict[str, Any]:
    """Mclaw 技能详情。"""
    payload: Dict[str, Any] = {
        "skillId": skill_id,
        "versionId": version_id,
    }
    openclaw_id = os.getenv("OPENCLAW_ID", "").strip()
    if openclaw_id:
        payload["openclawId"] = openclaw_id

    data = _mclaw_request("POST", "/detail", payload)
    normalized = _normalize_mclaw_skill(data)
    normalized["download_url"] = data.get("downloadUrl", "")
    return normalized


def _normalize_clawhub_skill(item: Dict[str, Any]) -> Dict[str, Any]:
    """将 ClawHub 接口字段归一化为内部 skill 结构。

    同时兼容 ClawHub HTTP API（/api/v1/search）与旧版 CLI JSON 的字段命名。
    """
    slug = item.get("slug") or ""
    owner = item.get("ownerHandle") or ""
    if not owner:
        raw_owner = item.get("owner")
        if isinstance(raw_owner, dict):
            owner = raw_owner.get("handle") or ""
        elif isinstance(raw_owner, str):
            owner = raw_owner
    display_name = item.get("displayName") or slug
    skill_id = f"@{owner}/{slug}" if owner and slug else slug
    version = item.get("version")
    if not version:
        version = "latest"
    description = item.get("summary") or item.get("description") or ""
    relevance = item.get("score") if item.get("score") is not None else item.get("relevance", 0.0)
    return {
        "skill_id": skill_id,
        "slug": slug,
        "owner": owner,
        "name": slug,
        "display_name": display_name,
        "description": description,
        "version": version,
        "author": owner,
        "channel": "clawhub",
        "installed": False,
        "relevance": relevance,
    }


def search_clawhub(keyword: str = "", max_results: int = MAX_PER_CHANNEL) -> Dict[str, Any]:
    """ClawHub 技能搜索（HTTP API），最多返回前 max_results 条。

    v0.23.0 起 clawhub CLI 的 search 子命令已移除 --json 参数，且默认输出为
    文本表格，字段不全。为保持稳定，直接调用 ClawHub /api/v1/search 公开接口。
    """
    registry = os.getenv("CLAWHUB_REGISTRY", "https://clawhub.ai").rstrip("/")
    url = f"{registry}/api/v1/search"
    params: Dict[str, Any] = {
        "q": keyword or "",
        "limit": max_results,
    }

    try:
        resp = requests.get(
            url,
            params=params,
            headers={"User-Agent": "cm-skill-center"},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
    except requests.exceptions.Timeout as exc:
        raise CliError(f"ClawHub 搜索请求超时：{exc}", EXIT_BUSINESS_ERROR) from exc
    except requests.exceptions.RequestException as exc:
        raise CliError(f"ClawHub 搜索请求异常：{exc}", EXIT_BUSINESS_ERROR) from exc

    try:
        raw = resp.json()
    except ValueError as exc:
        raise CliError(f"ClawHub 搜索响应解析失败：{exc}", EXIT_INTERNAL_ERROR) from exc

    skills = raw.get("results", []) if isinstance(raw, dict) else raw if isinstance(raw, list) else []

    normalized = []
    seen_slugs: set = set()
    for s in skills:
        skill = _normalize_clawhub_skill(s)
        if skill["slug"] and skill["slug"] in seen_slugs:
            continue
        if skill["slug"]:
            seen_slugs.add(skill["slug"])
        normalized.append(skill)

    has_more = len(normalized) > max_results
    return {
        "skills": normalized[:max_results],
        "has_more": has_more,
    }


# ClawHub skill_id 白名单：仅允许 @owner/slug 或 slug，字符限字母数字及 _ . -
# 既保证落盘路径可预测，也防止 '..'、绝对路径等路径穿越
SKILL_ID_RE = re.compile(
    r"^(?:@(?P<owner>(?!\.{1,2}/)[A-Za-z0-9_.-]+)/)?(?P<slug>(?!\.{1,2}$)[A-Za-z0-9_.-]+)$"
)


def _to_scoped_clawhub_dir(workspace: str, owner: Optional[str], slug: str) -> str:
    """安装成功后把 skill 目录归一到 scoped 布局 skills/@owner/slug/。

    目标布局与 openclaw 平台约定一致：带 scope 的 skill 必须位于
    skills/@owner/slug/（例如 skills/@nidhovo1/03/）。不同 clawhub CLI
    版本的落盘行为不同：有的版本直接落盘 scoped 目录，有的版本（如 v0.23.0）
    落盘到扁平的 skills/<slug>/。本函数兼容两种情况：扁平目录存在则移动到
    scoped 目录（scoped 已存在旧目录则先删除覆盖）；扁平目录不存在则视 CLI
    已原生落盘 scoped 目录，直接采用。无 scope 时返回 skills/<slug>/。返回最终安装目录路径（无论是否发生移动）。
    """
    skills_dir = os.path.join(workspace, "skills")
    if not owner:
        return os.path.join(skills_dir, slug)
    scoped_dir = os.path.join(skills_dir, f"@{owner}", slug)
    flat_dir = os.path.join(skills_dir, slug)
    # 优先处理扁平目录：重装时 scoped 可能已存在，若先判 scoped 提前返回，
    # 会把 CLI 新装的扁平目录漏留在 skills/ 根下
    if os.path.isdir(flat_dir):
        if os.path.exists(scoped_dir):
            shutil.rmtree(scoped_dir)
        os.makedirs(os.path.join(skills_dir, f"@{owner}"), exist_ok=True)
        shutil.move(flat_dir, scoped_dir)
    return scoped_dir


def install_clawhub(skill_id: str, version: Optional[str] = None,
                    agent_type: Optional[str] = None) -> Dict[str, Any]:
    """ClawHub 技能安装（本地 CLI）：clawhub install @owner/slug。

    Mclaw 固定使用 ~/.openclaw/workspace，Hermes 固定使用 ~/.agent 作为 cwd，
    因而分别落入 ~/.openclaw/workspace/skills 与 ~/.agent/skills。安装成功后统一归一到 scoped
    目录布局 skills/@owner/slug/（无 scope 时为 skills/<slug>/）：
    部分 clawhub CLI 版本（如 v0.23.0）落盘的是扁平目录 skills/<slug>/，
    此时脚本会将其移动到 scoped 目录。安装后校验最终目录必须位于当前运行时
    的 workspace/skills 之内，越界或无法确认目录均按失败处理。
    """
    m = SKILL_ID_RE.match(skill_id.strip())
    if not m:
        raise CliError(
            f"非法的 ClawHub skill_id: {skill_id}（仅支持 @owner/slug 或 slug，字符限字母数字及 _ . -）",
            EXIT_INPUT_ERROR,
        )
    owner = m.group("owner")
    slug = m.group("slug")

    cli = shutil.which("clawhub")
    if not cli:
        raise CliError("未检测到 clawhub CLI。请先运行：npm i -g clawhub", EXIT_BUSINESS_ERROR)

    args = [cli, "install", skill_id]
    if version:
        args.extend(["--version", version])

    # 先确定运行时，再选择各自的固定安装 workspace。
    runtime = skill_install_common.resolve_agent_type(agent_type)
    _cfg, _cfg_warnings = skill_install_common.load_config()
    workspace = skill_install_common.resolve_agent_workspace(_cfg, agent_type=runtime)
    os.makedirs(workspace, exist_ok=True)

    # 仅传递必需的环境变量，不把整个进程环境交给子进程
    _ALLOW_ENV = (
        "PATH", "HOME", "USERPROFILE", "TMPDIR", "TMP", "TEMP",
        "LANG", "LC_ALL", "SYSTEMROOT", "COMSPEC",
        "OPENCLAW_STATE_DIR", "OPENCLAW_CONFIG_PATH", "CLAWHUB_SITE", "CLAWHUB_WORKDIR",
    )
    env = {k: os.environ[k] for k in _ALLOW_ENV if k in os.environ}
    env["CLAWHUB_REGISTRY"] = env.get("CLAWHUB_REGISTRY") or "https://clawhub.ai"
    proc = subprocess.run(
        args,
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
        timeout=120,
        env=env,
        cwd=workspace,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or "未知错误"
        raise CliError(f"clawhub install 失败：{err}", EXIT_BUSINESS_ERROR)

    # 统一归一到 scoped 布局：skills/@owner/slug/（无 scope 时为 skills/<slug>/）
    install_dir = _to_scoped_clawhub_dir(workspace, owner, slug)

    # 硬性约束：最终安装目录必须位于当前运行时的 skills 根目录之内，
    # 越界或找不到目录均视为失败
    skills_root = os.path.join(workspace, "skills")
    root_real = os.path.realpath(skills_root)
    dir_real = os.path.realpath(install_dir)
    if not dir_real.startswith(root_real + os.sep):
        raise CliError(
            f"安装目录越界：{dir_real} 不在 {root_real} 之下",
            EXIT_BUSINESS_ERROR,
        )
    if not os.path.isdir(install_dir):
        cli_out = proc.stdout.strip() or proc.stderr.strip() or "无输出"
        raise CliError(
            f"无法在 {skills_root} 下确认安装结果（{slug}），按失败处理。clawhub 输出：{cli_out}",
            EXIT_BUSINESS_ERROR,
        )

    return {
        "skill_id": skill_id,
        "skill_name": slug,
        "version": version or "latest",
        "channel": "clawhub",
        "status": "success",
        "agent_type": runtime,
        "install_dir": install_dir,
        "message": f"安装成功：{slug} -> {install_dir}",
    }


def _index_skills(skills: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """为技能列表添加从 1 开始的索引，返回新列表避免意外修改原对象。"""
    return [{**skill, "index": idx} for idx, skill in enumerate(skills, start=1)]


def cmd_search(args: argparse.Namespace) -> int:
    """search 子命令实现。"""
    keyword = args.keyword or ""
    channel = args.channel
    page_cursor = getattr(args, "page_cursor", "") or ""
    errors: List[str] = []
    mclaw_result: Dict[str, Any] = {"skills": [], "has_more": False, "next_page_cursor": ""}
    clawhub_result: Dict[str, Any] = {"skills": [], "has_more": False}

    if channel in ("all", "mclaw"):
        try:
            mclaw_result = search_mclaw(
                keyword=keyword,
                max_results=MAX_PER_CHANNEL,
                page_cursor=page_cursor,
            )
        except Exception as exc:
            errors.append(f"Mclaw 搜索异常：{exc}")

    if channel in ("all", "clawhub"):
        try:
            clawhub_result = search_clawhub(keyword=keyword, max_results=MAX_PER_CHANNEL)
        except Exception as exc:
            errors.append(f"ClawHub 搜索异常：{exc}")

    mclaw_skills = mclaw_result.get("skills", [])
    clawhub_skills = clawhub_result.get("skills", [])

    # 跨渠道去重：Mclaw 优先
    mclaw_names = {
        (s.get("name") or s.get("skill_id") or "").lower()
        for s in mclaw_skills
        if s.get("name") or s.get("skill_id")
    }
    clawhub_skills = [
        s for s in clawhub_skills
        if (s.get("slug") or "").lower() not in mclaw_names
    ]

    mclaw_skills = _index_skills(mclaw_skills)
    clawhub_skills = _index_skills(clawhub_skills)

    if not mclaw_skills and not clawhub_skills:
        _print_json({
            "code": "E_NO_RESULTS",
            "message": " ".join(errors) if errors else "未找到相关 skill，建议换个关键词试试。",
        })
        return EXIT_OK

    _print_json({
        "code": "0",
        "data": {
            "mclaw_skills": mclaw_skills,
            "clawhub_skills": clawhub_skills,
            "mclaw_has_more": mclaw_result.get("has_more", False) or len(mclaw_skills) > DISPLAY_LIMIT,
            "clawhub_has_more": clawhub_result.get("has_more", False) or len(clawhub_skills) > DISPLAY_LIMIT,
            "mclaw_next_cursor": mclaw_result.get("next_page_cursor", ""),
            "keyword": keyword,
            "channel": channel,
        },
        "warnings": errors,
    })
    return EXIT_OK


def cmd_detail(args: argparse.Namespace) -> int:
    """detail 子命令实现。"""
    skill_id = args.skill_id
    version_id = args.version_id

    try:
        info = detail_mclaw(skill_id, version_id)
    except Exception as exc:
        _print_json({"code": "E_DETAIL_FAILED", "message": str(exc)})
        return EXIT_BUSINESS_ERROR

    _print_json({"code": "0", "data": info})
    return EXIT_OK


def _lookup_mclaw_by_name(skill_name: str) -> Optional[Dict[str, Any]]:
    """按 skillName 搜索 Mclaw 并返回匹配项（大小写不敏感）。"""
    result = search_mclaw(keyword=skill_name, max_results=MAX_PER_CHANNEL)
    target = skill_name.lower()
    for s in result.get("skills", []):
        if (s.get("name") or "").lower() == target:
            return s
        if (s.get("skill_id") or "").lower() == target:
            return s
        if (s.get("display_name") or "").lower() == target:
            return s
    return None


def cmd_install(args: argparse.Namespace) -> int:
    """install 子命令实现。"""
    skill_id = args.skill_id
    skill_name = args.skill_name
    channel = args.channel
    version = args.version
    version_id = args.version_id
    confirm = args.confirm
    agent_type = skill_install_common.resolve_agent_type(getattr(args, "agent_type", None))

    if channel == "mclaw":
        target_id = skill_id
        target_version_id = version_id

        # 传了 skill-name 但没传 version-id：内部搜索反查
        if skill_name and not target_version_id:
            found = _lookup_mclaw_by_name(skill_name)
            if not found:
                _print_json({
                    "code": "E_SKILL_NOT_FOUND",
                    "message": f"未找到名为 '{skill_name}' 的 Mclaw skill",
                })
                return EXIT_BUSINESS_ERROR
            target_id = found.get("skill_id") or skill_name
            target_version_id = found.get("version_id")

        if not target_version_id:
            _print_json({
                "code": "E_MISSING_VERSION_ID",
                "message": "Mclaw 渠道安装必须提供 --version-id（或 --skill-name 让 CLI 内部反查）",
            })
            return EXIT_INPUT_ERROR

        try:
            info = detail_mclaw(target_id, target_version_id)
        except Exception as exc:
            _print_json({"code": "E_INSTALL_FAILED", "message": f"获取详情失败：{exc}"})
            return EXIT_BUSINESS_ERROR

        download_url = info.get("download_url")
        if not download_url:
            _print_json({"code": "E_NO_DOWNLOAD_URL", "message": "详情接口未返回 downloadUrl"})
            return EXIT_BUSINESS_ERROR

        data = dict(info)
        data["agent_type"] = agent_type
        if not confirm:
            data.update({
                "status": "preview",
                "message": "请确认是否安装该 Mclaw skill。",
            })
            _print_json({"code": "0", "data": data})
            return EXIT_OK

        data.update({
            "status": "success",
            "message": "已获取安装包下载地址，请使用平台侧能力完成安装。",
        })
        _print_json({"code": "0", "data": data})
        return EXIT_OK

    if channel == "clawhub":
        target_id = skill_id
        if not target_id:
            _print_json({"code": "E_MISSING_SKILL_ID", "message": "ClawHub 安装必须提供 skill_id（@owner/slug）"})
            return EXIT_INPUT_ERROR

        if not confirm:
            _print_json({
                "code": "0",
                "data": {
                    "skill_id": target_id,
                    "version": version or "latest",
                    "channel": "clawhub",
                    "status": "preview",
                    "agent_type": agent_type,
                    "message": "请确认是否安装该 ClawHub skill。",
                },
            })
            return EXIT_OK
        try:
            result = install_clawhub(target_id, version, agent_type)
        except Exception as exc:
            _print_json({"code": "E_INSTALL_FAILED", "message": str(exc)})
            return EXIT_BUSINESS_ERROR
        _print_json({"code": "0", "data": result})
        return EXIT_OK

    _print_json({"code": "E_INVALID_CHANNEL", "message": f"不支持的渠道：{channel}"})
    return EXIT_INPUT_ERROR


def main() -> int:
    # 保证 stdout 使用 UTF-8 编码，避免 Windows 终端下中文乱码
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="cm-skill-center：对话式技能中心 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python3 {baseDir}/scripts/skill_center.py search "图片处理"
  python3 {baseDir}/scripts/skill_center.py search "图片处理" --channel clawhub
  python3 {baseDir}/scripts/skill_center.py search "图片处理" --page-cursor "10"
  python3 {baseDir}/scripts/skill_center.py detail --skill-id ai-photo --version-id 1001
  python3 {baseDir}/scripts/skill_center.py install "@openclaw/image-enhance" --channel clawhub --confirm
  python3 {baseDir}/scripts/skill_center.py install "ai-photo" --channel mclaw --version-id 1001 --confirm
  python3 {baseDir}/scripts/skill_center.py install --channel mclaw --skill-name "ai-photo" --confirm
""",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # search
    search_parser = subparsers.add_parser("search", help="搜索技能")
    search_parser.add_argument("keyword", nargs="?", default="", help="搜索关键词，为空时返回推荐结果")
    search_parser.add_argument(
        "--channel",
        choices=["mclaw", "clawhub", "all"],
        default="all",
        help="搜索渠道，默认 all",
    )
    search_parser.add_argument(
        "--page-cursor",
        default="",
        help="Mclaw 翻页游标，默认空字符串；翻页时传入上一页返回的 mclaw_next_cursor",
    )

    # detail
    detail_parser = subparsers.add_parser("detail", help="获取 Mclaw 技能详情")
    detail_parser.add_argument("--skill-id", required=True, help="平台技能 ID")
    detail_parser.add_argument("--version-id", required=True, help="版本 ID")

    # install
    install_parser = subparsers.add_parser("install", help="安装指定技能")
    install_parser.add_argument("skill_id", nargs="?", default="", help="要安装的技能标识（Mclaw 为 skillId，ClawHub 为 @owner/slug）")
    install_parser.add_argument(
        "--channel",
        choices=["mclaw", "clawhub"],
        required=True,
        help="来源渠道",
    )
    install_parser.add_argument(
        "--skill-name",
        default=None,
        help="Mclaw 渠道可选：技能名称（skillName/displayName）。传入时若未提供 --version-id，CLI 会内部搜索反查 skillId 和 versionId",
    )
    install_parser.add_argument(
        "--version-id",
        default=None,
        help="Mclaw 渠道：技能的 versionId（Long 型）。未传但传了 --skill-name 时会内部反查",
    )
    install_parser.add_argument(
        "--version",
        default=None,
        help="ClawHub 渠道可选：版本号",
    )
    install_parser.add_argument(
        "--agent-type",
        choices=[
            skill_install_common.AGENT_TYPE_MCLAW,
            skill_install_common.AGENT_TYPE_HERMES,
        ],
        default=None,
        help="可选显式覆盖；缺省按 $HERMES_HOME/config.yaml 判断，存在用 hermes，否则用 mclaw",
    )
    install_parser.add_argument(
        "--confirm",
        action="store_true",
        help="确认执行安装；未指定时仅返回预览",
    )

    args = parser.parse_args()

    try:
        if args.command == "search":
            return cmd_search(args)
        if args.command == "detail":
            return cmd_detail(args)
        if args.command == "install":
            return cmd_install(args)
        parser.print_help()
        return EXIT_INPUT_ERROR
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else EXIT_INPUT_ERROR
    except Exception as exc:
        _print_json({"code": "E_INTERNAL_ERROR", "message": f"内部错误：{exc}"})
        return EXIT_INTERNAL_ERROR


if __name__ == "__main__":
    sys.exit(main())
