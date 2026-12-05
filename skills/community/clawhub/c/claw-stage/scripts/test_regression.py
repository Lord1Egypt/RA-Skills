#!/usr/bin/env python3
"""工期编排 skill 回归测试。

此前这个 skill 一个单测都没有，全部靠"跑一遍看着对"。结果是：
3 栋时算出的计划已突破合同工期、退出码仍是 0；配置缺楼栋清单时静默
生成 189 条楼栋为空的数据；跨格式核对只对上 1 项也打勾。这些都跑过，
但没人报错。

本文件把已发现的每一类缺陷固化成用例，改代码后先跑它。

用法：
  python3 test_regression.py          # 全部
  python3 test_regression.py -v       # 显示每条用例
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
ASSETS = os.path.join(SKILL, "assets")
PY = sys.executable

VERBOSE = "-v" in sys.argv
PASS = FAIL = 0
FAILED = []


def _run(args, cwd=HERE):
    r = subprocess.run([PY] + args, capture_output=True, text=True, cwd=cwd)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def case(name, fn):
    global PASS, FAIL
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, f"{type(e).__name__}: {e}"
    if ok:
        PASS += 1
        if VERBOSE:
            print(f"  ✓ {name}　{detail}")
    else:
        FAIL += 1
        FAILED.append((name, detail))
        print(f"  ✗ {name}　{detail}")


def base_cfg(n_build=2, floors=26, contract_days=570):
    units = 26 / 26.0
    return {
        "project": "回归测试项目", "type": "住宅", "start_date": "2026-12-01",
        "contract_days": contract_days, "floors": floors, "building_lag": 30,
        "buildings": [{"name": f"{i}#楼", "floors": floors} for i in range(1, n_build + 1)],
        "holidays": [["2027-01-20", "2027-02-20"], ["2028-01-15", "2028-02-10"]],
        "rest_weekdays": [],
        "quantities": {
            "earthwork_m3": 45000, "pile_root": 160,
            "concrete_basement_m3": 12000, "concrete_upper_m3": 15600 * (n_build / 2),
            "masonry_m3": 4200 * (n_build / 2), "facade_m2": 24000 * (n_build / 2),
            "plaster_m2": 52000 * (n_build / 2), "mep_m": 40000 * (n_build / 2),
            "finish_m2": 40000 * (n_build / 2), "roof_m2": 2000 * (n_build / 2),
            "pipe_m": 3500, "road_m2": 6000, "elevator_unit": 4, "equip_unit": 12,
        },
    }


def tmpdir():
    d = tempfile.mkdtemp(prefix="gb_reg_")
    return d


# ---------------------------------------------------------------- 配置校验
def t_missing_buildings():
    d = tmpdir()
    cfg = base_cfg()
    cfg.pop("buildings")
    p = os.path.join(d, "c.json")
    json.dump(cfg, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    code, out = _run(["ledger.py", p, "-o", "t", "-d", d])
    ok = code == 2 and "楼栋清单" in out and "Traceback" not in out
    return ok, f"退出码 {code}（期望 2），未崩栈={'Traceback' not in out}"


def t_bad_date():
    d = tmpdir()
    cfg = base_cfg()
    cfg["start_date"] = "2026-13-45"
    p = os.path.join(d, "c.json")
    json.dump(cfg, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    code, out = _run(["ledger.py", p, "-o", "t", "-d", d])
    ok = code == 2 and "开工日期不合法" in out and "Traceback" not in out
    return ok, f"退出码 {code}，中文报错={'开工日期不合法' in out}"


def t_missing_contract():
    d = tmpdir()
    cfg = base_cfg()
    cfg.pop("contract_days")
    p = os.path.join(d, "c.json")
    json.dump(cfg, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    code, out = _run(["ledger.py", p, "-o", "t", "-d", d])
    return code == 2 and "合同工期" in out, f"退出码 {code}"


def t_dup_building():
    d = tmpdir()
    cfg = base_cfg()
    cfg["buildings"] = [{"name": "1#楼", "floors": 26}, {"name": "1#楼", "floors": 26}]
    p = os.path.join(d, "c.json")
    json.dump(cfg, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    code, out = _run(["ledger.py", p, "-o", "t", "-d", d])
    return code == 2 and "重复" in out, f"退出码 {code}"


# ---------------------------------------------------------------- 可行性阻断
def t_two_buildings_ok():
    d = tmpdir()
    p = os.path.join(d, "c.json")
    json.dump(base_cfg(2), open(p, "w", encoding="utf-8"), ensure_ascii=False)
    code, out = _run(["ledger.py", p, "-o", "t", "-d", d, "--asof", "2027-08-16"])
    ok = code == 0 and os.path.exists(os.path.join(d, "t.json"))
    return ok, f"退出码 {code}，产物存在={os.path.exists(os.path.join(d, 't.json'))}"


def t_three_buildings_blocked():
    """3 栋会突破 540 天，必须拒绝出交付物。这是原缺陷的核心。"""
    d = tmpdir()
    p = os.path.join(d, "c.json")
    json.dump(base_cfg(3, contract_days=540), open(p, "w", encoding="utf-8"), ensure_ascii=False)
    code, out = _run(["ledger.py", p, "-o", "t", "-d", d])
    produced = os.path.exists(os.path.join(d, "t.json"))
    ok = code == 2 and "计划不可行" in out and not produced
    return ok, f"退出码 {code}，报不可行={'计划不可行' in out}，产物存在={produced}"


def t_blocked_tells_reason():
    """阻断必须说清为什么、怎么改，不能只说一句失败。"""
    d = tmpdir()
    p = os.path.join(d, "c.json")
    json.dump(base_cfg(5, contract_days=540), open(p, "w", encoding="utf-8"), ensure_ascii=False)
    code, out = _run(["ledger.py", p, "-o", "t", "-d", d])
    hints = sum(k in out for k in ("总时差为负", "并行施工", "处理办法"))
    return code == 2 and hints >= 3, f"退出码 {code}，给出原因与办法 {hints}/3"


# ---------------------------------------------------------------- 数据正确性
def t_units_present():
    """有量必有单位。曾 346 条全空，报量时看不出是方还是平方。"""
    d = tmpdir()
    p = os.path.join(d, "c.json")
    json.dump(base_cfg(2), open(p, "w", encoding="utf-8"), ensure_ascii=False)
    _run(["ledger.py", p, "-o", "t", "-d", d, "--asof", "2027-08-16"])
    rows = json.load(open(os.path.join(d, "t.json"), encoding="utf-8"))
    bad = [r for r in rows if isinstance(r.get("qty"), (int, float)) and not r.get("unit")]
    return not bad, f"有量无单位 {len(bad)} 条"


def t_idempotent():
    """同配置跑两次，数据必须一致（否则无法复核）。"""
    d1, d2 = tmpdir(), tmpdir()
    p = os.path.join(d1, "c.json")
    json.dump(base_cfg(2), open(p, "w", encoding="utf-8"), ensure_ascii=False)
    for d in (d1, d2):
        _run(["ledger.py", p, "-o", "t", "-d", d, "--asof", "2027-08-16"])
    a = json.load(open(os.path.join(d1, "t.json"), encoding="utf-8"))
    b = json.load(open(os.path.join(d2, "t.json"), encoding="utf-8"))
    return a == b, f"{len(a)} 条一致"


def t_no_empty_building():
    """任何一行都必须有楼栋，不能出现楼栋为空的行。"""
    d = tmpdir()
    p = os.path.join(d, "c.json")
    json.dump(base_cfg(2), open(p, "w", encoding="utf-8"), ensure_ascii=False)
    _run(["ledger.py", p, "-o", "t", "-d", d, "--asof", "2027-08-16"])
    rows = json.load(open(os.path.join(d, "t.json"), encoding="utf-8"))
    empty = [r for r in rows if not (r.get("building") or "").strip()]
    return not empty, f"楼栋为空 {len(empty)}/{len(rows)} 条"


# ---------------------------------------------------------------- 业态资产
def t_module_assets():
    """13 类业态资产必须齐全且节点数对得上。"""
    idx_p = os.path.join(ASSETS, "modules", "_index.json")
    if not os.path.exists(idx_p):
        return False, "缺 assets/modules/_index.json，先跑 parse_modules.py"
    idx = json.load(open(idx_p, encoding="utf-8"))
    n_biz = len(idx.get("index", []))
    total = idx.get("total", 0)
    ok = n_biz == 13 and total >= 2000
    return ok, f"{n_biz} 类业态 / {total} 节点"


def t_module_fields():
    """每类业态的节点都要有完成标准与验证资料——这是模块计划最值钱的两列。"""
    d = os.path.join(ASSETS, "modules")
    bad = []
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".json") or fn.startswith("_"):
            continue
        rows = json.load(open(os.path.join(d, fn), encoding="utf-8"))["nodes"]
        miss = sum(1 for r in rows if not r.get("standard") or not r.get("evidence"))
        if miss:
            bad.append(f"{fn} 缺 {miss}")
    return not bad, "；".join(bad) or "全部完整"


def t_module_export():
    """按业态导出节点表要真的把节点写出来，不是只打印一行日志。"""
    d = tempfile.mkdtemp()
    try:
        rc, out = _run(["modules.py", "--biz", "住宅", "-o", d, "--format", "xlsx"])
        if rc != 0:
            return False, out.strip()[-160:]
        f = os.path.join(d, "住宅业态-移交节点模块.xlsx")
        if not os.path.exists(f):
            return False, "未生成 xlsx"
        from openpyxl import load_workbook
        ws = load_workbook(f).worksheets[0]
        n = sum(1 for r in ws.iter_rows(min_row=4, values_only=True) if r[0])
        return n == 87, f"导出 {n} 行（应为 87）"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_module_unknown():
    """写错业态名要给出可选清单，不能抛堆栈。"""
    rc, out = _run(["modules.py", "--biz", "火星基地"])
    ok = rc == 2 and "未知业态" in out and "Traceback" not in out
    return ok, f"退出码 {rc}"


def t_module_audit():
    """对照要能跑通并给出三层统计；不传 --ledger 的默认路径必须同结果。"""
    d = tempfile.mkdtemp()
    try:
        cfg = os.path.join(d, "c.json")
        json.dump(base_cfg(2), open(cfg, "w", encoding="utf-8"), ensure_ascii=False)
        rc1, _ = _run(["ledger.py", cfg, "-o", "t", "-d", d, "--asof", "2027-08-16"])
        if rc1 != 0:
            return False, "台账未生成，对照无法进行"
        out = os.path.join(d, "对照.xlsx")
        rc, txt = _run(["modules.py", "--biz", "residential", "--audit", cfg,
                        "--ledger", os.path.join(d, "t.json"), "-o", out])
        ok = rc == 0 and os.path.exists(out) and "总计划已落实" in txt
        # 默认路径（不给 --ledger）：曾因 audit 取 t['tid']、而 prepare 给的是 id，
        # KeyError 被译成"配置里缺少必填项：tid"，把用户引向改配置。
        out2 = os.path.join(d, "对照2.xlsx")
        rc2, txt2 = _run(["modules.py", "--biz", "residential", "--audit", cfg, "-o", out2])
        l1 = next((x.strip() for x in txt.split("\n") if "总计划已落实" in x), "")
        l2 = next((x.strip() for x in txt2.split("\n") if "总计划已落实" in x), "")
        ok = ok and rc2 == 0 and l1 and l1 == l2
        return ok, (l2[:70] if ok else f"默认路径 rc={rc2}「{l2[:50]}」")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_ledger_suffix():
    """-o 已经写全扩展名时不能再追加一层（曾生成 台账.json.json）。"""
    d = tempfile.mkdtemp()
    try:
        cfg = os.path.join(d, "c.json")
        json.dump(base_cfg(1), open(cfg, "w", encoding="utf-8"), ensure_ascii=False)
        p = os.path.join(d, "台账.json")
        rc, txt = _run(["ledger.py", cfg, "-o", p, "--format", "json", "--asof", "2027-08-16"])
        doubled = os.path.exists(p + ".json")
        ok = rc == 0 and os.path.exists(p) and not doubled
        return ok, ("台账.json 生成，无重复后缀" if ok
                    else f"rc={rc} 重复后缀={doubled} {txt[-120:]}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_preview_formats():
    """预览要照 Excel 显示：日期不带 00:00:00、竖排不横放、条件格式有底色。"""
    import datetime as dt
    from openpyxl import Workbook
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, PatternFill
    d = tempfile.mkdtemp()
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "S"
        ws["A1"] = "开始"
        ws["B1"] = dt.datetime(2027, 3, 1)
        ws["B1"].number_format = "yyyy-mm-dd"
        ws["C1"] = dt.datetime(2027, 3, 1)
        ws["C1"].alignment = Alignment(textRotation=90)
        ws["B2"] = "■"          # 条件格式要有实际单元格可着色
        ws["C2"] = "■"
        ws.conditional_formatting.add("B2:C2", FormulaRule(
            formula=['AND(B$1<>"",B$1<=$B$1+9)'],
            fill=PatternFill("solid", fgColor="FFBDD7EE")))
        src = os.path.join(d, "t.xlsx")
        wb.save(src)
        out = os.path.join(d, "p.png")        # 故意给错扩展名
        rc, txt = _run(["xlsx_preview.py", src, "S", "-o", out])
        hp = out + ".html"
        ok = rc == 0 and os.path.exists(hp)
        body = open(hp, encoding="utf-8").read() if ok else ""
        checks = {
            "日期无时分秒": "00:00:00" not in body and "2027-03-01" in body,
            "竖排已应用": 'class="vu"' in body,
            "条件格式有底色": "background:#BDD7EE" in body,
            "扩展名补 .html": os.path.exists(hp),
        }
        bad = [k for k, v in checks.items() if not v]
        return not bad, ("日期/竖排/条件格式/扩展名 四项齐" if not bad
                         else f"未通过：{'、'.join(bad)}；{txt[-100:]}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_cli_no_traceback():
    """坏输入一律不出现 Python 堆栈——编计划的人不看 traceback。"""
    d = tempfile.mkdtemp()
    try:
        bad = os.path.join(d, "bad.json")
        open(bad, "w", encoding="utf-8").write('{"project": "x", ')
        rc, out = _run(["ledger.py", bad, "-o", "t", "-d", d])
        ok = rc == 2 and "Traceback" not in out and "不是合法 JSON" in out
        return ok, f"退出码 {rc}"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_all_scripts_smoke():
    """每个脚本 --help 都要能跑，且不出堆栈。

    这条是被自己的重构打的：给 22 个脚本统一加命令行外壳时，有 6 个脚本
    没在顶部 import sys，运行时全部 NameError——而主链路只跑了其中几个，
    没跑到的就一直没发现。逐个冒烟比"看着对"便宜。
    """
    bad = []
    for fn in sorted(os.listdir(HERE)):
        if not fn.endswith(".py") or fn.startswith("__"):
            continue
        if fn == "test_regression.py":      # 自己不算：跑自己会无限递归
            continue
        rc, out = _run([fn, "--help"])
        if "Traceback" in out or "NameError" in out or "SyntaxError" in out or rc not in (0, 2):
            bad.append(f"{fn}(rc={rc})")
    return not bad, "；".join(bad) or f"{len([f for f in os.listdir(HERE) if f.endswith('.py')])} 个脚本全部可运行"


def t_bad_input_no_traceback():
    """坏输入（文件不存在）要收成一句中文，不能吐 Python 堆栈。

    --help 冒烟测不到这条：加了 cli.run 的脚本 --help 走的是 argparse，
    只有真跑 main() 才会进异常层。这里逐个喂不存在的文件，看是不是
    所有入口都收住了。
    """
    bad = []
    checked = 0
    for fn in sorted(os.listdir(HERE)):
        if not fn.endswith(".py") or fn.startswith("__") or fn == "test_regression.py":
            continue
        src = open(os.path.join(HERE, fn), encoding="utf-8").read()
        if "def main" not in src:
            continue          # 纯库模块（plan_io / docx_writer 等）没有入口
        checked += 1
        rc, out = _run([fn, "/nope_不存在.xlsx"])
        if "Traceback" in out:
            bad.append(fn)
    return not bad, ("吐堆栈：" + "、".join(bad)) if bad else f"{checked} 个入口都不吐堆栈"


def t_drag_html_logic():
    """拖拽页的 JS 要在 node 里真跑一遍，不是只过语法。

    原先只做过 `node --check`——那只验语法，pointerdown 写错、吸附算错、
    导出漏字段，语法检查一条都发现不了。这里用最小 DOM stub 把事件回调
    真调起来：拖 21px 后是否落在 8 的倍数、Shift 是否真的不吸附、
    连线重算没有、导出的坐标是否等于拖后的位置、重置是否回原位。
    """
    node = shutil.which("node")
    if not node:
        return True, "无 node，跳过"
    d = tmpdir()
    tpl = os.path.join(SKILL, "assets", "project-config-template.json")
    if not os.path.exists(tpl):
        return True, "缺配置模板，跳过"
    html = os.path.join(d, "drag.html")
    rc, o = _run(["aon_diagram.py", tpl, "--fold", "-o", os.path.join(d, "a.svg"),
                  "--html", html])
    if rc != 0:
        return False, o.strip()[:200]
    r = subprocess.run([node, os.path.join(HERE, "test_drag_html.js"), html],
                       capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        bad = [l for l in out.splitlines() if "✗" in l][:3]
        return False, "；".join(bad) or out.strip()[:160]
    n = out.count("✓")
    return True, f"{n} 项拖拽行为通过（8px 吸附、Shift 自由、连线重算、导出、重置）"


def _has(mod):
    try:
        __import__(mod)
        return True
    except ImportError:
        return False


def t_import_table():
    """用户给的 Excel 计划要能读成任务表：条数、日期、紧前都对。"""
    if not _has("openpyxl"):
        return True, "跳过（无 openpyxl）"
    import openpyxl
    d = tmpdir()
    p = os.path.join(d, "plan.xlsx")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["序号", "计划内容", "计划开始时间", "计划结束时间", "紧前工作"])
    ws.append(["1", "1#楼 桩基施工", "2025-06-01", "2025-06-20", ""])
    ws.append(["2", "1#楼 土方开挖", "2025-06-21", "2025-06-30", "1FS"])
    ws.append(["3", "1#楼 筏板浇筑", "2025-07-01", "2025-07-10", "2"])
    wb.save(p)
    out = os.path.join(d, "plan.json")
    rc, o = _run(["import_plan.py", p, "-o", out])
    if rc != 0:
        return False, o.strip()[:120]
    data = json.load(open(out, encoding="utf-8"))
    ts = data["tasks"]
    if len(ts) != 3:
        return False, f"解析出 {len(ts)} 条，应为 3 条"
    if ts[1]["start"] != "2025-06-21" or ts[2]["end"] != "2025-07-10":
        return False, "日期错位"
    if not ts[1]["pred"] or ts[1]["pred"][0]["id"] != "1":
        return False, "紧前关系没接上"
    return True, f"{len(ts)} 条 / 关系 {data['meta']['relation_count']} 条"


def t_import_check_catches():
    """FS 违例必须报「错」，不能顺着原表照抄。"""
    if not _has("openpyxl"):
        return True, "跳过（无 openpyxl）"
    import openpyxl
    d = tmpdir()
    p = os.path.join(d, "bad.xlsx")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["序号", "计划内容", "计划开始时间", "计划结束时间", "紧前工作"])
    ws.append(["1", "筏板浇筑", "2025-06-01", "2025-06-10", ""])
    ws.append(["2", "地下室结构", "2025-06-05", "2025-06-30", "1FS"])   # 早于 1 结束
    wb.save(p)
    rc, o = _run(["import_plan.py", p, "-o", os.path.join(d, "b.json"), "--check"])
    if rc != 0:
        return False, o.strip()[:120]
    if "[错]" not in o or "早于紧前" not in o:
        return False, "没抓到 FS 违例"
    return True, "抓到 1 处必错"


def t_adjust_logs():
    """施工日志标准表式 日志要能抽出部位/内容/天气/人数。"""
    d = tmpdir()
    p = os.path.join(d, "log.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("工程施工日志\n2025年6月1日 星期日\n"
                "| 当日工程 施工部位 | 9#楼基础 | 当日工程 施工内容 | CFG桩施工 |"
                " 当日工程 形象进度 | 基础 |\n"
                "天气 晴 气温22-30℃ 风力2级 风向/ 南\n"
                "劳务班组情况： 工人3人，管理人员1人\n"
                "施工机械： 桩机一台\n施工检查发现问题： 无\n\n"
                "2025年6月2日 星期一\n"
                "| 当日工程 施工部位 | 9#楼基础 | 当日工程 施工内容 | 土方回填 |"
                " 当日工程 形象进度 | 基础 |\n"
                "天气 中雨 气温20-25℃ 风力5级 风向/ 北\n"
                "工人5人\n施工机械： 挖机一台\n施工检查发现问题： 无\n")
    out = os.path.join(d, "log.xlsx")
    rc, o = _run(["adjust.py", "--log", p, "-o", out])
    if rc != 0:
        return False, o.strip()[:120]
    if "日志 2 条" not in o:
        return False, o.strip()[:120]
    if not _has("openpyxl"):
        return True, "台账页数已生成"
    import openpyxl
    ws = openpyxl.load_workbook(out)["日志台账"]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    r1 = rows[0]
    if r1[1] != "9#楼基础" or r1[2] != "CFG桩施工" or str(r1[3]) != "基础":
        return False, f"字段抽取错：{r1[:4]}"
    if str(r1[7]) != "3" or "晴" not in str(r1[4]):
        return False, f"人数/天气抽取错：{r1[4]} {r1[7]}"
    return True, "2 条记录字段齐全"


def t_adjust_cec():
    """某项目实际写法：标签与值同行、值尾粘"当日工程"、分号分工序、分班组人数。"""
    d = tmpdir()
    p = os.path.join(d, "cec.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("工程施工日志\n施工日志标准表式-\n2026年11月1日 星期日\n"
                "天气 多云~晴 气温7-11℃ 风力西北风2级 风向/西北\n"
                "当日工程\n"
                "施工部位5#楼（主楼、主楼负一层）当日工程\n"
                "施工内容养护、拆模、砌筑当日工程\n"
                "形象进度基础及主体施工施工情况记录（部位项目、机械作业、班组作业、施工存在问题等）：\n"
                "1.施工情况：主楼9层顶板、主楼10层顶板养护2人；主楼8层拆模6人；"
                "主楼11层顶板浇筑21人。\n"
                "2.劳务班组情况：混凝土工21人，钢筋工24人，木工16人，管理人员10人\n"
                "3.施工机械：塔吊3台，混凝土泵车1台\n"
                "4.施工检查发现问题：无。\n"
                "技术质量安全工作记录：\n1、清理现场卫生。\n"
                "今日材料、构配件进场、检（试）验情况记录：\n无\n")
    out = os.path.join(d, "cec.xlsx")
    rc, o = _run(["adjust.py", "--log", p, "-o", out, "--audit"])
    if rc != 0:
        return False, o.strip()[:150]
    if "日志 1 条" not in o:
        return False, o.strip()[:150]
    if not _has("openpyxl"):
        return True, "已解析（无 openpyxl 不核字段）"
    import openpyxl
    ws = openpyxl.load_workbook(out)["日志台账"]
    hdr = [c.value for c in ws[1]]
    r = list(ws.iter_rows(min_row=2, max_row=2, values_only=True))[0]
    g = dict(zip(hdr, r))
    if g["施工部位"] != "5#楼（主楼、主楼负一层）":
        return False, "部位粘连未切净：%r" % g["施工部位"]
    if g["形象进度"] != "基础及主体施工":
        return False, "形象进度尾巴未切：%r" % g["形象进度"]
    if str(g["工人"]) != "61" or str(g["管理"]) != "10":
        return False, "班组人数合计错：工人=%r 管理=%r" % (g["工人"], g["管理"])
    if "混凝土泵车" not in str(g["机械"]):
        return False, "机械只取到一半：%r" % g["机械"]
    if g["检查问题"] not in (None, ""):
        return False, "「无」未清空：%r" % g["检查问题"]
    crews = str(g["当日工序（部位｜工序｜人数）"])
    if "主楼11层" not in crews or "21人" not in crews:
        return False, "工序未拆开：%r" % crews[:60]
    return True, "部位/进度/班组/机械/工序 6 项正确"


def t_system_and_alc():
    """结构体系决定标准层节拍；ALC 墙体须在二次结构与机电之间留 7 天。"""
    import plan_engine as pe
    tpl = pe.load_template(pe.DEFAULT_TPL)

    def e04_dur(sysname):
        c = base_cfg(n_build=1)
        c["structure_system"] = sysname
        ts = pe.build_tasks(c, tpl)
        hit = [t["dur"] for t in ts if t["id"] == "E04@F1"]
        return float(hit[0]) if hit else 0.0

    al, wood, pf = e04_dur("cast_al"), e04_dur("cast_wood"), e04_dur("precast_frame")
    if not (al < wood < pf):
        return False, "节拍未按体系区分：铝模 %g／木模 %g／装配式 %g" % (al, wood, pf)
    if abs(pf - 13.0) > 1e-6:
        return False, "装配式框架应 13 天/层，实为 %g" % pf

    def e08_es(wall):
        c = base_cfg(n_build=1)
        c["wall_system"] = wall
        ts = pe.build_tasks(c, tpl)
        pe.cpm(ts, None)
        hit = [t["es"] for t in ts if t["id"] == "E08@F1"]
        return float(hit[0]) if hit else 0.0

    gap = e08_es("alc") - e08_es("masonry")
    if abs(gap - 7.0) > 0.01:
        return False, "ALC 开槽间隔应 7 天，实为 %g 天" % gap
    return True, "铝模%g／木模%g／装配式%g 天每层；ALC 间隔 %g 天" % (al, wood, pf, gap)


def t_log_excel():
    """表格型日志：xlsx 一行一天，表头是日期/施工部位/施工内容/出勤人数。"""
    if not _has("openpyxl"):
        return True, "无 openpyxl 跳过"
    import datetime as _dt
    import openpyxl
    d = tmpdir()
    p = os.path.join(d, "log.xlsx")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["日期", "施工部位", "施工内容", "形象进度", "出勤人数"])
    ws.append([_dt.date(2026, 5, 6), "9#楼主楼5层", "墙柱钢筋绑扎", "正常", "钢筋工18人、木工6人"])
    ws.append([_dt.date(2026, 5, 7), "9#楼主楼5层", "顶板浇筑", "因雨停工半天", "混凝土工14人"])
    wb.save(p)
    out = os.path.join(d, "o.xlsx")
    rc, o = _run(["adjust.py", "--log", p, "-o", out, "--audit"])
    if rc != 0:
        return False, o.strip()[:150]
    if "日志 2 条" not in o:
        return False, "行数不对：%s" % o.strip()[:120]
    ws = openpyxl.load_workbook(out)["日志台账"]
    hdr = [c.value for c in ws[1]]
    r = dict(zip(hdr, list(ws.iter_rows(min_row=2, max_row=2, values_only=True))[0]))
    if r.get("施工部位") != "9#楼主楼5层":
        return False, "部位没取到：%r" % r.get("施工部位")
    if r.get("工人") != 24:                 # 18+6，不是取最后一个数
        return False, "人数应 24，实为 %r" % r.get("工人")
    r2 = dict(zip(hdr, list(ws.iter_rows(min_row=3, max_row=3, values_only=True))[0]))
    if not r2.get("受阻"):
        return False, "「因雨停工」没识别为受阻"
    return True, "2 条；人数求和 24；停工识别正常"


def t_ocr_gantt():
    """横道图图片还原：能扫出表格网格并还原任务起止。

    样本图不在技能目录；找不到就跳过（不算失败），
    避免换机器跑回归时因为没挂盘而误报。
    """
    img = os.path.join("计划样本", "图片11.jpg")
    if not os.path.exists(img):
        return True, "样本图不在本机，跳过"
    if not _has("PIL") or not _has("numpy"):
        return True, "无 Pillow/numpy，跳过"
    rc, o = _run(["ocr_gantt.py", img, "--year", "2017", "--month", "11", "--dry-run"])
    if rc != 0:
        return False, o.strip()[:180]
    if "任务 8 条" not in o:
        return False, "任务数不对（应 8 条）：%s" % o.strip()[:150]
    for want in ("地下二层墙柱钢筋绑扎", "地下一层混凝土浇筑"):
        if want not in o:
            return False, "任务名缺失：%s" % want
    if "2017-11-01  2017-11-02" not in o:
        return False, "首条日期不对：%s" % o.strip()[:150]
    return True, "8 条任务、起止日期与原图一致"


def t_quota_rates():
    """定额工效：两口径方向与量级要对得上，缺量不凑数。

    现场校核用的锚点：标准层 3000㎡ 模板、25 个木工，实际 5-7 天；
    产量口径必须落在这个量级，定额口径必须比产量口径慢（含制作摊销）。
    """
    import json
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "..", "assets", "quota-rates.json")
    if not os.path.exists(p):
        return False, "缺 assets/quota-rates.json"
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    for k in ("工效_定额工日", "工期_定额", "规范强制间歇", "同类实测锚点"):
        if k not in d:
            return False, "缺分类：%s" % k
    import plan_engine as P
    field = P.quota_days(3000, "模板制安拆", crew=25)
    quota = P.quota_days(3000, "模板制安拆", crew=25, pick="lo", basis="quota")
    if not field or not (4.0 <= field <= 12.0):
        return False, "产量口径算出 %.1f 天，不在 4-12 天" % (field or -1)
    if not quota or quota >= field:
        return False, "定额口径应慢于产量口径：%.1f vs %.1f" % (quota or -1, field)
    if P.quota_days(0, "模板制安拆", 25) is not None:
        return False, "工程量为 0 时应返回 None，不能凑数"
    if P.quota_days(3000, "不存在的子目", 25) is not None:
        return False, "未知子目应返回 None"
    if not P.load_quota().get("规范强制间歇", {}).get("ALC条板"):
        return False, "规范强制间歇缺 ALC 条目"
    return True, "产量 %.1f 天 / 定额 %.1f 天，缺量返回 None" % (field, quota)


def t_spt_probe():
    """品茗 spt 探针：合成一个最小合法文件，验证项目名/起止/任务序列/未解字段。

    真实样本在挂载盘，换机器可能没有；用合成文件保证格式解析逻辑本身可回归。
    """
    import struct
    import spt_probe as S
    name = "测试项目A".encode("gbk")
    seg0 = bytes([len(name)]) + name + "\n2026-03-01\n2026-09-30".encode("gbk")
    head_len = 0x18
    buf = bytearray(b"\x0fspt" + b"00.0000.0007")
    buf += struct.pack("<I", head_len) + struct.pack("<I", 0)
    assert len(buf) == head_len, len(buf)
    buf += seg0 + b"\x00" * 8
    # 图签标签（直接字节检索认） + 两条任务 + 一个分部列重复
    for s in ("关键工作", "虚工作"):
        b = s.encode("gbk")
        buf += bytes([len(b)]) + b
    for s in ("土方", "土方开挖", "土方", "垫层"):
        b = s.encode("gbk")
        buf += bytes([len(b)]) + b + b"\x04\x00\x00\x00"
    d = tmpdir()
    fp = os.path.join(d, "mini.spt")
    with open(fp, "wb") as f:
        f.write(buf)
    r = S.parse_spt(fp)
    if not r["ok"]:
        return False, "解析失败：%s" % r.get("error")
    if r["meta"]["name"] != "测试项目A":
        return False, "项目名错：%s" % r["meta"]["name"]
    if (r["meta"]["start"], r["meta"]["finish"]) != ("2026-03-01", "2026-09-30"):
        return False, "起止日期错：%s" % r["meta"]
    if not r["is_network_layout"]:
        return False, "应识别为网络图版式"
    seq = r["task_sequence"]
    if seq != ["土方开挖", "垫层"]:
        return False, "任务序列错：%s" % seq
    if not r.get("undecoded"):
        return False, "必须显式列出未解字段"
    if S.parse_spt(__file__)["ok"]:
        return False, "非 spt 文件不应判定为可解析"
    return True, "项目名/起止/两列任务还原，未解字段已列出"


def t_fill_gantt():
    """填色式横道图：表头是日期区间、横道是单元格底色，要按列区间还原起止。"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill
    except ImportError:
        return True, "无 openpyxl，跳过"
    d = tmpdir()
    p = os.path.join(d, "fill.xlsx")
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "某工程 施工进度横道图"
    for i, h in enumerate(["分区", "项目", "8.21-8.25", "8.26-8.30", "8.31-9.04", "9.05-9.09"], 1):
        ws.cell(2, i, h)
    rows = [("甲区", "修整方沟", [1, 1, 0, 0]),
            ("", "场地铣刨", [0, 1, 0, 0]),
            ("乙区", "路缘石拆除更换", [0, 0, 1, 1])]
    fill = PatternFill("solid", fgColor="FF4472C4")
    for r, (a, b, marks) in enumerate(rows, 3):
        ws.cell(r, 1, a)
        ws.cell(r, 2, b)
        for k, m in enumerate(marks):
            if m:
                ws.cell(r, 3 + k).fill = fill
    wb.save(p)
    rc, o = _run(["fill_gantt.py", p, "--year", "2022", "-o", os.path.join(d, "fill.json")])
    if rc != 0:
        return False, o.strip()[:200]
    if "3 条任务" not in o:
        return False, "任务数不对（应 3 条）：%s" % o.strip()[:150]
    import json
    with open(os.path.join(d, "fill.json"), encoding="utf-8") as f:
        plan = json.load(f)
    t = plan["tasks"]
    if (t[0]["start"], t[0]["end"]) != ("2022-08-21", "2022-08-30"):
        return False, "首条起止错：%s~%s" % (t[0]["start"], t[0]["end"])
    if t[1]["dur"] != 5:
        return False, "第二条工期应为 5 天，实为 %s" % t[1]["dur"]
    if t[2]["wbs"] != "乙区":
        return False, "分部列没向下延续：%s" % t[2].get("wbs")
    return True, "3 条任务起止正确，合并分部向下延续"


def t_column_chart():
    """双列式柱状图：生成 → 回读，工序/楼层/完成节点要对得上。"""
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return True, "无 openpyxl，跳过"
    d = tmpdir()
    tpl = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "assets", "schedule-config-template.json")
    if not os.path.exists(tpl):
        return True, "缺柱状图配置模板，跳过"
    out = os.path.join(d, "jsl.xlsx")
    rc, o = _run(["build_schedule.py", tpl, "-o", out, "--style", "jsl"])
    if rc != 0:
        return False, o.strip()[:200]
    rc, o = _run(["column_chart.py", out, "--json", os.path.join(d, "col.json")])
    if rc != 0:
        return False, o.strip()[:200]
    import json
    with open(os.path.join(d, "col.json"), encoding="utf-8") as f:
        res = json.load(f)
    if len(res["procs"]) != 11:
        return False, "工序数应为 11，实为 %d" % len(res["procs"])
    if len(res["floors"]) != 26:
        return False, "楼层数应为 26，实为 %d" % len(res["floors"])
    if len(res["rows"]) != 286:
        return False, "完成节点应为 286，实为 %d" % len(res["rows"])
    first = next(x for x in res["rows"] if x["floor"] == 26)
    if not first["plan"].startswith("20"):
        return False, "计划完成日没读到：%s" % first["plan"]
    return True, "11 工序 × 26 层 = 286 节点，日期可回读"


def t_gantt_excel():
    """Excel 原生横道图：三条路都要能出，且图表接线正确（不靠肉眼）。

    重点校三件事：
      1) 前置空白段真的是"无填充"（否则图上看不到任务，只剩一片色块）；
      2) 图表数据块是逆序的（否则任务名上下颠倒）；
      3) 堆叠后的条子起点 = 任务开始日、条长 = 工期（算一遍，不猜）。
    """
    try:
        import openpyxl
    except ImportError:
        return True, "无 openpyxl，跳过"
    import datetime as dt
    from openpyxl import load_workbook
    d = tmpdir()
    out = os.path.join(d, "gantt_all.xlsx")
    rc, o = _run(["gantt_excel.py", "--demo", "-o", out])
    if rc != 0:
        return False, o.strip()[:200]
    wb = load_workbook(out)
    need = {"任务表", "甘特图", "字符条"}
    if not need.issubset(set(wb.sheetnames)):
        return False, "页不全：%s" % wb.sheetnames
    if not any(n.startswith("条件格式") for n in wb.sheetnames):
        return False, "没有条件格式页：%s" % wb.sheetnames

    ws = wb["甘特图"]
    if len(ws._charts) != 1:
        return False, "甘特图页图表数应为 1，实为 %d" % len(ws._charts)
    ch = ws._charts[0]
    if ch.type != "bar" or ch.grouping != "stacked" or abs((ch.overlap or 0) - 100) > 1:
        return False, "图表类型不对：%s/%s/overlap=%s" % (ch.type, ch.grouping, ch.overlap)
    if len(ch.series) != 3:
        return False, "系列数应为 3（空白/已完成/剩余），实为 %d" % len(ch.series)
    if not (ch.series[0].graphicalProperties and ch.series[0].graphicalProperties.noFill):
        return False, "前置空白段没设无填充，图上看不出横道"

    EPOCH = dt.date(1899, 12, 30)
    calc = wb["计算区"]
    # 图表数据块：J=任务名 N=前置空白 O=已完成 P=剩余（逆序）
    n = wb["任务表"].max_row - 3
    offs = [calc.cell(r, 14).value for r in range(2, 2 + n)]
    # 条子总长 = 已完成(O) + 剩余(P) 两段堆叠
    durs = [(calc.cell(r, 15).value or 0) + (calc.cell(r, 16).value or 0)
            for r in range(2, 2 + n)]
    if offs[0] is None or durs[0] is None:
        return False, "计算区逆序块没写数据"
    if offs[0] < offs[-1]:
        return False, "计算区 J~Q 块没逆序，任务名会上下颠倒"

    ax_min = ch.y_axis.scaling.min
    fmt = ch.y_axis.number_format.formatCode if ch.y_axis.number_format else ""
    if ax_min is None or "月" not in fmt:
        return False, "日期轴没锁最小值或没设日期格式：%s / %s" % (ax_min, fmt)

    # 逐条算：条子起点 = 轴最小值 + 前置空白，应等于任务开始日
    task_ws = wb["任务表"]
    bad = []
    for i in range(n):
        row = 4 + (n - 1 - i)          # 逆序块第 i 行 对应 任务表第 n-i 条
        start = task_ws.cell(row, 3).value
        end = task_ws.cell(row, 4).value
        bar_start = EPOCH + dt.timedelta(days=int(ax_min) + int(offs[i]))
        if isinstance(start, str):
            start = dt.datetime.strptime(start, "%Y-%m-%d").date()
        elif isinstance(start, dt.datetime):
            start = start.date()
        if isinstance(end, dt.datetime):
            end = end.date()
        elif isinstance(end, str):
            end = dt.datetime.strptime(end, "%Y-%m-%d").date()
        bar_len = int(durs[i])
        if bar_start != start:
            bad.append("%s 起点 %s≠%s" % (task_ws.cell(row, 2).value, bar_start, start))
        if bar_len != (end - start).days + 1:
            bad.append("%s 条长 %d≠%d" % (task_ws.cell(row, 2).value, bar_len,
                                          (end - start).days + 1))
        if len(bad) >= 3:
            break
    if bad:
        return False, "条子位置算错：" + "；".join(bad)

    cf_name = next((n for n in wb.sheetnames if n.startswith("条件格式")), None)
    if not cf_name:
        return False, "没有条件格式页"
    cf = wb[cf_name]
    fs = []
    for rng in cf.conditional_formatting:
        for r in rng.rules:
            fs.append((r.formula or [""])[0])
    joined = " ".join(fs)
    if not any("AND(" in f and "$C4" in f for f in fs):
        return False, "条件格式缺 AND 双条件染色：%s" % fs[:3]
    if not any("TODAY()" in f for f in fs):
        return False, "条件格式缺今日线"
    if not any("WEEKDAY(" in f for f in fs):
        return False, "条件格式缺周末底色"
    if "AND(" in joined and "$G$3" in joined:
        return False, "条件格式公式把日期行写成绝对引用，染色会只认第一列"

    bar = wb["字符条"]
    f6 = bar.cell(4, 6).value
    if not (isinstance(f6, str) and f6.startswith("=REPT(") and "$I$1" in f6):
        return False, "字符条公式不对：%s" % f6
    return True, "三页齐全；条子起点/条长逐条核对无误；条件格式 4 条规则齐"



def t_front_lag():
    """前锋线口径：已完成工作的滞后 = 实际完成日 − 计划完成日，
    不能用"检查日 − 计划完成日"（那样早完工的会被算成滞后几十天）。"""
    import datetime as dt

    import progress_front as PF

    start = dt.date(2026, 3, 1)
    tasks = [dict(id="A", name="A", row=0, es=0.0, ef=10.0, dur=10.0, tf=0.0, critical=True,
                  _front=dict(pct=1.0, actual_end=dt.date(2026, 3, 14)))]
    pts, rows = PF.front_points(tasks, 40.0, start)
    r = rows[0]
    if r["state"] != "已完成" or r["lag"] is None or abs(r["lag"] - 3) > 0.01:
        return False, "已完成但滞后算成 %s（应为 3 天：计划 03-11，实际 03-14）" % r["lag"]

    # 已完成但没报完成日 → 不判滞后，不能当成 0 也不能当成检查日差
    t2 = [dict(id="B", name="B", row=0, es=0.0, ef=10.0, dur=10.0, tf=0.0, critical=False,
               _front=dict(pct=1.0))]
    _, r2 = PF.front_points(t2, 40.0, start)
    if r2[0]["lag"] is not None:
        return False, "没报完成日却给出了滞后 %s" % r2[0]["lag"]

    # 进行中：lag = 检查日 − (开始 + 完成率×工期)
    t3 = [dict(id="C", name="C", row=0, es=0.0, ef=10.0, dur=10.0, tf=2.0, critical=False,
               _front=dict(pct=0.5))]
    _, r3 = PF.front_points(t3, 20.0, start)
    if abs(r3[0]["lag"] - 15) > 0.01:
        return False, "进行中滞后算成 %s（应为 15：检查日第 20 天，前锋点第 5 天）" % r3[0]["lag"]
    return True, "已完成按实际完成日比、缺完成日不判、进行中按完成率定位"


def t_resource_balance():
    """资源削峰：B 有 10 天总时差、与关键工作 A 重叠，后移 10 天才不重叠，峰值应 20→10。"""
    import resource_plan as RP

    A = dict(id="A", name="A", es=0.0, ef=10.0, dur=10.0, crew=10, critical=True, tf=0.0)
    B = dict(id="B", name="B", es=0.0, ef=5.0, dur=5.0, crew=10, critical=False, tf=10.0)
    tasks = [A, B]
    daily_all = [10.0] * 10 + [0.0] * 5
    for d in range(0, 5):
        daily_all[d] += 10.0
    daily_key = [10.0] * 10 + [0.0] * 5
    rows = [dict(t=A, crew=10, trade="", s=0, e=10, mandays=100),
            dict(t=B, crew=10, trade="", s=0, e=5, mandays=50)]
    sugg, peak, pd = RP.balance(tasks, rows, daily_all, daily_key, 15)
    if abs(peak - 20) > 0.01:
        return False, "峰值应 20，算成 %s" % peak
    if not sugg:
        return False, "B 有 10 天时差却没给建议"
    if sugg[0]["k"] != 10 or abs(sugg[0]["new_peak"] - 10) > 0.01:
        return False, "应建议后移 10 天、峰值降到 10，实际得 k=%s、峰值 %s" % (
            sugg[0]["k"], sugg[0]["new_peak"])
    return True, "峰值 20→10（B 后移 10 天，未超总时差）"


def t_aon_layout():
    """单代号布局：前置必须在左侧、框不重叠、框数=任务数。"""
    import aon_diagram as AN

    tasks = [dict(id="A", name="A", dur=3, preds=[], es=0, ef=3, tf=0, critical=True,
                  building="", wbs="3.1"),
             dict(id="B", name="B", dur=4, preds=[["A", "FS", 0]], es=3, ef=7, tf=0,
                  critical=True, building="", wbs="3.1"),
             dict(id="C", name="C", dur=5, preds=[["A", "FS", 2]], es=5, ef=10, tf=3,
                  critical=False, building="", wbs="3.1"),
             dict(id="D", name="D", dur=2, preds=[["B", "FS", 0], ["C", "FS", 0]], es=10,
                  ef=12, tf=0, critical=True, building="", wbs="3.1")]
    pos, ncol, maxrow, W, H = AN.layout(tasks, {})
    if len(pos) != 4:
        return False, "坐标数 %d ≠ 任务数 4" % len(pos)
    for t in tasks:
        for p in t["preds"]:
            if pos[p[0]][0] >= pos[t["id"]][0]:
                return False, "%s 没有排到 %s 右侧" % (t["id"], p[0])
    seen = {(round(x, 1), round(y, 1)) for x, y in pos.values()}
    if len(seen) != 4:
        return False, "有框重叠"
    if ncol != 3:
        return False, "逻辑层级应 3 列（A / B,C / D），算成 %d" % ncol
    return True, "4 框 3 列，前置全在左侧、无重叠"


def t_aon_layout_roundtrip():
    """layout.json 导出后可读回：改了坐标图就跟着变，逻辑关系不变。"""
    d = tmpdir()
    tpl = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "assets", "project-config-template.json")
    if not os.path.exists(tpl):
        return True, "缺配置模板，跳过"
    lay = os.path.join(d, "lay.json")
    rc, o = _run(["aon_diagram.py", tpl, "--fold", "-o", os.path.join(d, "a.svg"),
                  "--layout", lay])
    if rc != 0:
        return False, o.strip()[:200]
    doc = json.load(open(lay, encoding="utf-8"))
    if not doc.get("pos"):
        return False, "layout.json 没有坐标"
    tid = sorted(doc["pos"])[0]
    doc["pos"][tid] = [doc["pos"][tid][0] + 200, doc["pos"][tid][1] + 40]
    json.dump(doc, open(lay, "w", encoding="utf-8"), ensure_ascii=False)
    out2 = os.path.join(d, "a2.svg")
    rc, o = _run(["aon_diagram.py", tpl, "--fold", "-o", out2, "--layout-in", lay])
    if rc != 0:
        return False, o.strip()[:200]
    svg = open(out2, encoding="utf-8").read()
    want = 'translate(%.1f,%.1f)' % (doc["pos"][tid][0], doc["pos"][tid][1])
    if want not in svg:
        return False, "读回后没看到 %s" % want
    return True, "坐标改 %s 后图面跟随，逻辑关系未变" % tid


def t_plan_json_bridge():
    """配置算完能直接吐出 plan.json，且下游认它是计划而不是配置。

    这条链以前是断的：引擎只出 .xlsx，横道图/前锋线/资源图要 plan.json，
    用户只能把自家 Excel 用 import_plan 读回来（356 项丢成 8 项）。
    现在校三件事：
      1) -o *.json 出来的是合法 JSON，任务数与 prepare 一致，紧前关系在；
      2) 把这份 plan.json 当位置参数喂 plan_io，走计划分支而不是配置分支；
      3) gantt_excel 直接吃得下。
    """
    d = tmpdir()
    cfg = base_cfg(2, 26)
    cp = os.path.join(d, "cfg.json")
    json.dump(cfg, open(cp, "w", encoding="utf-8"), ensure_ascii=False)
    pj = os.path.join(d, "plan.json")
    rc, o = _run(["plan_engine.py", cp, "-o", pj])
    if rc != 0:
        return False, o.strip()[:200]
    doc = json.load(open(pj, encoding="utf-8"))
    tasks = doc.get("tasks") or []
    if len(tasks) < 50:
        return False, "任务只有 %d 条，不像完整计划" % len(tasks)
    n_pred = sum(1 for t in tasks if t.get("pred"))
    if n_pred < len(tasks) * 0.8:
        return False, "带紧前关系的只有 %d/%d" % (n_pred, len(tasks))

    # 位置参数传 plan.json，必须自动识别
    sys.path.insert(0, HERE)
    import plan_io
    try:
        tk, cfg2, start, issues, tc = plan_io.load(pj, None, None)
    except SystemExit as e:
        return False, f"plan.json 被当成配置：{e}"
    if len(tk) != len(tasks):
        return False, "读回 %d 条，写出 %d 条" % (len(tk), len(tasks))

    out = os.path.join(d, "g.xlsx")
    rc, o = _run(["gantt_excel.py", pj, "-o", out])
    if rc != 0:
        return False, "gantt_excel 读不了：%s" % o.strip()[:160]
    return True, f"{len(tasks)} 项 / 紧前 {n_pred} 条，下游三个脚本都能吃"


# ---------------------------------------------------------------- 任意起点 / 任意开工日
def _cfg_file(d, **kw):
    p = os.path.join(d, "c.json")
    json.dump(base_cfg(**kw), open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return p


def t_contract_caliber():
    """合同工期是日历天，不能拿 CPM 的工作日偏移去比。

    原缺陷：2 栋实际用 556 日历天，contract_days=540，因拿 480 个工作日去比
    540 个日历天，照样打印"✓ 满足"。这类错误不会报错，只会让超期项目顺利交付。
    """
    d = tmpdir()
    p = _cfg_file(d, contract_days=540)
    out_path = os.path.join(d, "t.json")
    code, out = _run(["plan_engine.py", p, "-o", out_path])
    blocked = code == 2 and not os.path.exists(out_path)
    said_cal = "日历天" in out and "556" in out
    return blocked and said_cal, f"退出码 {code}，拦下={blocked}，按日历天报出={said_cal}"


def t_mid_start():
    """从中间任意一道工序起排：前序要真剔掉，剩余工作不早于起排日。

    现场常见：接手已开工项目、只排剩余阶段。以前无前驱的任务一律从开工日起算，
    想排"从二次结构开始"只能手工删任务再手改日期。
    """
    d = tmpdir()
    p = _cfg_file(d)
    full = os.path.join(d, "full.json")
    rc0, o0 = _run(["plan_engine.py", p, "-o", full])
    if rc0 != 0:
        return False, "全量跑不通：%s" % o0.strip()[-160:]
    n_full = len(json.load(open(full, encoding="utf-8"))["tasks"])
    part = os.path.join(d, "part.json")
    rc, o = _run(["plan_engine.py", p, "--from", "E05",
                  "--from-date", "2027-03-01", "-o", part])
    if rc != 0:
        return False, "起排跑不通：%s" % o.strip()[-200:]
    ts = json.load(open(part, encoding="utf-8"))["tasks"]
    pre = ("D0", "P0", "S0", "E01", "E02", "E03", "E04")
    gone = not any(str(t["id"]).startswith(pre) for t in ts)
    s0 = min(t["start"] for t in ts)
    inv = sum(1 for t in ts if t["end"] < t["start"])
    ok = len(ts) < n_full and gone and s0 == "2027-03-01" and inv == 0
    return ok, (f"全量 {n_full}→剩余 {len(ts)}｜前序已剔={gone}｜"
                f"起点 {s0}｜日期倒挂 {inv}")


def t_mid_start_exclude():
    """剪枝后失去约束的验收类工作，能用 --exclude 剔掉。"""
    d = tmpdir()
    p = _cfg_file(d)
    a = os.path.join(d, "a.json")
    rc1, o1 = _run(["plan_engine.py", p, "--from", "E05",
                    "--from-date", "2027-03-01", "-o", a])
    if rc1 != 0:
        return False, "前置步骤失败：%s" % o1.strip()[-160:]
    n1 = len(json.load(open(a, encoding="utf-8"))["tasks"])
    b = os.path.join(d, "b.json")
    rc2, o2 = _run(["plan_engine.py", p, "--from", "E05", "--from-date", "2027-03-01",
                    "--exclude", "V01,V02", "-o", b])
    if rc2 != 0:
        return False, "排除跑不通：%s" % o2.strip()[-200:]
    ts = json.load(open(b, encoding="utf-8"))["tasks"]
    no_v = not any(t["id"].startswith(("V01", "V02")) for t in ts)
    told = "已排除" in o2
    return len(ts) < n1 and no_v and told, f"{n1}→{len(ts)} 项｜V01/V02 已除={no_v}｜有提示={told}"


def t_pin_task_date():
    """指定某道工序的进场日（已开工、业主定死），正推不能把它拉早。"""
    d = tmpdir()
    cfg = base_cfg(contract_days=900)
    cfg["pins"] = {"E11": "2028-01-05"}
    p = os.path.join(d, "c.json")
    json.dump(cfg, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    out_path = os.path.join(d, "t.json")
    rc, o = _run(["plan_engine.py", p, "-o", out_path])
    if rc != 0:
        return False, "跑不通：%s" % o.strip()[-200:]
    ts = json.load(open(out_path, encoding="utf-8"))["tasks"]
    hit = [t for t in ts if t["id"] == "E11"]
    if not hit:
        return False, "找不到 E11"
    return hit[0]["start"] == "2028-01-05", f"E11 起点 {hit[0]['start']}（锚定 2028-01-05）"


def t_any_start_date():
    """开工日可以是任意日期：历史项目（2023）与未来项目（2028）都要能排。"""
    d = tmpdir()
    res = {}
    for key, sd in (("hist", "2023-05-10"), ("fut", "2028-03-01")):
        cfg = base_cfg(contract_days=900)
        cfg["start_date"] = sd
        p = os.path.join(d, key + ".json")
        json.dump(cfg, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        out_path = os.path.join(d, key + "_plan.json")
        rc, o = _run(["plan_engine.py", p, "-o", out_path])
        if rc != 0:
            return False, f"{sd} 跑不通：{o.strip()[-160:]}"
        ts = json.load(open(out_path, encoding="utf-8"))["tasks"]
        res[key] = max(t["end"] for t in ts)
        if min(t["start"] for t in ts) != sd:
            return False, f"{sd} 起点被改成了 {min(t['start'] for t in ts)}"
    return res["hist"] < res["fut"], f"2023 竣工 {res['hist']}｜2028 竣工 {res['fut']}"


def t_calendar_history():
    """历史年份的春节要能扣掉，否则承接已开工项目时工期偏短。"""
    sys.path.insert(0, HERE)
    import plan_engine as pe
    h, w, miss = pe.load_cn_calendar(pe.parse_date("2023-01-01"),
                                     pe.parse_date("2024-12-31"))
    ok = not miss and any(pe.parse_date(a) == pe.parse_date("2023-01-21")
                          for a, _ in h)
    return ok, f"缺年份={miss or '无'}｜2023 春节已扣={'是' if ok else '否'}"


def t_custom_template():
    """自带骨架（市政道路）要能直接出计划：不套住宅节点、不误报业态。

    13 类业态模块是参考样本，不是强制模板。自编骨架如果还被住宅三级节点
    清单扫一遍，会刷 44 条"模板里没有工作 E03"，用户以为计划错在骨架上。
    """
    d = tmpdir()
    tpl = {
        "template": "road", "desc": "市政道路", "chapters": {"1": "准备"},
        "tasks": [
            {"id": "A01", "wbs": "1.1", "name": "交通导改", "cat": "准备", "level": 1,
             "dur": 7, "preds": []},
            {"id": "B01", "wbs": "2.1", "name": "土方开挖", "cat": "实体", "level": 1,
             "dur": 20, "preds": [["A01", "FS", 0]]},
            {"id": "B02", "wbs": "2.2", "name": "路基填筑", "cat": "实体", "level": 1,
             "dur": 30, "preds": [["B01", "FS", 2]]},
        ],
    }
    tp = os.path.join(d, "road-tpl.json")
    json.dump(tpl, open(tp, "w", encoding="utf-8"), ensure_ascii=False)
    cfg = {"project": "某道路", "type": "市政道路", "start_date": "2027-03-01",
           "contract_days": 120, "buildings": [{"name": "全线", "floors": 1}],
           "template": "road-tpl.json"}          # 配置自带骨架（相对配置目录）
    cp = os.path.join(d, "c.json")
    json.dump(cfg, open(cp, "w", encoding="utf-8"), ensure_ascii=False)
    rc, out = _run(["plan_engine.py", cp, "-o", os.path.join(d, "p.json")])
    ok = (rc == 0 and "模板里没有工作" not in out
          and "仍是住宅骨架" not in out and "11 项" not in out)
    # 自编骨架不该出现"主体结构按现浇-铝模"这类标准层说明
    ok = ok and "主体结构按" not in out
    return ok, "rc=%s｜%s" % (rc, [l for l in out.splitlines() if "开工" in l or "三级节点" in l][:2])


def t_no_buildings():
    """线性工程可省楼栋；住宅骨架缺楼栋必须拦（否则少排几栋楼）。"""
    d = tmpdir()
    tpl = {"template": "linear", "tasks": [
        {"id": "A", "name": "沟槽开挖", "cat": "实体", "dur": 10, "preds": []},
        {"id": "B", "name": "管道安装", "cat": "实体", "dur": 8, "preds": [["A", "FS", 0]]},
    ]}
    tp = os.path.join(d, "l.json")
    json.dump(tpl, open(tp, "w", encoding="utf-8"), ensure_ascii=False)
    cfg = {"project": "管网", "start_date": "2027-01-04", "contract_days": 60}
    cp = os.path.join(d, "c.json")
    json.dump(cfg, open(cp, "w", encoding="utf-8"), ensure_ascii=False)
    rc1, out1 = _run(["plan_engine.py", cp, "--template", tp, "-o", os.path.join(d, "o.json")])

    # 住宅骨架（有 expand=floor）缺楼栋 → 必须停
    cfg2 = {"project": "住宅", "start_date": "2026-12-01", "contract_days": 570}
    cp2 = os.path.join(d, "c2.json")
    json.dump(cfg2, open(cp2, "w", encoding="utf-8"), ensure_ascii=False)
    rc2, out2 = _run(["plan_engine.py", cp2, "-o", os.path.join(d, "o2.xlsx")])
    ok = rc1 == 0 and "全场" in out1 and rc2 != 0 and "缺少楼栋清单" in out2
    return ok, "线性 rc=%s / 住宅 rc=%s" % (rc1, rc2)


def _mk_xlsx(path, rows):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
    wb.save(path)


def t_unseen_table_names():
    """装修表列名是「部位 / 施工项目」：名称必须取施工项目，不能取部位。

    实测过的坑：部位命中 name 别名，整表 8 条全叫「1F大堂」，
    下游横道图变成一根柱子。
    """
    d = tmpdir()
    p = os.path.join(d, "hotel.xlsx")
    _mk_xlsx(p, [
        ["精装修进度计划"], [],
        ["序号", "部位", "施工项目", "开始时间", "工期(天)", "前置工作"],
        [1, "1F大堂", "石材地面铺贴", "2027-03-01", 12, ""],
        [2, "1F大堂", "墙面石材干挂", "2027-03-10", 15, "1"],
        [3, "2F客房", "客房墙地砖", "2027-03-20", 18, ""],
    ])
    out = os.path.join(d, "plan.json")
    rc, log = _run(["import_plan.py", p, "-o", out])
    if rc != 0:
        return False, log[-120:]
    doc = json.load(open(out, encoding="utf-8"))
    names = [t["name"] for t in doc["tasks"]]
    ok = names[:3] == ["石材地面铺贴", "墙面石材干挂", "客房墙地砖"]
    return ok, "｜".join(names)


def t_manual_map():
    """表头完全没见过的表（项次/工作描述/起/止/依赖）用 --map 能转。"""
    d = tmpdir()
    p = os.path.join(d, "roof.xlsx")
    _mk_xlsx(p, [
        ["屋面专项"], ["项次", "工作描述", "起", "止", "依赖"],
        [1, "基层清理", "2027-04-01", "2027-04-03", ""],
        [2, "找坡层", "2027-04-04", "2027-04-08", "1"],
        [3, "防水卷材", "2027-04-09", "2027-04-16", "2"],
    ])
    out = os.path.join(d, "plan.json")
    rc1, log1 = _run(["import_plan.py", p, "-o", out])
    rc2, log2 = _run(["import_plan.py", p, "--map",
                      "name=工作描述,start=起,finish=止,pred=依赖", "-o", out])
    if rc2 != 0:
        return False, log2[-160:]
    doc = json.load(open(out, encoding="utf-8"))
    ok = (rc1 != 0 and "--map" in log1
          and [t["name"] for t in doc["tasks"]] == ["基层清理", "找坡层", "防水卷材"]
          and len(doc["tasks"][2]["pred"] or []) == 1)
    return ok, "未给映射 rc=%s；给映射后 %d 条" % (rc1, len(doc["tasks"]))


def t_adapter_any_to_any():
    """一张表 → 横道图 / 网络图 / 报建设单位表，一个入口全走通。

    这条锁的是"用户给什么表都能转成他要的类型"：
    以前得自己判断先 import_plan 再 gantt_excel，选错入口就报看不懂的错；
    而且 import_plan 的 pred 是字典 {id,type,lag}，直接喂网络图会
    "too many values to unpack"。
    """
    d = tmpdir()
    p = os.path.join(d, "t.xlsx")
    _mk_xlsx(p, [
        ["工序", "开始", "完成", "紧前"],
        ["土方", "2027-03-01", "2027-03-10", ""],
        ["垫层", "2027-03-11", "2027-03-14", "土方"],
        ["基础", "2027-03-15", "2027-03-28", "垫层"],
    ])
    outs = {}
    fails = []
    for tgt, ext in (("gantt", "xlsx"), ("network", "svg"), ("owner", "xlsx")):
        o = os.path.join(d, "o." + tgt + "." + ext)
        rc, log = _run(["plan_adapter.py", p, "--as", tgt, "-o", o])
        outs[tgt] = (rc, os.path.exists(o))
        if rc != 0 or not os.path.exists(o):
            fails.append(tgt)
    # 报建设单位表：五列、无重复任务名
    ok5 = False
    op = os.path.join(d, "o.owner.xlsx")
    if os.path.exists(op):
        import openpyxl
        wb = openpyxl.load_workbook(op)
        ws = wb[wb.sheetnames[0]]
        head = [ws.cell(2, c).value for c in range(1, 6)]
        names = [ws.cell(r, 1).value for r in range(3, 6)]
        ok5 = head == ["任务名称", "工期(天)", "开始", "完成", "备注"] and \
            names == ["土方", "垫层", "基础"]
    return (not fails and ok5), "失败=%s｜五列=%s" % (fails or "无", ok5)


def t_custom_nodes():
    """自带节点清单：裸数组能读、缺锚点只汇总一行、不影响计划本身。"""
    d = tmpdir()
    tpl = {"template": "t", "tasks": [
        {"id": "A", "name": "土方", "cat": "实体", "dur": 10, "preds": []},
        {"id": "B", "name": "基础", "cat": "实体", "dur": 12, "preds": [["A", "FS", 0]]},
    ]}
    tp = os.path.join(d, "tpl.json")
    json.dump(tpl, open(tp, "w", encoding="utf-8"), ensure_ascii=False)
    nodes = [{"nid": "N1", "name": "基础开始", "task": "B", "level": 1},
             {"nid": "N9", "name": "不存在", "task": "X99", "level": 2}]
    np = os.path.join(d, "nodes.json")
    json.dump(nodes, open(np, "w", encoding="utf-8"), ensure_ascii=False)
    cfg = {"project": "测", "start_date": "2027-01-04", "contract_days": 60}
    cp = os.path.join(d, "c.json")
    json.dump(cfg, open(cp, "w", encoding="utf-8"), ensure_ascii=False)
    rc, out = _run(["plan_engine.py", cp, "--template", tp, "--nodes", np,
                    "-o", os.path.join(d, "o.json")])
    ok = (rc == 0 and "三级节点：节点 1 个" in out
          and "1 个锚点在本骨架中不存在" in out
          and out.count("模板里没有工作") == 0)
    return ok, "rc=%s" % rc


def t_py39_compile():
    """全仓脚本在系统 Python 3.9 下必须能编译：语法不兼容不能留到运行时才炸。"""
    interp = "/usr/bin/python3"
    if not os.path.exists(interp):
        return True, "本机无 /usr/bin/python3，跳过（未核实）"
    v = subprocess.run([interp, "-c", "import sys;print('%d.%d' % sys.version_info[:2])"],
                       capture_output=True, text=True)
    ver = (v.stdout or "").strip()
    if not ver.startswith("3.9"):
        return True, "系统解释器为 %s，不是 3.9，跳过" % (ver or "?")
    code = (
        "import sys, os\n"
        "bad = []\n"
        "for f in sys.argv[1:]:\n"
        "    try:\n"
        "        with open(f, encoding='utf-8') as fh:\n"
        "            compile(fh.read(), f, 'exec')\n"
        "    except Exception as e:\n"
        "        bad.append(os.path.basename(f) + ' -> ' + str(e).split('\\n')[-1][:90])\n"
        "print('\\n'.join(bad))\n"
        "sys.exit(1 if bad else 0)\n"
    )
    files = sorted(os.path.join(HERE, f) for f in os.listdir(HERE) if f.endswith(".py"))
    r = subprocess.run([interp, "-c", code] + files, capture_output=True, text=True)
    if r.returncode != 0:
        return False, (r.stdout or r.stderr or "").strip()[:160]
    return True, "%d 个脚本在 %s 下编译通过" % (len(files), ver)


def main():
    print("工期编排 skill 回归测试")



    print("=" * 56)
    print("配置校验")
    case("缺楼栋清单要报错且不崩栈", t_missing_buildings)
    case("非法日期要报错且不崩栈", t_bad_date)
    case("缺合同工期要报错", t_missing_contract)
    case("楼栋重名要报错", t_dup_building)
    print("可行性阻断")
    case("2 栋正常出计划", t_two_buildings_ok)
    case("3 栋突破工期必须阻断且不出文件", t_three_buildings_blocked)
    case("阻断要给原因和办法", t_blocked_tells_reason)
    print("数据正确性")
    case("有量必有单位", t_units_present)
    case("同配置重跑结果一致", t_idempotent)
    case("不出现楼栋为空的行", t_no_empty_building)
    print("业态资产")
    case("13 类业态齐全", t_module_assets)
    case("完成标准与验证资料齐全", t_module_fields)
    case("按业态导出节点表", t_module_export)
    case("业态写错要给可选清单", t_module_unknown)
    case("业态对照能跑通", t_module_audit)
    print("输出层（台账 / 预览）")
    case("台账 -o 带后缀不重复追加", t_ledger_suffix)
    case("预览照 Excel 显示（日期/竖排/条件格式）", t_preview_formats)
    print("命令行健壮性")
    case("坏输入不出堆栈", t_cli_no_traceback)
    case("全部脚本可运行且不崩栈", t_all_scripts_smoke)
    case("坏输入不吐堆栈", t_bad_input_no_traceback)
    print("既有计划导入（换格式）")
    case("Excel 计划能读成任务表", t_import_table)
    case("FS 违例要报错", t_import_check_catches)
    case("施工日志能抽字段", t_adjust_logs)
    case("某项目日志格式能抽全", t_adjust_cec)
    case("结构体系节拍与 ALC 间隔", t_system_and_alc)
    case("表格型日志也能读", t_log_excel)
    case("横道图图片能还原", t_ocr_gantt)
    print("工效取数与外部文件")
    case("定额两口径可算且不凑数", t_quota_rates)
    case("品茗 spt 能解析且不猜字段", t_spt_probe)
    print("横道图与柱状图")
    case("配置能直接产出 plan.json 且下游认它", t_plan_json_bridge)
    case("填色横道图能还原起止", t_fill_gantt)
    case("双列式柱状图能生成并回读", t_column_chart)
    case("Excel 原生横道图三做法接线正确", t_gantt_excel)
    print("前锋线 / 资源 / 单代号")
    case("前锋线滞后口径正确", t_front_lag)
    case("资源削峰建议算得对", t_resource_balance)
    case("单代号布局前置在左且不重叠", t_aon_layout)
    case("单代号坐标可导出可读回", t_aon_layout_roundtrip)
    case("拖拽页 JS 真跑（不是只过语法）", t_drag_html_logic)
    print("任意起点 / 任意开工日")
    case("合同工期按日历天判，不拿工作日糊弄", t_contract_caliber)
    case("能从中间任意工序起排", t_mid_start)
    case("失去约束的验收类可排除", t_mid_start_exclude)
    case("指定工序进场日不被正推拉早", t_pin_task_date)
    case("历史与未来开工日都能排", t_any_start_date)
    case("历史年份春节已录", t_calendar_history)
    print("自带骨架 / 任意输入")
    case("自编骨架能出计划且不套住宅节点", t_custom_template)
    case("无楼栋清单时按全场、住宅骨架仍拦", t_no_buildings)
    case("没见过的表能认出工作名列", t_unseen_table_names)
    case("陌生表头可用 --map 钉列", t_manual_map)
    case("任意输入可直接出任意图（适配器）", t_adapter_any_to_any)
    case("自带节点清单（裸数组）能读且锚点缺失只汇总", t_custom_nodes)

    case("全仓脚本在系统 Python 3.9 下可编译", t_py39_compile)

    print("=" * 56)
    print(f"通过 {PASS} ｜ 失败 {FAIL}")
    if FAILED:
        print("\n未通过：")
        for n, d in FAILED:
            print(f"  ✗ {n}：{d}")
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
