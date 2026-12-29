# -*- coding: utf-8 -*-
"""Skill 资产自包含审计 + 隐私脱敏扫描 + frontmatter 必填校验。

用法:
  python skill_audit.py <skill_dir_or_zip> [--json]

规则：发现外部 skill/子代理引用或隐私信息即返回非零退出码，便于打包前拦截。
"""
import json
import re
import sys
import zipfile
from pathlib import Path

REQUIRED_FM = [
    "name", "version", "display_name", "display_name_en",
    "description_zh", "description_en", "description",
    "category", "category_en", "service_categories", "agent_created",
]

# 平台「内置文件缺失」审核会判为缺失资源的引用模式（只匹配指令性引用，不匹配反例说明）
EXT_REF = re.compile(
    r"(?:加载|调用|委派|使用|依赖|遵循|参考)\s*[`'\"]?"
    r"(?:workbuddy-[a-z-]+|sheet-agent|doc-editor|doc-formatter|doc-converter|dingtalk-[a-z-]+)"
    r"|(?:委派|调用)\s*`?sheet-agent\s*子代理",
    re.I,
)

# 公开分发前必须脱敏的信息
PRIVACY = re.compile(
    r"[A-Za-z0-9._%+-]+@(?:qq\.com|dingtalk\.com|163\.com|gmail\.com)|"
    r"1[3-9]\d{9}|C:\\Users\\[^\\\s\"']+|D:\\Users\\[^\\\s\"']+|"
    r"api-key-\d{8,}|ark-[0-9a-f-]{16,}",
    re.I,
)


def load_files(target: Path) -> dict:
    if target.is_dir():
        return {str(p.relative_to(target)).replace("\\", "/"): p.read_bytes()
                for p in target.rglob("*") if p.is_file()}
    with zipfile.ZipFile(target) as z:
        return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def audit(target: Path) -> dict:
    files = load_files(target)
    text_files = {n: b.decode("utf-8", errors="replace")
                  for n, b in files.items()
                  if n.endswith((".md", ".py", ".json", ".txt", ".yaml", ".yml"))}
    all_text = "\n".join(text_files.values())

    ext_hits = sorted({m.group(0) for m in EXT_REF.finditer(all_text)})
    priv_hits = []
    for n, t in text_files.items():
        for m in PRIVACY.finditer(t):
            priv_hits.append({"file": n, "match": m.group(0)})

    fm = {}
    skill_md = next((t for n, t in text_files.items() if n.endswith("/SKILL.md") or n == "SKILL.md"), "")
    if skill_md.startswith("---"):
        block = skill_md.split("---", 2)[1]
        for line in block.splitlines():
            m = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", line)
            if m:
                fm[m.group(1)] = m.group(2).strip()
    missing_fm = [k for k in REQUIRED_FM if k not in fm]
    bom = bool(files) and any(
        b.startswith(b"\xef\xbb\xbf") for n, b in files.items()
        if n.endswith((".md", ".py", ".json"))
    )
    crlf = {n: t.count("\r") for n, t in text_files.items() if "\r" in t}

    return {
        "target": str(target),
        "files": len(files),
        "frontmatter_missing": missing_fm,
        "frontmatter": fm,
        "external_refs": ext_hits,
        "privacy_hits": priv_hits,
        "bom_files": bom,
        "crlf_files": crlf,
        "passed": not (missing_fm or ext_hits or priv_hits or bom or crlf),
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python skill_audit.py <skill_dir_or_zip> [--json]")
    res = audit(Path(sys.argv[1]))
    if "--json" not in sys.argv:
        print(f"files={res['files']} passed={res['passed']}")
        print("missing frontmatter:", res["frontmatter_missing"])
        print("external refs:", res["external_refs"])
        print("privacy hits:", res["privacy_hits"])
        print("BOM:", res["bom_files"], "CRLF files:", res["crlf_files"])
    else:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["passed"] else 1)
