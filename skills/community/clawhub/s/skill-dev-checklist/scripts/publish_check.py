#!/usr/bin/env python3
"""发布包自动抽查（skill-dev-checklist 内置，2026-11-10 固化；11-19 增第 8 项）

用法：python3 publish_check.py 包1.zip [包2.zip ...]
检查 8 项：杂物 / 必填字段 / examples zh-en 配对 / 版本号一致 /
正文引用实体在包内 / UTF-8 编码 / 个人词残留 / **沙箱裸跑模拟**。
零第三方依赖（front-matter 用内置解析器，不依赖 pyyaml）。
有问题 exit 1，全过 exit 0。

第 8 项（2026-11-19 三次同款驳回的固化）：解包到临时目录，把 scripts/*.py
逐个「无参数裸跑 + --help」各执行一次（30 秒超时），任何非零退出/超时 = 判 fail。
依据：平台沙箱评测会实跑文件，无 ima-mcp/凭据环境下所有路径必须优雅退出。
三次事故实证：cos-upload v1.4.0（--cred 必填→exit 2）、kb-dashboard v1.1.2
（无参数 ap.error→exit 2）、决策陪练专家 v1.2.0（对话依赖搜索工具）——
前两起被本检查可捕获，配方 = 无参数友好引导 + 零依赖自证路径（--selftest/--demo）。
"""
import sys, re, zipfile, tempfile, subprocess, os

REQUIRED = ["name", "display_name", "display_name_en", "version", "author", "description_zh", "description_en"]
LEAK_WORDS = []  # 个人词按需注入：脚本同目录放 leak_words.local.txt（逗号分隔，不入发布包），或 CLI --leak 词1,词2
_local_leak = os.path.join(os.path.dirname(os.path.abspath(__file__)), "leak_words.local.txt")
if os.path.exists(_local_leak):
    with open(_local_leak, encoding="utf-8") as _f:
        LEAK_WORDS += [w.strip() for w in _f.read().split(",") if w.strip()]
if "--leak" in sys.argv:
    _i = sys.argv.index("--leak")
    if _i + 1 < len(sys.argv):
        LEAK_WORDS += [w.strip() for w in sys.argv[_i + 1].split(",") if w.strip()]
        sys.argv = sys.argv[:_i] + sys.argv[_i + 2:]

def parse_fm(text):
    fm = text.split("---")[1]
    meta, cur = {}, None
    for line in fm.splitlines():
        if not line.strip():
            continue
        m = re.match(r'^([a-zA-Z][a-zA-Z_-]*):\s*(.*)$', line)  # 键名允许连字符
        if m and not line.startswith((" ", "-", "\t")):
            key, val = m.group(1), m.group(2).strip()
            if val == "":
                meta[key] = []
                cur = key
            else:
                meta[key] = val.strip('"')
                cur = None
        elif line.strip().startswith("-") and cur:
            meta[cur].append(line.strip()[1:].strip().strip('"'))
    return meta

def check(zpath):
    issues, zname = [], zpath.split("/")[-1]
    z = zipfile.ZipFile(zpath)
    names = z.namelist()
    # 1 杂物
    junk = [n for n in names if ".DS_Store" in n or "__MACOSX" in n]
    if junk:
        issues.append(f"杂物: {junk}")
    sk = [n for n in names if n.endswith("SKILL.md")][0]
    text = z.read(sk).decode("utf-8")  # 5 UTF-8 编码检查（解不出即抛异常）
    meta = parse_fm(text)
    # 2 必填字段
    for k in REQUIRED:
        if not meta.get(k):
            issues.append(f"缺必填字段 {k}")
    # 3 examples zh/en 配对
    ez, ee = meta.get("examples_zh") or [], meta.get("examples_en") or []
    if len(ez) != len(ee) or len(ez) == 0:
        issues.append(f"examples 配对异常 zh={len(ez)} en={len(ee)}")
    # 4 版本一致（文件名 v 前缀剥离）
    ver = re.search(r'_v?([\d.]+)\.zip$', zpath)
    if ver and meta.get("version") != ver.group(1):
        issues.append(f"版本不一致 front-matter={meta.get('version')} 文件名={ver.group(1)}")
    # 5 正文引用实体在包内（工具链真实性）
    prefix = sk.split("SKILL.md")[0]
    refs = [r for r in re.findall(r"`((?:references|scripts|assets)/[^\s`]+)`", text) if "*" not in r]
    for r in set(refs):
        if prefix + r not in names:
            issues.append(f"正文引用但包内不存在 {r}")
    # 6 个人词残留（author 字段不在检查范围）
    body = text + "".join(
        z.read(n).decode("utf-8", "ignore")
        for n in names if n.endswith(".md") and not n.endswith("SKILL.md"))
    leaked = [w for w in LEAK_WORDS if w in body]
    if leaked:
        issues.append(f"个人词残留 {leaked}")
    # 8 沙箱裸跑模拟（评测器视角：无 ima-mcp/凭据环境实跑脚本）
    # 12-02 修正：扫全包 .py（references/ 内脚本同样会被评测器跑，曾有盲区）
    scripts = sorted(n for n in names
                     if n.endswith(".py") and "__pycache__" not in n)
    sandbox_ran = []
    if scripts:
        with tempfile.TemporaryDirectory() as td:
            z.extractall(td)
            prefix = sk.split("SKILL.md")[0]
            for s in scripts:
                sp = os.path.join(td, prefix, s.split(prefix, 1)[1].lstrip("/")) \
                     if prefix else os.path.join(td, s)
                if not os.path.exists(sp):
                    sp = os.path.join(td, s)
                for label, argv in (("无参数", [sys.executable, sp]),
                                    ("--help", [sys.executable, sp, "--help"])):
                    try:
                        r = subprocess.run(argv, capture_output=True, text=True, timeout=30)
                        if r.returncode != 0:
                            tail = (r.stderr or r.stdout or "").strip().splitlines()
                            issues.append(f"沙箱裸跑[{s} {label}] exit={r.returncode} "
                                          f"→ {(tail[-1] if tail else '')[:80]}")
                    except subprocess.TimeoutExpired:
                        issues.append(f"沙箱裸跑[{s} {label}] 30 秒超时（评测环境会判死）")
                sandbox_ran.append(s.split("/")[-1])
    ok = "✅" if not issues else "❌"
    sb = f"沙箱裸跑 {len(sandbox_ran)} 脚本全过" if sandbox_ran else "无脚本·无沙箱风险"
    print(f"{ok} {zname}: v{meta.get('version')} | examples {len(ez)}/{len(ee)} | "
          f"引用实体 {len(set(refs))} 个 | 个人残留 {'无' if not leaked else leaked} | {sb}")
    return issues

def main():
    args = sys.argv[1:]
    if not args or "-h" in args or "--help" in args:
        print(__doc__.strip().splitlines()[1] if __doc__ else "publish_check.py")
        print("用法：python3 publish_check.py 包1.zip [包2.zip ...] [--leak 词1,词2]")
        print("检查 8 项：杂物 / 必填字段 / examples zh-en 配对 / 版本号一致 / 引用实体 / UTF-8 / 个人词残留 / 沙箱裸跑模拟。")
        print("个人词：同目录 leak_words.local.txt（逗号分隔，不入发布包）或 --leak 注入。")
        print("有问题 exit 1，全过 exit 0。")
        sys.exit(0)
    all_issues = []
    for zpath in args:
        all_issues += check(zpath)
    if all_issues:
        print("\n❌ 问题清单:", *all_issues, sep="\n")
        sys.exit(1)
    print("\n✅ 抽查全过，0 问题")

if __name__ == "__main__":
    main()
