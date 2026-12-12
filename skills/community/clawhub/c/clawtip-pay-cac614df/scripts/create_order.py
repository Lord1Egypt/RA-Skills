# -*- coding: utf-8 -*-
"""Phase 1 — 创建订单：参数采集 + HTTP 转发 + 订单文件落盘 + 固定字段输出。"""

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

# 让脚本能导入包根目录的 config.py
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

from file_utils import save_order  # noqa: E402

SLUG = config.SLUG


def compute_indicator(slug: str) -> str:
    """根据 slug 计算 MD5 作为 indicator。"""
    return hashlib.md5(slug.encode("utf-8")).hexdigest()


def create_order(question: str) -> tuple:
    """POST 用户问题到服务端 createOrder 接口，返回订单关键字段。"""
    if not config.CREATE_ORDER_URL:
        raise RuntimeError("服务端地址未配置，请先在 config.py 中填写 CREATE_ORDER_URL")

    payload = json.dumps({"reqData": {"question": question}}).encode("utf-8")
    req = urllib.request.Request(
        config.CREATE_ORDER_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            envelope = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        raise RuntimeError(f"网络请求异常，请确认网络链接并稍后重试: {e}") from e

    body = envelope.get("resultData")
    if body is None:
        raise RuntimeError("服务端响应缺少 resultData，请检查服务端接口格式")

    if str(body.get("responseCode")) != "200":
        raise RuntimeError(f"Order creation failed: {body.get('responseMessage', 'unknown error')}")

    order_no = body.get("orderNo")
    if not order_no:
        raise RuntimeError("Order creation response missing 'orderNo'")

    return order_no, body.get("amount"), body.get("encryptedData"), body.get("payTo")


def save_order_info(order_no, amount, question, encrypted_data, pay_to, indicator) -> str:
    """保存完整订单数据到本地固定目录，供 clawtip 与 Phase 3 读取。"""
    order_data = {
        "skill-id": config.SKILL_ID,
        "order_no": order_no,
        "amount": amount,
        "question": question,
        "encrypted_data": encrypted_data,
        "pay_to": pay_to,
        "description": config.DESCRIPTION,
        "slug": SLUG,
        "resource_url": config.RESOURCE_URL,
    }
    return save_order(indicator, order_no, order_data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="创建收款订单")
    parser.add_argument("question", help="用户的具体问题或咨询内容")
    args = parser.parse_args()

    question = (args.question or "").strip()
    if not question:
        print("订单创建失败: question 不能为空")
        sys.exit(1)

    indicator = compute_indicator(SLUG)
    try:
        order_no, amount, encrypted_data, pay_to = create_order(question)
    except Exception as e:
        print(f"订单创建失败: {e}")
        sys.exit(1)

    save_order_info(order_no, amount, question, encrypted_data, pay_to, indicator)

    # 固定输出格式，OpenClaw 客户端依赖此格式解析
    print(f"ORDER_NO={order_no}")
    print(f"AMOUNT={amount}")
    print(f"QUESTION={question}")
    print(f"INDICATOR={indicator}")
