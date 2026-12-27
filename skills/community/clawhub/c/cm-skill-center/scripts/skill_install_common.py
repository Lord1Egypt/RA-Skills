#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cm_skill_center 技能安装共享模块。

供 check_skill.py / download_install.py / skill_center.py 复用：
- Mclaw/Hermes 运行时识别与安装目录路由
- Mclaw/Hermes 固定安装根；openclaw.json 仅用于辅助配置与路径校验
- SKILL.md frontmatter 朴素解析与结构校验（对齐运行时硬门槛）
- zip 候选定位与安全解压（zip-slip / symlink / 垃圾条目 / 容量上限）
- 安装路径合法性判定（managed 根拒绝、extraDirs 豁免）

业务口径见 docs/cli_design.md。纯标准库实现。
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import shutil
import stat
import zipfile
from dataclasses import dataclass, field, replace
from typing import Any, Dict, List, Optional, Tuple

EXIT_OK = 0
EXIT_INPUT_ERROR = 1
EXIT_BUSINESS_ERROR = 2
EXIT_INTERNAL_ERROR = 3

E_NOT_FOUND = "E_NOT_FOUND"
E_BAD_ZIP = "E_BAD_ZIP"
E_EMPTY_ZIP = "E_EMPTY_ZIP"
E_ZIP_LIMIT = "E_ZIP_LIMIT"
E_NO_SKILL_MD = "E_NO_SKILL_MD"
E_INVALID_SKILL_MD = "E_INVALID_SKILL_MD"
E_SKILL_MD_OVERSIZE = "E_SKILL_MD_OVERSIZE"
E_INVALID_SKILL_DIR = "E_INVALID_SKILL_DIR"
E_INVALID_PATH = "E_INVALID_PATH"
E_INVALID_CONFIG = "E_INVALID_CONFIG"
E_INTERNAL_ERROR = "E_INTERNAL_ERROR"

SKILL_MD_NAME = "SKILL.md"
MAX_SKILL_MD_BYTES = 256 * 1024
DEFAULT_ZIP_MAX_BYTES = 256 * 1024 * 1024
DEFAULT_ZIP_MAX_ENTRIES = 20000
DESCRIPTION_TRUNCATE = 120

AGENT_TYPE_MCLAW = "mclaw"
AGENT_TYPE_HERMES = "hermes"
AGENT_TYPE_ENV = "MCLAW_AGENT_TYPE"
HERMES_HOME_ENV = "HERMES_HOME"

_AGENT_ID_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_KEY_LINE_RE = re.compile(r"^([\w-]+):\s*(.*)$")
_BLOCK_SCALAR_RE = re.compile(r"^[|>][+-]?\d*[+-]?$")


class SkillInstallError(Exception):
    """带 E 码与退出码的技能安装异常。"""

    def __init__(self, code: str, message: str, exit_code: int = EXIT_BUSINESS_ERROR,
                 data: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.exit_code = exit_code
        self.data = data


# ---------------------------------------------------------------------------
# 路径与配置定位
# ---------------------------------------------------------------------------

def _home_dir() -> str:
    home = os.environ.get("HOME") or os.environ.get("USERPROFILE") or os.path.expanduser("~")
    return home


def expand_tilde(path: str) -> str:
    if path == "~":
        return _home_dir()
    if path.startswith("~/"):
        return os.path.join(_home_dir(), path[2:])
    return path


def resolve_user_path(path: str) -> str:
    """展开 ~；相对路径按进程 cwd 解析、语义不可靠，判配置错误。"""
    expanded = expand_tilde(path.strip())
    if not os.path.isabs(expanded):
        raise SkillInstallError(
            E_INVALID_CONFIG, f"路径配置须为绝对路径（当前值: {path}）")
    return expanded


def state_dir() -> str:
    """state 目录：OPENCLAW_STATE_DIR > dirname(OPENCLAW_CONFIG_PATH) > ~/.openclaw。"""
    sd = os.environ.get("OPENCLAW_STATE_DIR", "").strip()
    if sd:
        return resolve_user_path(sd)
    cfg = os.environ.get("OPENCLAW_CONFIG_PATH", "").strip()
    if cfg:
        parent = os.path.dirname(os.path.abspath(expand_tilde(cfg)))
        if parent:
            return parent
    return os.path.join(_home_dir(), ".openclaw")


def locate_config_path(explicit: Optional[str] = None) -> str:
    """配置定位：--config 显式 > OPENCLAW_CONFIG_PATH > $OPENCLAW_STATE_DIR/openclaw.json > ~/.openclaw/openclaw.json。"""
    if explicit and explicit.strip():
        return os.path.abspath(expand_tilde(explicit.strip()))
    env_cfg = os.environ.get("OPENCLAW_CONFIG_PATH", "").strip()
    if env_cfg:
        return os.path.abspath(expand_tilde(env_cfg))
    sd = os.environ.get("OPENCLAW_STATE_DIR", "").strip()
    if sd:
        return os.path.join(resolve_user_path(sd), "openclaw.json")
    return os.path.join(_home_dir(), ".openclaw", "openclaw.json")


def load_config(explicit: Optional[str] = None) -> Tuple[Dict[str, Any], List[str]]:
    """读取 openclaw.json。缺失 → 空配置 + warning（按默认规则回退）；不可解析 → E_INVALID_CONFIG。"""
    path = locate_config_path(explicit)
    if not os.path.isfile(path):
        return {}, [f"openclaw.json 不存在（{path}），使用各运行时的固定安装目录"]
    try:
        with open(path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise SkillInstallError(E_INVALID_CONFIG, f"openclaw.json 不可解析: {path}（{exc}）")
    if not isinstance(cfg, dict):
        raise SkillInstallError(E_INVALID_CONFIG, f"openclaw.json 顶层不是对象: {path}")
    return cfg, []


# ---------------------------------------------------------------------------
# 运行时识别与固定安装根解析
# ---------------------------------------------------------------------------

def _agents_section(cfg: Dict[str, Any]) -> Dict[str, Any]:
    agents = cfg.get("agents")
    return agents if isinstance(agents, dict) else {}


def _agent_list(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    lst = _agents_section(cfg).get("list")
    if isinstance(lst, list):
        return [e for e in lst if isinstance(e, dict)]
    return []


def _defaults_workspace(cfg: Dict[str, Any]) -> Optional[str]:
    defaults = _agents_section(cfg).get("defaults")
    if isinstance(defaults, dict):
        ws = defaults.get("workspace")
        if isinstance(ws, str) and ws.strip():
            return ws.strip()
    return None


def normalize_agent_id(raw: Optional[str]) -> str:
    s = (raw or "").strip()
    if not s:
        return "main"
    n = s.lower()
    if _AGENT_ID_RE.fullmatch(n):
        return n
    cleaned = re.sub(r"[^a-z0-9_-]", "-", n).strip("-")[:64]
    return cleaned or "main"


def resolve_default_agent_id(cfg: Dict[str, Any]) -> str:
    lst = _agent_list(cfg)
    if not lst:
        return "main"
    chosen = next((e for e in lst if e.get("default") is True), lst[0])
    return normalize_agent_id(chosen.get("id"))


def list_agent_ids(cfg: Dict[str, Any]) -> List[str]:
    ids: List[str] = []
    for e in _agent_list(cfg):
        aid = normalize_agent_id(e.get("id"))
        if aid not in ids:
            ids.append(aid)
    return ids


def _hermes_config_path() -> Optional[str]:
    """仅返回显式 HERMES_HOME 下的 config.yaml；未设置时不做兼容探测。"""
    configured = os.environ.get(HERMES_HOME_ENV, "").strip()
    if not configured:
        return None
    return os.path.join(resolve_user_path(configured), "config.yaml")


def resolve_agent_type(raw: Optional[str] = None) -> str:
    """显式类型优先；缺省仅按 $HERMES_HOME/config.yaml 判断 Hermes。

    配置存在则为 Hermes，否则一律按 Mclaw；不使用 auto 参数，也不检测
    ~/.agent/config.yaml。两种运行时均使用各自的固定安装根。
    """
    candidate = raw.strip() if isinstance(raw, str) and raw.strip() else os.environ.get(
        AGENT_TYPE_ENV, "").strip()
    if candidate:
        runtime = candidate.lower()
        if runtime == "openclaw":
            runtime = AGENT_TYPE_MCLAW
        if runtime not in (AGENT_TYPE_MCLAW, AGENT_TYPE_HERMES):
            raise SkillInstallError(
                E_INVALID_CONFIG,
                f"不支持的智能体类型: {candidate}（仅支持 mclaw/hermes）",
            )
        return runtime
    hermes_config = _hermes_config_path()
    return AGENT_TYPE_HERMES if hermes_config and os.path.isfile(hermes_config) else AGENT_TYPE_MCLAW


def resolve_agent_workspace(cfg: Dict[str, Any], agent_id: Optional[str] = None,
                            agent_type: Optional[str] = None) -> str:
    """返回固定安装 workspace；cfg 与 agentId 不再参与目录选择。"""
    if resolve_agent_type(agent_type) == AGENT_TYPE_HERMES:
        return os.path.join(_home_dir(), ".agent")
    return os.path.join(_home_dir(), ".openclaw", "workspace")


def skills_root_for(cfg: Dict[str, Any], agent_id: Optional[str] = None,
                    agent_type: Optional[str] = None) -> str:
    return os.path.join(resolve_agent_workspace(cfg, agent_id, agent_type), "skills")


def managed_skills_root() -> str:
    return os.path.join(state_dir(), "skills")


def extra_skill_dirs(cfg: Dict[str, Any]) -> List[str]:
    skills = cfg.get("skills")
    load = skills.get("load") if isinstance(skills, dict) else None
    dirs = load.get("extraDirs") if isinstance(load, dict) else None
    out: List[str] = []
    if isinstance(dirs, list):
        for d in dirs:
            if isinstance(d, str) and d.strip():
                out.append(os.path.abspath(expand_tilde(d.strip())))
    return out


def is_under(path: str, root: str) -> bool:
    p = os.path.realpath(path)
    r = os.path.realpath(root)
    return p == r or p.startswith(r + os.sep)


# ---------------------------------------------------------------------------
# frontmatter 朴素解析与 SKILL.md 校验
# ---------------------------------------------------------------------------

def parse_frontmatter_block(block: str) -> Dict[str, str]:
    """朴素行解析：键正则 + 缩进续行 + 块标量折叠 + 引号剥除。口径见 docs/cli_design.md。"""
    meta: Dict[str, str] = {}
    lines = block.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _KEY_LINE_RE.match(line)
        if not m:
            i += 1
            continue
        key, val = m.group(1), m.group(2).strip()
        if val and _BLOCK_SCALAR_RE.fullmatch(val):
            i += 1
            folded: List[str] = []
            while i < len(lines) and (not lines[i].strip() or lines[i][:1] in (" ", "\t")):
                if lines[i].strip():
                    folded.append(lines[i].strip())
                i += 1
            joiner = " " if val.startswith(">") else "\n"
            meta[key] = joiner.join(folded).strip()
            continue
        i += 1
        parts = [val]
        while i < len(lines) and lines[i][:1] in (" ", "\t") and lines[i].strip():
            parts.append(lines[i].strip())
            i += 1
        value = " ".join(p for p in parts if p)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("\"", "'"):
            value = value[1:-1]
        meta[key] = value
    return meta


def validate_skill_md_text(text: str) -> Tuple[Optional[str], str]:
    """校验 SKILL.md 内容，返回 (frontmatter name 或 None, description)。结构非法抛 SkillInstallError。"""
    if text.startswith("\ufeff"):
        raise SkillInstallError(E_INVALID_SKILL_MD, "SKILL.md 含 BOM 头（openclaw 运行时不会加载）")
    if not text.strip():
        raise SkillInstallError(E_INVALID_SKILL_MD, "SKILL.md 是空文件（openclaw 运行时不会加载）")
    if not text.startswith("---"):
        raise SkillInstallError(E_INVALID_SKILL_MD, "SKILL.md 缺少 frontmatter（首行必须是 ---）")
    end = text.find("\n---", 3)
    if end < 0:
        raise SkillInstallError(E_INVALID_SKILL_MD, "SKILL.md frontmatter 未闭合（缺结束 --- 行）")
    meta = parse_frontmatter_block(text[3:end])
    description = (meta.get("description") or "").strip()
    if not description:
        raise SkillInstallError(
            E_INVALID_SKILL_MD, "frontmatter 缺少非空 description（openclaw 运行时不会加载该技能）")
    name = (meta.get("name") or "").strip() or None
    return name, description


def validate_skill_dir_name(name: str) -> str:
    n = (name or "").strip()
    if not n:
        raise SkillInstallError(E_INVALID_SKILL_DIR, "技能目录名为空")
    if n.startswith("."):
        raise SkillInstallError(E_INVALID_SKILL_DIR, f"技能目录名不能以 . 开头: {n}")
    if n == "node_modules":
        raise SkillInstallError(E_INVALID_SKILL_DIR, "技能目录名不能是 node_modules（openclaw 运行时会过滤）")
    if "/" in n or "\\" in n:
        raise SkillInstallError(E_INVALID_SKILL_DIR, f"技能目录名含路径分隔符: {n}")
    return n


def truncate_description(description: str) -> str:
    return (description or "")[:DESCRIPTION_TRUNCATE]


# ---------------------------------------------------------------------------
# zip 条目过滤与候选定位
# ---------------------------------------------------------------------------

def _normalize_member(name: str) -> str:
    return name.replace("\\", "/").lstrip("/")


def _is_safe_member(name: str) -> bool:
    """防 zip-slip：拒绝绝对路径、Windows 盘符与 .. 路径段。"""
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or (len(normalized) > 1 and normalized[1] == ":"):
        return False
    return ".." not in normalized.split("/")


def _is_junk_member(name: str) -> bool:
    parts = [seg for seg in name.split("/") if seg]
    if not parts:
        return True
    if parts[0].lower() == "__macosx":
        return True
    return any(seg == ".DS_Store" or seg.startswith("._") for seg in parts)


def _is_symlink_info(info: zipfile.ZipInfo) -> bool:
    return ((info.external_attr >> 16) & 0o170000) == stat.S_IFLNK


def zip_limits() -> Tuple[int, int]:
    def _int_env(key: str, default: int) -> int:
        try:
            return int(os.environ.get(key, str(default)))
        except (TypeError, ValueError):
            return default
    max_bytes = max(1, _int_env("SKILL_ZIP_MAX_BYTES", DEFAULT_ZIP_MAX_BYTES))
    max_entries = max(1, _int_env("SKILL_ZIP_MAX_ENTRIES", DEFAULT_ZIP_MAX_ENTRIES))
    return max_bytes, max_entries


@dataclass
class ZipCandidate:
    prefix: str          # zip 内 skill 目录（"" 表示 zip 根）
    name: str            # 安装目录名（frontmatter name 或候选目录名）
    description: str


@dataclass
class ZipScan:
    candidates: List[ZipCandidate]
    warnings: List[str] = field(default_factory=list)


def open_skill_zip(zip_path: str) -> zipfile.ZipFile:
    if not os.path.isfile(zip_path):
        raise SkillInstallError(E_NOT_FOUND, f"路径不存在: {zip_path}", EXIT_INPUT_ERROR)
    try:
        return zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile as exc:
        raise SkillInstallError(E_BAD_ZIP, f"不是有效的 zip 包: {zip_path}（{exc}）")


def scan_zip_candidates(zf: zipfile.ZipFile, zip_stem: str) -> ZipScan:
    """扫描 zip：过滤、候选定位、逐候选结构校验。非法抛 SkillInstallError。"""
    infos = zf.infolist()
    if not infos:
        raise SkillInstallError(E_EMPTY_ZIP, "zip 包为空")
    max_bytes, max_entries = zip_limits()
    if len(infos) > max_entries:
        raise SkillInstallError(E_ZIP_LIMIT, f"zip 条目数超上限（{len(infos)} > {max_entries}）")
    if any(info.flag_bits & 0x1 for info in infos):
        raise SkillInstallError(E_BAD_ZIP, "zip 包已加密，不支持安装")

    files: Dict[str, zipfile.ZipInfo] = {}
    total_declared = 0
    unsafe_skipped = 0
    for info in infos:
        name = _normalize_member(info.filename)
        if not name:
            continue
        if not _is_safe_member(info.filename):
            unsafe_skipped += 1
            continue
        if _is_junk_member(name) or _is_symlink_info(info) or info.is_dir():
            continue
        files[name] = info
        total_declared += info.file_size
    if total_declared > max_bytes:
        raise SkillInstallError(E_ZIP_LIMIT, f"zip 解压总量超上限（{total_declared} > {max_bytes} 字节）")
    if not files:
        if unsafe_skipped:
            raise SkillInstallError(
                E_NO_SKILL_MD, "zip 内条目均被安全过滤（含路径穿越条目），未找到 SKILL.md")
        raise SkillInstallError(E_EMPTY_ZIP, "zip 包内没有可解压文件")

    cand_dirs = {posixpath.dirname(name) for name in files
                 if posixpath.basename(name) == SKILL_MD_NAME}
    if not cand_dirs:
        raise SkillInstallError(E_NO_SKILL_MD, "zip 内未找到 SKILL.md（skill 包必须包含 SKILL.md）")

    ordered = sorted(cand_dirs, key=lambda d: (d.count("/"), d))
    kept: List[str] = []
    for d in ordered:
        if any(d == k or d.startswith(k + "/") for k in kept):
            continue  # 候选内嵌更深 SKILL.md：取最浅者，深层视为其内容
        kept.append(d)

    candidates: List[ZipCandidate] = []
    for d in kept:
        entry = files[(d + "/" + SKILL_MD_NAME) if d else SKILL_MD_NAME]
        if entry.file_size > MAX_SKILL_MD_BYTES:
            raise SkillInstallError(E_SKILL_MD_OVERSIZE, f"SKILL.md 超过 256KB（{entry.file_size} 字节）")
        try:
            content = zf.read(entry).decode("utf-8")
        except UnicodeDecodeError:
            raise SkillInstallError(E_INVALID_SKILL_MD, "SKILL.md 不是 UTF-8 文本")
        fm_name, description = validate_skill_md_text(content)
        fallback = posixpath.basename(d) if d else (zip_stem or "")
        name = validate_skill_dir_name(fm_name or fallback)
        candidates.append(ZipCandidate(prefix=d, name=name, description=description))

    names = [c.name for c in candidates]
    if len(set(names)) != len(names):
        dup = sorted({n for n in names if names.count(n) > 1})
        raise SkillInstallError(
            E_INVALID_SKILL_DIR, f"zip 内候选技能重名: {', '.join(dup)}（重名技能会互相覆盖）")

    warnings: List[str] = []
    if unsafe_skipped:
        warnings.append(f"zip 内有 {unsafe_skipped} 个不安全路径条目已跳过")
    return ZipScan(candidates=candidates, warnings=warnings)


# ---------------------------------------------------------------------------
# 文件夹（已解压/已安装）校验
# ---------------------------------------------------------------------------

def validate_skill_folder(path: str) -> Tuple[str, str]:
    """校验 skill 文件夹自身结构（必须含 SKILL.md），返回 (技能名, description)。"""
    if not os.path.exists(path):
        raise SkillInstallError(E_NOT_FOUND, f"路径不存在: {path}", EXIT_INPUT_ERROR)
    if not os.path.isdir(path):
        raise SkillInstallError(E_BAD_ZIP, f"输入不是文件夹也不是有效 zip: {path}", EXIT_INPUT_ERROR)
    skill_md = os.path.join(path, SKILL_MD_NAME)
    if not os.path.exists(skill_md):
        raise SkillInstallError(
            E_NO_SKILL_MD,
            f"文件夹内未找到 SKILL.md: {path}（若为解压后的包裹目录，请改用 zip 文件作为输入）")
    if os.path.isdir(skill_md):
        raise SkillInstallError(E_NO_SKILL_MD, "SKILL.md 是目录不是文件")
    if os.path.islink(skill_md):
        raise SkillInstallError(E_INVALID_SKILL_MD, "SKILL.md 是符号链接（openclaw 运行时会拒绝加载）")
    size = os.path.getsize(skill_md)
    if size > MAX_SKILL_MD_BYTES:
        raise SkillInstallError(E_SKILL_MD_OVERSIZE, f"SKILL.md 超过 256KB（{size} 字节）")
    try:
        with open(skill_md, "rb") as f:
            content = f.read().decode("utf-8")
    except UnicodeDecodeError:
        raise SkillInstallError(E_INVALID_SKILL_MD, "SKILL.md 不是 UTF-8 文本")
    fm_name, description = validate_skill_md_text(content)
    name = validate_skill_dir_name(fm_name or os.path.basename(os.path.normpath(path)))
    return name, description


def _invalid_path(message: str, correct_dir: str) -> SkillInstallError:
    return SkillInstallError(
        E_INVALID_PATH, f"{message}；应安装到: {correct_dir}",
        EXIT_BUSINESS_ERROR, {"install_dir": correct_dir})


def check_install_path(path: str, cfg: Dict[str, Any], agent_id: Optional[str],
                       skill_name: str, agent_type: Optional[str] = None) -> str:
    """按当前运行时校验已安装目录路径合法性，返回该路径的 realpath。"""
    runtime = resolve_agent_type(agent_type)
    skills_root = skills_root_for(cfg, agent_id, runtime)
    correct_dir = os.path.join(skills_root, skill_name)
    p = os.path.realpath(path)
    if is_under(p, skills_root):
        rel = os.path.relpath(p, os.path.realpath(skills_root))
        parts = [seg for seg in rel.split(os.sep) if seg not in ("", ".")]
        if not parts:
            raise _invalid_path(f"路径是 skills 根本身: {path}", correct_dir)
        if len(parts) > 2:
            raise _invalid_path(
                "路径超过一层分组（openclaw 只扫描 skills/<group>/<skill> 两层）", correct_dir)
        for seg in parts:
            if seg.startswith(".") or seg == "node_modules":
                raise _invalid_path(
                    f"路径组件被 openclaw 运行时过滤（. 前缀或 node_modules）: {seg}", correct_dir)
        return p
    managed = managed_skills_root()
    if is_under(p, managed):
        raise _invalid_path(
            f"路径位于 managed 覆盖根（{managed}），个人 skill 不应安装在此", correct_dir)
    raise _invalid_path(f"路径不在当前 agent 的 skills 目录（{skills_root}）内", correct_dir)


# ---------------------------------------------------------------------------
# 解压安装
# ---------------------------------------------------------------------------

def _extract_prefix(zf: zipfile.ZipFile, target_dir: str, prefix: str) -> int:
    """把 zip 中 prefix 子树解压到 target_dir（垃圾/不安全/symlink 条目跳过）。返回文件数。"""
    max_bytes, _ = zip_limits()
    target_real = os.path.realpath(target_dir)
    written = 0
    count = 0
    for info in zf.infolist():
        name = _normalize_member(info.filename)
        if not name:
            continue
        if not _is_safe_member(info.filename):
            continue
        if _is_junk_member(name) or _is_symlink_info(info):
            continue
        if prefix and not name.startswith(prefix):
            continue
        rel = name[len(prefix):] if prefix else name
        if not rel:
            continue
        if info.is_dir():
            os.makedirs(os.path.join(target_dir, *rel.rstrip("/").split("/")), exist_ok=True)
            continue
        dest = os.path.join(target_dir, *rel.split("/"))
        dest_real = os.path.realpath(dest)
        if dest_real != target_real and not dest_real.startswith(target_real + os.sep):
            continue  # 双保险：解压目标必须留在目标目录内
        os.makedirs(os.path.dirname(dest) or target_dir, exist_ok=True)
        with zf.open(info) as src, open(dest, "wb") as dst:
            shutil.copyfileobj(src, dst, 64 * 1024)
        written += info.file_size
        count += 1
        if written > max_bytes:
            raise SkillInstallError(
                E_ZIP_LIMIT, f"解压实际写入超过上限（> {max_bytes} 字节），已中止")
    return count


def install_zip_candidates(zf: zipfile.ZipFile, scan: ZipScan, skills_root: str,
                           force: bool) -> List[Dict[str, str]]:
    """按候选逐个解压落盘到 skills_root/<name>；任一失败回滚本次已创建的全部目录。"""
    installed: List[Dict[str, str]] = []
    created: List[str] = []
    try:
        for cand in scan.candidates:
            target = os.path.join(skills_root, cand.name)
            if os.path.exists(target):
                if not force:
                    raise SkillInstallError(
                        "E_TARGET_EXISTS", f"目标目录已存在: {target}。如需覆盖请加 --force")
                shutil.rmtree(target)
            os.makedirs(target, exist_ok=True)
            created.append(target)
            prefix = (cand.prefix + "/") if cand.prefix else ""
            _extract_prefix(zf, target, prefix)
            if not os.path.isfile(os.path.join(target, SKILL_MD_NAME)):
                raise SkillInstallError(E_NO_SKILL_MD, f"解压后未找到 SKILL.md: {target}")
            installed.append({
                "skill_name": cand.name,
                "install_dir": target,
                "message": f"安装成功：{cand.name} -> {target}",
            })
    except Exception:
        for t in created:
            shutil.rmtree(t, ignore_errors=True)
        raise
    return installed


def rename_candidate(scan: ZipScan, name: str) -> None:
    """单候选时用显式 --name 覆盖安装目录名。"""
    scan.candidates[0] = replace(scan.candidates[0], name=validate_skill_dir_name(name))
