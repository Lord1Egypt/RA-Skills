#!/usr/bin/env python3
"""wish CLI — device-code login for agents. No password, no email in the loop."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
import tempfile
import time
import uuid
from email.message import Message
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import NamedTuple

DEFAULT_API = "https://wishwish.ru"
SCOPES = ["wishlist:read", "wishlist:write", "friends:read", "friends:write"]
SANTA_SCOPES = ["santa:read", "santa:write", "santa:mine"]
CONFIG_DIR = Path(os.environ.get("WISH_CONFIG_DIR", Path.home() / ".config" / "wish"))
PROFILE = os.environ.get("WISH_PROFILE", "default")


def api_origin(value: str) -> str:
    from urllib.parse import urlsplit

    error = "Проверьте WISH_API. Нужен адрес HTTPS без пути и учётных данных."
    if not isinstance(value, str) or any(c.isspace() or c == "\\" for c in value):
        raise CliError(error)
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise CliError(error) from exc
    local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
    if (
        not parsed.hostname or parsed.username is not None or port == 0
        or parsed.path not in ("", "/") or parsed.query or parsed.fragment
        or (parsed.scheme != "https" and not (local and parsed.scheme == "http"))
    ):
        raise CliError(error)
    return f"{parsed.scheme}://{parsed.netloc}"


def api_base() -> str:
    """Public lookups can target a different server without sending credentials."""
    return api_origin(os.environ.get("WISH_API") or (load_creds() or {}).get("api", DEFAULT_API))


def profile_api(creds: dict) -> str:
    """Only send credentials to the server used at login."""
    saved = api_origin(creds.get("api", DEFAULT_API))
    override = os.environ.get("WISH_API")
    if override and api_origin(override) != saved:
        raise CliError("WISH_API не совпадает с адресом профиля. Выберите другой WISH_PROFILE.")
    return saved


def creds_path() -> Path:
    name = "credentials.json" if PROFILE == "default" else f"credentials-{PROFILE}.json"
    return CONFIG_DIR / name


def load_creds() -> dict | None:
    path = creds_path()
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise CliError("Профиль повреждён. Запустите python3 wish.py login.") from exc
    if not isinstance(data, dict) or not valid_tokens(data):
        raise CliError("Профиль повреждён. Запустите python3 wish.py login.")
    return data


def valid_tokens(data: dict) -> bool:
    return all(
        isinstance(data.get(key), str) and data[key] for key in ("access_token", "refresh_token")
    )


def save_creds(data: dict) -> None:
    CONFIG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Create owner-only from the first byte, then replace the complete profile.
    fd, name = tempfile.mkstemp(dir=CONFIG_DIR)
    pending = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(data, out, indent=2)
        pending.replace(creds_path())
    finally:
        pending.unlink(missing_ok=True)


def plural(value: int, one: str, few: str, many: str) -> str:
    number = abs(int(value)) % 100
    if 11 <= number <= 14:
        return many
    number %= 10
    if number == 1:
        return one
    if 2 <= number <= 4:
        return few
    return many


class CliError(Exception):
    """A problem the CLI can report without a traceback."""

    def __init__(
        self,
        message: str,
        status: int | None = None,
        *,
        code: int = 1,
        retry_after: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.retry_after = retry_after

    def report(self, as_json: bool) -> int:
        if as_json:
            error = {"message": str(self), "status": self.status}
            if self.retry_after is not None:
                error["retry_after"] = self.retry_after
            emit_json({"error": error})
        else:
            print(self, file=sys.stderr)
            if self.retry_after:
                print(f"Retry-After: {self.retry_after}", file=sys.stderr)
        return self.code


def emit_json(data: object) -> None:
    print(json.dumps(data, ensure_ascii=False))


class TransportError(CliError):
    """A network failure that may be retried while waiting for device login."""


class Reply(NamedTuple):
    status_code: int
    reason_phrase: str
    headers: Message
    content: bytes

    def json(self):
        return json.loads(self.content)


def _send(method, url, headers, body, timeout) -> Reply:
    from http.client import HTTPException
    from urllib.error import HTTPError
    from urllib.request import HTTPRedirectHandler, Request, build_opener

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    try:
        request = Request(url, data=body, headers=headers, method=method)
        try:
            response = build_opener(NoRedirect).open(request, timeout=timeout)
        except HTTPError as error:
            response = error  # Keep status, Retry-After and structured errors.
        with response:
            return Reply(response.status, response.reason, response.headers, response.read())
    except (OSError, HTTPException, ValueError) as exc:
        raise TransportError(f"Ошибка запроса: {type(exc).__name__}") from exc


def _request(method, url, *, headers=None, json_body=None, params=None, photo=None, timeout=20) -> Reply:
    from urllib.parse import urlencode

    headers = dict(headers or {})
    if params:
        url += "?" + urlencode(params)
    if photo is not None:
        from itertools import chain

        boundary = uuid.uuid4().hex
        mime = mimetypes.guess_type(photo.name)[0] or "application/octet-stream"
        prefix = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="gift"\r\n'
            f"Content-Type: {mime}\r\n\r\n"
        ).encode()
        suffix = f"\r\n--{boundary}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        # Open a fresh stream for each attempt, including after a token refresh.
        with photo.open("rb") as handle:
            size = os.fstat(handle.fileno()).st_size
            headers["Content-Length"] = str(len(prefix) + size + len(suffix))
            chunks = chain([prefix], iter(lambda: handle.read(65536), b""), [suffix])
            return _send(method, url, headers, chunks, timeout)
    body = None
    if json_body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(json_body, ensure_ascii=False, allow_nan=False).encode()
    return _send(method, url, headers, body, timeout)


def check_status(response: Reply, *accepted: int) -> None:
    status = response.status_code
    if status in accepted:
        return
    # Do not echo error pages or validation inputs (which can contain credentials).
    try:
        body = response.json()
    except ValueError:
        body = None
    detail = (body.get("detail") or body.get("error")) if isinstance(body, dict) else None
    reason = response.reason_phrase
    if isinstance(detail, str) and detail.isidentifier():
        reason = detail
    elif isinstance(detail, list) and detail and isinstance(detail[0], dict):
        reason = detail[0].get("msg", reason)
    if status == 412:
        reason = "Версия изменилась. Сверьте поля через show перед новой правкой."
    raise CliError(
        f"HTTP {status}: {reason}", status, retry_after=response.headers.get("Retry-After")
    )


def response_data(response: Reply, *accepted: int) -> dict:
    check_status(response, *(accepted or (200,)))
    try:
        data = response.json()
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise CliError("В ответе сервера нет JSON-объекта.", response.status_code)
    return data


def refresh_credentials(base: str, creds: dict) -> None:
    response = _request(
        "POST",
        f"{base}/auth/refresh",
        json_body={"refresh_token": creds["refresh_token"]},
        timeout=20,
    )
    if response.status_code in (400, 401):
        raise CliError("Сессия истекла. Запустите python3 wish.py login.", response.status_code)
    data = response_data(response)
    if not valid_tokens(data):
        raise CliError("В ответе сервера нет токенов.", response.status_code)
    creds.update(access_token=data["access_token"], refresh_token=data["refresh_token"])
    save_creds(creds)


def request_with_refresh(
    method: str,
    path: str,
    *,
    json_body: dict | None = None,
    params: dict | None = None,
    headers: dict | None = None,
    photo: Path | None = None,
) -> Reply:
    creds = load_creds()
    if creds is None:
        raise CliError("Не подключено. Запустите python3 wish.py login.")
    base = profile_api(creds)
    url = f"{base}{path}"
    can_retry = method == "GET" or bool((headers or {}).get("Idempotency-Key"))
    can_refresh = True
    while True:
        auth = {"Authorization": f"Bearer {creds['access_token']}", **(headers or {})}
        response = _request(
            method, url, headers=auth, json_body=json_body, params=params,
            photo=photo, timeout=60 if photo else 20,
        )
        if response.status_code == 401 and can_refresh:
            can_refresh = False
            refresh_credentials(base, creds)
            continue
        if response.status_code in (500, 502, 503, 504) and can_retry:
            can_retry = False
            retry_after = response.headers.get("Retry-After", "1")
            try:
                delay = int(retry_after)
            except ValueError:
                try:
                    delay = parsedate_to_datetime(retry_after).timestamp() - time.time()
                except (ValueError, OverflowError, OSError):
                    delay = 1
            if delay <= 5:
                time.sleep(max(delay, 1))
                continue
        return response


def cmd_login(args: argparse.Namespace) -> int:
    base = api_origin(os.environ.get("WISH_API") or DEFAULT_API)
    label = args.label or "Wishwish CLI"
    scopes = SCOPES + SANTA_SCOPES if args.santa else SCOPES
    started = _request(
        "POST",
        f"{base}/cli/device",
        json_body={"client_label": label, "scopes": scopes},
        timeout=20,
    )
    data = response_data(started)
    required = ("verification_uri_complete", "user_code", "device_code")
    if not all(isinstance(data.get(key), str) and data[key] for key in required):
        raise CliError("Сервис не вернул данные для входа.", started.status_code)
    if not all(isinstance(data.get(key, 0), int) for key in ("interval", "expires_in")):
        raise CliError("Некорректный срок действия кода.", started.status_code)
    link = data["verification_uri_complete"]
    if args.remote:
        print(f"Код: {data['user_code']}")
        print(f"Открыть: {link}", flush=True)
    else:
        import webbrowser

        try:
            opened = webbrowser.open(link)
        except (OSError, webbrowser.Error):  # Errors may contain the verification URL.
            opened = False
        if not opened:
            raise CliError(
                "Браузер не открылся. Выполните login --remote в личном терминале."
            )
        print("Подтвердите подключение в браузере.", flush=True)

    interval = max(3, int(data.get("interval", 5)))
    deadline = time.time() + int(data.get("expires_in", 600))
    while time.time() < deadline:
        time.sleep(interval)
        try:
            polled = _request(
                "POST",
                f"{base}/cli/device/token",
                json_body={"device_code": data["device_code"]},
                timeout=20,
            )
        except TransportError as exc:
            # Network hiccup or a deploy in progress: keep waiting until the deadline.
            print(f"… сеть недоступна ({exc.__class__.__name__}), продолжаю ждать", file=sys.stderr)
            continue

        if polled.status_code in (429, 500, 502, 503, 504):
            retry_after = polled.headers.get("retry-after")
            try:
                wait = int(retry_after) if retry_after else interval
            except ValueError:
                wait = interval
            print(f"… сервис занят ({polled.status_code}), пауза {wait} с", file=sys.stderr)
            time.sleep(min(max(wait, 3), 60))
            continue

        try:
            body = polled.json()
        except ValueError:
            # nginx can answer with HTML while the app restarts.
            print("… сервис перезапускается, продолжаю ждать", file=sys.stderr)
            time.sleep(interval)
            continue

        if not isinstance(body, dict):
            raise CliError("Некорректный ответ при входе.", polled.status_code)
        if polled.status_code == 200:
            if not valid_tokens(body):
                raise CliError("В ответе сервера нет токенов.", polled.status_code)
            save_creds(
                {
                    "api": base,
                    "access_token": body["access_token"],
                    "refresh_token": body["refresh_token"],
                    "expires_in": body.get("expires_in"),
                    "scopes": body.get("scopes", []),
                    "label": label,
                }
            )
            try:
                me = response_data(
                    _request(
                        "GET",
                        f"{base}/api/v1/me",
                        headers={"Authorization": f"Bearer {body['access_token']}"},
                        timeout=20,
                    )
                )
            except CliError:
                me = {}
            name = me.get("account") or me.get("email")
            print(f"Подключено: {name}" if name else "Подключено. Токен сохранён.")
            return 0

        error = body.get("error")
        if error == "authorization_pending":
            continue
        if error == "slow_down":
            interval += 5
            continue
        raise CliError(f"Вход не завершён: {error}", polled.status_code)

    raise CliError("Код истёк. Запустите python3 wish.py login заново.")


def cmd_whoami(args: argparse.Namespace) -> int:
    me = response_data(request_with_refresh("GET", "/api/v1/me"))
    if args.json:
        emit_json(me)
        return 0
    print(f"{me.get('account') or me.get('email')}  (профиль {PROFILE}, {api_base()})")
    print("scopes: " + ", ".join(me.get("scopes", [])))
    return 0


def cmd_logout(args: argparse.Namespace) -> int:
    if not creds_path().exists():
        raise CliError("И так не подключено.")
    creds_path().unlink(missing_ok=True)
    if args.json:
        emit_json({"logged_out": True})
        return 0
    print("Токены удалены локально.")
    return 0


def _upload_photo(path: str) -> str:
    response = request_with_refresh("POST", "/api/v1/uploads", photo=Path(path))
    media_id = response_data(response, 201).get("media_id")
    if not isinstance(media_id, str) or not media_id:
        raise CliError("Сервер не вернул media_id.", response.status_code)
    return media_id


def _check_photo(path: str, key: str | None) -> None:
    if key is not None:
        raise CliError(
            "При повторе локальные фото получат новые media_ids. "
            "Для --idempotency-key используйте готовые media_ids.",
            code=2,
        )
    if not isinstance(path, str) or not Path(path).is_file():
        raise CliError("Укажите путь к файлу фото.", code=2)


def _read_items(path: str, key: str | None) -> list[dict]:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        # JSON requires finite numbers and UTF-8. Fail before uploading anything.
        json.dumps(raw, allow_nan=False, ensure_ascii=False).encode()
    except (OSError, ValueError, RecursionError) as exc:
        raise CliError(
            "Не удалось прочитать --items. Проверьте путь и JSON в UTF-8.", code=2
        ) from exc
    items = raw.get("items") if isinstance(raw, dict) else raw
    if not isinstance(items, list) or len(items) > 200:
        raise CliError("Нужен массив до 200 подарков или объект с массивом items.", code=2)
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise CliError(f"items[{index}] должен быть объектом.", code=2)
        media = item.get("media_ids", [])
        if not isinstance(media, list) or not all(isinstance(mid, str) for mid in media):
            raise CliError(f"items[{index}].media_ids должен быть массивом строк.", code=2)
        if len(media) + ("photo" in item) > 3:
            raise CliError(f"items[{index}]: не больше трёх фото на подарок.", code=2)
        if "photo" in item:
            _check_photo(item["photo"], key)
    return items


def _key_header(key: str | None) -> dict[str, str]:
    return {"Idempotency-Key": key or str(uuid.uuid4())}


def cmd_new(args: argparse.Namespace) -> int:
    items = _read_items(args.items, args.idempotency_key) if args.items is not None else []
    for item in items:
        if "photo" in item:
            item.setdefault("media_ids", []).append(_upload_photo(item.pop("photo")))

    payload: dict = {"title": args.title, "visibility": args.visibility, "items": items}
    if args.date:
        payload["event_date"] = args.date
    if args.occasion:
        payload["occasion"] = args.occasion
    if args.description:
        payload["description"] = args.description
    if args.timezone:
        payload["timezone"] = args.timezone

    response = request_with_refresh(
        "POST",
        "/api/v1/wishlists",
        json_body=payload,
        headers=_key_header(args.idempotency_key),
    )
    data = response_data(response, 201)
    if args.json:
        emit_json(data)
        return 0
    count = data.get("items_count", 0)
    noun = plural(count, "подарок", "подарка", "подарков")
    print(f"Вишлист {data['id']} · {count} {noun}")
    for item in data.get("items", []):
        print(f"  · {item['title']}")
    print(f"Ссылка: {data['share_url']}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    photos = args.photo or []
    if len(photos) > 3:
        raise CliError("Не больше трёх фото на подарок", code=2)
    if not 1 <= args.quantity <= 99:
        raise CliError("Передайте --quantity от 1 до 99.", code=2)
    if not any((args.url, args.title, photos)):
        raise CliError("Нужен хотя бы --url, --title или --photo", code=2)
    item: dict = {"desire": args.desire}
    if args.url:
        item["url"] = args.url
    if args.title:
        item["title"] = args.title
    item["currency"] = args.currency
    if args.quantity != 1:
        item["quantity"] = args.quantity
    if args.price:
        item["price"] = args.price
    if args.description:
        item["description"] = args.description
    if photos:
        for photo in photos:
            _check_photo(photo, args.idempotency_key)
        item["media_ids"] = [_upload_photo(path) for path in photos]

    response = request_with_refresh(
        "POST",
        f"/api/v1/wishlists/{args.wishlist}/items",
        json_body={"items": [item]},
        headers=_key_header(args.idempotency_key),
    )
    data = response_data(response, 200, 201, 207)
    failed = response.status_code == 207 or bool(data.get("failed"))
    if args.json:
        emit_json(data)
        return 1 if failed else 0
    if failed:
        raise CliError(
            f"Добавлено: {data['count']}. Отклонено: {data['failed']}", response.status_code
        )
    created = data["created"][0]
    print(f"Добавлено: {created['title']} · {created['desire']} · {format_price(created)}")
    return 0


def format_price(item: dict) -> str:
    price = item.get("price")
    if price is None or price == "":
        return "цена не указана"
    currency = item.get("currency", "RUB")
    unit = {"RUB": "₽", "USD": "$", "EUR": "€"}.get(currency, currency)
    return f"{price} {unit}"


def cmd_ls(args: argparse.Namespace) -> int:
    response = request_with_refresh(
        "GET",
        "/api/v1/wishlists",
        params={"limit": args.limit, "offset": args.offset},
    )
    data = response_data(response)
    if args.json:
        emit_json(data)
        return 0
    if not data["items"]:
        print("Пока нет вишлистов.")
        return 0
    for wishlist in data["items"]:
        print(
            f"{wishlist['id']}  {wishlist['title'][:38]:38}  "
            f"{wishlist.get('items_count', 0):>3} {plural(wishlist.get('items_count', 0), 'подарок', 'подарка', 'подарков'):<8} {wishlist['share_url']}"
        )
    return 0


def cmd_share(args: argparse.Namespace) -> int:
    response = request_with_refresh("GET", f"/api/v1/wishlists/{args.wishlist}")
    data = response_data(response)
    if not data.get("share_url"):
        raise CliError("В ответе нет ссылки на список.", response.status_code)
    if args.json:
        emit_json(
            {
                "id": data.get("id", args.wishlist),
                "slug": data.get("slug"),
                "share_url": data["share_url"],
            }
        )
        return 0
    print(data["share_url"])
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    response = request_with_refresh(
        "POST",
        "/api/v1/import",
        json_body={"url": args.url, "visibility": args.visibility},
    )
    data = response_data(response, 201)
    if args.json:
        emit_json(data)
        return 0
    print(f"Импортировано: {data['imported']} подарков, пропущено: {data['skipped']}")
    print(f"Ссылка: {data['share_url']}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    response = request_with_refresh(
        "GET",
        f"/api/v1/wishlists/{args.wishlist}",
        params={"items_limit": args.items_limit, "items_offset": args.items_offset},
    )
    data = response_data(response)
    if args.json:
        emit_json(data)
        return 0

    count = data.get("items_count", len(data.get("items", [])))
    noun = plural(count, "подарок", "подарка", "подарков")
    print(f"{data['title']} · {count} {noun}")
    if data.get("event_date"):
        print(f"Дата: {data['event_date']}")
    if data.get("occasion"):
        print(f"Повод: {data['occasion']}")
    print(f"Видимость: {data.get('visibility', 'link')}")
    for item in data.get("items", []):
        print(f"  · {item['title']} · {item.get('desire', 'want')} · {format_price(item)}")
    print(f"Ссылка: {data['share_url']}")
    return 0


def cmd_edit(args: argparse.Namespace) -> int:
    payload: dict = {}
    if args.title:
        payload["title"] = args.title
    if args.date:
        payload["event_date"] = args.date
    if args.occasion:
        payload["occasion"] = args.occasion
    if args.description:
        payload["description"] = args.description
    if args.visibility:
        payload["visibility"] = args.visibility
    if args.timezone:
        payload["timezone"] = args.timezone
    if not payload:
        raise CliError(
            "Нечего менять: передайте --title, --date, --occasion, --description, "
            "--visibility или --timezone",
            code=2,
        )

    path = f"/api/v1/wishlists/{args.wishlist}"
    version = args.if_match
    if version is None:
        current = response_data(request_with_refresh("GET", path))
        version = current.get("version")
    if type(version) is not int or version < 1:
        raise CliError(
            "Для изменения нужна версия списка. Проверьте show.",
            code=2 if args.if_match is not None else 1,
        )
    response = request_with_refresh(
        "PATCH",
        path,
        json_body=payload,
        headers={"If-Match": str(version)},
    )
    data = response_data(response)
    if args.json:
        emit_json(data)
        return 0
    print(f"Изменено: {data['title']} · версия {data.get('version')}")
    return 0


def cmd_rm(args: argparse.Namespace) -> int:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.wishlist):
        raise CliError("Нужен id вишлиста", code=2)
    if not sys.stdin.isatty():
        raise CliError("Подтвердите удаление в личном терминале или на сайте.", code=2)
    print(f"Для удаления вишлиста введите его id {args.wishlist}", file=sys.stderr, flush=True)
    if sys.stdin.readline().strip() != args.wishlist:
        raise CliError("Удаление отменено.", code=2)
    response = request_with_refresh("DELETE", f"/api/v1/wishlists/{args.wishlist}")
    check_status(response, 204)
    if args.json:
        emit_json({"deleted": True, "id": args.wishlist})
        return 0
    print(f"Удалено: {args.wishlist}")
    return 0


class Parser(argparse.ArgumentParser):
    def __init__(self, *, interactive=False, **kwargs):
        super().__init__(allow_abbrev=False, **kwargs)
        if interactive:
            return
        self.add_argument(
            "--json",
            action="store_true",
            default=argparse.SUPPRESS,
            help="печатать JSON-объект (кроме интерактивного login)",
        )

    def error(self, message: str) -> None:
        raise CliError(message, code=2)


def _idempotency_key(raw: str) -> str:
    if not 1 <= len(raw) <= 120 or not all("!" <= char <= "~" for char in raw):
        raise argparse.ArgumentTypeError("нужно 1–120 печатных символов ASCII без пробелов")
    return raw


def _private_input(prompt: str, limit: int) -> str:
    if not sys.stdin.isatty():
        return sys.stdin.readline(limit + 3).strip()
    import getpass

    try:
        return getpass.getpass(prompt).strip()
    except EOFError:
        return ""


def _santa_code(value: str, base: str) -> str:
    prefix = base + "/santa/join#code="
    code = value.removeprefix(prefix)
    if not re.fullmatch(r"[a-zA-Z0-9 -]{1,64}", code):
        raise CliError("Передайте полную ссылку с #code= или код организатора через stdin.", code=2)
    return code


def cmd_open(args: argparse.Namespace) -> int:
    """Resolve an original shared link, never follow arbitrary URLs or accept an invite."""
    link = _private_input("Ссылка Wishwish: ", 2048)
    base = api_base()
    if len(link) > 2048 or not (link == base or link.startswith(base + "/")):
        raise CliError("Передайте ссылку этого сервиса через stdin.", code=2)
    path = link[len(base) :]
    route = path.partition("#")[0].partition("?")[0]
    if route in ("", "/", "/agents", "/skill.md", "/SKILL.md", "/install"):
        result = {"kind": "home", "guide": base + "/skill.md"}
    elif match := re.fullmatch(r"/w/([a-zA-Z0-9_-]{1,128})", route):
        data = response_data(
            _request("GET", f"{base}/api/v1/public/wishlists/{match[1]}", timeout=20)
        )
        result = {"kind": "wishlist", "wishlist": data}
    elif route == "/santa/join":
        code = _santa_code(link, base)
        result = {"kind": "santa", "guide": base + "/static/santa.md"}
        profile = load_creds()
        if not profile or ("scopes" in profile and "santa:read" not in profile["scopes"]):
            result.update(required_scope="santa:read", login="python3 wish.py login --santa")
        else:
            result["conditions"] = response_data(
                request_with_refresh("POST", "/api/v1/santa/inspect", json_body={"code": code})
            )
    elif re.fullmatch(r"/f/[A-Za-z0-9_-]{10,128}", path):
        result = {"kind": "friend", "requires_confirmation": True}
    else:
        raise CliError("Нужна ссылка на сайт, вишлист или приглашение.", code=2)
    return _print_result(result, args.json)


def _invite_options(cmd):
    delivery = cmd.add_mutually_exclusive_group(required=True)
    delivery.add_argument("--invite-file", type=Path, help="новый личный файл для ссылки")
    delivery.add_argument("--show-invite", action="store_true", help="показать в личном терминале")


def _send_invite(args, path, payload, status):
    def issue():
        return response_data(request_with_refresh("POST", path, json_body=payload), status)

    if args.show_invite:
        return issue()
    if os.name != "posix":
        raise CliError("Для выдачи приглашения используйте сайт.", code=2)
    # Reserve the destination before a POST that can invalidate the previous link.
    with open(
        args.invite_file, "x", encoding="utf-8",
        opener=lambda name, flags: os.open(name, flags, 0o600),
    ) as dest:
        data = issue()
        key = "link" if args.cmd == "friends" else "invite_url"
        if not isinstance(data.get(key), str) or not data[key]:
            raise CliError("Сервис не вернул ссылку. Проверьте приглашение на сайте.")
        dest.write(data[key] + "\n")
    return {"expires_at": data["expires_at"]} if key == "link" else {"game": data["game"]}


def friends_parser(sub):
    group = sub.add_parser("friends", help="дружба и лента подарков")
    actions = group.add_subparsers(dest="action", required=True)
    for action, hint in (
        ("list", "показать друзей и их ID"),
        ("invite", "создать одноразовую ссылку на 7 дней"),
        ("accept", "принять ссылку-приглашение со стандартного ввода"),
        ("remove", "удалить из друзей по ID из friends list"),
        ("feed", "показать события друзей"),
    ):
        cmd = actions.add_parser(action, help=hint, description=hint)
        cmd.set_defaults(func=cmd_friends)
        if action == "invite":
            _invite_options(cmd)
        elif action == "remove":
            cmd.add_argument("friend_id", type=uuid.UUID)
        elif action == "feed":
            cmd.add_argument("--limit", type=int, default=50, help="от 1 до 200 событий")
            cmd.add_argument("--offset", type=int, default=0, help="сколько событий пропустить")


def cmd_friends(args: argparse.Namespace) -> int:
    path = "/api/v1/friends"
    if args.action == "list":
        result = response_data(request_with_refresh("GET", path))
    elif args.action == "invite":
        data = _send_invite(args, path + "/invites", None, 201)
        result = {key: data[key] for key in ("link", "expires_at") if key in data}
    elif args.action == "accept":
        prefix = api_base() + "/f/"
        link = _private_input("Ссылка-приглашение: ", len(prefix) + 128)
        match = re.fullmatch(re.escape(prefix) + r"([A-Za-z0-9_-]{10,128})", link)
        if not match:
            raise CliError("Передайте ссылку из этого сервиса одной строкой через stdin.", code=2)
        result = response_data(
            request_with_refresh("POST", path + "/accept", json_body={"token": match[1]})
        )
    elif args.action == "remove":
        check_status(request_with_refresh("DELETE", f"{path}/{args.friend_id}"), 204)
        result = {"removed": True, "id": str(args.friend_id)}
    else:
        if not 1 <= args.limit <= 200 or args.offset < 0:
            raise CliError("Нужны --limit от 1 до 200 и --offset от 0.", code=2)
        params = {"limit": args.limit, "offset": args.offset}
        result = response_data(request_with_refresh("GET", "/api/v1/feed", params=params))
    return _print_result(result, args.json)


def _print_result(result: dict, as_json: bool) -> int:
    if as_json:
        emit_json(result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


# Static routes only. Never put invitation codes in process arguments or URLs.
SANTA = {
    "list": ("GET", "", "мои игры"),
    "create": ("POST", "", "создать игру и один раз получить приглашение"),
    "inspect": ("POST", "/inspect", "условия игры по коду из stdin"),
    "join": ("POST", "/join", "вступить по коду из stdin и выбрать подарки"),
    "status": ("GET", "/{game}", "проверить готовность и версию состава"),
    "edit": ("PUT", "/{game}", "обновить все условия до старта"),
    "invite": ("POST", "/{game}/invite", "отозвать старое приглашение и создать новое"),
    "select": ("PUT", "/{game}/selection", "выбрать желания или вступить организатору"),
    "remove": ("DELETE", "/{game}/members/{member}", "исключить участника до старта"),
    "leave": ("POST", "/{game}/leave", "выйти из игры до старта"),
    "draw": ("POST", "/{game}/draw", "провести жеребьёвку для подтверждённого состава"),
    "mine": ("GET", "/{game}/mine", "личная карточка получателя"),
    "ask": ("POST", "/{game}/ask", "задать получателю один анонимный вопрос"),
    "answer": ("POST", "/{game}/answer", "ответить на вопрос дарителя"),
    "handoff": ("PUT", "/{game}/handoff", "показать Санте способ получения или скрыть его"),
    "received": ("POST", "/{game}/received", "подтвердить получение своего подарка"),
    "finish": ("POST", "/{game}/finish", "завершить обмен и закрыть карточки"),
    "cancel": ("POST", "/{game}/cancel", "отменить игру и закрыть карточки"),
}


def santa_parser(sub):
    parser = sub.add_parser("santa", help="Тайный Санта (подключение через login --santa)")
    actions = parser.add_subparsers(dest="action", required=True)
    for action, (_, path, hint) in SANTA.items():
        cmd = actions.add_parser(action, help=hint, description=hint)
        cmd.set_defaults(func=cmd_santa)
        if action in ("create", "invite"):
            _invite_options(cmd)
        for field in ("game", "member"):
            if "{" + field + "}" in path:
                cmd.add_argument(field, type=uuid.UUID)
        if action in ("create", "edit"):
            cmd.add_argument("--title", required=True)
            cmd.add_argument("--organizer-name", required=True)
            cmd.add_argument("--budget", required=True)
            cmd.add_argument("--currency", default="RUB")
            cmd.add_argument("--join-until", required=True, metavar="YYYY-MM-DD")
            cmd.add_argument("--exchange-date", required=True, metavar="YYYY-MM-DD")
            cmd.add_argument("--timezone", default="Europe/Moscow")
        elif action in ("join", "select"):
            cmd.add_argument("--name", required=True)
            cmd.add_argument("--wishlist", required=True, type=uuid.UUID)
            cmd.add_argument(
                "--item",
                required=True,
                type=uuid.UUID,
                action="append",
                help="повторите для каждого выбранного подарка",
            )
        elif action == "handoff":
            cmd.add_argument("method", choices=("meeting", "organizer", "pickup", "clear"))
        elif action in ("ask", "answer"):
            cmd.add_argument("question", choices=("handmade", "surprise", "digital"))
            if action == "answer":
                cmd.add_argument("answer", choices=("yes", "no"))
        elif action == "draw":
            cmd.add_argument("--version", type=int, required=True, help="версия из status")
            cmd.add_argument(
                "--exclude",
                action="append",
                type=uuid.UUID,
                nargs=2,
                metavar=("FIRST", "SECOND"),
                help="не дарят друг другу, укажите два ID участников из status",
            )


def cmd_santa(args: argparse.Namespace) -> int:
    action = args.action
    method, path = SANTA[action][:2]
    payload = {}
    if action in ("create", "edit"):
        payload = {
            field: getattr(args, field)
            for field in (
                "title",
                "organizer_name",
                "budget",
                "currency",
                "join_until",
                "exchange_date",
                "timezone",
            )
        }
    elif action in ("join", "select"):
        payload = {
            "name": args.name,
            "wishlist_id": str(args.wishlist),
            "item_ids": list(map(str, args.item)),
        }
    elif action == "handoff":
        payload = {"handoff": None if args.method == "clear" else args.method}
    elif action in ("ask", "answer"):
        payload = {"question": args.question}
        if action == "answer":
            payload["answer"] = args.answer == "yes"
    elif action == "draw":
        payload = {"version": args.version}
        if args.exclude:
            payload["excluded_pairs"] = [[str(a), str(b)] for a, b in args.exclude]
    if action in ("inspect", "join"):
        raw = _private_input("Код или ссылка приглашения: ", 2048)
        payload["code"] = _santa_code(raw, api_base())
    url = "/api/v1/santa" + path.format(**vars(args))
    if action in ("create", "invite"):
        result = _send_invite(args, url, payload or None, 201 if action == "create" else 200)
        return _print_result(result, args.json)
    response = request_with_refresh(method, url, json_body=payload or None)
    if action in ("leave", "ask", "answer"):
        check_status(response, 204)
        result = {"left": True} if action == "leave" else {"ok": True}
    elif action == "list":
        check_status(response, 200)
        try:
            games = response.json()
        except ValueError:
            games = None
        if not isinstance(games, list):
            raise CliError("Не удалось прочитать список игр.", response.status_code)
        result = {"count": len(games), "items": games}
    else:
        result = response_data(response, 200)
    return _print_result(result, args.json)


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        prog="python3 wish.py",
        description="wish — вишлисты для агентов: подключение, списки, подарки, ссылки",
        epilog='Пример: python3 wish.py new "Подарки" --items items.json --json',
    )
    parser.set_defaults(json=False)
    parser.add_argument("--version", action="version", version="wish 0.7.0")
    sub = parser.add_subparsers(dest="cmd", required=True)

    login = sub.add_parser("login", interactive=True, help="подключить устройство по коду")
    login.add_argument(
        "--remote", action="store_true", help="показать код и ссылку, не открывая браузер"
    )

    login.add_argument("--santa", action="store_true", help="запросить доступ к Тайному Санте")
    login.add_argument("--label", default="", help="имя устройства в списке доступов")
    login.set_defaults(func=cmd_login)

    link = sub.add_parser("open", help="прочитать ссылку из stdin без брони или вступления")
    link.set_defaults(func=cmd_open)

    whoami = sub.add_parser("whoami", help="кто я и какие права")
    whoami.set_defaults(func=cmd_whoami)

    logout = sub.add_parser("logout", help="удалить локальные токены")
    logout.set_defaults(func=cmd_logout)

    new = sub.add_parser(
        "new",
        help="создать вишлист, можно сразу с подарками",
        description="Создаёт список с подарками. Локальные фото загружаются отдельно. Схема items есть в OpenAPI.",
    )
    new.add_argument("title")
    new.add_argument("--date", default="", help="дата события, YYYY-MM-DD")
    new.add_argument("--occasion", default="")
    new.add_argument("--description", default="")
    new.add_argument(
        "--visibility",
        default="link",
        choices=["link", "friends", "public", "private"],
    )
    new.add_argument("--timezone", default="", help="IANA-зона, например Europe/Moscow")
    new.add_argument("--items", help="JSON-файл с массивом подарков, photo — локальный путь")
    new.set_defaults(func=cmd_new)

    add = sub.add_parser(
        "add",
        help="добавить подарок в вишлист",
        description="Добавляет один подарок. Нужен хотя бы --url, --title или --photo.",
    )
    add.add_argument("wishlist", help="id вишлиста")
    add.add_argument("--url", default="", help="ссылка на товар")
    add.add_argument("--title", default="", help="название; можно не указывать, если есть ссылка")
    add.add_argument("--price", default="", help="цена числом, без валюты")
    add.add_argument("--currency", default="RUB", choices=["RUB", "USD", "EUR"])
    add.add_argument("--quantity", type=int, default=1, help="сколько хочется, 1–99")
    add.add_argument("--description", default="", help="комментарий, размер, цвет")
    add.add_argument(
        "--desire",
        default="want",
        choices=["most", "want", "nice", "bonus"],
        help="насколько хочется",
    )
    add.add_argument(
        "--photo",
        action="append",
        default=[],
        help="путь к изображению, до трёх раз",
    )
    add.set_defaults(func=cmd_add)
    for cmd in (new, add):
        cmd.add_argument(
            "--idempotency-key",
            type=_idempotency_key,
            help="для повторов одного и того же запроса без локальных фото (1–120 символов ASCII без пробелов)",
        )

    ls = sub.add_parser("ls", help="список вишлистов")
    ls.add_argument("--limit", type=int, default=50)
    ls.add_argument("--offset", type=int, default=0)
    ls.set_defaults(func=cmd_ls)

    show = sub.add_parser("show", help="показать вишлист и подарки")
    show.add_argument("wishlist")
    show.add_argument("--items-limit", type=int, default=200)
    show.add_argument("--items-offset", type=int, default=0)
    show.set_defaults(func=cmd_show)

    edit = sub.add_parser(
        "edit",
        help="изменить название, дату или видимость",
        description="Меняет только переданные поля.",
    )
    edit.add_argument("wishlist")
    edit.add_argument("--if-match", type=int, help="изменить только проверенную версию из show")
    edit.add_argument("--title", default="")
    edit.add_argument("--date", default="", help="дата события, YYYY-MM-DD")
    edit.add_argument("--occasion", default="")
    edit.add_argument("--description", default="")
    edit.add_argument(
        "--visibility", default="", choices=["", "link", "friends", "public", "private"]
    )
    edit.add_argument("--timezone", default="", help="IANA-зона события")
    edit.set_defaults(func=cmd_edit)

    imp = sub.add_parser(
        "import",
        help="импортировать публичный список Followish",
        description="Переносит подарки из публичной ссылки Followish. Брони и имена не переносятся.",
    )
    imp.add_argument("url", help="https://followish.io/mywishlist/<14 символов>")
    imp.add_argument(
        "--visibility",
        default="link",
        choices=["link", "public", "private"],
        help="кто увидит импортированный список",
    )
    imp.set_defaults(func=cmd_import)

    rm = sub.add_parser("rm", help="удалить вишлист после подтверждения в терминале")
    rm.add_argument("wishlist")
    rm.set_defaults(func=cmd_rm)

    share = sub.add_parser("share", help="показать ссылку (не меняет её)")
    share.add_argument("wishlist")
    share.set_defaults(func=cmd_share)

    friends_parser(sub)
    santa_parser(sub)
    argv = sys.argv[1:] if argv is None else argv
    try:
        args, extra = parser.parse_known_args(argv)
        if extra:
            # argparse would include private invitation links in its error.
            raise CliError("Лишние аргументы. Проверьте команду через --help.", code=2)
        if args.cmd == "login" and args.json:
            raise CliError("Вход интерактивный. Запустите login без --json.", code=2)
        return args.func(args)
    except CliError as exc:
        return exc.report("--json" in argv)
    except OSError as exc:
        return CliError(f"Ошибка файла: {exc.strerror}").report("--json" in argv)


if __name__ == "__main__":
    raise SystemExit(main())
