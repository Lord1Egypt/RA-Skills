import ipaddress
import json
import os
import socket
import sys
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

"""Ebusy API client

This module provides a small helper class to log into an eBusy-based
booking system (see www.ebusy.de for examples, e.g. Tennis clubs in Germany) and fetch reservations for a
single court-module and date.

All **installation-specific** values (base URL, username, password,
module/court IDs, default date) are read from environment variables so
that no secrets or user-specific data live in the skill folder.

Expected environment variables:

- EBUSY_BASE_URL   e.g. "https://ktev.ebusy.de"
- EBUSY_USERNAME   login username/email
- EBUSY_PASSWORD   login password
- EBUSY_COURT_ID   numeric eBusy court-module ID (e.g. 807 for KTEV)
- EBUSY_FIRST_COURT_NO optional: base court number in that module (e.g. 2135)
- EBUSY_TOTAL_COURTS optional: number of consecutive courts
- EBUSY_COURTS optional: JSON list of court IDs and names, overriding the
  consecutive court configuration

These must be provided through the process environment, for example by the
OpenClaw gateway/agent configuration. This script does not load .env files.

The module can be used directly as a script:

    python ebusy_api.py 03/07/2026

which will print a JSON availability summary for the configured module/date.

"""


USERNAME = os.getenv("EBUSY_USERNAME")
PASSWORD = os.getenv("EBUSY_PASSWORD")
COURT_ID = int(os.getenv("EBUSY_COURT_ID", "1"))


def _validate_base_url(base_url: str | None) -> str:
    if not base_url or base_url != base_url.strip() or "\\" in base_url:
        raise ValueError("EBUSY_BASE_URL must be an HTTPS eBusy site root")

    try:
        parsed = urlsplit(base_url)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("EBUSY_BASE_URL is not a valid URL") from exc

    host = parsed.hostname
    if (
        parsed.scheme.lower() != "https"
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("EBUSY_BASE_URL must be an HTTPS eBusy site root")

    host = host.rstrip(".").lower()
    if host != "ebusy.de" and not host.endswith(".ebusy.de"):
        raise ValueError("EBUSY_BASE_URL host must be ebusy.de or one of its subdomains")

    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError("Could not resolve the EBUSY_BASE_URL host") from exc

    if not addresses or any(
        not ipaddress.ip_address(address[4][0].split("%", 1)[0]).is_global
        for address in addresses
    ):
        raise ValueError("EBUSY_BASE_URL must resolve only to public IP addresses")

    return f"https://{host}"


def _request_with_same_origin_redirects(
    session: requests.Session, method: str, url: str, **kwargs
) -> requests.Response:
    origin = urlsplit(url)
    origin_host = origin.hostname
    current_method = method
    current_url = url
    request_kwargs = dict(kwargs)

    for _ in range(6):
        response = session.request(
            current_method, current_url, allow_redirects=False, **request_kwargs
        )
        if not response.is_redirect:
            if 300 <= response.status_code < 400:
                response.close()
                raise RuntimeError("eBusy returned an unsupported redirect")
            return response

        location = response.headers.get("Location")
        if not location:
            response.close()
            raise RuntimeError("eBusy returned a redirect without a Location header")

        redirect_url = urljoin(response.url, location)
        try:
            redirect = urlsplit(redirect_url)
            redirect_port = redirect.port
        except ValueError as exc:
            response.close()
            raise RuntimeError("Refusing an invalid eBusy redirect") from exc

        if (
            redirect.scheme.lower() != "https"
            or redirect.hostname != origin_host
            or redirect_port not in (None, 443)
            or redirect.username is not None
            or redirect.password is not None
        ):
            response.close()
            raise RuntimeError("Refusing an eBusy redirect to a different origin")

        if response.status_code in (307, 308) and current_method not in ("GET", "HEAD"):
            response.close()
            raise RuntimeError("Refusing a redirect that would resend login credentials")

        if current_method == "POST" and response.status_code in (301, 302, 303):
            current_method = "GET"
            request_kwargs.pop("data", None)
            request_kwargs.pop("json", None)
            request_headers = request_kwargs.get("headers")
            if request_headers:
                request_kwargs["headers"] = {
                    key: value
                    for key, value in request_headers.items()
                    if key.lower() not in ("content-length", "content-type")
                }

        response.close()
        current_url = redirect_url

    raise RuntimeError("Too many redirects from the eBusy server")


class EbusyAPI:
    def __init__(self, base_url: str | None = None):
        self.base_url = _validate_base_url(base_url or os.getenv("EBUSY_BASE_URL"))
        self.session = requests.Session()

    def login(self, username: str, password: str) -> bool:
        """Log into the eBusy instance using CSRF token + session.

        Returns True on success, False otherwise.
        """
        login_page = _request_with_same_origin_redirects(
            self.session, "GET", f"{self.base_url}/login"
        )
        login_page.raise_for_status()

        soup = BeautifulSoup(login_page.text, "html.parser")
        csrf_el = soup.find("input", {"name": "_csrf"})
        if not csrf_el or not csrf_el.get("value"):
            raise RuntimeError("Could not find CSRF token on login page")

        csrf_token = csrf_el["value"]

        login_data = {
            "username": username,
            "password": password,
            "_csrf": csrf_token,
            "remember-me": "on",
        }

        response = _request_with_same_origin_redirects(
            self.session,
            "POST",
            f"{self.base_url}/login",
            data=login_data,
            headers={"Accept": "application/xml, text/xml"},
        )

        return response.ok

    def get_reservations(self, court_id: int | None = None, date: str | None = None) -> dict:
        """Fetch reservations JSON for a given court-module and date.

        - court_id: eBusy court-module id (falls None → default COURT_ID)
        - date: string in format MM/DD/YYYY as used by eBusy (e.g. "03/07/2026").
        """
        court_id = court_id or COURT_ID
        if not date:
            raise ValueError("date must be provided (MM/DD/YYYY)")

        url = f"{self.base_url}/court-module/{court_id}"
        params = {"currentDate": date}
        headers = {
            "Accept": "application/json",
            "X-Requested-With": "XMLHttpRequest",
        }

        response = _request_with_same_origin_redirects(
            self.session, "GET", url, params=params, headers=headers
        )
        response.raise_for_status()
        return response.json()


def _ensure_env_vars() -> None:
    missing = []
    for key in ("EBUSY_BASE_URL", "EBUSY_USERNAME", "EBUSY_PASSWORD", "EBUSY_COURT_ID"):
        if not os.getenv(key):
            missing.append(key)
    if missing:
        raise RuntimeError(
            "Missing required environment variables for eBusy access: " + ", ".join(missing)
        )


def _configured_courts() -> tuple[list[tuple[int, str]], bool]:
    configured = os.getenv("EBUSY_COURTS")
    if configured is not None:
        try:
            entries = json.loads(configured)
        except json.JSONDecodeError as exc:
            raise ValueError("EBUSY_COURTS must be a non-empty JSON list of court IDs and names") from exc

        if not isinstance(entries, list) or not entries:
            raise ValueError("EBUSY_COURTS must be a non-empty JSON list of court IDs and names")

        courts = []
        seen_ids = set()
        seen_names = set()
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("Each EBUSY_COURTS entry must contain a positive integer id and a name")
            court_id = entry.get("id")
            name = entry.get("name")
            if (
                type(court_id) is not int
                or court_id <= 0
                or not isinstance(name, str)
                or not name.strip()
            ):
                raise ValueError("Each EBUSY_COURTS entry must contain a positive integer id and a name")
            name = name.strip()
            if court_id in seen_ids or name in seen_names:
                raise ValueError("EBUSY_COURTS must not contain duplicate IDs or names")
            seen_ids.add(court_id)
            seen_names.add(name)
            courts.append((court_id, name))
        return courts, True

    first_court_no = int(os.getenv("EBUSY_FIRST_COURT_NO", "1"))
    try:
        total_courts = int(os.getenv("EBUSY_TOTAL_COURTS", "6"))
    except ValueError:
        total_courts = 6
    return [
        (first_court_no + i, f"Platz {i + 1}")
        for i in range(total_courts)
    ], False


def _build_court_status(
    reservations: list[dict], courts: list[tuple[int, str]], explicit: bool
) -> dict:
    court_status = {}
    names_by_id = {}
    for court_id, name in courts:
        info = {"available": True, "bookings": []}
        if explicit:
            info["court_id"] = court_id
        court_status[name] = info
        names_by_id[court_id] = name

    for reservation in reservations:
        try:
            name = names_by_id.get(reservation["court"])
            if name is not None:
                court_status[name]["available"] = False
                court_status[name]["bookings"].append({
                    "from": reservation["fromTime"],
                    "to": reservation["toTime"],
                    "text": reservation["text"],
                })
        except (KeyError, ValueError):
            continue
    return court_status


def _court_output(name: str, info: dict, include_available: bool) -> dict:
    entry = {"name": name}
    if "court_id" in info:
        entry["court_id"] = info["court_id"]
    if include_available:
        entry["available"] = info["available"]
    entry["bookings"] = info["bookings"]
    return entry


def main() -> None:
    import sys

    if len(sys.argv) < 2:
        print("Usage: python ebusy_api.py MM/DD/YYYY [start_hour start_min end_hour end_min]", file=sys.stderr)
        raise SystemExit(1)

    date = sys.argv[1]
    _ensure_env_vars()
    courts, explicit = _configured_courts()

    # Parse time window if provided
    start_hour, start_min, end_hour, end_min = None, None, None, None
    if len(sys.argv) == 6:
        try:
            start_hour = int(sys.argv[2])
            start_min = int(sys.argv[3])
            end_hour = int(sys.argv[4])
            end_min = int(sys.argv[5])
        except ValueError:
            print("Invalid time window parameters", file=sys.stderr)
            raise SystemExit(1)

    api = EbusyAPI()
    if not api.login(USERNAME, PASSWORD):
        print("Login failed", file=sys.stderr)
        raise SystemExit(1)

    data = api.get_reservations(date=date)
    reservations = data.get("reservations", [])
    
    # Filter reservations for the specified time window
    if start_hour is not None:
        filtered_reservations = []
        for r in reservations:
            try:
                res_start = int(r["fromTime"][:2])
                res_end = int(r["toTime"][:2])
                if not (res_end <= start_hour or res_start >= end_hour):
                    filtered_reservations.append(r)
            except (ValueError, KeyError):
                continue
    else:
        filtered_reservations = reservations
    
    sorted_reservations = sorted(
        filtered_reservations, key=lambda r: (r["court"], r["fromTime"])
    )

    total_courts = len(courts)
    court_status = _build_court_status(sorted_reservations, courts, explicit)

    # Calculate availability
    available_count = sum(1 for status in court_status.values() if status["available"])
    unavailable_count = total_courts - available_count

    # Output results
    result = {
        "date": date,
        "time_window": f"{start_hour:02d}:{start_min:02d}-{end_hour:02d}:{end_min:02d}" if start_hour else "All day",
        "total_courts": total_courts,
        "available_courts": available_count,
        "unavailable_courts": unavailable_count,
        "available": [_court_output(name, info, True)
                      for name, info in (court_status.items() if explicit else sorted(court_status.items()))],
        "unavailable": [_court_output(name, info, False)
                        for name, info in court_status.items() if not info["available"]],
        "status": "success"
    }
    
    print(json.dumps(result, indent=2, ensure_ascii=False))


def check() -> None:
    """Check availability for a specific date and time window.
    
    Usage: python ebusy_api.py check MM/DD/YYYY start_hour start_min end_hour end_min
    """
    import sys
    
    if len(sys.argv) < 7 or sys.argv[1] != "check":
        print("Usage: python ebusy_api.py check MM/DD/YYYY start_hour start_min end_hour end_min", file=sys.stderr)
        raise SystemExit(1)
    
    # Extract parameters
    date = sys.argv[2]
    try:
        start_hour = int(sys.argv[3])
        start_min = int(sys.argv[4])
        end_hour = int(sys.argv[5])
        end_min = int(sys.argv[6])
    except ValueError:
        print("Invalid time parameters", file=sys.stderr)
        raise SystemExit(1)
    
    _ensure_env_vars()
    courts, explicit = _configured_courts()
    
    api = EbusyAPI()
    if not api.login(USERNAME, PASSWORD):
        print("Login failed", file=sys.stderr)
        raise SystemExit(1)
    
    data = api.get_reservations(date=date)
    reservations = data.get("reservations", [])
    
    # Filter reservations for the specified time window
    filtered_reservations = []
    for r in reservations:
        try:
            res_start = int(r["fromTime"][:2])
            res_end = int(r["toTime"][:2])
            if not (res_end <= start_hour or res_start >= end_hour):
                filtered_reservations.append(r)
        except (ValueError, KeyError):
            continue
    
    total_courts = len(courts)
    court_status = _build_court_status(filtered_reservations, courts, explicit)
    
    # Calculate availability
    available_count = sum(1 for status in court_status.values() if status["available"])
    unavailable_count = total_courts - available_count
    
    # Output results
    result = {
        "date": date,
        "time_window": f"{start_hour:02d}:{start_min:02d}-{end_hour:02d}:{end_min:02d}",
        "total_courts": total_courts,
        "available_courts": available_count,
        "unavailable_courts": unavailable_count,
        "available": [_court_output(name, info, True)
                      for name, info in (court_status.items() if explicit else sorted(court_status.items()))],
        "unavailable": [_court_output(name, info, False)
                        for name, info in court_status.items() if not info["available"]],
        "status": "success"
    }
    
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    # Check if 'check' command is used
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        check()
    else:
        main()
