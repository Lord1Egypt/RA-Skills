#!/usr/bin/env python3
"""flight-fare-watch — scan one route over a date window and report the cheapest fares.

One invocation is one scan. The script prints a report and appends observations to a
JSONL history. It keeps no state of its own and it never schedules itself.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

IATA_RE = re.compile(r"^[A-Z]{3}$")
ISO_DUR_RE = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?$")

CABINS = ("economy", "premium-economy", "business", "first")
DUFFEL_CABIN = {
    "economy": "economy",
    "premium-economy": "premium_economy",
    "business": "business",
    "first": "first",
}

# Airline names that do not resolve from a two letter code. Keys are lower case.
# Airline name aliases live in reference/airlines.json, so the code and the design
# doc read one source. A missing file leaves the table empty, and name fragments
# still match on their own.
ALIAS_PATH = Path(__file__).resolve().parent.parent / "reference" / "airlines.json"


def _load_aliases() -> dict[str, str]:
    try:
        data = json.loads(ALIAS_PATH.read_text())
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in data.items()}


AIRLINE_ALIASES = _load_aliases()

EXIT_OK, EXIT_PARTIAL, EXIT_NOTHING, EXIT_INPUT = 0, 2, 3, 4


class InputError(Exception):
    """Bad command line input. Exit code 4."""


class AdapterUnavailable(Exception):
    """Adapter cannot run: missing dependency, token, or proxy."""


class FetchFailed(Exception):
    """Adapter ran but this date could not be retrieved."""


# --------------------------------------------------------------------------- model


@dataclass
class Leg:
    origin: str
    destination: str
    depart: str
    arrive: str
    carrier: str = ""
    flight_number: str = ""


@dataclass
class Offer:
    source: str
    price: float | None
    currency: str
    airlines: list[str]
    stops: int | None
    duration_min: int | None
    depart_date: str
    return_date: str | None
    legs: list[Leg] = field(default_factory=list)
    airline_names: list[str] = field(default_factory=list)
    bookable: bool = False
    note: str = ""
    link: str = ""
    elapsed_min: int | None = None
    airline_map: dict[str, str] = field(default_factory=dict)
    origin_city: str = ""
    destination_city: str = ""
    stop_codes: list[str] = field(default_factory=list)

    @property
    def signature(self) -> str:
        first = self.legs[0].depart if self.legs else ""
        return "|".join(
            [
                self.source,
                self.depart_date,
                self.return_date or "",
                ",".join(sorted(self.airlines)),
                str(self.stops if self.stops is not None else "?"),
                first,
            ]
        )

    def row(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "price": self.price,
            "currency": self.currency,
            "airlines": self.airlines,
            "airline_names": self.airline_names,
            "airline_map": self.airline_map,
            "origin_city": self.origin_city,
            "destination_city": self.destination_city,
            "stop_codes": self.stop_codes,
            "stops": self.stops,
            "duration_min": self.duration_min,
            "elapsed_min": self.elapsed_min,
            "depart_date": self.depart_date,
            "return_date": self.return_date,
            "bookable": self.bookable,
            "note": self.note,
            "link": self.link,
            "signature": self.signature,
            "legs": [asdict(l) for l in self.legs],
        }


@dataclass
class Scan:
    """Everything one invocation learns about one date pair from one adapter."""

    depart_date: str
    return_date: str | None
    source: str
    offers: list[Offer] = field(default_factory=list)
    error: str | None = None


# ------------------------------------------------------------------------ adapters


class Adapter:
    name = "base"
    needs: tuple[str, ...] = ()

    @classmethod
    def available(cls) -> tuple[bool, str]:
        for requirement in cls.needs:
            if requirement.startswith("env:") and not os.environ.get(requirement[4:]):
                return False, f"set {requirement[4:]}"
            if requirement.startswith("pkg:"):
                try:
                    __import__(requirement[4:])
                except ImportError:
                    return False, f"install {requirement[4:]}"
        return True, "ready"

    def scan(self, pair: tuple[str, str | None], opts: argparse.Namespace) -> Scan:
        raise NotImplementedError

    def close(self) -> None:
        """Release anything the adapter holds open. Most adapters hold nothing."""


class GoogleAdapter(Adapter):
    """Google Flights through the fast-flights scraper. No account, no key."""

    name = "google"
    needs = ("pkg:fast_flights",)

    def scan(self, pair, opts):
        depart, ret = pair
        scan = Scan(depart, ret, self.name)
        try:
            create_query, get_flights, FlightQuery, Passengers = _google_imports()
            legs = [FlightQuery(date=depart, from_airport=opts.origin, to_airport=opts.destination)]
            if ret:
                legs.append(
                    FlightQuery(date=ret, from_airport=opts.destination, to_airport=opts.origin)
                )
            query = create_query(
                flights=legs,
                trip="round-trip" if ret else "one-way",
                seat=opts.cabin,
                passengers=Passengers(adults=opts.pax),
                currency=opts.currency,
            )
            results = get_flights(query, proxy=opts.proxy)
        except Exception as exc:  # noqa: BLE001 - adapter boundary
            scan.error = _explain_google_failure(exc)
            return scan

        name_to_code = {
            airline.name: airline.code
            for airline in getattr(getattr(results, "metadata", None), "airlines", [])
        }

        for result in results:
            legs_out = [
                Leg(
                    origin=leg.from_airport.code,
                    destination=leg.to_airport.code,
                    depart=_fmt_datetime(leg.departure),
                    arrive=_fmt_datetime(leg.arrival),
                    carrier="",
                )
                for leg in result.flights
            ]
            scan.offers.append(
                Offer(
                    source=self.name,
                    price=float(result.price),
                    currency=opts.currency,
                    airlines=[name_to_code.get(name, name) for name in result.airlines],
                    airline_names=list(result.airlines),
                    airline_map={
                        name_to_code.get(name, name): name for name in result.airlines
                    },
                    stops=max(len(result.flights) - 1, 0),
                    stop_codes=_google_stops(result.flights, opts.destination),
                    duration_min=sum(leg.duration for leg in result.flights),
                    depart_date=legs_out[0].depart[:10] if legs_out else depart,
                    return_date=ret,
                    legs=legs_out,
                    bookable=False,
                    note="indicative fare, book with the seller",
                )
            )
        return scan


class DuffelAdapter(Adapter):
    """Duffel API v2. Returns real bookable offers. Needs a free test token."""

    name = "duffel"
    needs = ("env:DUFFEL_TOKEN",)
    endpoint = "https://api.duffel.com/air/offer_requests?return_offers=true"

    def scan(self, pair, opts):
        depart, ret = pair
        scan = Scan(depart, ret, self.name)
        slices = [{"origin": opts.origin, "destination": opts.destination, "departure_date": depart}]
        if ret:
            slices.append(
                {"origin": opts.destination, "destination": opts.origin, "departure_date": ret}
            )
        payload = {
            "data": {
                "slices": slices,
                "passengers": [{"type": "adult"} for _ in range(opts.pax)],
                "cabin_class": DUFFEL_CABIN[opts.cabin],
            }
        }
        try:
            body = _http_json(
                self.endpoint,
                method="POST",
                payload=payload,
                headers={
                    "Authorization": f"Bearer {os.environ['DUFFEL_TOKEN']}",
                    "Duffel-Version": "v2",
                },
            )
        except Exception as exc:  # noqa: BLE001
            scan.error = f"duffel request failed: {exc}"
            return scan

        for offer in body.get("data", {}).get("offers", []):
            segments = [seg for sl in offer.get("slices", []) for seg in sl.get("segments", [])]
            stops = sum(max(len(sl.get("segments", [])) - 1, 0) for sl in offer.get("slices", []))
            owners = [
                sl.get("segments", [{}])[0].get("marketing_carrier", {}).get("iata_code", "")
                for sl in offer.get("slices", [])
                if sl.get("segments")
            ]
            scan.offers.append(
                Offer(
                    source=self.name,
                    price=_to_float(offer.get("total_amount")),
                    currency=offer.get("total_currency", opts.currency).upper(),
                    airlines=[o for o in owners if o],
                    airline_names=[
                        (offer.get("owner") or {}).get("name", "")
                    ]
                    if (offer.get("owner") or {}).get("name")
                    else [],
                    airline_map={
                        (offer.get("owner") or {}).get("iata_code", ""): (
                            offer.get("owner") or {}
                        ).get("name", "")
                    }
                    if (offer.get("owner") or {}).get("iata_code")
                    else {},
                    stops=stops,
                    stop_codes=[
                        seg.get("destination", {}).get("iata_code", "")
                        for sl in offer.get("slices", [])
                        for seg in (sl.get("segments") or [])[:-1]
                    ],
                    duration_min=sum(_iso_minutes(seg.get("duration", "")) for seg in segments),
                    depart_date=depart,
                    return_date=ret,
                    legs=[
                        Leg(
                            origin=seg.get("origin", {}).get("iata_code", ""),
                            destination=seg.get("destination", {}).get("iata_code", ""),
                            depart=seg.get("departing_at", "")[:16],
                            arrive=seg.get("arriving_at", "")[:16],
                            carrier=seg.get("marketing_carrier", {}).get("iata_code", ""),
                            flight_number=seg.get("marketing_carrier_flight_number", ""),
                        )
                        for seg in segments
                    ],
                    bookable=True,
                    note=f"live offer, expires {offer.get('expires_at', 'unknown')}",
                )
            )
        return scan


class TravelpayoutsAdapter(Adapter):
    """Aviasales / Travelpayouts data API. Cached prices, cheap to call, not bookable."""

    name = "travelpayouts"
    needs = ("env:TRAVELPAYOUTS_TOKEN",)
    endpoint = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"

    def scan(self, pair, opts):
        depart, ret = pair
        scan = Scan(depart, ret, self.name)
        params = {
            "origin": opts.origin,
            "destination": opts.destination,
            "departure_at": depart[:7],
            "one_way": "false" if ret else "true",
            "currency": opts.currency.lower(),
            "sorting": "price",
            "limit": "30",
            "token": os.environ["TRAVELPAYOUTS_TOKEN"],
        }
        if ret:
            params["return_at"] = ret[:7]
        try:
            body = _http_json(f"{self.endpoint}?{urllib.parse.urlencode(params)}")
        except Exception as exc:  # noqa: BLE001
            scan.error = f"travelpayouts request failed: {exc}"
            return scan

        for row in body.get("data", []):
            if not str(row.get("departure_at", "")).startswith(depart):
                continue
            scan.offers.append(
                Offer(
                    source=self.name,
                    price=_to_float(row.get("price")),
                    currency=opts.currency,
                    airlines=[row.get("airline", "")] if row.get("airline") else [],
                    stops=int(row.get("transfers", 0) or 0),
                    duration_min=None,
                    depart_date=depart,
                    return_date=ret,
                    legs=[
                        Leg(
                            origin=row.get("origin_airport", opts.origin),
                            destination=row.get("destination_airport", opts.destination),
                            depart=str(row.get("departure_at", ""))[:16],
                            arrive="",
                            carrier=row.get("airline", ""),
                            flight_number=row.get("flight_number", ""),
                        )
                    ],
                    bookable=False,
                    note="cached price, verify before booking",
                )
            )
        return scan


class BookingAdapter(Adapter):
    """Booking.com Flights through its JSON API, inside one warmed browser session.

    Plain HTTP gets a challenge page. A real browser session that first loads the
    booking.com flights index receives the WAF cookie, and the API then answers
    with structured offers. No page is rendered for the search itself.
    """

    name = "booking"
    needs = ("pkg:playwright",)
    api = "https://flights.booking.com/api/flights/"
    warm = "https://www.booking.com/flights/index.en-us.html"
    cabins = {
        "economy": "ECONOMY",
        "premium-economy": "PREMIUM_ECONOMY",
        "business": "BUSINESS",
        "first": "FIRST",
    }

    def __init__(self):
        self._playwright = None
        self._browser = None
        self._context = None

    def _session(self, opts):
        if self._context is not None:
            return self._context
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        self._browser = _launch_chromium(self._playwright, opts)
        self._context = self._browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            viewport={"width": 1366, "height": 900},
        )
        page = self._context.new_page()
        page.goto(self.warm, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(opts.booking_warm)
        page.close()
        return self._context

    def scan(self, pair, opts):
        depart, ret = pair
        scan = Scan(depart, ret, self.name)
        params = {
            "type": "ROUNDTRIP" if ret else "ONEWAY",
            "cabinClass": self.cabins[opts.cabin],
            "adults": opts.pax,
            "depart": depart,
            "from": opts.origin,
            "to": opts.destination,
            "currency": opts.currency,
            "locale": "en-us",
            "sort": "CHEAPEST",
        }
        if ret:
            params["return"] = ret
        try:
            context = self._session(opts)
            response = context.request.get(
                f"{self.api}?{urllib.parse.urlencode(params)}", timeout=90000
            )
            if response.status != 200:
                scan.error = f"booking API HTTP {response.status}"
                return scan
            data = response.json()
        except AdapterUnavailable:
            raise
        except Exception as exc:  # noqa: BLE001
            scan.error = f"booking failed: {type(exc).__name__}: {exc}"
            return scan

        link = (
            f"https://flights.booking.com/flights/{opts.origin}-{opts.destination}/"
            f"?{urllib.parse.urlencode(params)}"
        )
        for offer in data.get("flightOffers", []):
            money = (offer.get("priceBreakdown") or {}).get("total") or {}
            segments = offer.get("segments") or []
            legs = [leg for segment in segments for leg in (segment.get("legs") or [])]
            carriers = []
            for leg in legs:
                code = (
                    ((leg.get("flightInfo") or {}).get("carrierInfo") or {}).get(
                        "marketingCarrier"
                    )
                    or (leg.get("carriers") or [""])[0]
                )
                if code and code not in carriers:
                    carriers.append(code)
            carrier_names = []
            for leg in legs:
                for info in leg.get("carriersData") or []:
                    name = info.get("name")
                    if name and name not in carrier_names:
                        carrier_names.append(name)
            airline_map = {}
            for leg in legs:
                for info in leg.get("carriersData") or []:
                    if info.get("code") and info.get("name"):
                        airline_map[info["code"]] = info["name"]
            scan.offers.append(
                Offer(
                    source=self.name,
                    price=_proto_price(money),
                    currency=money.get("currencyCode", opts.currency),
                    airlines=carriers,
                    airline_names=carrier_names,
                    airline_map=airline_map,
                    origin_city=_city(segments, 0),
                    destination_city=_city(segments, 1),
                    stops=sum(max(len(segment.get("legs") or []) - 1, 0) for segment in segments),
                    stop_codes=[
                        (leg.get("arrivalAirport") or {}).get("code", "")
                        for segment in segments
                        for leg in (segment.get("legs") or [])[:-1]
                    ],
                    duration_min=int(
                        sum(int(leg.get("totalTime") or 0) for leg in legs) / 60
                    ),
                    elapsed_min=int(
                        sum(int(segment.get("totalTime") or 0) for segment in segments) / 60
                    ),
                    depart_date=depart,
                    return_date=ret,
                    legs=[
                        Leg(
                            origin=(leg.get("departureAirport") or {}).get("code", ""),
                            destination=(leg.get("arrivalAirport") or {}).get("code", ""),
                            depart=str(leg.get("departureTime", ""))[:16],
                            arrive=str(leg.get("arrivalTime", ""))[:16],
                            carrier=(
                                ((leg.get("flightInfo") or {}).get("carrierInfo") or {}).get(
                                    "marketingCarrier", ""
                                )
                            ),
                            flight_number=str(
                                (leg.get("flightInfo") or {}).get("flightNumber", "")
                            ),
                        )
                        for leg in legs
                    ],
                    bookable=True,
                    note="bookable on Booking.com",
                    link=link,
                )
            )
        return scan

    def close(self):
        for obj in (self._context, self._browser):
            try:
                if obj is not None:
                    obj.close()
            except Exception:  # noqa: BLE001
                pass
        self._context = self._browser = None
        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception:  # noqa: BLE001
                pass
            self._playwright = None


ADAPTERS = {
    a.name: a
    for a in (GoogleAdapter(), DuffelAdapter(), TravelpayoutsAdapter(), BookingAdapter())
}


# ------------------------------------------------------------------------ helpers


def _google_imports():
    try:
        from fast_flights import FlightQuery, Passengers, create_query, get_flights
    except ImportError as exc:
        raise AdapterUnavailable(
            "fast-flights is not importable. Run: pip install -r scripts/requirements.txt"
        ) from exc
    return create_query, get_flights, FlightQuery, Passengers


def _explain_google_failure(exc: Exception) -> str:
    text = f"{type(exc).__name__}: {exc}"
    if "FlightsNotFound" in text or "errorHasStatus" in text:
        return "no readable result page for this date (near-term layout or blocked)"
    if "NoneType" in text:
        return "page returned without a readable result block (retry later)"
    if "AdapterUnavailable" in text:
        return "fast-flights is not importable"
    return text


def _fmt_datetime(value) -> str:
    date = list(getattr(value, "date", ()) or [])
    clock = list(getattr(value, "time", ()) or [])
    date += [0] * (3 - len(date))
    clock += [0] * (2 - len(clock))
    return f"{date[0]:04d}-{date[1]:02d}-{date[2]:02d} {clock[0]:02d}:{clock[1]:02d}"


def _fmt_time(stamp: str) -> str:
    match = re.search(r"(\d{2}:\d{2})", stamp or "")
    return match.group(1) if match else (stamp or "?")[-5:]


def _to_float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def resolve_airlines(raw: str) -> list[tuple[str, str]]:
    """Turn 'JL, Air China, United' into match tokens of ('code'|'name', value)."""
    tokens: list[tuple[str, str]] = []
    for part in (p.strip() for p in raw.split(",")):
        if not part:
            continue
        key = part.lower()
        if len(part) == 2 and part.isalpha():
            tokens.append(("code", part.upper()))
        elif key in AIRLINE_ALIASES:
            tokens.append(("code", AIRLINE_ALIASES[key]))
        else:
            tokens.append(("name", key))
    return tokens


def airline_label(token: tuple[str, str]) -> str:
    kind, value = token
    return value.upper() if kind == "code" else " ".join(w.capitalize() for w in value.split())


def airline_matches(offer: Offer, token: tuple[str, str]) -> bool:
    kind, value = token
    codes = {code.upper() for code in offer.airlines}
    if kind == "code":
        return value in codes
    hay = " ".join(offer.airline_names).lower()
    hay += " " + " ".join(code.lower() for code in offer.airlines)
    return value in hay


def apply_filters(offers: list[Offer], opts) -> tuple[list[Offer], int]:
    """Drop offers that break a hard limit. Returns the kept offers and the drop count."""
    kept: list[Offer] = []
    dropped = 0
    for offer in offers:
        if (
            opts.max_stops is not None
            and opts.max_stops >= 0
            and offer.stops is not None
            and offer.stops > opts.max_stops
        ):
            dropped += 1
            continue
        if opts.max_duration is not None and opts.max_duration >= 0:
            span = offer.elapsed_min or offer.duration_min
            if span is not None and span > opts.max_duration * 60:
                dropped += 1
                continue
        if opts.only_airlines and opts.preferred:
            if not any(airline_matches(offer, token) for token in opts.preferred):
                dropped += 1
                continue
        kept.append(offer)
    return kept, dropped


def _google_stops(legs, destination: str) -> list[str]:
    """Intermediate airports, split at the destination so a return leg is not a stop."""
    cut = len(legs)
    for index, leg in enumerate(legs):
        if leg.to_airport.code == destination:
            cut = index + 1
            break
    outbound, inbound = legs[:cut], legs[cut:]
    return [leg.to_airport.code for leg in outbound[:-1]] + [
        leg.to_airport.code for leg in inbound[:-1]
    ]


def _city(segments, which: int) -> str:
    """Latin-script city name from an airport object. Empty when the source is localised."""
    if not segments:
        return ""
    segment = segments[0] if which == 0 else segments[-1]
    airport = (
        segment.get("departureAirport") if which == 0 else segment.get("arrivalAirport")
    ) or {}
    name = airport.get("cityName") or ""
    return name if name and name.isascii() else ""


def _proto_price(money: dict) -> float | None:
    """Booking returns proto3 Money as {units, nanos}."""
    units = _to_float(money.get("units"))
    if units is None:
        return None
    return units + (float(money.get("nanos") or 0) / 1e9)


def _launch_chromium(playwright, opts):
    """Use a system Chromium when one exists, else the bundled browser."""
    args = ["--disable-blink-features=AutomationControlled"]
    candidates = [opts.browser_path, os.environ.get("BOOKING_CHROMIUM")]
    candidates += [
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/google-chrome",
    ]
    for path in candidates:
        if path and Path(path).exists():
            try:
                return playwright.chromium.launch(
                    executable_path=path, headless=True, args=args
                )
            except Exception:  # noqa: BLE001
                continue
    try:
        return playwright.chromium.launch(headless=True, args=args)
    except Exception as exc:  # noqa: BLE001
        raise AdapterUnavailable(
            "no usable chromium: run 'playwright install chromium' or set BOOKING_CHROMIUM"
        ) from exc


def _iso_minutes(text: str) -> int:
    match = ISO_DUR_RE.match(text or "")
    if not match:
        return 0
    days, hours, minutes = (int(g or 0) for g in match.groups())
    return days * 1440 + hours * 60 + minutes


def _http_json(url: str, method: str = "GET", payload=None, headers=None, timeout=45):
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Accept", "application/json")
    if data:
        request.add_header("Content-Type", "application/json")
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise FetchFailed(f"HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise FetchFailed(f"network: {exc.reason}") from exc


# --------------------------------------------------------------------------- input


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="watch.py",
        description="Scan one route over a date window and report the cheapest fares.",
    )
    p.add_argument("--from", dest="origin", required=True, help="IATA airport or city code")
    p.add_argument("--to", dest="destination", required=True, help="IATA airport or city code")
    p.add_argument("--start", required=True, help="first allowed departure date, YYYY-MM-DD")
    p.add_argument("--days", type=int, default=3, help="departure window width (default 3)")
    p.add_argument("--trip", choices=("one-way", "round-trip"), default="one-way")
    p.add_argument("--return-days", type=int, default=None, help="return window width")
    p.add_argument(
        "--min-return-days", type=int, default=1, help="earliest gap before the return (default 1)"
    )
    p.add_argument(
        "--airlines",
        default="",
        help="preferred airlines by code or name, comma separated (JL, Air China, United)",
    )
    p.add_argument(
        "--max-stops",
        type=int,
        default=1,
        help="hard cap, 0 means nonstop only, -1 means any (default 1)",
    )
    p.add_argument(
        "--max-duration",
        type=float,
        default=24,
        help="hard cap on total hours, -1 means any (default 24)",
    )
    p.add_argument(
        "--only-airlines",
        action="store_true",
        help="treat --airlines as a hard filter instead of a preference",
    )
    p.add_argument("--cabin", choices=CABINS, default="economy")
    p.add_argument("--pax", type=int, default=1, help="adults (default 1)")
    p.add_argument("--currency", default="USD", help="ISO code (default USD)")
    p.add_argument("--source", default="google", help="google, duffel, travelpayouts, booking, or auto")
    p.add_argument("--data-dir", default="~/.local/share/flight-watch", help="history location")
    p.add_argument("--from-city", default="", help="display label for the departure city")
    p.add_argument("--to-city", default="", help="display label for the destination city")
    p.add_argument("--target", type=float, default=None, help="flag fares at or below this price")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--spacing", type=float, default=3.0, help="seconds between queries")
    p.add_argument("--retries", type=int, default=2, help="retries per failed date")
    p.add_argument("--proxy", default=None, help="proxy URL for the google adapter")
    p.add_argument(
        "--browser-path", default=None, help="chromium binary for the booking adapter"
    )
    p.add_argument(
        "--booking-warm",
        type=int,
        default=4000,
        help="milliseconds to warm the booking session (default 4000)",
    )
    return p.parse_args(argv)


def validate(opts: argparse.Namespace) -> list[str]:
    errors = []
    opts.origin = opts.origin.strip().upper()
    opts.destination = opts.destination.strip().upper()
    for label, code in (("--from", opts.origin), ("--to", opts.destination)):
        if not IATA_RE.match(code):
            errors.append(f"{label} must be a three letter IATA code, got {code!r}")
    if opts.origin == opts.destination:
        errors.append("--from and --to are the same airport")
    try:
        opts.start_date = dt.date.fromisoformat(opts.start)
    except ValueError:
        errors.append(f"--start must be YYYY-MM-DD, got {opts.start!r}")
        return errors
    if opts.start_date < dt.date.today():
        errors.append(f"--start {opts.start} is in the past")
    if opts.days < 1:
        errors.append("--days must be at least 1")
    if opts.pax < 1:
        errors.append("--pax must be at least 1")
    if opts.return_days is not None and opts.return_days < 1:
        errors.append("--return-days must be at least 1")
    if opts.trip == "round-trip" and opts.return_days is None:
        opts.return_days = opts.days
    if opts.trip == "round-trip" and opts.min_return_days > opts.return_days:
        errors.append("--min-return-days is larger than --return-days")
    if opts.max_stops is not None and opts.max_stops < -1:
        errors.append("--max-stops must be -1, 0, or more")
    if opts.max_duration is not None and opts.max_duration != -1 and opts.max_duration <= 0:
        errors.append("--max-duration must be -1 or more than 0 hours")
    opts.preferred = resolve_airlines(opts.airlines)
    if opts.only_airlines and not opts.preferred:
        errors.append("--only-airlines needs --airlines")
    opts.currency = opts.currency.upper()
    if not re.fullmatch(r"[A-Z]{3}", opts.currency):
        errors.append(f"--currency must be a three letter code, got {opts.currency!r}")

    names = [n.strip() for n in opts.source.split(",") if n.strip()]
    if names == ["auto"]:
        names = [n for n, a in ADAPTERS.items() if a.available()[0]]
    unknown = [n for n in names if n not in ADAPTERS]
    if unknown:
        errors.append(f"unknown --source {','.join(unknown)}; known: {', '.join(ADAPTERS)}")
    opts.sources = names
    if not errors:
        usable = []
        for name in names:
            ok, how = ADAPTERS[name].available()
            if ok:
                usable.append(name)
            elif opts.source != "auto":
                print(f"warn: source {name} skipped, {how}", file=sys.stderr)
        if not usable:
            errors.append("no usable source: " + ", ".join(f"{n}" for n in names))
        opts.sources = usable
    return errors


def build_pairs(opts: argparse.Namespace) -> list[tuple[str, str | None]]:
    pairs = []
    departures = [opts.start_date + dt.timedelta(days=i) for i in range(opts.days)]
    for departure in departures:
        if opts.trip == "one-way":
            pairs.append((departure.isoformat(), None))
            continue
        earliest = departure + dt.timedelta(days=opts.min_return_days)
        for offset in range(opts.return_days):
            back = earliest + dt.timedelta(days=offset)
            pairs.append((departure.isoformat(), back.isoformat()))
    return pairs


# ------------------------------------------------------------------------- history


def load_history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def series_key(record: dict[str, Any]) -> tuple:
    return (
        record.get("origin"),
        record.get("destination"),
        record.get("trip"),
        record.get("cabin"),
        record.get("pax"),
        record.get("currency"),
        record.get("max_stops"),
        record.get("max_duration"),
    )


def trailing_median(records, opts, depart_date, return_date) -> float | None:
    """Median cheapest price for this pair across earlier runs, same series."""
    runs: dict[str, list[float]] = {}
    series = (
        opts.origin,
        opts.destination,
        opts.trip,
        opts.cabin,
        opts.pax,
        opts.currency,
        opts.max_stops,
        opts.max_duration,
    )
    for record in records:
        if series_key(record) != series:
            continue
        if record.get("depart_date") != depart_date:
            continue
        if record.get("return_date") != return_date:
            continue
        if record.get("price") is None:
            continue
        runs.setdefault(record.get("run_id", ""), []).append(float(record["price"]))
    best = [min(v) for v in runs.values() if v]
    if len(best) < 3:
        return None
    return statistics.median(best)


# -------------------------------------------------------------------------- report


def best_per_date(offers: list[Offer], opts) -> dict[tuple[str, str | None], Offer]:
    best: dict[tuple[str, str | None], Offer] = {}
    for offer in offers:
        if offer.price is None:
            continue
        key = (offer.depart_date, offer.return_date)
        current = best.get(key)
        if current is None or offer.price < current.price:
            best[key] = offer
    return best


def preferred_best(offers: list[Offer], opts) -> dict[str, tuple[Offer, float]]:
    """Cheapest offer per preferred airline, and its premium over the overall cheapest."""
    result = {}
    priced = [o for o in offers if o.price is not None]
    overall = min((o.price for o in priced), default=None)
    for token in opts.preferred:
        on_airline = [o for o in priced if airline_matches(o, token)]
        if not on_airline:
            continue
        pick = min(on_airline, key=lambda o: o.price)
        premium = (pick.price - overall) if overall is not None else 0.0
        result[token] = (pick, premium)
    return result


def render_text(offers, scans, opts, history, dropped: int = 0) -> str:
    lines = []
    cur = opts.currency
    from_city = opts.from_city or next((o.origin_city for o in offers if o.origin_city), "")
    to_city = opts.to_city or next(
        (o.destination_city for o in offers if o.destination_city), ""
    )
    route = f"{opts.origin} -> {opts.destination}"
    if from_city or to_city:
        route += f"  ({from_city or opts.origin} -> {to_city or opts.destination})"
    lines.append(f"{route}  {opts.trip}  {opts.cabin}  x{opts.pax}  {cur}")
    lines.append("")
    header = f"{'date':<12} {'return':<12} {'price':>9} {'airline':<16} {'stops':>14} {'dur':>7} {'lay':>7} {'vs median':>10} {'source':<13}"
    lines.append(header)
    lines.append("-" * len(header))
    best = best_per_date(offers, opts)
    pairs_seen = sorted({(s.depart_date, s.return_date) for s in scans} | set(best))
    for date, ret in pairs_seen:
        pick = best.get((date, ret))
        if pick is None:
            pair_scans = [
                s for s in scans if s.depart_date == date and s.return_date == ret
            ]
            if any(s.offers for s in pair_scans):
                status, reason = "FILTERED", "every offer broke a limit"
            else:
                error = next((s.error for s in pair_scans if s.error), None)
                status, reason = "NOT RETRIEVED", error or "no offer"
            lines.append(
                f"{date:<12} {(ret or '-'):<12} {'--':>9} {status:<16} "
                f"{'':>14} {'':>7} {'':>7} {'':>10} {reason}"
            )
            continue
        median = trailing_median(history, opts, date, ret)
        delta = f"{(pick.price / median - 1) * 100:+.0f}%" if median else "no baseline"
        dur = (
            f"{(pick.duration_min or 0) // 60}h{(pick.duration_min or 0) % 60:02d}"
            if pick.duration_min
            else "?"
        )
        lay = "-"
        if pick.elapsed_min and pick.duration_min and pick.elapsed_min > pick.duration_min + 59:
            wait = pick.elapsed_min - pick.duration_min
            lay = f"{wait // 60}h{wait % 60:02d}"
        stops_text = "?"
        if pick.stops is not None:
            stops_text = str(pick.stops)
            via = "/".join(code for code in pick.stop_codes if code)
            if via:
                stops_text += " " + via
        lines.append(
            f"{date:<12} {(ret or '-'):<12} {pick.price:>9.0f} {', '.join(pick.airlines)[:16]:<16} "
            f"{stops_text:>14} {dur:>7} {lay:>7} {delta:>10} {pick.source:<13}"
        )
    shown_codes: list[str] = []
    for pick in best.values():
        for code in pick.airlines:
            if code and code not in shown_codes:
                shown_codes.append(code)
    names: dict[str, str] = {}
    for offer in offers:
        names.update(offer.airline_map)
    if shown_codes:
        lines.append("")
        lines.append("airlines")
        for code in shown_codes:
            lines.append(f"  {code:<3} {names.get(code) or 'unknown'}")
    if dropped:
        limits = []
        if opts.max_stops is not None:
            limits.append(f"max {opts.max_stops} stops")
        if opts.max_duration is not None:
            limits.append(f"max {opts.max_duration:g}h")
        if opts.only_airlines and opts.preferred:
            limits.append("airline filter on")
        lines.append("")
        lines.append(f"filters removed {dropped} offers ({', '.join(limits)})")
    sources = sorted({offer.source for offer in offers})
    if len(sources) > 1:
        lines.append("")
        lines.append("by source (cheapest per pair)")
        for date, ret in pairs_seen:
            parts = []
            for source in sources:
                same = [
                    o
                    for o in offers
                    if o.source == source
                    and o.price is not None
                    and o.depart_date == date
                    and o.return_date == ret
                ]
                if same:
                    parts.append(f"{source} {min(o.price for o in same):.0f}")
            if parts:
                lines.append(f"  {date} {ret or '':<12} " + " | ".join(parts))
    if opts.preferred:
        lines.append("")
        lines.append("preferred airlines")
        prem = preferred_best(offers, opts)
        for token in opts.preferred:
            label = airline_label(token)
            if token in prem:
                pick, premium = prem[token]
                lines.append(
                    f"  {label}: {cur} {pick.price:.0f} on {pick.depart_date}, "
                    f"{premium:+.0f} vs overall cheapest"
                )
            else:
                lines.append(f"  {label}: no offer in this window")
    flagged = [o for o in offers if opts.target is not None and o.price is not None and o.price <= opts.target]
    if flagged:
        lines.append("")
        lines.append(f"at or below target {cur} {opts.target:.0f}:")
        for offer in sorted(flagged, key=lambda o: o.price)[:5]:
            lines.append(f"  {offer.depart_date}  {cur} {offer.price:.0f}  {', '.join(offer.airlines)}  {offer.source}")
    links = {
        (date, ret): pick.link for (date, ret), pick in best.items() if pick.link
    }
    if links:
        lines.append("")
        lines.append("book:")
        for (date, ret) in sorted(links):
            lines.append(f"  {date} {ret or ''}  {links[(date, ret)]}")
    lines.append("")
    lines.append("Prices are indicative until checkout. Bags, seats and card fees are added by the seller.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------- main


def main(argv: list[str]) -> int:
    opts = parse_args(argv)
    errors = validate(opts)
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return EXIT_INPUT

    data_dir = Path(opts.data_dir).expanduser()
    data_dir.mkdir(parents=True, exist_ok=True)
    history_path = data_dir / "runs.jsonl"
    history = load_history(history_path)

    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    pairs = build_pairs(opts)
    scans: list[Scan] = []
    queries = 0

    try:
        for pair in pairs:
            for name in opts.sources:
                if queries:
                    time.sleep(max(opts.spacing, 0))
                adapter = ADAPTERS[name]
                scans.append(_with_retries(adapter, pair, opts))
                queries += 1
    finally:
        for name in opts.sources:
            ADAPTERS[name].close()
    offers = [offer for scan in scans for offer in scan.offers]
    failed = [s for s in scans if not s.offers]
    offers, dropped = apply_filters(offers, opts)
    kept = {id(offer) for offer in offers}

    records = []
    for scan in scans:
        if not scan.offers:
            records.append(
                {
                    "run_id": run_id,
                    "origin": opts.origin,
                    "destination": opts.destination,
                    "trip": opts.trip,
                    "cabin": opts.cabin,
                    "pax": opts.pax,
                    "currency": opts.currency,
                    "depart_date": scan.depart_date,
                    "return_date": scan.return_date,
                    "source": scan.source,
                    "max_stops": opts.max_stops,
                    "max_duration": opts.max_duration,
                    "status": "failed",
                    "error": scan.error,
                }
            )
        for offer in scan.offers:
            if id(offer) not in kept:
                continue
            record = offer.row()
            record.update(
                {
                    "run_id": run_id,
                    "origin": opts.origin,
                    "destination": opts.destination,
                    "trip": opts.trip,
                    "cabin": opts.cabin,
                    "pax": opts.pax,
                    "max_stops": opts.max_stops,
                    "max_duration": opts.max_duration,
                    "status": "ok",
                }
            )
            records.append(record)
    with history_path.open("a") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    if opts.json:
        payload = {
            "run_id": run_id,
            "query": {
                "origin": opts.origin,
                "destination": opts.destination,
                "trip": opts.trip,
                "cabin": opts.cabin,
                "pax": opts.pax,
                "currency": opts.currency,
                "sources": opts.sources,
                "pairs": [{"depart": d, "return": r} for d, r in pairs],
            },
            "offers": sorted(
                (o.row() for o in offers), key=lambda r: (r["depart_date"], r["price"] or 0)
            ),
            "not_retrieved": [
                {"depart": s.depart_date, "return": s.return_date, "source": s.source, "error": s.error}
                for s in failed
            ],
            "filtered_out": dropped,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_text(offers, scans, opts, history, dropped))
        if failed:
            print("")
            print("not retrieved:")
            for scan in failed:
                print(f"  {scan.depart_date}  {scan.source}: {scan.error or 'no offers'}")
        print("")
        print(f"{len(offers)} offers, {queries} queries, history {history_path}")

    if not offers:
        return EXIT_NOTHING
    return EXIT_PARTIAL if failed else EXIT_OK


def _with_retries(adapter, pair, opts) -> Scan:
    scan = Scan(pair[0], pair[1], adapter.name)
    for attempt in range(opts.retries + 1):
        try:
            scan = adapter.scan(pair, opts)
        except AdapterUnavailable as exc:
            scan.error = str(exc)
            return scan
        if scan.offers or not scan.error:
            return scan
        if attempt < opts.retries:
            time.sleep(max(opts.spacing, 0) * (attempt + 1))
    return scan


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
