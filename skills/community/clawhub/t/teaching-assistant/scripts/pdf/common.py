# -*- coding: utf-8 -*-
"""PDF 学情报告流水线 - 公共工具（路径 / JSON / LaTeX 转义 / 中文字体 / 外部命令）"""
import json
import os
import shutil
import sys

PDF_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_SCRIPTS = os.path.dirname(PDF_DIR)
if SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)


def class_dir(clazz, out_root=None, course=None):
    """每个班级一个输出目录。

    - 给了 course：<pdf>/out/<课程>/<班级>/，避免不同课程的同名班级互相覆盖；
    - 未给 course：<pdf>/out/<班级>/，保持旧行为兼容。
    """
    root = out_root or os.path.join(PDF_DIR, "out")
    p = os.path.join(root, course, clazz) if course else os.path.join(root, clazz)
    os.makedirs(os.path.join(p, "charts"), exist_ok=True)
    return p


def load(path, default=None):
    if not path or not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump(obj, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=str)
    return path


_TEXT_MAP = [
    ("\\", r"\textbackslash{}"),
    ("&", r"\&"),
    ("%", r"\%"),
    ("$", r"\$"),
    ("#", r"\#"),
    ("_", r"\_"),
    ("{", r"\{"),
    ("}", r"\}"),
    ("~", r"\textasciitilde{}"),
    ("^", r"\textasciicircum{}"),
]


def esc(s):
    """把任意文本安全送进 LaTeX（百分号/下划线/& 等全部转义，避免被当注释或数学符）。"""
    s = str(s)
    for a, b in _TEXT_MAP:
        s = s.replace(a, b)
    return s


# 中文字体候选：Windows 优先，其次 macOS / Linux
FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/NotoSansSC-VF.ttf",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]


def setup_font():
    """初始化 matplotlib 中文字体，返回 (plt, fontproperties)。"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm

    path = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
    if path:
        fp = fm.FontProperties(fname=path)
        fm.fontManager.addfont(path)
        plt.rcParams["font.family"] = fp.get_name()
    else:
        fp = fm.FontProperties()
        print("[warn] 未找到中文字体，图表中文可能显示为方块")
    plt.rcParams["axes.unicode_minus"] = False
    return plt, fp


def find_exe(name, extra_dirs=()):
    """在 PATH 与常见安装目录中查找可执行文件（xelatex / pdftoppm）。"""
    hit = shutil.which(name)
    if hit:
        return hit
    dirs = list(extra_dirs) + [
        "G:/anaconda3/Scripts", "G:/anaconda3/Library/bin",
        "C:/texlive/2024/bin/windows", "C:/texlive/2023/bin/windows",
        "C:/Program Files/MiKTeX/miktex/bin/x64",
    ]
    for d in dirs:
        for ext in ("", ".exe"):
            p = os.path.join(d, name + ext)
            if os.path.exists(p):
                return p
    return None


def pick_last_work(works):
    """最近一次作业：优先按截止时间，缺失则取列表末尾。"""
    if not works:
        return None
    dated = [w for w in works if (w.get("endTime") or "").strip()]
    if dated:
        return max(dated, key=lambda w: w.get("endTime"))
    return works[-1]


def score_of(w):
    try:
        return float(w.get("avgScore") or 0)
    except (TypeError, ValueError):
        return 0.0
