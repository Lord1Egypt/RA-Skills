"""证据坐标与 quote 的共享校验。

为什么单独放一层：validate.py 与 lint_batch.py 都要判断「这条证据能不能落到
原文」。以前只有 validate 做，错误要等全部批次合并后才暴露；现在两边共用
同一实现，批次阶段就能拦住，且规则不会漂移。

保持与 1.9.0 的 validate 输出逐字一致：规则名固定为「证据」，
error / warning 的判定与文案都不在这里自行加严。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

COORD_RE = re.compile(r"ch(\d+)(?::p(\d+))?")
RULE = "证据"


class EvidenceChecker:
    def __init__(self, report, *, chapters_total=None, chapters_dir=None):
        self.report = report
        self.chapters_total = chapters_total
        self.chapters_dir = Path(chapters_dir) if chapters_dir else None
        self._paras: dict[int, Optional[int]] = {}
        self._texts: dict[int, Optional[str]] = {}

    def chapter_file(self, ch):
        if self.chapters_dir is None:
            return None
        return self.chapters_dir / f"ch-{ch:04d}.txt"

    def chapter_paragraphs(self, ch):
        if self.chapters_dir is None:
            return None
        if ch not in self._paras:
            f = self.chapter_file(ch)
            self._paras[ch] = (sum(1 for ln in f.read_text(
                encoding="utf-8", errors="replace").splitlines() if ln.strip())
                if f.exists() else None)
        return self._paras[ch]

    def chapter_text(self, ch):
        if self.chapters_dir is None:
            return None
        if ch not in self._texts:
            f = self.chapter_file(ch)
            self._texts[ch] = (f.read_text(encoding="utf-8", errors="replace")
                               if f.exists() else None)
        return self._texts[ch]

    def check_coord(self, where, raw):
        m = COORD_RE.fullmatch(str(raw))
        if not m:
            self.report.err(RULE, f"{where} 的坐标 {raw!r} 不是 chN / chN:pM",
                            "evidence_coord_format")
            return None
        ch = int(m.group(1))
        if self.chapters_total is not None and not 1 <= ch <= self.chapters_total:
            self.report.err(RULE, f"{where} 的章号 ch{ch} 超出 1..{self.chapters_total}",
                            "evidence_ch_out_of_range")
            return None
        p = int(m.group(2)) if m.group(2) else None
        if p is not None:
            n = self.chapter_paragraphs(ch)
            if n is not None and p > n:
                self.report.warn(RULE, f"{where} 的坐标 ch{ch}:p{p} 越界（该章只有 {n} 段）",
                                 "evidence_para_out_of_range")
        return ch, p

    def check_evidence(self, where, raw):
        """校验一条 {coordinate, quote} 证据；返回 (ch, p) 或 None。"""
        if not isinstance(raw, dict):
            self.report.err(RULE, f"{where} 必须是 {{coordinate, quote}} 对象",
                            "evidence_not_object")
            return None
        extra = sorted(set(raw) - {"coordinate", "quote"})
        if extra:
            self.report.err(RULE, f"{where} 含多余字段 {extra}；只允许 coordinate / quote",
                            "evidence_extra_keys")
        got = self.check_coord(where, raw.get("coordinate"))
        if got is None:
            return None
        quote = raw.get("quote")
        if not isinstance(quote, str) or not quote.strip():
            self.report.err(RULE, f"{where} 的 quote 为空", "evidence_quote_empty")
            return got
        if len(quote) > 120:
            self.report.err(RULE, f"{where} 的 quote 超过 120 字",
                            "evidence_quote_too_long")
        if "\n" in quote or "\r" in quote:
            self.report.err(RULE, f"{where} 的 quote 含换行", "evidence_quote_newline")
        text = self.chapter_text(got[0])
        if text is not None and re.sub(r"\s+", "", quote) not in re.sub(r"\s+", "", text):
            self.report.warn(RULE, f"{where} 的 quote 在第 {got[0]} 章原文中找不到",
                             "evidence_quote_not_found")
        return got

    def check(self, data):
        """校验关系与伏笔的证据；data 可以是 data.json，也可以是单个批次。"""
        for r in data.get("relations") or []:
            tag = f"{r.get('s')}→{r.get('t')}"
            ev = r.get("evidence")
            if not isinstance(ev, list):
                self.report.err(RULE, f"关系 {tag} 的 evidence 必须是「坐标+原文」数组",
                                "evidence_not_array")
                continue
            if not ev:
                self.report.err(RULE, f"关系 {tag} 的 evidence 为空；每条关系都要给原文证据",
                                "evidence_empty")
                continue
            for i, item in enumerate(ev):
                self.check_evidence(f"关系 {tag} 的 evidence[{i}]", item)

        for f in data.get("foreshadows") or []:
            for key, ch_key in (("plant_evidence", "plant_ch"), ("payoff_evidence", "payoff_ch")):
                raw = f.get(key)
                if raw is None:
                    continue
                got = self.check_evidence(f"伏笔 {f.get('id')} 的 {key}", raw)
                if got is None:
                    continue
                declared = f.get(ch_key)
                if isinstance(declared, int) and declared != got[0]:
                    self.report.warn(RULE, f"伏笔 {f.get('id')} 的 {key} 指向 ch{got[0]}，"
                                           f"但 {ch_key}={declared}",
                                     "evidence_ch_mismatch")
