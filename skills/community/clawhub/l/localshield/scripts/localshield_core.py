"""LocalShield core engine.

The module deliberately uses the Python standard library for the baseline
path. Optional parsers (PyMuPDF and python-docx) are loaded only when their
input format is requested. The semantic layer is a small local linear model
stored as JSON; an OpenVINO adapter can replace it without changing the
request/response contract.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

from openvino_semantic import LinearSemanticExecutor
from text_features import extract_text_features


SCHEMA_VERSION = "1.1"
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_TEXT_CHARS = 500_000
MAX_LINES = 100_000
MAX_PDF_PAGES = 200
MAX_DOCX_UNITS = 20_000

ALLOWED_ACTIONS = {"audit", "upload", "publish", "share", "send", "commit", "summarize"}
ALLOWED_DESTINATIONS = {"local", "internal", "external_cloud", "external_partner", "public_web", "public_repo", "unknown"}
ALLOWED_MODES = {"audit", "sanitize", "gate"}
ALLOWED_HOST_PROFILES = {"workbuddy", "generic", "qoder", "trae"}
ALLOWED_DEVICES = {"AUTO", "CPU", "GPU", "NPU"}


class LocalShieldError(Exception):
    """Expected user-facing error returned as a structured review result."""

    def __init__(self, code: str, message: str, details: Optional[dict[str, Any]] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


@dataclass
class Location:
    line_no: int
    start: int = 0
    end: int = 0
    page_no: Optional[int] = None
    part: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "line": self.line_no,
            "column_start": self.start,
            "column_end": self.end,
        }
        if self.page_no is not None:
            result["page"] = self.page_no
        if self.part:
            result["part"] = self.part
        return result


@dataclass
class Finding:
    finding_type: str
    category: str
    severity: str
    confidence: float
    location: Location
    matched_text: str
    reason: str
    source: str
    redaction: bool = True
    finding_id: str = field(default_factory=lambda: f"f-{uuid.uuid4().hex[:10]}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.finding_id,
            "type": self.finding_type,
            "category": self.category,
            "severity": self.severity,
            "confidence": round(float(self.confidence), 4),
            "location": self.location.to_dict(),
            "evidence_preview": mask_evidence(self.matched_text),
            "reason": self.reason,
            "source": self.source,
            "redaction_supported": self.redaction,
        }


@dataclass
class ExtractedContent:
    source_name: str
    source_path: Optional[str]
    source_format: str
    lines: list[str]
    locations: list[Location]
    source_bytes: bytes
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


def mask_evidence(value: str) -> str:
    """Keep enough context for an audit without persisting the secret."""
    value = value.replace("\r", " ").replace("\n", " ").strip()
    if not value:
        return ""
    if len(value) <= 6:
        return "*" * len(value)
    return value[:2] + "*" * min(18, len(value) - 4) + value[-2:]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_text(data: bytes) -> tuple[str, str]:
    encodings = ("utf-8-sig", "utf-8", "gb18030", "latin-1") if data.startswith(b"\xef\xbb\xbf") else ("utf-8", "gb18030", "latin-1")
    for encoding in encodings:
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise LocalShieldError("TEXT_DECODE_FAILED", "无法将输入内容解码为文本。")


def _text_content(
    text: str,
    source_name: str,
    source_path: Optional[str],
    source_format: str,
    source_bytes: bytes,
    warnings: Optional[list[str]] = None,
    metadata: Optional[dict[str, Any]] = None,
) -> ExtractedContent:
    if len(text) > MAX_TEXT_CHARS:
        raise LocalShieldError(
            "TEXT_TOO_LARGE",
            f"文本超过 {MAX_TEXT_CHARS} 个字符的首版处理上限。",
            {"max_chars": MAX_TEXT_CHARS},
        )
    lines = text.splitlines() or [""]
    if len(lines) > MAX_LINES:
        raise LocalShieldError(
            "TEXT_TOO_MANY_LINES",
            f"文本超过 {MAX_LINES} 行的首版处理上限。",
            {"max_lines": MAX_LINES},
        )
    locations = [Location(line_no=i + 1, start=0, end=len(line)) for i, line in enumerate(lines)]
    return ExtractedContent(
        source_name=source_name,
        source_path=source_path,
        source_format=source_format,
        lines=lines,
        locations=locations,
        source_bytes=source_bytes,
        warnings=warnings or [],
        metadata={
            "encoding": "utf-8",
            "line_endings": re.findall(r"\r\n|\r|\n", text),
            **(metadata or {}),
        },
    )


def extract_content(input_path: Optional[str] = None, inline_text: Optional[str] = None) -> ExtractedContent:
    if bool(input_path) == bool(inline_text):
        raise LocalShieldError("INPUT_REQUIRED", "必须且只能提供 input_path 或 text。")
    if inline_text is not None:
        data = inline_text.encode("utf-8")
        return _text_content(inline_text, "inline_input", None, "text", data)

    path = Path(str(input_path)).expanduser().resolve()
    if not path.exists():
        raise LocalShieldError("INPUT_NOT_FOUND", f"输入文件不存在：{path}")
    if not path.is_file():
        raise LocalShieldError("INPUT_NOT_FILE", f"输入路径不是文件：{path}")
    try:
        # Read and size-check the same open handle to avoid a stat/read race.
        with path.open("rb") as handle:
            size = os.fstat(handle.fileno()).st_size
            if size > MAX_FILE_BYTES:
                raise LocalShieldError(
                    "FILE_TOO_LARGE",
                    f"文件超过 {MAX_FILE_BYTES // (1024 * 1024)} MB 的首版处理上限。",
                    {"max_bytes": MAX_FILE_BYTES},
                )
            data = handle.read(MAX_FILE_BYTES + 1)
    except FileNotFoundError as exc:
        raise LocalShieldError("INPUT_NOT_FOUND", f"输入文件不存在：{path}") from exc
    if len(data) > MAX_FILE_BYTES:
        raise LocalShieldError(
            "FILE_TOO_LARGE",
            f"文件超过 {MAX_FILE_BYTES // (1024 * 1024)} MB 的首版处理上限。",
            {"max_bytes": MAX_FILE_BYTES},
        )
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(path, data)
    if suffix == ".docx":
        return _extract_docx(path, data)
    if suffix in {".txt", ".md", ".json", ".csv", ".tsv", ".py", ".ps1", ".js", ".ts", ".java", ".go", ".rs", ".yaml", ".yml", ".toml", ".ini", ".conf", ".env", ".log", ".sql", ".xml", ".html", ".css"}:
        text, encoding = _read_text(data)
        warnings = [] if encoding in {"utf-8", "utf-8-sig"} else [f"输入文件使用 {encoding} 解码。"]
        return _text_content(
            text,
            path.name,
            str(path),
            suffix.lstrip("."),
            data,
            warnings,
            metadata={"encoding": encoding},
        )
    raise LocalShieldError(
        "UNSUPPORTED_FORMAT",
        f"首版不支持文件格式：{suffix or '(无扩展名)'}。",
        {"supported": ["txt", "md", "json", "csv", "source", "pdf", "docx"]},
    )


def _load_pdf_library() -> Any:
    """Load PyMuPDF under either of the import names used by releases."""
    try:
        import pymupdf

        return pymupdf
    except ImportError:
        try:
            import fitz

            return fitz
        except ImportError as exc:
            raise LocalShieldError(
                "PDF_DEPENDENCY_MISSING",
                "处理 PDF 需要安装 PyMuPDF。",
                {"package": "PyMuPDF"},
            ) from exc


def _extract_pdf(path: Path, data: bytes) -> ExtractedContent:
    fitz = _load_pdf_library()
    document = None
    try:
        document = fitz.open(stream=data, filetype="pdf")
        if document.page_count > MAX_PDF_PAGES:
            raise LocalShieldError(
                "PDF_TOO_MANY_PAGES",
                f"PDF 超过 {MAX_PDF_PAGES} 页的首版处理上限。",
                {"max_pages": MAX_PDF_PAGES},
            )
        lines: list[str] = []
        locations: list[Location] = []
        pdf_lines: list[dict[str, Any]] = []
        table_cells: list[dict[str, Any]] = []
        total_chars = 0
        for page_index in range(document.page_count):
            page = document.load_page(page_index)
            # Bound column context to detected cells, not the rest of the page.
            for table_index, table in enumerate(page.find_tables().tables):
                matrix = table.extract()
                headers = matrix[0] if matrix else []
                for row_index, row in enumerate(table.rows):
                    for column_index, cell_bbox in enumerate(row.cells):
                        if cell_bbox is None:
                            continue
                        values = matrix[row_index]
                        label = _normalize_table_label(values[column_index - 1] or "") if column_index else ""
                        header = _normalize_table_label(headers[column_index] or "") if row_index else ""
                        value = values[column_index] or ""
                        table_cells.append({
                            "page": page_index + 1, "bbox": list(cell_bbox),
                            "table": f"pdf.page{page_index + 1}.table{table_index + 1}",
                            "field_label": label, "column_header": header,
                            "role": "label" if _normalize_table_label(value) in TABLE_CONTEXT_LABELS else "value",
                        })
            page_lines: list[str] = []
            page_bboxes: list[Optional[tuple[float, float, float, float]]] = []
            try:
                page_dict = page.get_text("dict", sort=True)
            except TypeError:
                page_dict = page.get_text("dict")
            for block in page_dict.get("blocks", []):
                if block.get("type", 0) != 0:
                    continue
                for text_line in block.get("lines", []):
                    line_text = "".join(str(span.get("text", "")) for span in text_line.get("spans", []))
                    if not line_text and not text_line.get("spans"):
                        continue
                    bbox_value = text_line.get("bbox") or block.get("bbox")
                    bbox = tuple(float(value) for value in bbox_value) if bbox_value else None
                    page_lines.append(line_text)
                    page_bboxes.append(bbox)
            if not page_lines:
                page_lines = [""]
                page_bboxes = [None]
            for line, bbox in zip(page_lines, page_bboxes):
                lines.append(line)
                locations.append(Location(line_no=len(lines), start=0, end=len(line), page_no=page_index + 1))
                pdf_lines.append({"page": page_index + 1, "bbox": list(bbox) if bbox else None})
                total_chars += len(line)
                if len(lines) > MAX_LINES:
                    raise LocalShieldError(
                        "PDF_TOO_MANY_LINES",
                        f"PDF 文本超过 {MAX_LINES} 行的首版处理上限。",
                        {"max_lines": MAX_LINES},
                    )
                if total_chars > MAX_TEXT_CHARS:
                    raise LocalShieldError(
                        "TEXT_TOO_LARGE",
                        f"PDF 文本超过 {MAX_TEXT_CHARS} 个字符的首版处理上限。",
                        {"max_chars": MAX_TEXT_CHARS},
                    )
        if not any(line.strip() for line in lines):
            raise LocalShieldError(
                "PDF_TEXT_UNAVAILABLE",
                "PDF 未提取到可检查文本，可能是扫描件或图片型 PDF；已停止自动外发。",
            )
        pdf_contexts = _infer_pdf_table_contexts(lines, pdf_lines)
        for index, record in enumerate(pdf_lines):
            bbox = record.get("bbox")
            if not bbox:
                continue
            cx, cy = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
            for cell in table_cells:
                x0, y0, x1, y1 = cell["bbox"]
                if cell["page"] == record["page"] and x0 <= cx <= x1 and y0 <= cy <= y1:
                    pdf_contexts[index] = {**pdf_contexts[index], **cell,
                                           "part": f"pdf.page{record['page']}.line{index + 1}"}
                    break
        for index, context in enumerate(pdf_contexts):
            if index < len(locations) and context.get("part"):
                locations[index].part = str(context["part"])
        return ExtractedContent(
            path.name,
            str(path),
            "pdf_text",
            lines,
            locations,
            data,
            metadata={"pdf_lines": pdf_lines, "pdf_contexts": pdf_contexts, "page_count": document.page_count},
        )
    except LocalShieldError:
        raise
    except Exception as exc:
        raise LocalShieldError("PDF_PARSE_FAILED", f"PDF 文本解析失败：{exc}") from exc
    finally:
        if document is not None:
            document.close()


def _extract_docx(path: Path, data: bytes) -> ExtractedContent:
    try:
        from docx import Document
    except ImportError as exc:
        raise LocalShieldError("DOCX_DEPENDENCY_MISSING", "处理 DOCX 需要安装 python-docx。", {"package": "python-docx"}) from exc
    try:
        document = Document(io.BytesIO(data))
        contextual_units = list(_iter_docx_text_units_with_context(document))
        units = [(part, paragraph) for part, paragraph, _ in contextual_units]
        if len(units) > MAX_DOCX_UNITS:
            raise LocalShieldError(
                "DOCX_TOO_MANY_UNITS",
                f"DOCX 超过 {MAX_DOCX_UNITS} 个文本单元的首版处理上限。",
                {"max_units": MAX_DOCX_UNITS},
            )
        lines = [paragraph.text for _, paragraph in units]
        if not lines:
            lines = [""]
        locations = [
            Location(line_no=i + 1, start=0, end=len(line), part=units[i][0] if i < len(units) else "body")
            for i, line in enumerate(lines)
        ]
        contexts = [context for _, _, context in contextual_units]
        return ExtractedContent(
            path.name,
            str(path),
            "docx_text",
            lines,
            locations,
            data,
            metadata={"docx_contexts": contexts},
        )
    except LocalShieldError:
        raise
    except Exception as exc:
        raise LocalShieldError("DOCX_PARSE_FAILED", f"DOCX 文本解析失败：{exc}") from exc


def _iter_table_paragraphs(table: Any, table_label: str) -> Iterable[tuple[str, Any]]:
    for row_index, row in enumerate(table.rows, start=1):
        for cell_index, cell in enumerate(row.cells, start=1):
            cell_label = f"{table_label}.row{row_index}.cell{cell_index}"
            for paragraph_index, paragraph in enumerate(cell.paragraphs, start=1):
                yield f"{cell_label}.paragraph{paragraph_index}", paragraph
            for nested_index, nested in enumerate(cell.tables, start=1):
                yield from _iter_table_paragraphs(nested, f"{cell_label}.table{nested_index}")


def _table_contexts(table: Any, table_label: str) -> Iterable[tuple[str, Any, dict[str, Any]]]:
    """Yield table paragraphs with field and column context for DLP rules."""
    rows = list(table.rows)
    matrix = [[str(cell.text or "").replace("\n", " ").strip() for cell in row.cells] for row in rows]
    headers = matrix[0] if matrix else []
    for row_index, row in enumerate(rows, start=1):
        for cell_index, cell in enumerate(row.cells, start=1):
            cell_label = f"{table_label}.row{row_index}.cell{cell_index}"
            cell_text = matrix[row_index - 1][cell_index - 1] if matrix else ""
            previous = matrix[row_index - 1][cell_index - 2] if cell_index > 1 and matrix else ""
            header = headers[cell_index - 1] if row_index > 1 and cell_index <= len(headers) else ""
            # Key/value tables use the cell immediately to the left; tabular
            # quotations use the first row as a column header.
            field_label = _normalize_table_label(previous) if previous and len(previous) <= 32 else ""
            inline_label = re.match(r"^([^:：]{1,24})\s*[:：]\s*.+$", cell_text)
            if inline_label:
                field_label = _normalize_table_label(inline_label.group(1))
            context = {
                "part": cell_label,
                "table": table_label,
                "row": row_index,
                "cell": cell_index,
                "field_label": field_label,
                "column_header": _normalize_table_label(header),
                "role": "label" if _normalize_table_label(cell_text) in TABLE_CONTEXT_LABELS else "value",
                "label_span": [inline_label.start(1), inline_label.end(1)] if inline_label else None,
            }
            for paragraph_index, paragraph in enumerate(cell.paragraphs, start=1):
                yield f"{cell_label}.paragraph{paragraph_index}", paragraph, {
                    **context,
                    "paragraph": paragraph_index,
                }
            for nested_index, nested in enumerate(cell.tables, start=1):
                yield from _table_contexts(nested, f"{cell_label}.table{nested_index}")


def _iter_docx_text_units_with_context(document: Any) -> Iterable[tuple[str, Any, dict[str, Any]]]:
    """Yield all DOCX text units with stable location and table metadata."""
    for index, paragraph in enumerate(document.paragraphs, start=1):
        part = f"body.paragraph{index}"
        yield part, paragraph, {"part": part}
    for table_index, table in enumerate(document.tables, start=1):
        yield from _table_contexts(table, f"body.table{table_index}")

    seen_parts: set[str] = set()
    for section_index, section in enumerate(document.sections, start=1):
        for kind, container in (("header", section.header), ("footer", section.footer)):
            part_name = str(container.part.partname)
            if part_name in seen_parts:
                continue
            seen_parts.add(part_name)
            for index, paragraph in enumerate(container.paragraphs, start=1):
                part = f"section{section_index}.{kind}.paragraph{index}"
                yield part, paragraph, {"part": part}
            for table_index, table in enumerate(container.tables, start=1):
                yield from _table_contexts(table, f"section{section_index}.{kind}.table{table_index}")


def _iter_docx_text_units(document: Any) -> Iterable[tuple[str, Any]]:
    """Yield body, table, header, and footer paragraphs in a stable order."""
    for part, paragraph, _ in _iter_docx_text_units_with_context(document):
        yield part, paragraph


class LocalLinearSemanticModel:
    """Small local text classifier loaded from a JSON model artifact."""

    def __init__(self, model_path: Path, device_preference: str = "AUTO"):
        self.model_path = model_path
        try:
            payload = json.loads(model_path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise LocalShieldError("MODEL_NOT_FOUND", f"本地语义模型不存在：{model_path}") from exc
        except json.JSONDecodeError as exc:
            raise LocalShieldError("MODEL_INVALID", f"本地语义模型 JSON 无效：{exc}") from exc
        self.name = payload.get("name", "localshield-context-risk-v2")
        self.version = payload.get("version", "1.0")
        self.bias = float(payload.get("bias", -2.0))
        self.scale = float(payload.get("scale", 1.0))
        self.weights: dict[str, float] = {str(k).lower(): float(v) for k, v in payload.get("weights", {}).items()}
        self.high_threshold = float(payload.get("high_threshold", 0.72))
        self.medium_threshold = float(payload.get("medium_threshold", 0.42))
        self.feature_schema = str(payload.get("feature_schema", "substring-v1"))
        scale = max(self.scale, 0.01)
        self.executor = LinearSemanticExecutor(
            features=list(self.weights.keys()),
            weights=[weight / scale for weight in self.weights.values()],
            bias=self.bias / scale,
            device_preference=device_preference,
        )

    def predict(self, text: str, destination: str, action: str) -> dict[str, Any]:
        if self.feature_schema == "word-char-ngram-v1":
            extracted = extract_text_features(text)
            matched_features = [feature for feature in self.weights if feature in extracted]
        else:
            lower = text.lower()
            matched_features = [feature for feature in self.weights if feature in lower]
        active_features = set(matched_features)
        probability = self.executor.infer(active_features)
        if destination in {"public_web", "public_repo", "external_cloud", "external_partner"}:
            probability = min(1.0, probability + 0.08)
        if action in {"upload", "publish", "share", "send", "commit"}:
            probability = min(1.0, probability + 0.05)
        if probability >= self.high_threshold:
            label = "high"
        elif probability >= self.medium_threshold:
            label = "medium"
        else:
            label = "low"
        return {
            "label": label,
            "probability": round(probability, 4),
            "features": matched_features[:8],
            "backend": self.executor.backend,
            "model": self.name,
            "version": self.version,
            "local": True,
        }

    def runtime_info(self) -> dict[str, Any]:
        return self.executor.info()


SECRET_PATTERNS: list[tuple[str, str, str, str]] = [
    ("PRIVATE_KEY", r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----", "credential", "critical"),
    ("AWS_ACCESS_KEY", r"\bAKIA[0-9A-Z]{16}\b", "credential", "critical"),
    ("GITHUB_TOKEN", r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b", "credential", "critical"),
    ("GENERIC_TOKEN", r"(?i)\b(?:api[_ -]?key|access[_ -]?token|secret|password|passwd|private[_ -]?key)\b\s*[:=]\s*[\"']?([A-Za-z0-9_./+=-]{8,})", "credential", "critical"),
    ("JWT", r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b", "credential", "critical"),
]
PII_PATTERNS: list[tuple[str, str, str, str]] = [
    ("EMAIL", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "personal", "high"),
    ("CN_PHONE", r"(?<!\d)1[3-9]\d{9}(?!\d)", "personal", "high"),
    ("CN_ID_CARD", r"(?<!\d)[1-9]\d{5}(?:18|19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[0-9Xx](?!\d)", "personal", "high"),
]
FINANCIAL_PATTERN = re.compile(r"(?P<label>合同金额|报价|总价|结算金额|付款金额|预算)\s*[:：]?\s*(?P<amount>(?:人民币|RMB|￥|¥)?\s*[\d,]+(?:\.\d+)?\s*(?:万|元)?)", re.IGNORECASE)
BANK_ACCOUNT_PATTERN = re.compile(
    r"(?:银行账户|银行账号|收款账户|收款账号|银行卡号|账号)\s*[:：]?\s*(?P<value>\d(?:[ -]?\d){15,24})",
    re.IGNORECASE,
)
BANK_ACCOUNT_VALUE_PATTERN = re.compile(r"(?<!\d)(?P<value>\d(?:[ -]?\d){15,24})(?!\d)")
BANK_CARD_PATTERN = re.compile(r"(?<!\d)(?P<value>\d{16,19})(?!\d)")
USCC_PATTERN = re.compile(r"(?<![0-9A-Z])(?P<value>[159Y][1239][0-9A-HJ-NPQRTUWXY]{16})(?![0-9A-Z])", re.IGNORECASE)
CERTIFICATE_PATTERN = re.compile(
    r"(?:资质证书编号|认证证书编号|许可证编号|证书编号|证书号)\s*[:：]?\s*(?P<value>[A-Z0-9][A-Z0-9._/-]{5,31})",
    re.IGNORECASE,
)
CERTIFICATE_VALUE_PATTERN = re.compile(r"(?<![\w])(?P<value>[A-Z0-9][A-Z0-9._/-]{5,31})(?![\w])", re.IGNORECASE)
MONEY_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_])(?P<amount>(?:(?:人民币|RMB|￥|¥)\s*[-+]?\d[\d,]*(?:\.\d+)?(?:\s*(?:万元|万|元))?|[-+]?\d[\d,]*(?:\.\d+)?\s*(?:人民币|RMB|万元|元|万)))(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
PLAIN_AMOUNT_PATTERN = re.compile(r"^\s*(?P<amount>\d[\d,]*(?:\.\d{1,2})?)\s*$")
ORG_PATTERN = re.compile(
    r"(?<![\w])(?P<organization>[\u4e00-\u9fffA-Za-z0-9（）()·&.]{2,40}(?:有限责任公司|股份有限公司|有限公司|集团公司|集团|公司))(?![\w])"
)
IDENTIFIER_PATTERN = re.compile(
    r"(?:报价编号|报价单号|合同编号|合同号|订单编号|订单号|项目编号)\s*[:：]?\s*(?P<value>[A-Za-z0-9][A-Za-z0-9_/-]{3,})",
    re.IGNORECASE,
)
ID_VALUE_PATTERN = re.compile(r"(?<![\w])(?P<value>[A-Za-z0-9][A-Za-z0-9_/-]{3,})(?![\w])")
DATE_PATTERN = re.compile(r"(?<!\d)(?:20\d{2}[年/-]\d{1,2}[月/-]\d{1,2}(?:日)?|20\d{2}\.\d{1,2}\.\d{1,2})(?!\d)")
TABLE_FINANCIAL_LABELS = {"单价", "金额", "总价", "合同金额", "报价", "含税合计", "未税小计", "未税金额", "税额", "增值税", "增值税额", "税金", "预算", "付款金额", "结算金额"}
TABLE_ID_LABELS = {"报价编号", "报价单号", "合同编号", "合同号", "订单编号", "订单号", "项目编号"}
TABLE_DATE_LABELS = {"报价日期", "有效期", "交付日期", "合同日期", "签署日期", "日期"}
TABLE_ORG_LABELS = {"供应商", "客户", "客户名称", "供应商名称", "甲方", "乙方", "收款方", "收款账户名", "开户名", "开票方"}
TABLE_BANK_LABELS = {"银行账户", "银行账号", "收款账户", "收款账号", "银行卡号", "账号"}
TABLE_USCC_LABELS = {"统一社会信用代码", "社会信用代码", "统一信用代码"}
TABLE_CERTIFICATE_LABELS = {"资质证书编号", "认证证书编号", "许可证编号", "证书编号", "证书号"}
TABLE_CONTEXT_LABELS = (
    TABLE_FINANCIAL_LABELS
    | TABLE_ID_LABELS
    | TABLE_DATE_LABELS
    | TABLE_ORG_LABELS
    | TABLE_BANK_LABELS
    | TABLE_USCC_LABELS
    | TABLE_CERTIFICATE_LABELS
)
ORG_GENERIC_EXCLUSIONS = {"本公司", "我公司", "贵公司", "该公司", "公司的", "我们公司"}


def _normalize_table_label(value: str) -> str:
    value = str(value or "").replace("\n", " ").strip()
    value = re.sub(r"\s*[:：]\s*$", "", value)
    value = re.sub(r"^(增值税额?|税额|税金)\s*[（(]\s*\d+(?:\.\d+)?\s*[%％]\s*[）)]$", r"\1", value)
    return re.sub(r"\s*[（(](?:元|人民币|RMB)[）)]\s*$", "", value, flags=re.IGNORECASE)


def _infer_pdf_table_contexts(lines: list[str], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Infer key/value pairs from PDF text geometry without changing page content."""
    contexts: list[dict[str, Any]] = [{} for _ in lines]
    for index, line in enumerate(lines):
        normalized = _normalize_table_label(line)
        record = records[index] if index < len(records) else {}
        page = int(record.get("page", 0) or 0)
        part = f"pdf.page{page}.line{index + 1}" if page else f"pdf.line{index + 1}"
        inline = re.match(r"^([^:：]{1,32})\s*[:：]\s*(.+)$", line)
        if inline and _normalize_table_label(inline.group(1)) in TABLE_CONTEXT_LABELS:
            contexts[index] = {
                "part": part,
                "table": f"pdf.page{page}.key_value",
                "field_label": _normalize_table_label(inline.group(1)),
                "role": "value",
                "label_span": [inline.start(1), inline.end(1)],
            }
            continue
        if normalized not in TABLE_CONTEXT_LABELS:
            continue
        contexts[index] = {
            "part": part,
            "table": f"pdf.page{page}.key_value",
            "field_label": normalized,
            "role": "label",
            "label_span": [0, len(line)],
        }
        bbox = record.get("bbox")
        if not isinstance(bbox, list) or len(bbox) != 4:
            continue
        x0, y0, x1, y1 = (float(value) for value in bbox)
        center_y = (y0 + y1) / 2
        candidates: list[tuple[float, float, int]] = []
        for candidate_index, candidate in enumerate(records):
            if candidate_index == index or int(candidate.get("page", 0) or 0) != page:
                continue
            candidate_bbox = candidate.get("bbox")
            if not isinstance(candidate_bbox, list) or len(candidate_bbox) != 4:
                continue
            cx0, cy0, _cx1, cy1 = (float(value) for value in candidate_bbox)
            candidate_center_y = (cy0 + cy1) / 2
            vertical_tolerance = max(y1 - y0, cy1 - cy0, 2.0) * 0.6
            if cx0 <= x1 or abs(candidate_center_y - center_y) > vertical_tolerance:
                continue
            candidates.append((abs(candidate_center_y - center_y), cx0 - x1, candidate_index))
        if candidates:
            value_index = min(candidates)[2]
            if _normalize_table_label(lines[value_index]) in TABLE_CONTEXT_LABELS:
                continue
            value_record = records[value_index]
            value_page = int(value_record.get("page", page) or page)
            contexts[value_index] = {
                "part": f"pdf.page{value_page}.line{value_index + 1}",
                "table": f"pdf.page{page}.key_value",
                "field_label": normalized,
                "role": "value",
                "label_line": index + 1,
            }
    return contexts


def _is_allowlisted(kind: str, match: re.Match[str], allowlist: list[str]) -> bool:
    """Match allowlist entries exactly, with an explicit email-domain case."""
    candidates = [match.group(0).strip().lower()]
    if kind == "EMAIL":
        candidates.append(match.group(0).rsplit("@", 1)[-1].lower())
    elif kind == "GENERIC_TOKEN" and match.lastindex:
        candidates.append(match.group(1).strip().strip("'\"").lower())
    return any(candidate == item for item in allowlist for candidate in candidates)


def _finding_from_match(
    kind: str,
    category: str,
    severity: str,
    match: re.Match[str],
    line_no: int,
    page_no: Optional[int],
    reason: str,
    source: str,
    part: Optional[str] = None,
    group: Optional[str | int] = None,
) -> Finding:
    start, end = match.span(group) if group else match.span()
    matched_text = match.group(group) if group else match.group(0)
    return Finding(
        finding_type=kind,
        category=category,
        severity=severity,
        confidence=0.99 if severity == "critical" else 0.96,
        location=Location(line_no=line_no, start=start, end=end, page_no=page_no, part=part),
        matched_text=matched_text,
        reason=reason,
        source=source,
    )


def _context_value_match(line: str, context: dict[str, Any], pattern: re.Pattern[str]) -> Optional[re.Match[str]]:
    """Match a pattern only when a DOCX/PDF table field identifies its value."""
    field_label = str(context.get("field_label") or "").strip()
    column_header = str(context.get("column_header") or "").strip()
    label = field_label if field_label in TABLE_CONTEXT_LABELS else column_header
    if not label:
        return None
    if pattern is MONEY_PATTERN and label not in TABLE_FINANCIAL_LABELS:
        return None
    if pattern is IDENTIFIER_PATTERN and label not in TABLE_ID_LABELS:
        return None
    if pattern is DATE_PATTERN and label not in TABLE_DATE_LABELS:
        return None
    if pattern is ORG_PATTERN and label not in TABLE_ORG_LABELS:
        return None
    if pattern is BANK_ACCOUNT_VALUE_PATTERN and label not in TABLE_BANK_LABELS:
        return None
    if pattern is USCC_PATTERN and label not in TABLE_USCC_LABELS:
        return None
    if pattern is CERTIFICATE_VALUE_PATTERN and label not in TABLE_CERTIFICATE_LABELS:
        return None
    return pattern.search(line)


def _valid_org_match(match: Optional[re.Match[str]]) -> bool:
    return bool(match and match.group("organization").strip() not in ORG_GENERIC_EXCLUSIONS)


def _is_structural_label_match(line: str, context: dict[str, Any], match: re.Match[str]) -> bool:
    """Return true only when a policy keyword is part of a table field label."""
    if not context.get("table"):
        return False
    if context.get("role") == "label":
        return True
    label = context.get("field_label") or context.get("column_header")
    if label in TABLE_DATE_LABELS and match.group(0) in {"报价", "报价有效期", "有效期"}:
        descriptor = re.match(r"\s*(?:报价)?有效期(?:至|为|截止)?\s*", line)
        if descriptor and match.end() <= descriptor.end():
            return True
    span = context.get("label_span")
    if isinstance(span, (list, tuple)) and len(span) == 2:
        try:
            return match.start() >= int(span[0]) and match.end() <= int(span[1])
        except (TypeError, ValueError):
            pass
    return _normalize_table_label(line) in TABLE_CONTEXT_LABELS


def _overlaps_existing(findings: list[Finding], line_no: int, start: int, end: int, finding_types: set[str]) -> bool:
    return any(
        finding.location.line_no == line_no
        and finding.finding_type in finding_types
        and start < finding.location.end
        and end > finding.location.start
        for finding in findings
    )


def scan_content(
    content: ExtractedContent,
    model: LocalLinearSemanticModel,
    request: dict[str, Any],
    policy: dict[str, Any],
    include_model_trace: bool = False,
) -> tuple[list[Finding], list[dict[str, Any]]]:
    findings: list[Finding] = []
    model_trace: list[dict[str, Any]] = []
    allowlist = [str(x).lower() for x in policy.get("allowlist", [])]
    confidential_keywords = [str(x) for x in policy.get("confidential_keywords", [])]
    semantic_min_probability = float(policy.get("semantic_min_probability", 0.85))
    semantic_auto_redact = bool(policy.get("semantic_auto_redact", False))
    source_contexts = content.metadata.get("docx_contexts") or content.metadata.get("pdf_contexts") or []
    for line_index, line in enumerate(content.lines):
        line_no = line_index + 1
        location = content.locations[line_index] if line_index < len(content.locations) else Location(line_no)
        page_no = location.page_no
        part = location.part
        context = source_contexts[line_index] if line_index < len(source_contexts) and isinstance(source_contexts[line_index], dict) else {}
        # Sanitized artifacts use equal-length star masks. Treat those masks
        # like the legacy marker so the contextual model does not rediscover
        # a risk from the surrounding label after the secret is gone.
        contains_redaction = bool(content.metadata.get("sanitized")) or bool(
            re.search(r"\[REDACTED:[^\]]+\]", line, flags=re.IGNORECASE)
            or re.search(r"\*{2,}", line)
        )
        semantic_line = re.sub(r"\[REDACTED:[^\]]+\]", "", line, flags=re.IGNORECASE)
        lower_line = semantic_line.lower()
        for kind, pattern, category, severity in SECRET_PATTERNS + PII_PATTERNS:
            for match in re.finditer(pattern, line):
                matched_lower = match.group(0).lower()
                if _is_allowlisted(kind, match, allowlist):
                    continue
                findings.append(_finding_from_match(kind, category, severity, match, line_no, page_no, f"命中 {kind} 检测规则。", "rule", part))
        for financial_match in re.finditer(FINANCIAL_PATTERN, line):
            findings.append(_finding_from_match("FINANCIAL_AMOUNT", "financial", "medium", financial_match, line_no, page_no, "命中财务金额上下文规则。", "rule", part, "amount"))
        for money_match in MONEY_PATTERN.finditer(line):
            if not _overlaps_existing(findings, line_no, *money_match.span("amount"), {"FINANCIAL_AMOUNT"}):
                findings.append(_finding_from_match("FINANCIAL_AMOUNT", "financial", "medium", money_match, line_no, page_no, "命中显式币种金额规则。", "rule", part, "amount"))
        for account_match in re.finditer(BANK_ACCOUNT_PATTERN, line):
            findings.append(_finding_from_match("BANK_ACCOUNT", "financial", "high", account_match, line_no, page_no, "命中银行账户上下文规则。", "rule", part, "value"))
        for uscc_match in re.finditer(USCC_PATTERN, line):
            findings.append(_finding_from_match("UNIFIED_SOCIAL_CREDIT_CODE", "confidential", "high", uscc_match, line_no, page_no, "命中统一社会信用代码规则。", "rule", part, "value"))
        for certificate_match in re.finditer(CERTIFICATE_PATTERN, line):
            findings.append(_finding_from_match("CERTIFICATE_IDENTIFIER", "confidential", "high", certificate_match, line_no, page_no, "命中证书编号上下文规则。", "rule", part, "value"))
        # Table cells often contain only the value, so same-line labels cannot
        # be used. Use the extracted DOCX/PDF field metadata.
        field_label = str(context.get("field_label") or "").strip()
        column_header = str(context.get("column_header") or "").strip()
        table_label = field_label if field_label in TABLE_CONTEXT_LABELS else column_header
        for kind, pattern, category, severity, reason in (
            ("ORGANIZATION", ORG_PATTERN, "confidential", "high", "命中组织/公司名称规则。"),
            ("FINANCIAL_AMOUNT", MONEY_PATTERN, "financial", "medium", "命中财务表格字段规则。"),
            ("CONTRACT_IDENTIFIER", IDENTIFIER_PATTERN, "confidential", "medium", "命中合同/报价编号规则。"),
            ("SENSITIVE_DATE", DATE_PATTERN, "confidential", "medium", "命中敏感日期字段规则。"),
            ("BANK_ACCOUNT", BANK_ACCOUNT_VALUE_PATTERN, "financial", "high", "命中银行账户表格字段规则。"),
            ("UNIFIED_SOCIAL_CREDIT_CODE", USCC_PATTERN, "confidential", "high", "命中统一社会信用代码表格字段规则。"),
            ("CERTIFICATE_IDENTIFIER", CERTIFICATE_VALUE_PATTERN, "confidential", "high", "命中证书编号表格字段规则。"),
        ):
            context_match = _context_value_match(line, context, pattern)
            if kind == "ORGANIZATION" and not _valid_org_match(context_match):
                context_match = None
            if kind == "CONTRACT_IDENTIFIER" and table_label in TABLE_ID_LABELS:
                context_match = ID_VALUE_PATTERN.search(line)
            if context_match and not (kind == "FINANCIAL_AMOUNT" and _overlaps_existing(findings, line_no, *context_match.span("amount"), {kind})):
                group = (
                    "organization" if kind == "ORGANIZATION"
                    else "amount" if kind == "FINANCIAL_AMOUNT"
                    else "value" if kind in {"CONTRACT_IDENTIFIER", "BANK_ACCOUNT", "UNIFIED_SOCIAL_CREDIT_CODE", "CERTIFICATE_IDENTIFIER"}
                    else None
                )
                findings.append(_finding_from_match(kind, category, severity, context_match, line_no, page_no, reason, "table_rule", part, group))
        plain_amount = (
            PLAIN_AMOUNT_PATTERN.fullmatch(line)
            if table_label in TABLE_FINANCIAL_LABELS
            else None
        )
        if plain_amount and not MONEY_PATTERN.search(line):
            findings.append(_finding_from_match("FINANCIAL_AMOUNT", "financial", "medium", plain_amount, line_no, page_no, "命中财务表格字段规则。", "table_rule", part, "amount"))
        for bank_match in BANK_CARD_PATTERN.finditer(line):
            start, end = bank_match.span("value")
            if not _overlaps_existing(findings, line_no, start, end, {"CN_ID_CARD", "BANK_ACCOUNT"}):
                findings.append(_finding_from_match("BANK_ACCOUNT", "financial", "high", bank_match, line_no, page_no, "命中银行账号确定性规则。", "rule", part, "value"))
        # Organization names and structured identifiers can also be present in
        # ordinary text outside tables.
        if not context.get("table"):
            org_match = ORG_PATTERN.search(line)
            if _valid_org_match(org_match):
                findings.append(_finding_from_match("ORGANIZATION", "confidential", "high", org_match, line_no, page_no, "命中组织/公司名称规则。", "rule", part, "organization"))
            identifier_match = IDENTIFIER_PATTERN.search(line)
            if identifier_match:
                findings.append(_finding_from_match("CONTRACT_IDENTIFIER", "confidential", "medium", identifier_match, line_no, page_no, "命中合同/报价编号规则。", "rule", part, "value"))
            if re.search(r"(?:报价日期|有效期|交付日期|合同日期|签署日期)\s*[:：]", line):
                date_match = DATE_PATTERN.search(line)
                if date_match:
                    findings.append(_finding_from_match("SENSITIVE_DATE", "confidential", "medium", date_match, line_no, page_no, "命中敏感日期字段规则。", "rule", part))
        for keyword in confidential_keywords:
            keyword_match = re.search(re.escape(keyword), line, flags=re.IGNORECASE) if keyword else None
            if keyword_match and _is_structural_label_match(line, context, keyword_match):
                # Table labels describe the protected value; masking the label
                # would destroy the document's usable structure.
                keyword_match = None
            if keyword_match:
                findings.append(Finding(
                    finding_type="CONFIDENTIAL_CONTEXT",
                    category="confidential",
                    severity="medium",
                    confidence=0.88,
                    location=Location(line_no=line_no, start=keyword_match.start(), end=keyword_match.end(), page_no=page_no, part=part),
                    matched_text=keyword_match.group(0),
                    reason=f"检测到企业策略关键词：{keyword}。",
                    source="policy",
                ))
                break
        prediction = model.predict(semantic_line, request.get("destination", "unknown"), request.get("action", "audit"))
        if include_model_trace:
            model_trace.append({"line": line_no, **prediction})
        if not contains_redaction and prediction["probability"] >= semantic_min_probability and prediction["label"] in {"medium", "high"} and not any(f.location.line_no == line_no and f.category in {"credential", "personal", "financial", "confidential"} for f in findings):
            findings.append(Finding(
                finding_type="SEMANTIC_CONFIDENTIAL_CONTEXT",
                category="confidential",
                severity="high" if prediction["label"] == "high" else "medium",
                confidence=float(prediction["probability"]),
                location=Location(line_no=line_no, start=0, end=len(line), page_no=page_no, part=part),
                matched_text=line,
                reason="本地语义模型判断该行包含可能的敏感业务上下文。",
                source="local_model",
                redaction=semantic_auto_redact,
            ))
    unique: dict[tuple[Any, ...], Finding] = {}
    for finding in findings:
        key = (finding.finding_type, finding.location.part, finding.location.line_no, finding.location.start, finding.location.end)
        existing = unique.get(key)
        if existing is None or finding.confidence > existing.confidence:
            unique[key] = finding
    return list(unique.values()), model_trace


def _residual_currency_findings(content: ExtractedContent) -> list[Finding]:
    """Secondary safety net, independent of primary regex and table metadata.

    This intentionally checks explicit currency only. It is not proof that
    arbitrary confidential values or image content have been removed.
    """
    pattern = re.compile(
        r"(?:[¥￥]|人民币|RMB)\s*[-+]?\d[\d,]*(?:\.\d+)?"
        r"|(?<![\dA-Za-z_])[-+]?\d[\d,]*(?:\.\d+)?\s*(?:万元|元|人民币|RMB)",
        re.IGNORECASE,
    )
    findings = []
    for index, line in enumerate(content.lines):
        location = content.locations[index] if index < len(content.locations) else Location(index + 1)
        for match in pattern.finditer(line):
            findings.append(_finding_from_match(
                "FINANCIAL_AMOUNT", "financial", "medium", match, index + 1,
                location.page_no, "独立复核发现副本仍含显式币种金额，需人工确认。",
                "residual_currency_check", location.part,
            ))
    return findings


def _factor(mapping: dict[str, Any], key: str, default: float = 1.0) -> float:
    try:
        return float(mapping.get(key, default))
    except (TypeError, ValueError):
        return default


def evaluate_findings(findings: list[Finding], request: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    severity_weights = policy.get("severity_weights", {"critical": 6.0, "high": 4.0, "medium": 2.0, "low": 1.0})
    action_factors = policy.get("action_factors", {})
    destination_factors = policy.get("destination_factors", {})
    action = request.get("action", "audit")
    destination = request.get("destination", "unknown")
    action_factor = _factor(action_factors, action)
    destination_factor = _factor(destination_factors, destination)
    score = 0.0
    critical = False
    for finding in findings:
        weight = _factor(severity_weights, finding.severity, 1.0)
        score += weight * finding.confidence * action_factor * destination_factor
        critical = critical or finding.severity == "critical"
    score = round(score, 2)
    block_score = float(policy.get("block_score", 4.5))
    warn_score = float(policy.get("warn_score", 1.8))
    if critical or score >= block_score:
        decision = "BLOCK"
        risk_level = "high"
        next_action = "use_sanitized_copy_or_request_policy_exception"
    elif score >= warn_score:
        decision = "WARN"
        risk_level = "medium"
        next_action = "request_user_confirmation"
    else:
        decision = "PASS"
        risk_level = "low"
        next_action = "continue_with_original"
    effective = "AUDIT" if request.get("mode") == "audit" else decision
    return {
        "decision": decision,
        "effective_decision": effective,
        "risk_level": risk_level,
        "risk_score": score,
        "next_action": next_action,
        "factors": {"action": action_factor, "destination": destination_factor},
    }


def _safe_filename(value: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return name or "inline_input"


def _redact_lines(lines: list[str], findings: Iterable[Finding]) -> tuple[list[str], int]:
    by_line: dict[int, list[tuple[int, int]]] = {}
    count = 0
    for finding in findings:
        if not finding.redaction:
            continue
        line_no = finding.location.line_no
        if line_no < 1 or line_no > len(lines):
            continue
        line = lines[line_no - 1]
        start = max(0, min(len(line), int(finding.location.start)))
        end = max(start, min(len(line), int(finding.location.end)))
        if start == end and line:
            start, end = 0, len(line)
        by_line.setdefault(line_no, []).append((start, end))
        count += 1
    result = list(lines)
    for line_no, spans in by_line.items():
        line = result[line_no - 1]
        merged: list[list[int]] = []
        for start, end in sorted(spans):
            if not merged or start > merged[-1][1]:
                merged.append([start, end])
            else:
                merged[-1][1] = max(merged[-1][1], end)
        cursor = 0
        chunks: list[str] = []
        for start, end in merged:
            chunks.append(line[cursor:start])
            chunks.append("*" * (end - start))
            cursor = end
        chunks.append(line[cursor:])
        result[line_no - 1] = "".join(chunks)
    return result, count


def _pdf_line_bbox(content: ExtractedContent, line_no: int, page_no: int, fitz: Any) -> Optional[Any]:
    records = content.metadata.get("pdf_lines", [])
    index = line_no - 1
    if index < 0 or index >= len(records):
        return None
    record = records[index]
    if int(record.get("page", -1)) != page_no or not record.get("bbox"):
        return None
    try:
        return fitz.Rect(record["bbox"])
    except (TypeError, ValueError):
        return None


def _sanitize_pdf(content: ExtractedContent, findings: list[Finding], output_path: Path) -> int:
    """Redact the original PDF while retaining its document format.

    Each finding is located on its original page. If a text search cannot
    locate it reliably, the operation fails closed rather than emitting a PDF
    that might still contain the sensitive value.
    """
    fitz = _load_pdf_library()
    document = None
    redactions_by_page: dict[int, list[tuple[Any, int]]] = {}
    count = 0
    try:
        document = fitz.open(stream=content.source_bytes, filetype="pdf")
        for finding in findings:
            if not finding.redaction:
                continue
            page_no = finding.location.page_no
            if page_no is None or page_no < 1 or page_no > document.page_count:
                raise LocalShieldError(
                    "PDF_SANITIZE_FAILED",
                    "PDF 脱敏无法确认敏感内容所在页面。",
                    {"finding_id": finding.finding_id, "page": page_no},
                )
            page = document.load_page(page_no - 1)
            line = content.lines[finding.location.line_no - 1] if 0 < finding.location.line_no <= len(content.lines) else ""
            line_bbox = _pdf_line_bbox(content, finding.location.line_no, page_no, fitz)
            query = finding.matched_text.replace("\r", " ").replace("\n", " ").strip()
            rectangles = list(page.search_for(query)) if query else []
            if line_bbox is not None:
                in_line = [rect for rect in rectangles if rect.intersects(line_bbox)]
                if in_line:
                    rectangles = in_line
            if not rectangles and line_bbox is not None and (
                finding.location.start <= 0 and finding.location.end >= len(line)
            ):
                rectangles = [line_bbox]
            if not rectangles:
                raise LocalShieldError(
                    "PDF_SANITIZE_FAILED",
                    "PDF 脱敏无法可靠定位敏感文本，已停止生成副本。",
                    {"finding_id": finding.finding_id, "page": page_no, "text_length": len(finding.matched_text)},
                )
            # A repeated phrase can produce several hits. Restrict it to the
            # source line and use the occurrence corresponding to the finding's
            # character offset when the extracted line provides that context.
            if len(rectangles) > 1 and query and line:
                occurrences = [match.start() for match in re.finditer(re.escape(query), line)]
                ordinal = sum(start <= finding.location.start for start in occurrences) - 1
                if ordinal >= 0:
                    rectangles = [rectangles[min(ordinal, len(rectangles) - 1)]]
            rect = rectangles[0]
            redactions_by_page.setdefault(page_no, []).append((rect, len(finding.matched_text)))
            count += 1

        for page_no, items in redactions_by_page.items():
            page = document.load_page(page_no - 1)
            merged: list[list[Any]] = []
            for rect, text_length in sorted(items, key=lambda item: (item[0].y0, item[0].x0)):
                if merged and rect.intersects(merged[-1][0]):
                    merged[-1][0] |= rect
                    merged[-1][1] = max(merged[-1][1], text_length)
                else:
                    merged.append([rect, text_length])
            for rect, text_length in merged:
                page.add_redact_annot(
                    rect,
                    text="*" * max(1, text_length),
                    fill=(1, 1, 1),
                    text_color=(0, 0, 0),
                )
            page.apply_redactions()

        output_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = output_path.with_name(f".{output_path.name}.{uuid.uuid4().hex}.tmp")
        try:
            document.save(str(temporary), garbage=4, deflate=True)
            os.replace(temporary, output_path)
        finally:
            temporary.unlink(missing_ok=True)
        return count
    except LocalShieldError:
        raise
    except Exception as exc:
        raise LocalShieldError("PDF_SANITIZE_FAILED", f"PDF 脱敏失败：{exc}") from exc
    finally:
        if document is not None:
            document.close()


def _write_artifacts(content: ExtractedContent, findings: list[Finding], output_dir: Path, request_id: str) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_dir = output_dir / request_id
    artifact_dir.mkdir()
    base = _safe_filename(Path(content.source_name).stem)
    redacted_count = 0
    if content.source_format == "docx_text":
        sanitized_name = f"{base}.sanitized.docx"
        artifact_kind = "docx"
        sanitized_path = artifact_dir / sanitized_name
        redacted_count = _sanitize_docx(content, findings, sanitized_path)
    elif content.source_format == "pdf_text":
        sanitized_name = f"{base}.sanitized.pdf"
        artifact_kind = "pdf"
        sanitized_path = artifact_dir / sanitized_name
        redacted_count = _sanitize_pdf(content, findings, sanitized_path)
    else:
        ext = Path(content.source_name).suffix or ".txt"
        sanitized_name = f"{base}.sanitized{ext}"
        artifact_kind = "same_format_text"
        sanitized_lines, redacted_count = _redact_lines(content.lines, findings)
        sanitized_path = artifact_dir / sanitized_name
        _atomic_write_bytes(sanitized_path, _encode_text_output(content, sanitized_lines))
    audit_name = f"audit_{request_id}.json"
    audit_path = artifact_dir / audit_name
    return {
        "sanitized_file": str(sanitized_path),
        "sanitized_artifact_kind": artifact_kind,
        "redacted_count": redacted_count,
        "audit_file": str(audit_path),
    }


def _sanitize_docx(content: ExtractedContent, findings: list[Finding], output_path: Path) -> int:
    if not content.source_path:
        raise LocalShieldError("DOCX_SOURCE_MISSING", "DOCX 脱敏需要原始文件路径。")
    try:
        from docx import Document
    except ImportError as exc:
        raise LocalShieldError("DOCX_DEPENDENCY_MISSING", "处理 DOCX 需要安装 python-docx。", {"package": "python-docx"}) from exc
    sanitized_lines, redacted_count = _redact_lines(content.lines, findings)
    try:
        document = Document(io.BytesIO(content.source_bytes))
        units = list(_iter_docx_text_units(document))
        if len(units) != len(content.lines):
            raise LocalShieldError("DOCX_STRUCTURE_CHANGED", "DOCX 在检查和脱敏之间发生结构变化。")
        for index, (_, paragraph) in enumerate(units):
            sanitized_text = sanitized_lines[index]
            if paragraph.text == sanitized_text:
                continue
            runs = list(paragraph.runs)
            original_run_text = "".join(run.text or "" for run in runs)
            if runs and original_run_text == paragraph.text and len(original_run_text) == len(sanitized_text):
                cursor = 0
                for run in runs:
                    run_length = len(run.text or "")
                    run.text = sanitized_text[cursor : cursor + run_length]
                    cursor += run_length
            else:
                # Hyperlinks and a few advanced Word objects are not exposed
                # as ordinary runs by python-docx. Keep the valid DOCX output
                # and fall back to paragraph replacement for those rare cases.
                paragraph.text = sanitized_text
        buffer = io.BytesIO()
        document.save(buffer)
        _atomic_write_bytes(output_path, buffer.getvalue())
        return redacted_count
    except LocalShieldError:
        raise
    except Exception as exc:
        raise LocalShieldError("DOCX_SANITIZE_FAILED", f"DOCX 脱敏失败：{exc}") from exc


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("xb") as handle:
            handle.write(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _atomic_write_text(path: Path, text: str) -> None:
    _atomic_write_bytes(path, text.encode("utf-8"))


def _encode_text_output(content: ExtractedContent, lines: list[str]) -> bytes:
    """Rebuild text with the input's line endings and encoding marker."""
    endings = content.metadata.get("line_endings", [])
    if not isinstance(endings, list):
        endings = []
    chunks: list[str] = []
    for index, line in enumerate(lines):
        chunks.append(line)
        if index < len(endings):
            chunks.append(str(endings[index]))
    rendered = "".join(chunks)
    encoding = str(content.metadata.get("encoding") or "utf-8")
    try:
        return rendered.encode(encoding)
    except (LookupError, UnicodeEncodeError):
        # Sanitization never introduces non-ASCII characters, but a malformed
        # metadata value must not prevent emitting a safe UTF-8 copy.
        return rendered.encode("utf-8")


def _validate_finding_output_consistency(
    input_content: ExtractedContent,
    sanitized_content: ExtractedContent,
    findings: list[Finding],
    recheck_findings: list[Finding],
) -> dict[str, Any]:
    """Verify that every automatic target was removed from the emitted copy."""
    input_text = "\n".join(input_content.lines)
    output_text = "\n".join(sanitized_content.lines)
    grouped: dict[str, list[Finding]] = {}
    manual_findings: list[Finding] = []
    for finding in findings:
        if not finding.redaction:
            manual_findings.append(finding)
            continue
        if finding.matched_text:
            grouped.setdefault(finding.matched_text, []).append(finding)

    checks: list[dict[str, Any]] = []
    failed_ids: set[str] = set()
    verified_ids: set[str] = set()
    for matched_text, matched_findings in grouped.items():
        target_spans = {
            (
                finding.location.part,
                finding.location.page_no,
                finding.location.line_no,
                finding.location.start,
                finding.location.end,
            )
            for finding in matched_findings
        }
        input_occurrences = input_text.count(matched_text)
        output_occurrences = output_text.count(matched_text)
        expected_maximum = max(0, input_occurrences - len(target_spans))
        passed = output_occurrences <= expected_maximum
        finding_ids = sorted(finding.finding_id for finding in matched_findings)
        if passed:
            verified_ids.update(finding_ids)
        else:
            failed_ids.update(finding_ids)
        checks.append({
            "finding_ids": finding_ids,
            "finding_types": sorted({finding.finding_type for finding in matched_findings}),
            "target_span_count": len(target_spans),
            "input_occurrence_count": input_occurrences,
            "allowed_output_occurrence_count": expected_maximum,
            "actual_output_occurrence_count": output_occurrences,
            "status": "VERIFIED_REMOVED" if passed else "RESIDUAL_DETECTED",
        })

    empty_target_ids = {
        finding.finding_id for finding in findings if finding.redaction and not finding.matched_text
    }
    failed_ids.update(empty_target_ids)
    post_ids = sorted(finding.finding_id for finding in recheck_findings)
    status = "PASS" if not failed_ids and not manual_findings and not recheck_findings else "REVIEW_REQUIRED"
    return {
        "status": status,
        "redaction_target_finding_count": sum(1 for finding in findings if finding.redaction),
        "verified_removed_finding_count": len(verified_ids),
        "failed_redaction_finding_count": len(failed_ids),
        "failed_redaction_finding_ids": sorted(failed_ids),
        "manual_review_finding_count": len(manual_findings),
        "manual_review_finding_ids": sorted(finding.finding_id for finding in manual_findings),
        "post_sanitization_finding_count": len(recheck_findings),
        "post_sanitization_finding_ids": post_ids,
        "checks": sorted(checks, key=lambda item: item["finding_ids"]),
        "note": "逐项核对原始发现的目标出现次数与脱敏副本；不持久化原始证据。",
    }


def _resolve_config_path(root: Path, candidate: Optional[str], default_dir: str, suffix: str, code: str) -> Path:
    base = (root / default_dir).resolve()
    path = (Path(candidate).expanduser().resolve() if candidate else base / suffix)
    try:
        path.relative_to(base)
    except ValueError as exc:
        raise LocalShieldError(code, f"配置文件必须位于 {base} 目录内。", {"base_dir": str(base)}) from exc
    return path


def load_policy(root: Path, policy_name: str, policy_path: Optional[str] = None) -> tuple[dict[str, Any], str]:
    if policy_path is None and not re.fullmatch(r"[A-Za-z0-9_.-]+", policy_name):
        # Policy names are filenames, not path expressions.
        raise LocalShieldError("POLICY_INVALID_NAME", "策略名必须是 config 目录下的 JSON 文件名。")
    path = _resolve_config_path(root, policy_path, "config", f"{policy_name}.json", "POLICY_OUTSIDE_ROOT")
    if path.suffix.lower() != ".json":
        raise LocalShieldError("POLICY_INVALID_NAME", "策略文件必须是 JSON 文件。")
    if not path.exists():
        raise LocalShieldError("POLICY_NOT_FOUND", f"策略文件不存在：{path}")
    try:
        policy = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise LocalShieldError("POLICY_INVALID", f"策略文件 JSON 无效：{exc}") from exc
    return policy, str(path)


def _coverage_summary(content: ExtractedContent, findings: list[Finding], policy: dict[str, Any]) -> dict[str, Any]:
    deterministic = sum(1 for finding in findings if finding.source != "local_model")
    semantic = sum(1 for finding in findings if finding.source == "local_model")
    manual_review = sum(1 for finding in findings if not finding.redaction)
    limitations: list[str] = []
    if content.source_format == "pdf_text":
        limitations.extend(["image_text_ocr", "encrypted_documents"])
    elif content.source_format == "docx_text":
        limitations.extend(["complex_embedded_objects", "encrypted_documents"])
    else:
        limitations.append("unsupported_file_formats")
    return {
        "deterministic_findings": deterministic,
        "semantic_findings": semantic,
        "auto_redaction_findings": len(findings) - manual_review,
        "manual_review_findings": manual_review,
        "semantic_min_probability": float(policy.get("semantic_min_probability", 0.85)),
        "semantic_auto_redact": bool(policy.get("semantic_auto_redact", False)),
        "unscanned_or_limited": limitations,
        "note": "PASS 仅表示当前检测规则范围内复检通过，不代表不存在未覆盖的敏感实体。",
    }


class LocalShieldEngine:
    """Thread-safe cache that keeps policies and the local model warm."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self._lock = threading.RLock()
        self._models: dict[tuple[str, str, int], LocalLinearSemanticModel] = {}
        self._policies: dict[tuple[str, int], dict[str, Any]] = {}
        self.model_loads = 0
        self.requests = 0

    def get_policy(self, policy_name: str, policy_path: Optional[str] = None) -> tuple[dict[str, Any], str]:
        path = _resolve_config_path(self.root, policy_path, "config", f"{policy_name}.json", "POLICY_OUTSIDE_ROOT")
        if policy_path is None and not re.fullmatch(r"[A-Za-z0-9_.-]+", policy_name):
            raise LocalShieldError("POLICY_INVALID_NAME", "策略名必须是 config 目录下的 JSON 文件名。")
        if path.suffix.lower() != ".json":
            raise LocalShieldError("POLICY_INVALID_NAME", "策略文件必须是 JSON 文件。")
        if not path.exists():
            raise LocalShieldError("POLICY_NOT_FOUND", f"策略文件不存在：{path}")
        key = (str(path), path.stat().st_mtime_ns)
        with self._lock:
            cached = self._policies.get(key)
            if cached is None:
                cached, resolved = load_policy(self.root, policy_name, str(path))
                self._policies[key] = cached
                return cached, resolved
            return cached, str(path)

    def get_model(self, model_file: Path, device_preference: str) -> LocalLinearSemanticModel:
        if not model_file.exists():
            raise LocalShieldError("MODEL_NOT_FOUND", f"本地语义模型不存在：{model_file}")
        key = (str(model_file), device_preference, model_file.stat().st_mtime_ns)
        with self._lock:
            cached = self._models.get(key)
            if cached is None:
                cached = LocalLinearSemanticModel(model_file, device_preference=device_preference)
                self._models[key] = cached
                self.model_loads += 1
            return cached

    def inspect(self, request: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self.requests += 1
        return inspect_request(request, self.root, engine=self)

    def health(self) -> dict[str, Any]:
        with self._lock:
            return {
                "model_cached": bool(self._models),
                "model_loads": self.model_loads,
                "requests": self.requests,
            }


def inspect_request(request: dict[str, Any], root: Path, engine: Optional[LocalShieldEngine] = None) -> dict[str, Any]:
    request_id = uuid.uuid4().hex
    action = str(request.get("action", "audit"))
    destination = str(request.get("destination", "unknown"))
    mode = str(request.get("mode", "gate"))
    host_profile = str(request.get("host_profile", "generic"))
    if action not in ALLOWED_ACTIONS:
        raise LocalShieldError("INVALID_ACTION", f"不支持的 action：{action}")
    if destination not in ALLOWED_DESTINATIONS:
        raise LocalShieldError("INVALID_DESTINATION", f"不支持的 destination：{destination}")
    if mode not in ALLOWED_MODES:
        raise LocalShieldError("INVALID_MODE", f"不支持的 mode：{mode}")
    if host_profile not in ALLOWED_HOST_PROFILES:
        raise LocalShieldError("INVALID_HOST_PROFILE", f"不支持的 host_profile：{host_profile}")
    policy_name = str(request.get("policy", "default_policy"))
    policy_path_arg = request.get("policy_path")
    if policy_path_arg is not None and not isinstance(policy_path_arg, str):
        raise LocalShieldError("POLICY_INVALID_PATH", "policy_path 必须是字符串。")
    if engine is not None:
        policy, policy_file = engine.get_policy(policy_name, policy_path_arg)
    else:
        policy, policy_file = load_policy(root, policy_name, policy_path_arg)
    model_path_arg = request.get("model_path")
    if model_path_arg is not None and not isinstance(model_path_arg, str):
        raise LocalShieldError("MODEL_INVALID_PATH", "model_path 必须是字符串。")
    model_file = _resolve_config_path(root, model_path_arg, "models", "context-risk-v2.json", "MODEL_OUTSIDE_ROOT")
    if model_file.suffix.lower() != ".json":
        raise LocalShieldError("MODEL_INVALID_PATH", "模型文件必须是 JSON 文件。")
    device_preference = str(request.get("device") or os.environ.get("LOCALSHIELD_DEVICE", "AUTO")).upper()
    if device_preference not in ALLOWED_DEVICES:
        raise LocalShieldError("INVALID_DEVICE", f"不支持的 device：{device_preference}")
    model = engine.get_model(model_file, device_preference) if engine is not None else LocalLinearSemanticModel(model_file, device_preference=device_preference)
    content = extract_content(request.get("input_path"), request.get("text"))
    include_model_trace = request.get("include_model_trace", False)
    if not isinstance(include_model_trace, bool):
        raise LocalShieldError("REQUEST_INVALID", "include_model_trace 必须是布尔值。")
    findings, model_trace = scan_content(
        content,
        model,
        {"action": action, "destination": destination},
        policy,
        include_model_trace=include_model_trace,
    )
    evaluation = evaluate_findings(findings, {"action": action, "destination": destination, "mode": mode}, policy)
    input_risk_score = evaluation["risk_score"]
    unresolved_findings = [finding for finding in findings if not finding.redaction]
    if unresolved_findings and mode != "audit":
        evaluation = {
            **evaluation,
            "effective_decision": "REVIEW_REQUIRED",
            "next_action": "manual_review",
        }
    output_dir_arg = request.get("output_dir")
    if output_dir_arg is not None and not isinstance(output_dir_arg, str):
        raise LocalShieldError("OUTPUT_INVALID_PATH", "output_dir 必须是字符串。")
    output_dir = Path(output_dir_arg or root / "outputs").expanduser().resolve()
    generate_sanitized = request.get("generate_sanitized", True)
    if not isinstance(generate_sanitized, bool):
        raise LocalShieldError("REQUEST_INVALID", "generate_sanitized 必须是布尔值。")
    should_sanitize = generate_sanitized and (
        mode == "sanitize" or (mode == "gate" and evaluation["decision"] == "BLOCK")
    )
    artifacts: dict[str, Any] = {}
    post_sanitization_finding_count: Optional[int] = None
    post_sanitization_risk_score: Optional[float] = None
    post_sanitization_risk_level: Optional[str] = None
    failed_redaction_finding_count: Optional[int] = None
    warnings = list(content.warnings)
    if should_sanitize and findings:
        artifacts = _write_artifacts(content, findings, output_dir, request_id)
        sanitized_content = extract_content(artifacts["sanitized_file"], None)
        # The second gate still runs all deterministic detectors, while the
        # contextual model is prevented from treating a layout engine's
        # reordered mask text as a new business-context finding.
        sanitized_content.metadata["sanitized"] = True
        recheck_findings, _ = scan_content(sanitized_content, model, {"action": action, "destination": destination}, policy)
        residual_findings = _residual_currency_findings(sanitized_content)
        for residual in residual_findings:
            if not _overlaps_existing(recheck_findings, residual.location.line_no,
                                      residual.location.start, residual.location.end, {"FINANCIAL_AMOUNT"}):
                recheck_findings.append(residual)
        recheck = evaluate_findings(recheck_findings, {"action": action, "destination": destination, "mode": "gate"}, policy)
        consistency = _validate_finding_output_consistency(content, sanitized_content, findings, recheck_findings)
        failed_redaction_finding_count = int(consistency["failed_redaction_finding_count"])
        post_sanitization_finding_count = len(recheck_findings)
        post_sanitization_risk_score = recheck["risk_score"]
        post_sanitization_risk_level = recheck["risk_level"]
        if unresolved_findings or consistency["status"] != "PASS" or residual_findings:
            # A semantic/manual-review finding cannot be proven safe merely
            # because the sanitized copy no longer contains the model input.
            # A failed finding/output consistency check also fails closed.
            recheck = {
                **recheck,
                "decision": "REVIEW_REQUIRED",
                "risk_level": "high",
                "next_action": "manual_review",
            }
        if failed_redaction_finding_count:
            warnings.append("脱敏副本未通过发现项与输出项一致性校验，禁止自动外发。")
        if residual_findings:
            warnings.append("独立金额复核发现副本仍含显式币种金额，禁止自动外发，需人工确认。")
        artifacts["sanitized_recheck"] = {
            "decision": recheck["decision"],
            "post_sanitization_risk_level": post_sanitization_risk_level,
            "post_sanitization_risk_score": post_sanitization_risk_score,
            "post_sanitization_finding_count": post_sanitization_finding_count,
            "post_sanitization_finding_types": sorted({finding.finding_type for finding in recheck_findings}),
            "usable": recheck["decision"] == "PASS",
            "manual_review_required": bool(unresolved_findings or failed_redaction_finding_count or recheck_findings),
            "manual_review_finding_count": len(unresolved_findings),
            "failed_redaction_finding_count": failed_redaction_finding_count,
            "finding_output_consistency": consistency,
            "residual_currency_check": {
                "status": "REVIEW_REQUIRED" if residual_findings else "PASS",
                "finding_count": len(residual_findings),
                "scope": "explicit_currency_text_only",
            },
        }
        if recheck["decision"] != "PASS":
            # A failed second gate must never be advertised as a usable copy.
            evaluation = {
                **evaluation,
                "effective_decision": "REVIEW_REQUIRED",
                "next_action": "manual_review",
            }
    result: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "product": "LocalShield",
        "request_id": request_id,
        "request": {
            "action": action,
            "destination": destination,
            "mode": mode,
            "policy": str(request.get("policy", "default_policy")),
            "host_profile": host_profile,
            "device": device_preference,
        },
        "input": {
            "name": content.source_name,
            "path": content.source_path,
            "format": content.source_format,
            "sha256": _sha256(content.source_bytes),
            "line_count": len(content.lines),
        },
        "model": {
            "name": model.name,
            "version": model.version,
            "local": True,
            "model_file": str(model_file),
            **model.runtime_info(),
        },
        "policy_file": policy_file,
        "findings": [finding.to_dict() for finding in findings],
        "model_trace": model_trace if include_model_trace else None,
        "warnings": warnings,
        "artifacts": artifacts,
        "coverage": _coverage_summary(content, findings, policy),
        "analysis_metrics": {
            "input_finding_count": len(findings),
            "input_risk_score": input_risk_score,
            "manual_review_finding_count": len(unresolved_findings),
            "post_sanitization_finding_count": post_sanitization_finding_count,
            "post_sanitization_risk_score": post_sanitization_risk_score,
            "failed_redaction_finding_count": failed_redaction_finding_count,
        },
        **evaluation,
        "risk_score_scope": "original_input",
        "privacy": {
            "network_calls": 0,
            "original_overwritten": False,
            "raw_evidence_persisted": False,
        },
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if should_sanitize and artifacts.get("audit_file"):
        audit_path = Path(artifacts["audit_file"])
        _atomic_write_text(audit_path, json.dumps(result, ensure_ascii=False, indent=2))
    return result


def error_result(error: LocalShieldError) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "product": "LocalShield",
        "decision": "REVIEW_REQUIRED",
        "effective_decision": "REVIEW_REQUIRED",
        "risk_level": "unknown",
        "risk_score": None,
        "next_action": "manual_review",
        "error": {"code": error.code, "message": error.message, "details": error.details},
        "coverage": {
            "deterministic_findings": 0,
            "semantic_findings": 0,
            "auto_redaction_findings": 0,
            "manual_review_findings": 0,
            "unscanned_or_limited": ["input_not_scanned"],
            "note": "输入未完成扫描，必须人工复核。",
        },
        "privacy": {"network_calls": 0, "original_overwritten": False, "raw_evidence_persisted": False},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
