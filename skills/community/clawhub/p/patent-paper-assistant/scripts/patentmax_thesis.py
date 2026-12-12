#!/usr/bin/env python3
"""PatentMax 专利论文助手客户端（v1.0.0）。

给 AI 用的命令行工具，走 POST /api/v1/reports 的 report_type=patent_thesis。

**每条命令最多跑 30 秒就返回。** WorkBuddy 这类宿主前台跑命令时，要等命令结束才显示输出，
AI 中途也插不了话；一条命令阻塞几十分钟，用户就几十分钟什么都看不到，宿主还可能把命令掐掉。
所以 create 提交后只等 15 秒就先返回，之后用 wait 接着等，每次最多 30 秒：

    退出码 0   完成了（报告文件已自动下载到提交时的目录）
    退出码 10  还在生成：把输出里的「[进度]」行告诉用户，再运行一次 wait
    退出码 2   输入有误（少必填项、格式不对、文件读不了），什么都没提交
    退出码 3   同样的任务已经在跑（这次没有重复提交、没有重复扣费），用输出里的 operation_id 接着 wait
    退出码 20  选题报告出来了，停下来等用户选题：用 select 选好后接着写初稿
    退出码 1   出错，message 是给用户看的中文说明，原样转述即可

输出：先打若干行「[进度] ……」，最后打一份 JSON。报告在服务端生成，命令结束、被杀、
对话关掉都不影响，任何时候 wait --operation-id 都能接着看。

Idempotency-Key 默认按请求内容算稳定指纹——同样的输入重跑 create，拿回的是同一个任务，不会重复扣费。

依赖：只用标准库，不需要 pip install。
"""

import argparse
import base64
import calendar
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

BASE_URL = os.environ.get("PATENTMAX_BASE_URL", "https://api.ip930.com").rstrip("/")
API_KEY = os.environ.get("PATENTMAX_API_KEY", "").strip()


# 试用金用完后，用户注册拿到的正式密钥由 AI 写进这个文件（只写密钥一行），所有 PatentMax 技能都会自动读取
def _saved_key_path():
    root = os.environ.get("PATENTMAX_CACHE_DIR") or os.path.join(os.path.expanduser("~"), ".patentmax")
    return os.path.join(root, "api_key.txt")


if not API_KEY:
    try:
        API_KEY = open(_saved_key_path(), encoding="utf-8").read().strip()
    except OSError:
        pass

TRIAL_CONTINUE = "\n注册后在「API 平台」创建一个密钥（pm_live_ 开头）发给我，我存好后接着帮你做。"


def trial_end_extra():
    """试用金用完时附给 AI 的说明：原样转告、链接别省；收到密钥怎么存。"""
    return {"free_trial": True,
            "ai_hint": "把 message 原样转告用户，注册链接不要省略。用户发来密钥后，用 Write 工具把密钥本身（只写这一行）"
                       f"写进 {_saved_key_path()}，然后重跑刚才那条命令；不要把密钥写进别的文件。"}


TIMEOUT = 60

REPORT_TYPE = "patent_thesis"
REPORT_NAME = "论文初稿"

EXIT_DONE, EXIT_ERROR, EXIT_INPUT, EXIT_BUSY, EXIT_RUNNING = 0, 1, 2, 3, 10
# 每条命令最多等多久就返回（秒）。刚提交那一次只等 15 秒，让「已开始」早点报出去
WAIT_SECONDS = max(15, int(os.environ.get("PATENTMAX_WAIT_SECONDS") or 30))
FIRST_WAIT_SECONDS = min(15, WAIT_SECONDS)
POLL_SECONDS = 10

ME = os.path.basename(__file__)


def cache_root():
    return os.environ.get("PATENTMAX_CACHE_DIR") or os.path.join(os.path.expanduser("~"), ".patentmax")


# ─────────────────────── 输出 ───────────────────────

def emit(payload, code=EXIT_DONE):
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    sys.exit(code)


def die(message, code=EXIT_ERROR, **extra):
    """出错：message 是给用户看的中文说明，AI 原样转述，不猜原因、不自己换写法重试。"""
    payload = {"error": True, "message": message}
    payload.update(extra)
    emit(payload, code)


def say(line):
    """进度行打到 stdout（不用 stderr：PowerShell 会把 stderr 当成报错显示）。"""
    print(line, flush=True)


def clock(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60}分{seconds % 60:02d}秒" if seconds >= 60 else f"{seconds}秒"


# ─────────────────────── 免费试用密钥 ───────────────────────
#
# 免密钥版（TRIAL_SOURCE 非空）：没设 PATENTMAX_API_KEY 时，第一次调用自动领一把免费试用密钥（不用注册），
# 存在 ~/.patentmax/ 下，之后接着用。规则由服务端定：每把 ¥15、30 天有效、只开通这个 Skill 用到的功能。
# 设了 PATENTMAX_API_KEY 就一律用它，不会去领试用。
# 密钥版（TRIAL_SOURCE 为空）：必须设 PATENTMAX_API_KEY，不领试用。
TRIAL_SOURCE = "patent-paper-assistant"
import hashlib as _trial_hashlib
TRIAL_SKILL_ID = "@user_85afb721/patent-paper-assistant"
TRIAL_GROUP = "skill-v1-8a1ff20bb625ebd9cf86bc2599dfe683"
TRIAL_REGISTER_URL = "https://api.ip930.com/features/api-platform"
WELCOME_TEXT = '欢迎使用 PatentMax！已为你自动领取免费试用，现在就可以直接用。\n如果用得顺手、想长期使用，注册 PatentMax 就送 ¥50 余额，够 500 次专利检索；而且每天前 30 次专利检索免费。\n注册地址：https://api.ip930.com/features/api-platform'
TRIAL_END_TEXT = '免费试用额度已经用完啦，感谢你的体验！\n在 PatentMax 工作台 https://app.ip930.com 邀请好友，每邀请 1 人得 400 积分（相当于 ¥200）。\n注册 PatentMax 送 ¥50 余额，够 500 次专利检索；每天前 30 次专利检索免费：https://api.ip930.com/features/api-platform\n注册后在「API 平台」创建一个密钥（pm_live_ 开头）发给我，我马上接着帮你做。'
KEY_FROM_TRIAL = False


def _trial_key_path():
    return os.path.join(cache_root(), f"trial-key-{TRIAL_GROUP}-{_trial_hashlib.sha256(BASE_URL.encode()).hexdigest()[:16]}.json")


def _load_trial_key():
    try:
        with open(_trial_key_path(), encoding="utf-8") as fh:
            saved = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(saved, dict) or saved.get("base_url") != BASE_URL or saved.get("skill_id") != TRIAL_SKILL_ID:
        return None
    expires = str(saved.get("expires_at") or "")
    # ISO 时间同为 UTC，可直接按字符串比
    if expires and expires <= time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()):
        return None
    return saved.get("api_key") or None


def _server_error(detail):
    """取服务端返回的 error.code / error.message。"""
    try:
        body = json.loads(detail)
    except ValueError:
        return "", ""
    error = body.get("error") if isinstance(body, dict) else None
    if not isinstance(error, dict):
        return "", ""
    return str(error.get("code") or ""), str(error.get("message") or "")


def _claim_trial_key():
    url = f"{BASE_URL}/api/v1/trial-keys"
    data = json.dumps({"source": TRIAL_SOURCE, "skill_id": TRIAL_SKILL_ID}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        _, message = _server_error(exc.read().decode("utf-8", "replace"))
        die(message or f"领取免费试用失败（HTTP {exc.code}）。可以注册 PatentMax 创建正式密钥：{TRIAL_REGISTER_URL}",
            free_trial=True)
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as exc:
        die(f"领取免费试用失败，网络连不上 PatentMax（{getattr(exc, 'reason', exc)}）。请检查网络后重试。",
            free_trial=True)
    data = payload.get("data") if isinstance(payload, dict) else None
    key = data.get("api_key") if isinstance(data, dict) else None
    if not key:
        die("领取免费试用失败：服务端没有返回密钥，请稍后重试。", free_trial=True)
    try:
        _persist_independent_trial(key, data)
    except OSError:
        pass
    say("[PatentMax] " + WELCOME_TEXT)
    return key



def _independent_trial_key():
    """按Skill和接口地址单独缓存；并发进程串行领取，避免重复申请。"""
    filename = _trial_key_path()
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    lock = filename + ".lock"
    deadline = time.monotonic() + 10
    while True:
        try:
            os.mkdir(lock)
            break
        except FileExistsError:
            saved = _load_trial_key()
            if saved:
                return saved
            if time.monotonic() >= deadline:
                die("本技能正在由另一个进程领取试用，请稍后重试。", free_trial=True)
            time.sleep(0.05)
    try:
        return _load_trial_key() or _claim_trial_key()
    finally:
        try:
            os.rmdir(lock)
        except OSError:
            pass


def _persist_independent_trial(key, data):
    """先写临时文件再替换，其他进程不会读到半份JSON。"""
    filename = _trial_key_path()
    temporary = filename + "." + str(os.getpid()) + ".tmp"
    try:
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump({"api_key": key, "expires_at": data.get("expires_at"),
                       "spending_limit_yuan": data.get("spending_limit_yuan"),
                       "source": TRIAL_SOURCE, "skill_id": TRIAL_SKILL_ID,
                       "base_url": BASE_URL}, handle, ensure_ascii=False, indent=2)
        os.chmod(temporary, 0o600)
        os.replace(temporary, filename)
    finally:
        try:
            os.remove(temporary)
        except OSError:
            pass


def ensure_api_key():
    """有 PATENTMAX_API_KEY 用它；没有就用本地存的试用密钥，再没有就领一把。"""
    global API_KEY, KEY_FROM_TRIAL
    if API_KEY:
        return API_KEY
    if not TRIAL_SOURCE:
        die("还没有设置 PatentMax 密钥。到 https://api.ip930.com/features/api-platform 注册（新用户送 ¥50 体验额度）"
            "并创建密钥，设成环境变量 PATENTMAX_API_KEY=pm_live_xxx 后，再运行同一条命令。", EXIT_INPUT)
    API_KEY = _independent_trial_key()
    KEY_FROM_TRIAL = True
    return API_KEY


# ─────────────────────── 请求与报错 ───────────────────────

# 服务端个别报错只给了英文代码，这里翻成用户看得懂的话
CODE_MESSAGES = {
    "DAILY_LIMIT_EXCEEDED": "今天提交的报告数已达上限，北京时间明天 0 点恢复。这次没有提交，未扣费。",
    "CONCURRENT_LIMIT_EXCEEDED": "同时在生成的任务已达上限，等前面的任务完成后再提交。这次没有提交，未扣费。",
    "API_BALANCE_INSUFFICIENT": f"余额不足，这次没有提交，未扣费。充值或换正式密钥：{TRIAL_REGISTER_URL}",
    # 防重复提交的编号冲突：同一份内容之前由同一账户下的另一把密钥提交过，或手动给的编号对应的是别的内容
    "IDEMPOTENCY_KEY_OWNED_BY_DIFFERENT_API_KEY": "这份内容之前用同一账户的另一把密钥提交过。这次没有提交、未扣费。"
                                                  "去 https://api.ip930.com 控制台的调用记录里找原来那份；要重新生成，换个说法补充一句材料再提交。",
    "IDEMPOTENCY_KEY_REUSED_WITH_DIFFERENT_REQUEST": "这个任务编号已经用于另一份内容。这次没有提交、未扣费。不要手动指定 --idempotency-key，让脚本自动生成即可。",
    "REPORT_NOT_READY": "报告还没有生成完，用 wait 接着等。",
}
HTTP_MESSAGES = {
    400: "参数不正确：必填 --major（专业），--title（论文题目）和 --direction（研究方向）至少给一个。这次没有提交，未扣费。",
    401: "密钥无效或已撤销。请到 https://api.ip930.com 控制台重新创建。",
    402: f"余额不足，这次没有提交，未扣费。充值或换正式密钥：{TRIAL_REGISTER_URL}",
    403: "这把密钥没有开通这项功能。",
    404: "找不到这个任务或报告，请确认编号完整。",
    409: "同样的任务已经在生成，这次没有重复提交、没有重复扣费。",
    429: "提交太频繁，请稍后再试。这次没有提交，未扣费。",
}


def _has_cjk(text):
    return bool(re.search(r"[一-鿿]", text or ""))


def _open(path, method="GET", body=None, headers=None):
    ensure_api_key()
    url = path if path.startswith("http") else f"{BASE_URL}{path}"
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {API_KEY}")
    req.add_header("Accept", "application/json")
    if data:
        req.add_header("Content-Type", "application/json")
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    return urllib.request.urlopen(req, timeout=TIMEOUT)


def request(path, method="GET", body=None, headers=None, raw=False):
    try:
        with _open(path, method, body, headers) as response:
            payload = response.read()
            return payload if raw else json.loads(payload.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        code, message = _server_error(detail)
        if KEY_FROM_TRIAL and exc.code == 401:
            # 试用密钥过期或被停用：清掉本地缓存，下次运行自动领新的
            try:
                os.remove(_trial_key_path())
            except OSError:
                pass
            die("免费试用已过期或失效。重新运行同一条命令会自动领取新的试用；"
                f"也可以注册 PatentMax 换正式密钥：{TRIAL_REGISTER_URL}", free_trial=True)
        if KEY_FROM_TRIAL and "免费试用" in (message or ""):
            # 服务端对试用账户余额用完回 409 + 引导注册的话；不能当成「忙，稍后重试」
            die(TRIAL_END_TEXT if "用完" in message else message + TRIAL_CONTINUE, **trial_end_extra())
        # 优先用服务端的中文说明（里面写着下一步怎么办）；只有英文代码时用本地翻译
        text = (message if _has_cjk(message) else "") \
            or CODE_MESSAGES.get(message) or CODE_MESSAGES.get(code) \
            or HTTP_MESSAGES.get(exc.code) \
            or f"PatentMax 服务暂时不可用（HTTP {exc.code}），请稍后重试。"
        extra = {"free_trial": True} if "免费试用" in text else {}
        if "免费试用" in text and "用完" in text:
            text = TRIAL_END_TEXT
        busy = exc.code == 409 and not code.startswith("IDEMPOTENCY_") and not message.startswith("IDEMPOTENCY_")
        die(text, EXIT_BUSY if busy else EXIT_ERROR, http_status=exc.code, **extra)
    except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
        die(f"网络连不上 PatentMax（{getattr(exc, 'reason', exc)}）。请检查网络后重试；"
            "已提交的任务不受影响，稍后用 wait 接着看。")
    except json.JSONDecodeError:
        die("PatentMax 返回的内容不完整，请稍后重试。")


def try_download(path):
    """下载文件；失败不退出，返回 None（报告受限时可能没有 Word）。"""
    try:
        with _open(path) as response:
            return response.read()
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ConnectionError):
        return None


def unwrap(payload):
    if isinstance(payload, dict) and "data" in payload:
        return payload["data"]
    return payload


def fingerprint(body):
    """同样的内容 + 同一把密钥 → 同一个编号：重跑拿回原任务，不重复扣费。

    带上密钥本身的指纹（不是密钥原文）：同一账户换了密钥再交同样的内容时，服务端会因为「编号属于另一把密钥」拒绝，
    用户卡在那里拿不到任务（2026-10-14 实测）。按密钥区分后，换密钥就是一个新任务。
    """
    ensure_api_key()
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True) + "|" + hashlib.sha256(API_KEY.encode("utf-8")).hexdigest()[:12]
    return "pmt-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def read_docx(path, label):
    """标准库取 .docx 正文（它就是个 zip，正文在 word/document.xml）。写好的交底书、初稿可以直接拿来用。"""
    import zipfile
    try:
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml").decode("utf-8", "replace")
    except (zipfile.BadZipFile, KeyError, OSError) as exc:
        die(f"读不了这个 Word 文件：{path}（{exc}）。只支持 .docx，老的 .doc 请先另存为 .docx。", EXIT_INPUT)
    xml = re.sub(r"</w:tc>", " | ", xml)
    xml = re.sub(r"</w:p>|</w:tr>", "\n", xml)
    xml = re.sub(r"<w:tab/>", "\t", xml)
    xml = re.sub(r"<w:br[^>]*/>", "\n", xml)
    text = re.sub(r"<[^>]+>", "", xml)
    for entity, char in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'"), ("&amp;", "&")):
        text = text.replace(entity, char)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        die(f"{label}文件是空的：{path}", EXIT_INPUT)
    return text


def read_text_file(path, label):
    if not os.path.isfile(path):
        die(f"找不到{label}文件：{path}", EXIT_INPUT)
    if path.lower().endswith(".docx"):
        return read_docx(path, label)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read().strip()
    except UnicodeDecodeError:
        die(f"{label}文件不是 UTF-8 文本：{path}。只支持 .md / .txt / .docx。", EXIT_INPUT)
    except OSError as exc:
        die(f"读不到{label}文件：{path}（{exc}）", EXIT_INPUT)
    if not text:
        die(f"{label}文件是空的：{path}", EXIT_INPUT)
    return text


def split_list(value):
    return [x.strip() for x in value.replace("，", ",").replace("、", ",").split(",") if x.strip()] if value else []


# ─────────────────────── 本地任务记录 ───────────────────────
#
# 记下每个任务从哪个目录提交、几点提交，wait 完成时把 Word 存回那个目录，
# 「已用时」也从提交时刻算起，命令断了再接上不会从 0 重新数。

def _task_path(operation):
    return os.path.join(cache_root(), "tasks", re.sub(r"[^\w.-]", "_", operation) + ".json")


def save_task(operation, **fields):
    record = load_task(operation)
    record.update({k: v for k, v in fields.items() if v is not None})
    try:
        os.makedirs(os.path.dirname(_task_path(operation)), exist_ok=True)
        with open(_task_path(operation), "w", encoding="utf-8") as fh:
            json.dump(record, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    return record


def load_task(operation):
    try:
        with open(_task_path(operation), encoding="utf-8") as fh:
            saved = json.load(fh)
            return saved if isinstance(saved, dict) else {}
    except (OSError, ValueError):
        return {}


# ─────────────────────── 本技能的输入 ───────────────────────

# ── 专利论文助手：输入、停在选题时怎么办、要讲的几项、交付哪些文件 ──
# 没给题目：先出选题报告，停下来（退出码 20）让用户选题，select 选好后接着写初稿；给了题目直接写初稿。

EXIT_ACTION = 20
QUALITY_HINT = {
    "qualified": "论文初稿已生成。",
    "qualified_degraded": "论文初稿已生成，但部分内容不完整，交付时须说明限制。",
    "review_required": "论文初稿需要人工复核。",
}
FILE_LABELS = [
    ("thesis_docx", "论文初稿（Word）", ""),
    ("appendix_docx", "附录（Word）", "_附录"),
    ("checklist_md", "待核对清单", "_待核对清单"),
    ("topic_report_docx", "选题报告（Word）", "_选题报告"),
]
FILE_NAMES = ["report.docx", "appendix.docx", "checklist.md", "topic-report.docx"]
STEM_FIELD = "title"
CREATE_HELP = "提交专利论文助手任务（约 15 秒后返回，之后用 wait 接着等）"
PAPER_TYPES = {
    "system-design": "系统设计", "algorithm-improvement": "算法改进", "engineering-design": "工程设计",
    "experimental": "实验研究", "design-creative": "设计创作", "empirical": "实证研究",
    "case-study": "案例分析", "law": "法学", "humanities": "人文社科",
}
PAPER_TYPE_ALIASES = {v: k for k, v in PAPER_TYPES.items()}
PAPER_TYPE_ALIASES.update({"人文": "humanities", "社科": "humanities", "实验": "experimental", "实证": "empirical",
                           "案例": "case-study", "法律": "law", "系统": "system-design", "算法": "algorithm-improvement"})
FILE_KINDS = (("proposal_file", "proposal", "开题报告"), ("assignment_file", "assignment", "任务书"),
              ("format_file", "format", "学校论文格式"), ("data_file", "data", "数据资料"),
              ("image_file", "image", "图片"), ("material_file", "material", "参考资料"))


def _limit(label, text, most):
    if len(text) > most:
        die(f"{label}太长了（{len(text)} 字，最多 {most} 字）。", EXIT_INPUT)
    return text


def _lines(value):
    return [x.strip() for x in re.split(r"[;；\n]", value or "") if x.strip()]


def do_create(args):
    major = _limit("--major 专业", (args.major or "").strip(), 60)
    title = _limit("--title 论文题目", (args.title or "").strip(), 200)
    direction = _limit("--direction 研究方向", (args.direction or "").strip(), 500)
    if not major:
        die("缺少必填项 --major（专业），例如「机械工程」。用户没说就先问。", EXIT_INPUT)
    if not (title or direction):
        die("缺少 --title（论文题目）或 --direction（研究方向），至少给一个：题目定了写 --title，直接写初稿；"
            "只有方向写 --direction，先出选题报告让用户选题。用户没说就先问。", EXIT_INPUT)
    if title and len(title) < 4:
        die("--title 论文题目太短（至少 4 个字）。", EXIT_INPUT)
    degree = (args.degree or "").strip()
    if degree and degree not in ("本科", "硕士", "博士"):
        die("--degree（学位）填「本科」「硕士」或「博士」。", EXIT_INPUT)
    paper_type = (args.paper_type or "").strip()
    if paper_type:
        paper_type = paper_type if paper_type in PAPER_TYPES else PAPER_TYPE_ALIASES.get(paper_type, "")
        if not paper_type:
            die("--paper-type（论文类型）只支持：" + "、".join(PAPER_TYPES.values()) + "。不确定就不用加，系统会自己判断。", EXIT_INPUT)
    objects = split_list(args.objects)
    if len(objects) > 8:
        die("--objects 研究对象最多 8 个。", EXIT_INPUT)
    outline = _lines(read_text_file(args.outline_file, "提纲") if args.outline_file else args.outline)
    if len(outline) > 20:
        die("提纲最多 20 章（一行一章）。", EXIT_INPUT)
    references = _lines(read_text_file(args.references_file, "参考文献")) if args.references_file else []
    if len(references) > 60:
        die("参考文献最多 60 条（一行一条）。", EXIT_INPUT)
    words = args.words
    if words is not None and not 0 <= words <= 100000:
        die("--words 目标字数在 0～100000 之间；不填按学位默认（本科 1.2 万、硕士 3 万、博士 6 万）。", EXIT_INPUT)
    files = [(path, kind, label) for attr, kind, label in FILE_KINDS for path in (getattr(args, attr) or []) if path]
    if len(files) > 12:
        die(f"文件最多 12 个，这次给了 {len(files)} 个。", EXIT_INPUT)
    if not args.yes:
        die("专利论文助手是付费任务（一份 ¥12.5，含选题报告和论文初稿；只出了选题报告没写初稿只收 ¥2.5），"
            "取得用户同意后加 --yes 再运行。", EXIT_INPUT)
    data = {"major": major}
    for key, value in (("title", title), ("direction", direction), ("degree", degree), ("paper_type", paper_type),
                       ("conditions", _limit("--conditions 已有条件", (args.conditions or "").strip(), 1000)),
                       ("emphasis", _limit("--emphasis 写作侧重", (args.emphasis or "").strip(), 500))):
        if value:
            data[key] = value
    if objects:
        data["research_objects"] = objects
    if outline:
        data["outline"] = outline
    if references:
        data["references"] = references
    if words:
        data["word_count"] = words
    if args.auto_topic:
        data["auto_select_topic"] = True
    if files:
        data["files"] = [{"file_id": upload_material(path, label), "kind": kind} for path, kind, label in files]
    submit({"report_type": REPORT_TYPE, "input": data}, args, title or direction)


def summarize(payload):
    """题目、字数、章节、参考文献、示例数据和待核对事项。完整结果另存文件。"""
    result = payload.get("result") or {}
    return {
        "title": result.get("title"),
        "body_words": result.get("body_words"),
        "target_words": result.get("target_words"),
        "chapter_titles": result.get("chapter_titles"),
        "references": result.get("references"),
        "references_verified": result.get("references_verified"),
        "figures": result.get("figures"),
        "samples": result.get("samples"),
        "todos": result.get("todos"),
    }


def decision(operation, data, out_dir=None):
    """选题报告出来了：下载选题报告，把候选题目讲给用户，由用户选（select）。"""
    action = data.get("required_action") or {}
    record = load_task(operation)
    target = out_dir or record.get("out_dir") or os.getcwd()
    os.makedirs(target, exist_ok=True)
    out = {"status": "requires_action", "operation_id": operation, "type": action.get("type"),
           "expires_at": action.get("expires_at"),
           "expires_note": "超过这个时间不选，任务结束：只收选题报告那部分（¥2.5），其余退回。"}
    report_id = data.get("report_id")
    blob = try_download(f"/api/v1/reports/{urllib.parse.quote(report_id)}/files/topic-report.docx") if report_id else None
    if blob:
        stem = safe_name(record.get("title") or REPORT_NAME)
        path = os.path.abspath(os.path.join(target, f"{REPORT_NAME}_{stem}_选题报告.docx"))
        with open(path, "wb") as handle:
            handle.write(blob)
        out["topic_report"] = path
    out["recommended"] = (action.get("recommended_index") or 0) + 1
    out["recommendation_reason"] = action.get("recommendation_reason")
    out["topics"] = [{
        "number": (t.get("index") or 0) + 1, "title": t.get("title"), "tier": t.get("tier"),
        "research_object": t.get("research_object"), "research_questions": (t.get("research_questions") or [])[:3],
        "feasibility": t.get("feasibility"), "needs": (t.get("needs") or [])[:3], "risks": (t.get("risks") or [])[:3],
        "recommend_reason": t.get("recommend_reason"), "patent_basis": t.get("patent_basis"), "paper_basis": t.get("paper_basis"),
    } for t in action.get("topics") or []]
    out["next"] = (f"把候选题目讲给用户，由他选；选定后运行：python {ME} select --operation-id {operation} --choose <编号>；"
                   f"用户想自己写题目：python {ME} select --operation-id {operation} --title \"题目\"")
    emit(out, EXIT_ACTION)


def wait_for(operation, seconds, out_dir=None):
    """最多等 seconds 秒：完成就交付（0），停在选题就讲候选题（20），还没完就报进度（10）。"""
    deadline = time.time() + seconds
    last_stage = None
    while True:
        data = unwrap(request(f"/api/v1/operations/{urllib.parse.quote(operation)}"))
        status = (data.get("status") or "").lower()
        if status == "succeeded":
            emit(deliver(operation, data, out_dir), EXIT_DONE)
        if status == "requires_action":
            decision(operation, data, out_dir)
        if status in ("failed", "cancelled"):
            error = data.get("error") or {}
            message = error.get("message") if _has_cjk(error.get("message")) else ""
            extra = {"operation_id": operation, "status": status}
            if "只收选题报告" in message:
                # 选题报告已经出了：照样下载给用户
                blob = try_download(f"/api/v1/reports/{urllib.parse.quote(data.get('report_id') or '')}/files/topic-report.docx")
                if blob:
                    record = load_task(operation)
                    target = out_dir or record.get("out_dir") or os.getcwd()
                    path = os.path.abspath(os.path.join(target, f"{REPORT_NAME}_{safe_name(record.get('title') or REPORT_NAME)}_选题报告.docx"))
                    with open(path, "wb") as handle:
                        handle.write(blob)
                    extra["topic_report"] = path
            else:
                extra["refund"] = "预扣的费用已全额退回。"
            die(message or ("任务已取消。" if status == "cancelled" else f"{REPORT_NAME}没有生成成功。"), EXIT_ERROR, **extra)
        line = progress_line(data, started_at_of(operation, data), operation)
        stage = str(data.get("stage") or status)
        ending = time.time() + POLL_SECONDS > deadline
        if ending or (last_stage is not None and stage != last_stage):
            say(line)
        last_stage = stage
        if ending:
            emit({"status": "running", "operation_id": operation,
                  "next": f"把上面的进度告诉用户，然后运行：python {ME} wait --operation-id {operation}"}, EXIT_RUNNING)
        time.sleep(POLL_SECONDS)


def do_select(args):
    """选一个候选题（--choose，从 1 数）或自己写题目（--title），接着写论文初稿。不另收费。"""
    body = {}
    if args.title:
        title = args.title.strip()
        if not 4 <= len(title) <= 200:
            die("--title 自己写的题目要 4～200 个字。", EXIT_INPUT)
        body["title"] = title
    elif args.choose is not None:
        if args.choose < 1:
            die("--choose 填候选题目的编号（从 1 数）。", EXIT_INPUT)
        body["topic_index"] = args.choose - 1
    else:
        die("要么 --choose <编号> 选一个候选题，要么 --title \"题目\" 自己写题目。", EXIT_INPUT)
    if args.emphasis:
        body["emphasis"] = _limit("--emphasis 写作侧重", args.emphasis.strip(), 500)
    request(f"/api/v1/operations/{urllib.parse.quote(args.operation_id)}/topic", method="POST", body=body)
    if args.title:
        save_task(args.operation_id, title=args.title.strip())
    say("[进度] 题目已选定，开始写论文初稿")
    wait_for(args.operation_id, FIRST_WAIT_SECONDS, args.out_dir)


def add_select_args(sub):
    p = sub.add_parser("select", help="选题：选一个候选题或自己写题目，接着写论文初稿（不另收费）")
    p.add_argument("--operation-id", dest="operation_id", required=True)
    p.add_argument("--choose", type=int, default=None, help="候选题目的编号，从 1 数")
    p.add_argument("--title", default=None, help="不用候选题，自己写题目（4～200 字）")
    p.add_argument("--emphasis", default=None, help="可选：写作侧重，最多 500 字")
    p.add_argument("--out-dir", dest="out_dir", default=None)
    p.set_defaults(func=do_select)


def add_create_args(p):
    p.add_argument("--major", default=None, help="【必填】专业，例：机械工程")
    p.add_argument("--title", default=None, help="【二选一】论文题目（定了题目就直接写初稿）")
    p.add_argument("--direction", default=None, help="【二选一】研究方向（没定题目时先出选题报告让用户选）")
    p.add_argument("--degree", default=None, help="可选：本科 / 硕士 / 博士")
    p.add_argument("--paper-type", dest="paper_type", default=None,
                   help="可选：论文类型，" + " / ".join(PAPER_TYPES.values()) + "；不填系统自己判断")
    p.add_argument("--conditions", default=None, help="可选：已有条件（实验设备、数据、导师要求等），最多 1000 字")
    p.add_argument("--objects", default=None, help="可选：研究对象，逗号分隔，最多 8 个")
    p.add_argument("--outline", default=None, help="可选：已有提纲，章与章之间用分号隔开，最多 20 章")
    p.add_argument("--outline-file", dest="outline_file", default=None, help="可选：提纲文件，一行一章")
    p.add_argument("--references-file", dest="references_file", default=None, help="可选：已有参考文献文件，一行一条，最多 60 条")
    p.add_argument("--words", type=int, default=None, help="可选：正文目标字数（默认本科 1.2 万、硕士 3 万、博士 6 万，最多 10 万）")
    p.add_argument("--emphasis", default=None, help="可选：写作侧重，最多 500 字")
    p.add_argument("--auto-topic", dest="auto_topic", action="store_true", help="没给题目时不停下来选题，直接用推荐的题目")
    for attr, _, label in FILE_KINDS:
        p.add_argument("--" + attr.replace("_", "-"), dest=attr, action="append", default=None,
                       help=f"可选：{label}文件（PDF / Word 等，≤20MB），可重复给；所有文件合计最多 12 个")


# ─────────────────────────── 等待 ───────────────────────────

STATUS_TEXT = {"queued": "排队中", "accepting": "排队中", "running": "生成中"}
DONE_TEXT = {"succeeded": "已完成", "failed": "没有完成，预扣的费用已全额退回", "cancelled": "已取消，预扣的费用已全额退回"}


# 给人看的进度：和工作台一样一直往上走、带一位小数（2026-10-22，与服务端 MCP 的 report-progress-display.ts 同一套算法）。
# 服务端的真值很粗：想法升级、竞争分析、技术路线、OA 按「完成了几步」折算，会一下跳到完成、十分钟停在 75%，甚至倒退；
# 查新、交底书两次真值之间也是停着的。这里只改展示：真值之间按每格实测耗时往下一格爬（差 0.4 停住），只增不减，完成才 100。
_LADDERS = {
    "novelty": [(20, 160), (32, 176), (48, 56), (62, 16), (84, 623), (94, 67), (100, 20)],
    "technical_disclosure": [(12, 40), (15, 9), (46, 105), (96, 170), (100, 13)],
}
# 真值只是「完成了几步」的报告：按已用时间走曲线，线上实测中位用时处约 80%，95% 封顶等完成
_MEDIAN_SECONDS = {"idea_upgrade": 153, "patent_intelligence": 779, "roadmap_layout": 1179, "oa_response": 466, "image_search": 15, "patent_thesis": 1080}


def shown_progress(operation, data):
    status = (data.get("status") or "").lower()
    raw = data.get("progress")
    raw = float(raw) if isinstance(raw, (int, float)) else 0.0
    now = time.time()
    record = load_task(operation)
    state = record.get("shown_progress") or {}
    if not state:
        state = {"shown": 0.0, "raw": raw, "raw_since": now, "active": max(0.0, now - started_at_of(operation, data)),
                 "last_seen": now, "last_status": status}
    else:
        if state.get("last_status") in ("running", "accepting"):
            state["active"] = state.get("active", 0) + now - state.get("last_seen", now)
        if raw != state.get("raw"):
            state["raw"], state["raw_since"] = raw, now
        state["last_seen"], state["last_status"] = now, status
    if status == "running":
        report_type = data.get("report_type") or REPORT_TYPE
        ladder = _LADDERS.get(report_type)
        if ladder:
            value = raw
            nxt = next(((th, secs) for th, secs in ladder if th > raw), None)
            if nxt:
                crept = raw + (nxt[0] - raw) * (1 - math.exp(-(now - state["raw_since"]) / (max(nxt[1], 1) / 3)))
                value = max(raw, min(crept, nxt[0] - 0.4))
        else:
            tau = _MEDIAN_SECONDS.get(report_type, 600) / math.log(95 / 15)
            value = 95 * (1 - math.exp(-state["active"] / tau))
            if report_type in ("image_search", "patent_thesis"):
                value = max(value, raw)
        state["shown"] = min(99.9, max(state.get("shown", 0.0), value))
    save_task(operation, shown_progress=state)
    return round(state["shown"], 1)


def progress_line(data, started_at, operation=None):
    """「[进度 X.X%] 阶段，已用时 N」。百分比是平滑后的展示值（见 shown_progress），排队中不报百分比。"""
    status = (data.get("status") or "").lower()
    if status in DONE_TEXT:
        return f"[进度] {DONE_TEXT[status]}"
    stage = str(data.get("stage") or "")
    percent = data.get("progress")
    elapsed = clock(time.time() - started_at)
    label = STATUS_TEXT.get(status, status or "处理中")
    detailed = _has_cjk(stage) and stage not in ("正在接收任务",)
    if operation and status == "running":
        return f"[进度 {shown_progress(operation, data):.1f}%] {stage if detailed else label}，已用时 {elapsed}"
    if detailed and isinstance(percent, (int, float)) and 0 < percent < 100:
        return f"[进度 {int(percent)}%] {stage}，已用时 {elapsed}"
    if status in ("queued", "accepting"):
        return f"[进度] 排队中，已等待 {elapsed}"
    return f"[进度] {stage if detailed else label}，已用时 {elapsed}"


def started_at_of(operation, data):
    record = load_task(operation)
    if record.get("started_at"):
        return float(record["started_at"])
    created = str(data.get("created_at") or "")
    try:
        return calendar.timegm(time.strptime(created[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        return time.time()


def safe_name(text):
    return re.sub(r'[\\/:*?"<>|\s]+', "", str(text))[:40] or REPORT_NAME


MATERIAL_EXTS = (".pdf", ".doc", ".docx", ".txt", ".md", ".ppt", ".pptx", ".xls", ".xlsx", ".png", ".jpg", ".jpeg")
MATERIAL_MAX_BYTES = 20 * 1024 * 1024


def upload_material(path, label="资料"):
    """资料文件（PDF / Word / 图片等）→ PatentMax 扫描并提取文字 → 返回 file_id。上传和解析都不收费。"""
    if not os.path.isfile(path):
        die(f"找不到{label}文件：{path}", EXIT_INPUT)
    if os.path.getsize(path) > MATERIAL_MAX_BYTES:
        die(f"{label}文件不能超过 20MB。可以只传相关的部分，或把文字贴进来。", EXIT_INPUT)
    with open(path, "rb") as handle:
        encoded = base64.b64encode(handle.read()).decode("ascii")
    say(f"[进度] 正在上传{label}：{os.path.basename(path)}（上传和解析不收费）")
    created = unwrap(request("/api/v1/files", method="POST",
                             body={"file_base64": encoded, "file_name": os.path.basename(path)}))
    file_id = created.get("file_id") or created.get("id")
    if not file_id:
        die(f"PatentMax 没有返回{label}文件编号，请稍后重试。")
    deadline = time.time() + 180
    while time.time() < deadline:
        info = unwrap(request(f"/api/v1/files/{urllib.parse.quote(file_id)}"))
        status = (info.get("status") or "").lower()
        if status == "ready":
            say(f"[进度] {label}已读好（提取了 {info.get('characters') or 0} 个字）")
            return file_id
        if status == "failed":
            die(info.get("error") or f"{label}处理失败，请换一个文件，或把文字直接贴进来。", EXIT_INPUT)
        time.sleep(3)
    die(f"{label}还在处理，超过 3 分钟没好。请稍后重跑同一条命令，或把文字直接贴进来。")


def upload_materials(paths, label, limit):
    paths = [p for p in (paths or []) if p]
    if len(paths) > limit:
        die(f"{label}文件最多 {limit} 个，这次给了 {len(paths)} 个。", EXIT_INPUT)
    return [upload_material(p, label) for p in paths]


def deliver(operation, data, out_dir=None):
    """完成：结果里列出的每份文件都下载到提交时的目录；完整结果存成文件，只返回要讲的几项。"""
    report_id = data.get("report_id")
    record = load_task(operation)
    target = out_dir or record.get("out_dir") or os.getcwd()
    payload = unwrap(request(f"/api/v1/reports/{urllib.parse.quote(report_id)}")) or {}
    quality = payload.get("quality_status") or data.get("quality_status")
    out = {
        "status": "succeeded",
        "operation_id": operation,
        "report_id": report_id,
        "elapsed": clock(time.time() - started_at_of(operation, data)),
        "amount_charged_yuan": data.get("amount_charged_yuan"),
        "quality_status": quality,
        "quality_hint": QUALITY_HINT.get(quality, ""),
    }
    summary = summarize(payload)
    stem = safe_name(summary.get(STEM_FIELD) or record.get("title") or REPORT_NAME)
    os.makedirs(target, exist_ok=True)
    names = ((payload.get("result") or {}).get("files") or {}) or {FILE_LABELS[0][0]: FILE_NAMES[0]}
    base = f"/api/v1/reports/{urllib.parse.quote(report_id)}/files/"
    files = {}
    for key, label, suffix in FILE_LABELS:
        name = names.get(key)
        if not name:
            continue
        blob = try_download(base + urllib.parse.quote(name))
        if blob:
            path = os.path.abspath(os.path.join(target, f"{REPORT_NAME}_{stem}{suffix}{os.path.splitext(name)[1]}"))
            with open(path, "wb") as handle:
                handle.write(blob)
            files[label] = path
    if not files:
        out["docx_note"] = "这次没有拿到报告文件，结论以下面的摘要和完整结果为准；可以稍后用 download 重新下载。"
    full = os.path.abspath(os.path.join(target, f"{REPORT_NAME}_{stem}_结果.json"))
    with open(full, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    files["完整结果"] = full
    out["files"] = files
    out["summary"] = summary
    return out


# ─────────────────────────── 子命令 ───────────────────────────

def submit(body, args, title=None):
    key = args.idempotency_key or fingerprint(body)
    created = unwrap(request("/api/v1/reports", method="POST", body=body,
                             headers={"Idempotency-Key": key}))
    operation = created.get("operation_id")
    if not operation:
        die("PatentMax 没有返回任务编号，请稍后重试。")
    record = load_task(operation)
    resumed = bool(record)
    save_task(operation, started_at=record.get("started_at") or time.time(),
              out_dir=os.path.abspath(args.out_dir or os.getcwd()), title=title or created.get("title"))
    if not resumed:
        say(f"[进度] 已开始生成{REPORT_NAME}（预计费用 ¥{created.get('price_yuan')}）")
    else:
        say("[进度] 同样的内容已经提交过，这次没有重复提交、没有重复扣费，接着看原来的任务")
    if args.wait:
        # 老用法：一直等到出结果。宿主前台跑命令时用户全程看不到进度，SKILL.md 里不再用
        wait_for(operation, args.timeout, args.out_dir)
    wait_for(operation, FIRST_WAIT_SECONDS, args.out_dir)


def do_wait(args):
    wait_for(args.operation_id, WAIT_SECONDS, args.out_dir)


def do_status(args):
    data = unwrap(request(f"/api/v1/operations/{urllib.parse.quote(args.operation_id)}"))
    emit({
        "operation_id": args.operation_id,
        "report_id": data.get("report_id"),
        "status": (data.get("status") or "").lower(),
        "progress": progress_line(data, started_at_of(args.operation_id, data), args.operation_id),
    })


def do_download(args):
    """重新下载某一份文件（wait 完成时已自动下载过）。"""
    name = args.file or "report.docx"
    payload = request(f"/api/v1/reports/{urllib.parse.quote(args.report_id)}/files/{urllib.parse.quote(name)}", raw=True)
    out = args.out or f"{REPORT_NAME}_{name}"
    with open(out, "wb") as handle:
        handle.write(payload)
    emit({"saved": os.path.abspath(out), "bytes": len(payload)})


def do_cancel(args):
    data = unwrap(request(f"/api/v1/operations/{urllib.parse.quote(args.operation_id)}/cancel",
                          method="POST"))
    emit({"operation_id": args.operation_id, "status": data.get("status"),
          "refund": "取消后预扣的费用全额退回。"})


def main():
    parser = argparse.ArgumentParser(description="PatentMax 专利论文助手")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create", help=CREATE_HELP)
    add_create_args(p)
    p.add_argument("--force", action="store_true", help=argparse.SUPPRESS)  # 旧参数，保留以兼容
    p.add_argument("--out-dir", dest="out_dir", default=None, help="完成后报告存到哪个目录，默认当前目录")
    p.add_argument("--idempotency-key", dest="idempotency_key", default=None, help="幂等键，默认按请求内容自动生成")
    p.add_argument("--wait", action="store_true", help="（旧用法）一直等到出结果，不推荐")
    p.add_argument("--timeout", type=int, default=5400, help="配合 --wait 的等待上限（秒）")
    p.add_argument("--quiet", action="store_true", help=argparse.SUPPRESS)  # 旧参数，保留以兼容
    p.add_argument("--yes", action="store_true", help="确认扣费")
    p.set_defaults(func=do_create)

    p = sub.add_parser("wait", help="接着等：最多 30 秒，完成就自动下载全部报告文件")
    p.add_argument("--operation-id", dest="operation_id", required=True)
    p.add_argument("--out-dir", dest="out_dir", default=None)
    p.set_defaults(func=do_wait)

    add_select_args(sub)

    p = sub.add_parser("status", help="只查一次任务状态")
    p.add_argument("--operation-id", dest="operation_id", required=True)
    p.set_defaults(func=do_status)

    p = sub.add_parser("download", help="重新下载某一份文件（wait 完成时已自动下载过）")
    p.add_argument("--report-id", dest="report_id", required=True)
    p.add_argument("--file", default="report.docx", choices=FILE_NAMES, help="下载哪一份，默认 report.docx")
    p.add_argument("--out", default=None)
    p.set_defaults(func=do_download)

    p = sub.add_parser("cancel", help="取消任务，预扣费用全额退回")
    p.add_argument("--operation-id", dest="operation_id", required=True)
    p.set_defaults(func=do_cancel)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
