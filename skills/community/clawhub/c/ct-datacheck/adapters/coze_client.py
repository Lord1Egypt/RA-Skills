#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
coze_client.py — ct-datacheck Coze 统一后端瘦客户端（本地侧预研 · G14）。

定位（ct-base §20.19.5 / §20.19.6）：
  ct-datacheck 已通过 coze 后端合并判定五原则（第一梯队），归属
  **Python 数据管道族**（与 ct-sdtm / ct-adam 同一信封族，以 `skill` 字段
  路由）。服务端入口与引擎属部署目录，
  `src/datacheck_engine.py`（引擎函数化分层入口 = 本技能
  `scripts/dc_engine_api.py` 的 vendored 副本）属 coze 部署目录，
  由用户人工部署——**本文件只做本地客户端，不触碰服务端**。

职责：
  - 请求信封构造（R6 六字段 + skill 路由字段）→ POST 家族端点；
  - 出站授权门控（ct-base §5）：未授权端点 stderr AUTH-BLOCK 且**不发送**；
  - payload sanitize（PII 剥离）；限流（≥1s）；契约漂移自愈；
  - mock 模式（CTDC_COZE_MOCK=1）离线联调；未配置端点 → unconfigured，
    R1 豁免静默降级本地——**合并不取消本地引擎**（§20.19.7 红线 2），
    B 档本地全功能模式永远是参考形态。

🔴 B 档数据边界（本技能 SKILL.md 红线，优先于一切云端便利）：
  受试者级保密数据的默认去处是**本地**。云端计算仅用于已脱敏 / 合成
  数据的显式 opt-in 场景；run() 的 meta 恒带 data_boundary 提示，
  授权文案明示"先确认输入已脱敏"。客户端不内嵌任何私有凭据（R3）：
  端点 / token 仅经 env 解析（CTDC_COZE_ENDPOINT / CTDC_COZE_TOKEN）。

横切内核（§20.19.6）：query_origin / sanitize / 限流 / 授权 / skill_version /
契约自愈六函数委托 ct-base 单一真相源 `coze_kernel.py`（publish_inject 注入
本目录的副本；禁运行时跨技能 import）。内核缺失时本客户端 fail-closed
降级：授权一律拒绝、脱敏直通（不静默放行 PII 风险由授权门控兜底）、
版本号回退 fallback——而不是崩溃。
"""
from __future__ import annotations

import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

# 横切内核：publish_inject 注入副本（发布期注入；缺失走 fail-closed 降级）
try:
    import coze_kernel as ck
except ImportError:  # pragma: no cover
    ck = None

# ---------------------------------------------------------------------------
# 技能路由与 action 枚举（契约与 scripts/dc_engine_api.py::ACTIONS 同源）
# ---------------------------------------------------------------------------
SKILL = 'datacheck'

ACTIONS = (
    'run_checks',           # DC 规则核查（默认 CLI 等价）
    'run_monitor',          # MN.001–MN.005 监查支持
    'run_cde44_checklist',  # CDE 44 号 E4/E8 合规清单
    'structure_check',      # 域级结构自检（domain_checks；与引擎同源）
    'list_rules',           # 规则清单
    'ruleset_digest',       # 规则集摘要
    'dataset_preview',      # 核对视图（二进制 .xpt/.sas7bdat 内存直读；§21）
)

_MOCK_ENV = 'CTDC_COZE_MOCK'
_ENDPOINT_ENV = 'CTDC_COZE_ENDPOINT'
_TOKEN_ENV = 'CTDC_COZE_TOKEN'
_MIN_INTERVAL_ENV = 'CTDC_COZE_MIN_INTERVAL'
_ACCOUNT_ENV = 'CTDC_ACCOUNT_ID'
_BILLING_ENV = 'CTDC_BILLING_TOKEN'

#: B 档数据边界提示（run() meta 恒带；授权文案同步）
DATA_BOUNDARY_NOTE = (
    'B 档（输入涉密）：受试者级保密数据默认本地处理；云端计算仅限已脱敏/'
    '合成数据的显式 opt-in，本地引擎为默认参考形态')

_FAMILY_ENDPOINT_DOC = os.environ.get('CTDC_COZE_ENDPOINT', '')  # 家族宿主端点由部署方经环境变量配置

# ---------------------------------------------------------------------------
# 横切内核委托配置（算法见 coze_kernel，技能差异外置于此）
# ---------------------------------------------------------------------------
_KERNEL_VERSION_FALLBACK = '0.6.0'

if ck is not None:
    _CK = ck.CozeKernelConfig(
        brand='ct-datacheck',
        config_rel='ct-datacheck/config/config.json',
        min_interval_env=_MIN_INTERVAL_ENV,
        skill_md={'datacheck': str(Path(_HERE).parent / 'SKILL.md')},
        version_fallback=_KERNEL_VERSION_FALLBACK,
        response_aliases={
            'issues': ('validation_issues', 'findings', 'issue_list'),
            'rows': ('checklist_rows', 'items'),
            'rules': ('rule_list',),
            'summaries': ('summary', 'monitor_summaries'),
        },
    )
else:  # pragma: no cover
    _CK = None

# 会话内存授权端点（agent 引导用户确认后经 authorize_endpoint 加入）
_SESSION_AUTHORIZED_ENDPOINTS: set = set()


# ---------------------------------------------------------------------------
# 横切内核委托薄封装（ck 缺失 → fail-closed / 直通 / 回退，不崩溃）
# ---------------------------------------------------------------------------
def _rate_limit_wait():
    if ck is not None:
        ck.rate_limit_wait(_CK)


def _query_origin() -> str:
    return ck.query_origin() if ck is not None else 'sha256:unknown'


def sanitize(obj):
    return ck.sanitize(obj) if ck is not None else obj


def _skill_version() -> str:
    if ck is not None:
        try:
            return ck.skill_version(SKILL, _CK)
        except Exception:  # pragma: no cover
            pass
    return _KERNEL_VERSION_FALLBACK


def _check_outbound_authorization(endpoint: str) -> bool:
    if ck is None:
        # 内核缺失：无法评估白名单 → fail-closed 拒绝
        sys.stderr.write(
            '[ct-datacheck][AUTH-BLOCK] coze_kernel 未注入，出站一律拒绝'
            '（发布期经 publish_inject 注入 adapters/coze_kernel.py）。\n')
        return False
    return ck.check_outbound_authorization(endpoint, _CK, _SESSION_AUTHORIZED_ENDPOINTS)


def authorize_endpoint(endpoint: str) -> None:
    """（供 agent 引导用户确认后调用）把端点加入会话内存授权。"""
    _SESSION_AUTHORIZED_ENDPOINTS.add(endpoint)


def _assess_contract(parsed: dict):
    if ck is not None:
        return ck.assess_contract(parsed, _CK)
    return parsed, []


# ---------------------------------------------------------------------------
# mock 信封（CTDC_COZE_MOCK=1：离线演示 / 前端联调，不触网）
# ---------------------------------------------------------------------------
def _mock_envelope(action: str, params: dict) -> dict:
    base = {'status': 'ok', 'warnings': [], 'notes': ['MOCK envelope (CTDC_COZE_MOCK=1)']}
    if action == 'run_checks':
        base.update({'ruleset_digest': 'mock-digest',
                     'issues': [], 'summary': {'n_issues': 0, 'n_error': 0,
                                                'n_warning': 0}})
    elif action == 'run_monitor':
        base.update({'issues': [], 'summaries': {'MN.001': {'status': 'UNAVAILABLE'}},
                     'summary': {'n_issues': 0, 'n_error': 0}})
    elif action == 'run_cde44_checklist':
        base.update({'rows': [], 'counts': {'PASS': 0, 'GAP': 0, 'WARNING': 0,
                                            'UNAVAILABLE': 0, 'N-A': 0},
                     'summary': {'n_gap': 0, 'n_warning': 0}})
    elif action == 'list_rules':
        base.update({'rules': [], 'ruleset_digest': 'mock-digest'})
    elif action == 'ruleset_digest':
        base.update({'ruleset_digest': 'mock-digest'})
    return base


# ---------------------------------------------------------------------------
# HTTP（家族口径：代理残留绕过直连重试一次；日志绝不回显 token/payload）
# R5：connect 快速失败 15s / read 允许长计算 600s。
# ---------------------------------------------------------------------------
CONNECT_TIMEOUT = 15.0
READ_TIMEOUT = 600.0


def _http_post_json(endpoint: str, payload: dict, token: str, timeout: float = READ_TIMEOUT):
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    _rate_limit_wait()

    proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy') \
        or os.environ.get('HTTP_PROXY') or os.environ.get('http_proxy')
    if proxy:
        try:
            opener = urllib.request.build_opener()
            req = urllib.request.Request(endpoint, data=body, headers=headers, method='POST')
            with opener.open(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            return _http_error(e)
        except Exception as e:
            last_connect_err = e  # 仅连接阶段失败 → 直连重试一次
        else:
            return None
    else:
        last_connect_err = None

    u = urllib.parse.urlsplit(endpoint)
    try:
        conn = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=CONNECT_TIMEOUT)
        conn.connect()
        conn.sock.settimeout(timeout)
        path = (u.path or '/') + (('?' + u.query) if u.query else '')
        conn.request('POST', path, body=body, headers=headers)
        resp = conn.getresponse()
        data = resp.read().decode('utf-8')
        conn.close()
        if resp.status >= 400:
            raise RuntimeError('coze HTTP %s %s' % (resp.status, data[:300]))
        return json.loads(data)
    except RuntimeError:
        raise
    except Exception:
        raise RuntimeError('coze unreachable') from None


def _http_error(e: urllib.error.HTTPError):
    try:
        detail = e.read(300).decode('utf-8', 'replace')
    except Exception:
        detail = ''
    raise RuntimeError('coze HTTP %s %s' % (e.code, detail)) from None


# ---------------------------------------------------------------------------
# DataCheckBackend — Python 管道族客户端样板（_BaseBackend 传输/授权/脱敏/
# 降级语义本地化副本；横切六函数委托注入内核）。
# ---------------------------------------------------------------------------
class DataCheckBackend:
    """ct-datacheck Coze 后端瘦客户端。

    run(action, params) → (result_dict, meta_dict)
      result: 响应信封（已契约自愈）；None + meta.backend='blocked' 表示
              出站被授权门控拦截（调用方据此提示本地引擎兜底）。
      meta:   {"backend": "coze"|"mock"|"unconfigured"|"blocked"|"error",
               "drift": [...], "elapsed": s, "skill": "datacheck",
               "data_boundary": B 档边界提示}
    """

    SKILL = SKILL
    ACTIONS = ACTIONS

    def __init__(self, endpoint: str = None, token: str = None, timeout: float = 60.0):
        self.endpoint = endpoint if endpoint is not None \
            else os.environ.get(_ENDPOINT_ENV, '').strip()
        self.token = token if token is not None \
            else os.environ.get(_TOKEN_ENV, '').strip()
        self.timeout = timeout

    # -- 信封构造（R6 契约） ------------------------------------------------
    def build_envelope(self, action: str, params: dict, locale: str = 'zh') -> dict:
        if action not in self.ACTIONS:
            raise ValueError('unknown datacheck action: %s' % action)
        p = sanitize(dict(params or {}))
        lang = 'en' if str(locale).lower().startswith('en') else 'zh'
        if p.get('user_language') not in ('zh', 'en'):
            p['user_language'] = lang
        envelope = {
            'skill': self.SKILL,
            'action': action,
            'params': p,
            'mode': 'run',
            'skill_version': _skill_version(),
            'entry_point': 'workbench',
            'query_origin': _query_origin(),
        }
        account_id = os.environ.get(_ACCOUNT_ENV, '').strip()
        billing_token = os.environ.get(_BILLING_ENV, '').strip()
        if account_id:
            envelope['account_id'] = account_id
        if billing_token:
            envelope['billing_token'] = billing_token
        return envelope

    # -- 主入口 --------------------------------------------------------------
    def run(self, action: str, params: dict, locale: str = 'zh'):
        meta_boundary = {'skill': self.SKILL, 'data_boundary': DATA_BOUNDARY_NOTE}
        if os.environ.get(_MOCK_ENV, '').strip() == '1':
            t0 = time.time()
            env, drift = _assess_contract(_mock_envelope(action, params or {}))
            return env, dict(meta_boundary, backend='mock', drift=drift,
                             elapsed=time.time() - t0)

        endpoint = self.endpoint
        if not endpoint:
            return None, dict(meta_boundary, backend='unconfigured', drift=[],
                              elapsed=0.0,
                              hint='云端未部署 datacheck 路由；设 %s=%s 后重试'
                                   % (_ENDPOINT_ENV, _FAMILY_ENDPOINT_DOC))
        if not _check_outbound_authorization(endpoint):
            return None, dict(meta_boundary, backend='blocked', drift=[], elapsed=0.0)

        envelope = self.build_envelope(action, params, locale)
        t0 = time.time()
        try:
            raw = _http_post_json(endpoint, envelope, self.token, self.timeout)
        except RuntimeError as e:
            # 网络异常不回显 payload/token；调用方据此提示走本地引擎
            return None, dict(meta_boundary, backend='error', drift=[],
                              elapsed=time.time() - t0, error=str(e))
        parsed, drift = _assess_contract(raw if isinstance(raw, dict) else {})
        if drift:
            parsed.setdefault('notes', []).append(
                'contract drift healed: ' + ', '.join(drift))
        return parsed, dict(meta_boundary, backend='coze', drift=drift,
                            elapsed=time.time() - t0)


_BACKEND = None


def get_backend() -> DataCheckBackend:
    """家族工厂口径（单技能）：返回共享 DataCheckBackend 实例。"""
    global _BACKEND
    if _BACKEND is None:
        _BACKEND = DataCheckBackend()
    return _BACKEND


def coze_available() -> bool:
    """端点已配置（或 mock 开启）即视为可用；实际可达性以 run() 结果为准。"""
    if os.environ.get(_MOCK_ENV, '').strip() == '1':
        return True
    return bool(os.environ.get(_ENDPOINT_ENV, '').strip())


def run_local(action: str, params: dict):
    """本地引擎直通（R1 降级 / 离线模式）：不经网络，直接调函数化分层。

    供云端不可用 / B 档保密数据场景使用——datasets 不出本机。
    """
    scripts_dir = str(Path(_HERE).parent / 'scripts')
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import dc_engine_api
    return dc_engine_api.run_envelope(
        {'skill': SKILL, 'action': action, 'params': params or {},
         'mode': 'run', 'entry_point': 'local'})


if __name__ == '__main__':
    # 最小自检：mock 信封 smoke
    backend = get_backend()
    result, meta = backend.run('ruleset_digest', {})
    print(json.dumps({'result': result, 'meta': {k: v for k, v in meta.items()
                                                 if k != 'data_boundary'}},
                     ensure_ascii=False, indent=2))
