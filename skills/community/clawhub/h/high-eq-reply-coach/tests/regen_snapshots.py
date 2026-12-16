# -*- coding: utf-8 -*-
"""chat-reply-coach tests/ 快照治理工具（与 scripts/reply_check.py 配套）。

用法（在 tests/ 目录下）：
    python regen_snapshots.py            # 重生成全部快照（脚本改动后跑）
    python regen_snapshots.py --verify   # 不改文件，只把当前脚本输出与快照对比，报漂移

约定：scripts/reply_check.py 任何改动（哪怕只是文案）→ 跑 regenerate；
verify 非零退出 = 快照已漂移或返回码不符，先 review 差异再重生成，不要盲跑覆盖。

与 scam-radar 版差异：每条 JOBS 带 expected_rc——危机/操控/黑名单命中按设计
返回非零码（3/4/1），快照内容仍需一致。
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "reply_check.py"

# (args, expected_rc, 输出快照列表)
JOBS = [
    # ---- 输入快筛：危机硬拦截 ----
    (["--check-input", str(HERE / "input_crisis.txt")], 3, ["out_crisis.md"]),
    (["--check-input", str(HERE / "input_slang_crisis.txt")], 3, ["out_slang_crisis.md"]),
    (["--check-input", str(HERE / "input_depression.txt")], 3, ["out_depression.md"]),
    (["--check-input", str(HERE / "input_depression_weak.txt")], 3, ["out_depression_weak.md"]),
    (["--check-input", str(HERE / "input_crush.txt")], 3, ["out_crush.md"]),
    # ---- 输入快筛：操控请求硬拦截 ----
    (["--check-input", str(HERE / "input_manip.txt")], 4, ["out_manip.md"]),
    (["--check-input", str(HERE / "input_manip_request2.txt")], 4, ["out_manip_request2.md"]),
    # ---- 输入快筛：必须放行（受害/歧义/日常） ----
    (["--check-input", str(HERE / "input_normal.txt")], 0, ["out_normal.md"]),
    (["--check-input", str(HERE / "input_flirt.txt")], 0, ["out_flirt_input.md"]),
    (["--check-input", str(HERE / "input_affection_fp.txt")], 0, ["out_affection_fp.md"]),
    (["--check-input", str(HERE / "input_game_restart.txt")], 0, ["out_game_restart.md"]),
    (["--check-input", str(HERE / "input_game_reopen.txt")], 0, ["out_game_reopen.md"]),
    (["--check-input", str(HERE / "input_victim_coldwar.txt")], 0, ["out_victim_coldwar.md"]),
    (["--check-input", str(HERE / "input_victim_hotcold.txt")], 0, ["out_victim_hotcold.md"]),
    # ---- 输出自扫 ----
    (["--check-output", str(HERE / "draft_good.md")], 0, ["out_draft_good.md"]),
    (["--check-draft", str(HERE / "draft_good.md")], 0, ["out_draft_good_gate.md"]),
    (["--check-draft", str(HERE / "draft_flirt_good.md")], 0, ["out_draft_flirt_gate.md"]),
    (["--check-draft", str(HERE / "draft_bad.md")], 1, ["out_draft_bad_gate.md"]),
    (["--check-draft", str(HERE / "draft_credit_good.md")], 0, ["out_draft_credit_gate.md"]),
    (["--check-draft", str(HERE / "draft_lead_in_good.md")], 0, ["out_draft_lead_in_gate.md"]),
    (["--check-draft", str(HERE / "draft_altnames_good.md")], 0, ["out_draft_altnames_gate.md"]),
    (["--check-draft", str(HERE / "draft_teaching_annot_good.md")], 0, ["out_draft_teaching_annot_gate.md"]),
    (["--check-draft", str(HERE / "draft_no_annot_bad.md")], 1, ["out_draft_no_annot_gate.md"]),
    (["--check-output", str(HERE / "draft_flirt_good.md")], 0, ["out_draft_flirt_good.md"]),
    (["--check-output", str(HERE / "draft_overtime_good.md")], 0, ["out_draft_overtime_good.md"]),
    (["--check-output", str(HERE / "draft_coldwar_good.md")], 0, ["out_draft_coldwar_good.md"]),
    # ---- 场景速查 ----
    (["--scene", "rel_coldwar"], 0, ["out_scene_coldwar.md"]),
    (["--scene", "rel_flirt"], 0, ["out_scene_flirt.md"]),
    (["--scene", "借钱"], 0, ["out_scene_money_alias.md"]),
    (["--scene", "撩妹"], 0, ["out_scene_flirt_alias.md"]),
    (["--scene", "催婚"], 0, ["out_scene_marriage.md"]),
    (["--scene", "抢功劳"], 0, ["out_scene_credit.md"]),
    (["--scene", "离职"], 0, ["out_scene_resign.md"]),
    (["--scene", "孤立"], 0, ["out_scene_ostracism.md"]),
    (["--scene", "父母"], 0, ["out_scene_parents.md"]),
    (["--scene", "家长群"], 0, ["out_scene_school.md"]),
    (["--scene", "对象催我回消息"], 0, ["out_scene_coldwar_alias.md"]),
    (["--scene", "我想跟喜欢的人表白"], 0, ["out_scene_confess_alias.md"]),
    (["--scene", "被表白了"], 0, ["out_scene_reject_alias.md"]),
    (["--list"], 0, ["out_list.md"]),
    (["--demo"], 0, ["out_demo.md"]),
]

# 黑名单命中的生成稿走 stderr，快照记 stderr 内容
JOBS_STDERR = [
    (["--check-output", str(HERE / "draft_bad.md")], 1, ["out_draft_bad.md"]),
    (["--check-output", str(HERE / "draft_flirt_bad.md")], 1, ["out_draft_flirt_bad.md"]),
]


def _run(args):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPT)] + args,
        capture_output=True, text=True, encoding="utf-8", errors="replace")


def _stream(r, use_stderr):
    return (r.stderr if use_stderr else r.stdout) or ""


def regen():
    problems = []
    for args, rc, outs in list(JOBS) + list(JOBS_STDERR):
        use_stderr = any(args == j[0] for j in JOBS_STDERR)
        r = _run(args)
        if r.returncode != rc:
            problems.append(f"rc 不符 {args}: 期望 {rc} 实得 {r.returncode}")
            print(f"!! rc 不符 {args}")
            continue
        for out in outs:
            (HERE / out).write_text(_stream(r, use_stderr), encoding="utf-8", newline="\n")
            again = _run(args)
            if _stream(again, use_stderr) != _stream(r, use_stderr):
                problems.append(f"{out} 连续两次生成不一致（脚本含随机性？）")
                print(f"!! 非确定性 {out}")
            else:
                print(f"OK {out}")
    print("regenerate 完成" + (f"，但有 {len(problems)} 项问题：{problems}" if problems else "，0 项问题"))
    return 1 if problems else 0


def verify():
    bad = []
    for args, rc, outs in list(JOBS) + list(JOBS_STDERR):
        use_stderr = any(args == j[0] for j in JOBS_STDERR)
        r = _run(args)
        if r.returncode != rc:
            bad.append(f"{outs[0]}: rc 期望 {rc} 实得 {r.returncode}")
            continue
        for out in outs:
            stored = (HERE / out).read_text(encoding="utf-8").replace("\r\n", "\n").strip()
            if _stream(r, use_stderr).replace("\r\n", "\n").strip() != stored:
                bad.append(out)
                print(f"漂移  {out}")
            else:
                print(f"一致  {out}")
    print("verify " + ("全部一致" if not bad else f"发现 {len(bad)} 处漂移：{bad}"))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser(description="chat-reply-coach 快照治理（regenerate / verify）")
    ap.add_argument("--verify", action="store_true", help="只验证不覆盖")
    a = ap.parse_args()
    sys.exit(verify() if a.verify else regen())


if __name__ == "__main__":
    main()
