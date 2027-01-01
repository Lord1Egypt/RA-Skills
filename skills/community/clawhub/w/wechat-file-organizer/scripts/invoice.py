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
  reimburse_groups(records, event) 报销事项分组与附单关联（显式优先，不猜测）
  to_print_html(records, title, event) A4 单文件打印页（浏览器打印为 PDF）
  to_xlsx(records, title, event) 标准库 OOXML 多 Sheet 对账表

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


SCANNED_PDF_MARK = "无文本层（扫描件）"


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
        # 扫描件 PDF：无文本层，静默失败变可解释结果——进台账待核对而非消失
        if source == "pdf" and SCANNED_PDF_MARK in text:
            rec["scanned"] = True
            rec["needs_review"] = True
        # name 交给调用方按 path 填充更准确，这里用 basename 兜底
        rec["name"] = _basename(p)
        rec["path"] = p
        rec["source"] = source or ""
        if rec.get("scanned") or rec["doc_type"] != "other" \
                or rec["is_invoice"] or rec["amount"] is not None:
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


# ---------------- v2.12.16: 报销事项分组 / 附单关联 / A4 打印页 / 多 Sheet 对账表 ----------------
_GROUP_LIMIT = 60
_XML_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _clean_group(s, limit=_GROUP_LIMIT):
    t = re.sub(r"\s+", " ", str(s or "")).strip(" .")
    if t in (".", ".."):
        return ""
    return t[:limit]


def _xml_safe(v):
    """OOXML inlineStr 文本安全化：控制字符剔除 + 公式注入转义 + XML 实体转义。"""
    t = _XML_ILLEGAL.sub("", "" if v is None else str(v))
    t = str(_csv_safe(t))
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;").replace("'", "&apos;"))


def _html_safe(v):
    import html
    t = _XML_ILLEGAL.sub("", "" if v is None else str(v))
    return html.escape(t, quote=True)


def _col_letter(n):
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _amount_num(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return 0.0


def reimburse_groups(records, event="", attach_mode="auto"):
    """按报销事项分组并标注附单关联。纯计算，不猜测业务归属。

    分组键优先级：
      1) 本次打包统一传入的 event（报销事项，覆盖全部包内单据）；
      2) 单据显式 group 字段（用户在台账中设置的事项名）；
      3) 回退为「月份 · 往来方」自动分组，并标记 auto=True 供界面说明。

    附单关联优先级：
      1) 单据显式 attach_to（目标条目的 path 或 biz_key，须能在同一批条目中唯一命中）；
      2) attach_mode != "manual" 时，同组内非发票类单据（银行回单/对账单/报销附件/合同/其他）
         作为「同事项随附」关联到组内主单据（置信度最高、金额最大的发票）；
      3) 其余为主单据，金额只合计主单据，附单金额不重复计入合计。
    """
    led = ledger(records)
    active = [x for x in led["items"]
              if not x["undone"] and not x["dup_of"] and x["status"] != "excluded"]
    unified = _clean_group(event)

    by_path = {x["path"]: x for x in active if x.get("path")}
    by_key = {}
    for x in active:
        k = x.get("biz_key")
        if k:
            by_key.setdefault(k, []).append(x)

    groups = {}
    for x in active:
        explicit = _clean_group(x.get("group"))
        if unified:
            name = unified
        elif explicit:
            name = explicit
        else:
            name = "%s · %s" % (x["month"] or "未标注日期",
                                str(x.get("seller") or "").strip() or "未标注往来方")
            auto = True
        groups.setdefault(name, []).append(x)

    out = []
    for name in sorted(groups):
        members = groups[name]
        auto = not any(_clean_group(x.get("group")) or unified for x in members)
        primaries = [x for x in members if x["doc_type"] == "invoice"]
        if not primaries:
            primaries = [x for x in members if _amount_num(x.get("amount")) > 0]
        anchor = sorted(primaries or members,
                        key=lambda x: (-(int(x.get("confidence") or 0)),
                                       -_amount_num(x.get("amount")),
                                       str(x.get("path") or "")))[0]
        anchor_path = anchor.get("path", "")
        anchor_name = anchor.get("name") or _basename(anchor_path)

        seen = []
        for x in members:
            y = dict(x)
            y["group_name"] = name
            y["role"] = "primary"
            y["attached_to"] = ""
            y["attach_reason"] = ""
            target = _clean_group(y.get("attach_to"), 260)
            if target and target != y.get("path") and target != y.get("biz_key"):
                hit = by_path.get(target)
                if hit is None and len(by_key.get(target, [])) == 1:
                    hit = by_key[target][0]
                if hit is not None and hit.get("path") != y.get("path"):
                    y["role"] = "attachment"
                    y["attached_to"] = hit.get("path", "")
                    y["attach_reason"] = "手动关联"
                elif hit is not None:
                    y["attach_reason"] = "手动关联目标无效（自关联）"
            elif attach_mode != "manual" and y["doc_type"] != "invoice" \
                    and anchor_path and y.get("path") != anchor_path:
                y["role"] = "attachment"
                y["attached_to"] = anchor_path
                y["attach_reason"] = "同事项随附（非发票单据）"
            seen.append(y)

        primary_amount = round(sum(_amount_num(x.get("amount")) for x in seen
                                   if x["role"] == "primary"), 2)
        attach_amount = round(sum(_amount_num(x.get("amount")) for x in seen
                                  if x["role"] == "attachment"), 2)
        out.append({
            "name": name, "auto": auto, "month": anchor.get("month", ""),
            "count": len(seen),
            "attachment_count": sum(1 for x in seen if x["role"] == "attachment"),
            "amount": primary_amount,
            "attachment_amount": attach_amount,
            "primary_path": anchor_path,
            "primary_name": anchor_name,
            "items": seen,
        })
    return out


def to_print_html(records, title="", event="", exceptions=None, submission=None):
    """生成单文件 A4 纵向打印页（无外链、无脚本），浏览器打印即可另存 PDF。

    exceptions 为可选的例外放行留痕列表；submission 为可选的模板提交口径
    （抬头、费用归属、备注、模板名），仅在非空时附加对应区块，
    不改变既有打印页结构与金额口径。
    """
    groups = reimburse_groups(records, event=event,
                              attach_mode=(submission or {}).get("attach_mode", "auto"))
    head_title = _clean_group(title, 60) or "报销事项汇总"
    unified = _clean_group(event)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    total = round(sum(g["amount"] for g in groups), 2)
    n_doc = sum(g["count"] for g in groups)
    n_att = sum(g["attachment_count"] for g in groups)
    parts = [
        "<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">",
        "<title>%s</title><style>" % _html_safe(head_title),
        "@page{size:A4 portrait;margin:14mm}"
        "body{font-family:'Microsoft YaHei','PingFang SC',SimSun,sans-serif;"
        "color:#1f2937;font-size:11px;line-height:1.5;margin:0}"
        ".noprint{background:#eef4ff;border:1px solid #c7d8f5;padding:8px 12px;"
        "margin-bottom:12px;border-radius:4px;color:#1f3864}"
        "h1{font-size:18px;margin:0 0 4px;color:#16365c}"
        ".meta{color:#5b6b7c;margin-bottom:12px}"
        ".sum{display:flex;gap:18px;border-top:2px solid #16365c;"
        "border-bottom:1px solid #cbd5e1;padding:8px 0;margin-bottom:14px}"
        ".sum b{font-size:14px;color:#16365c}"
        "h2{font-size:13px;margin:16px 0 6px;color:#16365c;"
        "border-left:3px solid #2f6db3;padding-left:8px;page-break-after:avoid}"
        ".gmeta{color:#64748b;margin-bottom:6px}"
        "table{width:100%;border-collapse:collapse;table-layout:fixed;margin-bottom:8px}"
        "th,td{border:1px solid #cbd5e1;padding:5px 6px;word-break:break-all;"
        "vertical-align:top;text-align:left}"
        "th{background:#d9e2f3;font-weight:600;color:#16365c}"
        "tr{page-break-inside:avoid}"
        ".att{background:#f5f7fa;color:#475569}"
        ".num{text-align:right;font-variant-numeric:tabular-nums}"
        ".sub{text-align:right;font-weight:600;color:#16365c}"
        ".small{font-size:10px;color:#64748b}"
        ".subm{background:#f5f8fd;border:1px solid #c7d8f5;padding:7px 10px;"
        "margin-bottom:12px;border-radius:4px;color:#1f3864}"
        ".sign{margin-top:22px;display:flex;gap:32px;page-break-inside:avoid}"
        ".sign div{flex:1;border-top:1px solid #94a3b8;padding-top:6px}"
        "@media print{.noprint{display:none}}",
        "</style></head><body>",
        "<div class=\"noprint\">打印提示：在浏览器中按 Ctrl+P（macOS 为 ⌘P），"
        "目标选择「另存为 PDF」、纸张 A4 纵向、勾选「背景图形」即可生成合并打印 PDF。"
        "本页完全离线、不含外部资源。</div>",
        "<h1>%s</h1>" % _html_safe(head_title),
        "<div class=\"meta\">生成时间：%s%s</div>" % (
            _html_safe(now),
            ("　｜　报销事项：%s" % _html_safe(unified)) if _clean_group(event) else "",
        ),
        "<div class=\"sum\"><span>事项组数：<b>%d</b></span>"
        "<span>单据数：<b>%d</b></span><span>附单：<b>%d</b></span>"
        "<span>报销合计：<b>¥%.2f</b></span></div>" % (len(groups), n_doc, n_att, total),
    ]
    if submission:
        rows = []
        for label, key in (("事项模板", "template_name"), ("固定抬头", "buyer"),
                           ("费用归属", "project"), ("备注口径", "note")):
            val = str(submission.get(key) or "").strip()
            if val:
                rows.append("<div>%s：%s</div>" % (label, _html_safe(val)))
        if rows:
            parts.append("<div class=\"subm\"><b>提交口径</b>%s</div>" % "".join(rows))
    for idx, g in enumerate(groups, 1):
        parts.append("<h2>%d. %s</h2>" % (idx, _html_safe(g["name"])))
        parts.append("<div class=\"gmeta\">%s｜单据 %d 份（主单据 %d / 附单 %d）｜"
                     "事项金额 ¥%.2f%s</div>" % (
                         _html_safe("自动分组（月份·往来方）" if g["auto"] else "显式事项"),
                         g["count"], g["count"] - g["attachment_count"],
                         g["attachment_count"], g["amount"],
                         ("｜附单金额 ¥%.2f 不重复计入合计" % g["attachment_amount"])
                         if g["attachment_amount"] > 0 else "",
                     ))
        parts.append("<table><colgroup>"
                     "<col style=\"width:5%\"><col style=\"width:22%\">"
                     "<col style=\"width:10%\"><col style=\"width:14%\">"
                     "<col style=\"width:9%\"><col style=\"width:15%\">"
                     "<col style=\"width:9%\"><col style=\"width:16%\">"
                     "</colgroup><thead><tr><th>#</th><th>文件名</th><th>单据类型</th>"
                     "<th>业务编号</th><th>日期</th><th>往来方</th><th>金额(元)</th>"
                     "<th>角色 / 备注</th></tr></thead><tbody>")
        for j, x in enumerate(g["items"], 1):
            cls = " class=\"att\"" if x["role"] == "attachment" else ""
            role = "附单" if x["role"] == "attachment" else "主单据"
            if x["role"] == "attachment":
                target = next((t.get("name") or _basename(t.get("path", ""))
                               for t in g["items"] if t.get("path") == x["attached_to"]), "")
                role += "→" + (target or "关联主单据")
            extra = " / ".join(s for s in (x.get("attach_reason", ""), x.get("note", "")) if s)
            parts.append("<tr%s><td>%d</td><td>%s</td><td>%s</td><td>%s</td>"
                         "<td>%s</td><td>%s</td><td class=\"num\">%s</td>"
                         "<td class=\"small\">%s%s</td></tr>" % (
                             cls, j, _html_safe(x.get("name") or _basename(x.get("path", ""))),
                             _html_safe(DOC_TYPE_ZH.get(x["doc_type"], x["doc_type"])),
                             _html_safe(x.get("biz_number") or ""),
                             _html_safe(x.get("date") or ""),
                             _html_safe(x.get("seller") or ""),
                             ("%.2f" % _amount_num(x.get("amount")))
                             if x.get("amount") is not None else "",
                             _html_safe(role),
                             ("　" + _html_safe(extra)) if extra else "",
                         ))
        parts.append("</tbody></table><div class=\"sub\">事项小计：¥%.2f</div>" % g["amount"])
    parts.append("<div class=\"sum\"><span>报销总合计：<b>¥%.2f</b></span>"
                 "<span>共 %d 个事项 / %d 份单据</span></div>" % (total, len(groups), n_doc))
    if exceptions:
        parts.append("<h2>例外放行说明</h2>")
        parts.append("<div class=\"gmeta\">以下为例外放行留痕；缺件或异常仅作提示，"
                     "由用户显式登记原因后随本次交付附带，不改写单据状态。</div>")
        parts.append("<table><thead><tr><th>#</th><th>事项模板</th><th>缺件 / 异常</th>"
                     "<th>放行原因</th><th>登记时间</th><th>涉及份数</th></tr></thead><tbody>")
        for i, e in enumerate(exceptions, 1):
            missing = "、".join(str(x) for x in (e.get("missing") or [])
                               if isinstance(x, str)) if isinstance(e.get("missing"), list) \
                else str(e.get("missing") or "")
            parts.append("<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td>"
                         "<td>%s</td><td>%d</td></tr>" % (
                             i, _html_safe(e.get("template_name") or ""),
                             _html_safe(missing), _html_safe(e.get("reason") or ""),
                             _html_safe(e.get("created_at") or ""),
                             len(e.get("paths") or [])))
        parts.append("</tbody></table>")
    parts.append("<div class=\"sign\"><div>报销人签字：</div><div>部门负责人：</div>"
                 "<div>财务审核：</div><div>日期：　　年　月　日</div></div>")
    parts.append("</body></html>")
    return "\n".join(parts)


def _xlsx_sheet(headers, rows, widths=None, num_cols=()):
    """构造单个 OOXML worksheet（首行冻结、表头样式、金额列数值格式）。"""
    buf = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
           '<sheetViews><sheetView workbookViewId="0">'
           '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
           '</sheetView></sheetViews>']
    if widths:
        buf.append("<cols>")
        for i, w in enumerate(widths, 1):
            buf.append('<col min="%d" max="%d" width="%d" customWidth="1"/>' % (i, i, w))
        buf.append("</cols>")
    buf.append("<sheetData>")
    cells = []
    for c, h in enumerate(headers, 1):
        cells.append('<c r="%s1" s="1" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                     % (_col_letter(c), _xml_safe(h)))
    buf.append('<row r="1" ht="22" customHeight="1">%s</row>' % "".join(cells))
    for r, row in enumerate(rows, 2):
        cells = []
        for c, v in enumerate(row, 1):
            ref = "%s%d" % (_col_letter(c), r)
            if c in num_cols and isinstance(v, (int, float)) and not isinstance(v, bool):
                cells.append('<c r="%s" s="4"><v>%.2f</v></c>' % (ref, float(v)))
            else:
                cells.append('<c r="%s" s="3" t="inlineStr"><is><t xml:space="preserve">%s'
                             '</t></is></c>' % (ref, _xml_safe(v)))
        buf.append('<row r="%d">%s</row>' % (r, "".join(cells)))
    buf.append("</sheetData></worksheet>")
    return "".join(buf).encode("utf-8")


def to_xlsx(records, title="", event="", submission=None):
    """用纯标准库 zipfile + OOXML 生成多 Sheet 对账表（无第三方依赖）。

    Sheet：事项汇总 / 单据明细 / 按月汇总 / 查重提示；带模板提交口径时追加「提交口径」。
    文本单元格一律 inlineStr 并做公式注入转义，金额列写数值（0.00 格式）。
    """
    import io
    import zipfile
    groups = reimburse_groups(records, event=event,
                              attach_mode=(submission or {}).get("attach_mode", "auto"))
    led = ledger(records)
    name_of = {x.get("path", ""): (x.get("name") or _basename(x.get("path", "")))
               for x in led["items"]}

    s1 = [([g["name"], "自动分组（月份·往来方）" if g["auto"] else "显式事项",
            g["count"], g["count"] - g["attachment_count"], g["attachment_count"],
            g["amount"], g["attachment_amount"]]) for g in groups]
    s2 = []
    for g in groups:
        for x in g["items"]:
            s2.append([
                g["name"], "附单" if x["role"] == "attachment" else "主单据",
                x.get("name") or _basename(x.get("path", "")),
                DOC_TYPE_ZH.get(x["doc_type"], x["doc_type"]),
                x.get("biz_number") or "", x.get("date") or "", x["month"],
                x.get("seller") or "", _amount_num(x.get("amount")),
                x.get("attached_to") and name_of.get(x["attached_to"], x["attached_to"]) or "",
                x.get("attach_reason") or "",
                STATUS_ZH.get(x["status"], x["status"]),
                "重复" if x.get("dup_of") else "",
                x.get("note") or "", x.get("path") or "",
            ])
    s3 = [[m["month"], m["count"], m["amount"]] for m in led["by_month"]]
    s4 = [[d["biz_key"], d["doc_type"], d["number"], d["count"],
           d["amount"], d["waste"]] for d in led["duplicates"]]

    sheets = [
        ("事项汇总", ["报销事项", "分组方式", "单据数", "主单据数", "附单数",
                      "金额合计(元)", "附单金额(元，不重复计入)"], s1, [26, 22, 10, 10, 10, 16, 22], (6, 7)),
        ("单据明细", ["报销事项", "角色", "文件名", "单据类型", "业务编号", "开票日期",
                      "月份", "往来方", "金额(元)", "关联主单据", "关联依据", "状态",
                      "查重", "备注", "归档路径"], s2,
         [24, 9, 28, 12, 20, 12, 10, 20, 13, 24, 22, 10, 8, 20, 44], (9,)),
        ("按月汇总", ["月份", "单据数", "金额合计(元)"], s3, [14, 12, 18], (3,)),
        ("查重提示", ["业务键", "单据类型", "业务编号", "数量", "最大金额(元)",
                      "疑似重复金额(元)"], s4, [30, 12, 22, 8, 16, 20], (5, 6)),
    ]
    if submission:
        s5 = [[label, str(submission.get(key) or "")]
              for label, key in (("事项模板", "template_name"), ("固定抬头", "buyer"),
                                 ("费用归属", "project"), ("备注口径", "note"),
                                 ("附单关联", "attach_mode"), ("月份", "month"))
              if str(submission.get(key) or "").strip()]
        if s5:
            sheets.append(("提交口径", ["口径项", "内容"], s5, [20, 70], ()))
    # Excel 工作表名长度上限 31 且禁止 []:*?/\
    clean = lambda s: re.sub(r"[\[\]:*?/\\]", "_", str(s or ""))[:31] or "Sheet"
    used, names = set(), []
    for i, (title_s, *_rest) in enumerate(sheets, 1):
        n = clean(title_s)
        while n in used:
            n = n[:28] + ("%d" % i)
        used.add(n)
        names.append(n)

    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
          '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(1, len(sheets) + 1):
        ct.append('<Override PartName="/xl/worksheets/sheet%d.xml" '
                  'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % i)
    ct.append("</Types>")
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/></Relationships>')
    wb = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>']
    wbrels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
              '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i, n in enumerate(names, 1):
        wb.append('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (_xml_safe(n), i, i))
        wbrels.append('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/'
                      'officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>'
                      % (i, i))
    wbrels.append('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/'
                  'officeDocument/2006/relationships/styles" Target="styles.xml"/>' % (len(sheets) + 1))
    wb.append("</sheets></workbook>")
    wbrels.append("</Relationships>")
    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FF16365C"/><name val="Microsoft YaHei"/></font></fonts>'
        '<fills count="3"><fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFD9E2F3"/>'
        '<bgColor indexed="64"/></patternFill></fill></fills>'
        '<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border><left style="thin"><color rgb="FFB4C6E7"/></left>'
        '<right style="thin"><color rgb="FFB4C6E7"/></right>'
        '<top style="thin"><color rgb="FFB4C6E7"/></top>'
        '<bottom style="thin"><color rgb="FFB4C6E7"/></bottom><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="5">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" '
        'applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>'
        '<xf numFmtId="2" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" '
        'applyBorder="1" applyAlignment="1"><alignment horizontal="right"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" '
        'applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
        '<xf numFmtId="2" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" '
        'applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="top"/></xf>'
        '</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/>'
        '</cellStyles></styleSheet>'
    ).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "".join(ct).encode("utf-8"))
        z.writestr("_rels/.rels", rels.encode("utf-8"))
        z.writestr("xl/workbook.xml", "".join(wb).encode("utf-8"))
        z.writestr("xl/_rels/workbook.xml.rels", "".join(wbrels).encode("utf-8"))
        z.writestr("xl/styles.xml", styles)
        for i, (_, headers, rows, widths, num_cols) in enumerate(sheets, 1):
            z.writestr("xl/worksheets/sheet%d.xml" % i,
                       _xlsx_sheet(headers, rows, widths, num_cols))
    return buf.getvalue()
