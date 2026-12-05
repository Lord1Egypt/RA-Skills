#!/usr/bin/env python3
"""requests 的最小标准库替身。

预发应用机（LOCAL 执行）没有预装 requests，但 `_http.py` 只用到
`post` / `patch` / `raise_for_status` / 三个异常类型，用 urllib 即可等价实现。
技能包内不引入第三方依赖，避免每个执行环境都要 pip install。
"""

import json as _json
import socket
import urllib.error
import urllib.request


class HTTPError(Exception):
    """对应 requests.exceptions.HTTPError，保留 response 以便取状态码"""

    def __init__(self, response):
        self.response = response
        super().__init__("HTTP %s" % getattr(response, "status_code", "?"))


class ConnectionError(Exception):
    pass


class Timeout(Exception):
    pass


class _Exceptions:
    HTTPError = HTTPError
    ConnectionError = ConnectionError
    Timeout = Timeout


exceptions = _Exceptions()


class _Response:
    def __init__(self, status_code, text):
        self.status_code = status_code
        self.text = text

    @property
    def ok(self):
        return 200 <= self.status_code < 400

    def json(self):
        return _json.loads(self.text)

    def raise_for_status(self):
        if not self.ok:
            raise HTTPError(self)


def _request(method, url, headers=None, data=None, json_body=None, timeout=30):
    body = data
    hdrs = dict(headers or {})
    if json_body is not None:
        body = _json.dumps(json_body, ensure_ascii=False).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return _Response(resp.getcode(), resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return _Response(e.code, e.read().decode("utf-8", "replace"))
    except socket.timeout as e:
        raise Timeout(str(e))
    except urllib.error.URLError as e:
        if isinstance(getattr(e, "reason", None), socket.timeout):
            raise Timeout(str(e))
        raise ConnectionError(str(e))
    except OSError as e:
        raise ConnectionError(str(e))


def post(url, headers=None, data=None, json=None, timeout=30):
    return _request("POST", url, headers=headers, data=data, json_body=json, timeout=timeout)


def patch(url, headers=None, data=None, json=None, timeout=30):
    return _request("PATCH", url, headers=headers, data=data, json_body=json, timeout=timeout)
