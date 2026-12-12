"""In-memory Okapi BM25 search engine with camelCase/snake_case tokenizer (<1.5ms)."""

from __future__ import annotations

import math
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Sequence, Tuple

# Split camelCase & acronym boundaries: createPullRequest -> create Pull Request,
# HTTPSProxyURL -> HTTPS Proxy URL, getSQLTable -> get SQL Table.
_ACRONYM_BOUNDARY_RE = re.compile(r"([A-Z]+)([A-Z][a-z])")
_CAMEL_BOUNDARY_RE = re.compile(r"([a-z0-9])([A-Z])")
_TOKEN_RE = re.compile(r"[a-z0-9]+")

_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "into", "is", "it", "of", "on", "or", "that", "the", "this", "to", "with",
}


def _normalize_stem(token: str) -> str:
    """Lightweight deterministic plural normalization for higher tool recall."""
    if len(token) <= 3:
        return token
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith(("sses", "shes", "ches", "xes", "zes")) and len(token) > 5:
        return token[:-2]
    if token.endswith("s") and not token.endswith(("ss", "us", "is", "os")):
        return token[:-1]
    return token


def tokenize(text: str, drop_stopwords: bool = True) -> List[str]:
    """Tokenize identifiers & natural language (camelCase, snake_case, kebab-case, dotted)."""
    if not text:
        return []
    expanded = _ACRONYM_BOUNDARY_RE.sub(r"\1 \2", str(text))
    expanded = _CAMEL_BOUNDARY_RE.sub(r"\1 \2", expanded)
    raw_tokens = _TOKEN_RE.findall(expanded.lower())
    if not raw_tokens:
        return []

    stems = [_normalize_stem(tok) for tok in raw_tokens]
    if not drop_stopwords:
        return stems

    filtered = [tok for tok in stems if tok not in _STOP_WORDS]
    return filtered if filtered else stems


def _extract_param_names(input_schema: Any) -> List[str]:
    names: List[str] = []
    if not isinstance(input_schema, dict):
        return names
    props = input_schema.get("properties")
    if isinstance(props, dict):
        for prop_name, prop_def in props.items():
            names.append(str(prop_name))
            if isinstance(prop_def, dict) and isinstance(prop_def.get("properties"), dict):
                for nested_name in prop_def["properties"].keys():
                    names.append(str(nested_name))
    return names


@dataclass(frozen=True)
class ToolDocument:
    tool_id: str
    server: str
    name: str
    tool: Dict[str, Any]
    name_tokens: Tuple[str, ...]
    server_tokens: Tuple[str, ...]


@dataclass(frozen=True)
class SearchResult:
    tool_id: str
    server: str
    name: str
    score: float
    tool: Dict[str, Any]
    elapsed_ms: float = 0.0


class BM25ToolIndex:
    """Fast pure-stdlib Okapi BM25 index with exact-prefix and identifier boosting."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._docs: List[ToolDocument] = []
        self._doc_lens: List[int] = []
        self._avgdl: float = 0.0
        self._postings: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
        self._idf: Dict[str, float] = {}

    @property
    def size(self) -> int:
        return len(self._docs)

    def build(self, entries: Iterable[Tuple[str, Dict[str, Any]]]) -> None:
        """Index ``(server_name, tool_dict)`` pairs into an in-memory inverted index."""
        self._docs = []
        self._doc_lens = []
        self._postings = defaultdict(list)
        self._idf = {}

        for server_name, tool in entries:
            if not isinstance(tool, dict):
                continue
            tool_name = str(tool.get("name", "")).strip()
            if not tool_name:
                continue
            tool_id = f"{server_name}.{tool_name}"
            server_tokens = tuple(tokenize(server_name, drop_stopwords=False))
            name_tokens = tuple(tokenize(tool_name, drop_stopwords=False))
            desc_tokens = tokenize(str(tool.get("description", "")))
            param_tokens = tokenize(" ".join(_extract_param_names(tool.get("inputSchema"))))

            # Weighted bag of tokens: tool name (4x), server (3x), params (2x), description (1x)
            weighted_tokens: List[str] = []
            weighted_tokens.extend(name_tokens * 4)
            weighted_tokens.extend(server_tokens * 3)
            weighted_tokens.extend(param_tokens * 2)
            weighted_tokens.extend(desc_tokens)

            doc_idx = len(self._docs)
            self._docs.append(
                ToolDocument(
                    tool_id=tool_id,
                    server=server_name,
                    name=tool_name,
                    tool=tool,
                    name_tokens=name_tokens,
                    server_tokens=server_tokens,
                )
            )
            self._doc_lens.append(len(weighted_tokens))

            tf_map = Counter(weighted_tokens)
            for term, tf in tf_map.items():
                self._postings[term].append((doc_idx, tf))

        n_docs = len(self._docs)
        if n_docs == 0:
            self._avgdl = 0.0
            return

        self._avgdl = sum(self._doc_lens) / n_docs
        for term, plist in self._postings.items():
            df = len(plist)
            # Standard Okapi BM25+ smoothed IDF (always positive)
            self._idf[term] = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))

    def search(self, query: str, top_k: int = 4) -> List[SearchResult]:
        """Recall Top-K matching tools with BM25 + exact/prefix identifier boosting."""
        t0 = time.perf_counter()
        if not self._docs or top_k <= 0:
            return []

        raw_query = (query or "").strip().lower()
        q_tokens = tokenize(query)
        if not q_tokens:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return [
                SearchResult(
                    tool_id=doc.tool_id,
                    server=doc.server,
                    name=doc.name,
                    score=0.0,
                    tool=doc.tool,
                    elapsed_ms=elapsed,
                )
                for doc in self._docs[:top_k]
            ]

        scores: Dict[int, float] = defaultdict(float)
        avgdl = self._avgdl if self._avgdl > 0 else 1.0
        k1 = self.k1
        b = self.b

        # 1. Core BM25 scoring over postings
        unique_q_tokens = list(dict.fromkeys(q_tokens))
        for term in unique_q_tokens:
            plist = self._postings.get(term)
            if not plist:
                continue
            idf = self._idf[term]
            for doc_idx, tf in plist:
                dl = self._doc_lens[doc_idx]
                denom = tf + k1 * (1.0 - b + b * (dl / avgdl))
                scores[doc_idx] += idf * ((tf * (k1 + 1.0)) / denom)

        # 2. Exact & prefix boosting over tool_id, tool name, and server identifiers
        q_set = set(unique_q_tokens)
        for doc_idx, doc in enumerate(self._docs):
            boost = 0.0
            lower_id = doc.tool_id.lower()
            lower_name = doc.name.lower()

            if raw_query == lower_id or raw_query == lower_name:
                boost += 18.0
            elif lower_name.startswith(raw_query) or lower_id.startswith(raw_query):
                boost += 8.0

            # Token-level prefix & exact match on identifier tokens
            name_hits = 0
            for qt in unique_q_tokens:
                if qt in doc.server_tokens:
                    boost += 2.2
                if qt in doc.name_tokens:
                    boost += 2.6
                    name_hits += 1
                elif len(qt) >= 2 and any(nt.startswith(qt) for nt in doc.name_tokens):
                    boost += 1.4
                elif len(qt) >= 2 and any(st.startswith(qt) for st in doc.server_tokens):
                    boost += 0.9

            # Coverage bonus when every query token appears in server+name
            id_vocab = set(doc.name_tokens) | set(doc.server_tokens)
            name_vocab = set(doc.name_tokens)
            if len(unique_q_tokens) > 1:
                if q_set.issubset(id_vocab):
                    boost += 4.0
                elif name_hits >= 2:
                    boost += 1.5

            # Precision bonus: strongly prefer tools whose ENTIRE name is matched by the query
            # (e.g. "create github pull request" -> create_pull_request over create_pull_request_review)
            if name_vocab and name_vocab.issubset(q_set):
                boost += 5.0
            elif name_hits > 0 and len(name_vocab) > name_hits:
                # Slight specificity preference for tighter identifier matches
                boost += 1.5 * (name_hits / len(name_vocab))

            if boost > 0.0:
                scores[doc_idx] += boost

        ranked = sorted(
            scores.items(),
            key=lambda item: (-item[1], self._docs[item[0]].tool_id),
        )[:top_k]

        elapsed = (time.perf_counter() - t0) * 1000.0
        return [
            SearchResult(
                tool_id=self._docs[idx].tool_id,
                server=self._docs[idx].server,
                name=self._docs[idx].name,
                score=round(score, 4),
                tool=self._docs[idx].tool,
                elapsed_ms=round(elapsed, 3),
            )
            for idx, score in ranked
        ]

    def get_tool(self, tool_id: str) -> Dict[str, Any] | None:
        for doc in self._docs:
            if doc.tool_id == tool_id:
                return doc.tool
        return None

    def list_tool_ids(self) -> Sequence[str]:
        return [doc.tool_id for doc in self._docs]
