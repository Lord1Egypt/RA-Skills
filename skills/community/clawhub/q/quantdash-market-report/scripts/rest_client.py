"""Read-only QuantDash REST adapter for the shared market-report collector."""

from contextlib import contextmanager
from http.client import HTTPSConnection
import json
from types import SimpleNamespace
from urllib.parse import urlencode


class MarketDataError(Exception):
    """Expose a safe message and optional HTTP status, never the response body."""

    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


@contextmanager
def rest_client(key):
    # Keep one TLS connection per run. No redirects, retries or alternative hosts.
    conn = HTTPSConnection("api.quantdash.net", timeout=25)

    def get(path, expected, **params):
        conn.request(
            "GET", path + "?" + urlencode(params),
            headers={"X-API-Key": key, "Accept": "application/json"},
        )
        with conn.getresponse() as response:
            if response.status != 200:
                raise MarketDataError(
                    f"QuantDash HTTP {response.status}，已停止请求。请核对授权、额度和网络。",
                    response.status,
                )
            try:
                result = json.load(response)
            except ValueError:
                raise MarketDataError("QuantDash 返回的数据无法解析。") from None
        data = result.get("data") if isinstance(result, dict) else None
        if not isinstance(data, expected):
            raise MarketDataError("QuantDash 响应缺少预期的 data 字段或类型不符。")
        return data

    # Match the SDK's raw data interface. collect() owns batching and throttling.
    def quotes(*, universes):
        return get("/v1/quotes", list, universes=universes)

    def instruments(symbols):
        return get("/v1/instruments", list, symbols=",".join(symbols))

    def klines(symbols, *, max_workers, **params):
        return get("/v1/klines/batch", dict, symbols=",".join(symbols), **params)

    try:
        yield SimpleNamespace(
            quotes=SimpleNamespace(get=quotes),
            instruments=SimpleNamespace(get=instruments),
            klines=SimpleNamespace(batch=klines),
        )
    finally:
        conn.close()
