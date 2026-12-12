# -*- coding: utf-8 -*-
"""文本/音素分批：Kokoro 单次上下文上限 510 音素，长文本必须切分。

策略（中文友好）：
1. 文本层先按中英文句读切句，保持韵律自然；
2. 每句转音素后若超上限，再按子句/空格边界切，最后才硬切；
3. 句间停顿由拼接时统一插入。

音素切分逻辑移植自 kokoro-onnx（Apache-2.0）chunker，简化为纯函数。
"""

from __future__ import annotations

import re

MAX_PHONEME_LENGTH = 510

_SENTENCE_SPLIT = re.compile(r"(?<=[。！？!?…；;\n])\s*")
_CLAUSE_SPLIT = re.compile(r"(?<=[，、：,:;])\s*")

_P_BOUND_SENT = re.compile(r"(?<=[.!?…])\s+")
_P_BOUND_CLAUSE = re.compile(r"(?<=[,;:])\s+")
_P_BOUND_SPACE = re.compile(r"\s+")


def split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in _SENTENCE_SPLIT.split(text.strip())]
    return [p for p in parts if p]


def split_long_sentence(sentence: str) -> list[str]:
    parts = [p.strip() for p in _CLAUSE_SPLIT.split(sentence.strip())]
    return [p for p in parts if p]


def split_phonemes(phonemes: str, max_length: int = MAX_PHONEME_LENGTH) -> list[str]:
    """音素层安全切分：每个分片不超过 max_length 个音素。"""
    phonemes = phonemes.strip()
    if len(phonemes) <= max_length:
        return [phonemes] if phonemes else []

    pieces: list[str] = []
    for bound in (_P_BOUND_SENT, _P_BOUND_CLAUSE, _P_BOUND_SPACE):
        if len(phonemes) <= max_length:
            break
        chunks = [c for c in bound.split(phonemes) if c]
        if len(chunks) > 1:
            merged: list[str] = []
            cur = ""
            for c in chunks:
                cand = (cur + " " + c).strip() if cur else c
                if len(cand) > max_length and cur:
                    merged.append(cur)
                    cur = c
                else:
                    cur = cand
            if cur:
                merged.append(cur)
            phonemes = "\x00".join(merged)
            pieces = merged

    if len(phonemes) <= max_length:
        return pieces if pieces else [phonemes]

    out: list[str] = []
    for piece in (pieces or [phonemes]):
        if len(piece) <= max_length:
            out.append(piece)
            continue
        start = 0
        while start < len(piece):
            end = min(start + max_length, len(piece))
            if end < len(piece):
                sp = piece.rfind(" ", start + max_length // 2, end)
                if sp > start:
                    end = sp
            out.append(piece[start:end].strip())
            start = end
    return [p for p in out if p]
