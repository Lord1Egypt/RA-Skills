# -*- coding: utf-8 -*-
"""cad-drawing-convert 的不变量：正文写的命令必须真存在，依赖声明必须对得上。"""
import io
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = io.open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()
ENTRY = os.path.join(ROOT, "scripts", "cad_convert.py")


def help_text():
    p = subprocess.run([sys.executable, ENTRY, "--help"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "") + (p.stderr or "")


def test_entry_exists_and_help_runs():
    assert os.path.isfile(ENTRY), "入口脚本不存在"
    out = help_text()
    assert "dxf2pdf" in out, "help 里没有 dxf2pdf，入口可能坏了"


def package_text():
    """SKILL.md + references/ 全文。

    2026-12-02 拆命令进 references 后，断言改为守「整包」：
    文档里写过的子命令必须真存在，无论写在哪一册。
    """
    parts = [TEXT]
    ref = os.path.join(ROOT, "references")
    if os.path.isdir(ref):
        for f in sorted(os.listdir(ref)):
            if f.endswith(".md"):
                parts.append(io.open(os.path.join(ref, f), encoding="utf-8").read())
    return "\n".join(parts)


def test_documented_commands_exist():
    """文档里写的子命令必须真在 help 里，否则用户照抄就报错"""
    out = help_text()
    pkg = package_text()
    cmds = set(re.findall(r"cad_convert\.py\s+([a-z][a-z0-9]{2,})", pkg))
    assert cmds, "整包没有给出任何 cad_convert.py 子命令示例"
    missing = [c for c in cmds if c not in out]
    assert not missing, "文档写了但工具里没有的子命令: %s" % missing
    # 主文档必须能把人指向分册，否则命令等于藏起来了
    assert "references/commands.md" in TEXT, "主文档没有指向命令分册"


def test_core_conversions_listed():
    """核心转换能力不能被删"""
    out = help_text()
    for c in ("dxf2pdf", "dxf2svg", "dxfinfo", "pdfmerge"):
        assert c in out, "缺核心子命令 %s" % c


def test_dependency_declared():
    """用了 ezdxf 就必须在 compatibility 里说清楚"""
    assert "ezdxf" in TEXT, "正文/依赖声明里没提 ezdxf"
    src = io.open(ENTRY, encoding="utf-8", errors="replace").read()
    if "ezdxf" in src:
        assert "ezdxf" in TEXT, "脚本 import 了 ezdxf，但文档没写这条依赖"


def test_boundary_present():
    assert "不用于：" in TEXT, "缺边界声明"
