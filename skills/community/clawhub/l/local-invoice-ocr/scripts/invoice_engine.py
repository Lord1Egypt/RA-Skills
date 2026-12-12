"""invoice_engine.py — local OCR + LLM invoice extraction (OpenVINO).

RapidOCR (OpenVINO engine) reads the pixels; Qwen3-4B INT4 (openvino-genai)
turns the raw OCR text into structured expense fields. Everything runs on
localhost — no cloud calls.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import numpy as np

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
DOC_EXTS = IMG_EXTS | {".pdf"}

CATEGORIES = ["餐饮", "交通", "住宿", "办公", "通讯", "差旅", "服务", "其他"]

# Deterministic category rules, checked against invoice_type + items_summary +
# seller. Small local LLMs are reliable on factual fields but weak on this
# classification sub-task, so rules take priority over the LLM's guess.
CATEGORY_RULES = [
    ("交通", ["火车", "高铁", "动车", "出租", "客运", "机票", "航空", "行程单",
              "地铁", "公交", "停车", "加油", "打车", "网约车", "滴滴"]),
    ("餐饮", ["餐饮", "餐厅", "饭店", "菜", "食", "咖啡", "茶楼", "小吃", "烧烤",
              "火锅", "面馆", "快餐"]),
    ("住宿", ["酒店", "宾馆", "住宿", "民宿", "旅店", "客房"]),
    ("通讯", ["电信", "联通", "移动", "话费", "流量", "宽带", "通信"]),
    ("办公", ["办公用品", "文具", "打印", "耗材", "复印", "纸张"]),
    ("服务", ["服务费", "技术服务", "信息技术", "咨询", "云服务", "软件", "租赁费",
              "维护费", "开发"]),
    # 材料/设备采购不属于差旅型报销类别, 归入"其他", 防止小模型瞎猜成交通/服务
    ("其他", ["电线", "电缆", "导线", "钢材", "水泥", "五金", "配件", "原材料",
              "设备采购", "机械"]),
]


def rule_category(*texts) -> str | None:
    blob = " ".join(str(t) for t in texts if t)
    for cat, keywords in CATEGORY_RULES:
        if any(k in blob for k in keywords):
            return cat
    return None


_PRINTER_WORDS = ("印钞", "印务", "印制")


def _clean_party(name: str) -> str | None:
    name = re.sub(r"[\s:：]+", "", name).strip()
    if len(name) < 3 or any(w in name for w in _PRINTER_WORDS):
        return None
    return name


_GIBBERISH = re.compile(r"[<>*/]")


def _valid_tax_id(v: str) -> str | None:
    v = re.sub(r"[^0-9A-Za-z]", "", v).upper()
    return v if re.fullmatch(r"[0-9A-Z]{15,20}", v) else None


def _valid_text(v: str) -> str | None:
    """密码区乱码守卫: 含 <>*/ 的行绝不是地址/开户行信息."""
    v = v.strip()
    if len(v) < 6 or _GIBBERISH.search(v):
        return None
    return v


def fix_parties(out: dict, text: str) -> None:
    """Deterministically pin 购买方/销售方 blocks (名称/税号/地址电话/开户行)
    from the OCR text; the LLM's guess survives only where no rule matches.
    Handles the merged-line 电子发票 layout and the split two-column 专票
    layout (each labelled line is assigned to the nearest 购买方/销售方 anchor —
    robust even when rotation scrambles global line order)."""
    lines = text.split("\n")
    buyer_idx = [i for i, ln in enumerate(lines) if "购买方" in ln]
    seller_idx = [i for i, ln in enumerate(lines)
                  if "销售方" in ln and "记账" not in ln and "章" not in ln]

    # Layer 1: directly labelled names, possibly merged into one line
    m = re.search(r"购买方名称[:：]?\s*(.{3,30}?)(?=销售方|纳税|统一|地址|开户|$)", text)
    direct_buyer = _clean_party(m.group(1)) if m else None
    if direct_buyer:
        out["buyer"] = direct_buyer
    m = re.search(r"销售方名称[:：]?\s*(.{3,30}?)(?=购买方|纳税|统一|地址|开户|$)", text)
    direct_seller = _clean_party(m.group(1)) if m else None
    if direct_seller:
        out["seller"] = direct_seller

    if not buyer_idx and not seller_idx:
        return

    # 双栏并排版式(全电票): 购/销锚点行相邻, OCR按视觉行交错输出左右栏,
    # 垂直距离失效, 改用序数配对(第1个值行→先出现的锚, 第2个→后出现的锚)
    side_by_side = (buyer_idx and seller_idx
                    and abs(min(buyer_idx) - min(seller_idx)) <= 2)
    buyer_first = bool(buyer_idx) and (not seller_idx or min(buyer_idx) <= min(seller_idx))

    def label_value(i: int, after: str, label_re: str) -> str:
        """Value on the label line after the colon, else the next line —
        unless the next line is itself another label (side-by-side layout)."""
        if after.strip():
            return after.strip()
        if i + 1 < len(lines) and not re.search(label_re, lines[i + 1]):
            return lines[i + 1].strip()
        return ""

    def assign(pairs, buyer_key, seller_key, validate):
        got_b = got_s = None
        if side_by_side and len(pairs) == 2 and abs(pairs[0][0] - pairs[1][0]) <= 2:
            first_val = validate(pairs[0][1]) if pairs[0][1] else None
            second_val = validate(pairs[1][1]) if pairs[1][1] else None
            got_b = first_val if buyer_first else second_val
            got_s = second_val if buyer_first else first_val
        else:
            for i, raw in pairs:
                val = validate(raw)
                if not val:
                    continue
                db = min((abs(i - p) for p in buyer_idx), default=999)
                ds = min((abs(i - p) for p in seller_idx), default=999)
                if db < ds and got_b is None:
                    got_b = val
                elif ds < db and got_s is None:
                    got_s = val
        if got_b:
            out[buyer_key] = got_b
        if got_s:
            out[seller_key] = got_s

    # 名称 (skip when layer 1 already pinned both)
    NAME_RE = r"名?称[:：]"
    if not (direct_buyer and direct_seller):
        pairs = []
        for i, ln in enumerate(lines):
            m = re.match(NAME_RE + r"\s*(.*)", ln.strip())
            if m:
                pairs.append((i, label_value(i, m.group(1), NAME_RE)))
        assign(pairs, "buyer", "seller", lambda v: _clean_party(v))

    # 纳税人识别号 / 统一社会信用代码
    TAX_RE = r"(?:纳税人识别号|统一社会信用代码)"
    pairs = []
    for i, ln in enumerate(lines):
        m = re.search(TAX_RE + r"[:：]?\s*(.*)", ln)
        if m:
            pairs.append((i, label_value(i, m.group(1), TAX_RE)))
    assign(pairs, "buyer_tax_id", "seller_tax_id", _valid_tax_id)

    # 地址、电话
    ADDR_RE = r"地址[、,，]?电话"
    pairs = []
    for i, ln in enumerate(lines):
        m = re.search(ADDR_RE + r"[:：]?\s*(.*)", ln)
        if m:
            pairs.append((i, label_value(i, m.group(1), ADDR_RE)))
    assign(pairs, "buyer_addr_tel", "seller_addr_tel", _valid_text)

    # 开户行及账号
    BANK_RE = r"开户行及?[账帐]号"
    pairs = []
    for i, ln in enumerate(lines):
        m = re.search(BANK_RE + r"[:：]?\s*(.*)", ln)
        if m:
            pairs.append((i, label_value(i, m.group(1), BANK_RE)))
    assign(pairs, "buyer_bank_account", "seller_bank_account", _valid_text)

    # 备注区的"购方/销方开户银行"标签直接定归属(全电票常见), 并防串位
    mb = re.search(r"购方开户银行[:：]?\s*([^;；\n]*?)[;；]?\s*银行账号[:：]?\s*([0-9-]{6,30})", text)
    if mb:
        out["buyer_bank_account"] = f"{mb.group(1).strip()} {mb.group(2)}".strip()
    ms = re.search(r"销方开户银行[:：]?\s*([^;；\n]*?)[;；]?\s*银行账号[:：]?\s*([0-9-]{6,30})", text)
    if ms:
        out["seller_bank_account"] = f"{ms.group(1).strip()} {ms.group(2)}".strip()
    if ms and not mb and out.get("buyer_bank_account"):
        if re.sub(r"\D", "", str(out["buyer_bank_account"])) in re.sub(r"\D", "", str(out.get("seller_bank_account") or "")):
            out["buyer_bank_account"] = None
    if mb and not ms and out.get("seller_bank_account"):
        if re.sub(r"\D", "", str(out["seller_bank_account"])) in re.sub(r"\D", "", str(out.get("buyer_bank_account") or "")):
            out["seller_bank_account"] = None

    # 个人购买方没有统一社会信用代码
    if out.get("buyer") and "个人" in str(out["buyer"]):
        out["buyer_tax_id"] = None
    # 同值防抄: 买卖双方税号绝不可能相同, LLM抄错时清掉销方的
    if out.get("buyer_tax_id") and out.get("buyer_tax_id") == out.get("seller_tax_id"):
        out["seller_tax_id"] = None
    # 乱码兜底: LLM直接输出的地址/开户行含密码区符号一律丢弃
    for k in ("buyer_addr_tel", "seller_addr_tel",
              "buyer_bank_account", "seller_bank_account"):
        if out.get(k) and _GIBBERISH.search(str(out[k])):
            out[k] = None

FIELDS = [
    "invoice_type", "invoice_code", "invoice_no", "invoice_date",
    "buyer", "buyer_tax_id", "buyer_addr_tel", "buyer_bank_account",
    "seller", "seller_tax_id", "seller_addr_tel", "seller_bank_account",
    "amount", "tax", "total", "check_code", "note", "items_summary", "category",
]

ITEM_FIELDS = ["name", "model", "unit", "quantity", "unit_price", "amount", "tax", "tax_rate"]

PROMPT_TMPL = """从OCR文字中抽取票据信息，只输出一个JSON对象。任何票面上没有的字段填null，严禁编造。

字段:
invoice_type(类型:增值税专用发票/增值税普通发票/电子发票/火车票/出租车票/机票行程单/餐饮小票/其他)
invoice_code(发票代码,纸质票10或12位数字;电子发票没有发票代码,填null)
invoice_no(发票号码,电子发票20位、纸质票8位,常跟在No或"发票号码"后;发票代码不是发票号码)
invoice_date(开票日期,YYYY-MM-DD)
buyer/buyer_tax_id/buyer_addr_tel/buyer_bank_account(购买方栏内的 名称/纳税人识别号/地址电话/开户行及账号;小票车票无购买方全填null,禁填收银员开票人乘客)
seller/seller_tax_id/seller_addr_tel/seller_bank_account(销售方栏内的对应四项;票纸边缘的印钞/印务/印制公司不是销售方)
amount(合计不含税金额) tax(合计税额;票面没印税额就填null且amount=total,严禁虚构拆分)
total(价税合计=含税总额,常在"价税合计/(小写)/合计/实收"后,不是不含税金额)
check_code(校验码,20位数字,仅普通发票有,没有填null)
note(票面备注栏的文字内容,如采购订单号等,没有填null)
items(货物明细数组,每行一项:{{name(货物或服务名称),model(规格型号),unit(单位),quantity(数量),unit_price(单价),amount(金额),tax(税额),tax_rate(税率如13%)}};没有明细表就填[])
items_summary(内容摘要,20字内)
category(只能取:餐饮/交通/住宿/办公/通讯/差旅/服务/其他;火车票出租车机票→交通,酒店→住宿)

金额纯数字无符号; 只输出JSON不要解释。

OCR文字:
{text}
/no_think"""

# --fast 模式: 只抽核心字段, CPU上约快3倍
PROMPT_FAST = """从OCR文字中抽取票据信息，只输出一个JSON对象，字段:
invoice_type(类型:增值税专用发票/增值税普通发票/电子发票/火车票/出租车票/机票行程单/餐饮小票/其他)
invoice_code(发票代码,纸质票10或12位数字;电子发票没有,填null)
invoice_no(发票号码,电子发票20位、纸质票8位,常跟在No或"发票号码"后;发票代码不是发票号码)
invoice_date(开票日期,YYYY-MM-DD)
buyer(购买方名称;小票车票无购买方填null,禁填收银员开票人乘客)
seller(销售方名称;票纸边缘的印钞/印务/印制公司不是销售方)
amount(不含税金额) tax(税额;票面没印就填null且amount=total,严禁虚构拆分)
total(价税合计=含税总额,常在"价税合计/(小写)/合计/实收"后,不是不含税金额)
items_summary(内容摘要,20字内)
category(只能取:餐饮/交通/住宿/办公/通讯/差旅/服务/其他;火车票出租车机票→交通,酒店→住宿)
金额纯数字无符号; 未知填null; 只输出JSON不要解释。

OCR文字:
{text}
/no_think"""


def _to_float(v, digits: int = 2):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return round(float(v), digits)
    s = re.sub(r"[¥￥,，\s元]", "", str(v))
    try:
        return round(float(s), digits)
    except ValueError:
        return None


def _to_date(v):
    if not v:
        return None
    m = re.search(r"(\d{4})[年\-/.](\d{1,2})[月\-/.](\d{1,2})", str(v))
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return str(v)[:10] if re.match(r"\d{4}-\d{2}-\d{2}", str(v)) else None


class InvoiceEngine:
    """Holds the OCR engine and the LLM pipeline resident in memory."""

    def __init__(self, model_dir: Path, device: str | None = None, log=print):
        self.log = log
        import openvino as ov

        core = ov.Core()
        self.device = device or self._pick_device(core)
        log(f"openvino devices={core.available_devices} -> LLM on {self.device}")

        t0 = time.time()
        self.ocr = self._load_ocr()
        log(f"rapidocr loaded in {time.time() - t0:.1f}s")

        t0 = time.time()
        import openvino_genai as ov_genai

        self.llm = ov_genai.LLMPipeline(str(model_dir), self.device)
        self.gen_cfg = ov_genai.GenerationConfig()
        self.gen_cfg.max_new_tokens = 640
        self.gen_cfg.do_sample = False
        if hasattr(self.gen_cfg, "apply_chat_template"):
            self.gen_cfg.apply_chat_template = True
        log(f"llm loaded in {time.time() - t0:.1f}s")

    @staticmethod
    def _pick_device(core) -> str:
        # Per the reference spec: prefer Intel GPU, fall back to CPU. OpenVINO
        # may enumerate non-Intel GPUs (e.g. NVIDIA via OpenCL) — skip those.
        for d in core.available_devices:
            if "GPU" not in d:
                continue
            try:
                name = str(core.get_property(d, "FULL_DEVICE_NAME"))
            except Exception:  # noqa: BLE001
                continue
            if "intel" in name.lower():
                return d
        return "CPU"

    def _load_ocr(self):
        from rapidocr import RapidOCR

        try:
            from rapidocr import EngineType

            return RapidOCR(params={
                "Det.engine_type": EngineType.OPENVINO,
                "Cls.engine_type": EngineType.OPENVINO,
                "Rec.engine_type": EngineType.OPENVINO,
            })
        except Exception as exc:  # noqa: BLE001 - fall back to default engine
            self.log(f"openvino OCR engine unavailable ({exc}); using default")
            return RapidOCR()

    def warmup(self) -> None:
        cfg_type = type(self.gen_cfg)
        cfg = cfg_type()
        cfg.max_new_tokens = 8
        cfg.do_sample = False
        self.llm.generate("你好 /no_think", cfg)

    # ---------------- OCR ----------------

    def _ocr_image(self, img) -> str:
        res = self.ocr(img)
        txts = getattr(res, "txts", None)
        if txts is not None:
            return "\n".join(txts or [])
        if isinstance(res, tuple):
            data = res[0] or []
            return "\n".join(item[1] for item in data)
        return ""

    def ocr_file(self, path: Path) -> list[str]:
        """Return one text block per page (PDF) or a single block (image)."""
        if path.suffix.lower() == ".pdf":
            import pypdfium2 as pdfium

            texts = []
            pdf = pdfium.PdfDocument(str(path))
            try:
                for page in pdf:
                    bitmap = page.render(scale=2.2)
                    pil = bitmap.to_pil().convert("RGB")
                    texts.append(self._page_text(np.array(pil)))
            finally:
                pdf.close()
            return texts
        # 图片交给 rapidocr 自带加载器(其行序/方向处理已实测可靠);
        # 仅 QR 解码单独读图
        from PIL import Image

        text = self._ocr_image(str(path))
        qr = self._qr_decode(np.array(Image.open(path).convert("RGB")))
        if qr:
            text += f"\n[QR]{qr}"
        return [text]

    def _page_text(self, img) -> str:
        """OCR text plus the tax QR payload (seal-proof source of truth).

        `img` is RGB (PIL order); RapidOCR expects BGR like cv2.imread, so
        swap channels for OCR — feeding RGB degrades detection order/quality.
        """
        text = self._ocr_image(img[:, :, ::-1])
        qr = self._qr_decode(img)
        if qr:
            text += f"\n[QR]{qr}"
        return text

    @staticmethod
    def _qr_decode(img) -> str | None:
        try:
            import cv2

            data, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
            # 税务发票二维码固定以 01, 开头
            if data and data.startswith("01,"):
                return data.strip()
        except Exception:  # noqa: BLE001 - QR is a bonus channel, never fatal
            pass
        return None

    # ---------------- LLM ----------------

    def extract(self, text: str, fast: bool = False) -> dict | None:
        if not text or len(text.strip()) < 8:
            return None
        tmpl = PROMPT_FAST if fast else PROMPT_TMPL
        cfg_type = type(self.gen_cfg)
        cfg = self.gen_cfg
        if fast:
            cfg = cfg_type()
            cfg.max_new_tokens = 256
            cfg.do_sample = False
            if hasattr(cfg, "apply_chat_template"):
                cfg.apply_chat_template = True
        raw = str(self.llm.generate(tmpl.format(text=text[:4000]), cfg))
        raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
        rec = self._parse_json(raw)
        if rec is None:
            return None
        return self._normalize(rec, text)

    @staticmethod
    def _parse_json(raw: str) -> dict | None:
        start = raw.find("{")
        end = raw.rfind("}")
        if start < 0 or end <= start:
            return None
        blob = raw[start:end + 1]
        for candidate in (blob, re.sub(r",\s*([}\]])", r"\1", blob)):
            try:
                obj = json.loads(candidate)
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                continue
        return None

    @staticmethod
    def _normalize(rec: dict, ocr_text: str = "") -> dict | None:
        out = {k: rec.get(k) for k in FIELDS}
        out["amount"] = _to_float(out["amount"])
        out["tax"] = _to_float(out["tax"])
        out["total"] = _to_float(out["total"])
        out["invoice_date"] = _to_date(out["invoice_date"])
        for k in ("invoice_no", "invoice_code"):
            if out[k] is not None:
                out[k] = re.sub(r"[^0-9A-Za-z]", "", str(out[k])) or None
        # 发票代码只能是10-12位纯数字; LLM塞进来的税号/"null"等一律丢弃
        if out["invoice_code"] and not re.fullmatch(r"\d{10,12}", out["invoice_code"]):
            out["invoice_code"] = None
        # 全电发票(20位号码)没有发票代码
        if out["invoice_no"] and len(out["invoice_no"]) == 20:
            out["invoice_code"] = None

        # 税号: 统一社会信用代码18位/旧税号15位, 全大写字母数字
        for k in ("buyer_tax_id", "seller_tax_id"):
            if out[k] is not None:
                v = re.sub(r"[^0-9A-Za-z]", "", str(out[k])).upper()
                out[k] = v if re.fullmatch(r"[0-9A-Z]{15,20}", v) else None

        # 校验码: 20位纯数字, 仅普票有; 优先从OCR原文标签锚定
        ck = re.search(r"校\s*验\s*码[:：]?\s*([\d\s]{20,30})", ocr_text)
        if ck:
            digits = re.sub(r"\D", "", ck.group(1))
            out["check_code"] = digits if len(digits) == 20 else out["check_code"]
        if out["check_code"] is not None:
            v = re.sub(r"\D", "", str(out["check_code"]))
            out["check_code"] = v if len(v) == 20 else None

        # 货物明细规范化
        items = rec.get("items")
        norm_items = []
        if isinstance(items, list):
            for it in items:
                if not isinstance(it, dict):
                    continue
                row = {k: it.get(k) for k in ITEM_FIELDS}
                for nk in ("quantity", "amount", "tax"):
                    row[nk] = _to_float(row[nk])
                # 单价常有多位小数(如 4.6017699115), 不能砍到2位
                row["unit_price"] = _to_float(row["unit_price"], 10)
                for sk in ("name", "model", "unit", "tax_rate"):
                    if row[sk] is not None:
                        row[sk] = str(row[sk]).strip() or None
                # 税率纯数字时补上百分号 (OCR常丢%)
                if row["tax_rate"] and re.fullmatch(r"\d+(?:\.\d+)?", row["tax_rate"]):
                    row["tax_rate"] += "%"
                # 行内恒等式: 金额×税率≈税额; 偏差过大说明LLM列错位, 丢弃该行
                if row["tax_rate"] and row["amount"] is not None and row["tax"] is not None:
                    mr = re.search(r"(-?\d+(?:\.\d+)?)\s*%", row["tax_rate"])
                    if mr:
                        rate = float(mr.group(1)) / 100
                        if abs(row["amount"] * rate - row["tax"]) > max(0.05, abs(row["tax"]) * 0.25):
                            continue
                if any(v is not None for v in row.values()):
                    norm_items.append(row)
        out["items"] = norm_items

        # 税务二维码是印章盖不住的权威信源: 01,票种,代码,号码,金额,日期,校验码,随机
        # 票种代码: 31/32=全电专票/普票(金额为价税合计), 01/04/10=纸质专票/普票/电子普票
        qr_total_locked = False
        qr_pinned: set = set()
        qm = re.search(r"\[QR\](01,[^\n]+)", ocr_text)
        if qm:
            parts = (qm.group(1).split(",") + [""] * 8)[:8]
            tmap = {"31": "电子发票(增值税专用发票)", "32": "电子发票(增值税普通发票)",
                    "01": "增值税专用发票", "04": "增值税普通发票",
                    "10": "增值税电子普通发票", "02": "货物运输业增值税专用发票",
                    "03": "机动车销售统一发票"}
            if parts[1] in tmap:
                out["invoice_type"] = tmap[parts[1]]
                qr_pinned.add("invoice_type")
            if re.fullmatch(r"\d{10,12}", parts[2] or ""):
                out["invoice_code"] = parts[2]
                qr_pinned.add("invoice_code")
            if re.fullmatch(r"\d{8,20}", parts[3] or ""):
                out["invoice_no"] = parts[3]
                qr_pinned.add("invoice_no")
            if re.fullmatch(r"\d{8}", parts[5] or ""):
                out["invoice_date"] = f"{parts[5][:4]}-{parts[5][4:6]}-{parts[5][6:]}"
            qr_amount = _to_float(parts[4])
            if qr_amount is not None and parts[1] in ("31", "32"):
                out["total"] = qr_amount   # 全电票二维码金额=价税合计
                qr_total_locked = True

        # 合计行锚定金额/税额: "合 计"行后跟 ¥金额 ¥税额, 或 合计金额/合计税额 标签
        heji_pinned = False
        lines_ = ocr_text.split("\n")
        for i, ln in enumerate(lines_):
            s = ln.strip().replace(" ", "")
            is_heji = s in ("合计", "合") and (s != "合" or (i + 1 < len(lines_) and lines_[i + 1].strip() == "计"))
            if not is_heji:
                continue
            start = i + (2 if s == "合" else 1)
            monies = []
            for nxt in lines_[start:start + 4]:
                mm = re.fullmatch(r"[¥￥]?(-?[\d,]+\.\d{2})", nxt.strip())
                if mm:
                    monies.append(_to_float(mm.group(1)))
                elif monies:
                    break
            if len(monies) >= 2:
                out["amount"], out["tax"] = monies[0], monies[1]
                heji_pinned = True
                break
        if not heji_pinned:
            ma = re.search(r"合计金额[:：]?\s*[¥￥]?(-?[\d,]+\.?\d*)", ocr_text)
            mt = re.search(r"合计税额[:：]?\s*[¥￥]?(-?[\d,]+\.?\d*)", ocr_text)
            if ma and mt:
                out["amount"], out["tax"] = _to_float(ma.group(1)), _to_float(mt.group(1))
                heji_pinned = True

        # Label-anchored regex beats the LLM: deterministically pin 发票代码
        # and 发票号码 from the raw OCR text whenever the labels are present.
        code_m = re.search(r"发票代码[:：]?\s*(\d{10,12})", ocr_text)
        no_m = (re.search(r"发票号码[:：]?\s*(\d{8,20})", ocr_text)
                or re.search(r"No[.:：]?\s*(\d{8})\b", ocr_text)
                or re.search(r"\b(\d{20})\b", ocr_text))
        if code_m and "invoice_code" not in qr_pinned:
            out["invoice_code"] = code_m.group(1)
        if "invoice_no" in qr_pinned:
            pass
        elif no_m:
            out["invoice_no"] = no_m.group(1)
        elif out["invoice_no"] and out["invoice_code"] == out["invoice_no"]:
            # The LLM copied the 发票代码 into 发票号码 and no label rescued
            # us — drop the wrong value rather than poison dedup.
            out["invoice_no"] = None
        # 纸质票的发票代码常无标签独立成行(10/12位); 全电票(20位号码)无代码不回退
        if (out["invoice_code"] is None and "invoice_code" not in qr_pinned
                and not (out["invoice_no"] and len(out["invoice_no"]) == 20)):
            for ln_ in lines_:
                s_ = ln_.strip()
                if re.fullmatch(r"\d{10}|\d{12}", s_) and s_ != out["invoice_no"]:
                    out["invoice_code"] = s_
                    break
        fix_parties(out, ocr_text)
        ruled = rule_category(out["invoice_type"], out["items_summary"], out["seller"])
        if ruled:
            out["category"] = ruled
        elif out["category"] not in CATEGORIES:
            out["category"] = "其他"
        # Accounting identity: 价税合计 = 金额 + 税额. Trust it over the LLM —
        # unless the QR code already locked the printed total (its source of truth).
        if qr_total_locked:
            if out["amount"] is not None and out["tax"] is None:
                out["tax"] = round(out["total"] - out["amount"], 2)
            elif out["tax"] is not None and out["amount"] is None:
                out["amount"] = round(out["total"] - out["tax"], 2)
            elif (out["amount"] is not None and out["tax"] is not None
                    and abs(out["amount"] + out["tax"] - out["total"]) > 0.01):
                # 与二维码价税合计对不上: 合计行钉过的金额可信则重算税额,
                # 否则以税额反推金额
                if heji_pinned:
                    out["tax"] = round(out["total"] - out["amount"], 2)
                else:
                    out["amount"] = round(out["total"] - out["tax"], 2)
        elif out["amount"] is not None and out["tax"] is not None:
            expected = round(out["amount"] + out["tax"], 2)
            if out["total"] is None or abs(out["total"] - expected) > 0.01:
                out["total"] = expected
        elif out["total"] is None and out["amount"] is not None:
            out["total"] = out["amount"]
        for k in ("invoice_type", "seller", "buyer", "items_summary", "note",
                  "buyer_addr_tel", "buyer_bank_account",
                  "seller_addr_tel", "seller_bank_account"):
            if out[k] is not None:
                v = str(out[k]).strip()
                out[k] = None if (not v or v.lower() == "null") else v

        # 票面标题定票种; 标题常被红章压住导致OCR缺字, 匹配放宽到"增值税专用/普通发"
        if re.search(r"增值税专用发?票?", ocr_text):
            out["invoice_type"] = ("电子发票(增值税专用发票)"
                                   if out["invoice_no"] and len(out["invoice_no"]) == 20
                                   else "增值税专用发票")
        elif re.search(r"增值税普通发?票?", ocr_text) and out["invoice_type"] in (None, "其他", "电子发票"):
            out["invoice_type"] = ("电子发票(增值税普通发票)"
                                   if out["invoice_no"] and len(out["invoice_no"]) == 20
                                   else "增值税普通发票")
        # A page with neither an invoice number nor any amount is not an invoice.
        if out["invoice_no"] is None and out["total"] is None:
            return None
        return out

    # ---------------- pipeline ----------------

    def process_file(self, path: str, fast: bool = False) -> list[dict]:
        """OCR + extract every page of one file; returns expense records."""
        p = Path(path)
        if p.suffix.lower() not in DOC_EXTS:
            raise ValueError(f"unsupported file type: {p.suffix}")
        records = []
        t0 = time.time()
        pages = self.ocr_file(p)
        ocr_s = time.time() - t0
        for idx, text in enumerate(pages, start=1):
            t1 = time.time()
            rec = self.extract(text, fast=fast)
            if rec is None:
                continue
            rec["file"] = p.name
            rec["page"] = idx
            rec["ocr_seconds"] = round(ocr_s / max(len(pages), 1), 2)
            rec["llm_seconds"] = round(time.time() - t1, 2)
            records.append(rec)
        if len(records) > 1:
            records = self._merge_pages(records)
        return records

    @staticmethod
    def _merge_pages(records: list[dict]) -> list[dict]:
        """同一文件内的多页合并: 发票号码相同的页(全电票"共N页"版式),
        以及没有发票号码的续页(行程单/清单附页), 都并入前一张发票——
        否则同一张票会被拆成多条记录并互相误报重复。"""
        merged: list[dict] = []
        for rec in records:
            prev = merged[-1] if merged else None
            same_no = bool(prev and rec.get("invoice_no")
                           and rec["invoice_no"] == prev.get("invoice_no"))
            attachment = bool(prev and not rec.get("invoice_no"))
            if not prev or not (same_no or attachment):
                merged.append(rec)
                continue
            for k in FIELDS:
                if prev.get(k) is None and rec.get(k) is not None:
                    prev[k] = rec[k]
            seen = {(it.get("name"), it.get("amount"), it.get("tax"))
                    for it in prev.get("items", [])}
            for it in rec.get("items", []):
                key = (it.get("name"), it.get("amount"), it.get("tax"))
                if key not in seen:
                    prev.setdefault("items", []).append(it)
                    seen.add(key)
            prev["llm_seconds"] = round(prev.get("llm_seconds", 0) + rec.get("llm_seconds", 0), 2)
            prev["ocr_seconds"] = round(prev.get("ocr_seconds", 0) + rec.get("ocr_seconds", 0), 2)
            first = str(prev.get("page", "")).split("-")[0]
            prev["page"] = f"{first}-{rec.get('page')}"
        return merged
