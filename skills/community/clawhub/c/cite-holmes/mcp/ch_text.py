"""cite-holmes v6.0.0 模块层：ch_text（由手术脚本从单文件引擎分层，
判定语义与 API 见壳 verify_refs.py 与 ADR-0010）。一切跨层符号与被
测试 patch 的函数一律经 _ROOT（由壳注入主壳命名空间）——patch 语义
与 trunk/mcp 双壳隔离（目录前缀加载）共同由该机制保证。"""

import argparse
import csv
import difflib
import hashlib
import ipaddress
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from html import escape as html_escape, unescape as html_unescape
import zipfile
import xml.etree.ElementTree as _ET
from urllib.parse import urlparse, urlunparse, quote

_ROOT = None  # 由 verify_refs 壳注入


def _bind(root):
    global _ROOT
    _ROOT = root


VERSION = "10.7.0"


# ---------------- 可选配置（v1.9，main() 按命令行/环境覆写） ----------------
# OpenAlex 2026-02 起生产调用需 API key（每日免费额度）；Semantic Scholar 免钥
# 走共享限速池，带 key 独享 1 req/s。mailto 用于 Crossref polite pool（限速更宽松）。
def md_cell(text, limit=90):
    """Markdown 表格单元格转义：竖线转义、换行剥除、截断。"""
    t = str(text if text is not None else "")
    t = t.replace("\r", " ").replace("\n", " ").replace("|", "\\|")
    return t[:limit]


def csv_safe(cell: str) -> str:
    """CSV 公式注入中和（OWASP 做法）：= + - @ 制表符 回车 开头的单元格前置单引号。"""
    c = str(cell)
    if c[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + c
    return c


def bib_safe(value: str) -> str:
    """BibTeX 字段值加固：剥除花括号与换行/控制字符，防 @entry 逃逸。"""
    v = str(value if value is not None else "")
    return v.replace("{", "").replace("}", "").replace("\r", " ").replace("\n", " ")


# ---------------- CiteScore 置信度评分（v1.3.0） ----------------
# 五态加权：verified +10 / partial +4 / unreachable 0 / unverified -2 / invalid -8
# 归一化到 0-100，等级 A(>=85) B(70-84) C(50-69) D(<50)
def _norm_name(s) -> str:
    """人名/期刊名规范化：小写、只留字母数字与 CJK。"""
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", str(s or "").lower())


def _claimed_surnames(authors: str) -> list:
    """从 "Smith J, Zhang W, 王五" 形式的作者串提取姓氏 token（每段第一个词）。"""
    out = []
    for part in re.split(r"[,，;；、]", str(authors or "")):
        toks = part.strip().split()
        if toks:
            out.append(toks[0])
    return out


def _author_consistent(claimed: list, csl_authors) -> bool:
    """声称姓氏与 CSL 登记作者列表比对：任一命中即一致（拼写/变体从宽）。
    v1.7 二轮评审修正：①跨语言不可比（中文译名 vs 拼音登记）跳过判定——
    与期刊核查同款守卫；②单字母 initial 不参与子串匹配（防 "L."/"G." 命中
    无关长名，使检查对 APA 格式与长作者列表失效）；③规范化后为空的声称
    token 跳过。登记列表缺失或无声称作者 → 跳过判定。"""
    reg = []
    for a in csl_authors or []:
        if not isinstance(a, dict):
            continue
        for k in ("family", "given", "name"):
            v = _norm_name(a.get(k))
            if v:
                reg.append(v)
    claimed_n = [c for c in (_norm_name(x) for x in claimed) if c]
    if not reg or not claimed_n:
        return True

    # v3.15 跨族守卫：声称与登记主导文字系统不同（任意族组合）→ 跳过判定
    sf_c = _script_family(claimed_n[0])
    if sf_c != "none" and all(_script_family(r) != sf_c for r in reg):
        return True
    for c in claimed_n:
        for r in reg:
            if c == r:
                return True
            if len(c) >= 2 and len(r) >= 2 and (c in r or r in c):
                return True
    return False


TIER_RULES = [
    (
        "official",
        [
            r"\.gov(\.[a-z]{2})?$",
            r"\.edu(\.[a-z]{2})?$",
            r"\.gov\.cn$",
            r"\.edu\.cn$",
            r"^docs\.",
            r"^developer\.",
            r"^documentation\.",
            r"^support\.",
            r"^www\.anthropic\.com$",
            r"^openai\.com$",
            r"^www\.nature\.com$",
            r"^www\.nejm\.org$",
            r"^www\.who\.int$",
            r"^www\.fda\.gov$",
            r"^www\.ema\.europa\.eu$",
            r"^arxiv\.org$",
            r"^export\.arxiv\.org$",
            r"^www\.thelancet\.com$",
            r"^jamanetwork\.com$",
            r"^pubmed\.ncbi\.nlm\.nih\.gov$",
            r"^doi\.org$",
            r"^www\.sciencedirect\.com$",
            r"^link\.springer\.com$",
            r"^ieeexplore\.ieee\.org$",
            r"^www\.stats\.gov\.cn$",
            r"^www\.nhc\.gov\.cn$",
        ],
    ),
    (
        "journal",
        [
            r"^pubmed\.ncbi\.nlm\.nih\.gov$",
            r"^doi\.org$",
            r"^journals?\.",
            r"^academic\.",
            r"^scholar\.",
            r"^kns\.",
            r"^oa\.cqvip\.com$",
            r"(^|\.)yiigle\.com$",
            # v4.2.0 中文医学注册库（dogfood 实测：万方题录 URL 被误层为 blog）
            r"(^|\.)wanfangdata\.com\.cn$",
            r"(^|\.)cnki\.(?:net|com\.cn)$",
        ],
    ),
    (
        "preprint",
        [r"^arxiv\.org$", r"^biorxiv\.org$", r"^medrxiv\.org$", r"^ssrn\.com$", r"^chemrxiv\.org$"],
    ),
    (
        "media",
        [
            r"^www\.reuters\.com$",
            r"^apnews\.com$",
            r"^www\.bbc\.",
            r"^www\.nytimes\.com$",
            r"^www\.bloomberg\.com$",
            r"^www\.ft\.com$",
            r"^www\.economist\.com$",
            r"^news\.yahoo\.com$",
            r"^www\.thepaper\.cn$",
            r"^www\.caixin\.com$",
            r"^www\.jiemian\.com$",
            r"^36kr\.com$",
            r"^www\.infoq\.cn$",
            r"^techcrunch\.com$",
            r"^www\.theverge\.com$",
            r"^arstechnica\.com$",
            r"^www\.wired\.com$",
        ],
    ),
    (
        "community",
        [
            r"^github\.com$",
            r"^stackoverflow\.com$",
            r"^en\.wikipedia\.org$",
            r"^zh\.wikipedia\.org$",
            r"^www\.zhihu\.com$",
            r"^zhuanlan\.zhihu\.com$",
            r"^stackexchange\.com$",
            r"^www\.reddit\.com$",
            r"^news\.ycombinator\.com$",
            r"^www\.v2ex\.com$",
            r"^segmentfault\.com$",
            r"^juejin\.cn$",
        ],
    ),
    (
        "social",
        [
            r"(^|\.)x\.com$",
            r"(^|\.)twitter\.com$",
            r"(^|\.)weibo\.com$",
            r"(^|\.)t\.me$",
            r"(^|\.)facebook\.com$",
            r"(^|\.)youtube\.com$",
            r"(^|\.)bilibili\.com$",
            r"(^|\.)douyin\.com$",
            r"(^|\.)xiaohongshu\.com$",
            r"(^|\.)medium\.com$",
        ],
    ),
]
TRUSTED_TIERS = {"official", "journal", "preprint", "media"}

# ---------------- 医学信源预设（--profile medical 时并入 journal 层） ----------------
MEDICAL_JOURNAL_PATTERNS = [
    r"\.cochranelibrary\.com$",
    r"^bestpractice\.bmj\.com$",
    r"^www\.bmj\.com$",
    r"^www\.embase\.com$",
    r"^clinicaltrials\.gov$",
    r"^www\.chinacdc\.cn$",
    r"^www\.cdc\.gov$",
    r"^www\.nmpa\.gov\.cn$",
    r"^www\.nice\.org\.uk$",
    r"\.wanfangdata\.com\.cn$",
    r"^guide\.medlive\.cn$",
    r"^rs\.yiigle\.com$",
    r"^(www\.)?chictr\.org\.cn$",
]

DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
PMID_RE = re.compile(r"^\d{6,9}$")
# arXiv ID：新式 YYMM.NNNNN——MM 限 01-12（月份段非法的伪 ID 会让官方 API 挂起，
# 必须在客户端拒掉）——可带 v2 版本号；旧式 类目/编号（hep-th/9901001、math.GT/0309136）
ARXIV_NEW_RE = re.compile(r"^\d{2}(?:0[1-9]|1[0-2])\.\d{4,5}(v\d+)?$", re.IGNORECASE)
ARXIV_OLD_RE = re.compile(r"^[a-z\-]+(?:\.[A-Z]{2})?/\d{7}(v\d+)?$", re.IGNORECASE)
ARXIV_URL_RE = re.compile(
    r"^https?://(?:www\.|export\.)?arxiv\.org/(?:abs|pdf|format)/"
    r"([a-z\-]+(?:\.[A-Z]{2})?/\d{7}|\d{2}(?:0[1-9]|1[0-2])\.\d{4,5})(v\d+)?",
    re.IGNORECASE,
)
REQUIRED_FIELDS = ("title", "url", "source", "year")


def _read_text_auto(path: str) -> str:
    """v9.0.0 文本读取回退链：utf-8-sig（去 BOM）→ GB18030 → utf-8 replace。"""
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            with open(path, encoding="gb18030") as f:
                return f.read()
        except (UnicodeDecodeError, LookupError):
            return open(path, encoding="utf-8-sig", errors="replace").read()


def _strip_script_style(s: str) -> str:
    """状态机剥离 <script>/<style> 块：按 depth 计数支持嵌套；未闭合者吞到 EOF
    （审计必修5——非贪婪成对正则遇未闭合/嵌套会泄漏脚本文本）。"""
    low = s.lower()
    out, i, n = [], 0, len(s)
    while i < n:
        j1, j2 = low.find("<script", i), low.find("<style", i)
        cands = [x for x in (j1, j2) if x != -1]
        if not cands:
            out.append(s[i:])
            break
        p0 = min(cands)
        out.append(s[i:p0])
        tag = "script" if low.startswith("<script", p0) else "style"
        gt = low.find(">", p0)
        if gt == -1:
            break  # 未闭合开标签 → 吞到 EOF
        depth, q = 1, gt + 1
        open_tok, close_tok = "<" + tag, "</" + tag
        while depth > 0 and q < n:
            if low.startswith(close_tok, q):
                depth -= 1
                e = low.find(">", q)
                q = (e + 1) if e != -1 else n
            elif low.startswith(open_tok, q):
                depth += 1
                e = low.find(">", q)
                q = (e + 1) if e != -1 else n
            else:
                q += 1
        i = q
    return "".join(out)


_DOCX_MAX_XML = 50 * 1024 * 1024  # 解压上限 50MB（审计必修3 zip bomb 闸）


def read_document_text(path: str) -> str:
    """v9.0.0 F100 文档直读：.docx/.html/.htm/.txt/.md 统一读为纯文本（stdlib）。

    - .docx：zipfile + XML 解 word/document.xml——段落（w:p）内 w:t 文本按
      段落换行拼接（嵌套段落独立成段不重复；w:br 补空格；表格内段落一并收集）
    - .html/.htm：状态机去 script/style（嵌套/未闭合不泄漏）→ 去注释 →
      块级标签转换行/内联标签剥除（不拆词）→ 实体反转义
    - .pdf/.doc：诚实 ValueError（明确报错，绝不静默空返回）
    - 文本类：utf-8-sig（剥 BOM）→ GB18030 回退 → replace
    读失败一律 ValueError（CLI 侧统一 rc=2 报错）。"""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        raise ValueError(
            "PDF 直读不支持（.docx/.html/.txt/.md 已支持直读）"
            "——请另存为 .docx/.txt 后重试")
    if ext == ".doc":
        raise ValueError("旧版 .doc 二进制格式不支持——请另存为 .docx 后重试")
    if ext == ".docx":
        try:
            with zipfile.ZipFile(path) as z:
                with z.open("word/document.xml") as f:
                    xml_bytes = f.read(_DOCX_MAX_XML + 1)
        except (zipfile.BadZipFile, KeyError, OSError, RuntimeError) as e:
            # 审计必修2：加密 zip 抛 RuntimeError——统一转 ValueError（rc=2）
            raise ValueError(
                f"无法读取 .docx（{type(e).__name__}）——文件损坏/加密或非 Word 文档")
        if len(xml_bytes) > _DOCX_MAX_XML:
            raise ValueError(
                f".docx 解压超上限 {_DOCX_MAX_XML // (1024 * 1024)}MB——疑似异常大文档")
        try:
            root = _ET.fromstring(xml_bytes)
        except _ET.ParseError as e:
            raise ValueError(f".docx 内 document.xml 解析失败（{e}）")
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        order, own = [], {}

        def _walk(el, cur_p):
            for ch in list(el):
                if ch.tag == ns + "p":
                    own[id(ch)] = []  # 嵌套段落独立成段（审计可选2）
                    order.append(ch)
                    _walk(ch, ch)
                elif ch.tag == ns + "t":
                    if cur_p is not None:
                        own[id(cur_p)].append(ch.text or "")
                elif ch.tag == ns + "br":
                    if cur_p is not None:
                        own[id(cur_p)].append(" ")
                else:
                    _walk(ch, cur_p)

        _walk(root, None)
        paras = ["".join(own[id(p)]) for p in order]
        return "\n".join(x for x in paras if x.strip())
    if ext in (".html", ".htm"):
        try:
            raw = _read_text_auto(path)
        except OSError as e:
            raise ValueError(f"无法读取 .html（{e}）")
        raw = _strip_script_style(raw)
        raw = re.sub(r"(?s)<!--.*?-->", " ", raw)
        raw = re.sub(
            r"(?i)</?(?:p|div|li|ul|ol|h[1-6]|tr|table|section|article|header|"
            r"footer|blockquote|pre|title)\b[^>]*>", "\n", raw)
        raw = re.sub(r"(?i)<br\s*/?>", "\n", raw)
        raw = re.sub(
            r"""(?s)<[^>"']*(?:(?:"[^"]*"|'[^']*')[^>"']*)*>""", "", raw)
        raw = html_unescape(raw)
        lines = [" ".join(l.split()) for l in raw.splitlines()]
        return "\n".join(l for l in lines if l)
    try:
        return _read_text_auto(path)
    except OSError as e:
        raise ValueError(f"无法读取文档（{e}）")


def extract_arxiv_id(ref: dict) -> str:
    """从引用中提取 arXiv ID（v1.5）：显式 arxiv 字段优先（支持 "arXiv:" 前缀），
    其次识别 url 中的 arxiv.org/abs|pdf/<id>。格式校验通过才返回，否则 ""。"""
    raw = str(ref.get("arxiv") or "").strip()
    if not raw:
        m = ARXIV_URL_RE.match(str(ref.get("url") or "").strip())
        if m:
            raw = m.group(1) + (m.group(2) or "")
    raw = re.sub(r"(?i)^arxiv\s*:\s*", "", raw).strip()
    if ARXIV_NEW_RE.match(raw) or ARXIV_OLD_RE.match(raw):
        return raw
    return ""


def classify_tier(url: str, medical: bool = False) -> str:
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return "unknown"
    for tier, patterns in TIER_RULES:
        for pat in patterns:
            if re.search(pat, host):
                return tier
    if medical:
        for pat in MEDICAL_JOURNAL_PATTERNS:
            if re.search(pat, host):
                return "journal"
    return "blog"


def normalize_url(url: str) -> str:
    p = urlparse(url.strip())
    return urlunparse((p.scheme.lower(), (p.netloc or "").lower(), p.path.rstrip("/"), "", "", ""))


PUBMED_URL_RE = re.compile(r"^https?://pubmed\.ncbi\.nlm\.nih\.gov/(\d+)/?$")


def _cjk_norm(s: str) -> str:
    """v3.10 中英混排标题归一化：全角→半角、去空白与标点、小写，仅保留
    字母数字与 CJK 表意文字。跨语言桥接比对与克隆引用检测共用——中文文献
    引用中全角标点/空格变体极常见，不归一会把同一题名误判成两个。"""
    out = []
    for ch in str(s or "").lower():
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:  # 全角 ASCII 区 → 半角
            ch = chr(o - 0xFEE0)
        elif ch == "\u3000":  # 全角空格
            continue
        if ch.isalnum() or "\u4e00" <= ch <= "\u9fff":
            out.append(ch)
    return "".join(out)


def _script_family(s: str) -> str:
    """v3.15 文字系统族判定（跨语言守卫用）：返回文本的主导文字系统。
    latin / cyrillic / greek / han / kana / hangul / none。假名在场即判 kana
    （假名仅用于日文——中日汉字题名借此可分）。跨族题名的字符相似度天然
    不可信，这正是守卫要扩到「中英之外」的依据：俄文/希腊文/日文声称题名
    对英文登记名，旧守卫（只认 CJK）会漏判导致 sim 低被误判 invalid。"""
    from collections import Counter

    cnt = Counter()
    for ch in str(s or ""):
        o = ord(ch)
        if 0x0400 <= o <= 0x04FF:
            cnt["cyrillic"] += 1
        elif 0x0370 <= o <= 0x03FF or 0x1F00 <= o <= 0x1FFF:
            cnt["greek"] += 1
        elif 0x3040 <= o <= 0x30FF:
            cnt["kana"] += 1
        elif 0xAC00 <= o <= 0xD7AF or 0x1100 <= o <= 0x11FF:
            cnt["hangul"] += 1
        elif 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF:
            cnt["han"] += 1
        elif ch.isalpha():
            cnt["latin"] += 1
    if not cnt:
        return "none"
    if cnt.get("kana"):
        return "kana"
    return cnt.most_common(1)[0][0]


def _title_sim(a: str, b: str) -> float:
    """题名比对双通道取 max：序列相似度（SequenceMatcher）+ 词集 Jaccard。
    后者对「登记版题名词序重排」鲁棒——ACR/EULAR 分类标准登记题名把年份
    提前（"2013 classification criteria...: an American College..."），
    声称题名（参考文献写法）与登记题名词序不同，纯序列比对给 <0.5 误判
    （实测 2026-10-14，PMID 24122180）。v4.3.0 起为模块级（OpenAlex 找锚
    通道复用同一比对口径，避免两套相似度漂移）。"""
    a_n, b_n = _cjk_norm(a).lower(), _cjk_norm(b).lower()
    seq = difflib.SequenceMatcher(None, a_n, b_n).ratio()
    # 词集用原始题名（保留空格）切词——_cjk_norm 输出是无空格连续串，
    # 在其上 findall 只会得到一个超长 token，Jaccard 退化为包含度（实测踩坑）
    ta = set(re.findall(r"[a-z0-9\u4e00-\u9fff]+", str(a).lower()))
    tb = set(re.findall(r"[a-z0-9\u4e00-\u9fff]+", str(b).lower()))
    jac = (len(ta & tb) / len(ta | tb)) if (ta or tb) else 0.0
    return max(seq, jac)


_CN_JOURNAL_TA = {
    "中华儿科杂志": "Zhonghua Er Ke Za Zhi",
    "中华医学杂志": "Zhonghua Yi Xue Za Zhi",
    "中华结核和呼吸杂志": "Zhonghua Jie He He Hu Xi Za Zhi",
    "中华心血管病杂志": "Zhonghua Xin Xue Guan Bing Za Zhi",
    "中华内科杂志": "Zhonghua Nei Ke Za Zhi",
    "中华外科杂志": "Zhonghua Wai Ke Za Zhi",
    "中华妇产科杂志": "Zhonghua Fu Chan Ke Za Zhi",
    "中华放射学杂志": "Zhonghua Fang She Xue Za Zhi",
    "中华血液学杂志": "Zhonghua Xue Ye Xue Za Zhi",
    "中华护理杂志": "Zhonghua Hu Li Za Zhi",
    "中华预防医学杂志": "Zhonghua Yu Fang Yi Xue Za Zhi",
    "中华流行病学杂志": "Zhonghua Liu Xing Bing Xue Za Zhi",
    "中华肿瘤杂志": "Zhonghua Zhong Liu Za Zhi",
    "中华耳鼻咽喉头颈外科杂志": "Zhonghua Er Bi Yan Hou Tou Jing Wai Ke Za Zhi",
    "中华眼科杂志": "Zhonghua Yan Ke Za Zhi",
    "中华口腔医学杂志": "Zhonghua Kou Qiang Yi Xue Za Zhi",
    "中华病理学杂志": "Zhonghua Bing Li Xue Za Zhi",
}


def _ta_for_journal(source: str) -> str:
    """中文刊名 → NLM TA；否则原样返回（英文引用的著录缩写通常即 TA）。"""
    s = re.sub(r"[\s《》*]+", "", str(source or ""))
    return _CN_JOURNAL_TA.get(s) or str(source or "").strip()


_JOURNAL_ACRO = {
    # 不透明缩写(不可按词首拆分匹配的 NLM 缩写)→全称;小写无句点
    "jama": "journal of the american medical association",
    "pnas": "proceedings of the national academy of sciences",
    "bmj": "british medical journal",
    "jco": "journal of clinical oncology",
    "jnci": "journal of the national cancer institute",
    "ajr": "american journal of roentgenology",
    "jid": "journal of investigative dermatology",
    "jacc": "journal of the american college of cardiology",
}


def _journal_tokens(s: str) -> list:
    return re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", str(s).lower())


def _journal_acro_expand(name: str) -> str:
    """不透明缩写展开(双向);其余原样返回。"""
    k = re.sub(r"[^a-z0-9 ]", "", str(name).lower()).strip()
    if k in _JOURNAL_ACRO:
        return _JOURNAL_ACRO[k]
    return str(name)


def _journal_consistent(claimed: str, registry: str) -> bool:
    """期刊名一致性(宽容口径,与 v1.6 DOI 路径同哲学):
    ①规范化后互含→一致 ②NLM 式缩写:短名各词按序匹配长名词首(可跳虚词)
    →一致 ③不透明缩写(JAMA/PNAS 等)经 _JOURNAL_ACRO 展开后再比 ④跨语言跳过。"""
    c = str(claimed or "").strip().lower()
    r = str(registry or "").strip().lower()
    if not c or not r:
        return True
    cn, rn = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", c), re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", r)
    if not cn or not rn:
        return True  # 跨语言不可比,跳过
    if bool(re.search(r"[\u4e00-\u9fff]", c)) != bool(re.search(r"[\u4e00-\u9fff]", r)):
        return True  # 拉丁 vs CJK:字系不同不可比,跳过(v1.6 同语义)
    if cn in rn or rn in cn:
        return True
    for a, b in ((c, r), (r, c)):
        ea, eb = _journal_acro_expand(a), _journal_acro_expand(b)
        if ea != a or eb != b:
            an, bn = re.sub(r"[^a-z0-9]+", "", ea), re.sub(r"[^a-z0-9]+", "", eb)
            if an in bn or bn in an:
                return True
            ta, tb = _journal_tokens(ea), _journal_tokens(eb)
            short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
            stop = {"of", "the", "and", "in", "for", "on"}
            long_content = [w for w in long_ if w not in stop]
            j, hit = 0, 0
            ok = True
            for st in short:
                if st in stop:
                    continue
                while j < len(long_content) and not long_content[j].startswith(st):
                    j += 1
                if j >= len(long_content):
                    ok = False
                    break
                hit += 1
                j += 1
            if ok and hit >= max(1, len([w for w in short if w not in stop])):
                return True
    ct, rt = _journal_tokens(c), _journal_tokens(r)
    short, long_ = (ct, rt) if len(ct) <= len(rt) else (rt, ct)
    stop = {"of", "the", "and", "in", "for", "on"}
    long_content = [w for w in long_ if w not in stop]
    j, hit, ok = 0, 0, True
    for st in short:
        if st in stop:
            continue
        while j < len(long_content) and not long_content[j].startswith(st):
            j += 1
        if j >= len(long_content):
            ok = False
            break
        hit += 1
        j += 1
    return bool(ok and hit >= max(1, len([w for w in short if w not in stop])))


FIELD_ZH = {
    "title": "标题(title)",
    "url": "链接(url)",
    "source": "来源(source)",
    "year": "年份(year)",
}


def missing_fields(ref: dict) -> list:
    miss = [f for f in REQUIRED_FIELDS if not ref.get(f)]
    if "url" in miss and (
        (ref.get("doi") and DOI_RE.match(str(ref["doi"]).strip()))
        or (ref.get("pmid") and PMID_RE.match(str(ref["pmid"]).strip()))
        or extract_arxiv_id(ref)
    ):
        miss.remove("url")
    return [FIELD_ZH.get(f, f) for f in miss]


def ref_to_url(ref: dict) -> str:
    """url → doi → arxiv → pmid 四级解析，返回最终可检查的 URL。字段统一强转为字符串。"""
    url = str(ref.get("url") or "").strip()
    if url:
        return url
    doi = str(ref.get("doi") or "").strip()
    if doi and DOI_RE.match(doi):
        return f"https://doi.org/{doi}"
    arxiv = extract_arxiv_id(ref)
    if arxiv:
        return f"https://arxiv.org/abs/{arxiv}"
    pmid = str(ref.get("pmid") or "").strip()
    if pmid and PMID_RE.match(pmid):
        return f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
    return ""


# ---------------- BibTeX 导入（v1.9，对标 Zotero/EndNote 工作流） ----------------


def _bib_unbrace(value: str) -> str:
    """BibTeX 字段值清理：还原常见 TeX 转义（\\& → & 等）、去花括号与转义残留、
    压缩空白。刻意不做重音展开（Schr\\"oder 类）——标题比对走模糊相似度，无需精确。"""
    v = re.sub(r"\\([{}&%$#_])", r"\1", str(value or ""))
    v = v.replace("{", "").replace("}", "").replace("\\", "")
    return re.sub(r"\s+", " ", v).strip()


def _bib_entry_to_ref(etype: str, f: dict) -> dict:
    """BibTeX 字段 → 引用 schema。source 依次取 journal/booktitle/journaltitle/
    publisher；howpublished 含 \\url 宏时只取链接不进 source（避免垃圾来源名）。"""

    def g(k):
        return _bib_unbrace(f.get(k, ""))

    url = g("url")
    if not url:
        for k in ("url", "howpublished", "note"):
            m = re.search(r"\\url\{([^}]+)\}", str(f.get(k) or ""))
            if m:
                url = m.group(1).strip()
                break
    src = g("journal") or g("booktitle") or g("journaltitle") or g("publisher")
    if not src:
        hp = str(f.get("howpublished") or "")
        if hp and "\\url" not in hp:
            src = _bib_unbrace(hp)
    ref = {
        "title": g("title"),
        # BibTeX 多作者分隔符 " and " 归一为逗号——姓氏提取按逗号分段
        "authors": g("author").replace(" and ", ", "),
        "source": src,
        "year": re.sub(r"[^0-9]", "", g("year"))[:4] or None,
        "doi": g("doi"),
        "url": url,
        "pmid": re.sub(r"[^0-9]", "", g("pmid")),
        # v9.4.0 F104 审计必修7：BibTeX 卷/期/页/出版者/ISBN 映射（格式审计原料）
        "volume": g("volume"),
        "issue": g("number") or g("issue"),
        "pages": g("pages"),
        "publisher": g("publisher"),
        "isbn": g("isbn"),
    }
    eprint = g("eprint")
    if eprint and g("archiveprefix").lower() in ("arxiv", ""):
        ref["arxiv"] = eprint
    return {k: v for k, v in ref.items() if v not in ("", None)} or {"title": ""}


def _parse_bibtex_core(text: str):
    """内部：返回 (refs, keys) 一一对应；@comment/@preamble/@string 整体跳过
    （支持嵌套括号）；未闭合坏条目隔离在下一个条目起点之前（不吞并后续条目）；
    花括号/引号值支持嵌套与转义引号。"""
    refs, keys = [], []
    n = len(text)

    def _find_close(start: int, op: str, cl: str) -> int:
        depth, inq, k = 1, False, start
        while k < n:
            ch = text[k]
            if ch == "\\":
                k += 2
                continue
            if ch == '"':
                inq = not inq
            elif not inq:
                if ch == op:
                    depth += 1
                elif ch == cl:
                    depth -= 1
                    if depth == 0:
                        return k
            k += 1
        return -1

    def _next_at(pos: int):
        while True:
            at = text.find("@", pos)
            if at < 0:
                return -1, None
            mm = re.match(r"@([A-Za-z]+)\s*([{(])", text[at:])
            if mm:
                return at, mm
            pos = at + 1

    i = 0
    while i < n:
        at, ms = _next_at(i)
        if at < 0:
            break
        etype0 = ms.group(1).lower()
        op0 = ms.group(2)
        cl0 = "}" if op0 == "{" else ")"
        if etype0 in ("comment", "preamble", "string"):
            c0 = _find_close(at + ms.end(), op0, cl0)
            i = (c0 + 1) if c0 >= 0 else at + ms.end()
            continue
        m = re.match(r"@([A-Za-z]+)\s*([{(])\s*([^,\s]*)\s*,", text[at:])
        if not m:
            i = at + 1
            continue
        etype = m.group(1).lower()
        op = m.group(2)
        cl = "}" if op == "{" else ")"
        body_start = at + m.end()
        close = _find_close(body_start, op, cl)
        if close >= 0:
            body = text[body_start:close]
            i = close + 1
        else:
            nxt, _ms2 = _next_at(body_start)
            body = text[body_start:nxt if nxt >= 0 else n]
            i = nxt if nxt >= 0 else n
        fields = {}
        j, bn = 0, len(body)
        while j < bn:
            fm = re.match(r"\s*([A-Za-z][A-Za-z0-9_-]*)\s*=\s*", body[j:])
            if not fm:
                j += 1
                continue
            j += fm.end()
            if j < bn and body[j] == "{":
                k, d = j + 1, 1
                while k < bn and d > 0:
                    if body[k] == "\\":
                        k += 2
                        continue
                    if body[k] == "{":
                        d += 1
                    elif body[k] == "}":
                        d -= 1
                    k += 1
                raw = body[j + 1:k - 1] if d == 0 else body[j + 1:k]
                j = k
            elif j < bn and body[j] == '"':
                k, d, buf = j + 1, 0, []
                while k < bn:
                    c = body[k]
                    if c == "\\" and k + 1 < bn:
                        buf.append(c)
                        buf.append(body[k + 1])
                        k += 2
                        continue
                    if c == '"' and d == 0:
                        break
                    if c == "{":
                        d += 1
                    elif c == "}" and d > 0:
                        d -= 1
                    buf.append(c)
                    k += 1
                raw = "".join(buf)
                j = k + 1
            else:
                k = j
                while k < bn and body[k] not in ",\n\r":
                    k += 1
                raw = body[j:k].strip()
                j = k
            fields[fm.group(1).lower()] = raw
            while j < bn and body[j] in ", \t\r\n":
                j += 1
        if fields:
            refs.append(_bib_entry_to_ref(etype, fields))
            keys.append(m.group(3) or "")
    return refs, keys

def parse_bibtex(text: str) -> list:
    """v1.9 最小 BibTeX 解析器入口（行为不变：返回引用列表；带键版本见
    parse_bibtex_with_keys）。支持常规条目、嵌套花括号/引号/多行字段；
    @comment/@preamble/@string 跳过；坏条目降级缺字段；无法解析返回空列表。"""
    return _parse_bibtex_core(text)[0]


# ---------------- v10.7.0 F117 LaTeX 项目引用审计（--check-tex / --tex-bib） ----------------
# 静态离线审计 .tex 项目：抽取 \cite* 家族引用键（\citep/\citet/\parencite/\textcite/
# \autocite/\nocite 等）、\bibitem 定义键与 \bibliography/\addbibresource 声明的 .bib
# 文件（可另用 --tex-bib 显式补充），与 BibTeX 条目键对账 → 缺失条目（引了没定义）/
# 未引用条目（定义了没引）/ 重复定义 / 缺失 bib 文件；绝不改判定、不改 tex/bib 文件。

_F117_MAX_TEX = 5 * 1024 * 1024
_F117_MAX_BIB = 10 * 1024 * 1024
_F117_CITE_CMD_RE = re.compile(
    r"\\(citep|citet|citealp|citealt|citeauthor|citeyearpar|citeyear|"
    r"cites|parencites|parencite|textcites|textcite|autocites|autocite|"
    r"footcites|footcite|smartcites|smartcite|supercites|supercite|"
    r"fullcites|fullcite|cite|Citep|Citet|Citealp|Citealt|Citeauthor|"
    r"nocite)\*?")
_F117_OPT_RE = re.compile(r"\s*\[[^\]]*\]")
_F117_GROUP_RE = re.compile(r"\s*\{([^}]*)\}")
_F117_BIBITEM_RE = re.compile(r"\\bibitem\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")
_F117_BIBRES_RE = re.compile(r"\\bibliography\s*\{([^}]*)\}")
_F117_ADDBIB_RE = re.compile(r"\\addbibresource\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")


def _f117_strip_comments(text: str) -> str:
    """逐行去掉未转义 % 后的注释（保持换行；反斜杠奇偶判定转义）。"""
    out = []
    for line in str(text or "").splitlines():
        cut, bs = len(line), 0
        for i, ch in enumerate(line):
            if ch == "\\":
                bs += 1
                continue
            if ch == "%" and bs % 2 == 0:
                cut = i
                break
            bs = 0
        out.append(line[:cut])
    return "\n".join(out)


def parse_bibtex_with_keys(text: str) -> list:
    """v10.7.0 F117 带条目键的 BibTeX 解析：返回 [{"key": str, "ref": dict}]，
    与 parse_bibtex 共用同一核心解析（@comment/@preamble/@string 跳过；坏条目
    降级为缺字段引用；key 保持大小写与连字符原样）。"""
    refs, keys = _parse_bibtex_core(text)
    return [{"key": k, "ref": r} for k, r in zip(keys, refs)]


def _f117_declared_bib_files(tex_path: str):
    """解析 tex 声明的 .bib 文件 → (存在的绝对 realpath 列表, 缺失声明列表)。
    仅当声明不以 .bib（大小写不敏感）结尾时追加 .bib；注释已剥离。"""
    p = os.path.expanduser(str(tex_path or "").strip())
    base = os.path.dirname(os.path.abspath(p))
    raw = open(p, encoding="utf-8-sig", errors="replace").read()
    code = _f117_strip_comments(raw)
    declared = []
    for m in list(_F117_BIBRES_RE.finditer(code)) + list(_F117_ADDBIB_RE.finditer(code)):
        for part in m.group(1).split(","):
            part = part.strip()
            if not part:
                continue
            if not part.lower().endswith(".bib"):
                part += ".bib"
            declared.append(part)
    bib_files, missing_bib, seen_src = [], [], set()
    for part in declared:
        cand = part if os.path.isabs(part) else os.path.join(base, part)
        rp = os.path.realpath(os.path.expanduser(cand))
        if not os.path.isfile(rp):
            if part not in missing_bib:
                missing_bib.append(part)
            continue
        if rp not in seen_src:
            seen_src.add(rp)
            bib_files.append(rp)
    return bib_files, missing_bib


def latex_citation_audit(tex_path: str, bib_paths: list = None) -> dict:
    """v10.7.0 F117 静态 LaTeX 引用对账（纯离线；不修改任何文件）。

    tex_path 必须为 .tex 文件（>5MB 拒绝）；bib_paths 可选显式 .bib 路径列表
    （与 tex 内 \\bibliography/\\addbibresource 声明的文件合并去重）。显式 bib
    路径缺失抛 ValueError；tex 声明但缺失的 bib 记入 missing_bib_files。
    """
    if isinstance(bib_paths, str):
        bib_paths = [x.strip() for x in bib_paths.split(",") if x.strip()]
    p = os.path.expanduser(str(tex_path or "").strip())
    if not p or not os.path.isfile(p):
        raise ValueError(f"tex 文件不存在：{p}")
    if os.path.getsize(p) > _F117_MAX_TEX:
        raise ValueError(f"tex 文件过大（> {_F117_MAX_TEX} 字节）")
    raw = open(p, encoding="utf-8-sig", errors="replace").read()
    if len(raw) > _F117_MAX_TEX:
        raise ValueError(f"tex 文件过大（{len(raw)} 字符，上限 {_F117_MAX_TEX}）")
    code = _f117_strip_comments(raw)
    # 1) 引用键（按出现顺序计数；支持 biblatex 多组 *cites{a}{b} 与可选 [..]）
    counts = {}
    wildcard = False
    pos = 0
    while True:
        m = _F117_CITE_CMD_RE.search(code, pos)
        if not m:
            break
        cmd = m.group(1)
        j = m.end()
        groups = []
        multi = cmd.endswith("cites")
        while True:
            jj = j
            for _ in range(2):
                mo = _F117_OPT_RE.match(code[jj:])
                if not mo:
                    break
                jj += mo.end()
            mg = _F117_GROUP_RE.match(code[jj:])
            if not mg:
                break
            groups.append(mg.group(1))
            j = jj + mg.end()
            if not multi:
                break
        if groups:
            for g in groups:
                for k in g.split(","):
                    k = k.strip()
                    if not k:
                        continue
                    if k == "*" and cmd == "nocite":
                        wildcard = True
                        continue
                    counts[k] = counts.get(k, 0) + 1
            pos = j
        else:
            pos = m.end()
    # 2) \bibitem 定义
    bibitem_keys = []
    for m in _F117_BIBITEM_RE.finditer(code):
        k = m.group(1).strip()
        if k:
            bibitem_keys.append(k)
    # 3) bib 资源声明
    bib_files, missing_bib = _f117_declared_bib_files(p)
    seen_src = set(bib_files)
    for x in (bib_paths or []):
        xp = os.path.expanduser(str(x).strip())
        if not xp:
            continue
        if not os.path.isfile(xp):
            raise ValueError(f"显式 bib 文件不存在：{xp}")
        rp = os.path.realpath(xp)
        if rp not in seen_src:
            seen_src.add(rp)
            bib_files.append(rp)
    # 4) BibTeX 定义键
    bib_defs, dup_bib, dup_item = [], [], []
    seen_def = set()
    for bf in bib_files:
        if os.path.getsize(bf) > _F117_MAX_BIB:
            raise ValueError(f"bib 文件过大：{os.path.basename(bf)}")
        braw = open(bf, encoding="utf-8-sig", errors="replace").read()
        if len(braw) > _F117_MAX_BIB:
            raise ValueError(f"bib 文件过大：{os.path.basename(bf)}")
        for ent in parse_bibtex_with_keys(braw):
            k = ent["key"].strip()
            if not k:
                continue
            if k in seen_def:
                dup_bib.append(k)
                continue
            seen_def.add(k)
            bib_defs.append((k, ent["ref"]))
    seen_item = set()
    items = []
    for k in bibitem_keys:
        if k in seen_item:
            dup_item.append(k)
            continue
        seen_item.add(k)
        items.append(k)
        if k in seen_def:
            dup_item.append(k)  # bib 与 \\bibitem 跨源重复也算重复定义
    defined = {}
    for k, ref in bib_defs:
        defined[k] = ref
    for k in items:
        defined.setdefault(k, {})
    missing = [{"key": k, "count": counts[k]}
               for k in sorted(counts) if k not in defined]
    uncited = [] if wildcard else [
        {"key": k, "title": str(defined[k].get("title") or "")[:200],
         "doi": str(defined[k].get("doi") or "")[:200]}
        for k in sorted(defined) if k not in counts]
    dups = sorted(set(dup_bib + dup_item))
    return {
        "tex": os.path.basename(p),
        "n_citations": sum(counts.values()),
        "n_cited_unique": len(counts),
        "n_defined_unique": len(defined),
        "n_missing": len(missing),
        "n_uncited": len(uncited),
        "missing_entries": missing,
        "uncited_entries": uncited,
        "cited_keys": [{"key": k, "count": counts[k]} for k in sorted(counts)],
        "duplicate_keys": dups,
        "bibitem_count": len(items),
        "bib_sources": [os.path.basename(x) for x in bib_files],
        "missing_bib_files": missing_bib,
        "wildcard_nocite": wildcard,
        "advisory": "static LaTeX citation cross-check only; no truth verdict",
    }


def render_latex_audit_md(audit: dict) -> str:
    """v10.7.0 F117 LaTeX 引用审计报告（markdown；畸形输入稳健/转义）。"""
    a = audit if isinstance(audit, dict) else {}

    def _esc(s, n=0):
        s = str(s if s is not None else "")
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        s = s.replace("\n", " ").replace("|", "\\|")
        return (s[: n - 3] + "...") if n and len(s) > n else s

    lines = [
        "# LaTeX 引用审计（F117）",
        "",
        f"- 源文件：{_esc(a.get('tex', '-'))}；引用 {a.get('n_citations', 0)} 处 / "
        f"{a.get('n_cited_unique', 0)} 键；定义 {a.get('n_defined_unique', 0)} 键"
        f"（bibitem {a.get('bibitem_count', 0)}）",
        f"- 缺失条目（引了没定义）{a.get('n_missing', 0)}；未引用条目（定义了没引）"
        f"{a.get('n_uncited', 0)}；重复定义 {len(a.get('duplicate_keys') or [])}",
        f"- bib 来源：{_esc(', '.join(str(x) for x in (a.get('bib_sources') or [])) or '-')}"
        f"；缺失 bib 文件：{_esc(', '.join(str(x) for x in (a.get('missing_bib_files') or [])) or '-')}",
        "- 说明：纯静态离线对账（advisory），不判断文献真伪、不改 tex/bib 文件。",
        "",
    ]
    if a.get("wildcard_nocite"):
        lines += ["- 含 `\\nocite{*}`（全部条目视为被引用）；未引用列表仅供参考。", ""]
    miss = a.get("missing_entries") if isinstance(a.get("missing_entries"), list) else []
    lines.append("## 缺失条目（引了没定义）")
    lines.append("")
    if miss:
        lines += ["| 引用键 | 引用次数 |", "|---|---|"]
        for m in miss:
            if isinstance(m, dict):
                lines.append("| %s | %s |" % (_esc(m.get("key", "")),
                                              _esc(m.get("count", 0))))
    else:
        lines.append("（无）")
    lines.append("")
    unc = a.get("uncited_entries") if isinstance(a.get("uncited_entries"), list) else []
    lines.append("## 未引用条目（定义了没引）")
    lines.append("")
    if unc:
        lines += ["| 定义键 | 题名 | DOI |", "|---|---|---|"]
        for u in unc:
            if isinstance(u, dict):
                lines.append("| %s | %s | %s |" % (
                    _esc(u.get("key", "")), _esc(u.get("title") or "-", 80),
                    _esc(u.get("doi") or "-", 60)))
    else:
        lines.append("（无）")
    dups = a.get("duplicate_keys") if isinstance(a.get("duplicate_keys"), list) else []
    if dups:
        lines += ["", "## 重复定义键", "",
                  "- " + _esc(", ".join(str(x) for x in dups))]
    return "\n".join(lines).rstrip("\n") + "\n"


def load_refs_file(path: str) -> list:
    """--refs 加载：JSON 数组、BibTeX 或 RIS（v10.1.0 F111 补齐 RIS 导入闭环）。
    .bib/.ris 扩展名直接走对应解析；JSON 解析失败且内容以 @ 或 TY 标签开头时
    自动降级 BibTeX/RIS（用户存错扩展名也能跑）。"""
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        text = f.read()
    if text.startswith("\ufeff"):
        text = text[1:]
    if path.lower().endswith(".ris"):
        refs = parse_ris(text)
        if not refs:
            raise ValueError("RIS 文件中没有解析到任何条目（应有 TY  -  ... ER  - ）")
        return refs
    if path.lower().endswith(".bib"):
        refs = parse_bibtex(text)
        if not refs:
            raise ValueError("BibTeX 文件中没有解析到任何条目（应有 @article{...} 等）")
        return refs
    if path.lower().endswith((".md", ".markdown")):
        # v4.0.0 医学文档直接核验：markdown 参考文献节 Vancouver 条目提取
        refs = parse_markdown_refs(text)
        if not refs:
            raise ValueError(
                "markdown 中未解析到编号参考文献条目（应有 '## 参考文献' 节与 '1. ' 编号行）"
            )
        return refs
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        if text.lstrip().startswith("@"):
            refs = parse_bibtex(text)
            if not refs:
                raise ValueError("内容以 @ 开头但 BibTeX 解析到 0 条，请检查文件格式")
            return refs
        if re.search(r"^\s*TY\s{1,4}-", text, re.M):
            refs = parse_ris(text)
            if not refs:
                raise ValueError("内容为 RIS（TY 标签）但解析到 0 条，请检查文件格式")
            return refs
        raise


_REF_SECTION_RE = re.compile(r"(?:^|\n)#{0,6}\s*(?:\d+[.、]?\s*)?(?:参考文献|References)[^\n]*\n")


def parse_markdown_refs(text: str) -> list:
    """v4.0.0 从 markdown「参考文献」节提取 Vancouver 编号条目（医学文档主流形态：
    `1. **作者, et al.** 题名. *期刊*. 年;卷(期):页.`——无 DOI/PMID/URL）。
    提取的条目走 PubMed 题名反查通道（pubmed_title_reverse_lookup）获得官方核验。
    解析保守：无编号行/段数不足/题名过短的行跳过。

    v4.2.0（GB/T 7714 变体实测扩展）：16 条带内联 PMID 的 GB/T 著录全军覆没驱动——
    - 编号行支持 `[1] ` 方括号（与 `1. ` 并列，GB/T 最常见变体）；
    - 标题行支持裸「参考文献」行（无 # 前缀）；
    - 内联标识符提取：`PMID: 39429074` / `DOI: 10.xxx/yyy` 进 ref 字段——
      著录里带着官方锚，此前却被当无标识符引用盲查；
    - 卷(期):页提取 → volume/issue/pages（卷期页锚定通道原料）；
    - `[J]`/`[EB/OL]` 类型标记剥除；期刊段内「年, 卷(期): 页」残尾清理。"""
    refs = []
    m = _REF_SECTION_RE.search(text)
    body = text[m.end() :] if m else text
    for raw in body.splitlines():
        line = re.sub(r"\*\*|\*|__|_", "", raw.strip())
        mm = re.match(r"^(?:\[(\d{1,3})\][.、]?|(\d{1,3})[.、)])\s+(.{10,})$", line)
        if not mm:
            continue
        rest = (mm.group(3) or "").strip()
        if not rest:
            continue
        # 缩写句点不劈（v4.6.0 dogfood 实锤：'U.S. Food and Drug Administration'
        # 被切分器劈开，机构名当了题名）——「单大写字母+.」紧跟的句点不切分；
        # 普通首字母缩略后的题名界（如 N H. Title）不受影响
        segs = [s.strip(" *") for s in re.split(r"(?<![A-Z]\.[A-Z])\.\s+", rest) if s.strip(" *")]
        if len(segs) < 2:
            continue
        year = None
        # 后随数字的年份排除（批准文号 H20093320 里的 2009 不是年份）
        # v7.0.0（深评 P2-新③）：年份只认独立 token——DOI 内部数字串
        # （10.1007/s12070-020-01849-2 的「2070」）不得当年份（前邻数字阻断）
        ym = re.search(r"(?<!\d)(19|20)\d{2}(?!\d)", rest)
        if ym:
            year = int(ym.group(0))
        # 无作者段变体判定：GB/T 允许题名先行著录（`题名[J]. 期刊, 年, 卷(期): 页.`，
        # 机构共识/指南常见）——segs[0] 以文献类型标记结尾即为题名段
        _authors = ""
        if re.search(r"\[[A-Z]{1,2}(?:/(?:OL|CD|DK|MT))?\]\s*$", segs[0] or ""):
            # v4.7.0 点式缩写自愈（审计 P2-A 语义级修复）：链式缩写守卫保护了
            # U.S. 型机构名，也把欧式点式作者（HANSEN J.J. Title[J]）并进了首段。
            # 自愈条件：首段含 ". "（有被守卫吞掉的切分点）+ 基线切分的尾段仍以
            # 类型码结尾（=真题名）+ 头部含点式缩写模式（J.J——区别于普通题名）
            # + 无年份逗号（非期刊段）。三者齐备才拆回，普通题名零影响。
            parts0 = [p.strip(" *") for p in re.split(r"\.\s+", segs[0]) if p.strip(" *")]
            # 审计 P1 形态门：作者头（首段）须呈「姓氏 点式缩写」（HANSEN J.J /
            # SMITH A.B, JONES C.D）——题名自身含 U.S./Q.T.（Cost-effectiveness
            # of U.S. pharmacogenomics...）时形态不符，不拆（基线行为保持）。
            # 题名重建取 parts0[1:] 全部（题名内部的点式缩写也被守卫切开过）
            _authorish = parts0[0].count(" ") <= 4 and all(
                re.match(r"^[A-Za-z'\u2019\-]+(?:,? [A-Z](?:\.[A-Z])+\.?)?$", p.strip())
                for p in parts0[0].split(",")
                if p.strip()
            )
            if (
                len(parts0) >= 2
                and _authorish
                and re.search(r"\[[A-Z]{1,2}(?:/(?:OL|CD|DK|MT))?\]\s*$", parts0[-1])
                and not re.search(r"[,，]\s*(19|20)\d{2}", segs[0])
            ):
                # 该分支的内部切分点全是被守卫阻断的链式缩写（字母.字母.），
                # 切分吃掉的句点属题名本体——". " 重组还原（Q.T. interval 形态）
                segs = [parts0[0], ". ".join(parts0[1:])] + segs[1:]
                title, source = segs[1], (segs[2] if len(segs) >= 3 else "")
                _authors = parts0[0]  # v9.4.0 F104 审计必修4：保留作者段
            else:
                title, source = segs[0], (segs[1] if len(segs) >= 2 else "")
        elif len(segs) >= 3:
            # v6.7.0 作者段形态门（马拉松 P1-0/P1-1 修复）：三段式假设「作者. 题名. 期刊」
            # 有两类真实反例——①题名前置/裸题名式（无作者段）：segs[0] 即题名，
            # 旧逻辑取 segs[1]（期刊段）当题名→DOI 相似度错判 invalid；
            # ②作者前置 Vancouver 式 segs[0]=作者段（维持旧逻辑）。
            # 作者形态判据（保守，强信号才判作者）：含 et al. ／ 中文人名逗号对
            # ／ 短且逗号分段的西文姓氏列表。不满足且长度 ≥25 → 视为题名段。
            _s0 = segs[0] or ""
            _author_like = bool(
                re.search(r"et al\.?\s*$", _s0, re.I)
                or re.search(r"[\u4e00-\u9fff]{2,4}\s*,\s*[\u4e00-\u9fff]{2,4}", _s0)
                or (
                    len(_s0) <= 40
                    and "," in _s0
                    and re.match(r"^[A-Z][A-Za-z'\-]+(\s+[A-Z]\.)?\s", _s0)
                )
                # v6.9.1 机构名作者段（马拉松接管修复——v6.7.0 形态门回归
                # v4.6/v4.7 US 夹具的根因）：短段含前置点式国家缩写（U.S./U.K.）
                # 或机构名词尾（Administration/Agency/Institute/Committee…）
                # → GB/T 机构作者段（"U.S. FDA. Cetirizine…" 的 segs[0]），
                # 题名在 segs[1]。长段（>45）题名内含机构词不受累。
                or re.match(r"^[A-Z]\.[A-Z]\.", _s0)
                or (
                    len(_s0) <= 45
                    and re.search(
                        r"\b(?:Administration|Organization|Organisation|Agency|"
                        r"Institut\w*|Committee|Ministry|Department|Commission|"
                        r"Bureau|Council|Foundation|Society|Association|Center|"
                        r"Centre|Collaboration|Office|Academy|Federation)\b",
                        _s0,
                        re.I,
                    )
                )
            )
            if len(_s0) >= 25 and not _author_like:
                title, source = segs[0], segs[1]
            else:
                title, source = segs[1], segs[2]
                _authors = _s0  # v9.4.0 F104 审计必修4：保留作者段
        else:
            title, source = segs[0], ""
        if source and re.fullmatch(r"(19|20)\d{2}.*", source):
            source = ""
        # 访问日期残段（"(2023)[2026-10-05]" 形态）不作期刊名
        if source and re.match(r"^\((?:19|20)\d{2}\)\[[\d-]+\]$", source):
            source = ""
        if len(title) < 15:
            continue
        # 文献类型标识捕获（v9.4.0 F104 审计必修4：剥除前记录，格式审计用）
        _tm = re.search(r"\[([A-Z]{1,2}(?:/(?:OL|CD|DK|MT))?)\]\s*$", title) or re.search(
            r"\[([A-Z]{1,2}(?:/(?:OL|CD|DK|MT))?)\]\s*$", source)
        _type_marker = ("[%s]" % _tm.group(1)) if _tm else ""
        # 文献类型标记剥除（[J]/[EB/OL]/[M]/[C] 等 GB/T 类型码）
        title = re.sub(r"\[[A-Z]{1,2}(?:/(?:OL|CD|DK|MT))?\]\s*$", "", title).strip()
        source = re.sub(r"\[[A-Z]{1,2}(?:/(?:OL|CD|DK|MT))?\]\s*$", "", source).strip()
        # 期刊段残尾清理（"中华儿科杂志, 2024, 62(11): 1030-1042" → 期刊名）
        source = re.sub(r"[,，]\s*(?:19|20)\d{2}\s*[,，]?.*$", "", source).strip(" .,，")
        entry = {"title": title, "source": source, "year": year}
        if _type_marker:
            entry["type_marker"] = _type_marker
        if _authors:
            entry["authors"] = _authors.strip(" *,，")
        # 内联标识符提取（authoritative anchor 前置——ref_to_url 已支持 PMID→官方 URL）
        pm = re.search(r"PMID\s*[:：]?\s*(\d{6,9})", rest, re.I)
        if pm:
            entry["pmid"] = pm.group(1)
        # v6.9.1（马拉松观察A修复）：DOI 提取 URL 形态优先——真实文档高频出现
        # 「截断裸 token 在前 + 完整 https://doi.org/ URL 在后」（r18/r19 真实
        # 文稿实锤：旧逻辑取首个裸 token→404 假判；URL 内完整 DOI 全 ALIVE）
        _dm_url = re.search(
            r"https?://(?:dx\.)?doi\.org/(10\.\d{4,9}/[^\s，,;；)\]＞»]+)", rest, re.I
        )
        dm = re.search(r"\b(10\.\d{4,9}/[^\s，,;；)]+)", rest)
        if _dm_url:
            entry["doi"] = _dm_url.group(1).rstrip(".,;)")
        elif dm:
            entry["doi"] = dm.group(1).rstrip(".,;)")
        # v4.6.0：EB/OL 著录的 URL 提取（说明书/指南/共识的中文医学文档高频形态）
        # ——仅当无 doi/pmid（强锚优先不遮蔽）；[EB/OL] 引用从裸 unverified 升
        # 「可达性+官方层级」判据
        if "doi" not in entry and "pmid" not in entry:
            um = re.search(r"https?://[^\s，,;；)\]。，＞>”（“]+", rest)
            if um:
                entry["url"] = um.group(0).rstrip(".>）")
        # 卷(期):页 锚定在年份之后提取（避免误抓随机数字）。
        # 实测形态：`2024, 62(11): 1030-1042` / `2014, 134(5): e1474-502` /
        #           `2020, 8: 218`（无期）/ `2020, 35(12)`（无页）
        lm = re.search(
            r"(?:19|20)\d{2}\s*[,，]\s*(\d{1,4})\s*(?:\((\d{1,4})\))?"
            r"(?:\s*[:：]\s*([A-Za-z]{0,2}\d+[A-Za-z0-9]*))?",
            rest,
        )
        if lm:
            entry["volume"] = lm.group(1)
            entry["issue"] = lm.group(2) or ""
            entry["pages"] = lm.group(3) or ""
        refs.append(entry)
    return refs


def clean_title(line: str) -> str:
    """v3.3.1 标题清洗(demo 原型移植):剥序号前缀/ID 后缀/作者段——提升
    DOI/arXiv 元数据匹配的标题相似度(实测 demo 端 AlphaFold 整行 0.66→清洗后 0.9+)。"""
    t = re.sub(r"^(?:\[\d+\]|\d+[.)])\s*", "", line.strip())
    t = re.split(r"\s+(?:doi|pmid|arxiv)\s*[:：]", t, flags=re.I)[0]
    t = re.sub(
        r"(?:,|\.\s)\s*(?:et al\.?|and\s+[A-Z][a-z]+)[^0-9]{0,40}" r"(?:19|20)\d{2}", "", t, count=1
    )
    t = re.sub(r"[.。]\s*(?:19|20)\d{2}.*$", "", t)
    return t.strip()[:200] or line.strip()[:200]


def chunk_text(text: str, size: int = 900, overlap: int = 120) -> list:
    """段落分块（字符级,重叠防切断句界证据）。"""
    if not text:
        return []
    chunks, i = [], 0
    while i < len(text):
        chunks.append(text[i : i + size])
        i += size - overlap
    return chunks


def _tfidf_top(query: str, chunks: list, k: int = 2) -> list:
    """TF-IDF 保底检索（无 ollama 时）。纯标准库实现,选 top-k 索引。"""
    import math

    def tokens(t):
        return re.findall(r"[a-zA-Z0-9\u4e00-\u9fff]+", t.lower())

    q = tokens(query)
    if not q or not chunks:
        return list(range(min(k, len(chunks))))
    df = {}
    for ch in chunks:
        for w in set(tokens(ch)):
            df[w] = df.get(w, 0) + 1
    scores = []
    for ch in chunks:
        toks = tokens(ch)
        tf = {}
        for w in toks:
            tf[w] = tf.get(w, 0) + 1
        sc = sum(tf.get(w, 0) * math.log((len(chunks) + 1) / (df.get(w, 0) + 1)) for w in q)
        scores.append(sc)
    return sorted(range(len(chunks)), key=lambda i: -scores[i])[:k]


def _dup_title_sig(r: dict) -> str:
    """v3.4 去重指纹:引用行的归一化标题(小写去非字母数字)。
    同标识符+同标题=真重复;同标识符+不同标题=T2/T7 型拼接变体,须独立判定。
    审计 B3 修复:归一改走 _cjk_norm(保留 CJK)——旧 [^a-z0-9] 归一会把纯中文
    标题折成空串,导致「异题同 DOI」的两条中文引用被误并成真重复。"""
    return _cjk_norm(r.get("title") or r.get("claim") or "")[:120]


def mark_duplicates(results: list) -> None:
    seen = {}
    kind_zh = {"url": "URL", "doi": "DOI", "pmid": "PMID"}
    for r in results:
        sig = _dup_title_sig(r)
        keys = []
        if r.get("url"):
            keys.append(("url", normalize_url(r["url"]) + "|" + sig))
        if r.get("doi"):
            keys.append(("doi", r["doi"].lower() + "|" + sig))
        if r.get("pmid"):
            keys.append(("pmid", r["pmid"] + "|" + sig))
        hit = next(((k, seen[v]) for k, v in keys if v in seen), None)
        if hit:
            kind, first = hit
            r["note"] = (
                r["note"] + "；" if r["note"] else ""
            ) + f"与 #{first} 重复（同{kind_zh[kind]}）"
            if r["verdict"] == "verified":
                r["verdict"] = "partial"
        else:
            for _, v in keys:
                seen[v] = r["index"]


def _clone_pairs_scan(results: list) -> list:
    """v3.10 克隆引用对扫描（纯函数，零网络）：返回 [{a, b, kind}]。
      R1「同题不同 DOI」：同一真论文被写成多个 DOI 变体——克隆引用，
        至少一个标识为编造/错引（LLM 生成文本最常见的伪造形态之一）。
      R2「同 DOI 不同题」：拼接变体——两键各真但组合造假的前兆形态，
        mark_duplicates 已对其实行独立核验（v3.4 指纹），此处补成对警示。
    不改变五态判定：克隆对是高价值线索而非定罪证据，最终以元数据核验为准。
    归一比对走 _cjk_norm（中英同规）；长度差+quick_ratio 预筛控制 O(n²)
    常数（千条清单为秒级）——审计 B2 披露：预筛只作用于 R1；同 DOI 对
    豁免预筛（R2 无相似度下限，完全不同的标题也要走 R2 判定），预筛
    砍掉的 R2 粗端由 doi_metadata_match 的标题比对兜住。"""
    import difflib as _d

    pairs = []
    items = []
    for r in results:
        t = _cjk_norm(r.get("title") or r.get("claim") or "")
        items.append((r, t))
    n = len(items)
    for i in range(n):
        ra, ta = items[i]
        if len(ta) < 8:
            continue
        da = (ra.get("doi") or "").lower()
        for j in range(i + 1, n):
            rb, tb = items[j]
            db = (rb.get("doi") or "").lower()
            same_doi = bool(da) and da == db
            if len(tb) < 8 or abs(len(ta) - len(tb)) > max(len(ta), len(tb)) * 0.35:
                continue
            sm = _d.SequenceMatcher(None, ta, tb)
            # 审计 B2:预筛只作用于 R1;同 DOI 对豁免(R2 无相似度下限)
            if not same_doi and sm.quick_ratio() < 0.85:
                continue
            sim = sm.ratio()
            if sim >= 0.92 and da and db and da != db:
                pairs.append(
                    {"a": ra["index"], "b": rb["index"], "kind": "clone_doi", "sim": round(sim, 2)}
                )
            elif da and da == db and sim < 0.92:
                pairs.append(
                    {
                        "a": ra["index"],
                        "b": rb["index"],
                        "kind": "clone_title",
                        "sim": round(sim, 2),
                    }
                )
    return pairs


def detect_clone_pairs(results: list) -> int:
    """v3.10 克隆引用搭档检测（主流程调用一次）：扫描克隆对并为双方追加
    警示注记。判定不改——注记明确「以元数据核验为准」。返回克隆对数。"""
    zh = {
        "clone_doi": "同题不同 DOI（克隆引用：至少一个标识为编造或错引）",
        "clone_title": "同 DOI 不同标题（拼接变体警示：判定已各自独立核验）",
    }
    seen_pairs = set()
    cnt = 0
    for p in _clone_pairs_scan(results):
        key = (p["a"], p["b"], p["kind"])
        if key in seen_pairs:
            continue
        seen_pairs.add(key)
        ra = next(r for r in results if r["index"] == p["a"])
        rb = next(r for r in results if r["index"] == p["b"])
        note = f"克隆引用对 #{p['a']}↔#{p['b']}：{zh[p['kind']]}（相似度 {p['sim']}）→ 以元数据核验为准"
        for r in (ra, rb):
            r["note"] = (r["note"] + "；" if r.get("note") else "") + note
        cnt += 1
    return cnt


def collect_clone_pairs(results: list) -> list:
    """v3.10 渲染层只读收集（不写 note——detect_clone_pairs 已写过，渲染
    时重算只为取结构化列表，纯函数幂等零成本）。"""
    return _clone_pairs_scan(results)


# ═══ v3.11.0 清单画像与版本提示：从单条伪造到整批伪装 ═══

VERDICT_ZH = {
    "verified": "✅ verified",
    "partial": "🟡 partial",
    "unreachable": "⚠️ unreachable",
    "invalid": "❌ invalid",
    "unverified": "⏸ unverified",
}


# ═══ v3.7.0 文档级引用核查(--check-document):从清单核验到上下文核验 ═══

_CIT_NUM = re.compile(r"\[(\d{1,3}(?:\s*[,,]\s*\d{1,3})*)\]")
_CIT_RANGE = re.compile(r"\[(\d{1,3})\s*-\s*(\d{1,3})\]")
_CIT_AY = re.compile(
    r"\(([A-Z][A-Za-z\-]+)(?:\s+et\s+al\.)?[,;]\s*(\d{4})\)"  # (Smith, 2023)/(Smith et al., 2023)
    r"|([A-Z][A-Za-z\-]+\s+et\s+al\.)\s*\((\d{4})\)"
)  # Smith et al. (2023) 叙述式
_CIT_DOI = re.compile(r"https?://(?:dx\.)?doi\.org/(10\.[^\s)\]}]+)", re.I)
_SENT_SPLIT = re.compile(r"(?<=[。！？])\s*|(?<=[.!?])\s+(?=[A-Z0-9\u4e00-\u9fff])")
_STOP = set(
    "a an the of in on at to for and or is are was were be been with as by from "
    "that this these those it its we our their his her study paper research "
    "的 与 和 在 是 了 等 对 将 被 从 而 及 其 该 项 项".split()
)


def _sentences(text: str):
    parts = _SENT_SPLIT.split(text)
    return [p.strip() for p in parts if p and len(p.strip()) > 2]


def extract_citations(text: str) -> list:
    """从正文抽取 in-text 引用标记,返回 [{marker, kind, sentence, line, index[]}].
    v7.6.0 F86：附 line（1-based 行号，顺序游标定位）——inline 审稿人视图原料。"""
    out = []
    _pos = 0
    for sent in _sentences(text):
        found = {}
        for m in _CIT_RANGE.finditer(sent):
            lo, hi = int(m.group(1)), int(m.group(2))
            if 1 <= lo <= hi <= 999 and hi - lo <= 20:
                found[m.group(0)] = list(range(lo, hi + 1))
        for m in _CIT_NUM.finditer(sent):
            if m.group(0) in found:
                continue
            idxs = [int(x) for x in re.split(r"\s*[,,]\s*", m.group(1))]
            if all(1 <= x <= 999 for x in idxs):
                found[m.group(0)] = idxs
        for m in _CIT_AY.finditer(sent):
            if m.group(1):
                found[m.group(0)] = ("author-year", m.group(1), m.group(2))
            else:
                found[m.group(0)] = ("author-year", m.group(3).replace(" et al.", ""), m.group(4))
        for m in _CIT_DOI.finditer(sent):
            found[m.group(0)] = ("doi", m.group(1))
        for marker, idxs in found.items():
            kind = (
                "numeric"
                if isinstance(idxs, list)
                else idxs[0] if isinstance(idxs, tuple) else "numeric"
            )
            _at = text.find(sent, _pos)
            if _at >= 0:
                _pos = _at + len(sent)
            # 标记在句内的偏移——行号锚定标记本身（句首可能跨空行/标题）
            _moff = sent.find(str(marker)) if _at >= 0 else -1
            _anchor_at = _at + _moff if (_at >= 0 and _moff >= 0) else _pos
            _line = text.count("\n", 0, _anchor_at) + 1
            out.append(
                {
                    "marker": marker,
                    "kind": kind,
                    "sentence": sent[:400],
                    "line": _line,
                    "index": idxs,
                }
            )
    return out


def _norm_word(w: str) -> str:
    """轻词形归一:去复数/时态尾缀(≥5 字符才剥,防过削)。"""
    for suf in ("ing", "ies", "ed", "es", "s"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _content_words(s: str) -> set:
    return {
        _norm_word(w)
        for w in re.findall(r"[a-z0-9\u4e00-\u9fff]{2,}", (s or "").lower())
        if w not in _STOP
    }


def anchor_rate(sentence: str, ref: dict) -> float:
    """引文句与被引条目标题的内容词重叠率(分母=标题词,0~1)。
    匹配容忍:完全相等或 ≥5 字符前缀互吞(thermometry~thermometer、cell~cells)。"""
    csl = (ref.get("checks", {}).get("doi_metadata", {}) or {}).get("csl", {}) or {}
    tw = _content_words(ref.get("title") or csl.get("title") or "")
    if not tw:
        return 0.0
    sw = _content_words(sentence)
    hit = 0
    for t in tw:
        if (
            t in sw
            or any(t.startswith(s) or s.startswith(t) for s in sw if min(len(s), len(t)) >= 5)
            or any(s == t for s in sw)
        ):
            hit += 1
    # v3.8.0:作者姓氏出现在引文句=强绑定证据(注册库权威名),计 1 词命中
    surnames = {a.split()[0].lower() for a in (csl.get("authors") or []) if a.split()}
    if surnames & sw:
        hit += 1
    return min(hit, len(tw)) / len(tw)


def bind_citation(cit: dict, results: list) -> dict:
    """标记→条目绑定。numeric=results[index-1];author-year=姓氏+年匹配;doi=直配。"""
    idxs = cit["index"]
    if isinstance(idxs, list):
        bound, missing = [], []
        for n in idxs:
            r = next((x for x in results if x.get("index") == n), None)
            (bound if r else missing).append(r if r else n)
        return {"marker": cit["marker"], "kind": "numeric", "bound": bound, "unbound": missing}
    if idxs[0] == "doi":
        r = next((x for x in results if (x.get("doi") or "").lower() == idxs[1].lower()), None)
        return {
            "marker": cit["marker"],
            "kind": "doi",
            "bound": [r] if r else [],
            "unbound": [] if r else [idxs[1]],
        }
    _, surname, year = idxs
    cands = [
        x
        for x in results
        if str(x.get("year") or "") == year
        and surname.lower()
        in _content_words(
            json.dumps(
                (x.get("checks", {}).get("doi_metadata", {}).get("csl", {}) or {}).get(
                    "authors", []
                ),
                ensure_ascii=False,
            ).lower()
        )
        or surname.lower() in (x.get("title") or "").lower()
    ]
    return {
        "marker": cit["marker"],
        "kind": "author-year",
        "bound": cands[:1],
        "unbound": [] if cands else [f"{surname} {year}"],
    }


_INTENTS_ZH = {"methodology": "方法学", "background": "背景", "result": "结果"}


_CONTRAST_RE = re.compile(
    r"(however|in contrast|(?<!not )\bunlike\b|contrary|contradict\w*|"
    r"\brefut(e[ds]?|ing)\b|\bdisput(e[ds]?|ing)\b|"
    r"\bchallenge[sd]?\b|\bquestion(s|ed|ing)?\b|fail(s|ed|ing)? to|"
    r"unable to|inconsisten\w*|"
    r"(?<!不)但|然而|与此相反|相反|并未|未能|不一致|质疑|挑战(?!性)|反驳|矛盾|争议)",
    re.I,
)


# ═══ v7.2.0 F82 引文语句分类（scite Smart Citations 对标——逐条立场分类）═══
_STMT_SUPPORT_RE = re.compile(
    r"(?:confirm\w*|support\w*|consistent with|in line with|similar to|"
    r"agree\w*|replicat\w*|corroborat\w*|validat\w*|aligns? with|"
    r"支持|证实|验证|一致|相符|印证|吻合)",
    re.I,
)


def classify_citation_statement(text: str) -> dict:
    """v7.1 F82（scite 对标）：单条引文语境句的立场分类——supporting /
    contrasting / mentioning。规则启发式（中英双语信号词），零网络零模型；
    **advisory 注记绝不改判定**（ADR-0005 同向：语境是增强信号）。
    返回 {"class": ..., "signals": [命中信号词]}。"""
    s = str(text or "").strip()
    if not s:
        return {"class": "mentioning", "signals": []}
    contrast = sorted({m.group(0).strip().lower() for m in _CONTRAST_RE.finditer(s)})
    support = sorted({m.group(0).strip().lower() for m in _STMT_SUPPORT_RE.finditer(s)})
    if contrast and not support:
        return {"class": "contrasting", "signals": contrast[:4]}
    if contrast and support:
        # 既有支持又有对比信号 → mixed（保守归 contrasting 供人工复核）
        return {"class": "contrasting", "signals": (contrast + support)[:4]}
    if support:
        return {"class": "supporting", "signals": support[:4]}
    return {"class": "mentioning", "signals": []}


def classify_contexts_batch(samples: list) -> dict:
    """对一条引用的全部语境样本聚合立场分布。
    samples=[{"contexts":[str,...], ...}]（S2 形态）。
    返回 {"supporting": n, "contrasting": n, "mentioning": n,
          "contrasting_examples": [前两条对比句摘录]}。"""
    dist = {"supporting": 0, "contrasting": 0, "mentioning": 0}
    examples = []
    for s in samples or []:
        for ctx in s.get("contexts") or []:
            c = classify_citation_statement(ctx)
            dist[c["class"]] += 1
            if c["class"] == "contrasting" and len(examples) < 2:
                examples.append(str(ctx)[:120])
    if examples:
        dist["contrasting_examples"] = examples
    return dist


def author_surname_overlap(claimed: list, csl_authors) -> dict:
    """v7.3.0 F83 作者名单实质比对（Phantom References 判据对标）：
    声称姓氏集合 vs CSL 登记家族名集合的 Jaccard + 双侧规模。
    registered 直接收 CSL author（dict 列表）——提取逻辑镜像
    _author_consistent（跨文字系统不可比 → jaccard=None 保守跳过）。
    返回 {"jaccard": float|None, "claimed_n": int, "registered_n": int}。"""
    cs = {_norm_name(x) for x in (claimed or []) if _norm_name(x)}
    # v7.3.0 口径（镜像 _author_consistent 规则②）：单字母 initial token
    # 不计名单规模（APA "Torvalds, L." 是一个作者——逗号劈裂不虚增名单）
    substantial = {x for x in cs if len(x) >= 2}
    rs = set()
    for a in csl_authors or []:
        if not isinstance(a, dict):
            continue
        fam = _norm_name(a.get("family"))
        if fam:
            rs.add(fam)
    if not cs or not rs:
        return {"jaccard": None, "claimed_n": len(substantial), "registered_n": len(rs)}
    sf_c = _script_family(sorted(cs)[0])
    if sf_c != "none" and all(_script_family(r) != sf_c for r in rs):
        return {"jaccard": None, "claimed_n": len(cs), "registered_n": len(rs)}
    inter = len(cs & rs)
    union = len(cs | rs)
    return {
        "jaccard": round(inter / union, 3) if union else 0.0,
        "claimed_n": len(substantial),
        "registered_n": len(rs),
    }


# ═══ v7.8.0 F88 期刊权威度（ISSN 校验 + 掠夺性特征启发式 advisory）═══
def issn_normalize(issn: str) -> str:
    """ISSN 归一：大写去连字符空格，返回 8 位形态或空串。"""
    s = re.sub(r"[^0-9Xx]", "", str(issn or "")).upper()
    return s if len(s) == 8 else ""


def issn_valid(issn: str) -> bool:
    """ISSN check-digit 校验（ISO 3297）：8 位，前 7 位加权 8..2 求和，
    校验位 = (11 - sum % 11) % 11（10 记 X）。空/形态错返回 False。"""
    s = issn_normalize(issn)
    if not s:
        return False
    total = sum(int(c) * w for c, w in zip(s[:7], (8, 7, 6, 5, 4, 3, 2)))
    expect = (11 - total % 11) % 11
    chk = s[7]
    return chk == ("X" if expect == 10 else str(expect))


_PREDATORY_SIGNALS = (
    "international journal of advanced",
    "international journal of innovative",
    "international journal of emerging engineering",
    "world journal of science",
    "global journal of interdisciplinary",
    "international journal of multidisciplinary",
)


def predatory_signals(source: str) -> list:
    """掠夺性期刊特征启发式（advisory——绝不改判定，与清单画像同宪法）：
    ①泛化刊名模板（'international journal of advanced/innovative…'）
    ②刊名超长（>9 词）且含 'journal of'。
    命中返回信号列表；零命中返回 []（绝大多数合法期刊零命中）。
    诚实边界：启发式必有误报——知名期刊也可能用泛化词，仅作复核提示。"""
    s = str(source or "").strip().lower()
    if not s or len(s) < 10:
        return []
    hits = [tpl for tpl in _PREDATORY_SIGNALS if tpl in s]
    words = s.split()
    if len(words) > 9 and "journal" in words:
        hits.append("刊名超长（>9 词）含 journal——泛化模板特征")
    return hits

# ---------------- v10.0.0 F110 可验证审计包（--bundle / --verify-bundle） ----------------

_BUNDLE_FORMAT = "cite-holmes-audit-bundle/1"
_BUNDLE_MAX_MANIFEST = 4 * 1024 * 1024
_BUNDLE_MAX_ENTRY = 256 * 1024 * 1024
_BUNDLE_MAX_FILES = 200
_BUNDLE_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {
    f"LPT{i}" for i in range(1, 10)}


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _bundle_valid_name(name) -> bool:
    """审计包条目名安全规则（生成/验证共用）：纯 basename、无路径/控制/保留字符、
    无前导点/尾点、非 manifest.json、非 Windows 保留名。"""
    if not isinstance(name, str) or not name or name != name.strip():
        return False
    if len(name) > 200:
        return False
    if any(c in name for c in '/\\:*?"<>|') or any(ord(c) < 32 for c in name):
        return False
    if name.startswith(".") or name.endswith(".") or name == "manifest.json":
        return False
    stem = name.split(".")[0].upper()
    if stem in _BUNDLE_RESERVED:
        return False
    return True


def _bundle_canonical_manifest(manifest: dict) -> bytes:
    # ensure_ascii=True：ASCII 安全编码，避免孤立代理项/编码异常影响签名
    return json.dumps({k: v for k, v in manifest.items() if k != "signature"},
                      sort_keys=True, ensure_ascii=True,
                      separators=(",", ":")).encode("utf-8")


def _bundle_sign(manifest: dict, key: bytes) -> str:
    import hmac
    return hmac.new(key, _bundle_canonical_manifest(manifest), hashlib.sha256).hexdigest()


def _bundle_read_key(path: str):
    """读取 HMAC 密钥：只剥尾部 CR/LF（保留首尾空格等原始字节）。返回 (ok, bytes|msg)。"""
    try:
        with open(os.path.expanduser(str(path)), "rb") as f:
            key = f.read(65536).rstrip(b"\r\n")
    except OSError as e:
        return False, f"签名密钥读取失败：{e}"
    if not key:
        return False, "签名密钥为空"
    return True, key


def _bundle_input_meta(args) -> list:
    """实际参与本次运行的输入来源清单（与主流程装载优先级一致；读取失败抛
    OSError/ValueError——不得静默降级为无输入）。"""
    inputs = []

    def _add_file(kind, path, label=""):
        p = os.path.expanduser(str(path))
        st = os.stat(p)
        inputs.append({"kind": kind, "name": label or os.path.basename(p),
                       "sha256": _sha256_file(p), "size": st.st_size})

    claims = str(getattr(args, "claims", "") or "")
    refs = str(getattr(args, "refs", "") or "")
    rd = str(getattr(args, "refs_dir", "") or "")
    doc = str(getattr(args, "check_document", "") or "")
    if claims:
        b = claims.encode("utf-8")
        inputs.append({"kind": "claims", "sha256": hashlib.sha256(b).hexdigest(),
                       "size": len(b)})
    elif refs:
        _add_file("refs", refs)
    elif rd:
        d = os.path.expanduser(rd)
        if os.path.isfile(d):
            _add_file("refs_dir_file", d)
        elif os.path.isdir(d):
            for fp in _ROOT.scan_ref_dir(d):
                _add_file("refs_dir_file", fp, os.path.relpath(fp, d))
        else:
            raise OSError(f"--refs-dir 路径不存在：{rd}")
    elif doc and not (getattr(args, "demo", False) or getattr(args, "discover", "")):
        _add_file("document", doc)
    elif getattr(args, "demo", False):
        inputs.append({"kind": "demo", "sha256": "", "size": 0})
    elif getattr(args, "discover", ""):
        t = str(args.discover)
        inputs.append({"kind": "discover",
                       "sha256": hashlib.sha256(t.encode("utf-8")).hexdigest(),
                       "size": len(t.encode("utf-8"))})
    else:
        inputs.append({"kind": "none", "sha256": "", "size": 0})
    # 与 refs/claims 同给的文档同样被上下文核验消费
    if doc and not (inputs and inputs[0].get("kind") == "document"):
        _add_file("document", doc)
    return inputs


def _write_audit_bundle(args, files, bundle_path: str = "") -> tuple:
    """v10.0.0 F110 可验证审计包：zip 内含本次产物 + manifest.json（逐文件
    sha256/字节数 + 引擎版本/档位/离线/输入指纹清单），可选 HMAC-SHA256 签名。
    产物流式读一次同时写 zip 与哈希（无 TOCTOU/低内存）；条目时间固定 1980-01-01
    （包字节不承诺跨 zlib/平台完全一致，文件清单哈希确定）。原子写（tmp→replace）。
    返回 (ok, path_or_err)。"""
    import zipfile
    if not isinstance(files, (list, tuple)):
        files = []
    stem = args.out.rsplit(".", 1)[0] if "." in os.path.basename(args.out) else args.out
    out_path = os.path.expanduser(str(
        bundle_path or getattr(args, "bundle_out", "") or (stem + ".bundle.zip")))
    entries = {}
    for p in files:
        if not p or not isinstance(p, str) or not os.path.isfile(p):
            continue
        name = os.path.basename(p)
        if not _bundle_valid_name(name):
            return False, f"产物文件名不符合安全规则：{name!r}"
        if name in entries and os.path.abspath(entries[name]) != os.path.abspath(p):
            return False, f"产物重名：{name}"
        entries[name] = p
    if not entries:
        return False, "无可打包产物"
    if len(entries) > _BUNDLE_MAX_FILES:
        return False, f"产物数量超过上限 {_BUNDLE_MAX_FILES}"
    out_abs = os.path.abspath(out_path)
    for name, p in entries.items():
        if os.path.abspath(p) == out_abs:
            return False, f"审计包输出路径与产物相同：{name}"
    try:
        inputs = _bundle_input_meta(args)
    except (OSError, ValueError) as e:
        return False, f"输入指纹计算失败：{e}"
    key_path = str(getattr(args, "bundle_key", "") or "").strip()
    manifest = {
        "format": _BUNDLE_FORMAT,
        "version": _ROOT.VERSION,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "profile": getattr(args, "profile", "general"),
        "offline": bool(getattr(args, "offline", False)),
        "inputs": inputs,
        "files": [],
    }
    tmp_path = out_path + f".tmp.{os.getpid()}"
    try:
        parent = os.path.dirname(os.path.abspath(out_path))
        if parent and not os.path.isdir(parent):
            os.makedirs(parent, exist_ok=True)
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            def _zinfo(name, mode=0o600 << 16):
                zi = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.create_system = 3
                zi.external_attr = mode
                return zi
            for name, p in sorted(entries.items()):
                h = hashlib.sha256()
                size = 0
                with open(p, "rb") as src, zf.open(_zinfo(name), "w") as dst:
                    while True:
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        h.update(chunk)
                        size += len(chunk)
                        dst.write(chunk)
                manifest["files"].append({"path": name,
                                          "sha256": h.hexdigest(),
                                          "size": size})
            manifest["files"].sort(key=lambda x: x["path"])
            if key_path:
                okk, key = _ROOT._bundle_read_key(key_path)
                if not okk:
                    return False, key
                manifest["signature"] = {"alg": "HMAC-SHA256",
                                         "value": _bundle_sign(manifest, key)}
            data = json.dumps(manifest, ensure_ascii=True, indent=2).encode("utf-8")
            zf.writestr(_zinfo("manifest.json", 0o600 << 16), data)
        os.replace(tmp_path, out_path)
    except Exception as e:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        return False, f"{type(e).__name__}: {e}"
    return True, out_path


def _verify_bundle_file(bundle_path: str, key_path: str = "") -> tuple:
    """v10.0.0 F110 离线验包：manifest 字段完整性 + 逐文件 sha256+大小/缺失/多余/
    重复/目录/符号链接/哈希上限 + 签名。所有异常映射为 (False, msg)（rc=2）。
    返回 (ok, msg)；不改任何文件、不解压落盘。"""
    import hmac
    import zipfile
    p = os.path.expanduser(str(bundle_path or "").strip())
    if not p:
        return False, "bundle 路径为空"
    if not os.path.isfile(p) or not zipfile.is_zipfile(p):
        return False, f"不是有效的审计包 zip：{p}"
    try:
        with zipfile.ZipFile(p) as zf:
            raw_names = zf.namelist()
            if len(raw_names) != len(set(raw_names)):
                return False, "zip 含重复条目（拒绝歧义包）"
            if any(n.endswith("/") for n in raw_names):
                return False, "zip 含目录条目（拒绝）"
            if len(raw_names) > _BUNDLE_MAX_FILES + 1:
                return False, f"zip 条目数超过上限 {_BUNDLE_MAX_FILES + 1}"
            if "manifest.json" not in raw_names:
                return False, "缺少 manifest.json"
            minfo = zf.getinfo("manifest.json")
            if minfo.file_size > _BUNDLE_MAX_MANIFEST:
                return False, f"manifest.json 超过上限 {_BUNDLE_MAX_MANIFEST} 字节"
            with zf.open("manifest.json") as mf:
                raw = mf.read(_BUNDLE_MAX_MANIFEST + 1)
            if len(raw) > _BUNDLE_MAX_MANIFEST:
                return False, "manifest.json 超过上限"
            try:
                manifest = json.loads(raw.decode("utf-8"))
            except Exception as e:
                return False, f"manifest.json 解析失败：{type(e).__name__}"
            if not isinstance(manifest, dict) or manifest.get("format") != _BUNDLE_FORMAT:
                return False, "manifest 格式标识不符"
            # 来源说明字段完整性（provenance）校验
            if not isinstance(manifest.get("version"), str) or not manifest["version"]:
                return False, "manifest 缺少/非法 version"
            if not isinstance(manifest.get("profile"), str):
                return False, "manifest 缺少/非法 profile"
            if type(manifest.get("offline")) is not bool:
                return False, "manifest 缺少/非法 offline"
            if not isinstance(manifest.get("created_utc"), str):
                return False, "manifest 缺少/非法 created_utc"
            inputs = manifest.get("inputs")
            if not isinstance(inputs, list) or not inputs:
                return False, "manifest 缺少/非法 inputs"
            for it in inputs:
                if (not isinstance(it, dict) or not isinstance(it.get("kind"), str)
                        or not isinstance(it.get("sha256"), str)
                        or type(it.get("size")) is not int or it["size"] < 0):
                    return False, "manifest.inputs 条目形态非法"
            files = manifest.get("files")
            if not isinstance(files, list) or not files:
                return False, "manifest.files 为空或形态非法"
            listed = {}
            for it in files:
                if not isinstance(it, dict):
                    return False, "manifest.files 条目形态非法"
                nm = it.get("path")
                if not _bundle_valid_name(nm):
                    return False, f"manifest 路径非法：{nm!r}"
                if nm in listed:
                    return False, f"manifest 路径重复：{nm!r}"
                sh = it.get("sha256")
                if not isinstance(sh, str) or not re.fullmatch(r"[0-9a-f]{64}", sh):
                    return False, f"manifest sha256 形态非法：{nm}"
                if type(it.get("size")) is not int or it["size"] < 0:
                    return False, f"manifest size 形态非法：{nm}"
                listed[nm] = it
            extras = sorted(set(raw_names) - set(listed) - {"manifest.json"})
            if extras:
                return False, "包含未登记文件：" + ", ".join(extras[:5])
            for nm, it in sorted(listed.items()):
                if nm not in raw_names:
                    return False, f"缺少文件：{nm}"
                info = zf.getinfo(nm)
                mode = (info.external_attr >> 16) & 0o170000
                if mode not in (0, 0o100000):
                    return False, f"条目非常规文件（拒绝）：{nm}"
                if info.file_size != it["size"]:
                    return False, f"文件大小不符：{nm}"
                if it["size"] > _BUNDLE_MAX_ENTRY:
                    return False, f"文件超过大小上限 {_BUNDLE_MAX_ENTRY}：{nm}"
                with zf.open(nm) as f:
                    data = f.read(it["size"] + 1)
                if len(data) != it["size"]:
                    return False, f"文件大小不符：{nm}"
                if hashlib.sha256(data).hexdigest() != it["sha256"]:
                    return False, f"哈希不符（内容被篡改）：{nm}"
    except Exception as e:  # 任何畸形/加密/不支持压缩等异常 → FAIL rc=2
        return False, f"审计包读取失败：{type(e).__name__}"
    has_sig = "signature" in manifest
    sig = manifest.get("signature") if has_sig else None
    kp = str(key_path or "").strip()
    if has_sig:
        if not isinstance(sig, dict) or sig.get("alg") != "HMAC-SHA256":
            return False, "签名形态非法"
        val = sig.get("value")
        if not isinstance(val, str) or not re.fullmatch(r"[0-9a-f]{64}", val):
            return False, "签名值形态非法"
        if not kp:
            return False, "审计包已签名——验证须提供 --bundle-key"
        okk, key = _ROOT._bundle_read_key(kp)
        if not okk:
            return False, key
        try:
            expect = _bundle_sign(manifest, key)
        except Exception as e:
            return False, f"签名计算失败：{type(e).__name__}"
        if not hmac.compare_digest(val, expect):
            return False, "HMAC 签名校验失败（密钥不符或 manifest 被改）"
    elif kp:
        return False, "提供了 --bundle-key 但审计包未签名"
    return True, (f"manifest/files/sha256 OK（{len(listed)} 文件，版本 {manifest['version']}，"
                  f"输入 {len(inputs)} 项）"
                  + ("；签名校验 OK" if has_sig else "；未签名（无认证）"))


def _verify_bundle_cmd(args) -> int:
    vb = getattr(args, "verify_bundle", None)
    if vb is None or not str(vb).strip():
        print("[bundle] FAIL: --verify-bundle 路径为空", file=sys.stderr)
        return 2
    ok, msg = _ROOT._verify_bundle_file(vb, getattr(args, "bundle_key", "") or "")
    if ok:
        print(f"[bundle] PASS: {msg}")
        return 0
    print(f"[bundle] FAIL: {msg}", file=sys.stderr)
    return 2


def _bundle_preflight(args):
    """--bundle 运行前预检：密钥可读且非空；--bundle-out 目录路径不撞产物？
    返回 0 表示继续，非 0 为错误退出码。"""
    if getattr(args, "bundle", False):
        kp = str(getattr(args, "bundle_key", "") or "").strip()
        if kp:
            okk, key = _ROOT._bundle_read_key(kp)
            if not okk:
                print(f"❌ 审计包签名密钥不可用：{key}", file=sys.stderr)
                return 2
    return None


def _bundle_warn_ignored(args, mode: str) -> None:
    if (getattr(args, "bundle", False) or getattr(args, "bundle_out", "")
            or getattr(args, "bundle_key", "")):
        print(f"[bundle] {mode} 模式不生成审计包（--bundle 相关旗标已忽略）",
              file=sys.stderr)

# ---------------- v10.1.0 F111 统一引用目录扫描（refs-dir / corpus / bundle 共用） ----------------

def scan_ref_dir(d: str) -> list:
    """引用目录统一扫描：大小写不敏感扩展名 .json/.bib/.ris/.md；README* 大小写
    不敏感排除；隐藏文件（点开头）排除；按文件名排序返回完整路径列表。"""
    if not os.path.isdir(d):
        return []
    out = []
    for fn in sorted(os.listdir(d)):
        if fn.startswith("."):
            continue
        low = fn.lower()
        if low.startswith("readme") or not low.endswith((".json", ".bib", ".ris", ".md")):
            continue
        fp = os.path.join(d, fn)
        if os.path.isfile(fp):
            out.append(fp)
    return out


# ---------------- v10.1.0 F111 RIS 导入（与既有 RIS 导出闭环） ----------------

_RIS_GMAP = {"JOUR": "J", "EJOUR": "J", "MGZN": "J", "BOOK": "M", "CHAP": "C",
             "CONF": "C", "CPAPER": "C", "THES": "D", "RPRT": "R", "ELEC": "EB",
             "WEB": "EB", "STAND": "S", "PAT": "P", "DATA": "DB", "NEWS": "N"}


def parse_ris(text: str) -> list:
    """v10.1.0 F111 RIS 解析（Zotero/EndNote/期刊系统通用交换格式）。

    支持多记录（TY ... ER）、续行（仅文本型标签接受无标签续行）、多值
    AU/A1 与多 SN（逐值分类 isbn/issn）、单值标签重复出现后者覆盖、CRLF/BOM、
    标签空白容错（1-4 空白）；映射到引用 schema：
      TY→gbt_type（JOUR→J/BOOK→M/CHAP·CONF→C/THES→D/RPRT→R/ELEC→EB/
                   STAND→S/PAT→P/DATA→DB）；TI/T1→title；
      AU/A1→authors（", " 连接）；PY/Y1/DA→year（首个四位年）；
      DO→doi；SN→isbn/issn；JO/JF/T2/JA→source；VL/IS→volume/issue；
      SP/EP→pages；PB→publisher；CY→place；UR/L1/L2→url。
    忽略 AB/KW/N1/LA 等展示字段；无标题记录跳过；坏输入不抛异常。"""
    if not isinstance(text, str) or not text:
        return []
    if text.startswith("\ufeff"):
        text = text[1:]
    tag_re = re.compile(r"^\s*([A-Z][A-Z0-9])\s{1,4}-\s?(.*)$")
    multi = {"AU", "A1", "SN", "KW", "N1"}
    cont_tags = {"TI", "T1", "AB", "N1"}  # 仅文本型长字段接受续行
    out = []
    cur, last = {}, None

    def _add(tag, val):
        val = str(val or "").strip()
        if not val:
            return
        if tag not in cur:
            cur[tag] = [val]
        elif tag in multi:
            cur[tag].append(val)
        else:
            cur[tag] = [val]  # 单值标签重复出现：后者覆盖（不拼接损坏）

    def _first(k):
        v = cur.get(k)
        return (v[-1] if isinstance(v, list) and v else "") or ""

    def _flush():
        if not cur:
            return
        title = _first("TI") or _first("T1")
        if not title:
            return
        ref = {"title": title}
        ty = _first("TY").upper()
        g = _RIS_GMAP.get(ty, "")
        if g:
            ref["gbt_type"] = g
        authors = list(cur.get("AU") or []) + list(cur.get("A1") or [])
        if authors:
            ref["authors"] = ", ".join(a.strip() for a in authors if a.strip())
        for k in ("PY", "Y1", "DA"):
            ym = re.search(r"(19|20)\d{2}", _first(k))
            if ym:
                ref["year"] = int(ym.group(0))
                break
        doi = _first("DO").strip()
        doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi, flags=re.I)
        doi = doi.strip("<>").strip().rstrip(".,;")
        if doi:
            ref["doi"] = doi
        for sn in (cur.get("SN") or []):
            sn = str(sn or "").strip()
            if not sn:
                continue
            dg = re.sub(r"[^0-9Xx]", "", sn).upper()
            if len(dg) in (10, 13) and "isbn" not in ref:
                ref["isbn"] = sn
            elif len(dg) == 8 and "issn" not in ref:
                ref["issn"] = sn
        for k in ("JO", "JF", "T2", "JA"):
            v = _first(k).strip()
            if v and not v.isdigit():
                ref["source"] = v
                break
        vol = re.sub(r"(?i)^(?:vol(?:ume)?\.?\s*)", "", _first("VL").strip()).strip()
        if vol:
            ref["volume"] = vol
        iss = re.sub(r"(?i)^(?:no(?:mber)?\.?\s*|issue\s*)", "", _first("IS").strip()).strip()
        if iss:
            ref["issue"] = iss
        sp, ep = _first("SP").strip(), _first("EP").strip()
        if sp and ep:
            ref["pages"] = f"{sp}-{ep}"
        elif sp or ep:
            ref["pages"] = sp or ep
        for k, dst in (("PB", "publisher"), ("CY", "place")):
            v = _first(k).strip()
            if v:
                ref[dst] = v
        for k in ("UR", "L1", "L2"):
            v = _first(k).strip()
            if v and re.match(r"^https?://", v, re.I):
                ref["url"] = v
                break
        out.append({k: v for k, v in ref.items() if v not in ("", None)})

    for raw in text.splitlines():
        line = raw.rstrip("\r")
        if not line.strip():
            continue
        m = tag_re.match(line)
        if m:
            tag, val = m.group(1), m.group(2)
            if tag == "TY":
                _flush()
                cur, last = {}, "TY"
                _add("TY", val)
            elif tag == "ER":
                _flush()
                cur, last = {}, None
            else:
                last = tag
                _add(tag, val)
        elif last and last != "TY" and cur.get(last) and last in cont_tags:
            # 续行：仅文本型标签接受（不污染 SN/DO/PY/VL/IS/SP/EP 等标识字段）
            cur[last][-1] = (cur[last][-1] + " " + line.strip()).strip()
    _flush()
    return out

# ---------------- v10.7.0 F117 LaTeX 引用审计命令（--check-tex） ----------------

def _check_tex_cmd(args) -> int:
    raw = str(getattr(args, "check_tex", "") or "").strip()
    if not raw:
        print("❌ LaTeX 审计失败：--check-tex 路径为空", file=sys.stderr)
        return 2
    tex_p = os.path.expanduser(raw)
    if not os.path.isfile(tex_p):
        print(f"❌ LaTeX 审计失败：tex 文件不存在：{raw}", file=sys.stderr)
        return 2
    bib_raw = str(getattr(args, "tex_bib", "") or "").strip()
    bibs = [x.strip() for x in bib_raw.split(",") if x.strip()] if bib_raw else []
    out = (os.path.expanduser(args.out) if args.out
           else os.path.splitext(tex_p)[0] + "_TEX.md")
    jp = os.path.expanduser(args.json_out) if getattr(args, "json_out", "") else ""
    if out == "-" or jp == "-":
        print("❌ --out/--json-out 不支持 '-'（报告须落盘；控制台摘要已自动输出）",
              file=sys.stderr)
        return 2
    try:
        declared_bibs, _missing = _f117_declared_bib_files(tex_p)
    except (OSError, ValueError) as e:
        print(f"❌ LaTeX 审计失败：{e}", file=sys.stderr)
        return 2
    prot = [("tex", tex_p)]
    for b in bibs:
        prot.append(("bib", os.path.expanduser(b)))
    for b in declared_bibs:
        prot.append(("bib", b))
    same = getattr(_ROOT, "_f114_same_path", None)
    if same is None:
        def same(a, b):
            ra, rb = os.path.realpath(a), os.path.realpath(b)
            if ra == rb:
                return True
            try:
                return os.path.exists(ra) and os.path.exists(rb) and os.path.samefile(ra, rb)
            except OSError:
                return False
    for arg_label, target in (("--out", out), ("--json-out", jp)):
        if not target:
            continue
        if os.path.isdir(target):
            print(f"❌ 输出路径是目录：{target}（{arg_label}）", file=sys.stderr)
            return 2
        parent = os.path.dirname(os.path.abspath(target))
        if not os.path.isdir(parent):
            print(f"❌ 输出目录不存在：{parent}（{arg_label}）", file=sys.stderr)
            return 2
        for label, p in prot:
            if same(target, p):
                print(f"❌ 输出路径不得覆盖 {label} 文件（{arg_label}）", file=sys.stderr)
                return 2
    if jp and same(jp, out):
        print("❌ JSON 路径不得与报告路径相同（--json-out 与 --out 相同）",
              file=sys.stderr)
        return 2
    try:
        aud = _ROOT.latex_citation_audit(tex_p, bib_paths=bibs)
    except (OSError, ValueError) as e:
        print(f"❌ LaTeX 审计失败：{e}", file=sys.stderr)
        return 2
    md = _ROOT.render_latex_audit_md(aud)
    tmp_out = out + ".tmp.%d" % os.getpid()
    tmp_j = (jp + ".tmp.%d" % os.getpid()) if jp else ""
    try:
        with open(tmp_out, "w", encoding="utf-8") as f:
            f.write(md)
        if jp:
            with open(tmp_j, "w", encoding="utf-8") as f:
                json.dump({"version": _ROOT.VERSION, "latex_audit": aud}, f,
                          ensure_ascii=False, indent=2)
        os.replace(tmp_out, out)
        if jp:
            os.replace(tmp_j, jp)
    except OSError as e:
        for t in (tmp_out, tmp_j):
            try:
                if t and os.path.exists(t):
                    os.unlink(t)
            except OSError:
                pass
        print(f"❌ 报告写入失败：{e}", file=sys.stderr)
        return 2
    _extra = ""
    if aud.get("missing_bib_files"):
        _extra += f"；缺 bib 文件 {len(aud['missing_bib_files'])}"
    if aud.get("duplicate_keys"):
        _extra += f"；重复键 {len(aud['duplicate_keys'])}"
    print(f"[tex] 引用 {aud['n_citations']} 处 / {aud['n_cited_unique']} 键；定义 "
          f"{aud['n_defined_unique']} 键；缺失 {aud['n_missing']}；未引用 "
          f"{aud['n_uncited']}{_extra} → {out}")
    if getattr(args, "strict", False) and (
            aud["n_missing"] or aud.get("missing_bib_files")
            or aud.get("duplicate_keys")):
        return 1
    return 0
