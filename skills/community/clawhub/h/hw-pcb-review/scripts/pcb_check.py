#!/usr/bin/env python3
"""PCB 布局自查打勾工具：逐项过清单，输出整改清单与通过率。

用法：
  python pcb_check.py run --board "我的板v2"   # 交互逐项检查（y/n/na），进度实时显示
  python pcb_check.py run --board "我的板v2" --profile rf  # 按板型裁剪：档外类别自动不适用
  python pcb_check.py report --board "我的板v2" # 查看上次检查结果
  python pcb_check.py reset --board "我的板v2"  # 清空检查进度
  python pcb_check.py list                      # 列出全部条目
  python pcb_check.py profiles                  # 列出板型裁剪档

结果存 ./.pcb_check/<board>.json（跟着当前项目走，跨会话续查）。
"""
import argparse
import json
import os
import re
import sys
import io

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKLIST = os.path.join(os.path.dirname(HERE), "references", "pcb-checklist.md")


def store_dir():
    """进度存档目录：--store > 环境变量 PCB_CHECK_STORE > 当前工作目录下 .pcb_check。

    2026-12-01 改：原来硬写 ~/.pcb_check，用户既不知道存哪也没法迁移；
    现在默认落在跑命令的目录，跟着项目走，也不往用户 home 里乱写。
    """
    return (_STORE_OVERRIDE
            or os.path.join(os.getcwd(), ".pcb_check"))


_STORE_OVERRIDE = None

SEV_ORDER = {"必改": 0, "待确认": 1, "提示": 2}

# 板型裁剪档：决定哪些类别必查，档外类别自动判「不适用」。
# 依据：D（高速/阻抗）与 J（射频）随板型差异最大；纯电源板连 C（晶振）都不适用。
# K（布线质量）/L（制板文件）/M（拼板可装配性）三类与板型无关——DRC 查不出，任何板都要过，
# 因此不进裁剪逻辑，所有档都必查。
# 裁剪是显式写进存档的（备注带 "profile 裁剪"），report 会回显，不是悄悄少问几项。
PROFILES = {
    "all":       ("全部类别（未知板型时用这个）", "ABCDEFGHIJKLM"),
    "mcu-low":   ("2 层 MCU 低速板：无差分、无天线", "ABCEFGHIKLM"),
    "mcu-mixed": ("4 层混合信号：USB/ADC/多电源，无天线", "ABCDEFGHIKLM"),
    "highspeed": ("高速数字：DDR/以太网/高速差分，无天线", "ABCDEFGHIKLM"),
    "rf":        ("带无线：BLE/WiFi/LoRa/2.4G 天线", "ABCDEFGHIJKLM"),
    "power":     ("电源/BMS/大电流多轨：无晶振无差分无天线", "ABEFGHIKLM"),
}


def _apply_profile(items, profile, state):
    """按档裁剪：档外类别若尚未判定，写成 na 并留备注。返回被裁掉的条目列表。

    已判定的项不动——裁一次不会覆盖上一次的手工结论，重查请先 reset。
    """
    cats = PROFILES[profile][1]
    trimmed = []
    for it in items:
        if it["cat"] in cats:
            continue
        if state.get(it["id"], {}).get("result") in ("pass", "fail", "na"):
            continue
        state[it["id"]] = {"result": "na",
                           "note": "profile 裁剪（%s 档不含 %s 类）" % (profile, it["cat"])}
        trimmed.append(it)
    return trimmed



def load_items():
    """从 pcb-checklist.md 解析条目：编号/类别/级别/内容/事故。"""
    with io.open(CHECKLIST, encoding="utf-8") as f:
        t = f.read()
    items = []
    # [A-Z]：类别字母不作硬编码——清单将来加 J/K 类不会静默丢项
    for m in re.finditer(r"^\| ([A-Z]\d+) \| ([^|]+)\|([^|]+)\|([^|]+)\|", t, re.M):
        item_id, sev, content, story = (g.strip() for g in m.groups())
        # 清单里级别写作 **必改**——剥掉 Markdown 星号，否则排序键永远查不中
        sev = sev.replace("*", "").strip()
        cat = item_id[0]
        items.append({"id": item_id, "cat": cat, "sev": sev,
                      "content": content, "story": story})
    return items


_BOARD_SAFE_RE = re.compile(r"^[^\\/:*?\"<>|\x00-\x1f]{1,64}$")


def safe_board_name(board):
    """板名只允许作为单层文件名：禁止路径分隔符、.. 与控制字符，防路径穿越写/删。"""
    b = str(board or "").strip()
    if (not b or b in (".", "..") or ".." in b or "/" in b or "\\" in b
            or not _BOARD_SAFE_RE.match(b)):
        raise ValueError("board 名称非法（不能为空、含路径分隔符/.. 或特殊字符，防路径穿越）: %r" % (board,))
    return b


def load_state(board):
    board = safe_board_name(board)
    d = store_dir()
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, board + ".json")
    if os.path.isfile(p):
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(board, state):
    board = safe_board_name(board)
    d = store_dir()
    os.makedirs(d, exist_ok=True)
    with io.open(os.path.join(d, board + ".json"), "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


def cmd_run(board, answers=None, profile="all"):
    """answers 非 None 时走非交互模式（AI/CI 用）：按序取 y/n/na/s/q，用尽即保存退出。"""
    items = load_items()
    state = load_state(board)
    if profile != "all":
        trimmed = _apply_profile(items, profile, state)
        state["__profile__"] = profile
        save_state(board, state)
        desc = PROFILES[profile][0]
        cats = "/".join(sorted({it["cat"] for it in trimmed})) or "无"
        print(f"裁剪档: {profile}（{desc}）→ 自动不适用 {len(trimmed)} 项（{cats} 类）")
    done = [i for i in items if state.get(i["id"], {}).get("result") in ("pass", "fail", "na")]
    print(f"板子: {board} | 已查 {len(done)}/{len(items)}，继续未完成项\n")
    cursor = 0
    stop = False
    for idx, it in enumerate(items):
        rec = state.get(it["id"], {})
        if rec.get("result") in ("pass", "fail", "na"):
            continue
        print(f"[{idx+1}/{len(items)}] {it['id']}（{it['sev']}）{it['content']}")
        if it["story"]:
            print(f"       典型事故: {it['story']}")
        if answers is not None:
            if cursor >= len(answers):
                print("  [答案已用尽，保存进度退出]")
                break
            a = answers[cursor].strip().lower()
            cursor += 1
            if a not in ("y", "n", "na", "s", "q"):
                print("  [答案 %r 非法，按跳过处理]" % a)
                a = "s"
            print(f"  非交互答案: {a}")
        else:
            try:
                while True:
                    a = input("  过了?(y) 没过(n) 不适用(na) 跳过(s) 退出(q): ").strip().lower()
                    if a in ("y", "n", "na", "s", "q"):
                        break
            except EOFError:
                print("\n  [stdin 已结束，保存进度退出]")
                stop = True
                a = "q"
        if a == "q" or stop:
            break
        if a == "s":
            continue
        rec = {"result": {"y": "pass", "n": "fail", "na": "na"}[a]}
        if a == "n":
            if answers is not None:
                rec["note"] = ""
            else:
                try:
                    rec["note"] = input("  问题备注（回车跳过）: ").strip()
                except EOFError:
                    rec["note"] = ""
        state[it["id"]] = rec
        save_state(board, state)
    _summary(board, items, state)


def cmd_report(board, export=None):
    if not board:
        list_boards()
        return
    items = load_items()
    state = load_state(board)
    if export == "":
        export = board + "_report.md"   # --export 不带文件名时的默认命名
    _summary(board, items, state, verbose=True, export=export)


def list_boards():
    """不带 --board 的 report：列出已有检查存档。"""
    d = store_dir()
    if not os.path.isdir(d):
        print("尚无检查存档（先跑: python pcb_check.py run --board \"板名\"）；存档目录: %s" % d)
        return
    boards = sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json"))
    if not boards:
        print("尚无检查存档（先跑: python pcb_check.py run --board \"板名\"）")
        return
    print("已有检查存档：")
    for b in boards:
        print(f"  {b}   （查看: python pcb_check.py report --board \"{b}\"）")


def _summary(board, items, state, verbose=False, export=None):
    total = len(items)
    passed = failed = na = unchecked = 0
    fails = []
    cats = {}
    for it in items:
        r = state.get(it["id"], {}).get("result")
        c = cats.setdefault(it["cat"], {"pass": 0, "fail": 0, "na": 0, "unchecked": 0, "total": 0})
        c["total"] += 1
        if r == "pass":
            passed += 1
            c["pass"] += 1
        elif r == "fail":
            failed += 1
            fails.append(it)
            c["fail"] += 1
        elif r == "na":
            na += 1
            c["na"] += 1
        else:
            unchecked += 1
            c["unchecked"] += 1
    print(f"\n===== {board} 布局自查报告 =====")
    prof = state.get("__profile__")
    if prof and prof != "all":
        print(f"裁剪档: {prof}（{PROFILES.get(prof, ('未知档', ''))[0]}）——档外类别按不适用计")
    print(f"通过 {passed} | 不合格 {failed} | 不适用 {na} | 未查 {unchecked} / 共 {total}")
    rate = passed * 100 // max(1, total - na)
    print(f"有效通过率: {rate}%")
    print("按类小计：")
    for c in sorted(cats):
        v = cats[c]
        print(f"  {c} 类: 过 {v['pass']} / 不合格 {v['fail']} / 不适用 {v['na']} / 未查 {v['unchecked']}（共 {v['total']}）")
    if fails:
        print(f"\n整改清单（{len(fails)} 项）：")
        for it in sorted(fails, key=lambda x: (SEV_ORDER.get(x["sev"], 9), x["id"])):
            note = state.get(it["id"], {}).get("note", "")
            print(f"  [{it['sev']}] {it['id']} {it['content']}" + (f" —— 备注: {note}" if note else ""))
    if unchecked:
        print(f"\n未查 {unchecked} 项——继续: python pcb_check.py run --board \"{board}\"")
    if failed == 0 and unchecked == 0:
        print("\n✅ 全部通过，可发板")
    if export:
        _export_md(board, items, state, cats, fails, passed, failed, na, unchecked,
                   total, rate, export)
        print(f"\n报告已导出: {export}")


def _export_md(board, items, state, cats, fails, passed, failed, na, unchecked,
               total, rate, path):
    lines = [f"# {board} PCB 布局自查报告", "",
             f"通过 {passed} | 不合格 {failed} | 不适用 {na} | 未查 {unchecked} / 共 {total}（有效通过率 {rate}%）",
             ""]
    prof = state.get("__profile__")
    if prof and prof != "all":
        lines += [f"> 裁剪档：{prof}（{PROFILES.get(prof, ('未知档', ''))[0]}）", ""]
    lines += ["## 按类小计", "",
              "| 类 | 过 | 不合格 | 不适用 | 未查 | 共 |",
              "|---|---|---|---|---|---|"]
    for c in sorted(cats):
        v = cats[c]
        lines.append(f"| {c} | {v['pass']} | {v['fail']} | {v['na']} | {v['unchecked']} | {v['total']} |")
    lines += ["", "## 整改清单（按严重级别排序）", ""]
    if fails:
        for it in sorted(fails, key=lambda x: (SEV_ORDER.get(x["sev"], 9), x["id"])):
            note = state.get(it["id"], {}).get("note", "")
            lines.append(f"- **[{it['sev']}]** {it['id']} {it['content']}"
                         + (f" —— {note}" if note else ""))
    else:
        lines.append("（无不合格项）")
    if unchecked:
        lines += ["", f"> 另有 {unchecked} 项未查——继续: python pcb_check.py run --board \"{board}\""]
        lines += ["", "## 未查项清单", ""]
        for it in items:
            if state.get(it["id"], {}).get("result") not in ("pass", "fail", "na"):
                lines.append(f"- {it['id']}（{it['sev']}）{it['content']}")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def cmd_reset(board):
    board = safe_board_name(board)
    p = os.path.join(store_dir(), board + ".json")
    if os.path.isfile(p):
        os.remove(p)
        print(f"{board} 检查进度已清空")
    else:
        print("无进度记录")


def cmd_list():
    items = load_items()
    cur = None
    for it in items:
        if it["cat"] != cur:
            cur = it["cat"]
            print(f"\n-- 类 {cur} --")
        print(f"  {it['id']}（{it['sev']}）{it['content']}")


def cmd_profiles():
    """列出板型裁剪档：每档必查哪些类别，档外自动判不适用。"""
    print("板型裁剪档（run --profile <档名>）：")
    for k in sorted(PROFILES):
        desc, cats = PROFILES[k]
        print(f"\n  {k}  —— {desc}")
        print(f"     必查类别: {' / '.join(cats)}")
    print("\n档外类别自动写为「不适用」并留备注；已手工判定的项不会被裁剪覆盖（要重查先 reset）。")


def main():
    ap = argparse.ArgumentParser(description="PCB 布局自查打勾工具")
    ap.add_argument("--store", default=None, metavar="DIR",
                    help="进度存档目录（默认 ./.pcb_check，不读环境变量）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r1 = sub.add_parser("run", help="交互逐项检查（--answers 可非交互）")
    r1.add_argument("--board", required=True)
    r1.add_argument("--answers", default=None, metavar="y,n,na,s",
                    help="非交互模式：按顺序给每项的答案（y=过 n=没过 na=不适用 s=跳过 q=停），"
                         "用于 AI 或 CI 批量勾选；答案用尽即保存退出")
    r1.add_argument("--profile", default="all", choices=sorted(PROFILES),
                    help="板型裁剪档（默认 all）：档外类别自动判不适用并写备注；"
                         "可选 " + " / ".join(sorted(PROFILES)))
    r2 = sub.add_parser("report", help="查看检查结果（--board 省略时列出已有存档）")
    r2.add_argument("--board", default=None)
    r2.add_argument("--export", nargs="?", const="", default=None, metavar="FILE",
                    help="整改清单导出 Markdown（不带文件名时默认 <板名>_report.md）")
    r3 = sub.add_parser("reset", help="清空进度")
    r3.add_argument("--board", required=True)
    sub.add_parser("list", help="列出全部条目")
    sub.add_parser("profiles", help="列出板型裁剪档（各档必查哪些类别）")
    a = ap.parse_args()
    global _STORE_OVERRIDE
    if getattr(a, "store", None):
        _STORE_OVERRIDE = os.path.abspath(a.store)
    try:
        if a.cmd == "run":
            raw = getattr(a, "answers", None)
            ans = [x for x in raw.split(",") if x.strip()] if raw else None
            cmd_run(a.board, ans, getattr(a, "profile", "all"))
        elif a.cmd == "report":
            cmd_report(a.board, getattr(a, "export", None))
        elif a.cmd == "reset":
            cmd_reset(a.board)
        elif a.cmd == "list":
            cmd_list()
        elif a.cmd == "profiles":
            cmd_profiles()
    except ValueError as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
