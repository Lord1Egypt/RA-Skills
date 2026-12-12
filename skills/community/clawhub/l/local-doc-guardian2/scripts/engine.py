"""Core document scanning, risk classification, reporting, and redaction."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

SUPPORTED_EXTENSIONS = {
    ".bmp",
    ".csv",
    ".jpeg",
    ".jpg",
    ".json",
    ".log",
    ".md",
    ".pdf",
    ".png",
    ".text",
    ".tif",
    ".tiff",
    ".txt",
    ".webp",
}
IMAGE_EXTENSIONS = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
TEXT_EXTENSIONS = SUPPORTED_EXTENSIONS - IMAGE_EXTENSIONS - {".pdf"}
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_POLICY_BYTES = 1024 * 1024
MAX_TEXT_CHARS = 2_000_000
MAX_LINE_CHARS = 200_000
MAX_IMAGE_PIXELS = 25_000_000
MAX_RENDER_PIXELS = 20_000_000
MAX_TOTAL_RENDER_PIXELS = 250_000_000
MAX_PDF_PAGES = 100
MAX_FINDINGS = 1_000
PDF_RENDER_ZOOM = 2.0
CUSTOM_REGEX_TIMEOUT_S = 0.05
SEVERITY_WEIGHT = {"high": 25, "medium": 10, "low": 3}
SEVERITY_ORDER = {"high": 3, "medium": 2, "low": 1}


class GuardianError(Exception):
    """Stable, user-facing error raised by the scan engine."""


@dataclass(slots=True)
class TextBlock:
    index: int
    page: int
    text: str
    confidence: float = 1.0
    box: list[list[float]] | None = None
    render_scale: float = 1.0


@dataclass(slots=True)
class Finding:
    kind: str
    label: str
    severity: str
    value: str = field(repr=False)
    page: int = 1
    block_index: int = 0
    start: int = 0
    end: int = 0
    reason: str = ""

    def public_dict(self) -> dict[str, Any]:
        return {
            "type": self.kind,
            "label": self.label,
            "severity": self.severity,
            "masked_value": mask_value(self.value, self.kind),
            "page": self.page,
            "block_index": self.block_index,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class PatternSpec:
    kind: str
    label: str
    severity: str
    pattern: Any
    reason: str
    value_group: str | None = None
    timeout_s: float | None = None


class SensitiveDetector:
    """High-precision detectors with checksum and overlap validation."""

    def __init__(self, policy: dict[str, Any] | None = None) -> None:
        self.policy = policy or {}
        self.patterns = self._build_patterns()

    def _build_patterns(self) -> list[PatternSpec]:
        specs = [
            PatternSpec(
                "credential",
                "凭据或密码",
                "high",
                re.compile(
                    r"(?i)\b(?:password|passwd|pwd|token|secret|api[_-]?key)\b"
                    r"\s*[:=]\s*[\"']?(?P<value>[A-Za-z0-9_./+\-=]{6,})"
                ),
                "凭据字段不应出现在外发文件中",
                "value",
            ),
            PatternSpec(
                "api_token",
                "API Token",
                "high",
                re.compile(
                    r"(?<![A-Za-z0-9])(?:sk|pk)-[A-Za-z0-9_-]{16,}(?![A-Za-z0-9])"
                ),
                "疑似可直接使用的访问令牌",
            ),
            PatternSpec(
                "github_token",
                "GitHub 访问令牌",
                "high",
                re.compile(r"(?<![A-Za-z0-9_])(?:gh[pousr]|github_pat)_[A-Za-z0-9_]{20,}(?![A-Za-z0-9_])"),
                "疑似 GitHub 访问令牌",
            ),
            PatternSpec(
                "bearer_token",
                "Bearer 访问令牌",
                "high",
                re.compile(
                    r"(?i)\bBearer\s+(?P<value>[A-Za-z0-9._~+/=-]{20,})"
                ),
                "HTTP Authorization Bearer 令牌不应出现在外发文件中",
                "value",
            ),
            PatternSpec(
                "jwt",
                "JWT 令牌",
                "high",
                re.compile(
                    r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}(?![A-Za-z0-9_-])"
                ),
                "疑似可直接使用的 JWT 令牌",
            ),
            PatternSpec(
                "aws_access_key",
                "云访问密钥",
                "high",
                re.compile(r"(?<![A-Z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Z0-9])"),
                "疑似云平台访问密钥",
            ),
            PatternSpec(
                "cn_id",
                "中国居民身份证号",
                "high",
                re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"),
                "身份标识符通过格式、日期和校验位验证",
            ),
            PatternSpec(
                "bank_card",
                "银行卡号",
                "high",
                re.compile(r"(?<!\d)(?:\d[ -]?){15,18}\d(?!\d)"),
                "长数字通过 Luhn 校验",
            ),
            PatternSpec(
                "cn_mobile",
                "中国大陆手机号",
                "medium",
                re.compile(r"(?<!\d)(?:\+?86[ -]?)?1[3-9]\d{9}(?!\d)"),
                "手机号属于个人联系方式",
            ),
            PatternSpec(
                "email",
                "电子邮箱",
                "medium",
                re.compile(
                    r"(?i)(?<![\w.+-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.-])"
                ),
                "邮箱地址可能关联个人或内部组织",
            ),
        ]

        keywords = self.policy.get("classification_keywords", {})
        if not isinstance(keywords, dict):
            raise GuardianError("策略文件中的 classification_keywords 必须是对象")
        for severity in ("high", "medium"):
            raw_words = keywords.get(severity, [])
            if not isinstance(raw_words, list) or len(raw_words) > 50:
                raise GuardianError(
                    f"classification_keywords.{severity} 必须是最多 50 项的数组"
                )
            if any(not isinstance(word, str) for word in raw_words):
                raise GuardianError("密级关键词必须是字符串")
            words = [word.strip() for word in raw_words if word.strip()]
            if any(len(word) > 64 for word in words):
                raise GuardianError("单个密级关键词不得超过 64 个字符")
            if words:
                specs.append(
                    PatternSpec(
                        "classification_mark",
                        "密级或外发限制标记",
                        severity,
                        re.compile(
                            "|".join(re.escape(word) for word in words), re.IGNORECASE
                        ),
                        "文件包含密级或外发限制文字",
                    )
                )

        custom_patterns = self.policy.get("custom_patterns", [])
        if not isinstance(custom_patterns, list) or len(custom_patterns) > 20:
            raise GuardianError("策略文件中的 custom_patterns 必须是最多 20 项的数组")
        for item in custom_patterns:
            if not isinstance(item, dict):
                raise GuardianError("自定义规则必须是对象")
            pattern_text = str(item.get("pattern", ""))
            severity = str(item.get("severity", "medium"))
            if not pattern_text or len(pattern_text) > 256:
                raise GuardianError("自定义正则不能为空且不得超过 256 个字符")
            if severity not in SEVERITY_ORDER:
                raise GuardianError("自定义规则 severity 只能是 high、medium 或 low")
            try:
                import regex

                compiled = regex.compile(pattern_text)
            except ImportError as exc:
                raise GuardianError("自定义规则组件未安装，请重新运行初始化") from exc
            except Exception as exc:
                raise GuardianError(f"自定义正则无效: {exc}") from exc
            if compiled.search("") is not None:
                raise GuardianError("自定义正则不得匹配空字符串")
            specs.append(
                PatternSpec(
                    "custom",
                    str(item.get("label", "自定义敏感项"))[:80],
                    severity,
                    compiled,
                    str(item.get("reason", "命中组织自定义策略"))[:200],
                    timeout_s=CUSTOM_REGEX_TIMEOUT_S,
                )
            )
        return specs

    def detect(self, blocks: Sequence[TextBlock]) -> list[Finding]:
        findings: list[Finding] = []
        occupied: dict[int, list[tuple[int, int]]] = {}
        for block in blocks:
            block_intervals = occupied.setdefault(block.index, [])
            for spec in self.patterns:
                try:
                    matches = (
                        spec.pattern.finditer(block.text, timeout=spec.timeout_s)
                        if spec.timeout_s is not None
                        else spec.pattern.finditer(block.text)
                    )
                    for match in matches:
                        start, end = (
                            match.span(spec.value_group)
                            if spec.value_group
                            else match.span()
                        )
                        value = (
                            match.group(spec.value_group)
                            if spec.value_group
                            else match.group(0)
                        )
                        if not self._passes_validation(spec.kind, value):
                            continue
                        if any(
                            start < used_end and end > used_start
                            for used_start, used_end in block_intervals
                        ):
                            continue
                        block_intervals.append((start, end))
                        findings.append(
                            Finding(
                                kind=spec.kind,
                                label=spec.label,
                                severity=spec.severity,
                                value=value,
                                page=block.page,
                                block_index=block.index,
                                start=start,
                                end=end,
                                reason=spec.reason,
                            )
                        )
                        if len(findings) > MAX_FINDINGS:
                            raise GuardianError(
                                f"敏感项命中超过 {MAX_FINDINGS} 条，已停止处理并要求人工复核"
                            )
                except TimeoutError as exc:
                    raise GuardianError(f"自定义正则执行超时: {spec.label}") from exc
        return sorted(
            findings,
            key=lambda item: (
                -SEVERITY_ORDER[item.severity],
                item.page,
                item.block_index,
                item.start,
            ),
        )

    @staticmethod
    def _passes_validation(kind: str, value: str) -> bool:
        if kind == "cn_id":
            return validate_cn_id(value)
        if kind == "bank_card":
            digits = re.sub(r"\D", "", value)
            return 16 <= len(digits) <= 19 and luhn_valid(digits)
        return True


class OpenVinoOcr:
    """Lazy RapidOCR adapter; model files remain resident in the server."""

    def __init__(self, min_confidence: float = 0.55) -> None:
        vendor_root = Path(__file__).resolve().parents[1] / "vendor"
        if vendor_root.is_dir() and str(vendor_root) not in sys.path:
            sys.path.insert(0, str(vendor_root))
        try:
            from rapidocr_openvino import RapidOCR
        except ImportError as exc:
            raise GuardianError(
                "OCR 运行环境未安装，请先运行 scripts\\run.ps1 完成初始化"
            ) from exc

        self.min_confidence = min_confidence
        try:
            self.engine = RapidOCR(print_verbose=False, text_score=min_confidence)
        except Exception as exc:
            raise GuardianError("OpenVINO OCR 模型初始化失败") from exc
        devices = []
        for component in ("text_det", "text_cls", "text_rec"):
            component_object = getattr(self.engine, component, None)
            session = getattr(component_object, "session", None) or getattr(
                component_object, "infer", None
            )
            device = getattr(session, "device", None)
            if device:
                devices.append(str(device))
        self.device = "+".join(dict.fromkeys(devices)) or os.environ.get(
            "LOCAL_DOC_GUARDIAN_DEVICE", "AUTO"
        )

    def describe(self) -> dict[str, Any]:
        return {
            "engine": "PP-OCRv4 via OpenVINO",
            "requested_device": os.environ.get("LOCAL_DOC_GUARDIAN_DEVICE", "AUTO").upper(),
            "device": self.device,
            "local_only": True,
        }

    def recognize(
        self,
        image: str | bytes,
        page: int,
        render_scale: float = 1.0,
        min_confidence: float | None = None,
    ) -> list[TextBlock]:
        confidence_threshold = (
            self.min_confidence if min_confidence is None else min_confidence
        )
        try:
            result, _timings = self.engine(image, text_score=confidence_threshold)
        except Exception as exc:
            raise GuardianError(f"第 {page} 页 OCR 失败") from exc

        if not result:
            return []
        blocks: list[TextBlock] = []
        for item in result:
            if len(item) < 3:
                continue
            box, text, confidence = item[0], str(item[1]).strip(), float(item[2])
            if not text or confidence < confidence_threshold:
                continue
            blocks.append(
                TextBlock(
                    index=-1,
                    page=page,
                    text=text,
                    confidence=confidence,
                    box=[[float(x), float(y)] for x, y in box],
                    render_scale=render_scale,
                )
            )
        return blocks


def openvino_device_info() -> dict[str, Any]:
    """Return a small, non-sensitive device probe for demos and diagnostics."""
    requested = os.environ.get("LOCAL_DOC_GUARDIAN_DEVICE", "AUTO").upper()
    try:
        import openvino as ov
    except ImportError:
        return {
            "ok": False,
            "requested_device": requested,
            "available_devices": [],
            "error": "OpenVINO 运行环境未安装",
        }
    try:
        core = ov.Core()
        available = [str(device) for device in core.available_devices]
        return {
            "ok": True,
            "openvino_version": getattr(ov, "__version__", "unknown"),
            "requested_device": requested,
            "available_devices": available,
            "auto_supported": requested == "AUTO" or requested in available,
            "local_only": True,
        }
    except Exception as exc:  # noqa: BLE001 - diagnostic output stays concise.
        return {
            "ok": False,
            "requested_device": requested,
            "available_devices": [],
            "error": f"OpenVINO 设备探测失败: {type(exc).__name__}",
        }


def validate_cn_id(value: str) -> bool:
    normalized = value.upper()
    if not re.fullmatch(r"\d{17}[\dX]", normalized):
        return False
    if normalized[:6] == "000000":
        return False
    try:
        date.fromisoformat(
            f"{normalized[6:10]}-{normalized[10:12]}-{normalized[12:14]}"
        )
    except ValueError:
        return False
    weights = (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2)
    checks = "10X98765432"
    check_index = (
        sum(int(digit) * weight for digit, weight in zip(normalized[:17], weights)) % 11
    )
    return normalized[-1] == checks[check_index]


def luhn_valid(digits: str) -> bool:
    if not digits.isdigit() or len(set(digits)) == 1:
        return False
    total = 0
    parity = len(digits) % 2
    for index, char in enumerate(digits):
        number = int(char)
        if index % 2 == parity:
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


def mask_value(value: str, kind: str) -> str:
    if kind == "classification_mark":
        return value
    if kind == "email" and "@" in value:
        local, domain = value.split("@", 1)
        return f"{local[:1]}***@{domain}"
    compact = value.strip()
    if len(compact) <= 4:
        return "*" * len(compact)
    if kind in {"credential", "api_token", "aws_access_key"}:
        prefix = compact[:3] if compact.lower().startswith(("sk-", "pk-")) else ""
        return f"{prefix}****{compact[-4:]}"
    if kind == "cn_mobile" and len(compact) >= 11:
        return f"{compact[:3]}****{compact[-4:]}"
    if len(compact) <= 8:
        return f"{compact[:1]}***{compact[-1:]}"
    return f"{compact[:3]}{'*' * min(12, len(compact) - 7)}{compact[-4:]}"


def load_policy(path: Path) -> dict[str, Any]:
    try:
        if not path.is_file() or path.stat().st_size > MAX_POLICY_BYTES:
            raise GuardianError("策略文件不存在或超过 1 MiB 限制")
    except OSError as exc:
        raise GuardianError("策略文件无法读取") from exc
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise GuardianError("策略文件无法读取或不是有效 JSON") from exc
    if not isinstance(data, dict):
        raise GuardianError("策略文件根节点必须是对象")
    return data


def validate_input(path_text: str) -> Path:
    try:
        path = Path(path_text).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise GuardianError("输入文件不存在或路径无效") from exc
    if not path.is_file():
        raise GuardianError("输入路径必须指向普通文件")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise GuardianError(f"不支持的文件类型，允许: {allowed}")
    size = path.stat().st_size
    if size <= 0:
        raise GuardianError("输入文件为空")
    if size > MAX_FILE_BYTES:
        raise GuardianError("输入文件超过 50 MiB 限制")
    with path.open("rb") as handle:
        signature = handle.read(8)
    if path.suffix.lower() == ".pdf" and not signature.startswith(b"%PDF-"):
        raise GuardianError("文件扩展名为 PDF，但内容签名不匹配")
    return path


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            text = raw.decode(encoding)
            if any(len(line) > MAX_LINE_CHARS for line in text.splitlines()):
                raise GuardianError("文本单行超过 200,000 字符限制")
            break
        except UnicodeDecodeError:
            continue
    else:
        raise GuardianError("文本文件编码不受支持，请转换为 UTF-8 或 GB18030")
    if len(text) > MAX_TEXT_CHARS:
        raise GuardianError("文本内容超过 200 万字符限制")
    return text


def extract_blocks(
    path: Path,
    ocr: OpenVinoOcr | None,
    min_confidence: float = 0.55,
) -> tuple[list[TextBlock], dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix in TEXT_EXTENSIONS:
        text = _read_text(path)
        blocks = [
            TextBlock(index=index, page=1, text=line)
            for index, line in enumerate(
                line for line in text.splitlines() if line.strip()
            )
        ]
        return blocks, {
            "kind": "text",
            "original_text": text,
            "ocr_used": False,
            "pages": 1,
            "rendered_pixels": 0,
        }

    if ocr is None:
        raise GuardianError("图片和 PDF 检查需要 OCR 引擎")

    if suffix in IMAGE_EXTENSIONS:
        _verify_image(path)
        blocks = ocr.recognize(str(path), page=1, min_confidence=min_confidence)
        _assign_block_indices(blocks)
        return blocks, {
            "kind": "image",
            "ocr_used": True,
            "pages": 1,
            "rendered_pixels": 0,
        }

    try:
        import fitz
    except ImportError as exc:
        raise GuardianError("PDF 组件未安装") from exc
    try:
        document = fitz.open(path)
    except Exception as exc:
        raise GuardianError("PDF 无法打开或已损坏") from exc
    if document.needs_pass:
        document.close()
        raise GuardianError("暂不处理加密 PDF")
    if document.page_count > MAX_PDF_PAGES:
        document.close()
        raise GuardianError(f"PDF 超过 {MAX_PDF_PAGES} 页限制")
    page_count = document.page_count
    blocks: list[TextBlock] = []
    total_render_pixels = 0
    try:
        matrix = fitz.Matrix(PDF_RENDER_ZOOM, PDF_RENDER_ZOOM)
        for page_number, page in enumerate(document, start=1):
            total_render_pixels += _validate_pdf_render_size(
                page.rect.width, page.rect.height
            )
            if total_render_pixels > MAX_TOTAL_RENDER_PIXELS:
                raise GuardianError("PDF 累计渲染像素超过 2.5 亿限制")
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            if pixmap.width * pixmap.height > MAX_RENDER_PIXELS:
                raise GuardianError("PDF 页面渲染尺寸过大，已拒绝处理")
            blocks.extend(
                ocr.recognize(
                    pixmap.tobytes("png"),
                    page=page_number,
                    render_scale=PDF_RENDER_ZOOM,
                    min_confidence=min_confidence,
                )
            )
    finally:
        document.close()
    _assign_block_indices(blocks)
    return blocks, {
        "kind": "pdf",
        "ocr_used": True,
        "pages": page_count,
        "rendered_pixels": total_render_pixels,
    }


def _verify_image(path: Path) -> None:
    try:
        from PIL import Image

        with Image.open(path) as image:
            image.verify()
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise GuardianError("图片像素数量超过 2,500 万限制")
    except GuardianError:
        raise
    except Exception as exc:
        raise GuardianError("图片内容无法识别或与扩展名不匹配") from exc


def _validate_pdf_render_size(width: float, height: float) -> int:
    rendered_width = max(1, math.ceil(width * PDF_RENDER_ZOOM))
    rendered_height = max(1, math.ceil(height * PDF_RENDER_ZOOM))
    render_pixels = rendered_width * rendered_height
    if render_pixels > MAX_RENDER_PIXELS:
        raise GuardianError("PDF 页面渲染尺寸过大，已拒绝处理")
    return render_pixels


def _assign_block_indices(blocks: Sequence[TextBlock]) -> None:
    for index, block in enumerate(blocks):
        block.index = index


def risk_summary(findings: Sequence[Finding]) -> dict[str, Any]:
    counts = {"high": 0, "medium": 0, "low": 0}
    by_type: dict[str, int] = {}
    for finding in findings:
        counts[finding.severity] += 1
        by_type[finding.kind] = by_type.get(finding.kind, 0) + 1
    score = min(100, sum(SEVERITY_WEIGHT[item.severity] for item in findings))
    if counts["high"] or score >= 50:
        level = "high"
    elif counts["medium"] or score >= 15:
        level = "medium"
    elif findings:
        level = "low"
    else:
        level = "none"
    if level == "high":
        recommended_action = "不要直接外发；先生成脱敏副本并完成人工复核"
    elif level == "medium":
        recommended_action = "建议人工复核命中项，按需生成脱敏副本后再外发"
    elif level == "low":
        recommended_action = "可在人工复核后外发，确认低风险命中项无需处理"
    else:
        recommended_action = "当前规则未命中；外发前仍需人工复核"
    return {
        "level": level,
        "score": score,
        "total": len(findings),
        "by_severity": counts,
        "by_type": by_type,
        "manual_review_required": True,
        "recommended_action": recommended_action,
    }


def redact_document(
    source: Path,
    blocks: Sequence[TextBlock],
    findings: Sequence[Finding],
    output_path: Path,
    context: dict[str, Any],
) -> None:
    kind = context["kind"]
    if kind == "text":
        block_findings: dict[int, list[Finding]] = {}
        for finding in findings:
            block_findings.setdefault(finding.block_index, []).append(finding)
        redacted_lines: list[str] = []
        block_lookup = {block.index: block for block in blocks}
        original_lines = str(context["original_text"]).splitlines()
        nonempty_index = 0
        for line in original_lines:
            if not line.strip():
                redacted_lines.append(line)
                continue
            block = block_lookup[nonempty_index]
            redacted = block.text
            for finding in sorted(
                block_findings.get(block.index, []),
                key=lambda item: item.start,
                reverse=True,
            ):
                replacement = f"[{finding.label}:已脱敏]"
                redacted = (
                    redacted[: finding.start] + replacement + redacted[finding.end :]
                )
            redacted_lines.append(redacted)
            nonempty_index += 1
        output_path.write_text("\n".join(redacted_lines), encoding="utf-8")
        return

    sensitive_blocks = {finding.block_index for finding in findings}
    if kind == "image":
        try:
            from PIL import Image, ImageDraw
        except ImportError as exc:
            raise GuardianError("图片脱敏组件未安装") from exc
        with Image.open(source) as image:
            canvas = image.convert("RGB")
            draw = ImageDraw.Draw(canvas)
            for block in blocks:
                if block.index in sensitive_blocks and block.box:
                    draw.polygon(
                        [(point[0], point[1]) for point in block.box], fill=(0, 0, 0)
                    )
            canvas.save(output_path, format="PNG")
        return

    try:
        import fitz
    except ImportError as exc:
        raise GuardianError("PDF 脱敏组件未安装") from exc
    try:
        document = fitz.open(source)
        by_page: dict[int, list[TextBlock]] = {}
        for block in blocks:
            if block.index in sensitive_blocks and block.box:
                by_page.setdefault(block.page, []).append(block)
        for page_number, page_blocks in by_page.items():
            page = document[page_number - 1]
            seen_rects: set[tuple[float, float, float, float]] = set()
            for block in page_blocks:
                xs = [point[0] / block.render_scale for point in block.box or []]
                ys = [point[1] / block.render_scale for point in block.box or []]
                rect_values = (
                    round(max(0.0, min(xs) - 1.0), 2),
                    round(max(0.0, min(ys) - 1.0), 2),
                    round(min(page.rect.width, max(xs) + 1.0), 2),
                    round(min(page.rect.height, max(ys) + 1.0), 2),
                )
                if rect_values in seen_rects:
                    continue
                seen_rects.add(rect_values)
                page.add_redact_annot(fitz.Rect(*rect_values), fill=(0, 0, 0))
            page.apply_redactions()
        document.save(output_path, garbage=4, deflate=True, clean=True)
    except GuardianError:
        raise
    except Exception as exc:
        raise GuardianError("PDF 脱敏输出失败") from exc
    finally:
        if "document" in locals():
            document.close()


def scan_document(
    input_path: str,
    output_dir: Path,
    policy_path: Path,
    redact: bool = False,
    min_confidence: float = 0.55,
    ocr: OpenVinoOcr | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    timing_started = started
    source = validate_input(input_path)
    validation_ms = round((time.perf_counter() - timing_started) * 1000, 2)
    if not 0.0 < min_confidence <= 1.0:
        raise GuardianError("OCR 置信度必须大于 0 且不超过 1")
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    policy = load_policy(policy_path)
    extraction_started = time.perf_counter()
    blocks, context = extract_blocks(source, ocr, min_confidence=min_confidence)
    extraction_ms = round((time.perf_counter() - extraction_started) * 1000, 2)
    detection_started = time.perf_counter()
    findings = SensitiveDetector(policy).detect(blocks)
    detection_ms = round((time.perf_counter() - detection_started) * 1000, 2)
    summary = risk_summary(findings)

    digest = _sha256(source)
    run_id = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S-%f")
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", source.stem)[:80] or "document"
    base = f"{safe_stem}-{run_id}"
    redacted_path: Path | None = None
    redaction_ms = 0.0
    if redact:
        if context["kind"] == "pdf":
            redacted_path = output_dir / f"{base}.redacted.pdf"
        elif context["kind"] == "image":
            redacted_path = output_dir / f"{base}.redacted.png"
        else:
            redacted_path = output_dir / f"{base}.redacted.txt"
        redaction_started = time.perf_counter()
        redact_document(source, blocks, findings, redacted_path, context)
        redaction_ms = round((time.perf_counter() - redaction_started) * 1000, 2)

    report_started = time.perf_counter()
    redacted_sha256 = _sha256(redacted_path) if redacted_path else None
    redacted_size = redacted_path.stat().st_size if redacted_path else None
    source_unchanged = _sha256(source) == digest
    ocr_description = (
        ocr.describe()
        if context["ocr_used"] and callable(getattr(ocr, "describe", None))
        else {}
    )
    report = {
        "schema_version": 1,
        "tool": "local-doc-guardian",
        "input": {
            "name": source.name,
            "sha256": digest,
            "size_bytes": source.stat().st_size,
            "type": context["kind"],
        },
        "processing": {
            "local_only": True,
            "ocr_used": context["ocr_used"],
            "ocr_engine": "PP-OCRv4 via OpenVINO" if context["ocr_used"] else None,
            "device": getattr(ocr, "device", "rules-only")
            if context["ocr_used"]
            else "rules-only",
            "requested_device": ocr_description.get("requested_device")
            if context["ocr_used"]
            else None,
            "local_only": True,
            "pages": context.get("pages", 1),
            "text_blocks": len(blocks),
            "rendered_pixels": context.get("rendered_pixels", 0),
            "timings_ms": {
                "validation": validation_ms,
                "extraction": extraction_ms,
                "detection": detection_ms,
                "redaction": redaction_ms,
                "reporting": 0.0,
                "total": 0.0,
            },
            "elapsed_ms": 0.0,
        },
        "risk": summary,
        "findings": [finding.public_dict() for finding in findings],
        "redacted_output": redacted_path.name if redacted_path else None,
        "redacted_sha256": redacted_sha256,
        "redacted_size_bytes": redacted_size,
        "source_unchanged": source_unchanged,
        "notice": "未发现命中项不代表绝对安全，外发前仍应人工复核。",
    }
    json_path = output_dir / f"{base}.report.json"
    markdown_path = output_dir / f"{base}.report.md"
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    markdown_path.write_text(_markdown_report(report), encoding="utf-8")

    reporting_ms = round((time.perf_counter() - report_started) * 1000, 2)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    report["processing"]["timings_ms"]["reporting"] = reporting_ms
    report["processing"]["timings_ms"]["total"] = elapsed_ms
    report["processing"]["elapsed_ms"] = elapsed_ms
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    markdown_path.write_text(_markdown_report(report), encoding="utf-8")

    return {
        "ok": True,
        "risk": summary,
        "report_json": str(json_path),
        "report_markdown": str(markdown_path),
        "redacted_output": str(redacted_path) if redacted_path else None,
        "redacted_sha256": redacted_sha256,
        "source_unchanged": source_unchanged,
        "elapsed_ms": elapsed_ms,
        "findings": report["findings"],
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _markdown_report(report: dict[str, Any]) -> str:
    risk = report["risk"]
    rows = [
        "# 外发密盾风险报告",
        "",
        f"- 文件：`{_markdown_inline_code(report['input']['name'])}`",
        f"- SHA-256：`{report['input']['sha256']}`",
        f"- 风险等级：**{risk['level']}**",
        f"- 风险分数：**{risk['score']} / 100**",
        f"- 发现数量：**{risk['total']}**",
        f"- 建议：**{_markdown_cell(risk.get('recommended_action', '外发前人工复核'))}**",
        "- 本地处理：**是**",
        f"- 设备：**{report['processing'].get('device', 'unknown')}**",
        f"- 耗时：**{report['processing']['elapsed_ms']} ms**",
        f"- 文本块：**{report['processing'].get('text_blocks', 0)}**",
        "",
        "## 发现项",
        "",
        "| 严重度 | 类型 | 掩码值 | 页码 | 原因 |",
        "| --- | --- | --- | ---: | --- |",
    ]
    if report["findings"]:
        for item in report["findings"]:
            rows.append(
                f"| {_markdown_cell(item['severity'])} | {_markdown_cell(item['label'])} | "
                f"`{_markdown_inline_code(item['masked_value'])}` | {item['page']} | "
                f"{_markdown_cell(item['reason'])} |"
            )
    else:
        rows.append("| - | 当前检测器未命中 | - | - | 仍需人工复核 |")
    rows.extend(
        [
            "",
            "## 输出",
            "",
            f"- 脱敏副本：`{report['redacted_output'] or '未请求生成'}`",
            f"- 脱敏副本 SHA-256：`{report.get('redacted_sha256') or '未生成'}`",
            f"- 源文件未改动：**{'是' if report.get('source_unchanged') else '请复核'}**",
            "",
            "> 未发现命中项不代表绝对安全，外发前仍应人工复核。",
            "",
        ]
    )
    return "\n".join(rows)


def _markdown_cell(value: Any) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").replace("|", "\\|")


def _markdown_inline_code(value: Any) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").replace("`", "\\`")


def summarize_for_console(result: dict[str, Any]) -> str:
    risk = result["risk"]
    lines = [
        f"风险等级: {risk['level']}",
        f"风险分数: {risk['score']} / 100",
        f"发现数量: {risk['total']}",
        f"建议: {risk.get('recommended_action', '外发前人工复核')}",
        f"报告路径: {result['report_markdown']}",
    ]
    if result.get("redacted_output"):
        lines.append(f"脱敏副本: {result['redacted_output']}")
    lines.append(f"耗时: {result['elapsed_ms']} ms")
    lines.append("提示: 未发现命中项不代表绝对安全，外发前仍应人工复核。")
    return "\n".join(lines)
