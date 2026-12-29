# -*- coding: utf-8 -*-
"""hw-tool-safety-isolation 的不变量：五层结构、反模式、拒绝文案都必须是真的。"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = io.open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()


def sections():
    out, cur, buf = {}, None, []
    for ln in TEXT.split("\n"):
        if ln.startswith("## "):
            if cur:
                out[cur] = "\n".join(buf)
            cur, buf = ln[3:].strip(), []
        elif cur:
            buf.append(ln)
    if cur:
        out[cur] = "\n".join(buf)
    return out


def test_five_layers_present():
    """五层结构是核心方法论，少一层就有漏防"""
    have = sections()
    key = next((k for k in have if "五层" in k), None)
    assert key, "缺五层结构节"
    rows = [l for l in have[key].split("\n") if l.strip().startswith("|")]
    data = [r for r in rows if not re.match(r"^\|[\s\-:|]+\|$", r.strip())]
    assert len(data) >= 6, "五层表只有 %d 行（含表头），层数不足" % len(data)


def test_antipatterns_have_count():
    """反模式必须写成独立小节，每条带错误写法或判据"""
    pats = re.findall(r"^### 反模式 \d+", TEXT, re.M)
    assert len(pats) >= 3, "反模式只有 %d 条" % len(pats)


def test_reject_message_has_concrete_content():
    """拒绝文案不能是空口警告，必须带具体命令/参数"""
    have = sections()
    key = next((k for k in have if "拒绝文案" in k), None)
    assert key, "缺拒绝文案节"
    body = have[key]
    assert re.search(r"`[^`]{8,}`", body), "拒绝文案节里没有可复制的具体命令/参数"


def test_boundary_names_referrals():
    have = sections()
    key = next((k for k in have if "边界" in k), None)
    assert key, "缺边界声明"
    assert re.search(r"不用于|不负责|只做|仅", have[key]), "边界声明没有划出范围"


def test_static_check_section_is_actionable():
    """检查侧要给能落地的对账方式，不是「注意一下」"""
    have = sections()
    key = next((k for k in have if "检查侧" in k), None)
    assert key, "缺检查侧节"
    body = have[key]
    assert len(re.sub(r"\s", "", body)) >= 200, "检查侧内容过薄"


if __name__ == "__main__":
    import sys
    fns = [(n, v) for n, v in sorted(globals().items())
           if n.startswith("test_") and callable(v)]
    failed = 0
    for name, fn in fns:
        try:
            fn()
            print("  PASS %s" % name)
        except AssertionError as e:
            failed += 1
            print("  FAIL %s: %s" % (name, e))
    print("自检 %d 项：通过 %d，失败 %d" % (len(fns), len(fns) - failed, failed))
    sys.exit(1 if failed else 0)
