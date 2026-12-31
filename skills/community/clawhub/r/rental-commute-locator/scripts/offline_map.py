#!/usr/bin/env python3
"""City-first offline PMTiles basemap download and MapLibre screenshot.

The city index is bundled with the skill. A city PMTiles file is downloaded
only when that city is first needed, verified by byte size and SHA-256, and
stored in the local cache. Rendering then uses bundled JS and a headless
Chrome/Edge browser; no map tiles are fetched at render time.

Examples:
    python scripts/offline_map.py ensure-city --city 深圳
    python scripts/offline_map.py render --city 深圳 --scene scene.json --out map.png
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import websocket
except ImportError:  # pragma: no cover - checked by check_env.py
    websocket = None

from browser import find_chrome


SKILL_ROOT = Path(__file__).resolve().parent.parent
OFFLINE_DIR = SKILL_ROOT / "assets" / "offline"
INDEX_PATH = OFFLINE_DIR / "cities-index.json"
VENDOR_DIR = OFFLINE_DIR / "vendor"
DEFAULT_CACHE_DIR = Path(
    os.environ.get("DSH_RENTAL_MAP_CACHE")
    or (Path.home() / ".dsh" / "cache" / "rental-commute-maps")
)
USER_AGENT = "DeepSeek-Harness-rental-commute-locator/1.2"
MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".pmtiles": "application/octet-stream",
    ".png": "image/png",
}


class CityNotFound(RuntimeError):
    pass


def _load_index() -> dict:
    if not INDEX_PATH.is_file():
        raise CityNotFound(
            f"城市索引缺失：{INDEX_PATH}。请重新安装 skill 或恢复 assets/offline/cities-index.json。"
        )
    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))


def _find_city(index: dict, query: str) -> dict:
    query = str(query).strip()
    if not query:
        raise CityNotFound("城市名为空。")
    cities = index.get("cities", [])
    if query.isdigit() and len(query) == 6:
        matches = [city for city in cities if str(city.get("adcode")) == query]
    else:
        wanted = {query, query + "市", query + "特别行政区"}
        matches = [city for city in cities if city.get("name") in wanted]
        if not matches:
            matches = [city for city in cities if query in str(city.get("name", ""))]
    if not matches:
        raise CityNotFound(
            f"城市索引里没有找到“{query}”。请用完整城市名或 6 位 adcode，例如“深圳”或 440300。"
        )
    if len(matches) > 1:
        names = "、".join(
            f"{city.get('name')}({city.get('adcode')})" for city in matches[:12]
        )
        raise CityNotFound(
            f"“{query}”匹配到多个城市，请改用完整名称或 adcode：{names}"
        )
    return matches[0]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response, part.open("wb") as output:
            total = int(response.headers.get("Content-Length") or 0)
            done = 0
            last_report = -1
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                done += len(chunk)
                if total:
                    percent = int(done * 100 / total)
                    if percent >= last_report + 10:
                        last_report = percent
                        print(f"下载城市底图 {percent}% ({done}/{total} bytes)", file=sys.stderr)
        part.replace(target)
    except Exception:
        part.unlink(missing_ok=True)
        raise


def ensure_city(
    city: str,
    cache_dir: Path | str | None = None,
    mirror: str | None = None,
) -> dict:
    """Ensure one city PMTiles exists in cache. Returns index entry + path."""
    index = _load_index()
    entry = _find_city(index, city)
    cache = Path(cache_dir).expanduser() if cache_dir else DEFAULT_CACHE_DIR
    source = str(index.get("source", "unknown"))
    path = cache / str(entry["adcode"]) / source / str(entry["file"])
    expected_size = int(entry.get("bytes", 0))
    expected_hash = str(entry.get("sha256", "")).lower()

    if path.is_file():
        if (
            (not expected_size or path.stat().st_size == expected_size)
            and (not expected_hash or _sha256(path) == expected_hash)
        ):
            return {**entry, "path": str(path.resolve()), "cache": str(cache.resolve())}
        path.unlink()

    url = str(entry.get("url") or "")
    if not url:
        raise CityNotFound(f"{entry.get('name')} 没有可下载的底图地址。")
    if mirror:
        url = mirror.rstrip("/") + "/" + url
    print(
        f"首次使用 {entry.get('name')}，下载 {entry.get('bytes', 0) / 1024 / 1024:.1f} MB 离线底图…",
        file=sys.stderr,
    )
    _download(url, path)
    actual_size = path.stat().st_size
    actual_hash = _sha256(path)
    if expected_size and actual_size != expected_size:
        path.unlink(missing_ok=True)
        raise CityNotFound(
            f"底图大小校验失败：期望 {expected_size}，实际 {actual_size}。"
        )
    if expected_hash and actual_hash != expected_hash:
        path.unlink(missing_ok=True)
        raise CityNotFound("底图 SHA-256 校验失败，已删除下载文件。")
    return {**entry, "path": str(path.resolve()), "cache": str(cache.resolve())}


def _free_port() -> int:
    sock = socket.socket()
    try:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]
    finally:
        sock.close()


def _local_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _read_range(path: Path, range_header: str | None) -> tuple[int, int, int]:
    size = path.stat().st_size
    if not range_header:
        return 0, max(0, size - 1), size
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header.strip())
    if not match:
        return 0, max(0, size - 1), size
    start_text, end_text = match.groups()
    if start_text:
        start = int(start_text)
        end = int(end_text) if end_text else size - 1
    else:
        length = int(end_text)
        start = max(0, size - length)
        end = size - 1
    return max(0, start), min(size - 1, end), size


def _start_server(routes: dict[str, Path]) -> tuple[ThreadingHTTPServer, threading.Thread, int]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):
            return

        def do_HEAD(self):
            self._respond(False)

        def do_GET(self):
            self._respond(True)

        def _respond(self, send_body: bool) -> None:
            request_path = urllib.parse.urlparse(self.path).path
            if request_path == "/":
                request_path = "/map.html"
            if request_path not in routes:
                self.send_error(404)
                return
            file_path = routes[request_path]
            if not file_path.is_file():
                self.send_error(404)
                return
            start, end, size = _read_range(file_path, self.headers.get("Range"))
            if start > end:
                self.send_error(416)
                return
            status = 206 if self.headers.get("Range") else 200
            content_type = MIME_TYPES.get(file_path.suffix.lower(), "application/octet-stream")
            length = end - start + 1 if end >= start else 0
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(length))
            self.send_header("Accept-Ranges", "bytes")
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if not send_body:
                return
            with file_path.open("rb") as handle:
                handle.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = handle.read(min(64 * 1024, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)

    class QuietServer(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, request, client_address):
            exc = sys.exc_info()[1]
            if isinstance(exc, (ConnectionResetError, BrokenPipeError, ConnectionAbortedError)):
                return
            super().handle_error(request, client_address)

    server = QuietServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, port


def _launch_chrome(browser: Path, width: int, height: int, debug_port: int, profile: Path, log_path: Path):
    flags = [
        "--headless=new",
        "--no-sandbox",
        "--disable-crash-reporter",
        "--disable-dev-shm-usage",
        "--enable-webgl",
        "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader",
        "--remote-allow-origins=*",
        f"--remote-debugging-port={debug_port}",
        f"--user-data-dir={profile}",
        f"--window-size={width},{height}",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        "about:blank",
    ]
    log_handle = log_path.open("wb")
    process = subprocess.Popen(
        [str(browser), *flags],
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
    )
    return process, log_handle


def _wait_for_page(debug_port: int, timeout: float = 30.0) -> str:
    endpoint = f"http://127.0.0.1:{debug_port}/json/list"
    opener = _local_opener()
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with opener.open(endpoint, timeout=2) as response:
                targets = json.load(response)
            pages = [target for target in targets if target.get("type") == "page"]
            if pages:
                return str(pages[0]["webSocketDebuggerUrl"])
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError("Chrome 没有在预期时间内暴露调试页面。")


def render_city_map(
    city: str,
    scene_path: Path | str,
    output_path: Path | str,
    *,
    width: int = 1400,
    height: int = 1000,
    chrome: str | None = None,
    cache_dir: Path | str | None = None,
    mirror: str | None = None,
    timeout: float = 90.0,
) -> dict:
    """Render a WGS84 scene over the cached city PMTiles and save a PNG."""
    if websocket is None:
        raise RuntimeError(
            "缺少 websocket-client。请在 skill 目录执行：python -m pip install -r requirements.txt"
        )
    browser = find_chrome(chrome)
    if browser is None:
        raise RuntimeError(
            "没有找到 Chrome/Edge。请安装 Chrome/Edge，或用 CHROME_PATH / --chrome 指向浏览器可执行文件。"
        )
    scene = json.loads(Path(scene_path).read_text(encoding="utf-8"))
    if not isinstance(scene, dict):
        raise RuntimeError("scene JSON 最外层必须是对象。")
    output = Path(output_path).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix="rental-map-", ignore_cleanup_errors=True
    ) as temp_text:
        temp = Path(temp_text)
        scene_file = temp / "scene.json"
        scene_file.write_text(json.dumps(scene, ensure_ascii=False), encoding="utf-8")
        profile = temp / "chrome-profile"
        log_path = temp / "chrome.log"

        entry = ensure_city(city, cache_dir=cache_dir, mirror=mirror)
        routes = {
            "/map.html": OFFLINE_DIR / "map.html",
            "/scene.json": scene_file,
            "/city.pmtiles": Path(entry["path"]),
            "/maplibre-gl.js": VENDOR_DIR / "maplibre-gl.js",
            "/maplibre-gl.css": VENDOR_DIR / "maplibre-gl.css",
            "/pmtiles.js": VENDOR_DIR / "pmtiles.js",
            "/basemaps.js": VENDOR_DIR / "basemaps.js",
        }
        server, thread, web_port = _start_server(routes)
        chrome_process = None
        log_handle = None
        ws = None
        try:
            debug_port = _free_port()
            chrome_process, log_handle = _launch_chrome(
                browser, width, height, debug_port, profile, log_path
            )
            ws_url = _wait_for_page(debug_port)
            ws = websocket.create_connection(ws_url, timeout=timeout, suppress_origin=True)
            counter = {"id": 0}

            def cdp(method: str, params: dict | None = None) -> dict:
                counter["id"] += 1
                request_id = counter["id"]
                ws.send(
                    json.dumps(
                        {"id": request_id, "method": method, "params": params or {}}
                    )
                )
                while True:
                    message = json.loads(ws.recv())
                    if message.get("id") != request_id:
                        continue
                    if "error" in message:
                        raise RuntimeError(f"{method}: {message['error']}")
                    return message.get("result", {})

            cdp("Page.enable")
            cdp("Runtime.enable")
            cdp(
                "Emulation.setDeviceMetricsOverride",
                {
                    "width": width,
                    "height": height,
                    "deviceScaleFactor": 1,
                    "mobile": False,
                },
            )
            cdp("Page.navigate", {"url": f"http://127.0.0.1:{web_port}/map.html"})
            deadline = time.time() + timeout
            while True:
                if time.time() > deadline:
                    raise RuntimeError(
                        f"地图等待 idle 超时（{timeout:.0f}s）。请重新运行或检查 Chrome 是否能启用 WebGL。"
                    )
                result = cdp(
                    "Runtime.evaluate",
                    {
                        "expression": (
                            "({idle: window.__MAP_IDLE === true, "
                            "error: window.__MAP_ERROR || null})"
                        ),
                        "returnByValue": True,
                    },
                )
                value = result.get("result", {}).get("value", {})
                if value.get("error"):
                    raise RuntimeError("地图页面错误：" + str(value["error"]))
                if value.get("idle"):
                    break
                time.sleep(0.4)
            screenshot = cdp(
                "Page.captureScreenshot",
                {
                    "format": "png",
                    "fromSurface": True,
                    "captureBeyondViewport": False,
                },
            )
            output.write_bytes(base64.b64decode(screenshot["data"]))
        except Exception as exc:
            log_tail = ""
            try:
                if log_path.is_file():
                    log_tail = log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
            except Exception:
                pass
            if log_tail:
                raise RuntimeError(f"{exc}\nChrome 日志尾部：\n{log_tail}") from exc
            raise
        finally:
            if ws is not None:
                try:
                    ws.close()
                except Exception:
                    pass
            if chrome_process is not None:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(chrome_process.pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                    try:
                        chrome_process.wait(timeout=5)
                    except Exception:
                        chrome_process.kill()
                else:
                    chrome_process.terminate()
                    try:
                        chrome_process.wait(timeout=5)
                    except Exception:
                        chrome_process.kill()
            if log_handle is not None:
                log_handle.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
    return {
        "city": entry.get("name"),
        "adcode": entry.get("adcode"),
        "pmtiles": entry.get("path"),
        "output": str(output),
        "width": width,
        "height": height,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    ensure = subparsers.add_parser("ensure-city", help="下载并校验一个城市的离线 PMTiles")
    ensure.add_argument("--city", required=True)
    ensure.add_argument("--cache-dir")
    ensure.add_argument("--mirror", help="可选的下载镜像前缀，例如 https://v6.gh-proxy.org")

    render = subparsers.add_parser("render", help="用本地城市 PMTiles 渲染 PNG")
    render.add_argument("--city", required=True)
    render.add_argument("--scene", required=True)
    render.add_argument("--out", required=True)
    render.add_argument("--width", type=int, default=1400)
    render.add_argument("--height", type=int, default=1000)
    render.add_argument("--cache-dir")
    render.add_argument("--mirror")
    render.add_argument("--chrome")
    render.add_argument("--timeout", type=float, default=90.0)

    return parser


def main() -> int:
    args = _build_parser().parse_args()
    try:
        if args.command == "ensure-city":
            result = ensure_city(args.city, cache_dir=args.cache_dir, mirror=args.mirror)
        elif args.command == "render":
            result = render_city_map(
                args.city,
                args.scene,
                args.out,
                width=args.width,
                height=args.height,
                chrome=args.chrome,
                cache_dir=args.cache_dir,
                mirror=args.mirror,
                timeout=args.timeout,
            )
        else:  # pragma: no cover - argparse enforces this
            raise RuntimeError("unknown command")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
