"""What the scripts of these skills share: one paid call, asked safely. Python 3.9+, standard library only.

Every request is written down with its number and its top price before it is sent. Run again after a stop and what
already came back is read from disk, and what was under way is asked for again under the same number, so nothing is
paid for twice. An answer is good for a day: the same command a week later asks afresh. The key goes to
api.dataxapi.com and nowhere else, and is never printed.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import signal
import sqlite3
import sys
import threading
import time
import uuid
from decimal import ROUND_CEILING, Decimal
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = "https://api.dataxapi.com/v1/"
DAY = 23 * 3600  # a request sent again under its number within 24 hours is never charged twice; an hour to spare
ACCOUNT = {"unauthorized", "forbidden", "insufficient_balance", "max_price_exceeded", "account_suspended", "key_scope_denied",
           "key_budget_exceeded", "run_budget_exceeded", "cost_cap_exceeded", "uncharged_cost_limit"}  # the next call would fail alike
FINAL = {"not_found", "invalid_params", "request_not_served"}  # asked again, the answer is the same
BUSY = {"rate_limited", "overloaded"}
PATIENCE = 300  # seconds a call may be told to wait before it is left for the next run
CHINESE = False


def say(en, zh):
    return zh if CHINESE else en


def speak(lang):
    """en, zh, or None: the language of this computer."""
    global CHINESE
    CHINESE = (lang or os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower().startswith("zh")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(line_buffering=True, errors="replace")


class Stop(Exception):
    """The whole run stops: the key, the balance, the network, the spending limit."""


class Missed(Exception):
    """This one did not come back this time; run the same command again for it."""


def run(main):
    """Runs a script. Stopped by hand or by a time limit, it says so; what came back is kept."""
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        code = main()
    except KeyboardInterrupt:
        print(say("Stopped. Run the same command again to go on; nothing is paid for twice.", "停下了。用同一条命令再跑，会接着来，不会重复扣钱。"), file=sys.stderr)
        code = 130
    sys.exit(code)


def usd(amount):
    text = f"{Decimal(amount):.6f}".rstrip("0")
    whole, _, part = text.partition(".")
    return f"${whole}.{part.ljust(2, '0')}"


def up(amount):
    """Rounded up to a cent: what to pass to --max-spend."""
    return Decimal(amount).quantize(Decimal("0.01"), ROUND_CEILING)


class Store:
    """<out>/.progress.sqlite3: what was asked in the last day, what it answered and what it cost."""

    def __init__(self, folder, cap):
        folder.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(folder / ".progress.sqlite3", check_same_thread=False, isolation_level=None)
        self.db.execute("create table if not exists asked(request text primary key, token text, sent real, cost text, answer text)")
        self.db.execute("delete from asked where sent < ?", (time.time() - DAY,))
        self.cap, self.turn, self.flying = Decimal(cap), threading.Condition(), set()

    def total(self):
        """Spent in this folder in the last day, with the top price of whatever is still unanswered."""
        with self.turn:
            return sum((Decimal(cost) for cost, in self.db.execute("select cost from asked")), Decimal(0))

    def cost(self, requests):
        with self.turn:
            costs = dict(self.db.execute("select request, cost from asked"))
        return sum((Decimal(costs.get(request, 0)) for request in requests), Decimal(0))

    def answer(self, request):
        with self.turn:
            row = self.db.execute("select answer from asked where request=? and answer is not null", (request,)).fetchone()
        return json.loads(row[0]) if row else None

    def begin(self, request, price):
        """Holds the top price and gives the request's number. Short of the limit, waits for what is under way to settle."""
        with self.turn:
            while True:
                old = self.db.execute("select token, sent, cost from asked where request=?", (request,)).fetchone()
                held = Decimal(old[2]) if old else Decimal(0)
                if self.total() - held + price <= self.cap:
                    break
                if not self.flying:
                    raise Stop(say(f"the spending limit of {usd(self.cap)} is reached; raise it with --max-spend", f"到花费上限 {usd(self.cap)} 了，要接着查就调高 --max-spend"))
                self.turn.wait()
            token = old[0] if old else str(uuid.uuid4())
            self.db.execute("insert or replace into asked values(?,?,?,?,null)", (request, token, old[1] if old else time.time(), str(max(price, held))))
            self.flying.add(request)
            return token

    def settle(self, request, cost=None, answer=None):
        """Answered: kept, with what it cost. No answer and surely not charged: what was held is let go."""
        with self.turn:
            if answer is None:
                self.db.execute("delete from asked where request=?", (request,))
            else:
                self.db.execute("update asked set cost=?, answer=? where request=?", (str(cost), json.dumps(answer, ensure_ascii=False), request))
            self.flying.discard(request)
            self.turn.notify_all()

    def park(self, request):
        """Not known whether it was charged: held at its top price, and asked again under the same number next time."""
        with self.turn:
            self.flying.discard(request)
            self.turn.notify_all()


class Stay(HTTPRedirectHandler):
    """No redirects: urllib would carry the key to another host."""

    def redirect_request(self, *_):
        return None


OPENER = build_opener(Stay)


def http(path, key=None, source="", headers=None, body=None, timeout=120):
    """One request. A broken line or half an answer is no answer."""
    ask = Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                  headers={"User-Agent": source, "X-Source": source, **({"Content-Type": "application/json"} if body is not None else {}),
                           **({"Authorization": f"Bearer {key}"} if key else {}), **(headers or {})})
    try:
        try:
            with OPENER.open(ask, timeout=timeout) as reply:
                got = json.load(reply)
        except HTTPError as error:
            with error:
                got = json.load(error)
        return got if isinstance(got, dict) and "code" in got else {"code": "no_answer"}
    except (OSError, HTTPException, ValueError):
        return {"code": "no_answer"}


class Api:
    def __init__(self, key, store, source):
        self.key, self.store, self.source, self.prices, self.spent, self.silent = key, store, source, {}, Decimal(0), 0
        self.lock, self.balance = threading.Lock(), None
        self.lanes, self.room, self.apart, self.next, self.jobs = 2, threading.Semaphore(2), 1.0, 0.0, 0

    def account(self):
        """What the account has left and how fast it may ask, read free. Not told, a new account's limits are kept to."""
        got = http("account", self.key, self.source, timeout=40)
        if got["code"] in ACCOUNT:
            raise Stop(self.words(got))
        data = got.get("data") or {}
        rate = data.get("rate") or {}
        self.balance = Decimal(data["balance"]) if data.get("balance") is not None else None
        self.lanes = max(1, int(rate.get("concurrent") or 2))
        self.room, self.apart = threading.Semaphore(self.lanes), 60 / max(1, int(rate.get("per_minute") or 60))
        return self.balance

    def words(self, got):
        return (got.get("message_zh" if CHINESE else "message") or got["code"]) + (f" {got['top_up_url']}" if got.get("top_up_url") else "")

    def send(self, path, room=False, **more):
        """One request with the key, no sooner after the last one than the account allows; `room`: one of those it may have under way."""
        def go():
            with self.lock:
                now = time.monotonic()
                self.next = max(now, self.next) + self.apart
                nap = self.next - self.apart - now
            if nap > 0:
                time.sleep(nap)
            return http(path, self.key, self.source, **more)
        if not room:
            return go()
        with self.room:
            return go()

    def price(self, endpoint):
        """The most one call can cost today, read from the catalog: free, no key."""
        if endpoint not in self.prices:
            for attempt in range(3):
                got = http(f"catalog/capabilities/{endpoint}", source=self.source, timeout=40)
                try:
                    self.prices[endpoint] = Decimal(got["data"]["capability"]["pricing"]["max_charge"])
                    break
                except (KeyError, TypeError):
                    time.sleep(attempt + 1)
            else:
                raise Stop(say("could not read today's prices; try again shortly", "读不到今天的价格，过一会儿再试"))
        return self.prices[endpoint]

    def known(self, endpoint, params):
        return self.store.answer(json.dumps([endpoint, params], sort_keys=True)) if self.store else None

    def ask(self, endpoint, params, slim=None):
        """One answer: {"code": "ok", "item" or "items", "fetched_at"}, or a final "not_found" and the like with its message."""
        request = json.dumps([endpoint, params], sort_keys=True)
        saved = self.store.answer(request)
        if saved:
            return saved
        price = self.price(endpoint)
        lists = any(isinstance(value, list) for value in params.values())
        path = endpoint.replace(".", "/")
        tries, busy = 0, None
        while True:
            token = self.store.begin(request, price)
            head = {"Idempotency-Key": token, "X-Max-Price": str(price)}
            got = self.send(path, room=True, headers=head, body=params) if lists else self.send(f"{path}?{urlencode(params)}", room=True, headers=head)
            wait = self.settle(request, token, price, got, slim)
            if isinstance(wait, dict):
                return wait
            if got["code"] in BUSY:  # its turn comes: waited for by the clock, not by the number of tries
                busy = busy or time.monotonic()
                if time.monotonic() - busy + wait > PATIENCE:
                    self.miss(got)
            else:
                busy, tries = None, tries + 1
                if tries >= (2 if got.get("retry") == "once" else 3) or wait > 90 or got.get("retry") in ("no", "after_fix"):
                    self.miss(got)
            time.sleep(wait + (hash(request) % 10) / 10)

    def settle(self, request, token, price, got, slim=None):
        """What one reply comes to: the answer kept, or how many seconds to wait before asking again."""
        code = got["code"]
        if code == "ok":
            cost = Decimal(str((got["meta"].get("billing") or {}).get("amount") or 0))
            if got["meta"].get("replayed"):  # the first answer was lost on the way: what that one cost is looked up, free
                past = self.send(f"calls?{urlencode({'idempotency_key': token})}", timeout=40)
                cost = Decimal(str((past.get("data") or {}).get("charged") or price))
            data = got.get("data") or {}
            answer = {"code": "ok", "fetched_at": got["meta"].get("fetched_at"), **({"item": data["item"]} if data.get("item") else {"items": data.get("items") or []})}
            if slim:
                answer = {**answer, **slim(answer)}
            return self.keep(request, cost, answer)
        if code in FINAL:
            return self.keep(request, Decimal(str(got.get("amount") or 0)) if got.get("charged") else Decimal(0),
                             {"code": code, "message": got.get("message"), "message_zh": got.get("message_zh"), "problems": got.get("problems")})
        clear = got.get("charged") is False and got.get("retry") != "same_key"
        self.store.settle(request) if clear else self.store.park(request)
        if code in ACCOUNT:
            raise Stop(self.words(got))
        return min(float(got.get("retry_after_seconds") or 3), 100)

    def keep(self, request, cost, answer):
        self.store.settle(request, cost, answer)
        with self.lock:
            self.spent, self.silent = self.spent + cost, 0
        return answer

    def miss(self, got):
        with self.lock:
            self.silent += 1
            if self.silent >= 8:
                raise Stop(say("eight in a row did not come back; run the same command again in a while", "连着 8 次没取到，先停下，过一会儿用同一条命令再跑"))
        raise Missed(say("no complete answer", "没等到完整的回答") if got["code"] == "no_answer" else got.get("message_zh" if CHINESE else "message") or got["code"])

    def ask_job(self, endpoint, params, patience=240):
        """An AI answer, which takes a while to write: quoted free, bought once under its number, then read until it is there."""
        request = json.dumps([endpoint, params], sort_keys=True)
        saved = self.store.answer(request)
        if saved:
            return saved
        price = self.price(endpoint)
        token = self.store.begin(request, price)
        tell, call, job = self.words, self.send, None
        found = call(f"jobs?{urlencode({'idempotency_key': token})}", timeout=40)
        job = (found.get("data") or {}).get("job_id") if found["code"] == "ok" else None
        began, faults = time.monotonic(), 0
        while not job:
            quoted = call("jobs/quote", body={"items": [{"capability": endpoint, "params": params}]})
            if quoted["code"] != "ok":
                got = quoted
            elif Decimal(quoted["data"]["total_max_charge"]) > price:
                self.store.settle(request)
                raise Stop(say("the price went up since it was shown; run it again to see the new one", "价格比刚才报的高了，重跑一次看新报价"))
            else:
                got = call(quoted["data"]["submit"]["path"].split("/v1/", 1)[-1], headers={"Idempotency-Key": token, "X-Max-Price": quoted["data"]["total_max_charge"]},
                           body={"quote_ref": quoted["data"]["quote_ref"]})
                job = (got.get("data") or {}).get("job_id")
            if not job:
                if got["code"] in ACCOUNT:
                    self.store.settle(request) if got.get("charged") is False else self.store.park(request)
                    raise Stop(tell(got))
                if got.get("retry") in ("no", "after_fix"):
                    self.store.settle(request)
                    raise Missed(tell(got))
                faults += got["code"] not in BUSY
                if faults >= 4 or time.monotonic() - began > PATIENCE:
                    self.store.park(request)
                    self.miss({"code": "no_answer"})
                time.sleep(min(float(got.get("retry_after_seconds") or 4), 30))
        with self.lock:
            self.jobs += 1
        try:
            return self.collect(request, job, patience)
        finally:
            with self.lock:
                self.jobs -= 1

    def collect(self, request, job, patience):
        """The answer of one bought question, read until it is there: the more of them wait, the further apart each is read."""
        call = self.send
        until = time.monotonic() + patience
        while time.monotonic() < until:
            time.sleep(max(4, 3 * self.jobs * self.apart))
            state = call(f"jobs/{job}", timeout=40)
            data = state.get("data") or {}
            if state["code"] == "ok" and data.get("status") not in ("queued", "running", "pending", "processing"):
                part = data["items"][0]
                cost = Decimal(str(part.get("charged") or 0))
                if part["status"] != "delivered":
                    self.store.settle(request) if not cost else self.store.park(request)
                    raise Missed(say("no answer came this time", "这次没答完"))
                result = call(f"calls/{part['request_id']}/result?view=full", timeout=60)
                if result["code"] == "ok":
                    return self.keep(request, cost, {"code": "ok", "item": result["data"]["item"], "fetched_at": (result.get("meta") or {}).get("fetched_at")})
        self.store.park(request)
        raise Missed(say("still being written; run the same command again to collect it, at no further cost", "还在写，过一会儿用同一条命令再跑来取，不会重复扣钱"))


def find_key(here):
    """The environment, then .env in the working folder or beside the script, then the DataXAPI command line's own login."""
    if os.environ.get("DATAXAPI_API_KEY", "").strip():
        return os.environ["DATAXAPI_API_KEY"].strip()
    for file in (Path(".env"), here / ".env"):
        if file.exists():
            found = re.search(r"^\s*(?:export\s+)?DATAXAPI_API_KEY\s*=\s*[\"']?([^\s\"'#]+)", file.read_text("utf-8-sig"), re.M)
            if found:
                return found[1]
    try:
        login = Path(os.environ.get("DATAXAPI_CONFIG") or Path.home() / ".config" / "dataxapi" / "config.json")
        return str(json.loads(login.read_text("utf-8")).get("api_key") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def no_key(source):
    print(say(f"No key found, so nothing was asked and nothing was spent. Get one (free trial, no card): https://dataxapi.com/signin/?button={source}\n"
              "Put it in a file named .env in this folder, as DATAXAPI_API_KEY=your key, and run the same command.\n"
              "What comes out looks like this: https://github.com/data-x-api/seo-research-skills/tree/main/examples",
              f"没找到 Key，什么都没查，也没花钱。去领一把（免费试用，不用绑卡）：https://dataxapi.com/zh/signin/?button={source}\n"
              "在这个文件夹里建一个 .env 文件，写一行 DATAXAPI_API_KEY=你的Key，再跑同一条命令。\n"
              "跑出来是什么样：https://github.com/data-x-api/seo-research-skills/tree/main/examples"))


# ---------- which site ----------

DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")


def read_site(text):
    """A domain or any address on a site -> its domain, without www. None: not one."""
    text = re.sub(r"[\u200b-\u200d\u2060\ufeff]", "", str(text)).strip().strip("\"'<>")
    link = re.search(r"https?://[^\s\"'<>，。、；]+", text, re.I)
    host = re.sub(r"^https?://", "", link[0] if link else text, flags=re.I)
    host = re.split(r"[/?#:]", host)[0].rstrip(".").lower()
    host = re.sub(r"^www\.(?=[^.]+\.)", "", host)
    return host if len(host) <= 253 and DOMAIN.fullmatch(host) else None


# ---------- files ----------

def safe(value):
    """Text a spreadsheet would run as a formula gets an apostrophe in front."""
    return "'" + value if isinstance(value, str) and re.match(r"\s*(?![+-]\d+(\.\d+)?%?$)[=+\-@＝＋－＠]", value) else value


def write(path, text, encoding="utf-8"):
    draft = path.with_name(path.name + ".tmp")
    with draft.open("w", encoding=encoding, newline="") as file:
        file.write(text)
    draft.replace(path)


def write_csv(path, rows):
    """With a BOM, so Excel opens it with every language intact."""
    out = io.StringIO()
    csv.writer(out).writerows([[safe("" if cell is None else cell) for cell in row] for row in rows])
    write(path, out.getvalue(), "utf-8-sig")


def table(rows, right=()):
    """Rows, the first of them the head, as a Markdown table."""
    cells = [["" if cell is None else str(cell).replace("|", "\\|").replace("\n", " ") for cell in row] for row in rows]
    rule = ["---:" if n in right else "---" for n in range(len(cells[0]))]
    return "\n".join("| " + " | ".join(row) + " |" for row in [cells[0], rule, *cells[1:]])


def share(value):
    if value is None:
        return ""
    return "<0.1%" if 0 < value < 0.001 else f"{value * 100:.1f}%"


def short(number):
    """12,345,678 -> 12.3M, or 1,235 万."""
    if number is None:
        return ""
    if CHINESE:
        return f"{number / 1e8:.2f} 亿" if number >= 1e8 else f"{number / 1e4:,.0f} 万" if number >= 1e6 else f"{number / 1e4:.1f} 万" if number >= 1e4 else f"{number:,.0f}"
    return f"{number / 1e9:.2f}B" if number >= 1e9 else f"{number / 1e6:.1f}M" if number >= 1e6 else f"{number / 1e3:.1f}K" if number >= 1e4 else f"{number:,.0f}"
