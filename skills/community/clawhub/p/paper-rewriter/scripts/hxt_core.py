# -*- coding: utf-8 -*-
"""hxt_core.py — 学术风格工具箱共享核心：模式加载、语言识别、扫描与评分。

设计原则：
- 纯 Python 标准库，零第三方依赖，100% 本地运行，零上传。
- 诚实口径：本引擎输出的是「风格特征启发式评分」，不是任何外部服务的官方分数，
  也不说明文字由谁写成。
- 术语保护：正当学术用法（如 mutational landscape、pivotal trial、序列对齐、
  沉淀反应）不误报。朴素词表会把它们当机器腔特征，这是本引擎的核心差异化。
"""

__version__ = "6.7.0"

import json
import os
import re
import sys
import time

from _sections_block import (_SECTION_PATTERNS, _is_heading_line,  # noqa: F401
                             _normalize_heading)

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# 模式加载
# ---------------------------------------------------------------------------

import patterns_loader as _patterns_loader

_PATTERN_CACHE = _patterns_loader._PATTERN_CACHE  # 同一缓存对象（共享视图）


def _load_user_guards():
    return _patterns_loader.load_user_guards()


# ── I/O 与 docx 层（v5.58.0 拆分二期：实现移 io_layer/docx_layer，薄再导出——api 契约零变化）──
from errors import CliError, fail
from io_layer import (read_text, read_text_ex, _transcode_sane, _note_encoding,
                      _gbk_prose_signal, _extract_pdf, PDF_CONF_RANK,
                      pdf_confidence_ok, PdfGateRejected, pdf_gate_error)
from docx_layer import (write_docx, _extract_docx, _docx_text_from_xml,
                        _scan_doc_paragraphs, _docx_para_text, _docx_paragraph,
                        _docx_rewrite_preserving, _XML_ILLEGAL)

# ── 扫描引擎（v5.50.0 拆分一期：实现移 scanner.py，此处薄再导出——api 契约零变化）──
from scanner import (scan, scan_md, scan_sections, scan_chunked, _structural_stats,
                     split_sentences, count_units, cjk_ratio, detect_language,
                     guard_hit, detect_sections, chunk_text, strip_markdown,
                     verdict_exit_code, AUTO_FIXABLE, SCAN_TIME_BUDGET,
                     LEVEL_MID_THRESHOLD, LEVEL_HIGH_THRESHOLD, LEVEL_MAX_THRESHOLD,
                     VERDICT_WORK_THRESHOLD, _score, _LANG_K,
                     _chunk_spans, _merge_cat_counts)

# ── 运行时件（v6.0.0 major·薄壳化收官：实现移 runtime.py，薄再导出——api 契约零变化）──
from runtime import (_ADVICE, _RISKY_QUANT, build_revision_log, write_output, build_suggestions,
                     build_hints, BATCH_STATE_NAME, batch_state_path,
                     batch_state_fingerprint, batch_state_load, batch_state_save,
                     batch_resume_prepare, batch_state_store, STYLE_BANDS,
                     style_profile, audit_patterns, cli_entry)

def clear_pattern_cache():
    """清空模式缓存（learn_guards.py 同进程测试新守卫时用）。委托 loader 单例。"""
    _patterns_loader.clear_pattern_cache()


def load_patterns(lang, extra=None):
    """见 patterns_loader.load_patterns（行为等价薄包装——api.md 契约保持）。"""
    return _patterns_loader.load_patterns(lang, extra=extra)


# ── 密度信号阈值单一真源（v5.9.0 常量化：calibrate.py 与 scan 共用此表，
# 校准报告的阈值即运行时阈值——不存在第二处字面量）──
# v5.31.0 重构二期：密度阈值表拆至 density.py（纯数据单一真源；
# 本模块与 calibrate 共同 import 同一对象——口径与引用零变化）
from density import DENSITY_THRESHOLDS


