# -*- coding: utf-8 -*-
"""报销汇总 A4 PDF 生成 + 原件 PDF 页级合并（P1-PDF，纯标准库，零依赖、零子进程）。

设计：
  - 输出全部在内存完成，不落临时文件、不联网、不调外部命令。
  - 中文排版通过「按需子集化」嵌入系统 TrueType 字体（SimHei / 微软雅黑 / 宋体 /
    PingFang 等候选），只保留用到的字形轮廓，字体对象通常仅几十至几百 KB；
    找不到可嵌入中文字体时明确报错降级（调用方跳过 PDF，不影响报销包其余内容）。
  - 原件 PDF 合并采用保守解析：顺序分词扫描全部间接对象（支持 ObjStm 压缩对象流），
    定位 Catalog → Pages 树取页，逐页拷贝内容流与资源并重排引用号。
    加密件、解析失败件、空页件一律跳过并在汇总页如实登记，绝不改动原件字节。
  - 本模块可读磁盘（读原件与字体），但只读；不写任何文件。

对外接口：
  build_reimburse_pdf(records, title, event, exceptions, submission)
      → {"ok","data","error","pages","merged_files","merged_pages","skipped"}
  pack_pdf_extra(records, title, event, exceptions, submission)
      → (文件名或 None, PDF 字节或 None, 降级原因)

安全：不执行外部命令；读字体与原件前均校验存在与大小上限；解析全程 try/except 兜底。
"""
import os
import re
import struct
import zlib
from datetime import datetime

import invoice  # 只复用纯计算：reimburse_groups / DOC_TYPE_ZH / _amount_num / _basename

A4_W, A4_H = 595.28, 841.89

# ---------------- 可嵌入中文字体候选（按优先级；均随系统自带，无需安装） ----------------
_FONT_CANDIDATES = (
    r"C:\Windows\Fonts\simhei.ttf",                       # 黑体（单文件 TTF，首选）
    r"C:\Windows\Fonts\msyh.ttc",                          # 微软雅黑
    r"C:\Windows\Fonts\simsun.ttc",                        # 宋体
    "/System/Library/Fonts/PingFang.ttc",                  # macOS 苹方
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
)
MAX_FONT_BYTES = 64 * 1024 * 1024        # 字体文件读取上限（防异常巨文件）
MAX_SRC_PDF_BYTES = 30 * 1024 * 1024     # 单个原件 PDF 读取上限（与 _pdf_text 口径一致）
MAX_MERGE_TOTAL_BYTES = 120 * 1024 * 1024
MAX_MERGE_PAGES = 300                    # 合并原件页总数上限
MAX_PAGES_PER_FILE = 60                  # 单份原件合并页数上限

# 行首禁排（闭合标点）/ 行尾禁排（开口标点）
_NO_START = set("。，、；：？!）】》\"'%%%·…—~,;:?!)]}")
_NO_END = set("（【《\"'([{")

_FONT_NUM = None                          # build 时记录字体对象号（页脚用）


def _u16(b, i):
    return (b[i] << 8) | b[i + 1]


def _s16(b, i):
    v = _u16(b, i)
    return v - 0x10000 if v & 0x8000 else v


def _u32(b, i):
    return int.from_bytes(b[i:i + 4], "big")


# ---------------- TrueType 解析与按需子集化 ----------------

class _TTFError(Exception):
    pass


class _TTF:
    """解析 TrueType/TTC 头与关键表，按需输出仅含用到的字形轮廓的子集字体。

    子集策略：保持原字形编号不变（cmap/hmtx/maxp 原样可用），只重建 glyf/loca——
    未用到的字形写成空字形，复合字形做组件闭包引用。避免重排 gid 与重写 cmap。
    """

    def __init__(self, data):
        if len(data) > MAX_FONT_BYTES:
            raise _TTFError("font too large")
        if data[:4] == b"ttcf":                    # TrueType Collection：取第一个 face
            if _u32(data, 8) < 1:
                raise _TTFError("empty ttc")
            data = data[_u32(data, 12):]
        self.data = data
        if _u32(data, 0) not in (0x00010000, 0x74727565):  # 0x00010000 / 'true'
            raise _TTFError("not a truetype font")
        num = _u16(data, 4)
        self.tables = {}
        for i in range(num):
            p = 12 + i * 16
            tag = data[p:p + 4].decode("latin-1", "replace")
            self.tables[tag] = (_u32(data, p + 8), _u32(data, p + 12))
        for tag in ("head", "hhea", "maxp", "hmtx", "cmap", "loca", "glyf"):
            if tag not in self.tables:
                raise _TTFError("missing table %s" % tag)
        self._read_head()
        self._read_hhea()
        self._read_maxp()
        self._read_hmtx()
        self._read_loca()
        self._read_cmap()

    def _tbl(self, tag):
        off, ln = self.tables[tag]
        return self.data[off:off + ln]

    def _read_head(self):
        h = self._tbl("head")
        self.upm = _u16(h, 18)
        self.bbox = (_s16(h, 36), _s16(h, 38), _s16(h, 40), _s16(h, 42))
        self.loc_fmt = _s16(h, 50)

    def _read_hhea(self):
        h = self._tbl("hhea")
        self.ascent = _s16(h, 4)
        self.descent = _s16(h, 6)
        self.num_hmtx = _u16(h, 34)

    def _read_maxp(self):
        self.num_glyphs = _u16(self._tbl("maxp"), 4)

    def _read_hmtx(self):
        m = self._tbl("hmtx")
        adv = [_u16(m, i * 4) for i in range(min(self.num_hmtx, self.num_glyphs))]
        if len(adv) < self.num_glyphs:
            adv.extend([adv[-1] if adv else 0] * (self.num_glyphs - len(adv)))
        self.adv = adv

    def _read_loca(self):
        l = self._tbl("loca")
        n = self.num_glyphs + 1
        if self.loc_fmt == 0:
            self.loca = [_u16(l, i * 2) * 2 for i in range(n)]
        else:
            self.loca = [_u32(l, i * 4) for i in range(n)]

    def glyf_slice(self, gid):
        if gid < 0 or gid >= self.num_glyphs:
            return b""
        a, b = self.loca[gid], self.loca[gid + 1]
        if b <= a:
            return b""
        return self._tbl("glyf")[a:b]

    def composite_parts(self, raw):
        """复合字形的组件 gid 列表（用于闭包）；空字形/简单字形返回 []。"""
        if len(raw) < 10 or _s16(raw, 0) != -1:    # numberOfContours == -1 才是复合
            return []
        out, p = [], 10
        while p + 4 <= len(raw):
            flags = _u16(raw, p)
            out.append(_u16(raw, p + 2))
            p += 4
            p += 4 if flags & 0x0001 else 2        # ARG_1_AND_2_ARE_WORDS
            if flags & 0x0008:
                p += 2                             # WE_HAVE_A_SCALE
            elif flags & 0x0040:
                p += 4                             # X_AND_Y_SCALE
            elif flags & 0x0080:
                p += 8                             # TWO_BY_TWO
            if not flags & 0x0020:                 # MORE_COMPONENTS
                break
        return out

    def _read_cmap(self):
        c = self._tbl("cmap")
        best, best_score = None, -1
        n = _u16(c, 2)
        for i in range(n):
            p = 4 + i * 8
            pid, eid = _u16(c, p), _u16(c, p + 2)
            off = _u32(c, p + 4)
            fmt = _u16(c, off) if off + 2 <= len(c) else 0
            score = -1
            if fmt == 12:
                score = 4 if (pid, eid) in ((3, 10), (0, 4), (0, 6)) else 3
            elif fmt == 4:
                score = 2 if (pid, eid) in ((3, 1), (0, 3)) else 1
            if score > best_score:
                best, best_score = c[off:], score
        self.cmap = {}
        if best:
            fmt = _u16(best, 0)
            try:
                if fmt == 4:
                    self._cmap_f4(best)
                elif fmt == 12:
                    self._cmap_f12(best)
            except Exception:
                self.cmap = {}

    def _cmap_f4(self, t):
        segx2 = _u16(t, 6)
        seg = segx2 // 2
        base = 14
        ends = [_u16(t, base + i * 2) for i in range(seg)]
        sbase = base + segx2 + 2
        starts = [_u16(t, sbase + i * 2) for i in range(seg)]
        dbase = sbase + segx2
        deltas = [_s16(t, dbase + i * 2) for i in range(seg)]
        rbase = dbase + segx2
        rngs = [_u16(t, rbase + i * 2) for i in range(seg)]
        for i in range(seg):
            if ends[i] < starts[i] or (ends[i] == 0xFFFF and starts[i] == 0xFFFF):
                continue
            for cp in range(starts[i], ends[i] + 1):
                gid = 0
                if rngs[i] == 0:
                    gid = (cp + deltas[i]) & 0xFFFF
                else:
                    addr = rbase + i * 2 + rngs[i] + (cp - starts[i]) * 2
                    if addr + 1 < len(t):
                        g = _u16(t, addr)
                        if g:
                            gid = (g + deltas[i]) & 0xFFFF
                if gid:
                    self.cmap.setdefault(cp, gid)

    def _cmap_f12(self, t):
        n = _u32(t, 12)
        for i in range(n):
            p = 16 + i * 12
            s, e, g0 = _u32(t, p), _u32(t, p + 4), _u32(t, p + 8)
            if e - s > 0x20000:                    # 异常大段防御
                continue
            for j, cp in enumerate(range(s, e + 1)):
                if g0 + j:
                    self.cmap.setdefault(cp, g0 + j)

    def subset(self, unicodes):
        """输出仅含 unicodes 用到字形轮廓的 TTF 字节；返回 (字体字节, 保留 gid 集)。"""
        keep = {0}
        for cp in unicodes:
            gid = self.cmap.get(int(cp))
            if gid:
                keep.add(gid)
        pending = list(keep)
        while pending:                             # 复合字形组件闭包
            gid = pending.pop()
            for comp in self.composite_parts(self.glyf_slice(gid)):
                if comp and comp not in keep:
                    keep.add(comp)
                    pending.append(comp)
        glyf_tbl = self._tbl("glyf")
        chunks, offsets, pos = [], [], 0
        for gid in range(self.num_glyphs):
            offsets.append(pos)
            if gid in keep:
                raw = glyf_tbl[self.loca[gid]:self.loca[gid + 1]]
                if len(raw) > (self.loca[gid + 1] - self.loca[gid]):
                    raw = raw[:self.loca[gid + 1] - self.loca[gid]]
                if raw:
                    chunks.append(raw)
                    pos += len(raw)
                    if pos % 4:                    # 字形轮廓按 4 字节对齐
                        pad = b"\0" * (4 - pos % 4)
                        chunks.append(pad)
                        pos += len(pad)
        offsets.append(pos)
        loca_data = b"".join(o.to_bytes(4, "big") for o in offsets)

        head = bytearray(self._tbl("head"))
        head[50:52] = (1).to_bytes(2, "big")       # indexToLocFormat = long
        head[8:12] = b"\0\0\0\0"                   # checkSumAdjustment 先清零
        head = bytes(head)
        post = (0x00030000).to_bytes(4, "big") + b"\0" * 28   # post v3.0 空表

        tabs = {"cmap": self._tbl("cmap"), "glyf": b"".join(chunks),
                "head": head, "hhea": self._tbl("hhea"), "hmtx": self._tbl("hmtx"),
                "loca": loca_data, "maxp": self._tbl("maxp"), "post": post}
        if "OS/2" in self.tables:
            tabs["OS/2"] = self._tbl("OS/2")
        tags = sorted(tabs)
        n = len(tags)
        k = max(0, n.bit_length() - 1)
        search = (1 << k) * 16
        head_len = 12 + n * 16

        recs, pos = [], head_len
        for tag in tags:                           # 目录按 tag 排序；表数据随后
            recs.append((tag, pos, tabs[tag]))
            pos += len(tabs[tag]) + (-len(tabs[tag]) % 4)
        font = bytearray()
        font += (0x00010000).to_bytes(4, "big")
        font += n.to_bytes(2, "big") + search.to_bytes(2, "big")
        font += k.to_bytes(2, "big") + (n * 16 - search).to_bytes(2, "big")
        for tag, off, d in recs:                   # 表校验和以 adjustment=0 计算
            font += tag.encode("latin-1") + _table_checksum(d).to_bytes(4, "big")
            font += off.to_bytes(4, "big") + len(d).to_bytes(4, "big")
        for tag, off, d in recs:
            font += d
            font += b"\0" * (-len(d) % 4)
        adj = (0xB1B0AFBA - _table_checksum(bytes(font))) & 0xFFFFFFFF
        hoff = 12 + tags.index("head") * 16        # 目录中 head 表校验和字段
        hdata = next(off for tag, off, _ in recs if tag == "head")
        font[hdata + 8:hdata + 12] = adj.to_bytes(4, "big")   # 回填 adjustment
        head2 = bytearray(head)
        head2[8:12] = adj.to_bytes(4, "big")       # head 校验和需含新 adjustment
        font[hoff + 4:hoff + 8] = _table_checksum(bytes(head2)).to_bytes(4, "big")
        return bytes(font), keep

    def embedded(self, unicodes):
        """返回可嵌入 PDF 的字体数据对象（含 cmap/宽度/度量/保留字形集）。"""
        data, keep = self.subset(unicodes)
        return _EmbeddedFont(data, dict(self.cmap), list(self.adv),
                             self.upm, self.ascent, self.descent, self.bbox, keep)


class _EmbeddedFont:
    def __init__(self, data, cmap, adv, upm, ascent, descent, bbox, used=None):
        self.data = data
        self.cmap = cmap
        self.adv = adv
        self.upm = upm
        self.ascent = ascent
        self.descent = descent
        self.bbox = bbox
        self.used = used if used is not None else set(cmap.values())

    def width(self, cp, size):
        """字符排版宽度（pt）；缺字按全角宽度兜底，保证换行不重叠。"""
        cp = ord(cp) if isinstance(cp, str) else int(cp)
        gid = self.cmap.get(cp)
        adv = self.adv[gid] if gid and gid < len(self.adv) else self.upm
        return adv * size / self.upm


def _table_checksum(d):
    d = d + b"\0" * (-len(d) % 4)
    s = 0
    for i in range(0, len(d), 4):
        s = (s + int.from_bytes(d[i:i + 4], "big")) & 0xFFFFFFFF
    return s


def find_cjk_font():
    """按候选顺序找到第一个可解析的系统中文字体，返回 _TTF 或 None。"""
    for path in _FONT_CANDIDATES:
        try:
            if not os.path.isfile(path) or os.path.getsize(path) > MAX_FONT_BYTES:
                continue
            with open(path, "rb") as f:
                t = _TTF(f.read())
            if t.cmap and t.num_glyphs > 0:
                return t
        except Exception:
            continue
    return None


# ---------------- PDF 对象解析（用于原件页级合并） ----------------

class _Ref(object):
    """PDF 间接引用 N 0 R（num 为输出文档中的最终编号）。"""
    __slots__ = ("num",)

    def __init__(self, num):
        self.num = int(num)

    def __repr__(self):
        return "<Ref %d>" % self.num


class _Name(str):
    """PDF 名字对象（去掉前导 / 的 str 子类）。"""
    pass


_WS = b"\x00\t\n\f\r "
_OBJ_RE = re.compile(rb"(?<![0-9])(\d{1,9})[ \t]+0[ \t]+obj\b")


def _name_of(v):
    return v if isinstance(v, _Name) else None


def _nums(v):
    if isinstance(v, list):
        out = []
        for x in v:
            if isinstance(x, (int, float)) and not isinstance(x, bool):
                out.append(float(x))
        return out if len(out) == 4 else None
    return None


class _Parser:
    """最小 PDF 分词器：dict/array/name/number/string/bool/null/ref。"""

    def __init__(self, data, pos=0):
        self.d = data
        self.p = pos

    def skip_ws(self):
        d, n = self.d, len(self.d)
        while self.p < n:
            c = d[self.p]
            if c in _WS:
                self.p += 1
            elif c == 0x25:                        # % 注释
                e = d.find(b"\n", self.p)
                self.p = n if e < 0 else e + 1
            else:
                break

    def parse(self, depth=0):
        if depth > 64:
            return None
        self.skip_ws()
        d, n = self.d, len(self.d)
        if self.p >= n:
            return None
        c2 = d[self.p:self.p + 2]
        c1 = d[self.p:self.p + 1]
        if c2 == b"<<":
            self.p += 2
            out = {}
            while True:
                self.skip_ws()
                if self.p >= n:
                    return out                     # 容错：截断文件
                if self.d[self.p:self.p + 2] == b">>":
                    self.p += 2
                    return out
                v = self.parse(depth + 1)
                if not isinstance(v, _Name) or str(v) == "":
                    if v is None:
                        return out                 # 键解析失败：到此为止
                    continue
                before = self.p
                val = self.parse(depth + 1)
                if val is not None:
                    out[str(v)] = val
                elif self.p == before:
                    self.p += 1              # 值解析无进展：跳 1 字节防死循环
        if c1 == b"<":                             # 十六进制字符串（<< 已在上面处理）
            e = d.find(b">", self.p + 1)
            if e < 0:
                return None
            hx = re.sub(rb"[^0-9A-Fa-f]", b"", d[self.p + 1:e])
            if len(hx) % 2:
                hx += b"0"
            self.p = e + 1
            try:
                return bytes.fromhex(hx.decode("ascii"))
            except Exception:
                return b""
        if c1 == b"[":
            self.p += 1
            out = []
            while True:
                self.skip_ws()
                if self.p >= n:
                    return out
                if self.d[self.p:self.p + 1] == b"]":
                    self.p += 1
                    return out
                before = self.p
                v = self.parse(depth + 1)
                if v is not None:
                    out.append(v)
                elif self.p == before:
                    self.p += 1              # 无进展（二进制伪对象）：跳 1 字节防死循环
        if c1 == b"/":
            m = re.match(rb"/[^\x00\t\n\f\r ()<>\[\]{}%/]{1,127}",
                         d[self.p:self.p + 128])
            if not m:
                return None
            self.p += len(m.group(0))
            return _Name(m.group(0)[1:].decode("latin-1"))
        if c1 == b"(":
            return self._lit_string()
        m = re.match(rb"-?\d+(\.\d+)?", d[self.p:self.p + 24])
        if m:
            tok = m.group(0)
            self.p += len(tok)
            if b"." in tok:
                return float(tok)
            num = int(tok)
            save = self.p
            self.skip_ws()
            m2 = re.match(rb"(\d{1,9})[ \t]+R\b", d[self.p:self.p + 16])
            if m2 and num > 0:                     # N G R → 间接引用（num 为对象号）
                self.p += len(m2.group(0))
                return _Ref(num)
            self.p = save
            return num
        w = re.match(rb"[A-Za-z]{1,12}", d[self.p:self.p + 12])
        if w:
            w = w.group(0)
            if w == b"true":
                self.p += 4
                return True
            if w == b"false":
                self.p += 5
                return False
            if w == b"null":
                self.p += 4
                return None
        return None

    def _lit_string(self):
        d, n = self.d, len(self.d)
        i = self.p + 1
        depth = 1
        out = bytearray()
        while i < n and depth:
            ch = d[i]
            if ch == 0x5C:                         # 反斜杠转义
                nxt = d[i + 1:i + 2]
                if nxt == b"":
                    break
                e = nxt[0]
                if e in b"nrtbf":
                    out.append({110: 10, 114: 13, 116: 9, 98: 8, 102: 12}[e])
                    i += 2
                elif e in (0x28, 0x29, 0x5C):
                    out.append(e)
                    i += 2
                elif 0x30 <= e <= 0x37:            # 八进制
                    j = i + 1
                    o = b""
                    while j < n and len(o) < 3 and 0x30 <= d[j] <= 0x37:
                        o += d[j:j + 1]
                        j += 1
                    out.append(int(o, 8) & 0xFF)
                    i = j
                elif e in (0x0A, 0x0D):            # 行续接
                    i += 1
                    if e == 0x0D and d[i:i + 1] == b"\n":
                        i += 1
                else:
                    out.append(e)
                    i += 2
            elif ch == 0x28:
                depth += 1
                out.append(ch)
                i += 1
            elif ch == 0x29:
                depth -= 1
                if depth:
                    out.append(ch)
                i += 1
            else:
                out.append(ch)
                i += 1
        self.p = i
        return bytes(out)


class _PdfSource:
    """保守解析一份原件 PDF：全部间接对象 + ObjStm 展开；提取页与布局。"""

    def __init__(self, data):
        self.data = data
        self.objs = {}          # num -> 值（非流对象）
        self.streams = {}       # num -> (dict值, 原始流字节)
        self._deferred = []     # (num, dict值, 流起始位置)
        self._scan()
        self._resolve_streams()
        self._expand_objstm()
        self.encrypted = b"/Encrypt" in data

    def _scan(self):
        data = self.data
        pos = 0
        while True:
            m = _OBJ_RE.search(data, pos)
            if not m:
                break
            num = int(m.group(1))
            ps = _Parser(data, m.end())
            val = ps.parse()
            if val is None:
                pos = m.end()
                continue
            ps.skip_ws()
            if data[ps.p:ps.p + 6] == b"stream":
                p2 = ps.p + 6
                if data[p2:p2 + 1] == b"\r":
                    p2 += 1
                if data[p2:p2 + 1] == b"\n":
                    p2 += 1
                if isinstance(val, dict):
                    self._deferred.append((num, val, p2))
                pos = ps.p
            else:
                if num not in self.objs:
                    self.objs[num] = val
                pos = ps.p

    def _resolve_streams(self):
        data = self.data
        for num, val, start in self._deferred:
            ln = val.get("Length")
            if isinstance(ln, _Ref):
                ln = self.objs.get(ln.num)
            raw = None
            if isinstance(ln, int) and 0 <= ln and start + ln <= len(data) \
                    and data.find(b"endstream", start, start + ln) < 0:
                raw = data[start:start + ln]
            if raw is None:
                e = data.find(b"endstream", start)
                raw = data[start:e] if e >= 0 else data[start:]
                raw = raw.rstrip(b"\r\n")
            self.streams[num] = (val, raw)
            self.objs.pop(num, None)

    def _expand_objstm(self):
        for _num, (val, raw) in list(self.streams.items()):
            if _name_of(val.get("Type")) != "ObjStm":
                continue
            try:
                plain = zlib.decompress(raw)
            except Exception:
                continue
            n, first = val.get("N"), val.get("First")
            if not isinstance(n, int) or not isinstance(first, int) \
                    or first < 0 or first > len(plain):
                continue
            head = plain[:first].split()
            for i in range(min(n, len(head) // 2)):
                try:
                    onum, ooff = int(head[i * 2]), int(head[i * 2 + 1])
                except Exception:
                    continue
                v = _Parser(plain[first + ooff:]).parse()
                if v is not None and onum not in self.objs \
                        and onum not in self.streams:
                    self.objs[onum] = v

    def resolve(self, v, depth=0):
        if depth > 32:
            return None
        if isinstance(v, _Ref):
            return self.resolve(self.objs.get(v.num), depth + 1)
        return v

    def pages(self):
        """按树序返回页信息 [(页dict, 祖先链)]；无 Catalog 时兜底扫页对象。"""
        out = []
        root = None
        for v in self.objs.values():
            if isinstance(v, dict) and _name_of(v.get("Type")) == "Catalog":
                pg = self.resolve(v.get("Pages"))
                if isinstance(pg, dict):
                    root = pg
                break
        if root is None:                           # 兜底：直接找 /Type /Page
            for num in sorted(self.objs):
                v = self.objs[num]
                if isinstance(v, dict) and _name_of(v.get("Type")) == "Page":
                    out.append((v, [v]))
            return out
        stack, seen = [(root, [root])], set()
        while stack:
            node, chain = stack.pop(0)
            nid = id(node)
            if nid in seen:
                continue
            seen.add(nid)
            t = _name_of(node.get("Type"))
            if t == "Page":
                out.append((node, chain))
            elif t == "Pages":
                kids = self.resolve(node.get("Kids"))
                if isinstance(kids, list):
                    for k in reversed(kids):
                        kn = self.resolve(k)
                        if isinstance(kn, dict):
                            stack.insert(0, (kn, chain + [kn]))
        return out

    def page_layout(self, chain):
        """解析继承链（根→页）上的 MediaBox/CropBox/Resources/Rotate/Contents。"""
        box = crop = res = rotate = None
        for node in reversed(chain):               # 页值优先于祖先继承值
            if box is None and "MediaBox" in node:
                box = self.resolve(node.get("MediaBox"))
            if crop is None and "CropBox" in node:
                crop = self.resolve(node.get("CropBox"))
            if res is None and "Resources" in node:
                res = self.resolve(node.get("Resources"))
            if rotate is None and "Rotate" in node:
                rotate = node.get("Rotate")
        page = chain[-1]
        pc = page.get("Contents")                  # 引用不穿透解析（流对象不在 objs）
        if isinstance(pc, _Ref):
            pc = [pc]
        contents = []
        if isinstance(pc, list):
            for r in pc:
                if isinstance(r, _Ref) and r.num in self.streams:
                    contents.append(r.num)
        return box, crop, res, rotate, contents

    def stream_plain(self, num):
        """取内容流字节：无过滤或仅 FlateDecode（无 Predictor）时给出解码明文。"""
        val, raw = self.streams.get(num, (None, b""))
        filt = val.get("Filter")
        names = [_name_of(x) for x in (filt if isinstance(filt, list) else [filt])
                 if x is not None]
        if names and names != ["FlateDecode"]:
            return None                            # 其他过滤器：放弃明文化
        if "DecodeParms" in val or "DP" in val:
            return None                            # Predictor 参数流不展开
        if not names:
            return raw
        try:
            return zlib.decompress(raw)
        except Exception:
            return None


# ---------------- PDF 元数据提取（P2） ----------------

def _pdf_str(v):
    """Info 字符串值 → 文本：UTF-16BE(BOM) 优先，UTF-8 次之，latin-1 兜底。"""
    if isinstance(v, str):
        return v
    if not isinstance(v, (bytes, bytearray)):
        return ""
    v = bytes(v)
    if v.startswith(b"\xfe\xff"):
        try:
            return v[2:].decode("utf-16-be", "replace")
        except Exception:
            return ""
    try:
        return v.decode("utf-8")
    except UnicodeDecodeError:
        return v.decode("latin-1", "replace")


def _pdf_date(v):
    """D:20261231220732+08'00' → '2026-12-31 22:07:32'；解析不出则原样截断。"""
    s = _pdf_str(v).strip()
    m = re.match(r"D?:?(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?", s)
    if not m:
        return s[:40]
    parts = [m.group(1)]                        # 年必填
    parts += [m.group(i) or "01" for i in (2, 3)]        # 月日缺省 01
    parts += [m.group(i) or "00" for i in (4, 5, 6)]     # 时分秒缺省 00
    try:
        return "%04d-%02d-%02d %02d:%02d:%02d" % tuple(
            int(x) for x in parts)
    except Exception:
        return s[:40]


def _find_info(src):
    """定位 /Info 字典：trailer → XRef 流字典 → 键集启发式兜底。"""
    for m in re.finditer(rb"trailer\b", src.data):
        v = _Parser(src.data, m.end()).parse()
        if isinstance(v, dict) and v.get("Info") is not None:
            iv = src.resolve(v["Info"])
            if isinstance(iv, dict):
                return iv
    for v in src.objs.values():                    # xref-stream PDF 无 trailer，
        if isinstance(v, dict) and _name_of(v.get("Type")) == "XRef" \
                and v.get("Info") is not None:     # /Info 挂在 XRef 流字典上
            iv = src.resolve(v["Info"])
            if isinstance(iv, dict):
                return iv
    for v, _raw in src.streams.values():           # XRef 字典属流对象：在 streams
        if isinstance(v, dict) and _name_of(v.get("Type")) == "XRef" \
                and v.get("Info") is not None:
            iv = src.resolve(v["Info"])
            if isinstance(iv, dict):
                return iv
    for v in src.objs.values():                    # 兜底：对象库里含 Producer/
        if isinstance(v, dict) and "Type" not in v \
                and ("Producer" in v or "CreationDate" in v):
            return v                               # CreationDate 键的裸字典
    return {}


def _meta_fail(error):
    return {"ok": False, "pages": 0, "title": "", "author": "", "subject": "",
            "creator": "", "producer": "", "created": "", "modified": "",
            "encrypted": False, "error": error}


def pdf_meta(data):
    """解析 PDF 元数据（页数 + /Info 字典），纯计算、失败降级不抛异常。

    返回 {ok, pages, title, author, subject, creator, producer,
          created, modified, encrypted, error}；加密件仍尽力给出结构信息，
    调用方按 encrypted 决定展示口径。
    """
    try:
        head = bytes(data[:1024]) if isinstance(data, (bytes, bytearray)) else b""
        if b"%PDF-" not in head:
            return _meta_fail("not a pdf")
        src = _PdfSource(bytes(data))
        out = _meta_fail("")
        out["ok"] = True
        out["encrypted"] = bool(src.encrypted)
        out["pages"] = len(src.pages())
        info = _find_info(src)
        for key, slot in (("Title", "title"), ("Author", "author"),
                          ("Subject", "subject"), ("Creator", "creator"),
                          ("Producer", "producer")):
            if info.get(key) is not None:
                out[slot] = _pdf_str(src.resolve(info[key]))[:200]
        if info.get("CreationDate") is not None:
            out["created"] = _pdf_date(src.resolve(info["CreationDate"]))
        if info.get("ModDate") is not None:
            out["modified"] = _pdf_date(src.resolve(info["ModDate"]))
        return out
    except Exception as e:
        return _meta_fail(str(e) or e.__class__.__name__)


def pdf_meta_file(path, max_bytes=MAX_SRC_PDF_BYTES):
    """pdf_meta 的文件版：超限/读盘失败一律降级为 ok=False，不抛异常。"""
    try:
        if os.path.getsize(path) > max_bytes:
            return _meta_fail("file too large")
        with open(path, "rb") as f:
            return pdf_meta(f.read())
    except Exception as e:
        return _meta_fail(str(e) or e.__class__.__name__)


# ---------------- 对象序列化 ----------------

def _ser(v):
    if v is None:
        return b"null"
    if v is True:
        return b"true"
    if v is False:
        return b"false"
    if isinstance(v, _Ref):
        return b"%d 0 R" % v.num
    if isinstance(v, _Name):
        return b"/" + str(v).encode("latin-1", "replace")
    if isinstance(v, bytes):
        return b"(" + re.sub(rb"[()\\]", lambda m: b"\\" + m.group(0), v) + b")"
    if isinstance(v, float):
        return b"%.4f" % v
    if isinstance(v, int):
        return b"%d" % v
    if isinstance(v, list):
        return b"[" + b" ".join(_ser(x) for x in v) + b"]"
    if isinstance(v, dict):
        return (b"<<" + b" ".join(b"/" + str(k).encode("latin-1", "replace")
                                  + b" " + _ser(x) for k, x in v.items()) + b">>")
    return b"null"


# ---------------- PDF 写入器 ----------------

class PdfDoc:
    """极简 PDF 写入器：中文文本（Identity-H 嵌入子集字体）+ 线框，可并入外部页。

    对象编号在创建时即固定（槽位分配），构建期统一序列化，
    因此引用重排、页脚字体注入都是干净的字典操作。
    """

    def __init__(self, font, title=""):
        self.font = font
        self.title = title
        self._pool = []          # [("plain", body_bytes) | ("stream", dict_bytes, raw)]
        self.pages = []          # 页记录，见 new_page / import_page
        # 保留对象：1 Catalog 2 Pages 3 Type0 字体 4 CIDFontType2
        # 5 FontDescriptor 6 FontFile2（流）
        self.obj_catalog = self._slot_plain()
        self.obj_pages = self._slot_plain()
        self.obj_font = self._slot_plain()
        self.obj_cidfont = self._slot_plain()
        self.obj_fdesc = self._slot_plain()
        self.obj_fontfile = self._slot_stream()

    # ---- 槽位 ----
    def _slot(self, kind):
        self._pool.append([kind, None, None])
        return len(self._pool)

    def _slot_plain(self):
        return self._slot("plain")

    def _slot_stream(self):
        return self._slot("stream")

    def set_plain(self, num, body):
        self._pool[num - 1][1] = _ser(body) if not isinstance(body, bytes) else body

    def set_stream(self, num, dict_val, raw):
        e = self._pool[num - 1]
        e[1] = _ser(dict_val) if isinstance(dict_val, dict) else (dict_val or b"")
        e[2] = raw

    # ---- 生成页 ----
    def new_page(self):
        cnum = self._slot_stream()
        pnum = self._slot_plain()
        p = {"kind": "gen", "ops": [], "cnum": cnum, "pnum": pnum,
             "label": "", "w": A4_W, "h": A4_H}
        self.pages.append(p)
        return p

    def text(self, page, x, y, size, s, color=(0.09, 0.21, 0.36)):
        """绘制一行文本；y 为基线（自页顶向下）。缺字不绘制（保证不断行错位由排版兜底）。"""
        hexs = "".join("%04X" % self.font.cmap[ord(ch)]
                       for ch in s if ord(ch) in self.font.cmap)
        if not hexs:
            return
        r, g, b = color
        page["ops"].append("BT %.3f %.3f %.3f rg 1 0 0 1 %.2f %.2f Tm /F1 %.2f Tf <%s> Tj ET"
                           % (r, g, b, x, self._pdf_y(page) - y, size, hexs))

    def _pdf_y(self, page):
        return page.get("y0", 0) + page.get("h", A4_H)

    def text_w(self, s, size):
        return sum(self.font.width(c, size) for c in s)

    def wrap(self, s, size, max_w):
        """按宽度折行；避免行首闭合标点、行尾开口标点。"""
        s = str(s or "").replace("\t", "    ").replace("\r", "")
        lines, cur, w = [], "", 0.0
        for ch in s:
            if ch == "\n":
                lines.append(cur)
                cur, w = "", 0.0
                continue
            cw = self.font.width(ch, size)
            if cur and w + cw > max_w:
                if cur[-1] in _NO_END:             # 行尾开口标点移到下一行
                    lines.append(cur[:-1])
                    cur, w = cur[-1], self.font.width(cur[-1], size)
                else:
                    lines.append(cur)
                    cur, w = "", 0.0
                if ch in _NO_START and cur == "":  # 行首闭合标点拉回上一行
                    if lines and lines[-1]:
                        lines[-1] += ch
                        continue
            cur += ch
            w += cw
        lines.append(cur)
        return lines

    def line(self, page, x1, y1, x2, y2, lw=0.6, color=(0.8, 0.84, 0.88)):
        r, g, b = color
        page["ops"].append("%.3f %.3f %.3f RG %.2f w %.2f %.2f m %.2f %.2f l S"
                           % (r, g, b, lw, x1, self._pdf_y(page) - y1,
                              x2, self._pdf_y(page) - y2))

    def rect(self, page, x, y, w, h, fill=None, stroke=None, lw=0.6):
        """矩形；fill/stroke 为 (r,g,b) 元组。y 为矩形顶边（自页顶向下）。"""
        hh = self._pdf_y(page)
        ops = []
        if fill:
            ops.append("%.3f %.3f %.3f rg" % fill)
        if stroke:
            ops.append("%.3f %.3f %.3f RG %.2f w" % (stroke + (lw,)))
        ops.append("%.2f %.2f %.2f %.2f re" % (x, hh - y - h, w, h))
        ops.append("B" if fill and stroke else "f" if fill else "S")
        page["ops"].append(" ".join(ops))

    # ---- 原件页并入 ----
    def import_page(self, src, chain, state):
        """把 _PdfSource 的一页（chain = [根..页]）并入本文档。

        state 跨页共享：{"bytes": 累计读入字节, "pages": 已并入页数}；
        超限置 state["stop"] 并返回 False。
        """
        if state.get("pages", 0) >= MAX_MERGE_PAGES:
            state["stop"] = "原件合并页数达到上限（%d 页）" % MAX_MERGE_PAGES
            return False
        box, crop, res, rotate, contents = src.page_layout(chain)
        box = _nums(box) or [0.0, 0.0, A4_W, A4_H]
        plain, per_stream = [], []
        for num in contents:
            if state.get("bytes", 0) > MAX_MERGE_TOTAL_BYTES:
                state["stop"] = "合并字节预算用尽"
                return False
            data = src.stream_plain(num)
            if data is None:
                per_stream.append(num)             # 解不开的流：走原样拷贝
            else:
                state["bytes"] = state.get("bytes", 0) + len(data)
                plain.append(data)
        cache = state.setdefault("cache", {})
        res_rnum = res_val = None
        if isinstance(res, dict) and res:
            rv = self._copy(res, src, state, cache, 0)
            if isinstance(rv, dict) and rv:
                res_rnum = self._slot_plain()      # 延迟到 build 再落盘，
                res_val = rv                       # 以便页脚字体注入资源字典
        page_dict = {"Type": _Name("Page"), "Parent": _Ref(2)}
        if state.get("bytes", 0) > MAX_MERGE_TOTAL_BYTES and contents:
            state["stop"] = "合并字节预算用尽"
            return False
        if per_stream:                             # 逐条原样拷贝内容流
            refs = []
            for num in per_stream:
                refs.append(_Ref(self._copy_stream(num, src, state, cache)))
            page_dict["Contents"] = refs
        else:
            cslot = self._slot_stream()
            self.set_stream(cslot, {}, b"\n".join(plain))
            page_dict["Contents"] = _Ref(cslot)
        if box:
            page_dict["MediaBox"] = [round(x, 2) for x in box]
        crop_v = _nums(crop)
        if crop_v and crop_v != [round(x, 2) for x in box]:
            page_dict["CropBox"] = [round(x, 2) for x in crop_v]
        if res_rnum:
            page_dict["Resources"] = _Ref(res_rnum)
        if isinstance(rotate, int) and rotate % 360:
            page_dict["Rotate"] = rotate
        pnum = self._slot_plain()
        page = {"kind": "raw", "pnum": pnum, "dict": page_dict, "res_rnum": res_rnum,
                "res_val": res_val, "label": "",
                "w": box[2] - box[0], "h": box[3] - box[1],
                "x0": box[0], "y0": box[1]}
        self.pages.append(page)
        state["pages"] = state.get("pages", 0) + 1
        return True

    def _copy(self, v, src, state, cache, depth):
        """深拷贝源对象值并重排引用号；流对象经 _copy_stream 原样拷贝。"""
        if depth > 48:
            return None
        if isinstance(v, _Ref):
            if v.num in cache:
                got = cache[v.num]
                return _Ref(got) if got and got > 0 else None
            cache[v.num] = None                    # 防环占位（循环引用返回 None）
            out = None
            if v.num in src.streams:
                out = _Ref(self._copy_stream(v.num, src, state, cache))
            elif v.num in src.objs:
                nv = self._copy(src.objs[v.num], src, state, cache, depth + 1)
                if nv is not None:
                    nnum = self._slot_plain()
                    self.set_plain(nnum, nv)
                    out = _Ref(nnum)
            cache[v.num] = out.num if out is not None else 0
            return out
        if isinstance(v, dict):
            out = {}
            for k, x in v.items():
                cv = self._copy(x, src, state, cache, depth + 1)
                if cv is not None:
                    out[k] = cv
            return out
        if isinstance(v, list):
            return [x for x in (self._copy(y, src, state, cache, depth + 1)
                                for y in v) if x is not None]
        if isinstance(v, (bool, int, float, bytes, _Name)):
            return v
        return None

    def _copy_stream(self, num, src, state, cache):
        val, raw = src.streams[num]
        body = self._copy(val, src, state, cache, 0)
        if not isinstance(body, dict):
            body = {}
        body["Length"] = len(raw)                 # 长度以实际拷贝字节为准
        nnum = self._slot_stream()
        self.set_stream(nnum, body, raw)
        state["bytes"] = state.get("bytes", 0) + len(raw)
        return nnum

    # ---- 页脚 ----
    def set_footer(self, page, label):
        page["label"] = str(label or "")

    def _footer_text(self, idx, total, label):
        return "%s · 第 %d 页 / 共 %d 页" % (label, idx, total)

    def _footer_ops(self, page, idx, total, fname="F1"):
        s = self._footer_text(idx, total, page["label"])
        size = 8.0
        w = self.text_w(s, size)
        x = page.get("w", A4_W) + page.get("x0", 0) - w - 24
        y = page.get("y0", 0) + 16
        hexs = "".join("%04X" % self.font.cmap[ord(c)] for c in s
                       if ord(c) in self.font.cmap)
        # fname：gen 页用 F1（自家字体）；raw 页用 WFO1（注入名）——raw 页
        # 的 /F1 解析到原件自带字体，CID 十六进制会被画成乱码
        return ("BT 0.42 0.47 0.55 rg 1 0 0 1 %.2f %.2f Tm /%s %.2f Tf <%s> Tj ET"
                % (x, y, fname, size, hexs))

    # ---- 序列化 ----
    def build(self):
        n = len(self.pages)
        for i, p in enumerate(self.pages):
            if p["kind"] == "gen":
                if p["label"]:
                    p["ops"].append(self._footer_ops(p, i + 1, n))
                self.set_stream(p["cnum"], {}, "\n".join(p["ops"]).encode("latin-1", "replace"))
                self.set_plain(p["pnum"], {
                    "Type": _Name("Page"), "Parent": _Ref(2),
                    "MediaBox": [0, 0, round(A4_W, 2), round(A4_H, 2)],
                    "Resources": {"Font": {"F1": _Ref(self.obj_font)}},
                    "Contents": _Ref(p["cnum"])})
            else:
                if p["label"]:
                    # 页脚追加到内容流；字体注入页资源（资源字典留待此刻落盘）
                    extra = self._footer_ops(p, i + 1, n, "WFO1").encode("latin-1")
                    d = p["dict"]
                    cs = d.get("Contents")
                    if isinstance(cs, _Ref):
                        self._stream_concat(cs.num, extra)
                    elif isinstance(cs, list) and cs:
                        # 逐流拷贝路径：页脚单独成流，追加进 Contents 数组
                        enum = self._slot_stream()
                        self.set_stream(enum, {}, extra)
                        d = dict(d)
                        d["Contents"] = cs + [_Ref(enum)]
                        p["dict"] = d
                    if p.get("res_val"):
                        rv = dict(p["res_val"])
                        # 只追加页脚字体，不整体替换 /Font：原件页内容流引用
                        # 自己拷贝过来的字体条目（如 /F1），整体替换会令其
                        # 失去解析，渲染器回退默认字体把 Identity-H 的 CID
                        # 画成乱码。
                        fonts = rv.get("Font")
                        fonts = dict(fonts) if isinstance(fonts, dict) else {}
                        fonts["WFO1"] = _Ref(self.obj_font)
                        rv["Font"] = fonts
                        self.set_plain(p["res_rnum"], rv)
                self.set_plain(p["pnum"], p["dict"])
        self._fill_font_objects()
        self.set_plain(self.obj_catalog,
                       {"Type": _Name("Catalog"), "Pages": _Ref(2)})
        kids = [_Ref(p["pnum"]) for p in self.pages]
        self.set_plain(self.obj_pages, {"Type": _Name("Pages"),
                                        "Count": n, "Kids": kids})
        inum = self._slot_plain()
        self.set_plain(inum, ("<< /Producer (wechat-file-organizer pdfout) "
                              "/Title (%s) /CreationDate (D:%s) >>"
                              % (_pdf_escape(self.title or "报销汇总"),
                                 datetime.now().strftime("%Y%m%d%H%M%S"))).encode("utf-8"))
        return self._emit(inum)

    def _stream_concat(self, cslot, extra):
        e = self._pool[cslot - 1]
        if e[0] == "stream" and e[2] is not None:
            e[2] = e[2] + b"\n" + extra

    def _fill_font_objects(self):
        f = self.font
        scale = 1000.0 / f.upm
        # /W 用逐字形对偶形式 [gid [width]]：区间三元组形式实测会被部分渲染器
        # （pdfium）忽略导致全部按 DW 全宽步进；对偶形式规范合法且实测生效。
        used = sorted(g for g in (f.used or set()) if g < len(f.adv))
        # 对偶形式必须是【扁平】结构 [gid [w] gid [w] ...]：gid 与其宽度数组
        # 直接并列在 W 外层。Python 侧用扁平交错列表表达；若写成 [[g [w]] ...]
        # 会序列化成嵌套数组，渲染器解析外层只见数组不见整数，整个 /W 被忽略
        # 回退 DW，ASCII 全宽步进。
        warr = []
        for g in used:
            warr.append(g)
            warr.append([round(f.adv[g] * scale)])
        self.set_plain(self.obj_font, {
            "Type": _Name("Font"), "Subtype": _Name("Type0"),
            "BaseFont": _Name("WFO-CJK"), "Encoding": _Name("Identity-H"),
            "DescendantFonts": [_Ref(self.obj_cidfont)]})
        self.set_plain(self.obj_cidfont, {
            "Type": _Name("Font"), "Subtype": _Name("CIDFontType2"),
            "BaseFont": _Name("WFO-CJK"),
            "CIDSystemInfo": {"Registry": b"Adobe", "Ordering": b"Identity",
                               "Supplement": 0},
            "FontDescriptor": _Ref(self.obj_fdesc), "DW": 1000,
            "W": warr, "CIDToGIDMap": _Name("Identity")})
        bbox = [round(x * scale) for x in f.bbox]
        self.set_plain(self.obj_fdesc, {
            "Type": _Name("FontDescriptor"), "FontName": _Name("WFO-CJK"),
            "Flags": 4, "FontBBox": bbox, "ItalicAngle": 0,
            "Ascent": round(f.ascent * scale), "Descent": round(f.descent * scale),
            "CapHeight": round(f.ascent * scale * 0.72), "StemV": 80,
            "FontFile2": _Ref(self.obj_fontfile)})
        self.set_stream(self.obj_fontfile,
                        {"Length1": len(f.data)}, f.data)

    def _emit(self, info_num):
        total = len(self._pool)
        out = bytearray()
        out += b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"
        offsets = [0] * (total + 1)
        for i in range(1, total + 1):
            offsets[i] = len(out)
            e = self._pool[i - 1]
            out += b"%d 0 obj\n" % i
            if e[0] == "plain":
                out += e[1] or b"<< >>"
            else:
                hdr = e[1] or b"<< >>"
                if not re.search(rb"/Length(?![0-9A-Za-z])", hdr):
                    # 无显式 /Length（/Length1 不算）：按实际字节长度注入
                    hdr = hdr[:-2] + b"/Length %d>>" % len(e[2] or b"")
                out += hdr + b"\nstream\n" + (e[2] or b"") + b"\nendstream"
            out += b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (total + 1)
        for i in range(1, total + 1):
            out += b"%010d 00000 n \n" % offsets[i]
        out += (b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\n"
                b"startxref\n%d\n%%%%EOF\n" % (total + 1, info_num, xref))
        return bytes(out)


def _pdf_escape(s):
    return re.sub(r"[^0-9A-Za-z\u4e00-\u9fff\-_ ]", "", str(s))[:120] or "Summary"


# ---------------- 报销汇总排版 ----------------
_COLOR_TITLE = (0.086, 0.212, 0.361)     # #16365c
_COLOR_TEXT = (0.12, 0.16, 0.22)
_COLOR_GRAY = (0.39, 0.45, 0.51)         # #64748b 近似
_COLOR_HEADBG = (0.851, 0.886, 0.953)    # #d9e2f3
_COLOR_ATTBG = (0.965, 0.973, 0.98)      # 附单行浅底
_COLOR_LINE = (0.796, 0.835, 0.882)      # #cbd5e1
_COLOR_DEEP = (0.18, 0.43, 0.7)          # #2f6db3
_M = 42.0                                # 页边距（pt）
_TOP = 48.0
_BOT = 48.0
_MAXW = A4_W - 2 * _M
_FOOT_LABEL = "报销汇总"
# 静态界面文字全集（各区块标签与表头都拼进来），确保全部进入字体子集；
# 动态文本在 _collect_texts 中另行收集。￥ 一律用全角 ￥（U+FFE5，SimHei 有字）。
_STATIC_LABELS = (
    "第 0123456789 页 / 共 ￥%,.2f！？　 ABCabc-#()（）:：·｜年月日"
    "报销事项汇总生成时间报销事项组数单据附合计 ￥提交口径固定抬头费用归属备注口径"
    "自动分组（月份·往来方）显式事项金额不重复计入小计总报销人签字部门负责人财务审核日期"
    "例外放行说明缺件异常登记时间涉及份数以下原件未能自动并入已原样放入报销包"
    "文件名类型业务编号往来方角色元"
    "已合并份共页未含可排本加密过大解析失败存在未出"
    "PDF甲乙丙公司北京华信…"
    "附件清单页以下均已并入本件所示金额大写人民币负整角分零壹贰叁肆伍陆柒捌玖拾佰仟万亿"
    "图片原件仅支不的格式嵌失败达上限算用尽名称在码为脚–")


# ---------------- 人民币大写（纯标准库） ----------------

_CN_DIGITS = "零壹贰叁肆伍陆柒捌玖"
_CN_UNITS = ("", "拾", "佰", "仟")
_CN_BIGN = ("", "万", "亿")


def _int_cn(n):
    """非负整数 → 中文数字（万/亿分段）；0 返回空串。"""
    if n <= 0:
        return ""
    sections = []
    while n > 0:
        sections.append(n % 10000)
        n //= 10000
    txt = ""
    for i in range(len(sections) - 1, -1, -1):
        seg = sections[i]
        if seg == 0:
            continue
        seg_txt, z, started = "", False, False
        for pos in (3, 2, 1, 0):
            d = (seg // (10 ** pos)) % 10
            if d == 0:
                if started:
                    z = True
                continue
            if z:
                seg_txt += "零"
                z = False
            seg_txt += _CN_DIGITS[d] + _CN_UNITS[pos]
            started = True
        if seg < 1000 and txt:
            txt += "零"                        # 低段不足千补零（壹亿零壹）
        txt += seg_txt + _CN_BIGN[i]
    return txt


def amount_to_cn(v):
    """金额 → 人民币大写：1234.56 → 壹仟贰佰叁拾肆元伍角陆分；0 → 零元整。"""
    num = invoice._amount_num(v)
    cents = int(round(abs(num) * 100))
    yuan, rest = divmod(cents, 100)
    jiao, fen = divmod(rest, 10)
    out = ("负" if num < 0 else "") + (_int_cn(yuan) or ("零" if yuan == 0 else "")) + "元"
    if jiao == 0 and fen == 0:
        out += "整"
    else:
        if jiao:
            out += _CN_DIGITS[jiao] + "角"
        elif fen:
            out += "零"
        if fen:
            out += _CN_DIGITS[fen] + "分"
    return out


# ---------------- 逐页文本层（检索命中页定位） ----------------

def _tj_plain(data):
    """内容流字节 → 字面串文本（口径与 wechat_manager._pdf_text 一致）。"""
    if not data or (b"BT" not in data and b"Tj" not in data and b"TJ" not in data):
        return ""
    s = data.decode("latin-1", "replace")
    chunks = []
    for token in re.findall(r"\((?:\\.|[^\\()])*\)", s):
        txt = token[1:-1]
        txt = re.sub(r"\\([0-7]{1,3})", lambda mm: chr(int(mm.group(1), 8)), txt)
        txt = txt.replace("\\n", "\n").replace("\\r", "").replace("\\t", " ")
        if txt.strip():
            chunks.append(txt)
    return "\n".join(chunks)


def page_texts(path, max_pages=60):
    """逐页文本层（FlateDecode 内容流字面串，页树序）→ [每页文本]。

    加密/超限/解析失败/无页返回 []，调用方回退整文口径 _pdf_text。
    """
    try:
        if os.path.getsize(path) > MAX_SRC_PDF_BYTES:
            return []
        with open(path, "rb") as f:
            src = _PdfSource(f.read())
        if src.encrypted:
            return []
        out = []
        for page, chain in src.pages()[:max_pages]:
            _box, _crop, _res, _rot, contents = src.page_layout(chain)
            chunks = []
            for num in contents:
                data = src.stream_plain(num)
                if data:
                    t = _tj_plain(data)
                    if t:
                        chunks.append(t)
            out.append("\n".join(chunks))
        return out
    except Exception:
        return []


# ---------------- 图片页嵌入（报销包并入图片附件） ----------------

_PNG_SIG = b"\x89PNG\r\n\x1a\n"
MAX_SRC_IMG_BYTES = 20 * 1024 * 1024     # 单张图片嵌入上限


def _jpeg_size(raw):
    """解析 JPEG SOF 尺寸与通道数 → (w, h, nc) 或 None（不支持渐进式之外的异常）。"""
    if not raw.startswith(b"\xff\xd8") or len(raw) < 11:
        return None
    i, n = 2, len(raw)
    while i + 4 < n:
        if raw[i] != 0xFF:
            i += 1
            continue
        m = raw[i + 1]
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        seglen = (raw[i + 2] << 8) | raw[i + 3]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            if i + 9 >= n:
                return None
            w = (raw[i + 7] << 8) | raw[i + 8]
            h = (raw[i + 5] << 8) | raw[i + 6]
            nc = raw[i + 9]
            return (w, h, nc) if w and h and nc in (1, 3) else None
        if seglen < 2:
            return None
        i += 2 + seglen
    return None


def _png_decode(raw):
    """最小 PNG 解码（8bit、非隔行、色型 0/2/3/6）→ (w, h, RGB/灰度字节, 通道数)。"""
    if not raw.startswith(_PNG_SIG) or len(raw) < 29:
        return None
    w, h, depth, ctype, _cm, _fm, interlace = struct.unpack(">IIBBBBB", raw[16:29])
    if depth != 8 or interlace or ctype not in (0, 2, 3, 6) \
            or w <= 0 or h <= 0 or w * h > 30000000:
        return None
    ch = {0: 1, 2: 3, 3: 1, 6: 4}[ctype]
    idat, plte = bytearray(), b""
    i = 8
    while i + 12 <= len(raw):
        ln = struct.unpack(">I", raw[i:i + 4])[0]
        tag = raw[i + 4:i + 8]
        if tag == b"IDAT":
            idat += raw[i + 8:i + 8 + ln]
        elif tag == b"PLTE" and ctype == 3:
            plte = raw[i + 8:i + 8 + ln]
        elif tag == b"IEND":
            break
        i += 12 + ln
    if not idat or (ctype == 3 and len(plte) < 3):
        return None
    try:
        scan = zlib.decompress(bytes(idat))
    except Exception:
        return None
    stride = w * ch
    if len(scan) < (stride + 1) * h:
        return None
    img = bytearray(stride * h)
    prev = bytearray(stride)
    for y in range(h):
        off = y * (stride + 1)
        ft = scan[off]
        line = bytearray(scan[off + 1:off + 1 + stride])
        if ft == 1:                                    # Sub
            for x in range(ch, stride):
                line[x] = (line[x] + line[x - ch]) & 0xFF
        elif ft == 2:                                  # Up
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 0xFF
        elif ft == 3:                                  # Average
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 0xFF
        elif ft == 4:                                  # Paeth
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0
                b = prev[x]
                c = prev[x - ch] if x >= ch else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 0xFF
        img[y * stride:(y + 1) * stride] = line
        prev = line
    if ctype == 2:
        return w, h, bytes(img), 3
    if ctype == 6:
        rgb = bytearray(3 * w * h)
        for y in range(h):
            row = img[y * stride:(y + 1) * stride]
            base = y * 3 * w
            rgb[base:base + 3 * w:3] = row[0::4]
            rgb[base + 1:base + 3 * w:3] = row[1::4]
            rgb[base + 2:base + 3 * w:3] = row[2::4]
        return w, h, bytes(rgb), 3
    if ctype == 0:
        return w, h, bytes(img), 1
    if len(plte) % 3:
        return None
    rgb = bytearray(3 * w * h)
    for y in range(h):
        row = img[y * stride:(y + 1) * stride]
        base = y * 3 * w
        for x in range(w):
            k = row[x] * 3
            if k + 2 < len(plte):
                rgb[base + 3 * x:base + 3 * x + 3] = plte[k:k + 3]
    return w, h, bytes(rgb), 3


def add_image_page(doc, path, state):
    """把一张图片（JPEG/PNG）嵌入为 A4 整页 XObject；返回错误说明或 ""。

    JPEG 走 DCTDecode 原样直通；PNG 内置 stdlib 解码（复用 pdfocr 同款
    色型口径）后 FlateDecode。页数/字节预算与原件合并共用同一 state。
    """
    try:
        if state.get("pages", 0) >= MAX_MERGE_PAGES:
            state["stop"] = "原件合并页数达到上限（%d 页）" % MAX_MERGE_PAGES
            return "页数达上限"
        size = os.path.getsize(path)
        if size > MAX_SRC_IMG_BYTES:
            return "文件过大"
        with open(path, "rb") as f:
            raw = f.read()
        state["bytes"] = state.get("bytes", 0) + len(raw)
        if state["bytes"] > MAX_MERGE_TOTAL_BYTES:
            state["stop"] = "合并字节预算用尽"
            return "字节预算用尽"
        if raw.startswith(b"\xff\xd8"):
            dim = _jpeg_size(raw)
            if not dim:
                return "JPEG 解析失败"
            w, h, nc = dim
            payload = raw
            filt = _Name("DCTDecode")
            cs = "DeviceGray" if nc == 1 else "DeviceRGB"
        elif raw.startswith(_PNG_SIG):
            dec = _png_decode(raw)
            if not dec:
                return "PNG 解析失败"
            w, h, rgb, nch = dec
            payload = zlib.compress(rgb, 6)
            filt = _Name("FlateDecode")
            cs = "DeviceGray" if nch == 1 else "DeviceRGB"
        else:
            return "不支持的图片格式"
        avail_w, avail_h = _MAXW, A4_H - _TOP - _BOT
        z = min(avail_w / w, avail_h / h, 8.0)
        dw, dh = w * z, h * z
        x = _M + (avail_w - dw) / 2
        ytop = _TOP + (avail_h - dh) / 2
        inum = doc._slot_stream()
        doc.set_stream(inum, {"Type": _Name("XObject"), "Subtype": _Name("Image"),
                              "Width": w, "Height": h, "ColorSpace": _Name(cs),
                              "BitsPerComponent": 8, "Filter": filt}, payload)
        cnum = doc._slot_stream()
        doc.set_stream(cnum, {}, ("q %.2f 0 0 %.2f %.2f %.2f cm /Im0 Do Q"
                                  % (dw, dh, x, A4_H - ytop - dh)).encode("ascii"))
        # 资源走延迟落盘对象（同 import_page 口径）：build 时页脚字体注入
        # 依赖 res_rnum/res_val，内联 Resources 会令页脚 /WFO1 未定义变乱码
        res_val = {"XObject": {"Im0": _Ref(inum)}}
        res_rnum = doc._slot_plain()
        page_dict = {"Type": _Name("Page"), "Parent": _Ref(2),
                     "MediaBox": [0, 0, A4_W, A4_H],
                     "Resources": _Ref(res_rnum),
                     "Contents": _Ref(cnum)}
        page = {"kind": "raw", "pnum": doc._slot_plain(), "dict": page_dict,
                "res_rnum": res_rnum, "res_val": res_val, "label": "",
                "w": A4_W, "h": A4_H, "x0": 0, "y0": 0}
        doc.pages.append(page)
        state["pages"] = state.get("pages", 0) + 1
        return ""
    except Exception:
        return "嵌入失败"


_IMG_EXTS = {".jpg", ".jpeg", ".png"}
_IMG_UNSUPPORTED = {".bmp", ".webp", ".tif", ".tiff", ".gif"}
_ATT_HEADS = ("#", "附件名称", "所在页码")
_ATT_RATIOS = (0.08, 0.72, 0.20)


class _Layout:
    """A4 顶部向下流式排版；空间不足自动换页。"""

    def __init__(self, doc):
        self.doc = doc
        self.page = doc.new_page()
        self.y = _TOP

    def need(self, h):
        if self.y + h > A4_H - _BOT:
            self.page = self.doc.new_page()
            self.y = _TOP
            return True
        return False

    def para(self, s, size=9, leading=None, color=_COLOR_TEXT, x=_M,
             width=None, max_lines=None):
        lines = self.doc.wrap(s, size, width or (_MAXW - (x - _M)))
        leading = leading or size * 1.5
        if max_lines and len(lines) > max_lines:
            lines = lines[:max_lines - 1] + ["…"]
        for ln in lines:
            self.need(leading)
            self.doc.text(self.page, x, self.y + size, size, ln, color)
            self.y += leading
        return lines

    def gap(self, h):
        self.y += h


def _fmt_amount(v):
    return "%.2f" % invoice._amount_num(v)


def _role_text(x, items):
    role = "附单" if x.get("role") == "attachment" else "主单据"
    if x.get("role") == "attachment":
        target = ""
        for t in items:
            if t.get("path") and t.get("path") == x.get("attached_to"):
                target = t.get("name") or invoice._basename(t.get("path", ""))
                break
        role += "→" + (target or "关联主单据")
    extra = " / ".join(s for s in (x.get("attach_reason", ""), x.get("note", "")) if s)
    return role + ((" / " + extra) if extra else "")


def _draw_table(doc, lay, headers, rows, ratios, size=8.0, att_rows=()):
    """画带表头底色的网格表；页满自动换页并重绘表头。返回结束 y。"""
    widths = [r * _MAXW for r in ratios]
    xs = [_M]
    for w in widths:
        xs.append(xs[-1] + w)
    leading = size * 1.4
    pad = 3.0

    def draw_header():
        lay.need(leading + 2 * pad)
        y0 = lay.y
        doc.rect(lay.page, xs[0], y0, sum(widths), leading + 2 * pad,
                 fill=_COLOR_HEADBG, stroke=_COLOR_LINE, lw=0.5)
        for i, h in enumerate(headers):
            doc.text(lay.page, xs[i] + pad, y0 + pad + size, size, h,
                     _COLOR_TITLE)
        lay.y = y0 + leading + 2 * pad

    def draw_row(cells, att):
        wrapped = [doc.wrap(c if c else " ", size, widths[i] - 2 * pad)
                   for i, c in enumerate(cells)]
        rh = max(len(w) for w in wrapped) * leading + 2 * pad
        if lay.need(rh):
            draw_header()
        y0 = lay.y
        if att:
            doc.rect(lay.page, xs[0], y0, sum(widths), rh, fill=_COLOR_ATTBG)
        for i, wlines in enumerate(wrapped):
            align_r = (i == 6 and len(cells) == 8) or (i == 5 and len(cells) == 6)
            for k, ln in enumerate(wlines):
                if not ln:
                    continue
                if align_r:
                    tw = doc.text_w(ln, size)
                    doc.text(lay.page, xs[i + 1] - tw - pad,
                             y0 + pad + size + k * leading, size, ln,
                             _COLOR_TEXT)
                else:
                    doc.text(lay.page, xs[i] + pad,
                             y0 + pad + size + k * leading, size, ln,
                             _COLOR_TEXT)
        # 行分隔线与列分隔线
        doc.line(lay.page, xs[0], y0, xs[-1], y0, 0.5)
        for xv in xs:
            doc.line(lay.page, xv, y0, xv, y0 + rh, 0.5)
        lay.y = y0 + rh

    draw_header()
    for ri, row in enumerate(rows):
        draw_row(row, ri in att_rows)
    doc.line(lay.page, xs[0], lay.y, xs[-1], lay.y, 0.5)  # 收尾横线
    return lay.y


_COL_HEADS = ("#", "文件名", "单据类型", "业务编号", "日期", "往来方",
              "金额(元)", "角色 / 备注")
_COL_RATIOS = (0.05, 0.22, 0.10, 0.14, 0.09, 0.15, 0.09, 0.16)
_EXC_HEADS = ("#", "事项模板", "缺件 / 异常", "放行原因", "登记时间", "涉及份数")
_EXC_RATIOS = (0.05, 0.18, 0.26, 0.27, 0.14, 0.10)


def _collect_texts(groups, excs, submission, title, event):
    """汇总全部将绘制的文本（含页脚样例），供字体子集收集字符集。"""
    out = [_STATIC_LABELS, _FOOT_LABEL, title or "", event or "",
           " ".join(_COL_HEADS) + " " + " ".join(_EXC_HEADS),
           "报销事项汇总 生成时间 报销事项组数单据附合计 提交口径事项模板固定抬头费用归属备注"
           "例外放行说明缺件异常登记时间涉及份数以下原件未能自动并入已原样放入报销包（加密文件过大解析失败）"
           "主单据→关联自动分组月份往来方显式不重复计入小计总报销人签字部门负责人财务审核日期"
           "已合并原件页未含可排版本"]
    for g in groups:
        out.append(g.get("name", ""))
        out.append(g.get("primary_name", ""))
        for x in g.get("items", []):
            for k in ("name", "biz_number", "date", "seller", "note",
                      "attach_reason", "group_name"):
                out.append(str(x.get(k) or ""))
            out.append(_role_text(x, g.get("items", [])))
    for e in excs or []:
        for k in ("template_name", "reason", "created_at", "missing"):
            out.append(str(e.get(k) or ""))
    if submission:
        for k in ("template_name", "buyer", "project", "note"):
            out.append(str(submission.get(k) or ""))
    return out


def build_reimburse_pdf(records, title="", event="", exceptions=None,
                        submission=None):
    """生成报销汇总 PDF：台账 A4 排版页 + 并入原件 PDF 页。

    返回 dict；ok=False 时 data 为 None 且 error 说明降级原因，
    不影响报销包其余内容照常生成。
    """
    try:
        groups = invoice.reimburse_groups(
            records, event=event,
            attach_mode=(submission or {}).get("attach_mode", "auto"))
        font_src = find_cjk_font()
        if font_src is None:
            return {"ok": False, "data": None, "pages": 0, "merged_files": 0,
                    "merged_pages": 0, "skipped": [],
                    "error": "未找到可嵌入的中文字体，已跳过报销汇总 PDF"}
        texts = _collect_texts(groups, exceptions, submission, title, event)
        unicodes = set()
        for t in texts:
            for ch in t:
                unicodes.add(ord(ch))
        font = font_src.embedded(unicodes)
        doc = PdfDoc(font, title=_clean_title(title))
        lay = _Layout(doc)

        head_title = _clean_title(title) or "报销事项汇总"
        unified = invoice._clean_group(event)
        total = round(sum(g["amount"] for g in groups), 2)
        n_doc = sum(g["count"] for g in groups)
        n_att = sum(g["attachment_count"] for g in groups)

        lay.para(head_title, size=15, color=_COLOR_TITLE, leading=21)
        meta = "生成时间：%s" % datetime.now().strftime("%Y-%m-%d %H:%M")
        if unified:
            meta += "　｜　报销事项：%s" % unified
        lay.para(meta, size=8.5, color=_COLOR_GRAY, leading=13)
        lay.gap(4)
        band = "事项组数：%d　　单据数：%d　　附单：%d　　报销合计：￥%s" % (
            len(groups), n_doc, n_att, _fmt_amount(total))
        y0 = lay.y
        lay.need(26)
        doc.line(lay.page, _M, y0, _M + _MAXW, y0, 1.4, _COLOR_TITLE)
        lay.para(band, size=10, color=_COLOR_TITLE, leading=16)
        doc.line(lay.page, _M, lay.y - 6, _M + _MAXW, lay.y - 6, 0.5)
        lay.gap(4)
        lay.para("金额大写：人民币%s" % amount_to_cn(total), size=9.5,
                 color=_COLOR_TITLE, leading=14)
        lay.gap(8)

        if submission:
            rows = []
            for label, key in (("事项模板", "template_name"), ("固定抬头", "buyer"),
                               ("费用归属", "project"), ("备注口径", "note")):
                val = str(submission.get(key) or "").strip()
                if val:
                    rows.append("%s：%s" % (label, val))
            if rows:
                lay.need(18)
                y0 = lay.y
                lay.para("提交口径　" + "　｜　".join(rows), size=9,
                         color=(0.12, 0.22, 0.39), max_lines=3)
                lay.gap(6)

        merged_note = []
        for idx, g in enumerate(groups, 1):
            lay.need(30)
            lay.para("%d. %s" % (idx, g["name"]), size=11.5,
                     color=_COLOR_TITLE, leading=17)
            gmeta = "%s｜单据 %d 份（主单据 %d / 附单 %d）｜事项金额 ￥%s" % (
                "自动分组（月份·往来方）" if g["auto"] else "显式事项",
                g["count"], g["count"] - g["attachment_count"],
                g["attachment_count"], _fmt_amount(g["amount"]))
            if g["attachment_amount"] > 0:
                gmeta += "｜附单金额 ￥%s 不重复计入合计" % _fmt_amount(
                    g["attachment_amount"])
            lay.para(gmeta, size=8, color=_COLOR_GRAY, leading=11)
            rows, att = [], set()
            for j, x in enumerate(g["items"], 1):
                if x.get("role") == "attachment":
                    att.add(len(rows))
                rows.append([
                    str(j),
                    x.get("name") or invoice._basename(x.get("path", "")),
                    invoice.DOC_TYPE_ZH.get(x.get("doc_type"),
                                            str(x.get("doc_type") or "")),
                    str(x.get("biz_number") or ""),
                    str(x.get("date") or ""),
                    str(x.get("seller") or ""),
                    _fmt_amount(x.get("amount")) if x.get("amount") is not None else "",
                    _role_text(x, g["items"]),
                ])
            _draw_table(doc, lay, _COL_HEADS, rows, _COL_RATIOS, att_rows=att)
            lay.para("事项小计：￥%s" % _fmt_amount(g["amount"]), size=8.5,
                     color=_COLOR_TITLE, leading=13, x=_M + _MAXW - 120,
                     width=120)
            lay.gap(6)

        lay.need(26)
        lay.para("报销总合计：￥%s　（共 %d 个事项 / %d 份单据）"
                 % (_fmt_amount(total), len(groups), n_doc),
                 size=10.5, color=_COLOR_TITLE, leading=16)
        if exceptions:
            lay.gap(6)
            lay.need(40)
            lay.para("例外放行说明", size=11.5, color=_COLOR_TITLE, leading=17)
            lay.para("以下为例外放行留痕；缺件或异常仅作提示，由用户显式登记原因后"
                     "随本次交付附带，不改写单据状态。", size=8,
                     color=_COLOR_GRAY, leading=11)
            rows = []
            for i, e in enumerate(exceptions, 1):
                missing = e.get("missing")
                missing = "、".join(str(x) for x in missing if isinstance(x, str)) \
                    if isinstance(missing, list) else str(missing or "")
                rows.append([str(i), str(e.get("template_name") or ""),
                             missing, str(e.get("reason") or ""),
                             str(e.get("created_at") or ""),
                             str(len(e.get("paths") or []))])
            _draw_table(doc, lay, _EXC_HEADS, rows, _EXC_RATIOS)

        # 签字栏
        lay.need(34)
        lay.gap(10)
        seg = _MAXW / 4.0
        labels = ("报销人签字", "部门负责人", "财务审核", "日期：　　年　月　日")
        for i, lab in enumerate(labels):
            x = _M + i * seg
            doc.line(lay.page, x, lay.y, x + seg - 18, lay.y, 0.7,
                     (0.58, 0.64, 0.72))
            doc.text(lay.page, x, lay.y + 11, 8.5, lab, _COLOR_GRAY)
        lay.y += 18

        # ---- 原件 PDF 页级合并 + 图片附件嵌入 ----
        state = {"bytes": 0, "pages": 0, "cache": {}}
        skipped, merged_files, merged_pages = [], 0, 0
        attach_index = []                              # (名称, 起始页, 结束页)
        for g in groups:
            for x in g["items"]:
                p = x.get("path") or ""
                lower = str(p).lower()
                name = x.get("name") or invoice._basename(p)
                if lower.endswith(".pdf"):
                    try:
                        if not os.path.isfile(p):
                            skipped.append("%s（文件不存在）" % name)
                            continue
                        size = os.path.getsize(p)
                        if size > MAX_SRC_PDF_BYTES:
                            skipped.append("%s（文件过大，未合并）" % name)
                            continue
                        with open(p, "rb") as f:
                            raw = f.read()
                        src = _PdfSource(raw)
                        if src.encrypted:
                            skipped.append("%s（加密 PDF，未合并）" % name)
                            continue
                        before = len(doc.pages)
                        for page, chain in src.pages()[:MAX_PAGES_PER_FILE]:
                            if not doc.import_page(src, chain, state):
                                break
                        took = len(doc.pages) - before
                        if took:
                            merged_files += 1
                            merged_pages += took
                            attach_index.append((name, before + 1,
                                                 len(doc.pages), "PDF"))
                        else:
                            skipped.append("%s（未解析出可合并页）" % name)
                    except Exception:
                        skipped.append("%s（解析失败，未合并）" % name)
                elif os.path.splitext(lower)[1] in _IMG_EXTS:
                    before = len(doc.pages)
                    err = add_image_page(doc, p, state)
                    if err:
                        skipped.append("%s（%s）" % (name, err))
                    else:
                        attach_index.append((name, before + 1,
                                             len(doc.pages), "图片"))
                elif os.path.splitext(lower)[1] in _IMG_UNSUPPORTED:
                    skipped.append("%s（不支持的图片格式，未并入）" % name)
                else:
                    continue
                if state.get("stop"):
                    skipped.append(state["stop"])
                    break
            if state.get("stop"):
                break
        if merged_files:
            lay.need(26)
            lay.para("原件合并：%d 份 PDF 共 %d 页已并入本文件。" % (
                merged_files, merged_pages), size=8.5, color=_COLOR_GRAY,
                leading=12)
        if skipped:
            lay.need(24)
            lay.para("以下原件未自动并入，已原样放入报销包：" + "；".join(skipped),
                     size=8.5, color=_COLOR_GRAY, leading=12, max_lines=6)
        if attach_index:
            idx_lay = _Layout(doc)                     # 末尾附件清单页（含页码索引）
            idx_lay.para("附件清单", size=13, color=_COLOR_TITLE, leading=19)
            idx_lay.para("以下附件已并入本文件，页码为页脚所示页码；未并入的原件见前文说明。",
                         size=8.5, color=_COLOR_GRAY, leading=12)
            idx_lay.gap(4)
            rows = [[str(i), nm, ("第 %d–%d 页" % (s, e)) if e > s else "第 %d 页" % s]
                    for i, (nm, s, e, _tp) in enumerate(attach_index, 1)]
            _draw_table(doc, idx_lay, _ATT_HEADS, rows, _ATT_RATIOS)
        for i, p in enumerate(doc.pages):
            doc.set_footer(p, _FOOT_LABEL)
        data = doc.build()
        return {"ok": True, "data": data, "pages": len(doc.pages),
                "merged_files": merged_files, "merged_pages": merged_pages,
                "skipped": skipped, "attachments": attach_index, "error": ""}
    except Exception as e:                          # 解析/排版任一异常都整体降级
        return {"ok": False, "data": None, "pages": 0, "merged_files": 0,
                "merged_pages": 0, "skipped": [],
                "error": "报销汇总 PDF 生成失败：%s" % (str(e) or e.__class__.__name__)}


def _clean_title(title):
    return str(title or "").strip().replace("\r", " ").replace("\n", " ")[:60]


def pack_pdf_extra(records, title="", event="", exceptions=None,
                   submission=None):
    """报销包附加项入口：返回 (文件名或 None, PDF 字节或 None, 降级原因)。"""
    r = build_reimburse_pdf(records, title=title, event=event,
                            exceptions=exceptions, submission=submission)
    if r.get("ok") and r.get("data"):
        return "报销汇总.pdf", r["data"], ""
    return None, None, r.get("error") or "报销汇总 PDF 生成失败"
