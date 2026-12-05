#!/usr/bin/env python3
"""专属开店顾问查询 CLI 入口（只读）"""

COMMAND_NAME = "get_shop_advisor"
COMMAND_DESC = "查询商家已分配的专属开店顾问/小二联系方式（只读）"

import argparse
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..')))

from _auth import get_ak_from_env
from _output import print_output, print_error
from capabilities.get_shop_advisor.service import get_shop_advisor, DEFAULT_SERVICE_PHONE


def _render(view: dict) -> str:
    advisors = view.get("advisors") or []
    service_phone = view.get("servicePhone") or DEFAULT_SERVICE_PHONE
    has_advisor = bool(view.get("hasAdvisor")) and bool(advisors)
    renderable = [
        adv
        for adv in advisors
        if isinstance(adv, dict)
        and adv.get("nickName")
        and (adv.get("wangwangId") or adv.get("dingtalkId") or adv.get("weChatQrCodeUrl"))
    ]

    lines = [
        "您可通过以下官方渠道联系人工客服：",
        f"- **官方客服热线**：{service_phone}",
        "- **在线客服**：工作台右侧「在线客服」或右下角「客服」入口",
    ]
    if has_advisor and renderable:
        primary = renderable[0]
        advisor_label = f"{primary.get('advisorType') or '专属开店顾问'} **{primary['nickName']}**"
        lines.extend([
            "",
            f"您已分配{advisor_label}，也可直接点击下方按钮联系：",
        ])
    elif not has_advisor:
        lines.extend([
            "",
            "当前账号暂未分配专属开店顾问，请优先通过以上官方渠道联系。",
        ])

    return "\n".join(lines).strip()


def main():
    parser = argparse.ArgumentParser(
        description="查询当前商家已分配的专属开店顾问/小二联系方式（无入参，身份由网关注入）"
    )
    parser.parse_args()

    ak_id, _ = get_ak_from_env()
    if not ak_id:
        print_output(
            False,
            "❌ AK 未配置，无法查询专属开店顾问。\n\n运行: `cli.py configure YOUR_AK`",
            {},
        )
        return

    try:
        view = get_shop_advisor()
        print_output(True, _render(view), view)
    except Exception as e:
        print_error(e, {})


if __name__ == "__main__":
    main()
