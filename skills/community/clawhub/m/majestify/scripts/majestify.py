"""Read-only Majestify asset metrics. Python 3.10+, standard library only."""
import argparse
from datetime import date, datetime, timedelta, timezone
import http.client
import ipaddress
import json
import math
import re
import socket
import ssl
import sys
from urllib.parse import urlencode

HOST = "majestify.ai"
ROOT = "/_/backend/api"
BASE = "https://" + HOST + ROOT
COIN = re.compile(r"[a-z0-9][a-z0-9-]{0,95}")
FIELDS = ("averageDailyReturn", "annualizedReturn", "compoundedReturn",
          "standardDeviation", "sharpeRatio", "sortinoRatio", "var95", "cvar95",
          "cornishFisherVar95", "skewness", "kurtosis", "semiDeviation",
          "maxDrawdown", "calmarRatio")
MAX_BYTES = 2_000_000


class Unavailable(Exception):
    pass


def safe_address(value):
    ip = ipaddress.ip_address(value)
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip.is_site_local:
            return False
        if ip in ipaddress.ip_network("64:ff9b::/96") or ip in ipaddress.ip_network("64:ff9b:1::/48"):
            return False
    return ip.is_global and not ip.is_multicast and not ip.is_reserved and not ip.is_link_local


class PublicHTTPS(http.client.HTTPSConnection):
    """Connect to a checked numeric address. Keep the original TLS name."""
    def __init__(self):
        super().__init__(HOST, 443, timeout=15, context=ssl.create_default_context())

    def connect(self):
        addresses = socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM)
        if not addresses or not all(safe_address(a[4][0]) for a in addresses):
            raise Unavailable("destination rejected")
        for family, kind, proto, _, address in addresses:
            raw = socket.socket(family, kind, proto)
            raw.settimeout(self.timeout)
            try:
                raw.connect(address)
            except OSError:
                raw.close()
                continue
            try:
                self.sock = self._context.wrap_socket(raw, server_hostname=HOST)
            except BaseException:
                raw.close()
                raise
            return
        raise Unavailable("connection unavailable")


def endpoint(coin=None, days=365):
    if coin is None:
        return "/coins"
    if not isinstance(coin, str) or not COIN.fullmatch(coin):
        raise ValueError("invalid asset")
    if type(days) is not int or not 1 <= days <= 1825:
        raise ValueError("invalid period")
    return "/metrics/" + coin + "?" + urlencode({"days": days})


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def reject_constant(_):
    raise ValueError("invalid JSON number")


def fetch(coin=None, days=365):
    path = endpoint(coin, days)
    conn = PublicHTTPS()
    try:
        conn.request("GET", ROOT + path, headers={"Accept": "application/json",
                                                "User-Agent": "Majestify/2.0.1"})
        reply = conn.getresponse()
        if reply.status != 200:
            wait = reply.getheader("Retry-After", "")
            note = f" (retry after {wait}s)" if reply.status == 429 and re.fullmatch(r"[0-9]{1,8}", wait) else ""
            raise Unavailable(f"HTTP {reply.status}" + note)
        if reply.headers.get_content_type() != "application/json":
            raise Unavailable("unexpected response type")
        raw = reply.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise Unavailable("response too large")
        return json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (OSError, http.client.HTTPException, ValueError, RecursionError) as exc:
        raise Unavailable("network or JSON error") from exc
    finally:
        conn.close()


# Keep service-authored prose out of the agent's context.
PRICE_SOURCES = ("CoinGecko API", "CoinGecko API UTC daily close",
                 "Binance.US spot daily klines")
RATE_SOURCES = ("FRED DGS3MO", "FRED DGS3MO public CSV",
                "U.S. Treasury Daily Treasury Par Yield Curve Rates (3-month CMT)")


def price_source(value):
    if isinstance(value, str) and len(value) <= 160:
        providers = value.split(", ")
        if (len(providers) <= len(PRICE_SOURCES) and
                len(set(providers)) == len(providers) and
                all(p in PRICE_SOURCES for p in providers)):
            return ", ".join(p for p in PRICE_SOURCES if p in providers)
    raise Unavailable("unknown or missing price source")


def utc_now():
    return datetime.now(timezone.utc)


def calculation_time(value, received):
    try:
        if not isinstance(value, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", value):
            raise ValueError
        instant = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise Unavailable("missing or invalid calculation time") from None
    if instant - received > timedelta(minutes=5):
        raise Unavailable("calculation time is in the future")
    return instant


def source_notes(doc, source):
    notes = doc.get("source_limitations")
    limits = []
    if "Binance.US spot daily klines" in source:
        limits.append("Binance.US fallback uses USDT as a USD proxy. Its value can differ from USD.")
    if not isinstance(notes, list):
        limits.append("Source limitations were not provided in the expected format.")
    elif notes:
        limits.append(f"Service reported {len(notes)} source limitation(s). Free text withheld.")
    return limits


def number(value):
    if type(value) not in (int, float) or not -1e100 < value < 1e100 or not math.isfinite(value):
        return None
    return value


def normalize(doc, coin, days):
    if not isinstance(doc, dict) or doc.get("coin_id") != coin:
        raise Unavailable("asset identity missing or mismatched")
    if type(doc.get("period_days")) is not int or doc["period_days"] != days:
        raise Unavailable("period missing or mismatched")
    raw = doc.get("metrics")
    if not isinstance(raw, dict):
        raise Unavailable("nested metrics unavailable")
    source = price_source(doc.get("data_source"))
    received = utc_now()
    instant = calculation_time(doc.get("computed_at"), received)
    stamp = instant.isoformat().replace("+00:00", "Z")
    limits = source_notes(doc, source)
    stale = received - instant > timedelta(hours=24)
    if stale:
        limits.append("Calculation is older than 24 hours. Recheck before comparing.")
    points = doc.get("data_points")
    if type(points) is not int or points < 0 or points > 1_000_000:
        points = None
        limits.append("Observation count unavailable.")
    elif points < 2:
        raise Unavailable("insufficient observations")
    elif points < days:
        limits.append(f"{points} price observations for a {days}-day request.")

    metrics = {key: number(raw.get(key)) for key in FIELDS}
    for key in ("standardDeviation", "semiDeviation"):
        if metrics[key] is not None and metrics[key] < 0:
            metrics[key] = None
    for key in ("compoundedReturn", "annualizedReturn", "averageDailyReturn"):
        if metrics[key] is not None and metrics[key] < -1:
            metrics[key] = None
    for key in ("var95", "cvar95"):
        if metrics[key] is not None and not 0 <= metrics[key] <= 1:
            metrics[key] = None
            limits.append(f"{key} outside the daily spot loss range was withheld.")
    dd = metrics["maxDrawdown"]
    if dd is not None and not 0 <= dd <= 1:
        metrics["maxDrawdown"] = None
    if metrics["var95"] is not None and metrics["cvar95"] is not None and metrics["cvar95"] < metrics["var95"]:
        metrics["cvar95"] = metrics["var95"] = None
        limits.append("Inconsistent tail losses withheld.")
    for scale, ratio in (("standardDeviation", "sharpeRatio"),
                         ("semiDeviation", "sortinoRatio"), ("maxDrawdown", "calmarRatio")):
        if not metrics[scale] or metrics["annualizedReturn"] is None:
            metrics[ratio] = None
    rate = doc.get("risk_free_rate_context")
    rate = rate if isinstance(rate, dict) else {}
    raw_source = doc.get("risk_free_rate_source")
    rate_source = raw_source if raw_source in RATE_SOURCES else None
    try:
        observed = date.fromisoformat(rate.get("observation_date", ""))
        if observed > min(instant.date(), received.date()):
            observed = None
    except (TypeError, ValueError, OverflowError):
        observed = None
    indicative = (not rate_source or rate.get("source") != rate_source or
                  rate.get("stale") is not False or rate.get("attested") is not True or
                  number(rate.get("rate")) is None or observed is None or stale or
                  bool(rate.get("limitations")))
    if indicative:
        limits.append("Sharpe and Sortino are indicative. Rate evidence is stale or incomplete.")
    missing = [k for k, v in metrics.items() if v is None]
    if len(missing) == len(metrics):
        raise Unavailable("no usable metrics")
    return {"status": "partial" if missing or limits else "ok", "metrics": metrics,
            "missing": missing, "source": source, "computed_at": stamp, "data_points": points,
            "risk_free_rate_source": rate_source, "rate_observed": observed.isoformat() if observed else None,
            "rate_indicative": indicative, "limitations": limits}


def analyze(coins, days, request=fetch):
    if not 1 <= len(coins) <= 10 or any(not isinstance(x, str) or not COIN.fullmatch(x) for x in coins):
        raise ValueError("use 1–10 lowercase asset IDs")
    endpoint(coins[0], days)
    ids = list(dict.fromkeys(coins))
    results = []
    requests = 1
    successful = 0
    stop = None
    try:
        catalog = request()
        if not isinstance(catalog, list):
            raise Unavailable("asset catalog unavailable")
        supported = {x["id"] for x in catalog if isinstance(x, dict)
                     and isinstance(x.get("id"), str) and COIN.fullmatch(x["id"])}
        if not supported:
            raise Unavailable("empty asset catalog")
        successful += 1
    except Unavailable as exc:
        stop = str(exc)
    for coin in ids:
        row = {"coin_id": coin, "period_days": days, "endpoint": BASE + endpoint(coin, days)}
        try:
            if stop:
                raise Unavailable("no request made for this asset: " + stop)
            if coin not in supported:
                raise Unavailable("ID absent from supported catalog")
            requests += 1
            row.update(normalize(request(coin, days), coin, days))
            successful += 1
        except Unavailable as exc:
            row.update(status="unavailable", metrics=None, limitations=[str(exc)])
            if str(exc).startswith(("HTTP 429", "HTTP 402", "HTTP 403", "HTTP 401")):
                stop = str(exc)
        results.append(row)
    counts = {s: sum(r["status"] == s for r in results) for s in ("ok", "partial", "unavailable")}
    counts["requests"] = requests
    counts["successful_requests"] = successful
    return {"results": results, "counts": counts, "catalog": BASE + "/coins",
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "notice": "Historical research only. Rates, returns and losses use fractions; ratios are unitless."}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("invalid arguments")


def main(args):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--coins", nargs="+", required=True, help="Public coin IDs from /api/coins")
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--json", action="store_true", help="Write one JSON object to stdout")
    try:
        options = parser.parse_args(args)
        report = analyze(options.coins, options.days)
    except ValueError:
        error = "Expected --coins with 1–10 public IDs, optional --days 1–1825 and --json."
        print(json.dumps({"status": "invalid", "error": error}) if "--json" in args else error)
        return 2
    if options.json:
        print(json.dumps(report, allow_nan=False, ensure_ascii=True))
    else:
        print(report["notice"], "Retrieved", report["retrieved_at"])
        for r in report["results"]:
            print(r["coin_id"], r["period_days"], "days", r["status"], r["endpoint"])
            if r["metrics"]:
                print("Source", r["source"], "computed", r["computed_at"], "observations", r["data_points"])
                print("Rate", r["risk_free_rate_source"], r["rate_observed"])
                for k, v in r["metrics"].items():
                    print(" ", k, "unavailable" if v is None else f"{v:.6g}")
            for note in r["limitations"]:
                print("  -", note)
        print("This run", report["counts"])
    return 1 if report["counts"]["unavailable"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
