"""The list of checks in controls.toml, and the severity that belongs to a CVSS vector."""

from __future__ import annotations

import hashlib
import tomllib
from dataclasses import dataclass
from importlib import resources

from cvss import CVSS3

SCALE = ((9.0, "Critical"), (7.0, "High"), (4.0, "Medium"), (0.1, "Low"), (0.0, "Info"))


@dataclass(frozen=True)
class Check:
    id: str
    question: str
    applies: str  # address, name or domain, or a kind of port: tls, ssh, web or service
    tools: tuple[str, ...]
    vector: str
    passes: str
    fails: str
    warning: str = ""
    at_most: str = ""
    limit: str = ""  # why, for the reader of a result

    @property
    def family(self) -> str:
        return self.id.partition(".")[0]


@dataclass(frozen=True)
class Catalogue:
    checks: dict[str, Check]
    warning_days: int
    digest: str  # changes with every rule, so that two runs can be compared


def load() -> Catalogue:
    text = resources.files("kudo").joinpath("controls.toml").read_text(encoding="utf-8")
    data = tomllib.loads(text)
    checks = [
        Check(
            **{
                {"pass": "passes", "fail": "fails"}.get(name, name): tuple(value) if name == "tools" else value
                for name, value in entry.items()
            }
        )
        for entry in data["check"]
    ]
    return Catalogue(
        {check.id: check for check in checks}, data["warning_days"], hashlib.sha256(text.encode()).hexdigest()[:12]
    )


def severity_of(vector: str) -> tuple[str, float]:
    """The level and the score. The level follows the rating scale of CVSS 3.1."""
    score = float(CVSS3(vector if vector.startswith("CVSS:") else f"CVSS:3.1/{vector}").base_score)
    return next(level for least, level in SCALE if score >= least), score
