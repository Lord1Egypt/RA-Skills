#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web_client — Web 导出工具的通用 HTTP 层（只依赖 requests）。

把导出脚本里反复要写的四件事封装掉：
1. **凭据**：从环境变量或兼容文件读 Cookie，构建带 UA/Referer/X-Requested-With 的 Session。
2. **容错请求**：带重试的 GET/POST，容忍后端返回里未转义的控制字符（`strict=False`）。
3. **分页拉取**：offset/limit 生成器，内置限速、死循环保护（整页重复时报错）。
4. **异步导出任务**：提交 → 轮询 → 下载（内部管理系统"导出全部"按钮的通用形态）。

典型用法
========
    from web_client import load_cookie, make_session, iter_paged, AsyncExportTask

    cookie = load_cookie(None, env_var="WEB_USE_COOKIE")
    s = make_session(cookie, referer="https://example.invalid/list")

    for row in iter_paged(s, "https://example.invalid/api/list", {"view": "demo"},
                          limit_key="limit", offset_key="offset", page_size=1000):
        ...

    task = AsyncExportTask(s, submit_url=..., list_url=..., done_state="1")
    content = task.run(data={"field[]": fields, "view": "demo", "total": n})

命令行：python3 web_client.py --selftest   （仅做离线自测，不发真实请求）
"""
import hashlib
import html as _html
import math
import json
import os
import platform
import re
import sys
import time
from urllib.parse import urlsplit

try:
    import requests
except ImportError:  # pragma: no cover
    sys.exit("缺少依赖 requests，请先安装：pip3 install requests")

def _default_ua():
    """按运行平台生成 UA 的 platform 段。

    固定写 Linux UA 会让 Windows/macOS 用户发出与本机不符的请求头，
    可能触发风控或拿到不同内容，因此按 platform 动态生成。
    """
    s = platform.system()
    if s == "Darwin":
        plat = "Macintosh; Intel Mac OS X 10_15_7"
    elif s == "Windows":
        plat = "Windows NT 10.0; Win64; x64"
    else:
        plat = "X11; Linux %s" % (platform.machine() or "x86_64")
    return ("Mozilla/5.0 (%s) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36" % plat)


DEFAULT_UA = _default_ua()


class CredentialError(Exception):
    """凭据缺失 / 格式错误。"""


class ApiError(Exception):
    """接口返回异常（登录态失效、结构变化、任务失败等）。"""


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
def loads_tolerant(raw):
    """解析后端 JSON，容忍未转义控制字符（裸换行/制表符在某些老系统很常见）。"""
    if isinstance(raw, (bytes, bytearray)):
        text = bytes(raw).decode("utf-8", "ignore")
    else:
        text = raw
    return json.loads(text, strict=False)


def strip_html(v):
    """去 HTML 标签、还原实体、压缩空白（列表接口常返回带标签的富文本）。"""
    if v is None:
        return ""
    s = re.sub(r"<[^>]+>", "", str(v))
    s = _html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------
# 凭据与 Session
# ---------------------------------------------------------------------------
def secure_secret_file(path):
    """把凭据类文件权限收紧为 0600（最佳努力）；返回是否发生了修改。"""
    try:
        if os.stat(path).st_mode & 0o077:
            os.chmod(path, 0o600)
            return True
    except OSError:
        pass
    return False


def load_cookie(path, env_var=None, required=True):
    """读取 Cookie 字符串。优先 env_var 环境变量，其次文件（一行 `k1=v1; k2=v2`）。

    找不到且 required=True 时抛 CredentialError（含可执行的修复提示）。
    """
    if env_var and os.environ.get(env_var):
        return os.environ[env_var].strip()
    # 注意用 isfile 而非 exists：config 里 cookie_file 为空时，join(BASE_DIR, "")
    # 会得到目录路径，exists 对目录也为真 → open() 抛 IsADirectoryError。
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            cookie = f.read().strip()
        if secure_secret_file(path):
            sys.stderr.write(
                "[web_client] Cookie 文件权限过宽，已收紧为 0600: %s\n" % path)
        if cookie:
            return cookie
        if required:
            raise CredentialError("Cookie 文件为空: %s" % path)
    if required:
        raise CredentialError(
            "未找到 Cookie 文件: %s\n获取方式：浏览器登录后 F12 → Network → 任意请求 → "
            "Request Headers → Cookie，整行复制到该文件（格式 k1=v1; k2=v2）。" % path)
    return ""


class OriginError(requests.RequestException):
    """会话试图访问未授权的来源。"""


def _origin(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None:
        raise OriginError("仅支持不含用户信息的 HTTP(S) 地址")
    port = parsed.port if parsed.port is not None else (443 if parsed.scheme == "https" else 80)
    return parsed.scheme, parsed.hostname, port


class OriginSession(requests.Session):
    """一个会话只服务于一个来源。重定向会直接经过 send，必须在这里复核。"""

    def __init__(self, target=None):
        super().__init__()
        self.origin = _origin(requests.Request("GET", target).prepare().url) if target else None
        self.check_path = None

    def _check_origin(self, url):
        origin = _origin(url)
        if self.origin is None:
            self.origin = origin
        elif self.origin != origin:
            raise OriginError("已阻止跨来源请求。请确认目标协议、主机和端口，另建独立授权会话。")

    def prepare_request(self, request):
        prepared = super().prepare_request(request)
        self._check_origin(prepared.url)
        return prepared

    def send(self, request, **kwargs):
        self._check_origin(request.url)
        if self.check_path:
            self.check_path(request.path_url)
        return super().send(request, **kwargs)


def make_session(cookie=None, referer=None, ua=DEFAULT_UA, headers=None, target=None):
    """绑定显式目标、Referer 或首次请求的来源，阻止跨源翻页、下载和重定向。"""
    s = OriginSession(target or referer)
    h = {
        "User-Agent": ua,
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "X-Requested-With": "XMLHttpRequest",
    }
    if referer:
        h["Referer"] = referer
    if cookie:
        h["Cookie"] = cookie
    if headers:
        h.update(headers)
    s.headers.update(h)
    return s


# ---------------------------------------------------------------------------
# 请求（带重试）
# ---------------------------------------------------------------------------
def _sleep_backoff(attempt, base=2, step=3):
    time.sleep(base + attempt * step)


def request_json(session, url, method="get", params=None, data=None, json_body=None,
                 timeout=60, retries=3, rows_key=None, raw=False):
    """发请求并解析 JSON，可重试的错误按间隔退避。

    rows_key: 传入时校验返回 dict 含该 key，缺失即抛 ApiError（登录态失效的典型信号）。
    raw=True: 返回原始 dict/list，不做 rows 校验。
    """
    last_err = None
    for attempt in range(max(1, retries)):
        try:
            r = session.request(method, url, params=params, data=data,
                                json=json_body, timeout=timeout)
            if r.status_code in (401, 403):
                raise ApiError("HTTP %d：请核对登录态和接口权限" % r.status_code)
            if 400 <= r.status_code < 500 and r.status_code != 429:
                raise ApiError("HTTP %d：请求被拒绝，请核对接口参数" % r.status_code)
            r.raise_for_status()
            data_out = loads_tolerant(r.content)
            if rows_key is not None:
                if not isinstance(data_out, dict) or rows_key not in data_out:
                    raise ApiError("接口未返回 %s，请核对登录态及列表字段" % rows_key)
            return data_out if raw else data_out
        except OriginError as exc:
            raise ApiError(str(exc)) from exc
        except ApiError:
            raise
        except Exception as e:
            last_err = e
            if attempt < max(1, retries) - 1:
                _sleep_backoff(attempt)
    raise ApiError("请求失败，请检查接口与网络（%s）" % type(last_err).__name__)


def get_json(session, url, params=None, timeout=60, retries=3, rows_key=None):
    return request_json(session, url, "get", params=params, timeout=timeout,
                        retries=retries, rows_key=rows_key)


def post_json(session, url, params=None, data=None, json_body=None, timeout=120, retries=2):
    return request_json(session, url, "post", params=params, data=data,
                        json_body=json_body, timeout=timeout, retries=retries)


def check_login(session, url, params=None, rows_key="rows", timeout=60, method="get",
                offset_key="offset", limit_key="limit", page_key=None, total_key="total"):
    """轻量探测登录态，返回 (ok, message)。用最小 limit 拉一页即可。"""
    p = dict(params or {})
    p[limit_key] = 1
    p[page_key or offset_key] = 1 if page_key else 0
    try:
        data = request_json(session, url, method=method, params=p, timeout=timeout,
                            rows_key=rows_key, retries=3 if method.lower() == "get" else 1)
    except ApiError as e:
        return False, "登录验证失败: %s" % e
    except Exception as e:
        return False, "网络连接失败: %s" % e
    rows = data.get(rows_key) if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        return False, "接口未返回有效记录，请核对列表字段、筛选条件和登录态"
    total = data.get(total_key) if total_key else None
    return True, "登录态有效（total=%s）" % (total if total is not None else "未知")


# ---------------------------------------------------------------------------
# 分页拉取
# ---------------------------------------------------------------------------
def _page_total(data, total_key):
    if not total_key or not isinstance(data, dict):
        return None
    value = data.get(total_key)
    if value is None:
        return None
    if isinstance(value, str) and value.strip().isdecimal():
        value = int(value)
    if type(value) is not int or value < 0:
        raise ApiError("总数必须为非负整数，请核对 list.total_key")
    return value


def iter_paged(session, url, params=None, page_size=1000, max_items=None,
               offset_key="offset", limit_key="limit", page_key=None,
               rows_key="rows", total_key="total", start_offset=0, start_page=1,
               sleep=0.3, method="get", on_page=None, max_pages=10000,
               require_empty=False, timeout=60):
    """按 offset 或页码逐条取数。总数表示筛选后的原始记录数，含重复项。

    已知总数时按实际条数推进；未知时默认以短页结束，require_empty 要求空页。
    max_items 截取样本，max_pages 是安全上限，意外截断将抛出 ApiError。
    timeout 传给每次分页请求。on_page(offset_or_page, batch, total) 在每个非空页上调用。
    """
    for name, value in (("page_size", page_size), ("max_pages", max_pages)):
        if type(value) is not int or value < 1:
            raise ValueError("%s 必须为正整数" % name)
    if max_items is not None and (type(max_items) is not int or max_items < 1):
        raise ValueError("max_items 必须为正整数")
    if type(sleep) not in (int, float) or not math.isfinite(sleep) or sleep < 0.3:
        raise ValueError("API 翻页间隔 delay 必须是至少 0.3 秒的有限数值")
    position_key = page_key or offset_key
    if not position_key or not limit_key or position_key == limit_key:
        raise ValueError("分页位置和每页条数必须配置不同的参数名")

    consumed = (start_page - 1) * page_size if page_key else start_offset
    yielded = 0
    total = None
    seen = set()
    for index in range(max_pages):
        if index:
            time.sleep(sleep)
        position = start_page + index if page_key else consumed
        query = dict(params or {})
        query[position_key] = position
        query[limit_key] = page_size
        data = request_json(session, url, method, params=query, rows_key=rows_key, timeout=timeout,
                            retries=3 if method.lower() == "get" else 1)
        rows = data.get(rows_key) if isinstance(data, dict) else data
        if not isinstance(rows, list):
            raise ApiError("第 %d 页列表字段不是数组" % (index + 1))
        reported = _page_total(data, total_key)
        if reported is not None:
            if total is not None and reported != total:
                raise ApiError("分页期间总数变化，请固定排序或使用一致快照后重试")
            total = reported
        if not rows:
            if total is not None and consumed != total:
                raise ApiError("提前遇到空页：已取 %d 条，预期 %d 条" % (consumed, total))
            return
        if total is not None and consumed + len(rows) > total:
            raise ApiError("累计记录数超过接口总数，请检查分页和总数字段")
        # 首行重叠仍可能包含新工单。只将完整批次重复视为无法验证的分页。
        payload = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        fingerprint = hashlib.sha256(payload.encode("utf-8")).digest()
        if fingerprint in seen:
            raise ApiError("第 %d 页整页重复，请核对分页参数和排序" % (index + 1))
        seen.add(fingerprint)
        if on_page:
            on_page(position, rows, total)
        for row in rows:
            yield row
            yielded += 1
            if max_items is not None and yielded >= max_items:
                return
        consumed += len(rows)
        if total is not None:
            if consumed == total:
                return
        elif not require_empty and len(rows) < page_size:
            return
    raise ApiError("已达到 max_pages=%d，无法确认取数完整，请核对总数或提高上限" % max_pages)


def fetch_total(session, url, params=None, rows_key="rows", total_key="total", timeout=60):
    """只取总数（limit=1 拉一页即可）。"""
    p = dict(params or {})
    p.setdefault("limit", 1)
    p.setdefault("offset", 0)
    data = get_json(session, url, params=p, timeout=timeout, rows_key=rows_key)
    if isinstance(data, dict):
        return int(data.get(total_key) or 0), (data.get(rows_key) or [None])[0]
    return 0, None


# ---------------------------------------------------------------------------
# 异步导出任务：提交 → 轮询 → 下载
# ---------------------------------------------------------------------------
class AsyncExportTask(object):
    """内部系统"导出全部"按钮的通用形态：POST 提交任务 → 轮询任务列表 → 下载文件。

    参数按目标系统调整（用 F12 抓一次"导出"按钮的请求即可填齐）：
        submit_url / list_url  必填
        rows_key               任务列表接口返回的任务数组 key
        id_key                 任务唯一标识 key（用于区分新旧任务）
        state_key / done_state / fail_state   任务状态字段与取值
        status_key             任务描述字段（失败时含错误信息）
        filepath_key           完成后返回的下载 URL 字段
        success_key/success_value  提交接口的业务成功码（不需要校验时置 None）
    """

    def __init__(self, session, submit_url, list_url, list_params=None,
                 rows_key="rows", id_key="id",
                 state_key="state", done_state="1", fail_state="2",
                 status_key="status", filepath_key="filepath",
                 success_key="status", success_value=20000,
                 timeout=1800, interval=5, verbose=True,
                 submit_method="post"):
        self.s = session
        self.submit_url = submit_url
        self.list_url = list_url
        self.list_params = list_params or {"size": 20, "page": 0}
        self.rows_key, self.id_key = rows_key, id_key
        self.state_key, self.done_state, self.fail_state = state_key, done_state, fail_state
        self.status_key, self.filepath_key = status_key, filepath_key
        self.success_key, self.success_value = success_key, success_value
        self.timeout, self.interval = timeout, interval
        self.verbose = verbose
        self.submit_method = submit_method
        self._before_id = None

    def _log(self, msg):
        if self.verbose:
            print(msg)

    def _latest_id(self):
        try:
            p = dict(self.list_params)
            p["size"] = 1
            p["page"] = 0
            rows = get_json(self.s, self.list_url, params=p, timeout=30).get(self.rows_key) or []
            return rows[0].get(self.id_key) if rows else None
        except Exception:
            return None

    def submit(self, data=None, json_body=None, params=None, max_rows=None):
        """提交导出任务。max_rows: 单次上限（超了直接抛 ApiError 让调用方拆分）。"""
        if max_rows and data and str(data.get("total", "")).isdigit() \
                and int(data["total"]) > max_rows:
            raise ApiError("导出条数 %s 超过单次上限 %d，请缩小筛选范围"
                           % (data["total"], max_rows))
        self._before_id = self._latest_id()
        resp = request_json(self.s, self.submit_url, self.submit_method,
                            params=params, data=data, json_body=json_body, timeout=120)
        if self.success_key and self.success_value is not None:
            if isinstance(resp, dict) and resp.get(self.success_key) != self.success_value:
                raise ApiError("提交导出任务失败: %s (code=%s)"
                               % (resp.get("message"), resp.get(self.success_key)))
        if isinstance(data, dict) and str(data.get("total", "")).isdigit():
            self._log("  导出任务已提交 (%s 条) ..." % data["total"])
        return resp

    def _poll_rows(self):
        rows = get_json(self.s, self.list_url, params=dict(self.list_params),
                        timeout=30).get(self.rows_key) or []
        return rows

    def wait(self, allow_empty=False, empty_markers=("为空", "无数据")):
        """轮询直到任务完成，返回文件 bytes。

        allow_empty=True 时，若任务状态含 empty_markers 之一（如"导出数据为空"）返回 None，
        表示"该数据源没有这批数据"，交给调用方跳过而不是报错。
        """
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            time.sleep(self.interval)
            rows = self._poll_rows()
            task = None
            for row in rows:
                if self._before_id is not None and str(row.get(self.id_key)) == str(self._before_id):
                    continue
                task = row
                break
            if task is None:
                continue  # 新任务还没进列表
            state = str(task.get(self.state_key, ""))
            status = str(task.get(self.status_key, "") or "")
            self._log("    任务 %s: %s (state=%s) ..." % (task.get(self.id_key), status, state))
            if state == self.done_state:
                fp = task.get(self.filepath_key)
                if not fp:
                    raise ApiError("任务完成但无下载路径: %s" % str(task)[:200])
                dl = self.s.get(fp, timeout=300)
                if dl.status_code != 200 or not dl.content:
                    raise ApiError("下载导出文件失败: HTTP %s" % dl.status_code)
                return dl.content
            if state == self.fail_state or "失败" in status or "错误" in status:
                if allow_empty and any(m in status for m in empty_markers):
                    self._log("    该视图无对应数据，跳过。")
                    return None
                raise ApiError("导出任务失败: %s" % status)
        raise ApiError("导出任务超时（%ds 未完成），可到网页「导出记录」查看结果" % self.timeout)

    def run(self, data=None, json_body=None, params=None, max_rows=None,
            allow_empty=False, empty_markers=("为空", "无数据")):
        """提交 + 等待 + 下载，返回 bytes 或 None。"""
        self.submit(data=data, json_body=json_body, params=params, max_rows=max_rows)
        return self.wait(allow_empty=allow_empty, empty_markers=empty_markers)


# ---------------------------------------------------------------------------
# 文件流式下载（文档/附件导出）
# ---------------------------------------------------------------------------
_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def filename_from_disposition(header_value):
    """从 Content-Disposition 头解析原始文件名，正确处理 RFC 5987 百分号编码。

    服务端常见形态：
      filename="report.pdf"
      filename=%E4%B8%AD%E6%96%87.pdf                  （裸百分号编码，不 unquote 会存成乱码名）
      filename*=UTF-8''%E4%B8%AD%E6%96%87.pdf           （RFC 5987 标准形态）
      filename="%E4%B8%AD%E6%96%87.pdf"                 （引号 + 编码，需同时处理）
    两者并存时优先 filename*（标准规定其优先级更高）。解析不出返回 None。
    """
    if not header_value:
        return None
    from urllib.parse import unquote
    star = re.search(r"filename\*\s*=\s*([^']*)'([^']*)'([^;]+)", header_value, re.I)
    if star:
        raw = star.group(3).strip().strip('"').strip()
        return unquote(raw) or None
    plain = re.search(r"filename\s*=\s*\"?([^\";]+)\"?", header_value, re.I)
    if plain:
        raw = plain.group(1).strip()
        if "%" in raw:
            raw = unquote(raw)
        return raw or None
    return None


def safe_filename(name, default="download"):
    """把任意标题洗成跨平台安全的文件名。"""
    name = (name or "").strip().replace("\u200b", "")
    name = _UNSAFE.sub("_", name).strip(" .")
    return (name or default)[:120]


def stream_download(session, url, dest, params=None, chunk=1 << 20, timeout=300,
                    filename_from_header=True):
    """流式下载到 dest（大文件友好）。

    filename_from_header: 目标 URL 无文件名时，尝试从 Content-Disposition 推断；
    此时 dest 传目录即可。返回最终文件路径。
    """
    with session.get(url, params=params, timeout=timeout, stream=True) as r:
        if r.status_code != 200:
            raise ApiError("下载失败 HTTP %s: %s" % (r.status_code, url))
        target = dest
        if os.path.isdir(dest) or dest.endswith(os.sep):
            os.makedirs(dest, exist_ok=True)
            name = os.path.basename(url.split("?")[0]) or "download"
            if filename_from_header:
                name = filename_from_disposition(
                    r.headers.get("Content-Disposition", "")) or name
            target = os.path.join(dest, safe_filename(name))
        d = os.path.dirname(os.path.abspath(target))
        if d:
            os.makedirs(d, exist_ok=True)
        with open(target, "wb") as f:
            for block in r.iter_content(chunk):
                if block:
                    f.write(block)
    return target


# ---------------------------------------------------------------------------
# 自测（离线：只测不依赖网络的部分）
# ---------------------------------------------------------------------------
def _selftest():
    assert strip_html("<b>a &amp; b</b>\n  c") == "a & b c"
    assert loads_tolerant(b'{"a": "x\ny"}')["a"] == "x\ny"
    assert safe_filename('a/b:c*?"<>|') == "a_b_c______"
    assert safe_filename("") == "download"
    # Content-Disposition 文件名解析（含 RFC 5987 百分号编码）
    assert filename_from_disposition('attachment; filename="a.pdf"') == "a.pdf"
    assert filename_from_disposition(
        "attachment; filename=%E4%B8%AD%E6%96%87.pdf") == "中文.pdf"
    assert filename_from_disposition(
        "attachment; filename*=UTF-8''%E4%B8%AD%E6%96%87.pdf") == "中文.pdf"
    assert filename_from_disposition(
        'attachment; filename="%E4%B8%AD%E6%96%87.pdf"') == "中文.pdf"
    # 两者并存时 filename* 优先
    assert filename_from_disposition(
        "attachment; filename=fallback.pdf; "
        "filename*=UTF-8''%E6%AD%A3%E7%A1%AE.pdf") == "正确.pdf"
    assert filename_from_disposition("") is None
    assert filename_from_disposition(None) is None
    assert filename_from_disposition("inline") is None
    s = make_session("k=v", referer="https://h/")
    assert s.headers["Cookie"] == "k=v" and s.headers["Referer"] == "https://h/"
    # v2.7.2：Cookie 文件权限过宽时收紧为 0600
    import tempfile
    tmpd = tempfile.mkdtemp(prefix="wb_cookie_test_")
    try:
        cp = os.path.join(tmpd, ".cookie")
        with open(cp, "w", encoding="utf-8") as f:
            f.write("k=v")
        os.chmod(cp, 0o644)
        assert load_cookie(cp) == "k=v"
        assert (os.stat(cp).st_mode & 0o777) == 0o600, oct(os.stat(cp).st_mode & 0o777)
    finally:
        try:
            os.remove(os.path.join(tmpd, ".cookie"))
            os.rmdir(tmpd)
        except OSError:
            pass
    try:
        load_cookie("/nonexistent/.cookie")
    except CredentialError:
        pass
    else:
        raise AssertionError("应抛出 CredentialError")
    print("web_client selftest OK（网络相关函数需实机验证）")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(__doc__)
