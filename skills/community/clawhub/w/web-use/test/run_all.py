#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web-use 全量自测一键入口（规范 Step 4 要求的"真实可跑验证集"）。

为什么需要这个文件：本包的断言**内嵌在各脚本的 `--selftest` 里**（不是 pytest 用例），
以前只能靠 SKILL.md 里一段 bash for 循环逐个跑。问题是：
  1. 循环要手抄套件名，漏一个不会有人发现；
  2. **断言总数会悄悄缩水**——改了代码删了几条断言，只要各套件自己还是全过，
     没有任何东西会拦住；SKILL.md 里写的数字也会跟着过时（v2.6.0/v2.7.0 就漂过）。
所以这里把"套件清单"与"断言数下限"都变成**可执行断言**。

用法：
    python3 test/run_all.py              # 跑全部套件，任一失败整体退出码非 0
    python3 test/run_all.py --verbose    # 额外打印每个套件的明细行
    python3 test/run_all.py --selfcheck  # 只自检本入口（解析逻辑 + 基线表 + 可移植性）

退出码：0 = 全过；1 = 有套件失败或断言数低于基线；2 = 找不到 scripts/ 目录。
"""

from __future__ import print_function

import os
import re
import subprocess
import sys

# 用 __file__ 相对定位，**不写死任何绝对路径**（可移植性红线：通用包不得含作者机器路径）
_HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(_HERE)
SCRIPTS = os.path.join(SKILL_ROOT, "scripts")

# 套件清单 -> 断言数下限（基线）。
# 下限而非等值：允许后续新增断言，但**减少**会被拦住。
# 改代码时若断言数变化，先确认是"新增"还是"悄悄丢了"，再同步这里的数字与 SKILL.md。
SUITES = {
    "browser_inventory": 100,
    "browser_engine": 79,
    "html_extract": 53,
    "probe_site": 92,
    "browser_fetch": 34,
    "browser_ctl": 52,
    "scaffold_export": 62,
}

# 两种自测输出格式都要认（各套件历史遗留，未统一）：
#   "  通过 79 / 79"          （browser_engine / html_extract / ...）
#   "xxx selftest: 99 项通过, 0 项失败"  （browser_inventory）
_COUNT_RE = re.compile(r"(?:通过\s*(\d+)|(\d+)\s*项通过)")
_FAIL_RE = re.compile(r"^\s*FAIL\b", re.M)


def _count(text):
    """从自测输出里解析"通过条数"；解析不出来返回 None（按失败处理，不静默）。"""
    m = _COUNT_RE.search(text)
    if not m:
        return None
    return int(m.group(1) or m.group(2))


def run_suite(name, verbose=False):
    """跑单个套件的 --selftest，返回 (ok, passed_count, note)。"""
    script = os.path.join(SCRIPTS, name + ".py")
    if not os.path.isfile(script):
        return False, None, "脚本不存在：%s" % script

    env = dict(os.environ)
    # 关键：各套件 --selftest 会 import 同目录模块，不加这个就会在 scripts/ 下
    # 生成 __pycache__/*.pyc —— 平台按扩展名白名单过滤，二进制文件会被拒收。
    # （本包踩过两次：跑完自测忘了清，上传闸门从 97 掉到 94。）
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    try:
        proc = subprocess.run(
            [sys.executable, script, "--selftest"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=env, timeout=600)
    except subprocess.TimeoutExpired:
        return False, None, "超时（>600s）"
    except Exception as e:                      # noqa: BLE001 - 收敛为受控错误，不裸露 traceback
        return False, None, "%s: %s" % (type(e).__name__, e)

    out = proc.stdout.decode("utf-8", "replace")
    if verbose:
        for line in out.splitlines():
            if line.strip():
                print("    | " + line)

    n_fails = len(_FAIL_RE.findall(out))
    passed = _count(out)
    if proc.returncode != 0:
        return False, passed, "退出码 %d（%d 条 FAIL）" % (proc.returncode, n_fails)
    if n_fails:
        return False, passed, "退出码 0 但有 %d 条 FAIL" % n_fails
    if passed is None:
        return False, None, "无法从输出解析通过条数（格式变了？）"
    return True, passed, ""


def selfcheck():
    """自检：验证本入口自己的解析逻辑与基线表，不依赖任何外部套件。

    为什么需要：`_count()` 要认两种历史遗留的输出格式，正则改坏了会**静默**把
    "解析不出条数" 当成失败，或反过来把失败当成通过。所以用 assert 把解析契约钉住。
    跑法：python3 test/run_all.py --selfcheck
    """
    # 1) 两种自测输出格式都必须能解析出正确的通过条数
    assert _count("  通过 79 / 79") == 79, "格式A（通过 N / M）解析失败"
    assert _count("browser_inventory selftest: 99 项通过, 0 项失败") == 99, \
        "格式B（N 项通过）解析失败"
    assert _count("  通过 46 / 46\n") == 46, "带尾随换行解析失败"

    # 2) 解析不出来必须返回 None（按失败处理），绝不能返回 0 冒充"通过 0 条"
    assert _count("完全无法识别的输出") is None, "无法解析时应返回 None"
    assert _count("") is None, "空输出应返回 None"

    # 3) FAIL 行计数：只认行首（允许缩进），避免把正文里的 FAIL 字样误计
    assert len(_FAIL_RE.findall("  FAIL 某条断言\n  PASS 另一条")) == 1, "FAIL 行计数错"
    assert len(_FAIL_RE.findall("PASS 全部通过")) == 0, "无 FAIL 时应为 0"

    # 4) 基线表完整性：每个套件名都必须对应 scripts/ 下真实存在的脚本
    for name in SUITES:
        assert os.path.isfile(os.path.join(SCRIPTS, name + ".py")), \
            "基线表里的 %s 在 scripts/ 下不存在（改名了？）" % name

    # 5) 基线必须是正整数，且与 SKILL.md 声明的合计一致（防两处数字各自漂移）
    assert all(isinstance(v, int) and v > 0 for v in SUITES.values()), "基线值必须为正整数"
    assert sum(SUITES.values()) == 472, \
        "基线合计应为 472，与 SKILL.md 声明一致；若确实增减了断言，两处都要同步"

    # 6) 相对定位不能被破坏（可移植性红线：本文件不得写死作者机器的家目录路径）
    assert os.path.isdir(SCRIPTS), "scripts/ 定位失败：%s" % SCRIPTS
    assert _HERE.endswith("test"), "本文件必须位于包内 test/ 下（靠 __file__ 相对定位）"
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    # 要查的串必须**拆开构造**：直接写字面量会让本行代码自身命中，断言永远失败
    # （自引用陷阱，实测踩过）。拼接后源码里不存在完整的绝对家目录前缀。
    home_prefix = "/" + "home" + "/"
    assert home_prefix not in src, "本文件不得含绝对家目录路径（通用包可移植性红线）"

    print("  run_all.py --selfcheck: 6 组断言全过")
    return 0


def main(argv):
    if "--selfcheck" in argv:
        return selfcheck()

    verbose = "--verbose" in argv or "-v" in argv

    if not os.path.isdir(SCRIPTS):
        print("找不到 scripts/ 目录：%s" % SCRIPTS)
        print("→ 本文件必须留在包内 test/ 下运行（靠 __file__ 相对定位）。")
        return 2

    print("web-use 全量自测  (%s)" % sys.version.split()[0])
    print("包根目录: %s" % SKILL_ROOT)
    print("-" * 62)

    all_ok = True
    total = 0
    for name in sorted(SUITES):
        baseline = SUITES[name]
        ok, passed, note = run_suite(name, verbose)
        if not ok:
            all_ok = False
            print("  [FAIL] %-20s %s" % (name, note))
            continue
        if passed < baseline:
            # 断言缩水 = 有保护被悄悄删掉了。这是本入口存在的核心理由。
            all_ok = False
            print("  [FAIL] %-20s 断言数 %d < 基线 %d（有断言被删？）"
                  % (name, passed, baseline))
            continue
        total += passed
        extra = "" if passed == baseline else "（基线 %d，新增 %d）" % (baseline, passed - baseline)
        print("  [ OK ] %-20s %d 条%s" % (name, passed, extra))

    print("-" * 62)
    baseline_total = sum(SUITES.values())
    print("  断言合计 %d（基线 %d）" % (total, baseline_total))

    # 单独执行跨模块回归，unittest 测试数与脚本断言数分别统计。
    regression = subprocess.run([sys.executable, "-B", os.path.join(_HERE, "regression.py")],
                                capture_output=True, text=True, timeout=120)
    count = re.search(r"Ran (\d+) tests?", regression.stderr)
    if regression.returncode or not count or int(count.group(1)) < 23:
        print("  [FAIL] 跨模块回归", regression.stdout, regression.stderr)
        all_ok = False
    else:
        print("  [ OK ] 跨模块回归 %s 项" % count.group(1))

    # pyc 扫描必须在打印 RESULT **之前**：否则只有 pyc 问题时会输出自相矛盾的
    # "RESULT: PASS" 却退出码 1（实测踩到过这个顺序瑕疵）。
    # 即便设了 PYTHONDONTWRITEBYTECODE，也要确认没留下二进制残留 ——
    # 平台按扩展名白名单过滤，非文本文件会被直接拒收（本包踩过两次）。
    stray = []
    for root, dirs, files in os.walk(SKILL_ROOT):
        if "__pycache__" in dirs:
            stray.append(os.path.join(root, "__pycache__"))
        stray.extend(os.path.join(root, f) for f in files if f.endswith(".pyc"))
    if stray:
        all_ok = False
        print("  [WARN] 发现 pyc 残留（会被上传平台拒收），请清理：")
        for s in stray:
            print("         %s" % s)

    if all_ok:
        print("  RESULT: PASS")
    else:
        print("  RESULT: FAIL")
    print("=" * 62)

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
