#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
skill-doctor 模块 0：引导式资料准备。
体检查出缺失项 → 生成资料准备清单 + 可补的模板（LICENSE 让用户选许可类型、
CHANGELOG/README 给骨架、frontmatter 给框架文案用户填）。全部标「AI 生成，用户确认」。
用法：python prep.py <skill目录> [--missing 项1,项2,...]
"""
import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

# Windows GBK 控制台防崩（专家验证 P1 Bug 3）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        import os
        os.environ.setdefault("PYTHONIOENCODING", "utf-8")

LICENSES = {
    "MIT": "MIT License——宽松，几乎随便用，注明原样保留即可。适合大多数工具类 skill。",
    "Apache-2.0": "Apache 2.0——宽松且带专利授权条款，企业级项目常用。",
    "GPL-3.0": "GPL 3.0——传染性许可：用了 GPL 代码的项目也要开源。适合想保代码开放的项目。",
    "BSD-3": "BSD 3-Clause——宽松，注明来源即可。",
}

README_SKELETON = """# {display_name}

> {one_line_desc}

## 这是什么
{what_is}

## 快速开始
```
{install_cmd}
{usage_cmd}
```

## 能力边界（诚实声明）
{limits}

## 交付说明（每次使用后）
- 结论先行：做了什么、结果如何
- 数值带单位：几张图、多少 MB、耗时多久
- 来源覆盖：用了哪些源、哪些失败、为什么
"""

CHANGELOG_SKELETON = """# Changelog

## [{version}] - {date}
### 新增
- 

### 修复
- 

### 变更
- 
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skill_dir")
    ap.add_argument("--missing", default="", help="体检查出的缺失项，逗号分隔：license,changelog,readme,frontmatter")
    args = ap.parse_args()

    skill_dir = Path(args.skill_dir).resolve()
    missing = [m.strip() for m in args.missing.split(",") if m.strip()] if args.missing else []

    print("# 资料准备清单（AI 生成，用户确认）")
    print(f"- 对象：{skill_dir}")
    print(f"- 时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print()

    todo = missing or ["license", "changelog", "readme", "frontmatter"]
    print("## 待补资料")
    for m in todo:
        print(f"- [ ] {m}")
    print()

    if "license" in todo:
        print("## LICENSE 准备（必须用户选许可类型，不自动填）")
        for k, v in LICENSES.items():
            print(f"  - {k}：{v}")
        print("  - 选定后运行：python prep.py <目录> --gen-license MIT")
        print("  - 平台要求：文件名必须 LICENSE.md（无扩展名文件一律被拒）")
        print()

    if "frontmatter" in todo:
        print("## frontmatter 补全框架（只给框架，文案用户填）")
        print("""  ```yaml
  name: your-skill-name          # 技能标识（必填）
  displayName: 中文展示名          # SkillHub 展示名（官方建议）
  description: |                 # 一句话描述（块标量多行写，别单行超长）
    写清用途和触发词
  version: 1.0.0                 # 语义化版本（必填）
  author: "你的名字"              # 作者（官方建议）
  # 以下为官方建议字段（补全提升展示，不补实测也可过审）：
  # tags: [标签1, 标签2]
  # license: MIT
  # summary: 一段简介（比 description 短）
  ```
  - ⚠️ description/summary 文案**由用户自己填**——AI 不代写（防虚假宣传风险）""")
        print()

    if "changelog" in todo:
        print("## CHANGELOG 骨架（AI 生成，用户确认）")
        print("  写入 CHANGELOG.md：")
        print(CHANGELOG_SKELETON)
        print()

    if "readme" in todo:
        print("## README 骨架（AI 生成，用户确认）")
        print("  写入 README.md：")
        print(README_SKELETON)
        print()

    print("## 确认清单")
    print("  - [ ] LICENSE 许可类型选定（用户选，不自动填）")
    print("  - [ ] frontmatter 文案用户填（AI 只给框架）")
    print("  - [ ] CHANGELOG/README 骨架确认或改写")
    print("  - [ ] 全部标注「AI 生成，用户确认」——不冒充用户写的")


if __name__ == "__main__":
    main()
