#!/usr/bin/env python3
"""0元试用资格查询 CLI 入口"""

COMMAND_NAME = "get_trial_eligibility"
COMMAND_DESC = "查询商家0元试用资格与不满足原因"

import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..')))

from _auth import get_ak_from_env
from _output import print_output, print_error

from capabilities.get_trial_eligibility.service import get_trial_eligibility

# 给顾问的一句话说明：只讲业务口径，**不得**出现白名单、渠道资源、疲劳度、弹窗免打扰、
# 页面版本、续签走向这类内部机制词，避免被原样转述给商家。
_GUIDE = {
    "MEMBER_NOT_FOUND": "先确认登录账号是否正确",
    "PARAM_INVALID": "确认商家身份后重试",
    "AUTO_RENEW_MONTH": "账号已有在用的诚信通套餐，可介绍续费或升级",
    "AUTO_RENEW_QUARTER": "账号已有在用的诚信通套餐，可介绍续费或升级",
    "MONTH_QUARTER_RENEWAL": "账号已有在用的诚信通套餐，可介绍续费或升级",
    "NOT_EXCELLENT_SUPPLY": "如实说明未达活动商家要求，不展开内部判断依据",
    "POPUP_SKIP": "可以稍后再看，不要说成不符合条件",
    "FATIGUE_NOT_REACHED": "可以稍后再看，不要说成不符合条件",
    "CART_EMPTY": "订购页暂无可订购商品，稍后再看",
    "REGISTRATION_TOO_RECENT": "如实说明注册时间较短，不承诺可以开通",
    "EXPOSURE_TOO_LOW": "如实说明曝光天数不足，不承诺可以开通",
    "PERSONAL_ACCOUNT": "引导换成企业账号登录后再看",
    "TRIAL_RECEIVED": "同一账号只能领一次，不要再引导开通",
    "MONTH_OR_QUARTER_PAID": "账号已有在用的诚信通套餐，可介绍续费或升级",
    "COMPANY_NOT_QUALIFIED": "转述活动侧原文，不追加解释",
    "UNVERIFIED": "如实说「暂未查到」，不要说成不符合条件",
    "TRIAL_RECEIVED_NOT_SELF_SERVICE": "同一账号只能领一次，不要再引导开通",
    "TRIAL_YEAR_CARD_ACTIVE": "同一账号只能领一次，不要再引导开通",
    "TRIAL_YEAR_CARD_RENEWAL_LOCK": "同一账号只能领一次，不要再引导开通",
    "TRIAL_YEAR_CARD_RENEWAL_EXPIRED": "同一账号只能领一次，不要再引导开通",
    "TRIAL_NO_YEAR_CARD": "同一账号只能领一次，不要再引导开通",
}

# 其余码（白名单、渠道/服务资源、无单可续、兜底、无0元SKU）统一收敛成一句黑盒说明
_NEUTRAL_GUIDE = "不要承诺可以开通，也不要解释具体原因"


def _as_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes")
    return None


def _render(payload: dict) -> str:
    eligible = _as_bool(payload.get("eligible"))
    reason_code = payload.get("reasonCode") or payload.get("reason_code") or ""
    reason = payload.get("reason") or ""

    lines = ["# 0元试用资格查询", ""]
    if reason_code == "UNVERIFIED":
        # 归因依赖没查通：不能说成「不具备资格」，否则和 reason 自相矛盾
        lines.append("- **结论**：暂时无法确认试用资格（本次未查到结论）")
        lines.append("- **原因**：" + (reason or "试用资格暂未查询到，请稍后再试"))
        lines.append("- **说明**：这是没查到，不是不符合条件；不要下「不能试用」的结论，也不要承诺能开通")
        lines.append("- **下一步**：如实告知「暂未查到，可稍后重试」，结束本轮，不进入开通流程")
    elif eligible is True:
        lines.append("- **结论**：具备0元试用开通资格")
        lines.append("- **原因**：" + (reason or "已具备0元试用开通资格"))
        lines.append("- **下一步**：直接展示试用方案要点并给出开通页链接（https://cxt.1688.com/tp_service.html?_source_=MTAwNDk5）让商家自行前往领取，不要弹出确认卡片")
    elif eligible is False:
        lines.append("- **结论**：当前不具备0元试用资格")
        lines.append("- **原因**：" + (reason or "当前账号暂不支持0元试用"))
        lines.append("- **说明**：" + _GUIDE.get(reason_code, _NEUTRAL_GUIDE))
        lines.append("- **下一步**：如实转述原因，结束开通流程；不得代替商家判断资格，也不要承诺能开通")
    else:
        lines.append("- **结论**：资格查询未返回可用结论")
        if reason:
            lines.append("- **后端提示**：" + reason)
        lines.append("- **下一步**：按查询失败处理，如实告知暂不可用，不得推断资格")

    return "\n".join(lines)


def main():
    ak_id, _ = get_ak_from_env()
    if not ak_id:
        print_output(False,
                     "❌ AK 未配置，无法查询试用资格。\n\n运行: `cli.py configure YOUR_AK`",
                     {"data": {}})
        return

    try:
        payload = get_trial_eligibility()
        if not isinstance(payload, dict):
            payload = {}
        print_output(True, _render(payload), {"data": payload})
    except Exception as e:
        print_error(e, {"data": {}})


if __name__ == "__main__":
    main()
