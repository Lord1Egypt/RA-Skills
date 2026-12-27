#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分饼谈判计算器 (Split the Pie calculator)

用法:
  python pie_calc.py --total 100 --a-batna 20 --b-batna 10 --me a
  python pie_calc.py --total 300 --a-batna 200 --b-batna 180 --me a --name-a 我方 --name-b 对方
  python pie_calc.py --total 300 --a-batna 200 --b-batna 180 --me a --offer 235 --offer-from b

模型: 饼 P = total - (a_batna + b_batna)
      平分 => A 目标 = a_batna + P/2 ; B 目标 = b_batna + P/2
      底线 = 自己的 BATNA
"""
import argparse
import json
import sys


def fmt(x):
    if abs(x - round(x)) < 1e-9:
        return f"{int(round(x)):,}"
    return f"{x:,.2f}"


def main() -> int:
    p = argparse.ArgumentParser(description="多赢谈判·分饼法计算器")
    p.add_argument("--total", type=float, required=True, help="成交后双方合计总价值")
    p.add_argument("--a-batna", type=float, required=True, help="A 的最佳替代方案(BATNA)收益")
    p.add_argument("--b-batna", type=float, required=True, help="B 的最佳替代方案(BATNA)收益")
    p.add_argument("--me", choices=["a", "b"], default="a", help="你是哪一方 (默认 a)")
    p.add_argument("--name-a", default="A", help="A 的称呼")
    p.add_argument("--name-b", default="B", help="B 的称呼")
    p.add_argument("--offer", type=float, default=None, help="对方当前报价的金额(出价方拿到的数)")
    p.add_argument("--offer-from", choices=["a", "b"], default=None, help="这个报价是谁出的(拿 offer 的一方)")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    args = p.parse_args()

    V, A, B = args.total, args.a_batna, args.b_batna
    pie = V - (A + B)
    out = {
        "total": V,
        "a_batna": A,
        "b_batna": B,
        "pie": pie,
        "me": args.me,
        "names": {"a": args.name_a, "b": args.name_b},
    }

    if pie <= 0:
        out["verdict"] = "no_deal"
        out["message"] = "饼 <= 0：成交不比各自走替代方案更好。要么不成交，要么先把饼做大/找隐藏的饼。"
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print(f"饼 = {fmt(V)} - ({fmt(A)} + {fmt(B)}) = {fmt(pie)}")
            print("结论：饼 <= 0。成交不比各自走替代方案更好。")
            print("→ 先别谈分配：换方案/找增量/拉第三方把饼做大，或干脆不成交。")
        return 0

    half = pie / 2.0
    target_a = A + half
    target_b = B + half
    out.update({"half_pie": half, "target_a": target_a, "target_b": target_b})

    if args.me == "a":
        my_t = target_a
        other_t = target_b
        my_floor = A
        my_name, other_name = args.name_a, args.name_b
    else:
        my_t = target_b
        other_t = target_a
        my_floor = B
        my_name, other_name = args.name_b, args.name_a

    out["my_target"] = my_t
    out["my_floor"] = my_floor

    lines = []
    lines.append("===== 分饼谈判 · 一页纸 =====")
    lines.append(f"合作总价值 V           : {fmt(V)}")
    lines.append(f"{args.name_a} 的 BATNA        : {fmt(A)}")
    lines.append(f"{args.name_b} 的 BATNA        : {fmt(B)}")
    lines.append(f"饼 P = V - A - B      : {fmt(pie)}")
    lines.append(f"饼对半                : 各 {fmt(half)}")
    lines.append(f"{args.name_a} 公平目标 = A + P/2 : {fmt(target_a)}")
    lines.append(f"{args.name_b} 公平目标 = B + P/2 : {fmt(target_b)}")
    lines.append("---- 你的行动 ----")
    lines.append(f"你是 {my_name}：对外报【{fmt(my_t)}】；底线【{fmt(my_floor)}】（低于它就走替代方案，别外泄）")
    lines.append(f"对方公平价【{fmt(other_t)}】；对方报价高于它还想要增量 → 用『缺你无饼，贡献相等』回击")

    if args.offer is not None:
        from_p = args.offer_from or ("b" if args.me == "a" else "a")
        x = args.offer
        # 出价方拿 x，另一方拿 V - x
        if from_p == "b":
            b_get, a_get = x, V - x
        else:
            a_get, b_get = x, V - x
        a_share, b_share = a_get - A, b_get - B
        out["offer_eval"] = {
            "offer": x,
            "from": from_p,
            "a_gets": a_get,
            "b_gets": b_get,
            "a_share_of_pie": a_share,
            "b_share_of_pie": b_share,
            "a_share_pct": (a_share / pie * 100) if pie else 0,
            "b_share_pct": (b_share / pie * 100) if pie else 0,
        }
        lines.append("---- 报价评估 ----")
        lines.append(f"对方出价 {fmt(x)} → {args.name_a} 拿 {fmt(a_get)}（饼内 {fmt(a_share)}，{a_share/pie*100:.1f}%），"
                     f"{args.name_b} 拿 {fmt(b_get)}（饼内 {fmt(b_share)}，{b_share/pie*100:.1f}%）")
        if a_get < A or b_get < B:
            lines.append("❌ 有人拿得比自己的 BATNA 还少：该方没有理由签 → 直接拒绝并摆出公式。")
        elif abs(a_share - half) < 1e-9:
            lines.append("✅ 正好平分饼 → 公平，可接受（再谈能否做大）。")
        else:
            my_get = a_get if args.me == "a" else b_get
            my_share = a_share if args.me == "a" else b_share
            lines.append(f"对方只给了你饼的 {my_share/pie*100:.1f}%，公平是 50%。还价话术：")
            lines.append(f"「这单多出来的只有 {fmt(pie)}，按贡献对半我该拿 {fmt(my_t)}。您给的 {fmt(my_get)} 只分了 {my_share/pie*100:.1f}%，"
                         f"差的部分不是不让，是没依据。我接受 {fmt(my_t)}，或者您说下您那个数是怎么算出来的。」")

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
