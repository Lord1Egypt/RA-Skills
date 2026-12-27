"""Shared rule loader for maliang-deai (loads canonical data from profiles/rules.json)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

RULES_JSON_PATH = Path(__file__).resolve().parents[1] / "profiles" / "rules.json"


@dataclass(frozen=True)
class PatternRule:
    id: str
    category: str
    label: str
    pattern: str
    weight: float
    lang: str  # "zh" | "en" | "both"
    modes: Tuple[str, ...]
    tip: str


def load_rules_bundle() -> Dict[str, Any]:
    return json.loads(RULES_JSON_PATH.read_text(encoding="utf-8"))


_RAW = load_rules_bundle()

SCHEMA_VERSION: str = _RAW["schema_version"]
MODES: Dict[str, Dict[str, Any]] = _RAW["modes"]
VALID_MODES: Tuple[str, ...] = tuple(MODES.keys())

ZH_ARTICLE_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["zh_article_phrases"].items()
}
EN_ARTICLE_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["en_article_phrases"].items()
}
ZH_ACADEMIC_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["zh_academic_phrases"].items()
}
EN_ACADEMIC_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["en_academic_phrases"].items()
}
ZH_MARKETING_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["zh_marketing_phrases"].items()
}
EN_MARKETING_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["en_marketing_phrases"].items()
}
ZH_TECH_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["zh_tech_phrases"].items()
}
EN_TECH_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["en_tech_phrases"].items()
}
JA_ARTICLE_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["ja_article_phrases"].items()
}
KO_ARTICLE_PHRASES: Dict[str, Tuple[str, float, str]] = {
    k: (v[0], float(v[1]), v[2]) for k, v in _RAW["ko_article_phrases"].items()
}

PHRASE_TABLES: Dict[Tuple[str, str], Dict[str, Tuple[str, float, str]]] = {
    ("zh", "article"): ZH_ARTICLE_PHRASES,
    ("en", "article"): EN_ARTICLE_PHRASES,
    ("zh", "academic"): ZH_ACADEMIC_PHRASES,
    ("en", "academic"): EN_ACADEMIC_PHRASES,
    ("zh", "marketing"): ZH_MARKETING_PHRASES,
    ("en", "marketing"): EN_MARKETING_PHRASES,
    ("zh", "tech"): ZH_TECH_PHRASES,
    ("en", "tech"): EN_TECH_PHRASES,
    ("ja", "article"): JA_ARTICLE_PHRASES,
    ("ja", "academic"): JA_ARTICLE_PHRASES,
    ("ja", "marketing"): JA_ARTICLE_PHRASES,
    ("ja", "tech"): JA_ARTICLE_PHRASES,
    ("ko", "article"): KO_ARTICLE_PHRASES,
    ("ko", "academic"): KO_ARTICLE_PHRASES,
    ("ko", "marketing"): KO_ARTICLE_PHRASES,
    ("ko", "tech"): KO_ARTICLE_PHRASES,
}

ZH_FICTION_DETAIL_POOL: Dict[str, List[str]] = _RAW["zh_fiction_detail_pool"]
ZH_FICTION_DETAIL_LABELS: Dict[str, str] = _RAW["zh_fiction_detail_labels"]
EN_FICTION_SLOP_POOL: Tuple[str, ...] = tuple(_RAW["en_fiction_slop_pool"])

FICTION_STRUCTURAL_PATTERNS: List[PatternRule] = [
    PatternRule(
        id=item["id"],
        category=item["category"],
        label=item["label"],
        pattern=item["pattern"],
        weight=float(item["weight"]),
        lang=item["lang"],
        modes=tuple(item["modes"]),
        tip=item["tip"],
    )
    for item in _RAW["structural_patterns"]
]

READER_FATIGUE_PATTERNS: List[Tuple[str, str, str]] = [
    (item[0], item[1], item[2]) for item in _RAW["reader_fatigue_patterns"]
]

MODEL_PROFILES: Dict[str, Dict[str, Any]] = _RAW["model_profiles"]
ZH_NGRAM_STOPWORDS: Set[str] = set(_RAW["zh_ngram_stopwords"])
EN_NGRAM_STOPWORDS: Set[str] = set(_RAW["en_ngram_stopwords"])
