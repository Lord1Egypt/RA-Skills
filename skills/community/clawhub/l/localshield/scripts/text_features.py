"""Deterministic text features shared by training and local inference."""

from __future__ import annotations

import re


WORD_PATTERN = re.compile(r"[a-z0-9_]{2,}|[\u4e00-\u9fff]")


def normalize_text(text: str) -> str:
    lowered = text.lower()
    return re.sub(r"\s+", "", lowered)


def extract_text_features(text: str, min_ngram: int = 2, max_ngram: int = 4) -> set[str]:
    """Return binary word and character n-gram features for short business text."""
    lowered = text.lower()
    compact = normalize_text(text)
    features = {f"w:{token}" for token in WORD_PATTERN.findall(lowered)}
    for size in range(min_ngram, max_ngram + 1):
        for index in range(max(0, len(compact) - size + 1)):
            features.add(f"c{size}:{compact[index:index + size]}")
    return features
