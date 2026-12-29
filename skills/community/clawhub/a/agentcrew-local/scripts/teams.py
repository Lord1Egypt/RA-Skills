"""Team builder and reusable role presets.

Role configurations are stored separately from project-local private data
(memories, tasks, artifacts, credentials). Standard library only.
"""

import json
from pathlib import Path
import re
import time
import members

BUILTIN_PRESETS = {
    "video": {
        "id": "video",
        "title": "视频制作团队",
        "description": "面向短视频/动效/宣传片的策划、视觉、剪辑与审校协作模板",
        "builtin": True,
        "roles": [
            {
                "name": "director",
                "role": "策划与分镜导演",
                "title": "导演",
                "tool": "mock",
                "model": "video-director",
                "instructions": "负责拆解视频目标、脚本节奏、镜头清单与旁白文案，交付结构化分镜表。",
                "skills": [],
            },
            {
                "name": "visual",
                "role": "视觉与动效设计",
                "title": "视觉",
                "tool": "mock",
                "model": "video-visual",
                "instructions": "负责画面构图、色彩风格、关键帧与动效节奏规范，保持全片视觉统一。",
                "skills": [],
            },
            {
                "name": "reviewer",
                "role": "成片与合规审校",
                "title": "审校",
                "tool": "mock",
                "model": "video-reviewer",
                "instructions": "独立复核脚本逻辑、画面一致性、时长节奏与交付清单，提出具体修改项。",
                "skills": [],
            },
        ],
    },
    "design": {
        "id": "design",
        "title": "平面设计团队",
        "description": "面向海报、KV、物料与品牌视觉的需求拆解、主创设计与审美审查模板",
        "builtin": True,
        "roles": [
            {
                "name": "brief",
                "role": "需求与文案策划",
                "title": "策划",
                "tool": "mock",
                "model": "design-brief",
                "instructions": "提炼设计目标、尺寸规范、文案层级与受众情绪，输出清晰设计 Brief。",
                "skills": [],
            },
            {
                "name": "designer",
                "role": "视觉主创",
                "title": "主创",
                "tool": "mock",
                "model": "design-lead",
                "instructions": "输出版式、配色、字体层级与视觉方案，兼顾可读性与品牌记忆点。",
                "skills": [],
            },
            {
                "name": "critic",
                "role": "审美与印前审查",
                "title": "审校",
                "tool": "mock",
                "model": "design-critic",
                "instructions": "从对比度、对齐、留白、文案错漏和输出规格做独立交叉审查。",
                "skills": [],
            },
        ],
    },
    "dev": {
        "id": "dev",
        "title": "软件开发团队",
        "description": "面向多模型协同开发的架构规划、核心编码与交叉代码审查模板",
        "builtin": True,
        "roles": [
            {
                "name": "architect",
                "role": "架构与任务拆解",
                "title": "架构",
                "tool": "mock",
                "model": "dev-architect",
                "instructions": "明确模块边界、数据结构、安全约束与验收标准，避免过度设计。",
                "skills": [],
            },
            {
                "name": "builder",
                "role": "核心实现与单测",
                "title": "开发",
                "tool": "mock",
                "model": "dev-builder",
                "instructions": "按约定接口编写清晰可测的代码与单元测试，不改动无关文件。",
                "skills": [],
            },
            {
                "name": "reviewer",
                "role": "独立交叉审查",
                "title": "审查",
                "tool": "mock",
                "model": "dev-reviewer",
                "instructions": "独立核查边界条件、并发安全、向后兼容性与回归风险。",
                "skills": [],
            },
        ],
    },
}


def default_presets_dir(custom_dir=None):
    root = Path(custom_dir) if custom_dir else (Path.home() / ".agentcrew" / "teams")
    return root.resolve()


def _validate_preset_id(preset_id):
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", preset_id or ""):
        raise ValueError("Preset ID must be lowercase ASCII (a-z, 0-9, -, _)")


def list_presets(presets_dir=None):
    items = {}
    for pid, spec in BUILTIN_PRESETS.items():
        items[pid] = {
            "id": spec["id"],
            "title": spec["title"],
            "description": spec["description"],
            "builtin": True,
            "role_count": len(spec["roles"]),
            "roles": [r["name"] for r in spec["roles"]],
        }
    root = default_presets_dir(presets_dir)
    if root.is_dir():
        for p in sorted(root.glob("*.json")):
            try:
                spec = json.loads(p.read_text(encoding="utf-8"))
                pid = spec.get("id") or p.stem
                if not isinstance(spec.get("roles"), list):
                    continue
                items[pid] = {
                    "id": pid,
                    "title": spec.get("title") or pid,
                    "description": spec.get("description") or "",
                    "builtin": False,
                    "path": str(p),
                    "role_count": len(spec["roles"]),
                    "roles": [r.get("name", "") for r in spec["roles"] if isinstance(r, dict)],
                }
            except (OSError, ValueError):
                continue
    return list(items.values())


def get_preset(preset_id, presets_dir=None):
    _validate_preset_id(preset_id)
    root = default_presets_dir(presets_dir)
    custom = root / f"{preset_id}.json"
    if custom.is_file():
        spec = json.loads(custom.read_text(encoding="utf-8"))
        spec["id"] = preset_id
        spec["builtin"] = False
        spec["path"] = str(custom)
        return spec
    if preset_id in BUILTIN_PRESETS:
        return json.loads(json.dumps(BUILTIN_PRESETS[preset_id]))
    raise ValueError("Unknown team preset: " + preset_id)


def save_preset(db, preset_id, title="", description="", presets_dir=None):
    """Export ONLY role configurations (no memories, no tasks, no credentials)."""
    _validate_preset_id(preset_id)
    if preset_id in BUILTIN_PRESETS:
        raise ValueError("Cannot overwrite built-in preset; choose a custom ID")
    current = [m for m in members.list_all(db) if m["tool"]!="dot"]
    if not current:
        raise ValueError("No registered members in current project to save")
    roles = []
    for m in current:
        roles.append(
            {
                "name": m["name"],
                "role": m.get("role", ""),
                "title": m.get("title", ""),
                "tool": m["tool"],
                "model": m["model"],
                "instructions": m.get("instructions", ""),
                "skills": list(m.get("skills", [])),
            }
        )
    root = default_presets_dir(presets_dir)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    dest = root / f"{preset_id}.json"
    payload = {
        "id": preset_id,
        "title": (title or preset_id).strip()[:80],
        "description": (description or "").strip()[:300],
        "saved_at": int(time.time()),
        "roles": roles,
    }
    dest.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"id": preset_id, "path": str(dest), "role_count": len(roles), "roles": [r["name"] for r in roles]}


def delete_preset(preset_id, presets_dir=None):
    _validate_preset_id(preset_id)
    if preset_id in BUILTIN_PRESETS:
        raise ValueError("Cannot delete built-in preset")
    root = default_presets_dir(presets_dir)
    dest = root / f"{preset_id}.json"
    if not dest.is_file():
        raise ValueError("Custom preset not found")
    dest.unlink()
    return {"deleted": preset_id}


def parse_overrides(items):
    """Parse ['role=tool:model', ...] into {role: (tool, model)}."""
    out = {}
    for raw in items or []:
        if "=" not in raw or ":" not in raw.split("=", 1)[1]:
            raise ValueError(f"Invalid override '{raw}'; expected name=tool:model")
        name, rest = raw.split("=", 1)
        tool, model = rest.split(":", 1)
        out[name.strip()] = (tool.strip(), model.strip())
    return out


def apply_preset(db, preset_id, overrides=None, replace=False, presets_dir=None):
    spec = get_preset(preset_id, presets_dir=presets_dir)
    ov = parse_overrides(overrides)
    created, updated, skipped = [], [], []
    for r in spec["roles"]:
        name = r["name"]
        tool, model = ov.get(name, (r["tool"], r["model"]))
        if members.exists(db, name):
            if replace:
                members.update(
                    db,
                    name,
                    tool=tool,
                    model=model,
                    role=r.get("role", ""),
                    title=r.get("title", ""),
                    instructions=r.get("instructions", ""),
                    skills=r.get("skills", []),
                )
                updated.append(name)
            else:
                skipped.append(name)
        else:
            members.register(
                db,
                name,
                tool,
                model,
                role=r.get("role", ""),
                title=r.get("title", ""),
                instructions=r.get("instructions", ""),
                skills=r.get("skills", []),
            )
            created.append(name)
    return {
        "preset": preset_id,
        "title": spec.get("title", preset_id),
        "created": created,
        "updated": updated,
        "skipped": skipped,
        "members": members.list_all(db),
    }
