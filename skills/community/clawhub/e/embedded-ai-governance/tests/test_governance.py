# -*- coding: utf-8 -*-
"""embedded-ai-governance 自检套件。

覆盖：规则派生（init/sync/check）、分层依赖检查（正例/越层/外部白名单/unknown）。
含变异测试：注入错误后必须变红，revert 后 md5 一致必须回绿——证明测试真能抓错，
不是永远绿的摆设。

运行：python tests/test_governance.py
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
GEN = os.path.join(ROOT, "scripts", "gen_rules.py")
LAY = os.path.join(ROOT, "scripts", "check_layers.py")

passed = 0
failed = []


def check(name, cond, detail=""):
    global passed
    if cond:
        passed += 1
        print("  PASS  %s" % name)
    else:
        failed.append(name)
        print("  FAIL  %s  %s" % (name, detail))


def run(*args):
    p = subprocess.run([sys.executable] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def md5(path):
    with open(path, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


def write(path, text):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def test_gen_rules(tmp):
    print("\n[gen_rules] 规则派生与漂移检查")
    proj = os.path.join(tmp, "proj_gen")
    os.makedirs(proj)
    rc, out = run(GEN, "init", "--root", proj)
    check("init 返回 0", rc == 0, out)
    master = os.path.join(proj, "docs", "ai-rules.md")
    check("主规则已生成", os.path.isfile(master))
    for rel in ["CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md",
                ".cursor/rules/embedded.mdc", ".windsurfrules"]:
        check("派生存在: %s" % rel, os.path.isfile(os.path.join(proj, rel.replace("/", os.sep))))
    rc, out = run(GEN, "check", "--root", proj)
    check("check 无漂移返回 0", rc == 0, out)

    # 变异 1：改派生文件 -> 必须漂移（red）
    target = os.path.join(proj, "CLAUDE.md")
    orig = io.open(target, encoding="utf-8").read()
    write(target, orig + "\nMUTATION\n")
    rc, out = run(GEN, "check", "--root", proj)
    check("变异后 check 返回 1（能抓漂移）", rc == 1, out)

    # 变异 2：复写回来 -> md5 一致且回绿（revert）
    rc, out = run(GEN, "sync", "--root", proj)
    check("sync 返回 0", rc == 0, out)
    rc, out = run(GEN, "check", "--root", proj)
    check("回退后 check 回绿", rc == 0, out)
    h1 = md5(target)
    write(target, orig)
    check("回退后 md5 与原始一致", md5(target) == h1)

    # 硬纪律：init 之前就存在的手写文件必须保留，sync 拒绝覆盖
    proj2 = os.path.join(tmp, "proj_handwrite")
    os.makedirs(proj2)
    custom = os.path.join(proj2, "AGENTS.md")
    write(custom, "USER HANDWRITTEN CONTENT\n")  # 先放手写文件，再 init
    rc, out = run(GEN, "init", "--root", proj2)
    check("init 遇手写文件仍返回 0", rc == 0, out)
    check("手写文件未被覆盖",
          "USER HANDWRITTEN" in io.open(custom, encoding="utf-8").read(), out)
    # init 遇已存在的 master：不覆盖内容，但必须继续派生（旧实现直接 return 导致什么都不做）
    proj3 = os.path.join(tmp, "proj_master_exists")
    os.makedirs(os.path.join(proj3, "docs"))
    write(os.path.join(proj3, "docs", "ai-rules.md"), "# 我的现有规则\n")
    rc, out = run(GEN, "init", "--root", proj3)
    check("init 已有 master 仍继续派生", os.path.isfile(os.path.join(proj3, "CLAUDE.md")), out)
    check("init 已有 master 不覆盖内容",
          io.open(os.path.join(proj3, "docs", "ai-rules.md"), encoding="utf-8").read() == "# 我的现有规则\n")
    rc, out = run(GEN, "sync", "--root", proj2)
    check("sync 拒绝覆盖手写文件", "拒绝覆盖" in out, out)
    rc, out = run(GEN, "check", "--root", proj2)
    check("未认领的手写文件豁免漂移", rc == 0, out)
    # adopt：显式认领 -> 纳入管控，且原件备份
    rc, out = run(GEN, "adopt", "--root", proj2)
    check("adopt 返回 0", rc == 0, out)
    check("adopt 后原手写内容备份为 .bak",
          "USER HANDWRITTEN" in io.open(custom + ".bak", encoding="utf-8").read(), out)
    check("adopt 后文件带受控标记", "AUTO-GENERATED" in io.open(custom, encoding="utf-8").read())
    rc, out = run(GEN, "check", "--root", proj2)
    check("adopt 后纳入漂移管控且一致", rc == 0, out)
    write(custom, "TAMPERED\n")
    rc, out = run(GEN, "check", "--root", proj2)
    check("adopt 后被篡改能抓到（标记删了也照样报）", rc == 1, out)


    # sync 单独运行（不经 init）也必须把写出目标登记进受控清单，
    # 否则标记被删后会被当成手写文件豁免漂移（ClawScan instruction_scope concern）
    proj4 = os.path.join(tmp, "proj_sync_only")
    os.makedirs(os.path.join(proj4, "docs"))
    write(os.path.join(proj4, "docs", "ai-rules.md"), "# 规则\n\n- 只做必须做的事\n")
    rc, out = run(GEN, "sync", "--root", proj4)
    check("sync 无 init 直接运行返回 0", rc == 0, out)
    ledger4 = os.path.join(proj4, "docs", ".ai-rules-controlled.json")
    check("sync 后受控清单已生成", os.path.isfile(ledger4), out)
    rc, out = run(GEN, "check", "--root", proj4)
    check("sync 后 check 通过", rc == 0, out)
    tgt4 = os.path.join(proj4, "CLAUDE.md")
    write(tgt4, "TAMPERED, marker removed\n")
    rc, out = run(GEN, "check", "--root", proj4)
    check("sync 生成文件删标记篡改后仍报漂移", rc == 1, out)

    # dry-run 不写派生、不建清单
    proj5 = os.path.join(tmp, "proj_sync_dry")
    os.makedirs(os.path.join(proj5, "docs"))
    write(os.path.join(proj5, "docs", "ai-rules.md"), "# 规则\n")
    rc, out = run(GEN, "sync", "--root", proj5, "--dry-run")
    check("sync --dry-run 返回 0", rc == 0, out)
    check("dry-run 不写受控清单",
          not os.path.exists(os.path.join(proj5, "docs", ".ai-rules-controlled.json")), out)
    check("dry-run 不写派生文件", not os.path.exists(os.path.join(proj5, "CLAUDE.md")), out)


def test_layers(tmp):
    print("\n[check_layers] 分层依赖检查")
    proj = os.path.join(tmp, "proj_layers")
    os.makedirs(proj)
    cfg = os.path.join(proj, "layers.json")
    rc, out = run(LAY, "sample", "--out", cfg)
    check("sample 返回 0", rc == 0, out)

    write(os.path.join(proj, "app", "main.c"),
          '#include "service/soft_timer.h"\n#include "hal/gpio.h"\n#include <stdio.h>\n')
    write(os.path.join(proj, "service", "soft_timer.c"),
          '#include "driver/ringbuf.h"\n#include "freertos/FreeRTOS.h"\n')
    write(os.path.join(proj, "driver", "ringbuf.c"),
          '#include "app/main.h"\n')  # 反向依赖：Driver -> App，应报

    rc, out = run(LAY, "check", "--root", proj, "--config", cfg)
    check("越层时返回 1", rc == 1, out)
    check("报出 driver/ringbuf.c 反向依赖", "driver/ringbuf.c" in out, out)
    check("标准库 stdio 不报", "stdio.h" not in out, out)
    check("RTOS 头不报", "FreeRTOS.h" not in out, out)

    rc, out = run(LAY, "check", "--root", proj, "--config", cfg, "--format", "md")
    check("md 格式输出表格", "| 文件 | 行 | 源层 | include | 目标层 |" in out, out)
    rc, out = run(LAY, "check", "--root", proj, "--config", cfg, "--format", "json")
    try:
        data = json.loads(out)
        check("json 格式可解析", isinstance(data.get("violations"), list))
    except Exception as e:
        check("json 格式可解析", False, str(e))

    # 变异：修掉越层依赖 -> 必须回绿（red -> revert）
    bad = os.path.join(proj, "driver", "ringbuf.c")
    orig = io.open(bad, encoding="utf-8").read()
    write(bad, '#include "driver/ringbuf.h"\n')
    rc, out = run(LAY, "check", "--root", proj, "--config", cfg)
    check("修复越层后回绿", rc == 0, out)
    write(bad, orig)
    rc, out = run(LAY, "check", "--root", proj, "--config", cfg)
    check("还原变异后重新变红（证明测试有效）", rc == 1, out)


def test_external_shadow_bug(tmp):
    """回归：external_ok 里的 hal/driver 曾吞掉内部层前缀，导致 driver->hal 漏报。"""
    print("\n[check_layers] 层名与外部白名单冲突（bug 回归）")
    proj = os.path.join(tmp, "proj_shadow")
    os.makedirs(proj)
    cfg = os.path.join(proj, "layers.json")
    run(LAY, "sample", "--out", cfg)
    write(os.path.join(proj, "driver", "d.c"), '#include "hal/gpio.h"\n')
    rc, out = run(LAY, "check", "--root", proj, "--config", cfg)
    check("driver -> hal 越层被抓到（不再被 external_ok 吞）", rc == 1 and "hal/gpio.h" in out, out)
    check("报出源层 Driver 目标层 HAL", "Driver" in out and "HAL" in out, out)


def test_baseline(tmp):
    """基线机制：存量越层可豁免，新增越层仍报。"""
    print("\n[check_layers] 存量基线")
    proj = os.path.join(tmp, "proj_baseline")
    os.makedirs(proj)
    cfg = os.path.join(proj, "layers.json")
    run(LAY, "sample", "--out", cfg)
    base = os.path.join(proj, "baseline.json")
    write(os.path.join(proj, "driver", "d.c"), '#include "app/main.h"\n')
    rc, out = run(LAY, "baseline", "--root", proj, "--config", cfg, "--out", base)
    check("baseline 生成成功", rc == 0 and os.path.isfile(base), out)
    rc, out = run(LAY, "check", "--root", proj, "--config", cfg, "--baseline", base)
    check("存量越层被豁免后回绿", rc == 0, out)
    # 新增一条越层 -> 必须报
    write(os.path.join(proj, "driver", "e.c"), '#include "service/log.h"\n')
    rc, out = run(LAY, "check", "--root", proj, "--config", cfg, "--baseline", base)
    check("新增越层仍被抓（基线不掩盖新问题）", rc == 1 and "新增" in out, out)


def test_conditional_and_relative(tmp):
    """回归：#if 0 死代码误报 + 相对路径 include 漏报。"""
    print("\n[check_layers] 条件编译与相对路径")
    cfg = os.path.join(tmp, "proj_cond", "layers.json")
    os.makedirs(os.path.dirname(cfg))
    run(LAY, "sample", "--out", cfg)

    def scan_one(label, code, expect_in, expect_out):
        proj = os.path.join(tmp, "case_" + label.replace(" ", "_").replace("/", "_"))
        os.makedirs(os.path.join(proj, "driver"), exist_ok=True)
        write(os.path.join(proj, "driver", "a.c"), code)
        rc, out = run(LAY, "check", "--root", proj, "--config", cfg)
        for token in expect_in:
            check("%s: 报 %s" % (label, token), token in out, out)
        for token in expect_out:
            check("%s: 不报 %s" % (label, token), token not in out, out)

    scan_one("if0", '#if 0\n#include "app/dead.h"\n#endif\n', [], ["app/dead.h"])
    scan_one("if1", '#if 1\n#include "app/live.h"\n#else\n#include "app/dead.h"\n#endif\n',
             ["app/live.h"], ["app/dead.h"])
    scan_one("if0else", '#if 0\n#include "app/dead.h"\n#else\n#include "app/live.h"\n#endif\n',
             ["app/live.h"], ["app/dead.h"])
    scan_one("ifdef", '#ifdef FEATURE\n#include "app/maybe.h"\n#endif\n', ["app/maybe.h"], [])
    scan_one("relative", '#include "../hal/gpio.h"\n', ["gpio.h"], [])
    scan_one("elif", '#if 0\n#include "app/dead.h"\n#elif 1\n#include "app/live.h"\n#endif\n',
             ["app/live.h"], ["app/dead.h"])
    scan_one("linecomment", '// #include "app/comment.h"\n', [], ["app/comment.h"])
    scan_one("blockcomment", '/*\n#include "app/block.h"\n*/\n', [], ["app/block.h"])


def test_config_validation(tmp):
    """回归：配置错误不能静默假绿，非法 JSON 不能抛 traceback。"""
    print("\n[check_layers] 配置校验")
    proj = os.path.join(tmp, "proj_valid")
    os.makedirs(os.path.join(proj, "driver"))
    write(os.path.join(proj, "driver", "a.c"), '#include "app/x.h"\n')
    good = os.path.join(proj, "good.json")
    run(LAY, "sample", "--out", good)

    empty = os.path.join(proj, "empty.json")
    write(empty, '{"layers": [], "external_ok": []}')
    rc, out = run(LAY, "check", "--root", proj, "--config", empty)
    check("空 layers 拒绝假绿（rc=2）", rc == 2, out)

    badjson = os.path.join(proj, "bad.json")
    write(badjson, "{not json")
    rc, out = run(LAY, "check", "--root", proj, "--config", badjson)
    check("非法 JSON 友好报错无 traceback", rc == 2 and "Traceback" not in out, out)

    unknown = os.path.join(proj, "unknown.json")
    cfg = json.loads(io.open(good, encoding="utf-8").read())
    cfg["layers"][3]["allow"] = ["NonExistent"]
    write(unknown, json.dumps(cfg))
    rc, out = run(LAY, "check", "--root", proj, "--config", unknown)
    check("allow 引用未知层被拦", rc == 2 and "未定义层" in out, out)

    dup = os.path.join(proj, "dup.json")
    cfg = json.loads(io.open(good, encoding="utf-8").read())
    cfg["layers"].append(dict(cfg["layers"][0]))
    write(dup, json.dumps(cfg))
    rc, out = run(LAY, "check", "--root", proj, "--config", dup)
    check("重复层名被拦", rc == 2 and "重复" in out, out)


def test_baseline_normalized(tmp):
    """回归：基线键用归一化 include，换相对写法不算新增。"""
    print("\n[check_layers] 基线归一化键")
    proj = os.path.join(tmp, "proj_bnorm")
    os.makedirs(os.path.join(proj, "driver"))
    cfg = os.path.join(proj, "layers.json")
    run(LAY, "sample", "--out", cfg)
    write(os.path.join(proj, "driver", "a.c"), '#include "../app/x.h"\n')
    base = os.path.join(proj, "base.json")
    rc, out = run(LAY, "baseline", "--root", proj, "--config", cfg, "--out", base)
    check("基线生成（已归一化）", rc == 0, out)
    data = json.loads(io.open(base, encoding="utf-8").read())
    check("基线键存的是归一化路径", data["violations"][0][2] == "app/x.h", str(data["violations"][0]))
    rc, out = run(LAY, "check", "--root", proj, "--config", cfg, "--baseline", base)
    check("归一化基线命中，回绿", rc == 0, out)


def test_tool_result_verification(tmp):
    """工具结果验收纪律：参考册存在且含关键判据，主规则模板派生后仍带该节。

    含变异测试：删掉主规则里的验收节 -> 必须变红，revert 后 md5 一致必须回绿。
    """
    print("\n[tool-result-verification] 工具结果验收纪律")
    ref = os.path.join(ROOT, "references", "tool-result-verification.md")
    check("参考册存在", os.path.isfile(ref))
    body = io.open(ref, encoding="utf-8").read()
    # 关键判据必须在册（缺一条就是纪律不完整）
    for kw in ["写后回读", "报 success ≠ 生效", "四级验收链",
               "求解成功", "数据有效", "物理合理", "工程达标",
               "退出码不能替代未覆盖项", "禁止盲目重试",
               "禁止兜底绕过", "只标疑点", "静默丢字段", "静默返回空 ID"]:
        check("参考册含判据：%s" % kw, kw in body, "缺失")
    # 失效形态清单必须成规模（防退化成空壳）：只数 1.1 节内的编号行
    sec = body.split("### 1.1")[1].split("### 1.2")[0] if "### 1.1" in body else ""
    rows = [ln for ln in sec.splitlines() if re.match(r"^\| \d+ \|", ln)]
    check("失效形态清单不少于 15 条", len(rows) >= 15, "实际 %d" % len(rows))

    # 主规则模板必须含验收节，且 init 派生后仍在
    tpl = os.path.join(ROOT, "templates", "rules-master.md")
    tpl_text = io.open(tpl, encoding="utf-8").read()
    check("模板含「工具结果验收」节", "## 工具结果验收" in tpl_text)
    for kw in ["独立于写入动作", "四级验收", "退出码不能替代未覆盖项",
               "只标疑点不给通过/不通过", "禁止盲目重试", "禁止兜底绕过"]:
        check("模板含硬纪律：%s" % kw, kw in tpl_text, "缺失")

    proj = os.path.join(tmp, "proj_trv")
    os.makedirs(proj)
    rc, out = run(GEN, "init", "--root", proj)
    check("init 返回 0", rc == 0, out)
    master = os.path.join(proj, "docs", "ai-rules.md")
    derived = io.open(master, encoding="utf-8").read()
    check("派生主规则带验收节", "## 工具结果验收" in derived)
    claude = os.path.join(proj, "CLAUDE.md")
    check("派生到 CLAUDE.md 仍带验收节",
          "## 工具结果验收" in io.open(claude, encoding="utf-8").read())

    # 变异：删掉派生主规则里的验收节 -> 派生文件必须漂移（red）
    before = md5(master)
    cut = derived.split("## 工具结果验收")[0]
    write(master, cut)
    rc, out = run(GEN, "check", "--root", proj)
    check("删验收节后 check 返回 1（能抓漂移）", rc == 1, out)
    # revert：把主规则写回原文（sync 只重派生下游，不还原主规则本身）
    write(master, derived)
    check("revert 后主规则 md5 一致", md5(master) == before,
          "%s != %s" % (md5(master), before))
    rc, out = run(GEN, "sync", "--root", proj)
    check("sync 返回 0", rc == 0, out)
    rc, out = run(GEN, "check", "--root", proj)
    check("revert 后 check 回绿", rc == 0, out)


def main():
    tmp = tempfile.mkdtemp(prefix="eag_test_")
    try:
        test_gen_rules(tmp)
        test_layers(tmp)
        test_external_shadow_bug(tmp)
        test_baseline(tmp)
        test_conditional_and_relative(tmp)
        test_config_validation(tmp)
        test_baseline_normalized(tmp)
        test_tool_result_verification(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%s" % "=" * 50)
    print("结果：%d PASS / %d FAIL" % (passed, len(failed)))
    for name in failed:
        print("  FAILED: %s" % name)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
