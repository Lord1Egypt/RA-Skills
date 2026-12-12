#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""宝库静态索引直查——不经过 Worker，按需拉分片。

为什么要有这个：
  线上 API（api.baoku.us.ci）走 Cloudflare Worker，D1 读取有日额度。技能如果只能走 API，
  额度打满就整个不可用。静态索引是一堆 JSON 分片，直接放 CDN 就能查，且**按需拉**——
  一次查询只要 2-3 个桶（约 250KB），不是全量 72MB。

必须复刻的三件事（任何一件不一致都会查不到）：
  1. 分词规则：与 scripts/seed.py 的 build_tokens / src/tokenize.ts 的 queryTokensEx 同源
  2. 桶号算法：ord(token[0]) % inv_buckets，文件名左补零到 inv_width 位
  3. 打分公式：idf × 覆盖率奖励 × 学科加权 × 年份系数

用法：
  from baoku_static import Shards, search
  sh = Shards()
  out = search(sh, "人教版七年级英语上册", page=1, page_size=10)
"""
import gzip
import json
import os
import re
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

# ───────────────────────── 与索引侧对齐的常量 ─────────────────────────
BUCKETS_DEFAULT = 512
CAP = 12
SUBJECT_WEIGHT = 2.0
NO_SUBJECT_PENALTY = 0.6
YEAR_BASE = 2026
BG_RATIO = 0.35
MAX_WORD = 8
STATIC_MAX_PAGE_SIZE = 22

SUBJECT_RX = re.compile(r"^(语文|数学|英语|物理|化学|生物|政治|历史|地理|科学|道法)$")
CJK = re.compile(r"[\u4e00-\u9fff]")
CJK_ONLY = re.compile(r"^[\u4e00-\u9fff]+$")
SIZE_RX = re.compile(r"^\d+(?:\.\d+)?(?:kb|mb|gb|tb|pb|k|m|g|t)$")
SEG_RX = re.compile(r"[a-z]+|\d+")
CN_NUM = {"1": "一", "2": "二", "3": "三", "4": "四", "5": "五", "6": "六", "7": "七", "8": "八", "9": "九"}
CN_DIGITS = "一二三四五六七八九"
RANGE_RX = re.compile(r"([1-9])\s*[-~～—－]\s*([1-9])\s*年级")

# 「版」必须留着：单字中文本来就会被 junk() 丢掉，留着是为了阻止 bigram 生成
# 「版三」「版八」这类跨词垃圾（「人教版三年级」→ 教版三）。
STOP = {"的", "了", "和", "版", "www", "http", "https", "com", "the", "and", "for", "with"}

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0"


# ───────────────────────── 分词（复刻 seed.py / tokenize.ts） ─────────────────────────
def normalize(s):
    s = (s or "").lower()
    s = re.sub(r"[_\-—－~～]+", "", s)
    s = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", s)
    return s


def ascii_parts(word):
    """photoshop2025 → [photoshop2025, photoshop, 2025]，与索引侧 ascii_parts 同规则。"""
    out = [word]
    segs = SEG_RX.findall(word)
    if len(segs) > 1:
        for s in segs:
            if s not in out:
                out.append(s)
    return out


def load_dict(path=None):
    """内置词典（2000 词，19KB）。索引是用它分词的，查询侧必须用同一份，否则查不到。"""
    cands = []
    if path:
        cands.append(path)
    here = os.path.dirname(os.path.abspath(__file__))
    cands += [os.path.join(here, "dict.txt"), os.path.join(here, "..", "data", "dict.txt")]
    for p in cands:
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return {w.strip() for w in f if w.strip()}
    return set()


def dict_words(text, D):
    """词典优先的最长匹配，未覆盖片段回退 2-gram。与 tokenize.ts 的 dictTokens() 逐条对齐。"""
    s = normalize(text)
    out = []
    i, n = 0, len(s)
    while i < n:
        if not CJK.match(s[i]):
            j = i
            while j < n and not CJK.match(s[j]):
                j += 1
            word = s[i:j]
            # 单个阿拉伯数字 + 「年级」→ 中文年级词（「5年级」→「五年级」）
            if len(word) == 1 and word in CN_NUM and s[j:j + 2] == "年级":
                out.append((CN_NUM[word] + "年级", "d"))
                i = j + 2
                continue
            for w in ascii_parts(word):
                out.append((w, "d"))
            i = j
            continue
        hit = ""
        for L in range(min(MAX_WORD, n - i), 1, -1):
            if s[i:i + L] in D:
                hit = s[i:i + L]
                break
        if hit:
            out.append((hit, "d"))
            i += len(hit)
            continue
        if s[i] in STOP:
            i += 1
            continue
        if i + 1 < n and CJK.match(s[i + 1]) and s[i + 1] not in STOP:
            out.append((s[i:i + 2], "b"))
            i += 1
        else:
            out.append((s[i], "b"))
            i += 1
    return out


def _junk(t):
    return len(t) == 1 and bool(CJK.match(t))


def query_tokens_ex(q, D):
    """查询分词，返回 [(token, w)]。w 是词序位（>=0 表示计覆盖率），-1 表示兜底 token。"""
    seen, out = set(), []

    def push(t, w):
        if not t or t in STOP or _junk(t) or t in seen:
            return
        seen.add(t)
        out.append((t, w))

    norm = normalize(q)
    words = dict_words(q, D)

    wi = 0
    for t, _k in words:
        push(t, wi)
        wi += 1

    # 3-gram 兜底：只有词典一个词都没认出来时才用（生僻词/新词/纯拼接串）
    if not any(k == "d" for _, k in words) and len(norm) >= 3:
        n3 = 0
        for i in range(len(norm) - 2):
            if n3 >= 4:
                break
            g = norm[i:i + 3]
            if CJK.match(g[0]) and CJK.match(g[1]) and CJK.match(g[2]):
                push(g, -1)
                n3 += 1

    # 词内 bigram：索引里新旧分词混存时靠它兜住，但不计覆盖率
    for t, _k in words:
        if CJK.search(t) and len(t) >= 2:
            for i in range(len(t) - 1):
                push(t[i:i + 2], -1)
        if len(out) >= 14:
            break

    return out[:14]


def year_factor(y):
    """年份权重：2026 基准，越新越靠前。0=没年份，不奖不罚。"""
    if not y:
        return 1.0
    d = y - YEAR_BASE
    if d >= 0:
        return 1.15
    if d == -1:
        return 1.08
    if d == -2:
        return 1.0
    if d == -3:
        return 0.92
    return 0.85


# ───────────────────────── 分片拉取与缓存 ─────────────────────────
class Shards:
    """按需拉静态分片，本地缓存 24 小时。

    base_urls 按顺序试：jsDelivr（国内快）→ GitHub raw → 线上 Worker。
    任何一个能用就够，不依赖单一源。
    """

    def __init__(self, base_urls=None, cache_dir=None, ttl=86400, timeout=20):
        self.bases = base_urls or [
            "https://cnb.cool/kaixinla/baoku-idx/-/git/raw/main",   # 国内主力，0.14s
            "https://baoku.us.ci/index",                            # 备用，Worker 静态资源
        ]
        self.ttl = ttl
        self.timeout = timeout
        self.cache_dir = cache_dir or os.path.join(
            os.path.expanduser("~"), ".cache", "baoku-index")
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
        except Exception:  # noqa: BLE001
            self.cache_dir = os.path.join(tempfile.gettempdir(), "baoku-index")
            os.makedirs(self.cache_dir, exist_ok=True)
        self._lock = threading.Lock()
        self._mem = {}
        self._meta = None

    def _cache_path(self, rel):
        return os.path.join(self.cache_dir, rel.replace("/", "_"))

    def get(self, rel, version=""):
        """rel 形如 'inv/000.json'。命中缓存直接返回，否则按 base 顺序试。"""
        key = f"{rel}?{version}"
        with self._lock:
            if key in self._mem:
                return self._mem[key]
        cp = self._cache_path(rel)
        if os.path.exists(cp) and time.time() - os.path.getmtime(cp) < self.ttl:
            try:
                with open(cp, encoding="utf-8") as f:
                    d = json.load(f)
                with self._lock:
                    self._mem[key] = d
                return d
            except Exception:  # noqa: BLE001
                pass
        # 双源并发竞速：同时打两个源，谁先返回用谁，不等慢的那个。
        # CNB 通常 0.14s，baoku 1-5s，串行等备用源会白等。
        def fetch_one(b):
            url = f"{b}/{rel}" + (f"?v={urllib.parse.quote(version)}" if version else "")
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            raw = urllib.request.urlopen(req, timeout=self.timeout).read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            return json.loads(raw.decode("utf-8"))

        last = None
        # 关键：不能用 `with ThreadPoolExecutor`，退出时 shutdown(wait=True) 会等慢源跑完，
        # 竞速就白做了。手动 shutdown(wait=False) 让快源一返回就走。
        ex = ThreadPoolExecutor(max_workers=len(self.bases))
        try:
            futs = [ex.submit(fetch_one, b) for b in self.bases]
            for f in as_completed(futs):
                try:
                    d = f.result()
                    try:
                        with open(cp, "w", encoding="utf-8") as fo:
                            json.dump(d, fo, ensure_ascii=False)
                    except Exception:  # noqa: BLE001
                        pass
                    with self._lock:
                        self._mem[key] = d
                    return d
                except Exception as e:  # noqa: BLE001
                    last = e
        finally:
            ex.shutdown(wait=False, cancel_futures=True)
        if last:
            raise RuntimeError(f"分片 {rel} 全部源失败: {last}")
        return None

    def meta(self):
        if self._meta and time.time() - self._meta[0] < 300:
            return self._meta[1]
        m = self.get("shard-meta.json")
        if m:
            self._meta = (time.time(), m)
        return m

    def inv(self, bucket, width, version):
        return self.get(f"inv/{str(bucket).zfill(width)}.json", version) or {}

    def card(self, prefix, version):
        return self.get(f"card/{prefix}.json", version) or {}

    def latest(self, version):
        return self.get("latest.json", version) or []


# ───────────────────────── 检索主流程 ─────────────────────────
def search(sh, q, page=1, page_size=10, category="", platform="", D=None, with_links=True):
    """返回 {"items": [...], "total": N, "mode": "token"|"latest", "source": "static"}"""
    D = D if D is not None else load_dict()
    meta = sh.meta()
    if not meta:
        raise RuntimeError("shard-meta.json 取不到")
    version = meta.get("version") or ""
    inv_buckets = meta.get("inv_buckets") or BUCKETS_DEFAULT
    inv_width = meta.get("inv_width") or 3
    card_prefix = meta.get("card_prefix") or 2
    cats = meta.get("cats") or []
    plats = meta.get("plats") or []
    page_size = min(int(page_size or 10), STATIC_MAX_PAGE_SIZE)
    offset = (max(1, int(page)) - 1) * page_size

    cat_want = cats.index(category) if category in cats else -1
    if category and cat_want < 0:
        return {"items": [], "total": 0, "mode": "token", "source": "static"}
    plat_want = plats.index(platform) if platform in plats else -1
    if platform and plat_want < 0:
        return {"items": [], "total": 0, "mode": "token", "source": "static"}
    plat_bit = (1 << plat_want) if plat_want >= 0 else 0

    def accept(c, pm):
        if cat_want >= 0 and c != cat_want:
            return False
        if plat_bit and not (pm & plat_bit):
            return False
        return True

    tokens = query_tokens_ex(q, D)[:CAP]

    # 空关键词走 latest
    if not tokens:
        latest = sh.latest(version)
        kept = [e for e in latest if accept(e[1], e[2])]
        page_ids = [(e[0], e[3]) for e in kept[offset:offset + page_size]]
        return {"items": _build(sh, page_ids, card_prefix, version, with_links),
                "total": len(kept), "mode": "latest", "source": "static"}

    # 并行取涉及的 inv 分片
    buckets = sorted({ord(t[0]) % inv_buckets for t, _w in tokens if t})
    rows_by_tok = {}
    shards = []
    with ThreadPoolExecutor(max_workers=min(8, max(1, len(buckets)))) as ex:
        futs = [ex.submit(sh.inv, b, inv_width, version) for b in buckets]
        for f in as_completed(futs):
            try:
                shards.append(f.result())
            except Exception:  # noqa: BLE001
                continue
    for shard in shards:
        for tok in shard:
            rows_by_tok.setdefault(tok, []).extend(shard[tok])

    N = meta.get("resources") or 0
    acc = {}
    live_words = set()
    for wi, (t, wq) in enumerate(tokens):
        rows = rows_by_tok.get(t) or []
        if not rows:
            continue
        if wq >= 0:
            live_words.add(wi)
        idf = 1.0
        if len(tokens) > 1 and N > 0:
            idf = max(0.25, __import__("math").log10((N + 1) / (len(rows) + 1)))
        is_subj = bool(SUBJECT_RX.match(t))
        for row in rows:
            rid, w, c, pm, _day, yr = (list(row) + [0] * 6)[:6]
            if not accept(c, pm):
                continue
            ws = (w if idf == 1 else w * idf) * (SUBJECT_WEIGHT if is_subj else 1.0)
            cur = acc.get(rid)
            if cur:
                cur["w"] += ws
                if wq >= 0:
                    cur["hit"].add(wi)
                if is_subj:
                    cur["sub"] = True
            else:
                acc[rid] = {"w": ws, "c": c, "pm": pm, "d": _day,
                            "hit": ({wi} if wq >= 0 else set()), "sub": is_subj, "yr": yr}

    denom = len(live_words)
    for v in acc.values():
        if denom > 1:
            v["w"] *= 1 + len(v["hit"]) / denom
        if any(SUBJECT_RX.match(t) for t, _ in tokens) and not v["sub"]:
            v["w"] *= NO_SUBJECT_PENALTY
        v["w"] *= year_factor(v["yr"])

    cand = sorted(acc.items(), key=lambda kv: (-kv[1]["w"], -kv[1]["d"], kv[0]))
    page_rows = [(rid, int(v["w"])) for rid, v in cand[offset:offset + page_size]]
    return {"items": _build(sh, page_rows, card_prefix, version, with_links),
            "total": len(cand), "mode": "token", "source": "static"}


def _build(sh, page_ids, card_prefix, version, with_links):
    """只给当前页取卡片：按 id 前 card_prefix 位分桶，一页最多 22 个分片。"""
    if not page_ids:
        return []
    prefixes = sorted({rid[:card_prefix] for rid, _s in page_ids})
    cmap = {}
    with ThreadPoolExecutor(max_workers=min(8, max(1, len(prefixes)))) as ex:
        futs = [ex.submit(sh.card, p, version) for p in prefixes]
        for f in as_completed(futs):
            try:
                cmap.update(f.result() or {})
            except Exception:  # noqa: BLE001
                continue
    out = []
    for rid, score in page_ids:
        c = cmap.get(rid)
        if not c:
            continue
        c = list(c) + [None] * 9
        title, ci, tags, pm, size, updated, cover, links, _yr = c[:9]
        item = {"id": rid, "title": title or "", "category": (sh.meta() or {}).get("cats", [""] * 99)[ci]
                if isinstance(ci, int) and ci >= 0 else "",
                "tags": tags or [], "size": size or "", "updated_at": updated or "",
                "cover": cover or "", "score": score}
        if with_links:
            item["links"] = [{"platform": (l[0] if l else ""), "url": (l[1] if len(l) > 1 else ""),
                              "pwd": (l[2] if len(l) > 2 else "")} for l in (links or [])]
        out.append(item)
    return out


if __name__ == "__main__":
    import sys
    q = sys.argv[1] if len(sys.argv) > 1 else "人教版七年级英语上册"
    t0 = time.time()
    r = search(Shards(), q, page=1, page_size=5)
    print(f"[{time.time()-t0:.2f}s] total={r['total']} mode={r['mode']}")
    for it in r["items"]:
        print(f"  {it['category']:<4} {it['title'][:56]}")
