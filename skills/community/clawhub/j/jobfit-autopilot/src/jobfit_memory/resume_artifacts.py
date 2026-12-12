"""Private, hash-verified sources for files an ATS adapter may upload.

The registry deliberately stores only a path, format, fingerprint and label.  It
never copies a resume into the project or falls back to scanning the computer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY = ROOT / "data" / "private" / "resume_registry.json"
UPLOAD_FORMATS = {".pdf", ".doc", ".docx"}


def sha256_file(path: str | Path) -> str:
    """Return a streaming SHA-256 fingerprint without reading resume text."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ResumeArtifactProvider(ABC):
    """Contract for a trusted resume artifact source."""

    @abstractmethod
    def get_resume(self, version: str) -> dict[str, Any]: ...

    @abstractmethod
    def verify_hash(self, version: str) -> dict[str, Any]: ...

    @abstractmethod
    def register_resume(self, version: str, path: str | Path, label: str = "") -> dict[str, Any]: ...

    @abstractmethod
    def get_tailored_artifact(self, job_id: str) -> dict[str, Any]: ...


class RegisteredResumeProvider(ResumeArtifactProvider):
    """Uses only explicit A/B entries in ``data/private/resume_registry.json``."""

    def __init__(self, registry_path: str | Path = DEFAULT_REGISTRY, application_root: str | Path | None = None) -> None:
        self.registry_path = Path(registry_path).expanduser().resolve()
        self.application_root = Path(application_root or ROOT / "applications").expanduser().resolve()

    def _load(self) -> dict[str, Any]:
        if not self.registry_path.is_file():
            return {}
        data = json.loads(self.registry_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("resume_registry.json must be a JSON object keyed by A/B")
        return data

    def _write(self, data: dict[str, Any]) -> None:
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.registry_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _entry(self, version: str) -> dict[str, Any]:
        if version not in {"A", "B"}:
            raise ValueError("resume version must be A or B")
        entry = self._load().get(version)
        if not isinstance(entry, dict) or not str(entry.get("path") or "").strip():
            raise ValueError(f"Resume {version} is not registered. Register an explicit local PDF/DOCX first.")
        return entry

    def verify_hash(self, version: str) -> dict[str, Any]:
        entry = self._entry(version)
        path = Path(str(entry["path"])).expanduser().resolve()
        if not path.is_file():
            return {"version": version, "valid": False, "reason": "registered_file_missing", "path": str(path)}
        actual = sha256_file(path)
        expected = str(entry.get("hash") or "")
        return {
            "version": version, "valid": bool(expected) and actual == expected,
            "path": str(path), "expected_hash": expected, "actual_hash": actual,
            "reason": "" if expected and actual == expected else "registered_hash_mismatch",
        }

    def get_resume(self, version: str) -> dict[str, Any]:
        entry = self._entry(version)
        verified = self.verify_hash(version)
        if not verified["valid"]:
            raise ValueError(f"Registered resume {version} cannot be used: {verified['reason']}")
        path = Path(verified["path"])
        suffix = path.suffix.lower()
        if suffix not in UPLOAD_FORMATS:
            raise ValueError(f"Registered resume {version} has unsupported format {suffix or '(none)'}")
        return {
            "registered": True, "version": version, "path": str(path), "filename": path.name,
            "format": suffix.lstrip("."), "extension": suffix, "hash": verified["actual_hash"],
            "label": str(entry.get("label") or ""), "uploadable": True,
            "source": "private_resume_registry",
        }

    def register_resume(self, version: str, path: str | Path, label: str = "") -> dict[str, Any]:
        if version not in {"A", "B"}:
            raise ValueError("resume version must be A or B")
        resolved = Path(path).expanduser().resolve()
        if not resolved.is_absolute() or not resolved.is_file():
            raise ValueError("register_resume requires an existing explicit absolute file path")
        if resolved.suffix.lower() not in UPLOAD_FORMATS:
            raise ValueError("Only PDF, DOC and DOCX resume files may be registered")
        data = self._load()
        data[version] = {
            "path": str(resolved), "format": resolved.suffix.lower().lstrip("."),
            "hash": sha256_file(resolved), "label": label or str(data.get(version, {}).get("label") or ""),
        }
        self._write(data)
        return self.get_resume(version)

    def get_tailored_artifact(self, job_id: str) -> dict[str, Any]:
        path = self.application_root / str(job_id) / "tailored_resume.md"
        return {"available": path.is_file(), "path": str(path), "format": "markdown", "uploadable": False,
                "constraint": "Tailored Markdown is an editing draft, not an uploaded formal resume."}
