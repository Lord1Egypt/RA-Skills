#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mcp_channel_base.py — 通用 MCP 平台通道（M2 · mod-v1.1.0）

由 profile 驱动，适配多 MCP 宿主（standard-mcp / codex / ima / workbuddy 等价 / 自定义）：
  transport  : stdio（子进程 JSON-RPC）| http（/jsonrpc）
  ensure     : 协议 initialize→initialized + profile.init.pre + tools/list 发现
  search     : direct_tool | capability_run → tools/call → 宽容归一
  health     : ensure 成功且发现到 search 工具
零依赖（stdlib）。**不 import platform_adapter**（避免循环）；workbuddy_channel 保留不动。
"""
import json
import queue
import re
import subprocess
import threading
import urllib.request

DEFAULT_TIMEOUT = 10.0
_CONTAINER_KEYS = ('results', 'data', 'web', 'items', 'hits', 'entries', 'list')


def _norm_hit(hit):
    if isinstance(hit, str):
        return {'url': hit, 'title': '', 'snippet': ''} if hit.startswith(('http://', 'https://')) else None
    if not isinstance(hit, dict):
        return None
    url = hit.get('url') or hit.get('link') or hit.get('href')
    if not url:
        return None
    return {'url': str(url),
            'title': str(hit.get('title') or hit.get('name') or '')[:200],
            'snippet': str(hit.get('snippet') or hit.get('summary') or hit.get('description')
                           or hit.get('excerpt') or '')[:400]}


def _normalize(raw, max_results):
    """宽容归一：content[0].text→json / 容器键 / 裸 list。"""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            return []
    out, seen = [], set()

    def push(items):
        for h in items or []:
            r = _norm_hit(h)
            if r and r['url'] not in seen:
                seen.add(r['url'])
                out.append(r)

    if isinstance(raw, dict):
        for k in _CONTAINER_KEYS:
            if isinstance(raw.get(k), list):
                push(raw[k])
                break
        if not out:
            for v in raw.values():
                if isinstance(v, list) and v and isinstance(v[0], (dict, str)):
                    push(v)
                    break
    elif isinstance(raw, list):
        push(raw)
    return out[:max_results]


class _StdioClient:
    """最小 MCP stdio 客户端（逐行 JSON-RPC 2.0）。"""

    def __init__(self, cmd: str, timeout: float):
        self._timeout = timeout
        self.proc = subprocess.Popen(cmd.split(), stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, bufsize=1)
        self._pending = {}
        self._nid = 0
        self._lock = threading.Lock()
        threading.Thread(target=self._read_loop, daemon=True).start()
        self.call('initialize', {'protocolVersion': '2024-11-05', 'capabilities': {},
                                 'clientInfo': {'name': 'infoseek-generic', 'version': '1.0.0'}})
        self.notify('notifications/initialized')

    def _read_loop(self):
        for line in self.proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            iid = msg.get('id')
            if iid is not None:
                q = self._pending.pop(iid, None)
                if q is not None:
                    q.put(msg)

    def notify(self, method: str, params: dict = None):
        try:
            self.proc.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': method,
                                              'params': params or {}}, ensure_ascii=False) + '\n')
            self.proc.stdin.flush()
        except Exception:
            pass

    def call(self, method: str, params: dict) -> dict:
        iid = None
        q = None
        with self._lock:
            self._nid += 1
            iid = self._nid
            q = queue.Queue()
            self._pending[iid] = q
            self.proc.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': iid, 'method': method,
                                              'params': params}, ensure_ascii=False) + '\n')
            self.proc.stdin.flush()
        try:
            msg = q.get(timeout=self._timeout)
        except queue.Empty:
            self._pending.pop(iid, None)
            raise TimeoutError(f'MCP {method} 超时 >{self._timeout}s')
        if 'error' in msg:
            raise RuntimeError(f'MCP {method} error: {msg["error"]}')
        return msg.get('result', {})

    def close(self):
        try:
            self.proc.terminate()
            self.proc.wait(timeout=3)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


class GenericMCPChannel:
    """profile 驱动的通用 MCP 通道（供 platform_adapter 以 (name,fn) 注册）。"""

    def __init__(self, profile: dict):
        self.profile = profile or {}
        self.name = self.profile.get('name') or 'MCP-Search'
        self.meta = {'name': self.name,
                     'provider': self.profile.get('provider', 'mcp'),
                     'cost': self.profile.get('cost', '$0')}
        if self.profile.get('simulated'):
            self.meta['capability'] = 'simulated'
        self._timeout = float(self.profile.get('timeout', DEFAULT_TIMEOUT))
        self._client = None
        self._lock = threading.RLock()
        self._ready = False
        self._search_tool = None

    # -- transport --
    def _transport(self):
        tr = self.profile.get('transport', {}) or {}
        if tr.get('type') == 'http':
            url = os_environ(tr.get('url_env')) or tr.get('url', '')
            return {'type': 'http', 'url': url, 'path': tr.get('path', '/jsonrpc')}
        cmd = os_environ(tr.get('cmd_env')) or tr.get('cmd', '')
        return {'type': 'stdio', 'cmd': cmd}

    def _call(self, method, params):
        tr = self._transport()
        is_notify = method.startswith('notifications/')
        if tr['type'] == 'http':
            if not tr['url']:
                raise RuntimeError('http 通道 url 未配置')
            payload = {'jsonrpc': '2.0', 'method': method, 'params': params}
            if not is_notify:
                payload['id'] = 1
            body = json.dumps(payload).encode()
            req = urllib.request.Request(f"{tr['url'].rstrip('/')}{tr['path']}", data=body,
                                         headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=self._timeout) as r:
                msg = json.loads(r.read().decode())
            if 'error' in msg:
                raise RuntimeError(f'HTTP {method} error: {msg["error"]}')
            return msg.get('result', {})
        with self._lock:
            if self._client is None:
                if not tr['cmd']:
                    raise RuntimeError('stdio 通道 cmd 未配置')
                self._client = _StdioClient(tr['cmd'], self._timeout)
                self._boot_done = True
            if is_notify:
                self._client.notify(method, params)
                return {}
            return self._client.call(method, params)

    def _tool_call(self, name, args):
        r = self._call('tools/call', {'name': name, 'arguments': args})
        text = ''
        for c in (r.get('content') or []):
            if c.get('type') == 'text':
                text = c.get('text', '')
        if not text:
            return {}
        try:
            return json.loads(text)
        except Exception:
            return {}

    def list_tools(self) -> list:
        """公开：拉取 tools/list（P4 发现入口用；不触发 search 初始化）。"""
        return self._list_tools()

    def _list_tools(self):
        return self._call('tools/list', {}).get('tools') or []

    def _match_tool(self, tools):
        m = (self.profile.get('discover') or {}).get('match') or {}
        name_re = m.get('name_regex')
        desc_kw = [str(k).lower() for k in (m.get('desc_any') or [])]
        cands = []
        for t in tools:
            nm = t.get('name', '')
            desc = (t.get('description') or '').lower()
            score = 0
            if name_re and re.search(name_re, nm, re.I):
                score += 10
            if any(k in desc for k in desc_kw):
                score += 5
            if any(k in nm.lower() for k in ('search', 'query', 'web')):
                score += 3
            sch = json.dumps(t.get('inputSchema') or {})
            if '"query"' in sch or '"q"' in sch:
                score += 2
            if score:
                cands.append((score, len(nm), nm))
        if not cands:
            return None
        cands.sort(key=lambda x: (-x[0], x[1]))
        return cands[0][2]

    def _arg_name(self, semantic):
        am = (self.profile.get('args') or {}).get(semantic)
        if isinstance(am, list):
            return am[0] if am else semantic
        return am or semantic

    def ensure(self):
        if self._ready:
            return True
        with self._lock:
            if self._ready:
                return True
            try:
                init = self.profile.get('init') or {}
                for step in (init.get('pre') or []):
                    try:
                        r = self._tool_call(step['tool'], step.get('args', {}))
                        sk = init.get('session_key')
                        if sk and r.get(sk):
                            self._session = r[sk]
                    except Exception:
                        return False
                tool = self._match_tool(self._list_tools())
                if not tool:
                    return False
                self._search_tool = tool
                self._ready = True
                return True
            except Exception:
                return False

    def search(self, query, max_results):
        if not self.ensure():
            raise RuntimeError('通道不可用（ensure 失败）')
        call = self.profile.get('call') or {'mode': 'direct_tool'}
        if call.get('mode') == 'capability_run':
            args = {call.get('cap_arg', 'capability'): call.get('capability', 'web_search'),
                    call.get('params_key', 'params'): {'query': query, 'max_results': max_results}}
            raw = self._tool_call(call.get('run_tool', 'run'), args)
        else:
            args = {self._arg_name('query'): query, self._arg_name('max_results'): max_results}
            raw = self._tool_call(self._search_tool, args)
        return _normalize(raw, max_results)

    def health(self):
        try:
            return self.ensure()
        except Exception:
            return False

    def close(self):
        with self._lock:
            if self._client is not None:
                try:
                    self._client.close()
                except Exception:
                    pass
                self._client = None
            self._ready = False
            self._search_tool = None


def os_environ(key):
    if not key:
        return ''
    import os
    return os.environ.get(key, '') or ''
