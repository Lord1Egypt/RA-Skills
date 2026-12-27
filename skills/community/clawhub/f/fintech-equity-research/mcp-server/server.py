#!/usr/bin/env python3
"""
Fintech Research MCP Server
100% free, self-hosted. Consolidates institutional-grade data into a single local MCP.
Data: yfinance (HK+US), HKEX, FRED, NewsAPI, RSS, SEC EDGAR.
"""
import os
import sys
import json

DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR)

from data_cache import Cache
from data_sources import UnifiedDataSource
from hkex_scraper import search_disclosures
from fred_client import get_series as fred_get_series
from news_client import get_news
from sec_client import search_filings
from fiscal_utils import fiscal_calendar_tool

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("ERROR: mcp package not installed. Run: pip install mcp", file=sys.stderr)
    sys.exit(1)

mcp = FastMCP("fintech-data")
cache = Cache(db_path=os.path.join(DIR, "cache.db"))
ds = UnifiedDataSource(cache)

# ---------------------------------------------------------------------------
# Input validation (zero-trust: never trust caller-supplied params)
# ---------------------------------------------------------------------------
import re

_TICKER_RE = re.compile(r"^[A-Za-z0-9.\-]{1,20}$")
_STOCK_CODE_RE = re.compile(r"^\d{1,6}$")
_ALLOWED_PERIODS = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}
_ALLOWED_INTERVALS = {"1d", "5d", "1wk", "1mo", "3mo"}
_ALLOWED_SOURCES = {"newsapi", "rss"}
_ALLOWED_ACTIONS = {"get", "list", "quarter_end", "fiscal_year"}
_READONLY_SQL = re.compile(r"^\s*(select|with|explain|pragma)\b", re.IGNORECASE)
_FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|vacuum|reindex)\b",
    re.IGNORECASE,
)


def _valid_ticker(t: str) -> bool:
    return isinstance(t, str) and bool(_TICKER_RE.match(t))


def _valid_stock_code(s: str) -> bool:
    return isinstance(s, str) and bool(_STOCK_CODE_RE.match(s))


def _clamp_limit(limit, lo=1, hi=50):
    try:
        return max(lo, min(hi, int(limit)))
    except (TypeError, ValueError):
        return lo


@mcp.tool()
def run_sql(query: str, params: list = None) -> dict:
    """Execute read-only SQL against cached data. Max 20 rows returned."""
    import sqlite3

    if not isinstance(query, str) or not query.strip():
        return {"error": "query must be a non-empty string", "rows": [], "row_count": 0}
    if _FORBIDDEN_SQL.search(query):
        return {"error": "write statements are not allowed (read-only tool)", "rows": [], "row_count": 0}
    if not _READONLY_SQL.match(query):
        return {"error": "only SELECT/WITH/EXPLAIN/PRAGMA statements allowed", "rows": [], "row_count": 0}
    if ";" in query.strip().rstrip(";"):
        return {"error": "multiple statements not allowed", "rows": [], "row_count": 0}
    try:
        conn = sqlite3.connect(os.path.join(DIR, "cache.db"))
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute(query, params or [])
        rows = c.fetchmany(20)
        columns = [d[0] for d in c.description] if c.description else []
        result = [{k: r[k] for k in columns} for r in rows]
        return {"columns": columns, "rows": result, "row_count": len(result)}
    except Exception as e:
        return {"error": str(e), "mock": True, "rows": [], "row_count": 0}


@mcp.tool()
def get_ticker_info(ticker: str) -> dict:
    """Get company fundamentals for a ticker. Supports .HK for HK equities."""
    if not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    return ds.get_ticker_info(ticker)


@mcp.tool()
def get_price_history(ticker: str, period: str = "1y", interval: str = "1d") -> dict:
    """Get OHLCV price history. Max 100 rows for token efficiency."""
    if not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    if period not in _ALLOWED_PERIODS:
        return {"error": f"period must be one of {sorted(_ALLOWED_PERIODS)}"}
    if interval not in _ALLOWED_INTERVALS:
        return {"error": f"interval must be one of {sorted(_ALLOWED_INTERVALS)}"}
    return ds.get_price_history(ticker, period, interval)


@mcp.tool()
def get_sec_filings(ticker: str, form_types: list = None, limit: int = 5) -> dict:
    """Search SEC EDGAR filings. US equities only."""
    if not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    return search_filings(ticker, form_types, _clamp_limit(limit))


@mcp.tool()
def get_hkex_disclosures(
    stock_code: str, category: str = "announcements", since: str = None, limit: int = 5
) -> dict:
    """Search HKEX disclosure announcements. Free public access."""
    if not _valid_stock_code(stock_code):
        return {"error": "stock_code must be 1-6 digits, e.g. '0700'"}
    return search_disclosures(stock_code, category, since, _clamp_limit(limit))


@mcp.tool()
def get_macro_data(series_id: str, start_date: str = None) -> dict:
    """Get FRED macroeconomic data. Free official API."""
    if not isinstance(series_id, str) or not re.match(r"^[A-Z0-9_]{2,30}$", series_id):
        return {"error": "invalid FRED series id format"}
    return fred_get_series(series_id, start_date)


@mcp.tool()
def get_news_signals(query: str, source: str = "newsapi", limit: int = 5) -> dict:
    """Get news with sentiment analysis. Free tier."""
    if not isinstance(query, str) or not (1 <= len(query) <= 200):
        return {"error": "query must be a string of 1-200 chars"}
    if source not in _ALLOWED_SOURCES:
        return {"error": f"source must be one of {sorted(_ALLOWED_SOURCES)}"}
    return get_news(query, source, _clamp_limit(limit))


@mcp.tool()
def fiscal_calendar(
    action: str, ticker: str = None, fiscal_year: int = None, quarter: int = None
) -> dict:
    """Fiscal calendar utility."""
    if action not in _ALLOWED_ACTIONS:
        return {"error": f"action must be one of {sorted(_ALLOWED_ACTIONS)}"}
    if ticker is not None and not _valid_ticker(ticker):
        return {"error": "invalid ticker format"}
    if fiscal_year is not None and not (2000 <= int(fiscal_year) <= 2100):
        return {"error": "fiscal_year out of range"}
    if quarter is not None and quarter not in (1, 2, 3, 4):
        return {"error": "quarter must be 1-4"}
    return fiscal_calendar_tool(action, ticker, fiscal_year, quarter)


@mcp.tool()
def batch_ticker_info(tickers: list) -> dict:
    """Batch query up to 10 tickers. Token-optimized."""
    if not isinstance(tickers, list) or not tickers:
        return {"error": "tickers must be a non-empty list"}
    clean = [t for t in tickers[:10] if _valid_ticker(t)]
    if not clean:
        return {"error": "no valid tickers provided"}
    results = []
    for t in clean:
        results.append(ds.get_ticker_info(t))
    return {"results": results, "count": len(results)}


@mcp.tool()
def get_ah_spread(h_ticker: str) -> dict:
    """Calculate A-H share premium/discount. Requires .HK ticker."""
    if not _valid_ticker(h_ticker):
        return {"error": "invalid ticker format"}
    return ds.get_ah_spread(h_ticker)


if __name__ == "__main__":
    mcp.run(transport="stdio")
