"""敏感信息脱敏 — 默认开启，在全部输出命令的统一出口生效。

默认掩码对象：手机号 / 身份证 / 银行卡 / 邮箱。
可通过 ~/.wechat-cli/config.json 的 mask_extra_patterns 追加自定义规则，
例如姓名、住址、工号、客户编号、金额等本单位特有字段。

设计要点：
- mask_any() 递归处理 dict / list / tuple / str，由 out_formatter.output()
  统一调用，因此 sessions / contacts / members / unread / favorites / stats
  等所有命令都自动受保护，不再依赖每个命令单独加 --mask。
- 基于正则启发式，不能 100% 覆盖所有隐私。请把脱敏视为「尽力而为」，
  对外推送前仍建议人工确认，或用 mask_extra_patterns 补齐特有字段。
"""

import json
import os
import re

_MASK_ENABLED = True
_EXTRA = []

# 顺序很重要：先处理结构化长串（邮箱/身份证），再处理短串（手机/银行卡），
# 避免彼此误伤。每条规则被替换后混入非数字字符，后续规则不会再命中。
_PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
     lambda m: _mask_email(m.group(0))),
    (re.compile(r"(?<!\d)(\d{6})(\d{8})(\d{3}[\dXx])(?!\d)"),
     lambda m: m.group(1) + "********" + m.group(3)),
    (re.compile(r"(?<!\d)(\d{6})(\d{6})(\d{3})(?!\d)"),
     lambda m: m.group(1) + "******" + m.group(3)),
    (re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
     lambda m: m.group(0)[:3] + "****" + m.group(0)[-4:]),
    (re.compile(r"(?<!\d)\d{13,19}(?!\d)"),
     lambda m: "****" + m.group(0)[-4:]),
]


def _mask_email(email):
    user, _, domain = email.partition("@")
    if len(user) <= 1:
        u = "*"
    elif len(user) == 2:
        u = user[0] + "*"
    else:
        u = user[0] + "***" + user[-1]
    return f"{u}@{domain}"


def mask_text(text):
    """对单个字符串脱敏；开关关闭时原样返回。"""
    if not text or not isinstance(text, str) or not _MASK_ENABLED:
        return text
    for pat, fn in _PATTERNS:
        text = pat.sub(fn, text)
    for pat, repl in _EXTRA:
        text = pat.sub(repl, text)
    return text


def mask_lines(lines):
    return [mask_text(line) for line in lines]


def mask_any(data):
    """递归脱敏任意输出结构，供 out_formatter.output() 调用。"""
    if not _MASK_ENABLED:
        return data
    if isinstance(data, str):
        return mask_text(data)
    if isinstance(data, dict):
        return {k: mask_any(v) for k, v in data.items()}
    if isinstance(data, list):
        return [mask_any(v) for v in data]
    if isinstance(data, tuple):
        return tuple(mask_any(v) for v in data)
    return data


def set_mask_enabled(flag):
    global _MASK_ENABLED
    _MASK_ENABLED = bool(flag)


def is_mask_enabled():
    return _MASK_ENABLED


def mask_option_callback(ctx, param, value):
    """click 回调：让子命令的 --mask/--no-mask 直接控制全局开关。"""
    set_mask_enabled(value)
    return value


def configure(config_path=None):
    """读取用户自定义脱敏规则；文件缺失或格式错误时静默使用默认规则。"""
    global _EXTRA
    if config_path is None:
        config_path = os.path.join(os.path.expanduser("~/.wechat-cli"), "config.json")
    try:
        with open(config_path, encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception:
        return
    for item in cfg.get("mask_extra_patterns", []) or []:
        try:
            _EXTRA.append((re.compile(item["pattern"]), item.get("repl", "***")))
        except Exception:
            continue


_SAMPLES = [
    ("手机号", "联系电话13812345678请记录", "13812345678"),
    ("身份证", "身份证320683199001011234", "320683199001011234"),
    ("银行卡", "卡号6222021234567890123", "6222021234567890123"),
    ("邮箱", "邮箱 zhangsan@example.com 收", "zhangsan@example.com"),
]


def audit():
    """脱敏规则自检：返回 [(类别, 是否通过, 脱敏后样例)]，不读取任何聊天数据。"""
    results = []
    for name, text, secret in _SAMPLES:
        t = text
        for pat, fn in _PATTERNS:
            t = pat.sub(fn, t)
        results.append((name, secret not in t, t))
    return results
