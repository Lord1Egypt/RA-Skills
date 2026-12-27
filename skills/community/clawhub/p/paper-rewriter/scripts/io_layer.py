# -*- coding: utf-8 -*-
"""io_layer — 读取/转码/PDF 直读层（v5.58.0 重构三期·拆分二期）。

职责单一：文本读取（read_text/read_text_ex，重试/上限/多编码/乱码拒收）、
非 UTF-8 转码通道（_transcode_sane 家族）、PDF 直读（_extract_pdf 家族+置信
门）。hxt_core 保留同名薄再导出——api 契约零变化。依赖仅 errors（无反向依赖）。
"""
import os
import re
import sys
import time
import zlib

from docx_layer import _extract_docx  # read_text 按扩展名路由 docx（io→docx 单向）

def read_text(path, max_mb=50.0, retries=2):
    """共享文本读取（v1.8.0 加重试）：三重守卫 + 重试退避。

    只读调用方显式指定的路径；本工具不访问网络、不读其他位置。
    """
    last_err = None
    for attempt in range(1 + max(0, retries)):
        try:
            return _read_text_impl(path, max_mb)
        except OSError as e:
            last_err = e
            if attempt < retries:
                time.sleep(0.1 * (attempt + 1))
    raise last_err


def _read_text_impl(path, max_mb):
    size = os.path.getsize(path)
    if size > max_mb * 1024 * 1024:
        raise ValueError(
            "文件 %.1fMB 超过 %.0fMB 上限（约为常规论文数十倍体量）——"
            "扫描路径支持任意大小自动分块，此上限仅为内存保护；确需处理请拆分文件"
            % (size / 1048576.0, max_mb))
    if path.lower().endswith(".docx"):
        return _extract_docx(path)
    if path.lower().endswith(".pdf"):
        return _extract_pdf(path)
    global _last_encoding
    _last_encoding = None  # 每次读入清位（v4.0.0 评测 P2：防跨文件泄漏到下一次 read_text_ex）
    with open(path, "rb") as f:
        data = f.read()
    # 编码自适应（v4.0.0：极端编码场景此前依赖外部工具导出，本版起包内直读）：
    # UTF-16 BOM 判定最前（UTF-16 的交错 NUL 是合法编码而非二进制特征）→
    # UTF-8 严格解码 → 二进制 NUL 拒收 → GB18030（GBK/GB2312 超集）严格解码+卫生
    # 检查——中文 Windows 记事本/旧导出的 GBK 文件直接透明转码，不再要求用户
    # 手工「另存为 UTF-8」。转码是显式标注的（stderr 提示 + read_text_ex meta），
    # 不做静默改写。全部失败才走旧拒收路径。
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            text = data.decode("utf-16")
            if _transcode_sane(text):  # 卫生检查同款：垃圾字节解码成控制字符=拒绝
                _note_encoding("UTF-16")
                return text
        except UnicodeDecodeError:
            pass
    try:
        text = data.decode("utf-8-sig")
        # NUL 是合法 UTF-8 码点——二进制判据必须作用在解码后的文本上
        # （v4.0.0 回归修复：原字节级 `0 in data` 会把 UTF-16 误杀，挪后别把二进制放进）
        if "\x00" in text:
            raise ValueError(
                "输入疑似二进制或损坏文件（无法作为可读文本打开）——常见原因：Word/网页"
                "「另存为」时格式选错（.doc/.rtf/.mht），或文件在传输中损坏。"
                "处置：Word 文档请直接用 .docx 输入（支持直读）；其他文件用文本编辑器"
                "打开并另存为 UTF-8 编码的 .txt")
        return text
    except UnicodeDecodeError:
        pass
    if 0 in data:
        raise ValueError(
            "输入疑似二进制或损坏文件（无法作为可读文本打开）——常见原因：Word/网页"
            "「另存为」时格式选错（.doc/.rtf/.mht），或文件在传输中损坏。"
            "处置：Word 文档请直接用 .docx 输入（支持直读）；其他文件用文本编辑器"
            "打开并另存为 UTF-8 编码的 .txt")
    _sample = data if len(data) <= 262144 else data[8192:262144]
    high = sum(1 for b in _sample if b >= 0x80)
    if high >= max(1, len(_sample)) * 0.02:
        try:
            text = data.decode("gb18030")  # GBK/GB2312 的超集，严格解码
        except (UnicodeDecodeError, ValueError):
            text = None
        if (text is not None and _transcode_sane(text)
                and _gbk_prose_signal(text)):
            _note_encoding("GBK/GB18030")
            return text
    text = data.decode("utf-8-sig", errors="replace")
    # replace 兜底里的少量 U+FFFD（v4.0.0 评测 P1-4：低密度 GBK/损坏尾部
    # 不足以拒收，但也不该静默）——标注后放行
    n_fffd = text.count(chr(0xFFFD))
    if 0 < n_fffd <= max(1, len(text)) * 0.02:
        try:
            sys.stderr.write(
                "[提示] 文件含 %d 处无法解码的字节（已用占位符标出）——"
                "常见于编码混杂或尾部损坏，建议核对占位符附近内容\n" % n_fffd)
        except Exception:
            pass
    # 乱码守卫：非 UTF-8 文本（GBK/UTF-16 等）解码后大量 U+FFFD，
    # 「垃圾进→干净出」是对信任判断工具最坏的失败态，必须拒绝
    if text.count(chr(0xFFFD)) / max(1, len(text)) > 0.02:
        raise ValueError(
            "输入文件不是 UTF-8/GBK/UTF-16 等可识别文本编码（解码后乱码过多）——"
            "继续处理会得到成片乱码。处置：确认文件是纯文本（Word 请用 .docx 直读），"
            "或用文本编辑器打开后「另存为」UTF-8 编码再试（Windows 记事本「另存为」"
            "对话框右下角可选编码）")
    return text


_GBK_PUNCT = "，。、；：！？「」『』（）《》\u201c\u201d\u2018\u2019"


def _gbk_prose_signal(text):
    """GBK 接受的行文信号（v4.0.0 审计 P1）：真实 GBK 中文几乎必含全角标点
    （，。等）；而「损坏 UTF-8 被误读成 GB18030」的 mojibake 恰好会把标点
    字节拆成怪 CJK——行文信号消失。无任何中文标点的 GB18030 严格解码结果
    不接受（宁可拒收给指引，不静默产出整篇 mojibake）。"""
    # 密度制：短文 1 个即可，长文按 1/500 递增（mojibake 实测标点数=0，
    # 真 GBK 行文几乎必有标点；中文测试。类短句只有 1 个标点也要放行）
    n_punct = sum(1 for ch in text if ch in _GBK_PUNCT)
    return n_punct >= max(1, len(text) // 500)


def _transcode_sane(text):
    """转码卫生检查（v4.0.0）：解码结果须像人读文本——常规文字（ASCII 可见/
    中文/中文标点/全角/日文/常用标点）占比 ≥70% 且控制字符（除 \t\n\r）
    占比 <1%。不满足=解码出来的是垃圾（如 \x00\x01 序列读成 U+0100 类怪
    字母），转码失败走旧拒收路径。"""
    sample = text[:20000] or text
    normal = bad = 0
    for ch in sample:
        o = ord(ch)
        if o < 32 and ch not in "\t\n\r":
            bad += 1
            continue
        if 0xE000 <= o <= 0xF8FF:
            # PUA 私有区（v4.0.0 审计 P1）：GBK 误转码损坏 UTF-8 的伴生怪字
            # ——乱码 CJK 本身落在 CJK 白名单内拦不住，PUA 是可靠的坏指纹
            bad += 1
            continue
        if (0x20 <= o <= 0x7E or 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF
                or 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF
                or 0x3040 <= o <= 0x30FF or 0x2000 <= o <= 0x206F
                or 0xA0 <= o <= 0xFF or o in (9, 10, 13)):
            normal += 1
    if not sample:
        return True
    # 两个比值同用 sample 口径（v4.0.0 评测 P1：normal 全文累计÷采样长会让
    # 大文件的 70% 检查失效）；控制字符率另按全文兜底
    bad_all = sum(1 for ch in text if ord(ch) < 32 and ch not in "\t\n\r")
    return normal / len(sample) >= 0.7 and bad_all / max(1, len(text)) < 0.01


_last_encoding = None  # v4.0.0：_read_text_impl 记录非 UTF-8 转码事件（read_text_ex 消费）


def _note_encoding(enc):
    """转码标注（v4.0.0）：stderr 提示（全部 CLI 经 _read_text_impl 可见）；
    记录到 _last_encoding 供 read_text_ex 带进 meta（结构化消费方）。"""
    global _last_encoding
    _last_encoding = enc
    try:
        sys.stderr.write(
            "[提示] 输入为 %s 编码，已自动转码处理——建议在编辑器中另存为 UTF-8，"
            "后续处理不再出现本提示\n" % enc)
    except Exception:
        pass


def read_text_ex(path, max_mb=50.0, retries=2):
    """read_text 的带元数据版（v2.8.0）：返回 (text, meta)。

    meta 对 .pdf 输入为 {"confidence": 高/中/低, "indicators": {…},
    "notes": [建议…]}——
    置信度由 _pdf_confidence 的四项启发指标合成，把「PDF 直读需人工复核」
    升级为「工具告诉你这次抽取有多可信」。其余格式 meta={}。"""
    global _last_encoding
    text = read_text(path, max_mb=max_mb, retries=retries)
    meta = {}
    if path.lower().endswith(".pdf"):
        meta = _pdf_confidence(
            text, had_tounicode=getattr(_extract_pdf, "last_tounicode", False))
    elif _last_encoding:
        meta = {"encoding": _last_encoding + "（已自动转码）"}
    _last_encoding = None
    return text, meta



_PDF_PROBE_WORDS = frozenset((
    "the of and to in a is that for it as was with be this are or by from not "
    "which we results method methods study analysis data table figure "
    "between using based group value time than these however their such can "
    "may has have been were more when two different case used shown show "
    "level change significant treatment patients model effect observed "
    "conclusion introduction discussion abstract keywords references et al"
).split())


# ── markdown 感知（v3.6.0，医学知识库场景：隔壁产出 .md 文档扫描假阳性根治）──
# 2026-10-14 实测：风湿免疫知识库 21 篇（27 万字符正文）原始分 26-100 全由

PDF_CONF_RANK = {"低": 0, "中": 1, "高": 2}

def pdf_confidence_ok(confidence, min_confidence):
    """--pdf-min-confidence 门闸（v3.3.0，stability 处方）：置信度低于阈值
    返回 False——调用方据此拒收（低=乱码形态/中=需抽查），提示导出 UTF-8。"""
    if not confidence or not min_confidence:
        return True
    return PDF_CONF_RANK.get(confidence, 0) >= PDF_CONF_RANK.get(min_confidence, 0)


class PdfGateRejected(ValueError):
    """PDF 置信度门闸拒收（v3.8.0）：确定性失败——批量模式据此跳过重试
    队列并计入熔断计数（同批 ≥3 个被拒=源头质量问题，输出批级警告）。"""


def pdf_gate_error(confidence, gate, notes=None):
    """PDF 置信度门闸统一报错（v3.7.0 收拢）：全部 4 处调用点共用一处文案，
    改文案只改这里。返回 PdfGateRejected（ValueError 子类，存量捕获兼容）。
    面向非技术用户说清「为什么拒收 + 该怎么办」；
    文案含「低于门闸」短语——离线测试按此锚点断言。"""
    msg = ("这份 PDF 的文字层质量低（抽取置信度 %s，低于门闸 %s）——直接抽取会得到"
           "乱码或缺字，低质量输入会连带破坏完整性守卫的可靠性，已拒收。"
           % (confidence, gate))
    act = ("处置：优先从原编辑器（Word/LaTeX/Overleaf）导出 UTF-8 纯文本；扫描件先做 "
           "OCR；确要继续可调低 --pdf-min-confidence（输出需人工复核）")
    if notes:
        msg += "（检测注记: %s）" % ("；".join(notes) or "无")
    return PdfGateRejected(msg + "——" + act)


def _pdf_confidence(text, had_tounicode=False):
    """PDF 抽取置信度自评（v2.8.0 四指标合成；v3.0.0 校准）。

    高：常用词命中率 >=25% 且控制字符率 <0.3% 且词均长 3-9；
    低：命中率 <8% 或控制字符率 >=2% 或词均长 >14（乱码典型形态）；
    其余中。置信度自评与门闸判定仍是启发式口径（v3.8.0 起缺省门=中，低置信默认拒收）。
    had_tounicode（v3.0.0）：源 PDF 含 ToUnicode CMap 时「高」封顶为「中」——
    嵌入字体子集存在字面替换风险，乱码探针无法发现语义级错映射。"""
    words = re.findall(r"[A-Za-z]+", text)
    n = len(words)
    if n < 30:
        return {"confidence": "低",
                "indicators": {"words": n},
                "notes": ["可抽取词过少（%d 个）——常见于扫描件/图片型或表格页，"
                          "请用 OCR 或导出 UTF-8 文本" % n]}
    hit = sum(1 for w in words if w.lower() in _PDF_PROBE_WORDS)
    hit_rate = hit / n
    ctrl = sum(1 for c in text if ord(c) < 32 and c not in "\n\t\r") / max(1, len(text))
    avg_len = sum(len(w) for w in words) / n
    indicators = {"words": n, "probe_hit_rate": round(hit_rate, 3),
                  "ctrl_rate": round(ctrl, 4), "avg_word_len": round(avg_len, 1)}
    notes = []
    if hit_rate >= 0.25 and ctrl < 0.003 and 3.0 <= avg_len <= 9.0:
        conf = "高"
        if had_tounicode:
            conf = "中"
            notes.append("源 PDF 含 ToUnicode CMap（嵌入字体）——字面抽取已过乱码"
                         "探针，但字体子集存在字面替换风险，建议抽查关键数字与术语")
    elif hit_rate < 0.08 or ctrl >= 0.02 or avg_len > 14.0:
        conf = "低"
        if avg_len > 14.0:
            notes.append("词均长 %.1f（正常 3-9）——断词/粘连形态，疑字符映射异常"
                         "——强烈建议导出 UTF-8 文本后重试" % avg_len)
        else:
            notes.append("常用词命中率仅 %.0f%%（控制字符 %.1f%%）——疑非英文文本"
                         "或字符映射异常——请人工抽查或导出 UTF-8 文本后重试"
                         % (hit_rate * 100, ctrl * 100))
    else:
        conf = "中"
        notes.append("抽取可用但建议抽查（命中率 %.0f%%/词均长 %.1f）——"
                     "可能存在断词或字符丢失" % (hit_rate * 100, avg_len))
    return {"confidence": conf, "indicators": indicators, "notes": notes}


def _pdf_literal_string(data, i):
    """从 data[i]=='(' 起字符级走查字面串（嵌套括号深度计数+全转义还原）。

    返回 (bytes 内容, 串后位置)。处理 \\n 行续接、\\(\\)\\\\、八进制、
    以及两位数字的未定义转义跳过。"""
    depth = 1
    out = bytearray()
    i += 1
    n = len(data)
    while i < n and depth > 0:
        c = data[i]
        if c == 0x5C:  # backslash
            if i + 1 >= n:
                break
            nxt = data[i + 1]
            if nxt == 0x0A:  # 行续接 \<LF>
                i += 2
                continue
            if nxt == 0x0D:
                i += 2
                if i < n and data[i] == 0x0A:
                    i += 1
                continue
            esc = {0x6E: 0x0A, 0x72: 0x0D, 0x74: 0x09, 0x62: 0x08, 0x66: 0x0C,
                   0x28: 0x28, 0x29: 0x29, 0x5C: 0x5C}
            if nxt in esc:
                out.append(esc[nxt])
                i += 2
                continue
            if 0x30 <= nxt <= 0x37:  # 八进制 \ooo
                j = i + 1
                val = 0
                k = 0
                while j < n and k < 3 and 0x30 <= data[j] <= 0x37:
                    val = val * 8 + (data[j] - 0x30)
                    j += 1
                    k += 1
                out.append(val & 0xFF)
                i = j
                continue
            i += 2  # \8 \9 未定义转义：PDF 规范=忽略反斜杠、字符保留
            out.append(nxt)
            continue
        if c == 0x28:  # 嵌套 (
            depth += 1
            out.append(c)
            i += 1
            continue
        if c == 0x29:  # )
            depth -= 1
            if depth == 0:
                return bytes(out), i + 1
            out.append(c)
            i += 1
            continue
        out.append(c)
        i += 1
    return bytes(out), i


def _pdf_at_operator(data, i, op):
    """判断 data[i:i+len(op)] 是否为内容流操作符（v2.2.0 无空格形态支持）。

    生成器常省略操作符前空格（`72 720Td`）。判定：前一字节是数字/空白
    （操作数收尾）且后一字节是空白/分隔符/串首。字面串与 hex 串内部已被
    状态机整串消费，不会走到这里。"""
    ln = len(op)
    if data[i:i + ln] != op:
        return False
    if i > 0 and data[i - 1:i] not in b" \t\r\n0123456789)]":
        return False
    nxt = data[i + ln:i + ln + 1]
    return nxt in (b"", b" ", b"\t", b"\r", b"\n", b"(", b"[", b"<", b"/")


def _pdf_walk_text(data):
    """走查内容流：抽字面串与 hex 串（跟随 Tj/'/"/TJ 或 TJ 数组内），
    操作符间插空格、BT/ET/T*/Td/TD 处插换行（v2.2.0 起含无空格形态）。"""
    out = []
    i = 0
    n = len(data)
    while i < n:
        c = data[i]
        if c == 0x28:  # ( 字面串
            s, j = _pdf_literal_string(data, i)
            if s.startswith(b"\xfe\xff"):
                # UTF-16BE 字符串（v2.2.0）：英文 PDF 的生成器有时用 UTF-16BE 存
                # 纯 ASCII 文本——解码后可用；含非 ASCII 视为嵌入字体信号，
                # 保留原字节交由下游控制字符/GBK 探针拦截。
                try:
                    dec = s[2:].decode("utf-16-be")
                    if dec.isascii():
                        s = dec.encode("ascii")
                except (UnicodeDecodeError, UnicodeEncodeError):
                    pass
            k = j
            while k < n and data[k:k+1].isspace():
                k += 1
            op2 = data[k:k+2]
            if op2[:2] in (b"Tj", b"' ", b'" ') or (n > k and data[k:k+1] in (b"'", b'"')):
                out.append(s)
                out.append(b" ")
                i = k + (1 if data[k:k+1] in (b"'", b'"') else 2)
                continue
            # TJ 数组内或紧随 ]：也收集（数组元素间插空格）
            out.append(s)
            out.append(b" ")
            i = j
            continue
        if c == 0x3C and data[i:i+2] != b"<<":  # < hex 串（非字典）
            j = data.find(b">", i)
            if j == -1:
                break
            hx = re.sub(rb"[^0-9A-Fa-f]", b"", data[i+1:j])
            if len(hx) % 2 == 1:
                hx += b"0"
            try:
                out.append(bytes.fromhex(hx.decode("ascii")))
                out.append(b" ")
            except Exception:
                pass
            i = j + 1
            continue
        if (data[i:i+2] in (b"BT", b"ET")
                or _pdf_at_operator(data, i, b"T*")
                or _pdf_at_operator(data, i, b"Td")
                or _pdf_at_operator(data, i, b"TD")):
            out.append(b"\n")
        i += 1
    return b"".join(out)


def _extract_pdf(path):
    """PDF 文本直读（v1.6.0 实验性，纯标准库，字符级状态机）。

    能力：未加密、FlateDecode/未压缩、文本型 PDF（v3.0.0 起含嵌字体/ToUnicode
    的英文 PDF——见下）。明确拒绝：加密 PDF；抽取结果乱码/控制字符超阈的 PDF
    （最坏失败态=乱码静默放行，后置三探针设防：控制字符率/GBK 回程/FFFD 占比）。
    ToUnicode CMap 不再硬拒（v3.0.0）：30 篇真实中文医学 PDF 对照实验——29 篇
    仍被控制字符探针拦下、1 篇解压预算拒绝（CID 编码文件对硬拒是冗余），而英文
    嵌字体 PDF 被硬拒纯属误伤——降级为置信度封顶信号（_extract_pdf.last_tounicode，
    read_text_ex 读取后把「高」封顶为「中」并注明建议抽查；校准正本
    references/pdf_confidence.md）。
    尽力探测可漏网：抽取结果请人工检查。"""
    import zlib
    with open(path, "rb") as f:
        raw = f.read()
    _extract_pdf.last_tounicode = b"/ToUnicode" in raw
    if not raw.startswith(b"%PDF"):
        raise ValueError("输入 .pdf 缺少 PDF 头——文件可能损坏或只是改了扩展名")
    if b"/Encrypt" in raw:
        raise ValueError("输入 PDF 受密码保护——请解除密码或导出为 UTF-8 文本")
    parts = []
    total_unc = 0  # v2.2.0 累计解压预算：单流 20MB + 全文 50MB，防多流炸弹
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", raw, re.S):
        comp = m.group(1).rstrip(b"\r\n")
        try:
            d = zlib.decompressobj()
            data = d.decompress(comp, 20 * 1024 * 1024 + 1)
            if d.unconsumed_tail:
                raise ValueError("PDF 内容流解压后超过 20MB 上限——请拆分或导出文本")
        except zlib.error:
            data = comp  # 未压缩内容流（合法 PDF）直接使用
        total_unc += len(data)
        if total_unc > 50 * 1024 * 1024:
            raise ValueError(
                "PDF 内容流累计解压超过 50MB 上限（与 read_text 的 50MB 文件上限"
                "同口径）——请拆分或导出为 UTF-8 文本")
        if b"Tj" not in data and b"TJ" not in data:
            continue
        parts.append(_pdf_walk_text(data))
    if not parts:
        raise ValueError(
            "PDF 中未找到可抽取的文本流（可能是扫描件/纯图片 PDF）——"
            "请用 OCR 或导出为 UTF-8 文本")
    text = "".join(p.decode("latin-1") for p in parts)
    # 乱码探针（最坏失败态=乱码静默放行）：控制字符率 + GBK 回程两道实闸；
    # FFFD 守卫对当前 latin-1 解码路径恒空，留作未来非 latin-1 解码扩展的兜底
    ctrl = sum(1 for c in text if ord(c) < 32 and c not in "\n\t\r")
    if ctrl / max(1, len(text)) > 0.005:
        raise ValueError(
            "PDF 抽取文本含大量控制字符（疑 CJK/嵌入字体编码）——"
            "请导出为 UTF-8 文本后重试")
    try:
        gbk = text.encode("latin-1", errors="strict").decode("gbk", errors="strict")
        cjk = sum(1 for ch in gbk if "\u4e00" <= ch <= "\u9fff")
        if cjk / max(1, len(gbk)) > 0.2:
            raise ValueError(
                "这份 PDF 抽出来的文本疑似中文嵌入字体编码错乱（GBK 回程探测命中 CJK）——"
                "直接使用会得到乱码。处置：从原编辑器导出 UTF-8 纯文本后重试")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    if text.count(chr(0xFFFD)) / max(1, len(text)) > 0.02:
        raise ValueError(
            "这份 PDF 的文字层抽出来大量乱码（嵌入字体缺映射的典型形态）——"
            "直接继续会污染守卫判定。处置：从原编辑器导出 UTF-8 纯文本，或先 OCR")
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


