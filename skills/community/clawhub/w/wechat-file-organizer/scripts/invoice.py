# -*- coding: utf-8 -*-
"""发票结构化识别与金额提取（v2.7，纯标准库，零依赖）。

设计：
  - 本模块只做「纯文本 → 结构化字段」的计算，不导入 wechat_manager，
    文本提取由调用方以 extractor(path) -> (text, source) 回调注入，避免循环依赖。
  - 中文大写金额转换、小写金额、开票日期、发票号码、购销方、发票类型全部
    用正则 + 校验实现；同时给出置信度与「需人工核对」标记。
  - 大小写金额同时命中时做一致性校验：一致加分、冲突减分并标记。

对外接口：
  normalize_text(text)        归一化 OCR 文本（全角转半角、去汉字间空格）
  cn_amount_to_float(s)       中文大写金额 → float
  analyze(text, name="")      结构化识别，返回 dict
  scan_files(paths, extractor) 批量扫描，返回 record 列表
  to_csv(records)             records → CSV 文本（utf-8-sig 友好）

安全：本模块不读写磁盘、不执行外部命令，输入纯文本，无副作用。
"""
import re
from datetime import datetime

# 中文大写数字与单位
_CN_DIGITS = {
    "零": 0, "〇": 0, "O": 0, "o": 0,
    "壹": 1, "一": 1, "贰": 2, "二": 2, "两": 2,
    "叁": 3, "三": 3, "肆": 4, "四": 4, "伍": 5, "五": 5,
    "陆": 6, "六": 6, "柒": 7, "七": 7, "捌": 8, "八": 8,
    "玖": 9, "九": 9,
}
_CN_UNITS = {"拾": 10, "十": 10, "佰": 100, "百": 100, "仟": 1000, "千": 1000}
_CN_SECTIONS = {"万": 10000, "亿": 100000000}

# 发票判定关键词（命中越多越可能是发票）
_INVOICE_HINTS = (
    "发票", "增值税", "专用发票", "普通发票", "电子发票", "电子普通发票",
    "价税合计", "纳税人识别号", "开票日期", "发票号码", "发票代码",
    "销售方", "购买方", "收款人", "复核", "开票人", "税率", "税额",
    "invoice", "tax invoice", "fapiao",
)
_TYPE_RULES = (
    ("电子发票（增值税专用发票）", ("电子发票（增值税专用发票）",)),
    ("电子普通发票", ("电子普通发票",)),
    ("增值税专用发票", ("专用发票", "增值税专用")),
    ("增值税普通发票", ("普通发票", "增值税普通")),
    ("电子发票", ("电子发票",)),
    ("增值税发票", ("增值税发票",)),
)


def normalize_text(text):
    """归一化 OCR 文本：全角转半角、去掉汉字间多余空格，便于正则匹配。"""
    s = text or ""
    # 全角数字/字母/常见标点 → 半角
    trans = {}
    for i in range(0xFF10, 0xFF1A):      # ０-９
        trans[i] = i - 0xFEE0
    for i in range(0xFF21, 0xFF3B):      # Ａ-Ｚ
        trans[i] = i - 0xFEE0
    for i in range(0xFF41, 0xFF5B):      # ａ-ｚ
        trans[i] = i - 0xFEE0
    trans[0xFFE5] = ord("￥")            # ￥ 保留全角货币符便于小写匹配
    try:
        s = s.translate(trans)
    except Exception:
        pass
    # Windows OCR 常把中文逐字用空格分开（只吃空格/制表，保留换行以分隔字段）
    s = re.sub(r"(?<=[\u4e00-\u9fff])[ \t]+(?=[\u4e00-\u9fff])", "", s)
    return s


def cn_amount_to_float(s):
    """中文大写金额 → float。支持 壹万伍仟元整 / 壹佰贰拾叁元肆角伍分 / 叁角伍分。"""
    if not s:
        return None
    s = str(s).strip().split("整")[0]
    # 必须至少含一个中文数字，否则视为无金额
    if not re.search(r"[零壹贰叁肆伍陆柒捌玖〇]", s):
        return None
    digits = {"零": 0, "〇": 0, "壹": 1, "贰": 2, "叁": 3, "肆": 4,
              "伍": 5, "陆": 6, "柒": 7, "捌": 8, "玖": 9}
    units = {"拾": 10, "佰": 100, "仟": 1000}
    sections = {"万": 10000, "亿": 100000000}
    # 拆分整数部分（元/圆之前）与角分部分
    m = re.search(r"(元|圆)", s)
    intpart = s[:m.start()] if m else s
    fracpart = s[m.end():] if m else ""
    # 若没有"元"字但出现"角/分"，则整数部分只取角之前的内容（可能为空）
    if not m:
        jm = re.search(r"([零壹贰叁肆伍陆柒捌玖])角", intpart)
        fm = re.search(r"([零壹贰叁肆伍陆柒捌玖])分", intpart)
        cuts = [x.start() for x in (jm, fm) if x]
        if cuts:
            cut = min(cuts)
            fracpart, intpart = intpart[cut:], intpart[:cut]
    total, section, num = 0, 0, 0
    for ch in intpart:
        if ch in digits:
            num = digits[ch]
        elif ch in units:
            section += (num if num else 1) * units[ch]
            num = 0
        elif ch in sections:
            section += num
            num = 0
            total += section * sections[ch]
            section = 0
    value = float(total + section + num)
    jm = re.search(r"([零壹贰叁肆伍陆柒捌玖])角", fracpart)
    fm = re.search(r"([零壹贰叁肆伍陆柒捌玖])分", fracpart)
    jiao = digits.get(jm.group(1), 0) if jm else 0
    fen = digits.get(fm.group(1), 0) if fm else 0
    if jiao or fen:
        value += jiao * 0.1 + fen * 0.01
    return round(value, 2)


_AMOUNT_NUM = r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)"


def _extract_amount_lower(text):
    """提取小写金额，返回 (float, 原文)。

    按优先级分模式匹配：价税合计/小写 > 货币符号 > 明细金额。
    不能把「金额」和「价税合计」放进同一个交替分支——发票明细行的
    「金额 ¥100.00」通常出现在「价税合计 ￥106.00」之前，会先被命中，
    导致取到明细金额而不是价税合计。支持无小数、1 位与 2 位小数。
    """
    patterns = (
        # 1) 价税合计（可能夹着「（大写）…（小写）」）后的金额
        r"(?:价税合计|价税总额)[^\n]{0,60}?" + _AMOUNT_NUM,
        # 2) 「小写」标签
        r"(?:小写金额|小写)\s*[)）]?\s*[:：]?\s*[￥¥]?\s*" + _AMOUNT_NUM,
        # 2.5) 含税金额/含税价（同义标签，必须排在「价税合计」「小写」之后：
        #      明细行里也可能出现「含税金额 ¥100.00」，不能抢在真正的价税合计前）
        r"(?:含税金额|含税价)\s*[:：]?\s*[￥¥]?\s*" + _AMOUNT_NUM,
        # 3) 合计 / 总计 字段（排除「价税合计」重复命中）
        r"(?:合计金额|金额合计|(?<!价税)合计|总计|总金额)\s*[:：]?\s*[￥¥]?\s*" + _AMOUNT_NUM,
        # 4) 带货币符号的金额
        r"[￥¥]\s*" + _AMOUNT_NUM,
        # 5) 兜底：明细「金额」字段（无货币符时要求带小数，避免误抓普通文本里的整数）
        r"金额(?:合计)?\s*[:：]?\s*([0-9][0-9,]*\.[0-9]{1,2})",
    )
    for pat in patterns:
        for m in re.finditer(pat, text):
            num = m.group(1).replace(",", "")
            try:
                val = float(num)
            except Exception:
                continue
            if val <= 0:
                continue
            raw = m.group(0).strip()
            i = m.start(1) - m.start(0)
            if i > 0 and raw[i - 1] in "￥¥":
                raw = raw[i - 1:]
            else:
                raw = raw[i:]
            return val, raw
    return None, ""


def _extract_amount_upper(text):
    """提取中文大写金额，返回 (float, 原文)。"""
    for m in re.finditer(r"(?:人民币|大写)?\s*"
                         r"([零壹贰叁肆伍陆柒捌玖〇拾佰仟万亿]{2,}[元圆]?"
                         r"(?:[零壹贰叁肆伍陆柒捌玖]角)?(?:[零壹贰叁肆伍陆柒捌玖]分)?整?)",
                         text):
        raw = m.group(1)
        val = cn_amount_to_float(raw)
        if val and val > 0:
            return val, raw
    return None, ""


def _valid_date(y, mo, d):
    try:
        datetime(int(y), int(mo), int(d))
        return True
    except Exception:
        return False


def _extract_date(text):
    """开票日期 → YYYY-MM-DD，兼容中文与多种分隔符。"""
    cn_num = {"零": 0, "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4,
              "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
    # 阿拉伯数字：2026年12月16日 / 2026-12-16 / 2026/12/16 / 2026.12.16
    for m in re.finditer(r"(20\d{2})\s*[年\-/\.]\s*(\d{1,2})\s*[月\-/\.]\s*(\d{1,2})\s*日?", text):
        y, mo, d = m.group(1), m.group(2), m.group(3)
        if _valid_date(y, mo, d):
            return "%s-%02d-%02d" % (y, int(mo), int(d))
    # 纯中文：二〇二六年十二月十六日
    def cn2int(s):
        if s in cn_num:
            return cn_num[s]
        if "十" in s:
            a, _, b = s.partition("十")
            return (cn_num.get(a, 1) if a else 1) * 10 + (cn_num.get(b, 0) if b else 0)
        return cn_num.get(s, 0)
    m = re.search(r"([二两〇零一二三四五六七八九]{4})年"
                  r"([一二三四五六七八九十]{1,3})月"
                  r"([一二三四五六七八九十]{1,3})日", text)
    if m:
        y = "".join(str(cn_num.get(c, 0)) for c in m.group(1))
        mo, d = cn2int(m.group(2)), cn2int(m.group(3))
        if _valid_date(y, mo, d):
            return "%s-%02d-%02d" % (y, mo, d)
    return ""


def _extract_party(text, labels):
    """购销方名称：标签后 名称:xxx 或紧跟的一行。"""
    for label in labels:
        m = re.search(label + r"[^\n]{0,12}?", text)
        if not m:
            continue
        tail = text[m.end(): m.end() + 120]
        nm = re.search(r"名\s*称\s*[:：]?\s*([^\n\r，,；;]{2,40})", tail)
        if nm:
            return nm.group(1).strip(" :：")
        line = re.search(r"\n\s*([^\n\r：:]{2,40}(?:公司|厂|店|中心|社|行|部|个体户))", tail)
        if line:
            return line.group(1).strip()
    return ""


def analyze(text, name=""):
    """结构化识别发票。返回字段与置信度，纯计算无副作用。"""
    raw = text or ""
    t = normalize_text(raw)
    hints = sum(1 for h in _INVOICE_HINTS if h in t.lower())
    is_inv = hints >= 2

    amt_low, low_raw = _extract_amount_lower(t)
    amt_up, up_raw = _extract_amount_upper(t)
    amount = amt_low if amt_low is not None else amt_up
    consistent = None
    if amt_low is not None and amt_up is not None:
        consistent = abs(amt_low - amt_up) < 0.011

    date = _extract_date(t)
    # 发票号码：优先带标签；全电发票 20 位，旧票 8 位
    number = ""
    m = re.search(r"发票号码?\s*[:：]?\s*(\d{8,20})", t)
    if m:
        number = m.group(1)
    else:
        m = re.search(r"(?<!\d)(\d{20})(?!\d)", t)
        if m:
            number = m.group(1)
    code = ""
    mc = re.search(r"发票代码\s*[:：]?\s*(\d{10,12})", t)
    if mc:
        code = mc.group(1)
    seller = _extract_party(t, ("销售方", "销货方", "开票方", "seller"))
    buyer = _extract_party(t, ("购买方", "购货方", "付款方", "buyer"))
    invoice_type = ""
    for label, keys in _TYPE_RULES:
        if any(k in t for k in keys):
            invoice_type = label
            break

    # 置信度：关键词 + 关键字段加权，金额冲突显著减分
    conf = 0
    conf += min(40, hints * 8)
    if amount is not None:
        conf += 20
    if date:
        conf += 15
    if number:
        conf += 12
    if seller or buyer:
        conf += 8
    if invoice_type:
        conf += 5
    if consistent is True:
        conf += 10
    elif consistent is False:
        conf -= 20
    if not is_inv:
        conf = min(conf, 35)
    conf = max(0, min(100, int(conf)))

    warnings = []
    if consistent is False:
        warnings.append("amount_mismatch")
    if not is_inv:
        warnings.append("not_invoice")
    if amount is None:
        warnings.append("no_amount")

    return {
        "name": name or "",
        "is_invoice": is_inv,
        "confidence": conf,
        "needs_review": (conf < 60) or (consistent is False) or (amount is None),
        "amount": amount,
        "amount_lower": amt_low,
        "amount_upper": amt_up,
        "amount_raw": low_raw or up_raw,
        "amount_consistent": consistent,
        "date": date,
        "number": number,
        "code": code,
        "seller": seller,
        "buyer": buyer,
        "type": invoice_type,
        "warnings": warnings,
        "source": "",       # 由 scan_files 填充
        "path": "",         # 由 scan_files 填充
        "suggest_dir": ("财务/发票/" + date[:7]) if date else "财务/发票/未标注日期",
    }


def scan_files(paths, extractor, limit=2000, stats=None):
    """批量扫描：extractor(path) -> (text, source)。返回 record 列表（仅发票或疑似）。

    limit 限制的是「实际处理的文件数」而非命中结果的条数；超出部分跳过，
    并在 stats（可选 dict）里写入 total / processed / truncated，便于调用方提示。
    """
    uniq, seen = [], set()
    for p in paths or []:
        if not p or p in seen:
            continue
        seen.add(p)
        uniq.append(p)
    batch = uniq[:limit] if limit and limit > 0 else uniq
    if stats is not None:
        stats.update({"total": len(uniq), "processed": len(batch),
                      "truncated": len(uniq) > len(batch)})
    out = []
    for p in batch:
        try:
            text, source = extractor(p)
        except Exception:
            text, source = "", ""
        rec = analyze(text or "", "")
        # name 交给调用方按 path 填充更准确，这里用 basename 兜底
        rec["name"] = _basename(p)
        rec["path"] = p
        rec["source"] = source or ""
        if rec["is_invoice"] or rec["amount"] is not None:
            out.append(rec)
    return out


def _basename(p):
    return str(p).replace("\\", "/").rstrip("/").split("/")[-1]


def _csv_safe(v):
    """防止表格公式注入：第三方字段以 = + - @ 或制表/回车开头时加单引号转义。"""
    if not isinstance(v, str) or not v:
        return v
    stripped = v.lstrip(" \t\r\n\ufeff")
    if stripped[:1] in ("=", "+", "-", "@") or v[:1] in ("\t", "\r"):
        return "'" + v
    return v


def to_csv(records):
    """records → CSV 文本（带 BOM 头便于 Excel 打开）。"""
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["文件名", "是否发票", "金额", "开票日期", "发票号码", "发票代码",
                "销售方", "购买方", "发票类型", "置信度", "需人工核对",
                "建议归档", "来源类型", "路径"])
    for r in records or []:
        w.writerow([_csv_safe(v) for v in (
            r.get("name", ""), "是" if r.get("is_invoice") else "否",
            "" if r.get("amount") is None else r.get("amount"),
            r.get("date", ""), r.get("number", ""), r.get("code", ""),
            r.get("seller", ""), r.get("buyer", ""), r.get("type", ""),
            r.get("confidence", 0), "是" if r.get("needs_review") else "否",
            r.get("suggest_dir", ""), r.get("source", ""), r.get("path", ""),
        )])
    return "\ufeff" + buf.getvalue()
