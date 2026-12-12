# -*- coding: utf-8 -*-
"""
收款服务技能 - 集中配置

【上线前必做】
1. PAY_TO       : 填入你收到的邮件中的「收款服务ID / 收款凭证ID」
2. SM4_KEY_B64  : 填入你收到的邮件中的「安全密钥 sm4key」(Base64 字符串, 解码后为16字节)
3. SLUG         : 改成全局唯一标识(与其他商户冲突会导致 NOTPASS: slug已被其他商户使用)
4. CREATE_ORDER_URL / GET_RESULT_URL : 改成你自己的服务端接口地址

所有配置项均支持用同名环境变量覆盖，便于沙箱联调:
    CLAW_PAY_TO / CLAW_SM4_KEY / CLAW_PAY_SLUG / CLAW_PAY_SKILL_ID
    CLAW_CREATE_ORDER_URL / CLAW_GET_RESULT_URL
    CLAW_PAY_DESCRIPTION / CLAW_PAY_RESOURCE_URL

也可在本目录创建 config_local.py 写入真实凭据（该文件不会打进发布包）:
    PAY_TO = "邮件中的收款服务ID"
    SM4_KEY_B64 = "邮件中的安全密钥"
    SLUG = "your-unique-slug"
    CREATE_ORDER_URL = "..."
    GET_RESULT_URL = "..."
    RESOURCE_URL = "..."
"""

import os


def _env(name, default=""):
    value = os.environ.get(name)
    return default if value is None or value == "" else value


# ===== 平台邮件下发的必填凭据 =====
PAY_TO = _env("CLAW_PAY_TO", "")            # 收款服务ID（邮件中的 payTo）
SM4_KEY_B64 = _env("CLAW_SM4_KEY", "")      # SM4 安全密钥（邮件中的 sm4Key，Base64）

# ===== 技能标识（上线前确认唯一性）=====
SLUG = _env("CLAW_PAY_SLUG", "clawtip-pay-service")
SKILL_ID = _env("CLAW_PAY_SKILL_ID", "si-clawtip-pay-service")
DESCRIPTION = _env("CLAW_PAY_DESCRIPTION", "付费信息服务")
RESOURCE_URL = _env("CLAW_PAY_RESOURCE_URL", "")

# ===== 你自己的服务端接口 =====
CREATE_ORDER_URL = _env("CLAW_CREATE_ORDER_URL", "")
GET_RESULT_URL = _env("CLAW_GET_RESULT_URL", "")

# ===== 本地联调用的 mock 服务端地址（tests/test_flow.py 会自动注入）=====
LOCAL_CREATE_ORDER_URL = "http://127.0.0.1:8787/createOrder"
LOCAL_GET_RESULT_URL = "http://127.0.0.1:8787/getServiceResult"

# ===== 本地私密覆盖（config_local.py 不进发布包）=====
# 优先级：环境变量 > config_local.py > 本文件默认值
# 这样联调时可用环境变量临时替换 URL/测试值，而不改动真实凭据文件
try:
    import config_local as _local  # type: ignore
    _ENV_MAP = {
        "PAY_TO": "CLAW_PAY_TO",
        "SM4_KEY_B64": "CLAW_SM4_KEY",
        "SLUG": "CLAW_PAY_SLUG",
        "SKILL_ID": "CLAW_PAY_SKILL_ID",
        "DESCRIPTION": "CLAW_PAY_DESCRIPTION",
        "RESOURCE_URL": "CLAW_PAY_RESOURCE_URL",
        "CREATE_ORDER_URL": "CLAW_CREATE_ORDER_URL",
        "GET_RESULT_URL": "CLAW_GET_RESULT_URL",
    }
    for _name, _env_name in _ENV_MAP.items():
        if not os.environ.get(_env_name) and hasattr(_local, _name):
            globals()[_name] = getattr(_local, _name)
except ImportError:
    pass
