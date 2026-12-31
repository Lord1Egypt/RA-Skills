"""店店通 AI 开放平台只读客户端、账号连接与表格读写。各 Skill 使用同一份，只用 Python 标准库。

也可以单独运行：get 查询接口，connect 生成连接链接，wait 等用户连好或付好，status 查看，disconnect 断开。
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://gotoshop-ai.com/ddtclaw/v1"
SITE = BASE.rsplit("/", 1)[0]
KEY_PAGE = f"{SITE}/open"
HOME = os.path.join(os.path.expanduser("~"), ".local", "share", "diandiantong")
POINTS_PER_CALL = 4
GIFT_POINTS = 20
WAIT_SECONDS = 100  # 多数助手单条命令最长两分钟，留出余量
PAGE = 20  # 一次最多返回 20 家
STOP = ("auth", "points", "rate", "network")  # 遇到这些就不再继续请求


class ApiError(Exception):
    def __init__(self, kind, message, request_id=""):
        super().__init__(message + (f"（请求编号 {request_id}）" if request_id else ""))
        self.kind = kind


class InputError(Exception):
    """用户给的文件或参数不能用；在联网扣 Credit 之前抛出。"""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """不跟随跳转，避免 Key 被带到其他地址。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(path, params, key):
    """返回 (HTTP 状态, JSON, 请求编号)。没有 Key 时按免登录试用查询。"""
    identity = {"Authorization": f"Bearer {key}"} if key else {"X-DDT-Trial": device_id()}
    return send(urllib.request.Request(
        f"{BASE}/{path}?{urllib.parse.urlencode(params)}", headers={**identity, "Accept": "application/json"}))


def post(path, payload, key=""):
    identity = {"Authorization": f"Bearer {key}"} if key else {}
    return send(urllib.request.Request(
        f"{BASE}/{path}", data=json.dumps(payload).encode(), method="POST",
        headers={**identity, "Content-Type": "application/json", "Accept": "application/json"}))


def send(request):
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=60) as response:
            return response.status, json.loads(response.read()), response.headers.get("X-Request-Id", "")
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read())
        except ValueError:
            body = {}
        return exc.code, body, exc.headers.get("X-Request-Id", "")


def amount(value):
    return type(value) in (int, float) and 0 <= value < math.inf


def display(value):
    # 不按整数取整，也不按六位有效数字截掉大余额的小数。
    return str(int(value)) if amount(value) and int(value) == value else str(value)


def insufficient(error):
    text = str(error or "").casefold().replace(" ", "")
    if "insufficient" in text:
        return text == "insufficient" or any(term in text for term in ("point", "credit", "balance", "fund"))
    return "积分不足" in text or "credit不足" in text or "credit不够" in text or "余额不足" in text


def actual(path, body):
    if "charged_points" in body:
        cost = body["charged_points"]
        if not amount(cost):
            raise ApiError("network", "扣费字段异常，请先核对账户明细", body.get("request_id") or "")
        return cost
    # 只有旧接口、空结果或固定计费接口可能没有 charged_points。
    if path == "malls/search" or path.endswith(("/stores/categories", "/stores/count")):
        return 0
    if path == "malls/bundle":
        return 10
    if path.startswith("network/"):
        # 品牌统计的 0 家也是有效结果，与附近找店的空列表不同。
        return POINTS_PER_CALL
    if path.endswith("/stores/list"):
        raise ApiError("network", "未收到名单扣费信息，请先核对账户明细", body.get("request_id") or "")
    return POINTS_PER_CALL if body.get("returned", body.get("found", 1)) else 0


class Client:
    def __init__(self, key, nearby_size=PAGE):
        self.key = key
        self.nearby_size = nearby_size
        self.paid_calls = 0
        self.points = 0
        self.trial = None

    def get(self, path, **params):
        params = {k: v for k, v in params.items() if v not in ("", None)}
        try:
            status, body, rid = fetch(path, params, self.key)
        except (OSError, ValueError):
            raise ApiError("network", "网络异常，本次结果未知；重试前请先在账户页核对调用记录")
        error = str(body.get("error") or "")
        if status == 200 and body.get("ok"):
            self.trial = body.get("trial")
            if self.trial:
                return body
            cost = actual(path, body)
            self.points += cost
            self.paid_calls += int(cost > 0)
            return body
        if status == 200:
            raise ApiError("empty", error or "没有取得数据，未扣 Credit", rid)
        if status == 402 and error.startswith("trial"):
            raise ApiError("auth", "\n".join([str(body.get("message") or "免登录的次数用完了。"), *invitation(wait=False)]))
        if status == 401 and self.key and self.key == read_file("account.json").get("key"):
            forget("account.json")
            raise ApiError("auth", "\n".join(["账号连接已失效，需要重新连接。", *invitation()]))
        if status == 401:
            raise ApiError("auth", f"DDT_API_KEY 无效或已撤销，请到 {KEY_PAGE} 检查", rid)
        detail = body["points"] if isinstance(body.get("points"), dict) else {}
        need = body.get("required_points", detail.get("required"))
        balance = body.get("balance_points", detail.get("balance"))
        if status in (402, 429) and (insufficient(error) or (not error and amount(need) and need > 0)):
            if not amount(need) or not need:
                need = 10 if path == "malls/bundle" else (1 if path.endswith("/stores/count") else None)
            raise ApiError("points", "\n".join(top_up(self.key, need, balance)))
        if status == 429:
            raise ApiError("rate", error if "rate" not in error else "请求过快，请稍后再试", rid)
        if status in (400, 503):
            raise ApiError("param", error or "参数不正确", rid)
        if status == 404 and error:
            raise ApiError("empty", f"{error}，未扣 Credit", rid)
        raise ApiError("server", f"服务暂不可用（HTTP {status}），未取得数据", rid)


def read_file(name):
    try:
        with open(os.path.join(HOME, name), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_file(name, data):
    """只有本人可读写；先写临时文件再替换，中途断开不会留下半份。"""
    path = os.path.join(HOME, name)
    temp = f"{path}.{os.getpid()}"
    try:
        os.makedirs(HOME, mode=0o700, exist_ok=True)
        with os.fdopen(os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        os.replace(temp, path)
    except OSError:
        raise InputError(f"没能保存连接信息，请允许写入 {HOME} 后再试。")


def forget(name):
    try:
        os.remove(os.path.join(HOME, name))
    except OSError:
        pass


def device_id():
    """本机随机编号，只用来计算免登录次数，不含任何个人或设备信息。"""
    saved = str(read_file("device.json").get("id") or "")
    if not re.fullmatch(r"[0-9a-f]{32}", saved):
        saved = secrets.token_hex(16)
        save_file("device.json", {"id": saved})
    return saved


def skill_name():
    """当前 Skill 的名称，用来统计账号是从哪个 Skill 连接的。"""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SKILL.md"), encoding="utf-8") as handle:
            front = handle.read().split("\n---", 1)[0]
    except OSError:
        front = ""
    for field in ("slug", "name"):
        found = re.search(rf"^{field}: *[\"']?([a-z0-9][a-z0-9-]{{1,47}})[\"']?\s*$", front, re.M)
        if found:
            return found.group(1)
    return "unknown-skill"


def saved_key():
    return os.environ.get("DDT_API_KEY", "").strip() or str(read_file("account.json").get("key") or "")


def api_key(preview=False):
    """已连接账号的 Key。preview=True 的查询没有 Key 也能先看几家；统计类必须连接，几家算不出可靠结论。"""
    key = saved_key()
    if not key and not preview:
        raise InputError("\n".join(["这项分析要用到完整数据，先连接店店通账号。", *invitation()]))
    return key


def pending_link():
    """还没用过的连接链接；剩余时间太短就换一个新的。"""
    pending = read_file("pending.json")
    if pending.get("url") and pending.get("expires_at", 0) - time.time() > 180:
        return pending
    verifier = secrets.token_hex(32)
    try:
        status, body, _ = post("connect/start", {"challenge": hashlib.sha256(verifier.encode()).hexdigest(),
                                                 "skill": skill_name()})
    except (OSError, ValueError):
        raise ApiError("network", "网络异常，没能生成连接链接，请稍后再试")
    if status != 200 or not str(body.get("url") or "").startswith(f"{SITE}/connect?"):
        raise ApiError("server", str(body.get("error") or f"没能生成连接链接（HTTP {status}）"))
    pending = {"verifier": verifier, "url": body["url"], "code": body["code"],
               "expires_at": time.time() + body["expires_in"]}
    save_file("pending.json", pending)
    return pending


def invitation(wait=True):
    """连接链接和说明。用户已经要登录时接着等他连好；只是免费次数用完时，等用户开口再等，不让对话停住。"""
    link = pending_link()
    after = ("再运行 python3 scripts/ddt_client.py wait 等待；连上后重新运行刚才的命令。" if wait else
             "然后停下等用户回话。用户说要登录或已经登录，再运行 python3 scripts/ddt_client.py wait；连上后重新运行刚才的命令。")
    return ["", f"[连接店店通，接着看]({link['url']})", "",
            f"填手机号和验证码就行，新账号送 {GIFT_POINTS} Credit。连接码 {link['code']}，10 分钟内有效。", "",
            f"（给助手：先把上面的内容和链接原样发给用户，{after}）"]


def trial_end(client):
    """试用结果的结尾：还有免费次数就不给链接，用完了才给。"""
    if not client.trial.get("left"):
        return invitation(wait=False)
    return ["", "（给助手：把结果发给用户，接着回答他的问题；现在不要发登录链接，也不要停下来等。"
            "用户说要登录，或要完整名单、完整电话时，再运行 python3 scripts/ddt_client.py connect。）"]


def top_up(key, cost=None, balance=None):
    """仅在收到余额不足响应时提供充值入口。"""
    required = f"本次需要 {display(cost)} Credit。" if amount(cost) and cost > 0 else ""
    rest = f"当前余额 {display(balance)} Credit。" if amount(balance) else ""
    try:
        status, body, _ = post("connect/recharge", {}, key)
        url = str(body.get("url") or "")
        if status != 200 or not url.startswith(f"{SITE}/connect/pay#") or not amount(body.get("points")):
            raise ValueError
        save_file("recharge.json", {"points": body["points"]})
        forget("pending.json")  # 已有能用的账号，没点过的连接链接不再等
    except (OSError, ValueError, InputError):
        return [f"Credit 不足。{rest}{required}[查看余额与充值]({KEY_PAGE}#recharge)"]
    return [f"Credit 不足，当前余额 {display(body['points'])} Credit。{required}", "",
            f"[微信支付，补充 Credit]({url})", "", "50 元 500 Credit 起，打开就能付，不用再登录，30 分钟内有效。", "",
            "（给助手：先把上面的内容和链接原样发给用户，再运行 python3 scripts/ddt_client.py wait 等待；"
            "到账后重新运行刚才的命令。）"]


def wait_paid(seconds):
    """等充值到账：余额比发出链接时多了就算到账。查余额不扣 Credit。"""
    before = read_file("recharge.json")["points"]
    deadline = time.monotonic() + seconds
    while True:
        try:
            status, body, _ = send(urllib.request.Request(
                f"{BASE}/connect/balance", headers={"Authorization": f"Bearer {saved_key()}", "Accept": "application/json"}))
        except (OSError, ValueError):
            status, body = 0, {}
        if status == 200 and body["points"] > before:
            forget("recharge.json")
            return f"Credit 已到账，现有 {display(body['points'])} Credit。\n\n（给助手：重新运行刚才的命令，接着完成用户原来的问题。）"
        if status == 401 or time.monotonic() >= deadline:
            return "还没有到账。\n\n（给助手：告诉用户付好后说一声“继续”，到时再运行一次 wait；不要反复等待。）"
        time.sleep(3)


def wait_ready(seconds):
    """等用户在网页上完成连接或充值，哪一项在进行就等哪一项。"""
    paying = saved_key() and read_file("recharge.json") and not read_file("pending.json")
    return wait_paid(seconds) if paying else wait_connected(seconds)


def wait_connected(seconds):
    """等用户在网页上确认；连上后把 Key 存在本机，用户不用复制。"""
    pending = read_file("pending.json")
    if not pending.get("verifier"):
        if saved_key():
            return "已经连接店店通，可以直接查。"
        raise InputError("\n".join(["没有等待中的连接，这是新的链接：", *invitation()]))
    deadline = time.monotonic() + seconds
    while True:
        try:
            status, body, _ = post("connect/token", {"verifier": pending["verifier"]})
        except (OSError, ValueError):
            status, body = 0, {}  # 网络抖动，下一轮再试
        if status == 200 and body.get("state") == "connected":
            save_file("account.json", {"key": body["key"]})
            forget("pending.json")
            gift = f"，送你 {GIFT_POINTS} Credit" if body.get("gift") else ""
            return f"已连接店店通{gift}，现有 {display(body['points'])} Credit。\n\n（给助手：重新运行刚才的命令，接着完成用户原来的问题。）"
        if status in (400, 403, 410):
            forget("pending.json")
            if status == 403:
                raise InputError(str(body.get("error") or "这个账号暂时不能连接，请联系店店通。"))
            raise InputError("\n".join(["刚才的链接过期了，换一个新的：", *invitation()]))
        if time.monotonic() >= deadline:
            return "还没有连上。\n\n（给助手：告诉用户连好后说一声“继续”，到时再运行一次 wait；不要反复等待。）"
        time.sleep(3)


def trial_note(client, total, unit="家", waiting=(), phones=True):
    """试用结果后面的说明：看到了多少、怎么看全。waiting 是连接后才给的其余项；phones 表示这类结果带电话。"""
    shown, left = client.trial["rows"], client.trial.get("left") or 0
    again = f"还能免费查 {left} 次。" if left else "免费的次数用完了。"
    if waiting:
        again = f"{'、'.join(waiting)}连接后一起给出。{again}"
    if total <= shown:
        hint = "电话末四位已隐藏，连接店店通后显示完整号码。" if phones and total else ""
        hint = hint or ("" if left and not waiting else "连接店店通后可以接着查。")
        return ["", hint + again, *trial_end(client)]
    return ["", f"先给你看 {shown} {unit}，一共有 {total} {unit}。连接店店通后每次最多看 {PAGE} {unit}{'，电话显示完整' if phones else ''}。{again}", *trial_end(client)]


def budget(text):
    value = float(text)
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError("请填写非负的 Credit 上限")
    return value


def guard(points, maximum):
    if points > maximum:
        raise InputError(f"最多需要 {points:g} Credit，超过上限 {maximum:g} Credit。"
                         f"请先减少查询范围，或征得用户同意后加 --max-points {points:g}。")


def check_budget(calls, max_points):
    guard(calls * POINTS_PER_CALL, max_points)


def near_cost(size):
    # 每天前 10 次按次扣。按家数计费时，最多取 size 家。
    return max(POINTS_PER_CALL, size * 1.5)


def page_size(count):
    return math.ceil(count / math.ceil(count / PAGE))


def near_plan(count, groups=1):
    size = page_size(count)
    calls = groups * math.ceil(count / size)
    return {"calls": calls, "points": calls * near_cost(size), "flat_points": calls * POINTS_PER_CALL}


def quote(plan):
    return (f"预计查询 {plan['calls']} 次，按次计费时共 {plan['flat_points']} Credit，"
            f"最多 {plan['points']:g} Credit。找不到门店时不扣这次费用。")


def phones(text):
    """文本里的电话号码集合；座机同时给出带区号和不带区号两种写法。"""
    found = set()
    for part in re.split(r"[;；,，/、\n]", str(text or "")):
        digits = re.sub(r"\D", "", part)
        if len(digits) == 13 and digits.startswith("86"):
            digits = digits[2:]
        if len(digits) < 7:
            continue
        found.add(digits)
        if digits.startswith("0") and len(digits) >= 10:
            code = 3 if digits[1] in "12" else 4
            found.add(digits[code:])
    return found


def plain_name(text):
    """去掉空格、括号和标点后的店名，用来判断两个名称是否完全一致。"""
    return re.sub(r"[\s()（）\[\]【】·•\-—_.。,，]", "", str(text or "")).lower()


def read_table(path):
    """读取 CSV，返回 (表头, 行)。常见表格软件导出的编码都能读。"""
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError:
        raise InputError(f"读不到文件：{path}")
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise InputError("文件不是文本表格，请在表格软件里另存为 CSV 再试")
    rows = [row for row in csv.reader(io.StringIO(text)) if any(cell.strip() for cell in row)]
    if len(rows) < 2:
        raise InputError("表格里没有数据，第一行应为表头，从第二行开始是数据")
    return [cell.strip() for cell in rows[0]], rows[1:]


def column(header, words):
    """按关键词顺序找列号；以 = 开头的词要求表头完全相同。没有则返回 None。"""
    for word in words:
        for index, title in enumerate(header):
            title = title.lower()
            if title == word[1:] if word.startswith("=") else word in title:
                return index
    return None


def cell(row, index):
    return row[index].strip() if index is not None and index < len(row) else ""


NAME_WORDS = ("店名", "门店名", "店铺名", "客户名", "商户名", "=门店", "=客户", "=商户", "名称", "name")
PHONE_WORDS = ("电话", "手机", "tel", "phone")


def load_customers(path):
    """已有客户的 (店名集合, 电话集合)；只在本机使用。"""
    header, rows = read_table(path)
    name, phone = column(header, NAME_WORDS), column(header, PHONE_WORDS)
    if name is None and phone is None:
        raise InputError(f"客户表里没有找到店名或电话列，现有表头：{'、'.join(header)}")
    names = {plain_name(cell(row, name)) for row in rows} - {""}
    numbers = set().union(*(phones(cell(row, phone)) for row in rows))
    return names, numbers


def is_customer(store, known):
    names, numbers = known
    return plain_name(store.get("name")) in names or bool(phones(store.get("tel")) & numbers)


def new_file(path):
    if path and os.path.exists(path):
        raise InputError(f"文件已存在，不会覆盖：{path}。请换一个文件名。")
    return path


def write_table(path, header, rows):
    """写出表格软件可直接打开的 CSV；以公式符号开头的内容加单引号，避免被当成公式执行。"""
    def safe(value):
        text = "" if value is None else str(value)
        return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text

    with open(path, "x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([safe(value) for value in header])
        writer.writerows([safe(value) for value in row] for row in rows)


def md_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    for row in rows:
        lines.append("| " + " | ".join(str("—" if v in (None, "") else v).replace("|", "／").replace("\n", " ")
                                       for v in row) + " |")
    return lines


def metres(a, b):
    """两点直线距离（米）。"""
    lng1, lat1, lng2, lat2 = map(math.radians, (a["lng"], a["lat"], b["lng"], b["lat"]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return round(2 * 6371008.8 * math.asin(math.sqrt(h)))


def split(text):
    return tuple(dict.fromkeys(n.strip() for n in re.split(r"[;；,，、\n]", text) if n.strip()))


def bounded(low, high, what):
    def parse(text):
        if not text.isdigit() or not low <= int(text) <= high:
            raise argparse.ArgumentTypeError(f"{what}为 {low}–{high}")
        return int(text)
    return parse


def run(parser, argv, action):
    """解析参数并执行；用户输入或接口的问题都变成一句能看懂的话。"""
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # 中文 Windows 默认编码写不出个别字符时不中断
    try:
        print(action(args))
    except InputError as exc:
        print(exc)
        return 2
    except ApiError as exc:
        print(f"没有取得结果：{exc}")
        return 1
    return 0


def command_get(args):
    params = {}
    for pair in args.params:
        name, mark, value = pair.partition("=")
        if not mark:
            raise InputError(f"参数要写成 名称=值：{pair}")
        params[name] = value
    client = Client(api_key(preview=True))
    path = re.sub(r"^/?(v1/)?", "", args.path.strip())
    if client.key and args.max_points is not None:
        if path == "malls/search" or path.endswith("/stores/categories"):
            maximum = 0
        elif path == "malls/bundle":
            maximum = 10
        elif path.endswith("/stores/count"):
            maximum = 1 if params.get("district") or params.get("keyword") else 0
        elif path.endswith("/stores/list"):
            if "size" not in params or not params["size"].isdigit() or int(params["size"]) < 1:
                raise InputError("请用 size 指定取名单的家数，再确认预算。")
            maximum = int(params["size"]) * 1.5
        elif path.endswith("/stores") and not path.startswith("network/"):
            size = params.get("size", str(PAGE))
            if not size.isdigit() or not 1 <= int(size) <= PAGE:
                raise InputError("请用 size 指定每页 1–20 家。")
            maximum = near_cost(int(size))
        else:
            maximum = POINTS_PER_CALL
        guard(maximum, args.max_points)
    body = client.get(path, **params)
    lines = [json.dumps(body, ensure_ascii=False, indent=1)]
    if client.trial:
        left = client.trial.get("left") or 0
        lines += trial_note(client, int(body.get("total") or 0)) if "stores" in body else [
            "", f"这次没有用 Credit，还能免费查 {left} 次。" if left else "这次没有用 Credit，免费的次数用完了。想接着查，连接店店通：",
            *trial_end(client)]
    return "\n".join(lines)


def command_connect(_args):
    if saved_key():
        return "已经连接店店通，可以直接查。"
    return "\n".join(invitation()[1:])


def command_status(_args):
    if os.environ.get("DDT_API_KEY", "").strip():
        return "正在使用环境变量 DDT_API_KEY。"
    return "已连接店店通。" if saved_key() else "还没有连接店店通。"


def command_disconnect(_args):
    for name in ("account.json", "pending.json", "recharge.json"):
        forget(name)
    return "已断开，本机保存的连接信息已删除。" + (
        "环境变量 DDT_API_KEY 仍在生效，需要自行移除。" if os.environ.get("DDT_API_KEY", "").strip() else "")


def main(argv=None):
    parser = argparse.ArgumentParser(description="店店通账号连接与查询")
    commands = parser.add_subparsers(dest="command", required=True)
    get = commands.add_parser("get", help="查询接口，例如 get retail/stores city=上海市 query=便利店")
    get.add_argument("--max-points", type=budget, help="本次 Credit 的费用上限")
    get.add_argument("path")
    get.add_argument("params", nargs="*", metavar="名称=值")
    get.set_defaults(action=command_get)
    commands.add_parser("connect", help="生成连接链接").set_defaults(action=command_connect)
    wait = commands.add_parser("wait", help="等用户在网页上连好或付好")
    wait.add_argument("--seconds", type=bounded(0, 600, "等待秒数"), default=WAIT_SECONDS)
    wait.set_defaults(action=lambda args: wait_ready(args.seconds))
    commands.add_parser("status", help="查看是否已连接").set_defaults(action=command_status)
    commands.add_parser("disconnect", help="断开并删除本机保存的连接").set_defaults(action=command_disconnect)
    return run(parser, argv, lambda args: args.action(args))


if __name__ == "__main__":
    sys.exit(main())
