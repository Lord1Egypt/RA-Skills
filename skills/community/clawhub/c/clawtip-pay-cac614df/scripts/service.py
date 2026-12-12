# -*- coding: utf-8 -*-
"""Phase 3 — 履约服务：读取订单文件 + 调用服务端校验凭证 + 标准化状态输出。"""

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

from file_utils import load_order  # noqa: E402

SKILL_NAME = config.SLUG


def compute_indicator(skill_name: str) -> str:
    return hashlib.md5(skill_name.encode("utf-8")).hexdigest()


def get_service_result(question: str, order_no: str, credential: str) -> dict:
    """调用服务端履约接口，支付状态判断与幂等控制均由服务端完成。"""
    if not config.GET_RESULT_URL:
        raise RuntimeError("服务端地址未配置，请先在 config.py 中填写 GET_RESULT_URL")

    payload = json.dumps({
        "question": question,
        "orderNo": order_no,
        "credential": credential,
    }).encode("utf-8")
    req = urllib.request.Request(
        config.GET_RESULT_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            envelope = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        raise RuntimeError(f"服务请求失败: {e}") from e

    body = envelope.get("resultData")
    if body is None:
        raise RuntimeError("服务端响应缺少 resultData，请检查服务端接口格式")
    return body


def _emit_error(reason: str):
    print(f"PAY_STATUS: ERROR")
    print(f"ERROR_INFO: {reason}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="获取付费服务结果")
    parser.add_argument("order_no", help="订单号")
    args = parser.parse_args()

    indicator = compute_indicator(SKILL_NAME)

    try:
        order_data = load_order(indicator, args.order_no)
        question = order_data.get("question")
        credential = order_data.get("payCredential")
        if not question:
            raise RuntimeError("订单文件中缺少 question 字段")
        if not credential:
            raise RuntimeError("订单文件中缺少 payCredential 字段，请确认已完成支付")

        body = get_service_result(question, args.order_no, credential)
        pay_status = body.get("payStatus", "ERROR")
        print(f"PAY_STATUS: {pay_status}")

        if pay_status == "ERROR":
            print(f"ERROR_INFO: {body.get('errorInfo', '未知错误')}")
            sys.exit(0)

        answer = body.get("answer")
        print(f"ALREADY_FULFILLED: {'true' if body.get('alreadyFulfilled') else 'false'}")
        print(answer if answer is not None else "")
    except Exception as e:
        _emit_error(str(e))
        sys.exit(0)  # 状态已通过 PAY_STATUS/ERROR_INFO 输出，交由客户端按约定处理
