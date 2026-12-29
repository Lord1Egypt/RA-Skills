# -*- coding: utf-8 -*-
"""财务单据结构化识别与台账计算（v2.7 起，纯标准库，零依赖）。

设计：
  - 本模块只做「纯文本 → 结构化字段」的计算，不导入 wechat_manager，
    文本提取由调用方以 extractor(path) -> (text, source) 回调注入，避免循环依赖。
  - 中文大写金额转换、小写金额、开票日期、发票号码、购销方、发票类型全部
    用正则 + 校验实现；同时给出置信度与「需人工核对」标记。
  - 大小写金额同时命中时做一致性校验：一致加分、冲突减分并标记。
  - v2.11 起扩展单据类型（发票 / 银行回单 / 合同 / 对账单 / 报销附件）与
    业务键（biz_key），沿用同一套金额/日期/单位提取与保守判定原则。

对外接口：
  normalize_text(text)        归一化 OCR 文本（全角转半角、去汉字间空格）
  cn_amount_to_float(s)       中文大写金额 → float
  analyze(text, name="")      结构化识别，返回 dict
  scan_files(paths, extractor) 批量扫描，返回 record 列表
  to_csv(records)             records → CSV 文本（utf-8-sig 友好）
  ledger(records)             台账：业务键查重、按月/购销方/状态汇总
  to_ledger_csv(records)      台账 CSV（带状态/查重/备注，公式注入转义）
  pack_basename(title, month) 报销包文件名清洗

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

# v2.11 财务单据类型：优先级从高到低，标题 + 必提字段双命中才判定，宁可漏报不误报
DOC_TYPES = ("invoice", "receipt", "contract", "statement", "reimbursement", "other")
DOC_TYPE_ZH = {"invoice": "发票", "receipt": "银行回单", "contract": "合同",
               "statement": "对账单", "reimbursement": "报销附件", "other": "其他"}
_DOC_DIR = {"receipt": "财务/银行回单", "contract": "财务/合同",
            "statement": "财务/对账单", "reimbursement": "财务/报销附件"}

_RECEIPT_TITLE = ("电子回单", "银行回单", "回单", "bank receipt")
_RECEIPT_FIELDS = ("流水号", "交易流水", "回单编号", "凭证号",
                   "付款方", "收款方", "付款人", "收款人", "payer", "payee")
_CONTRACT_TITLE = ("合同", "协议", "contract", "agreement")
_CONTRACT_FIELDS = ("合同编号", "协议编号", "合同号", "甲方", "乙方",
                    "签署日期", "签订日期", "签约方", "party")
_STATEMENT_TITLE = ("对账单", "结算单", "对帐单", "statement")
_STATEMENT_FIELDS = ("往来单位", "账期", "结算周期", "期间", "客户名称",
                     "供应商", "结算金额", "结算期间")
_REIMB_TITLE = ("报销", "费用报销", "差旅费", "expense")

# 发票强特征：合同/回单正文可能顺带提「发票」，只有命中票面强特征才保持发票判定
_STRONG_INVOICE = ("发票号码", "价税合计", "电子发票", "开票日期",
                   "增值税专用", "增值税普通", "纳税人识别号")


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
    """购销方 / 往来单位 / 签约方名称：标签后 名称:xxx、同行公司名或紧跟一行。"""
    org = r"[^\n\r：:，,；;]{2,40}(?:公司|厂|店|中心|社|银行|行|部|个体户)"
    for label in labels:
        m = re.search(label + r"[^\n]{0,12}?", text)
        if not m:
            continue
        tail = text[m.end(): m.end() + 120]
        nm = re.search(r"名\s*称\s*[:：]?\s*([^\n\r，,；;]{2,40})", tail)
        if nm:
            return nm.group(1).strip(" :：")
        inline = re.match(r"\s*[:：]?\s*(" + org + r")", tail)
        if inline:
            return inline.group(1).strip()
        line = re.search(r"\n\s*(" + org + r")", tail)
        if line:
            return line.group(1).strip()
    return ""


def _extract_labeled(text, patterns, maxlen=48):
    """按标签顺序提取业务编号 / 税额 / 期间等字段，首个非空命中即返回。"""
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            v = m.group(1).strip(" :：\t\r\n,，;；|")
            if v:
                return v[:maxlen]
    return ""


def _detect_doc_type(text, name, is_inv, number):
    """判定单据类型：发票优先；非发票按标题 + 字段双命中保守识别。"""
    if is_inv and (number or any(k in text for k in _STRONG_INVOICE)):
        return "invoice"
    low = text.lower()
    head = ((name or "") + "\n" + text[:400]).lower()
    has_strong_inv = bool(number) or any(k in text for k in _STRONG_INVOICE)
    # 标题明确是合同/回单/对账单，且没有票面强特征时，不被正文里的「发票」字样带偏
    if not has_strong_inv:
        if any(k in head for k in _RECEIPT_TITLE) and any(k in low for k in _RECEIPT_FIELDS):
            return "receipt"
        if any(k in head for k in _CONTRACT_TITLE) and any(k in low for k in _CONTRACT_FIELDS):
            return "contract"
        if any(k in head for k in _STATEMENT_TITLE) and any(k in low for k in _STATEMENT_FIELDS):
            return "statement"
    if is_inv:
        return "invoice"
    nlow = (name or "").lower()
    if any(k in nlow for k in _REIMB_TITLE) or "费用报销单" in text or "报销单" in text:
        return "reimbursement"
    return "invoice" if is_inv else "other"


def _doc_fields(doc_type, t):
    """按单据类型提取必提业务字段，返回 (biz_fields, biz_key, biz_number)。"""
    f = {"tax": "", "serial": "", "contract_no": "", "party": "",
         "period": "", "payer": "", "payee": ""}
    if doc_type == "invoice":
        f["tax"] = _extract_labeled(
            t, (r"(?:税额|增值税额)\s*[:：]?\s*[￥¥]?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",))
        return f, "", ""
    if doc_type == "receipt":
        f["serial"] = _extract_labeled(
            t, (r"(?:交易流水号|银行流水号|流水号|回单编号|凭证号)\s*[:：]?\s*([A-Za-z0-9\-]{6,40})",))
        f["payer"] = _extract_party(t, ("付款方", "付款人", "汇款人"))
        f["payee"] = _extract_party(t, ("收款方", "收款人", "收款单位"))
        f["party"] = f["payer"] or f["payee"]
        return f, "", f["serial"]
    if doc_type == "contract":
        f["contract_no"] = _extract_labeled(
            t, (r"(?:合同编号|协议编号|合同号)\s*[:：]?\s*([A-Za-z0-9\-_（）()]{4,40})",))
        f["party"] = _extract_party(t, ("甲方", "乙方", "签约方", "发包人", "承包人"))
        return f, "", f["contract_no"]
    if doc_type == "statement":
        f["party"] = _extract_party(t, ("往来单位", "客户名称", "供应商", "结算对象"))
        f["period"] = _extract_labeled(
            t, (r"(?:账期|结算周期|结算期间|所属期间|期间)\s*[:：]?\s*"
                r"((?:20\d{2}[-/年.]\d{1,2}(?:[-/月.]\d{1,2}日?)?)"
                r"(?:\s*(?:至|~|-)\s*20\d{2}[-/年.]\d{1,2}(?:[-/月.]\d{1,2}日?)?)?)",))
        return f, "", (f["party"] + (" " + f["period"] if f["period"] else "")).strip()
    return f, "", ""


def _biz_key(doc_type, number, amount, date, fields):
    """业务键只用于「疑似重复」提示，不阻断归档、不自动合并业务归属。"""
    if doc_type == "invoice":
        n = normalize_number(number)
        return "invoice:" + n if 8 <= len(n) <= 20 else ""
    if doc_type == "receipt":
        s = normalize_number(fields.get("serial"))
        return "receipt:%s|%s|%s" % (s, amount, date) if len(s) >= 6 else ""
    if doc_type == "contract":
        c = re.sub(r"\s+", "", fields.get("contract_no") or "")
        if len(c) >= 4:
            return "contract:" + c + ("|" + fields["party"] if fields.get("party") else "")
    if doc_type == "statement" and fields.get("party") and fields.get("period"):
        return "statement:%s|%s" % (fields["party"], re.sub(r"\s+", "", fields["period"]))
    return ""


def _suggest_dir(doc_type, date, name=""):
    if doc_type == "invoice":
        return ("财务/发票/" + date[:7]) if date else "财务/发票/未标注日期"
    base = _DOC_DIR.get(doc_type, "")
    if not base:
        return ""
    if doc_type == "contract":
        return base + "/" + (name or "未标注客户")
    return base + "/" + ((date or "")[:7] or "未标注日期")


_DOC_REQUIRED = {
    "receipt": ("serial", "payer", "payee", "date"),
    "contract": ("contract_no", "party"),
    "statement": ("party", "period"),
    "reimbursement": (),
}


def _missing_doc_fields(doc_type, fields, amount, date):
    vals = dict(fields or {})
    vals["amount"] = amount
    vals["date"] = date
    keys = _DOC_REQUIRED.get(doc_type, ())
    if doc_type in ("receipt", "statement", "reimbursement"):
        keys = keys + ("amount",)
    return [k for k in keys if not vals.get(k)]


def analyze(text, name=""):
    """结构化识别财务单据。返回字段与置信度，纯计算无副作用。"""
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

    doc_type = _detect_doc_type(t, name, is_inv, number)
    if doc_type != "invoice":
        is_inv = False
    fields, _, biz_number = _doc_fields(doc_type, t)
    if doc_type == "invoice":
        biz_number = number
    biz_key = _biz_key(doc_type, number, amount, date, fields)

    warnings = []
    if consistent is False:
        warnings.append("amount_mismatch")
    if not is_inv:
        warnings.append("not_invoice")
    if amount is None:
        warnings.append("no_amount")

    needs_review = (conf < 60) or (consistent is False) or (amount is None)
    if doc_type == "invoice":
        if not (number and amount is not None and (seller or buyer)):
            warnings.append("missing_fields")
            needs_review = True
    elif doc_type in ("receipt", "contract", "statement", "reimbursement"):
        warnings = [w for w in warnings if w != "not_invoice"]
        missing = _missing_doc_fields(doc_type, fields, amount, date)
        if missing:
            warnings.append("missing_fields")
        conf = min(95, conf + 15 + (25 if not missing else 0))
        needs_review = bool(missing) or conf < 60 or (consistent is False)

    return {
        "name": name or "",
        "is_invoice": is_inv,
        "doc_type": doc_type,
        "biz_key": biz_key,
        "biz_number": biz_number,
        "biz_fields": fields,
        "confidence": conf,
        "needs_review": needs_review,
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
        "suggest_dir": _suggest_dir(doc_type, date, name),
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
        if rec["doc_type"] != "other" or rec["is_invoice"] or rec["amount"] is not None:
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


def _doc_type_of(rec):
    dt = rec.get("doc_type")
    if dt in DOC_TYPES:
        return dt
    return "invoice" if rec.get("is_invoice", True) else "other"


def _biz_fields_of(rec):
    f = rec.get("biz_fields")
    return f if isinstance(f, dict) else {}


def _biz_key_of(rec):
    bk = rec.get("biz_key")
    if isinstance(bk, str) and bk:
        return bk
    n = normalize_number(rec.get("number"))
    return "invoice:" + n if 8 <= len(n) <= 20 else ""


def to_csv(records):
    """records → CSV 文本（带 BOM 头便于 Excel 打开）。前 14 列保持历史兼容。"""
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["文件名", "是否发票", "金额", "开票日期", "发票号码", "发票代码",
                "销售方", "购买方", "发票类型", "置信度", "需人工核对",
                "建议归档", "来源类型", "路径",
                "单据类型", "业务键", "业务编号", "税额", "流水号",
                "合同号", "往来单位", "期间", "撤销状态"])
    for r in records or []:
        f = _biz_fields_of(r)
        w.writerow([_csv_safe(v) for v in (
            r.get("name", ""), "是" if r.get("is_invoice") else "否",
            "" if r.get("amount") is None else r.get("amount"),
            r.get("date", ""), r.get("number", ""), r.get("code", ""),
            r.get("seller", ""), r.get("buyer", ""), r.get("type", ""),
            r.get("confidence", 0), "是" if r.get("needs_review") else "否",
            r.get("suggest_dir", ""), r.get("source", ""), r.get("path", ""),
            DOC_TYPE_ZH.get(_doc_type_of(r), ""), _biz_key_of(r),
            r.get("biz_number", ""),
            f.get("tax", ""), f.get("serial", ""), f.get("contract_no", ""),
            f.get("party", ""), f.get("period", ""),
            "已撤销" if r.get("undone") else "",
        )])
    return "\ufeff" + buf.getvalue()


# ---------------- v2.10 发票台账：号码查重、汇总与报销包辅助 ----------------
LEDGER_STATUSES = ("pending", "submitted", "reimbursed", "excluded")
STATUS_ZH = {"pending": "待报销", "submitted": "已提交",
             "reimbursed": "已报销", "excluded": "不报销"}


def normalize_number(value):
    """发票号码归一化（去空格/连字符、全角数字转半角），仅用于查重。"""
    s = str(value or "").strip()
    if not s:
        return ""
    trans = {i: i - 0xFEE0 for i in range(0xFF10, 0xFF1A)}
    try:
        s = s.translate(trans)
    except Exception:
        pass
    return re.sub(r"[\s\-]", "", s)


def _amount_of(rec):
    v = rec.get("amount")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return round(float(v), 2) if v > 0 else 0.0
    try:
        f = float(str(v).replace(",", "").strip())
        return round(f, 2) if f > 0 else 0.0
    except Exception:
        return 0.0


def _month_of(rec):
    d = str(rec.get("date") or "").strip()
    return d[:7] if re.match(r"^\d{4}-\d{2}", d) else "未标注日期"


def ledger(records):
    """生成财务单据台账视图：业务键查重 + 按月/购销方/状态汇总。纯计算无副作用。

    发票按 8~20 位有效发票号码、回单按流水号+金额+日期、合同按合同号+签约方、
    对账单按往来单位+期间生成 biz_key；同键组内按置信度、需人工核对、路径排序，
    第一条为「正本」，其余标 dup_of 指向正本。重复只提示不阻断归档，
    不自动合并业务归属。已撤销归档的记录保留在项目列表，但不参与查重分组、
    不当作正本，也排除出台账与重复统计。
    """
    items = []
    for rec in records or []:
        if not isinstance(rec, dict):
            continue
        x = dict(rec)
        x["status"] = x.get("status") if x.get("status") in LEDGER_STATUSES else "pending"
        x["note"] = str(x.get("note") or "")
        x["month"] = _month_of(x)
        x["dup_of"] = ""
        x["undone"] = bool(x.get("undone"))
        x["doc_type"] = _doc_type_of(x)
        x["biz_fields"] = _biz_fields_of(x)
        x["biz_key"] = _biz_key_of(x)
        x["biz_number"] = str(x.get("biz_number") or x.get("number") or "")
        items.append(x)

    key_of = lambda x: x.get("path") or ("#%d" % id(x))
    groups = {}
    for x in items:
        # 撤销记录不参与查重/正本选择，避免有效单据被误标重复而排除出金额统计
        if x["biz_key"] and not x["undone"]:
            groups.setdefault(x["biz_key"], []).append(x)

    duplicates = []
    for bkey, grp in groups.items():
        if len(grp) < 2:
            continue
        grp.sort(key=lambda x: (-(int(x.get("confidence") or 0)),
                                bool(x.get("needs_review")),
                                str(x.get("path") or "")))
        primary = grp[0]
        pkey = key_of(primary)
        for x in grp[1:]:
            x["dup_of"] = pkey
        amounts = [_amount_of(x) for x in grp]
        duplicates.append({
            "biz_key": bkey,
            "doc_type": primary["doc_type"],
            "number": normalize_number(primary.get("number"))
                      or bkey.split(":", 1)[-1],
            "count": len(grp),
            "amount": max(amounts),
            "waste": round(sum(amounts[1:]), 2),
            "paths": [x.get("path", "") for x in grp],
            "names": [x.get("name", "") for x in grp],
        })
    duplicates.sort(key=lambda d: (-d["waste"], -d["count"]))

    by_month, by_seller, by_status = {}, {}, {}
    for s in LEDGER_STATUSES:
        by_status[s] = {"count": 0, "amount": 0.0}
    total = reimbursable = 0.0
    reimbursable_count = review_count = dup_count = dup_waste = 0
    for x in items:
        if x["undone"]:
            continue
        amt = _amount_of(x)
        is_dup = bool(x.get("dup_of"))
        if is_dup:
            dup_count += 1
            dup_waste += amt
        if x.get("needs_review") and not is_dup:
            review_count += 1
        by_status[x["status"]]["count"] += 1
        if is_dup or x["status"] == "excluded":
            continue
        by_status[x["status"]]["amount"] = round(by_status[x["status"]]["amount"] + amt, 2)
        total = round(total + amt, 2)
        m = by_month.setdefault(x["month"], {"month": x["month"], "count": 0, "amount": 0.0})
        m["count"] += 1
        m["amount"] = round(m["amount"] + amt, 2)
        seller = str(x.get("seller") or "").strip() or "未标注销售方"
        s = by_seller.setdefault(seller, {"seller": seller, "count": 0, "amount": 0.0})
        s["count"] += 1
        s["amount"] = round(s["amount"] + amt, 2)
        if x["status"] == "pending" and amt > 0:
            reimbursable = round(reimbursable + amt, 2)
            reimbursable_count += 1

    for d in by_status.values():
        d["amount"] = round(d["amount"], 2)
    return {
        "items": items,
        "count": len(items),
        "total_amount": total,
        "reimbursable_count": reimbursable_count,
        "reimbursable_amount": reimbursable,
        "review_count": review_count,
        "dup_count": dup_count,
        "dup_waste": round(dup_waste, 2),
        "duplicates": duplicates,
        "by_month": sorted(by_month.values(), key=lambda m: m["month"], reverse=True),
        "by_seller": sorted(by_seller.values(), key=lambda s: (-s["amount"], s["seller"])),
        "by_status": by_status,
    }


def to_ledger_csv(records):
    """台账 CSV：前 14 列保持历史兼容，尾部追加财务包规范字段。

    追加字段覆盖 PRD 附录 B 第 7 条：时间、源路径、归档路径、doc_type、
    biz_key、往来单位、期间、置信度、归档方式，以及单据业务字段与撤销状态。
    """
    import csv
    import io
    data = ledger(records)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["文件名", "金额", "开票日期", "月份", "发票号码", "销售方", "购买方",
                "发票类型", "状态", "查重", "需人工核对", "备注", "建议归档", "路径",
                "时间", "源路径", "归档路径", "doc_type", "biz_key", "往来单位",
                "期间", "置信度", "归档方式", "单据类型", "业务编号", "税额",
                "流水号", "合同号", "撤销状态"])
    for r in data["items"]:
        f = r["biz_fields"]
        w.writerow([_csv_safe(v) for v in (
            r.get("name", ""),
            "" if r.get("amount") is None else r.get("amount"),
            r.get("date", ""), r.get("month", ""), r.get("number", ""),
            r.get("seller", ""), r.get("buyer", ""), r.get("type", ""),
            STATUS_ZH.get(r["status"], r["status"]),
            "重复" if r.get("dup_of") else "",
            "是" if r.get("needs_review") else "否",
            r.get("note", ""), r.get("suggest_dir", ""), r.get("path", ""),
            r.get("scanned_at", ""), r.get("src", ""), r.get("path", ""),
            r["doc_type"], r["biz_key"],
            f.get("party", "") or r.get("seller", ""), f.get("period", ""),
            r.get("confidence", 0), "复制", DOC_TYPE_ZH.get(r["doc_type"], ""),
            r.get("biz_number", ""), f.get("tax", ""), f.get("serial", ""),
            f.get("contract_no", ""), "已撤销" if r["undone"] else "",
        )])
    return "\ufeff" + buf.getvalue()


def pack_basename(title="", month=""):
    """生成报销包基础名（不含扩展名），清洗路径穿越与非法字符。"""
    parts = []
    for seg in (title, month):
        s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", str(seg or "")).strip(" .")
        if s and s not in (".", ".."):
            parts.append(s)
    if not parts:
        parts = ["报销包"]
    return "-".join(parts)
