# -*- coding: utf-8 -*-
"""生成 Magpie 导入链接（https://usemagpie.ai/import#... 与 magpie://import?...）。

默认：链接里【不带 Key】，打开后在 Magpie 弹窗里粘贴你自己的 Key，最安全。
需要把 Key 一并写进链接（仅限本机使用）时加 --with-key。

用法：
    python scripts/import-link.py                  # 不带 Key（推荐）
    python scripts/import-link.py --with-key       # 带 Key（从环境变量 A6API_KEY 读，或 --api-key）
    python scripts/import-link.py --open           # 生成后用浏览器打开
"""
import argparse
import os
import sys
import webbrowser
from urllib.parse import quote

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def build_pairs(args):
    pairs = [
        ("name", args.name),
        ("chat", args.chat),
        ("anthropic", args.anthropic),
        ("balance", args.balance),
        ("balance_path", args.balance_path),
    ]
    if args.with_key:
        if not args.api_key:
            return None
        pairs.append(("key", args.api_key))
    return pairs


def main():
    ap = argparse.ArgumentParser(description="生成 Magpie 导入链接")
    ap.add_argument("--api-key", default=os.environ.get("A6API_KEY", ""))
    ap.add_argument("--name", default="A6API")
    ap.add_argument("--chat", default="https://a6api.cc/v1")
    ap.add_argument("--anthropic", default="https://a6api.cc")
    ap.add_argument("--balance", default="https://a6api.cc/v1/usage")
    ap.add_argument("--balance-path", default="$remaining")
    ap.add_argument("--with-key", action="store_true", help="把 Key 写进链接（仅限本机使用）")
    ap.add_argument("--open", action="store_true", help="生成后用浏览器打开网页版链接")
    args = ap.parse_args()

    pairs = build_pairs(args)
    if pairs is None:
        print("加了 --with-key 但没有 Key：先设置环境变量 A6API_KEY，或改用不带 Key 的默认模式。")
        return 1

    qs = "&".join(quote(k, safe="") + "=" + quote(str(v), safe="") for k, v in pairs)
    web = "https://usemagpie.ai/import#" + qs
    app = "magpie://import?" + qs

    print("\n==== 网页版链接（推荐，浏览器/README 都能用） ====")
    print(web)
    print("\n==== 应用版链接（本机已装 Magpie 时可直接跑） ====")
    print(app)
    print("\n打开后核对：名称 %s、Chat %s、Anthropic %s、余额 %s (%s)" % (args.name, args.chat, args.anthropic, args.balance, args.balance_path))
    if args.with_key:
        print("⚠️  这条链接里有你的 Key：仅限本机使用，别贴到公开页面、群聊或截图里；用完建议清理剪贴板与浏览器历史。")
    else:
        print("链接里不含 Key：在 Magpie 弹窗里粘贴你的 Key（sk-...），确认无误再点「添加」。")
    print("点「取消」不会写入任何东西。")

    if args.open:
        print("\n正在打开...")
        try:
            webbrowser.open(web)
        except Exception as exc:
            print("打开浏览器失败：%s（把上面的链接复制到浏览器打开即可）" % exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
