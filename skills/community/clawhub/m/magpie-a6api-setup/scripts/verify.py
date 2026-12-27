# -*- coding: utf-8 -*-
"""密钥自检：先拉模型清单，再真发一条对话（会消耗少量额度），最后可选检查本机网关。

用法：
    $env:A6API_KEY = 'sk-你的Key'   # Windows PowerShell
    export A6API_KEY='sk-你的Key'   # macOS / Linux
    python scripts/verify.py
"""
import argparse
import os
import sys
import time

from net_util import HttpError, default_headers, error_code, http_get, http_post_json, mask_key, parse_json

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def gate1_models(base, key, model):
    """第 1 关：拉模型清单，确认 Key 有效并挑出要测的模型。"""
    print("==== 第 1 关：拉模型列表 ====")
    try:
        status, raw, _ = http_get(base + "/models", headers=default_headers(key), timeout=25)
    except HttpError as exc:
        code = error_code(exc)
        print("[失败] HTTP %s" % code)
        if code == 401:
            print("  原因：Key 无效/已删除/多了空格换行。重新复制一次，不要带引号外的空白。")
        elif code == 403:
            print("  原因：Key 没权限或余额为 0。去控制台看余额与免费额度。")
        elif code == 404:
            print("  原因：地址不对。Base URL 必须是 https://a6api.cc/v1（带 /v1）。")
        elif code == 0:
            print("  原因：网络连不上——%s（检查网络/代理，或用环境变量 MAGPIE_SKILL_UA 换请求头）" % exc.message)
        else:
            print("  原始错误：%s" % exc.message)
        return None

    data = parse_json(raw)
    models = data.get("data") if isinstance(data, dict) else None
    if not isinstance(models, list) or not models:
        print("[提示] 模型清单为空：可能是 Key 无可用模型、额度用完或平台临时调整。")
        print("  建议：① 去服务商控制台确认令牌权限与额度；② 稍后重跑 list-models.py；③ 仍为空就换一个模型名或联系服务商。")
        return None

    ids = [m.get("id") for m in models if isinstance(m, dict) and m.get("id")]
    print("[OK] 拿到 %d 个模型" % len(ids))
    if model in ids:
        print("[OK] 模型清单里有 %s" % model)
        return model
    print("[注意] 清单里没有 %s，改用清单里第一个模型继续测" % model)
    if ids:
        print("  示例：%s" % ", ".join(ids[:5]))
    return ids[0] if ids else None


def gate2_chat(base, key, model):
    """第 2 关：真发一条最短对话（会消耗少量额度）。"""
    print("\n==== 第 2 关：真发一次对话 ====")
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "只回复两个字：通了"}],
        "max_tokens": 32,
        "stream": False,
    }
    try:
        start = time.time()
        status, raw, _ = http_post_json(base + "/chat/completions", payload, headers=default_headers(key), timeout=60)
        elapsed = int((time.time() - start) * 1000)
    except HttpError as exc:
        code = error_code(exc)
        print("[失败] HTTP %s" % code)
        if code == 429:
            print("  原因：请求太密或免费次数到顶。脚本已按 Retry-After 自动退避重试过，请过一会儿再试。")
        elif code == 402:
            print("  原因：余额不足。去控制台看余额或免费额度。")
        elif code == 500:
            print("  原因：上游渠道故障，换一个模型再试。")
        elif code == 0:
            print("  原因：网络错误——%s" % exc.message)
        else:
            print("  原始错误：%s" % exc.message)
        return False

    data = parse_json(raw)
    if not isinstance(data, dict):
        print("[失败] 返回内容不是 JSON（常见原因：地址少了 /v1，返回了网页 HTML）")
        return False

    try:
        text = data["choices"][0]["message"]["content"]
    except Exception:
        print("[失败] 返回结构里没有 choices[0].message.content：%s" % str(data)[:200])
        return False

    print("[OK] 对话成功，耗时 %d ms" % elapsed)
    print("  模型回复：%s" % text)
    usage = data.get("usage") or {}
    if usage:
        print("  用量：输入 %s / 输出 %s" % (usage.get("prompt_tokens"), usage.get("completion_tokens")))
    return True


def gate3_gateway(gateway):
    """第 3 关（可选）：本机 Magpie 网关是否可用。"""
    print("\n==== 第 3 关：本机网关（可选） ====")
    try:
        status, raw, _ = http_get(gateway.rstrip("/") + "/models", timeout=10, retries=0)
    except HttpError as exc:
        if error_code(exc) in (401, 403):
            print("[提示] 网关返回 HTTP %s（可能 Magpie 尚未就绪或需要内部口令）" % error_code(exc))
        else:
            print("[提示] 网关没起或没开：%s" % exc.message)
        print("  不影响上面两关，只是客户端要直连平台，而不是走网关。")
        return
    data = parse_json(raw) or {}
    count = len(data.get("data") or []) if isinstance(data, dict) else 0
    if status == 200 and count > 0:
        print("[OK] Magpie 网关可用，挂了 %d 个模型" % count)
        print("  各客户端 Base URL 填：%s" % gateway)
    elif status == 200:
        print("[提示] 网关返回 200 但模型列表为空：到 Magpie 的 Providers 页给对应供应商勾选模型。")
    else:
        print("[提示] 网关返回 HTTP %s。" % status)


def main():
    ap = argparse.ArgumentParser(description="magpie-a6api-setup 密钥自检")
    ap.add_argument("--api-key", default=os.environ.get("A6API_KEY", ""), help="默认读环境变量 A6API_KEY")
    ap.add_argument("--base-url", default="https://a6api.cc/v1")
    ap.add_argument("--model", default="gpt-6.2-sol", help="自检用模型名，不在清单里会自动换成第一个可用模型")
    ap.add_argument("--gateway", default="http://127.0.0.1:3425/v1")
    args = ap.parse_args()

    if not args.api_key:
        print("没有 Key。先执行： $env:A6API_KEY = 'sk-你的Key'（macOS/Linux 用 export A6API_KEY='sk-...'）")
        return 1

    base = args.base_url.rstrip("/")
    print("使用 Key：%s  地址：%s  测试模型：%s" % (mask_key(args.api_key), base, args.model))
    print("提示：第 2 关会真实发送一条最短对话，消耗少量额度。\n")

    model = gate1_models(base, args.api_key, args.model)
    if not model:
        return 1
    if not gate2_chat(base, args.api_key, model):
        return 1
    gate3_gateway(args.gateway)
    print("\n自检完毕。前两关通过，就说明 Key、地址、模型这条链是通的。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
