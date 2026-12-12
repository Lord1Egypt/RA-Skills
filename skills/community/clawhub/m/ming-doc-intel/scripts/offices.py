"""八官署流水线逻辑。LLM 通过 backend 注入，可插拔。

卡片规范（溯源铁律）：
- 蓝卡 = 可验证事实；绿卡 必须引用蓝卡；红卡 必须引用绿/蓝卡。
- 本模块产出四色卡片的「草稿文本」，由 server 层按 templates/four_color_card.md 渲染。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

# ---------------------------------------------------------------------------
# 锦衣卫：安全审查（本地，零网络）
# ---------------------------------------------------------------------------
SENSITIVE_PATTERNS = [
    (r"\b\d{6,}(?:-| )\d{6,}\b", "疑似身份证/银行卡长数字串"),
    (r"(密码|token|secret|api[_-]?key)\s*[:=]\s*\S+", "疑似密钥/口令明文"),
    (r"<script|eval\(|os\.system|subprocess", "疑似可执行/注入代码"),
]


def jinyiwei_scan(text: str) -> list[str]:
    """返回风险标记列表；空列表表示通过。"""
    flags = []
    for pat, label in SENSITIVE_PATTERNS:
        if re.search(pat, text, re.IGNORECASE):
            flags.append(label)
    return flags


# ---------------------------------------------------------------------------
# 密卷房：文档解析（多格式 → 纯文本）
# 三级 fallback：PyMuPDF (fitz) -> pdfplumber -> mineru
# ---------------------------------------------------------------------------
import importlib
import sys

def mijuanfang_parse(path: str | None, raw_text: str | None) -> str:
    if raw_text is not None:
        return raw_text
    if not path:
        return ""
    path_lower = path.lower()
    if path_lower.endswith((".txt", ".md")):
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    elif path_lower.endswith(".pdf"):
        # 1) PyMuPDF (fitz)
        fitz = _try_import("fitz")
        if fitz is not None:
            try:
                doc = fitz.open(path)
                text = ""
                for page in doc:
                    text += page.get_text()
                doc.close()
                return text
            except Exception:
                pass  # fallback to next
        # 2) pdfplumber
        pdfplumber = _try_import("pdfplumber")
        if pdfplumber is not None:
            try:
                with pdfplumber.open(path) as pdf:
                    text = ""
                    for page in pdf.pages:
                        text += page.extract_text() or ""
                return text
            except Exception:
                pass
        # 3) mineru
        mineru = _try_import("mineru")
        if mineru is not None:
            try:
                # Assuming mineru provides a function to convert pdf to markdown text
                # We'll use a placeholder; adjust to actual mineru API if needed
                from mineru import convert_pdf_to_txt  # hypothetical
                return convert_pdf_to_txt(path)
            except Exception:
                pass
        raise RuntimeError(f"密卷房解析 PDF 失败：{path}。请安装 PyMuPDF、pdfplumber 或 mineru。")
    elif path_lower.endswith(".docx"):
        # For DOCX, we try python-docx, then mammoth, then mineru (if supports docx)
        # 1) python-docx
        docx = _try_import("docx")
        if docx is not None:
            try:
                doc = docx.Document(path)
                return "\n".join([p.text for p in doc.paragraphs])
            except Exception:
                pass
        # 2) mammoth
        mammoth = _try_import("mammoth")
        if mammoth is not None:
            try:
                with open(path, "rb") as docx_file:
                    result = mammoth.convert_to_html(docx_file)
                    # Convert HTML to plain text (simple strip tags)
                    text = re.sub('<[^<]+?>', '', result.value)
                    return text
            except Exception:
                pass
        # 3) mineru (if it supports docx, else we could convert docx to pdf first, but skip for now)
        mineru = _try_import("mineru")
        if mineru is not None:
            try:
                # Placeholder: if mineru supports docx
                from mineru import convert_docx_to_txt  # hypothetical
                return convert_docx_to_txt(path)
            except Exception:
                pass
        raise RuntimeError(f"密卷房解析 DOCX 失败：{path}。请安装 python-docx、mammoth 或 mineru。")
    else:
        # 未知格式，按纯文本处理
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()


# ---------------------------------------------------------------------------
# 四色卡片数据类
# ---------------------------------------------------------------------------
@dataclass
class Card:
    color: str          # blue / green / yellow / red
    title: str
    body: str
    refs: list[str] = field(default_factory=list)  # 溯源：被引用卡标题


@dataclass
class FourColorReport:
    blue: list[Card] = field(default_factory=list)
    green: list[Card] = field(default_factory=list)
    yellow: list[Card] = field(default_factory=list)
    red: list[Card] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 通政司 / 监察院 / 丞相府：LLM 三通道生成
# ---------------------------------------------------------------------------
_PROMPT_BLUE = (
    "你是通政司。从下面的文档中抽取【可验证事实】，每条用一句话，附原文依据。"
    "不要输出思考过程，直接输出结果。\n"
    "输出格式：\n- (事实) 事实内容 | 依据：原文片段\n\n文档：\n{document}\n"
)
_PROMPT_GREEN_YELLOW = (
    "你是监察院。基于以下事实与文档，生成：\n"
    "1) 绿卡：因果/背景推理（1-3条，每条一句话）\n"
    "2) 黄卡：合规/安全风险（必须至少1条，标注 HIGH/MID/LOW）\n"
    "不要输出思考过程，直接输出结果。\n"
    "严格按以下格式输出，不要输出任何多余内容：\n"
    "绿卡：\n- 绿卡内容 | 依据：事实N\n"
    "黄卡：\n- 风险内容 (等级) | 依据：事实N\n"
    "事实：\n{facts}\n文档：\n{document}\n"
)
_PROMPT_RED = (
    "你是丞相府。基于以下分析与风险，给出【可执行行动项】（最多4条）。\n"
    "不要输出思考过程，直接输出结果。\n"
    "严格按格式输出，每行一条，不要输出任何多余内容：\n"
    "- 动作 | 负责人：TOP | 期限：YYYY-MM-DD | 验收：标准\n"
    "分析：\n{analysis}\n文档：\n{document}\n"
)


def _llm_split(backend: Callable[[str, int], str], prompt: str, max_tokens: int = 1000) -> list[str]:
    raw = backend(prompt, max_tokens)
    return [ln.strip(" -") for ln in raw.splitlines() if ln.strip(" -")]


def tongzhengsi_blue(doc: str, backend, max_tokens: int = 1100) -> list[Card]:
    lines = _llm_split(backend, _PROMPT_BLUE.format(document=doc), max_tokens)
    return [Card("blue", f"事实{i+1}", ln) for i, ln in enumerate(lines)]


def jianchayuan_green_yellow(doc: str, facts: str, backend, max_tokens: int = 900) -> tuple[list[Card], list[Card]]:
    raw = backend(_PROMPT_GREEN_YELLOW.format(facts=facts, document=doc), max_tokens)
    greens, yellows = [], []
    section = None
    for ln in raw.splitlines():
        ln = ln.strip(" -")
        if not ln:
            continue
        low = ln.lower()
        if low.startswith(("绿卡", "green")):
            section = "green"
            continue
        if low.startswith(("黄卡", "yellow", "风险")):
            section = "yellow"
            continue
        # 溯源：从 "依据：事实N" 提取引用的蓝卡编号
        refs = [f"事实{n}" for n in re.findall(r"事实\s*(\d+)", ln)]
        is_yellow = (section == "yellow") or (
            section is None and low.startswith(("high", "mid", "low", "风险")))
        if is_yellow:
            yellows.append(Card("yellow", "风险", ln, refs=refs))
        else:
            greens.append(Card("green", "推理", ln, refs=refs))
    return greens[:6], yellows[:6]


def chengxiangfu_red(doc: str, analysis: str, backend, max_tokens: int = 900) -> list[Card]:
    lines = _llm_split(backend, _PROMPT_RED.format(analysis=analysis, document=doc), max_tokens)
    out = []
    for ln in lines:
        # 跳过 markdown 装饰/标题/序号标题等非行动行
        if re.match(r"^(\d+[.、)]|\#+|【|（|\*\*)", ln) or len(ln) < 8:
            continue
        # 清理模板回显：去掉字面 "动作 |" 前缀
        ln = re.sub(r"^动作\s*\|\s*", "", ln)
        out.append(Card("red", f"行动{len(out)+1}", ln))
        if len(out) >= 6:
            break
    return out


# ---------------------------------------------------------------------------
# 太史阁（检索/缓存）、军机处（GTD 拆解）：骨架占位
# ---------------------------------------------------------------------------
def taishige_recall(query: str) -> list[str]:
    """本地 SQLite 向量检索占位；真实环境接 antinet.db card_embeddings。"""
    return []


def junjichu_breakdown(red_cards: list[Card]) -> list[dict]:
    """红卡 → GTD 任务列表（负责人/期限/验收）。"""
    tasks = []
    for c in red_cards:
        tasks.append({
            "title": c.title,
            "owner": "TOP",
            "due": "2026-08-31",
            "acceptance": c.body[:60],
        })
    return tasks


# ---------------------------------------------------------------------------
# 指挥使：编排主流程
# ---------------------------------------------------------------------------
def orchestrate(doc: str, backend) -> dict:
    flags = jinyiwei_scan(doc)
    if flags:
        return {"blocked": True, "security_flags": flags}

    blues = tongzhengsi_blue(doc, backend)
    facts = "\n".join(f"{i+1}. {b.body}" for i, b in enumerate(blues))
    greens, yellows = jianchayuan_green_yellow(doc, facts, backend)
    analysis = "\n".join(g.body for g in greens) + "\n" + "\n".join(y.body for y in yellows)
    reds = chengxiangfu_red(doc, analysis, backend)
    gtd = junjichu_breakdown(reds)

    return {
        "blocked": False,
        "blue": [b.__dict__ for b in blues],
        "green": [g.__dict__ for g in greens],
        "yellow": [y.__dict__ for y in yellows],
        "red": [r.__dict__ for r in reds],
        "gtd": gtd,
        "recall": taishige_recall(doc[:50]),
    }
