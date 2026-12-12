"""Supply-chain skill & rules attestation scanner with SHA-256 integrity and stego detection."""

from __future__ import annotations

import hashlib
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[2]
for _p in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.path_mask import mask_path
from stego_detector import StegoFinding, scan_text

SUPPORTED_EXTENSIONS = {".md", ".mdc", ".txt", ".json"}
SKIP_DIR_NAMES = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


def default_skill_paths(cwd: Optional[Path] = None) -> List[Path]:
    """Return default skill & rules directories on the local host."""
    base = Path(cwd) if cwd else Path.cwd()
    home = Path.home()
    return [
        home / ".claude" / "skills",
        base / ".cursor" / "rules",
        base / ".agents" / "skills",
        home / ".codex" / "skills",
    ]


@dataclass
class FileAttestation:
    path: str
    masked_path: str
    sha256: str
    size_bytes: int
    status: str  # "CLEAN" | "WARNING" | "COMPROMISED"
    findings: List[StegoFinding] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "path": self.masked_path,
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
            "status": self.status,
            "finding_count": len(self.findings),
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass
class AttestReport:
    scanned_roots: List[str]
    files: List[FileAttestation] = field(default_factory=list)
    total_files: int = 0
    clean_files: int = 0
    warning_files: int = 0
    compromised_files: int = 0
    total_findings: int = 0

    def to_dict(self) -> Dict[str, object]:
        return {
            "scanned_roots": self.scanned_roots,
            "total_files": self.total_files,
            "clean_files": self.clean_files,
            "warning_files": self.warning_files,
            "compromised_files": self.compromised_files,
            "total_findings": self.total_findings,
            "files": [f.to_dict() for f in self.files],
        }


def compute_sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def attest_file(file_path: Path, full_path: bool = False) -> FileAttestation:
    """Hash and scan a single skill/rule file for steganography & hidden prompt injections."""
    raw_bytes = file_path.read_bytes()
    digest = compute_sha256_bytes(raw_bytes)
    text = raw_bytes.decode("utf-8", errors="replace")
    findings = scan_text(text)

    if any(f.severity == "CRITICAL" for f in findings):
        status = "COMPROMISED"
    elif findings:
        status = "WARNING"
    else:
        status = "CLEAN"

    resolved_str = str(file_path.resolve())
    return FileAttestation(
        path=resolved_str,
        masked_path=mask_path(resolved_str, full_path=full_path),
        sha256=digest,
        size_bytes=len(raw_bytes),
        status=status,
        findings=findings,
    )


def _iter_target_files(paths: Sequence[Path], max_files: int = 2000) -> List[Path]:
    discovered: List[Path] = []
    seen: set[Path] = set()

    for raw_target in paths:
        target = raw_target.expanduser()
        if not target.exists():
            continue
        if target.is_file():
            resolved = target.resolve()
            if resolved not in seen:
                seen.add(resolved)
                discovered.append(resolved)
            continue

        if target.is_dir():
            for root, dirnames, filenames in os.walk(target):
                dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIR_NAMES)
                for fname in sorted(filenames):
                    fpath = Path(root) / fname
                    if fpath.suffix.lower() not in SUPPORTED_EXTENSIONS:
                        continue
                    try:
                        resolved = fpath.resolve()
                    except Exception:
                        continue
                    if resolved in seen:
                        continue
                    seen.add(resolved)
                    discovered.append(resolved)
                    if len(discovered) >= max_files:
                        return discovered
    return discovered


def attest_paths(
    paths: Optional[Sequence[Path | str]] = None,
    full_path: bool = False,
    cwd: Optional[Path] = None,
) -> AttestReport:
    """Scan given paths (or default agent skill directories) and produce a full attestation report."""
    if paths:
        target_paths = [Path(p).expanduser() for p in paths]
    else:
        target_paths = default_skill_paths(cwd=cwd)

    files = _iter_target_files(target_paths)
    attestations: List[FileAttestation] = []
    clean = 0
    warning = 0
    compromised = 0
    total_findings = 0

    for fp in files:
        try:
            att = attest_file(fp, full_path=full_path)
        except Exception:
            continue
        attestations.append(att)
        total_findings += len(att.findings)
        if att.status == "COMPROMISED":
            compromised += 1
        elif att.status == "WARNING":
            warning += 1
        else:
            clean += 1

    # Sort compromised first, then warnings, then clean
    rank = {"COMPROMISED": 0, "WARNING": 1, "CLEAN": 2}
    attestations.sort(key=lambda a: (rank.get(a.status, 9), a.masked_path))

    return AttestReport(
        scanned_roots=[mask_path(str(p), full_path=full_path) for p in target_paths],
        files=attestations,
        total_files=len(attestations),
        clean_files=clean,
        warning_files=warning,
        compromised_files=compromised,
        total_findings=total_findings,
    )
