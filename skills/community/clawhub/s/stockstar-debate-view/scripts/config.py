#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置模块：存放本项目所有常量配置。

包含：
- 证券之星多空观点页面根地址与请求超时
- 股票代码前缀映射（sh/sz/bj）
- 页面板块锚点与板块别名
"""

# 证券之星投资者互动（含多空辩论）页面根地址
BASE_URL = "https://stock.stockstar.com/dmhd"

# 所有 HTTP 请求的超时秒数（多空页体量较大，单独放宽）
TIMEOUT = 25

# 股票代码前缀规则：6 位代码取前两位自动补 sh/sz/bj 前缀
# stockid 格式：sh600000 / sz000001 / bj920002
MARKET_PREFIX = {
    "60": "sh",  # 沪市主板：60xxxx
    "68": "sh",  # 科创板：68xxxx
    "90": "sh",  # 沪市 B 股：90xxxx（站点如无数据会正常降级）
    "00": "sz",  # 深市主板：00xxxx / 001xxx / 002xxx / 003xxx
    "30": "sz",  # 创业板：30xxxx
    "20": "sz",  # 深市 B 股：20xxxx
    "92": "bj",  # 北交所：92xxxx
    "43": "bj",  # 北交所（老代码）：43xxxx
    "83": "bj",  # 北交所（老代码）：83xxxx
    "87": "bj",  # 北交所（老代码）：87xxxx
    "88": "bj",  # 北交所（老代码）：88xxxx
}

# 页面板块锚点（按页面出现顺序，用于切片）
SECTION_IDS = [
    "nav_zyfx",
    "nav_product",
    "nav_fact",
    "nav_versus",
    "nav_inquiry",
    "nav_vot",
    "nav_contrast",
    "nav_control",
    "nav_performance",
    "nav_fact2",
    "nav_scene",
    "nav_verify",
    "nav_disclaimer",
    "upd_box",
]

# 命令参数 --section 的取值 → 板块键
SECTION_MAP = {
    "summary": "summary",
    "product": "product",
    "fact": "facts",
    "versus": "versus",
    "inquiry": "inquiry",
    "vote": "vote",
    "contrast": "contrast",
    "factor": "factors",
    "performance": "performance",
    "risk": "risk",
    "scene": "scene",
    "verify": "verify",
    "updates": "updates",
    "disclaimer": "disclaimer",
    "all": "all",
}

# 板块中文名（文本输出用）
SECTION_NAMES = {
    "summary": "结论与方向",
    "product": "主营与核心产品",
    "facts": "双方共用事实底座",
    "versus": "多空对战",
    "inquiry": "交叉质询",
    "vote": "多空天平",
    "contrast": "证据强弱对比",
    "factors": "多空因子对照",
    "performance": "业绩动能交叉校验",
    "risk": "利空因子应对与跟踪指标",
    "scene": "情景路径",
    "verify": "后续验证点",
    "updates": "更新记录",
    "disclaimer": "免责声明",
}
