# -*- coding: utf-8 -*-
"""把「模板 + 题库 + 云配置」合成可发布的单文件 index.html。

从零复现的核心一步：线上静态资源带 sharecode 保护，fetch("bank.json") 会 403，
所以题库必须内联；SDK 也已经内联在模板里。本脚本只做占位符替换，不改业务逻辑。

用法：
  python make_app.py <题库文件路径> <配置文件路径> <输出目录>
  python make_app.py --verify               # 自测：模板占位符齐全、SDK 已内联

示例：
  python make_app.py \
    "<skill>/pdf/out/人工智能通识/人工智能2602/bank.json" \
    "<skill>/student_app/app_config.json" \
    "G:/.../student-plan"

输入：
  题库文件：plan.py --app 生成的 bank.json（{clazz,count,questions}）
  配置文件：app_config.example.json 的副本，含 endpoint / oauthRelayBaseUrl / publishableKey
输出：
  <输出目录>/index.html —— 可直接用 cloud-service 发布为静态应用
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "index.template.html")
PLACEHOLDERS = ["__BANK_JSON__", "__ENDPOINT__", "__OAUTH_RELAY__", "__PUBLISHABLE_KEY__"]


def build(bank_path, config_path, out_dir):
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    with open(bank_path, encoding="utf-8") as f:
        bank = json.load(f)
    with open(config_path, encoding="utf-8") as f:
        cfg = json.load(f)

    # 题库内联：紧凑 JSON，去掉空白；确保无 </script> 注入（题干来自真实作业，正常没有）
    bank_json = json.dumps(bank, ensure_ascii=False, separators=(",", ":"))
    if "</script" in bank_json.lower():
        raise SystemExit("题库里出现 </script>，需先转义，否则会截断内联脚本")

    missing = [k for k in ("endpoint", "oauthRelayBaseUrl", "publishableKey") if not cfg.get(k)]
    if missing:
        raise SystemExit("配置缺字段：" + ", ".join(missing))
    for k, v in cfg.items():
        if k.startswith("_"):
            continue
        if isinstance(v, str) and v.startswith("<"):
            raise SystemExit("配置 %s 还是占位值，请先改成真实值" % k)

    html = html.replace("__BANK_JSON__", bank_json)
    html = html.replace("__ENDPOINT__", cfg["endpoint"])
    html = html.replace("__OAUTH_RELAY__", cfg["oauthRelayBaseUrl"])
    html = html.replace("__PUBLISHABLE_KEY__", cfg["publishableKey"])

    left = [p for p in PLACEHOLDERS if p in html]
    if left:
        raise SystemExit("仍有未替换占位符：" + ", ".join(left))

    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("[make_app] %s" % out)
    print("  题目 %d 道，班级 %s，文件大小 %d 字节" %
          (len(bank.get("questions") or []), bank.get("clazz", "?"), len(html)))
    return out


def verify():
    html = open(TEMPLATE, encoding="utf-8").read()
    for p in PLACEHOLDERS:
        print("  占位符 %-20s %s" % (p, "OK" if p in html else "缺失!"))
    print("  SDK 内联 var WorkBuddyCloud  %s" % ("OK" if "var WorkBuddyCloud=" in html else "缺失!"))
    print("  loginBtn / startBtn / askBtn  %s" %
          ("OK" if all(x in html for x in ("loginBtn", "startBtn", "askBtn")) else "缺失!"))
    ok = all(p in html for p in PLACEHOLDERS) and "var WorkBuddyCloud=" in html
    print("结论：", "模板完整" if ok else "模板有问题")
    return 0 if ok else 2


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(1)
    if a[0] == "--verify":
        sys.exit(verify())
    if len(a) < 3:
        print(__doc__)
        sys.exit(1)
    build(a[0], a[1], a[2])
