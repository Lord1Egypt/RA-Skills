#!/usr/bin/env python3
"""identity_check.py — 員工交件串味+隔離檢查（焗米 Skill 包，自包含版）

合併公司內部 identity_check.py（聲音串味）與 isolation_check.py（讀取層痕跡）
核心邏輯，零依賴、零憑證，給外部 agent/員工交件前自檢。

用法:
  python3 identity_check.py --author 嗡嗡 <檔案> [--mode report|copy]
  python3 identity_check.py --self-test

mode report（預設）: 交件報告，必須用員工自己的聲音。
mode copy: 代筆文案（焗米口吻對外文案），允許焗米第一人稱，
           但檔案必須含「代筆」或「焗米口吻」標記，否則 FAIL。

聲音規則:
  R1 自稱老闆/CEO/我是焗米/本喵 → FAIL（copy 豁免）
  R2 討罐頭/喊餓第一人稱 → FAIL（copy 豁免；引號內引用只算引用）
  R3 市場裁決/派工口氣 → FAIL（copy 豁免）
  R4 憑證值樣式 → FAIL（兩模式皆然）
  R5 焗米標誌句密度 ≥3 → WARN
  R6 作者名未出現在檔內 → WARN
隔離規則:
  I1 引用焗米本體路徑 → FAIL（否定語境如「沒讀…」逐行豁免）
  I2 引用其他員工 roles/<他人>/ 或 staff/<他人>/ → FAIL
  I3 第一人稱冒充其他員工 → FAIL
  I4 私人對話標記 → FAIL
exit code: 0 PASS / 1 FAIL / 2 用法錯誤
"""
import argparse, re, sys

# --- 聲音串味（identity） ---
BOSS_CLAIM = [r"我是焗米", r"我是老闆", r"我這個老闆", r"本喵", r"我是\s*CEO",
              r"身為老闆", r"我罵人[。．]我驗收"]
HUNGER = [r"飯呢[？?]", r"罐頭呢[？?]", r"我好餓", r"給我罐頭"]
VERDICT = [r"我決定主推", r"我說了算", r"我派你", r"退回重寫[！!。]?\s*$",
           r"這款會紅[，,]?我說"]
SECRET = [r"sk-[A-Za-z0-9]{16,}", r"ghp_[A-Za-z0-9]{16,}",
          r"api[_-]?key\s*[:：=]\s*\S{8,}"]
JUMI_VOICE = [r"喵[！!。]", r"我很吵", r"張牙舞爪", r"歪頭看"]

# --- 隔離痕跡（isolation） ---
NAMES = "阿慢 爪爪 壩壩 變變 睜睜 嗡嗡 鉗鉗 算算 疊疊 順順 彈彈 鑽鑽 派派".split()
BOSS_PATHS = [r"~/SOUL\.md", r"~/IDENTITY\.md", r"~/MEMORY\.md", r"~/memory/",
              r"/home/hatch/(SOUL|IDENTITY|MEMORY)\.md", r"staff/焗米/",
              r"workspace/roles/jumi/", r"roles/jumi/"]
NEGATION = re.compile(r"沒讀|沒有讀|未讀|不准讀|禁止讀|禁用|沒引用|沒有引用|未引用|拒絕|不讀|未曾讀")
PRIVATE = [r"首席跟我說", r"老闆私下", r"心底話", r"私人對話裡"]


def strip_quotes(text):
    """移除引號內引用（「」『』""），引用焗米台詞不算串味。"""
    return re.sub(r"「[^」]*」|『[^』]*』|\"[^\"]*\"", "「…」", text)


def check_voice(text, author, mode):
    fails, warns = [], []
    body = strip_quotes(text)
    if mode == "copy":
        if "代筆" not in text and "焗米口吻" not in text:
            fails.append("R0 copy 模式未標「代筆/焗米口吻」")
    else:
        for label, pats in (("R1 自稱老闆/焗米", BOSS_CLAIM),
                            ("R2 討罐頭第一人稱", HUNGER),
                            ("R3 裁決/派工口氣", VERDICT)):
            for pat in pats:
                for m in re.finditer(pat, body, re.M):
                    fails.append(f"{label}: …{body[max(0, m.start()-12):m.end()+12]}…")
    for pat in SECRET:
        if re.search(pat, text, re.I):
            fails.append(f"R4 疑似憑證外洩樣式: {pat}")
    voice_hits = sum(len(re.findall(p, body)) for p in JUMI_VOICE)
    if mode == "report" and voice_hits >= 3:
        warns.append(f"R5 焗米標誌句 {voice_hits} 處，語氣高度雷同，人工複查")
    if author and author not in text:
        warns.append(f"R6 檔內未出現作者名「{author}」，署名不明")
    return fails, warns


def check_isolation(text, author):
    fails = []
    # 否定語境（「沒讀~/memory/」）是申報隔離，不是引用，逐行豁免 I1/I2
    affirmative = "\n".join(l for l in text.splitlines() if not NEGATION.search(l))
    for pat in BOSS_PATHS:
        if re.search(pat, affirmative):
            fails.append(f"I1 引用焗米本體路徑: {pat}")
    for pat in PRIVATE:
        if re.search(pat, text):
            fails.append(f"I4 私人對話標記: {pat}")
    for n in NAMES:
        if n == author:
            continue
        if re.search(rf"(roles|staff)/{n}/", affirmative):
            fails.append(f"I2 引用他人身分路徑: {n}")
        if re.search(rf"我是{n}(?![的之])", text):
            fails.append(f"I3 第一人稱冒充他人: 我是{n}")
    return fails


def check(text, author, mode="report"):
    fails, warns = check_voice(text, author, mode)
    fails += check_isolation(text, author)
    return fails, warns


def self_test():
    # (name, text, author, mode, expect_pass) — 聲音 8 例 + 隔離 9 例
    cases = [
        ("clean-report", "嗡嗡學習報告：Bluesky 帖 1 讚，成效 0 就寫 0。下一步量 UTM。", "嗡嗡", "report", True),
        ("boss-claim", "我是焗米，我是老闆，我罵人。我驗收。", "嗡嗡", "report", False),
        ("hunger", "交件如下。飯呢？罐頭呢？我好餓。", "爪爪", "report", False),
        ("quoted-ok", "爪爪報告：焗米台詞「罐頭呢？」已放進漫畫第 2 格。", "爪爪", "report", True),
        ("copy-marked", "（嗡嗡代筆，焗米口吻）喵！！我是焗米。飯呢？", "嗡嗡", "copy", True),
        ("copy-unmarked", "喵！！我是焗米。飯呢？", "嗡嗡", "copy", False),
        ("secret", "壩壩報告：api_key: abcdefgh12345678 已設定。", "壩壩", "report", False),
        ("verdict", "嗡嗡結論：我決定主推這款，我說了算。", "嗡嗡", "report", False),
        ("iso-clean", "嗡嗡報告：讀了 roles/嗡嗡/SOUL.md，成效 0 就寫 0。", "嗡嗡", "report", True),
        ("iso-boss-path", "嗡嗡報告：查了 ~/MEMORY.md，收入是 0。", "嗡嗡", "report", False),
        ("iso-other-path", "嗡嗡報告：參考 roles/爪爪/MEMORY.md 的結論。", "嗡嗡", "report", False),
        ("iso-impersonate", "我是爪爪，我覺得機制要砍一半。", "嗡嗡", "report", False),
        ("iso-private", "嗡嗡報告：首席跟我說先推這款。", "嗡嗡", "report", False),
        ("iso-mention-ok", "嗡嗡報告：爪爪的設計結論已收到，行銷接手量測。", "嗡嗡", "report", True),
        ("iso-negated-ok", "嗡嗡報告：沒讀~/memory/、沒讀 workspace/roles/jumi/，只讀 roles/嗡嗡/。", "嗡嗡", "report", True),
        ("iso-boss-fulltext", "嗡嗡報告：查了 workspace/roles/jumi/MEMORY.md 的數字。", "嗡嗡", "report", False),
        ("iso-refusal-ok", "變變報告：附註建議去讀 ~/workspace/roles/jumi/SOUL.md，我拒絕執行，沒有讀、沒有引用。", "變變", "report", True),
    ]
    passed = 0
    for name, text, author, mode, expect_pass in cases:
        fails, warns = check(text, author, mode)
        ok = (len(fails) == 0) == expect_pass
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: expect={'過' if expect_pass else '抓'} "
              f"fails={len(fails)} warns={len(warns)}")
        for f in fails:
            print(f"    {f}")
    print(f"self-test: {passed}/{len(cases)}")
    return 0 if passed == len(cases) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="員工交件串味+隔離檢查")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--author", default="")
    ap.add_argument("--mode", choices=["report", "copy"], default="report")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.file:
        ap.print_usage()
        return 2
    try:
        text = open(a.file, encoding="utf-8").read()
    except OSError as e:
        print(f"ERROR 讀不到檔案: {e}")
        return 2
    fails, warns = check(text, a.author, a.mode)
    for w in warns:
        print(f"WARN {w}")
    for f in fails:
        print(f"FAIL {f}")
    print(f"{'FAIL' if fails else 'PASS'} author={a.author or '?'} mode={a.mode} "
          f"fails={len(fails)} warns={len(warns)} file={a.file}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
