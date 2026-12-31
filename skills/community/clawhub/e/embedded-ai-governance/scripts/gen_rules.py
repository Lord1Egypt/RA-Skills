# -*- coding: utf-8 -*-
"""单源 AI 规则派生器：一份主规则 -> 多工具规则文件（CLAUDE.md / AGENTS.md /
copilot-instructions.md / .cursor/rules/*.mdc / .windsurfrules），并支持漂移检查。

用法：
    python gen_rules.py init  --root <project> [--master docs/ai-rules.md]
    python gen_rules.py sync  --root <project> [--master docs/ai-rules.md] [--dry-run]
    python gen_rules.py check --root <project> [--master docs/ai-rules.md]
    python gen_rules.py adopt --root <project> [--master docs/ai-rules.md] [--dry-run]

check 模式用于 CI：任一派生文件与主规则不一致 -> 退出码 1（漂移）。
设计纪律：唯一真源；派生文件禁止手改（头部固定警告）；宁可漏派生不覆盖用户文件。
"""
import argparse
import io
import json
import os
import sys

MARKER = "AUTO-GENERATED"
WARNING = ("<!-- %s from ai-rules.md — DO NOT EDIT. "
           "Edit docs/ai-rules.md then run: python gen_rules.py sync -->\n\n")

DEFAULT_MASTER = "docs/ai-rules.md"

# 目标相对项目根的路径；顺序稳定，便于 check 输出一致
TARGETS = [
    "CLAUDE.md",
    "AGENTS.md",
    ".github/copilot-instructions.md",
    ".cursor/rules/embedded.mdc",
    ".windsurfrules",
]


def read_text(path):
    with io.open(path, encoding="utf-8-sig") as fh:
        return fh.read()


def write_text(path, text):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def expected(master_text):
    return WARNING % MARKER + master_text.rstrip("\n") + "\n"


def resolve(root, master_rel):
    return os.path.join(root, master_rel.replace("/", os.sep))


def ledger_path(root):
    """受控清单：记录哪些目标已被 init/sync/adopt 纳入管控。

    目的：check 不能只看当前文件有没有 AUTO-GENERATED 标记——
    被篡改（标记被删）后会伪装成手写文件永久豁免。清单是管控状态的真相源。
    """
    return os.path.join(root, "docs", ".ai-rules-controlled.json")


class LedgerError(RuntimeError):
    """受控清单缺失或损坏：必须 fail-closed，绝不能当空清单放行。"""


def load_ledger(root, allow_missing=True):
    """读取受控清单。缺失按 allow_missing 处理；存在但解析失败/结构非法一律抛错。"""
    p = ledger_path(root)
    if not os.path.isfile(p):
        if allow_missing:
            return set()
        raise LedgerError("受控清单缺失：%s（请先运行 init/sync 或恢复该文件）" % p)
    try:
        with io.open(p, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        raise LedgerError("受控清单无法解析（损坏）：%s (%s)" % (p, exc))
    controlled = data.get("controlled") if isinstance(data, dict) else None
    if not isinstance(controlled, list) or any(not isinstance(x, str) for x in controlled):
        raise LedgerError("受控清单结构非法（controlled 必须是字符串数组）：%s" % p)
    return set(controlled)


def save_ledger(root, controlled):
    p = ledger_path(root)
    d = os.path.dirname(p)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"note": "受控派生清单：这些文件必须始终等于主规则派生结果",
                   "controlled": sorted(controlled)}, fh, ensure_ascii=False, indent=2)


def cmd_init(args):
    master = resolve(args.root, args.master)
    if os.path.exists(master):
        # 主规则已存在：不覆盖用户内容，但仍要派生 + 记 ledger。
        # 旧实现直接 return 0，导致"我已有 ai-rules.md"的用户执行 init 后什么都没发生。
        print("[skip] 主规则已存在，沿用：%s" % master)
    else:
        template = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "templates", "rules-master.md")
        if not os.path.exists(template):
            print("[error] 找不到模板：%s" % template)
            return 2
        write_text(master, read_text(template))
        print("[ok] 已建主规则：%s" % master)
    rc = cmd_sync(args)
    if rc == 0:
        # init 新建的派生文件全部纳入管控（sync 跳过的手写文件不记入）
        try:
            base_ledger = load_ledger(args.root, allow_missing=True)
        except LedgerError as exc:
            print("[error] %s" % exc)
            return 2
        controlled = base_ledger | {
            r for r in TARGETS
            if os.path.isfile(os.path.join(args.root, r.replace("/", os.sep)))
            and MARKER in read_text(os.path.join(args.root, r.replace("/", os.sep)))[:400]
        }
        save_ledger(args.root, controlled)
        print("[ok] 受控清单已记录 %d 个目标" % len(controlled))
    return rc


def cmd_sync(args):
    master = resolve(args.root, args.master)
    if not os.path.exists(master):
        print("[error] 找不到主规则：%s" % master)
        return 2
    body = expected(read_text(master))
    base_ledger = set()
    if not args.dry_run:
        # 先读受控清单（损坏即 fail-closed），避免写完派生文件却登记不上
        try:
            base_ledger = load_ledger(args.root, allow_missing=True)
        except LedgerError as exc:
            print("[error] %s" % exc)
            return 2
    changed = 0
    written = []
    for rel in TARGETS:
        p = os.path.join(args.root, rel.replace("/", os.sep))
        if os.path.exists(p) and MARKER not in read_text(p)[:400]:
            # 不覆盖用户手写文件——这是硬纪律，避免误删工程里已有的 CLAUDE.md
            print("[skip] 非本工具生成，拒绝覆盖：%s" % rel)
            continue
        if not args.dry_run:
            write_text(p, body)
        changed += 1
        written.append(rel)
        print("[%s] %s" % ("would write" if args.dry_run else "ok", rel))
    if not args.dry_run:
        # sync 写出的派生文件同步登记进受控清单：否则文件不在清单里，
        # 之后标记被删就会伪装成手写文件、逃过 check 的漂移判定。
        controlled = base_ledger | set(written)
        if controlled != base_ledger:
            save_ledger(args.root, controlled)
            print("[ok] 受控清单已登记 %d 个派生目标（共 %d 个）"
                  % (len(controlled - base_ledger), len(controlled)))
    print("[done] %d 个目标 %s" % (changed, "待写入" if args.dry_run else "已同步"))
    return 0


def cmd_check(args):
    master = resolve(args.root, args.master)
    if not os.path.exists(master):
        print("[error] 找不到主规则：%s" % master)
        return 2
    want = expected(read_text(master))
    drift = []
    respected = []  # 非受控的手写文件：sync 拒绝覆盖，check 也放行，否则 CI 永远红
    try:
        controlled = load_ledger(args.root, allow_missing=False)
    except LedgerError as exc:
        print("[error] %s（fail-closed：拒绝在清单不可信时判定通过）" % exc)
        return 2
    for rel in TARGETS:
        p = os.path.join(args.root, rel.replace("/", os.sep))
        if not os.path.exists(p):
            drift.append((rel, "缺失"))
        elif rel in controlled:
            # 受控目标：以清单为准，不看当前文件有没有标记——
            # 标记被手改删掉也照样报漂移，防止篡改后伪装成手写文件脱离管控
            if read_text(p) != want:
                drift.append((rel, "内容不一致或标记被删"))
        elif MARKER not in read_text(p)[:400]:
            respected.append(rel)
        else:
            # 有标记但不在清单（老版本遗留）：按受控处理
            if read_text(p) != want:
                drift.append((rel, "内容不一致"))
    if respected:
        print("[skip] 手写文件不参与漂移判定（sync 亦拒绝覆盖）：%s" % ", ".join(respected))
    if not drift:
        print("[PASS] %d 个派生文件与主规则一致" % (len(TARGETS) - len(respected)))
        return 0
    print("[DRIFT] %d 个文件需要 sync：" % len(drift))
    for rel, why in drift:
        print("  - %s : %s" % (rel, why))
    return 1


def cmd_adopt(args):
    """显式认领：把已有的手写规则文件替换为受控派生（先备份）。

    解决死结：sync 拒绝覆盖手写文件是正确保护，但用户想纳管时没有合法路径。
    adopt 是显式授权动作——必须用户主动调用，默认备份原文件到 .bak。
    """
    master = resolve(args.root, args.master)
    if not os.path.exists(master):
        print("[error] 找不到主规则：%s" % master)
        return 2
    body = expected(read_text(master))
    adopted = 0
    for rel in TARGETS:
        p = os.path.join(args.root, rel.replace("/", os.sep))
        if not os.path.exists(p):
            print("[skip] 不存在，无需认领：%s" % rel)
            continue
        cur = read_text(p)
        if MARKER in cur[:400]:
            print("[skip] 已是受控派生：%s" % rel)
            continue
        if not args.dry_run:
            bak = p + ".bak"
            if not os.path.exists(bak):
                with io.open(bak, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(cur)
            write_text(p, body)
        adopted += 1
        print("[%s] %s（原文件备份为 .bak）"
              % ("would adopt" if args.dry_run else "adopted", rel))
    if adopted and not args.dry_run:
        try:
            base_ledger = load_ledger(args.root, allow_missing=True)
        except LedgerError as exc:
            print("[error] %s" % exc)
            return 2
        controlled = base_ledger | {
            r for r in TARGETS
            if os.path.isfile(os.path.join(args.root, r.replace("/", os.sep)))
            and MARKER in read_text(os.path.join(args.root, r.replace("/", os.sep)))[:400]
        }
        save_ledger(args.root, controlled)
    print("[done] %d 个手写文件已认领为受控派生" % adopted)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", choices=["init", "sync", "check", "adopt"])
    ap.add_argument("--root", required=True)
    ap.add_argument("--master", default=DEFAULT_MASTER)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    return {"init": cmd_init, "sync": cmd_sync, "check": cmd_check,
            "adopt": cmd_adopt}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
