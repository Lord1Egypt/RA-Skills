"""Lossless, deduplicated .claudeignore & .cursorignore scanner and patcher."""

from __future__ import annotations

import contextlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, List, Sequence, Set, Tuple

from log_parsers import (
    BLOAT_DIR_NAMES,
    LOCKFILE_NAMES,
    MINIFIED_RE,
    SOURCEMAP_RE,
    estimate_tokens_from_bytes,
)

# Baseline universal rules recommended whenever matching bloat exists or as safe defaults
STANDARD_BLOAT_RULES: Tuple[str, ...] = (
    "node_modules/",
    "dist/",
    "build/",
    "storybook-static/",
    ".next/",
    "target/",
    "__pycache__/",
    "*.map",
    "*.min.js",
    "*.min.css",
    "pnpm-lock.yaml",
    "package-lock.json",
    "yarn.lock",
)

LARGE_ASSET_THRESHOLD_BYTES = 102_400  # 100 KB
LARGE_ASSET_EXTS = frozenset({".json", ".svg", ".js", ".css", ".mjs", ".log"})
PROTECTED_CONFIG_BASENAMES = frozenset({
    "package.json",
    "tsconfig.json",
    "jsconfig.json",
    "pyproject.toml",
    "composer.json",
})

PATCH_HEADER = "# --- hardfence token-autopsy (auto-healed) ---"


@dataclass
class DetectedBloat:
    pattern: str
    sample_path: str
    size_bytes: int
    estimated_tokens: int
    reason: str


@dataclass
class FilePatchPlan:
    file_path: str
    existed: bool
    added_rules: List[str] = field(default_factory=list)
    existing_rule_count: int = 0
    written: bool = False


@dataclass
class PatchReport:
    root_path: str
    dry_run: bool
    detected: List[DetectedBloat] = field(default_factory=list)
    plans: List[FilePatchPlan] = field(default_factory=list)
    total_bloat_bytes: int = 0
    total_bloat_tokens: int = 0


@contextlib.contextmanager
def _cross_platform_file_lock(fh) -> Iterator[None]:
    """Acquire an exclusive file lock gracefully on POSIX (fcntl) or Windows (msvcrt)."""
    locked = False
    mode = None
    try:
        try:
            import fcntl  # type: ignore

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            locked = True
            mode = "fcntl"
        except ImportError:
            try:
                import msvcrt  # type: ignore

                msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
                locked = True
                mode = "msvcrt"
            except Exception:
                locked = False
        yield
    finally:
        if locked:
            try:
                if mode == "fcntl":
                    import fcntl  # type: ignore

                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                elif mode == "msvcrt":
                    import msvcrt  # type: ignore

                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            except Exception:
                pass


def _normalize_rule(rule: str) -> str:
    return rule.strip().lstrip("./").rstrip("/")


def _dir_size_fast(path: Path, max_files: int = 1500) -> int:
    total = 0
    seen = 0
    for dp, _dns, fns in os.walk(path):
        for fn in fns:
            seen += 1
            if seen > max_files:
                return total
            try:
                total += (Path(dp) / fn).stat().st_size
            except OSError:
                continue
    return total


def scan_workspace_bloat(
    root: Path,
    include_baseline: bool = False,
    max_files: int = 6000,
) -> List[DetectedBloat]:
    """Scan workspace for token-exploding directories, lockfiles, sourcemaps, minified/large JSON/SVG."""
    root = root.resolve()
    by_pattern: Dict[str, DetectedBloat] = {}
    scanned = 0

    def _record(pattern: str, sample: str, size_b: int, reason: str) -> None:
        if pattern in by_pattern:
            prev = by_pattern[pattern]
            prev.size_bytes += size_b
            prev.estimated_tokens = estimate_tokens_from_bytes(prev.size_bytes)
        else:
            by_pattern[pattern] = DetectedBloat(
                pattern=pattern,
                sample_path=sample,
                size_bytes=size_b,
                estimated_tokens=estimate_tokens_from_bytes(size_b),
                reason=reason,
            )

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        if ".git" in dirnames:
            dirnames.remove(".git")

        for dname in list(dirnames):
            if dname in BLOAT_DIR_NAMES:
                full_d = Path(dirpath) / dname
                rel_p = (rel_dir / dname).as_posix() if str(rel_dir) != "." else dname
                sz = _dir_size_fast(full_d)
                _record(f"{dname}/", f"{rel_p}/", sz, f"Generated/dependency directory ({dname}/)")
                dirnames.remove(dname)

        for fname in filenames:
            scanned += 1
            if scanned > max_files:
                break
            fpath = Path(dirpath) / fname
            rel_p = (rel_dir / fname).as_posix() if str(rel_dir) != "." else fname
            try:
                sz = fpath.stat().st_size
            except OSError:
                continue

            lower = fname.lower()
            ext = fpath.suffix.lower()

            if lower in LOCKFILE_NAMES:
                _record(fname, rel_p, sz, "Package manager lockfile")
            elif SOURCEMAP_RE.search(lower):
                _record("*.map", rel_p, sz, "Compiled sourcemap (.map)")
            elif MINIFIED_RE.search(lower):
                pat = "*.min.css" if lower.endswith(".css") else "*.min.js"
                _record(pat, rel_p, sz, "Minified bundle asset")
            elif ext in LARGE_ASSET_EXTS and sz >= LARGE_ASSET_THRESHOLD_BYTES:
                if lower in PROTECTED_CONFIG_BASENAMES and sz < 512_000:
                    continue
                if ext in {".js", ".css", ".mjs"}:
                    # Only flag large JS/CSS if it appears minified (long line) or inside bundle naming
                    if not _looks_minified(fpath):
                        continue
                    _record(rel_p, rel_p, sz, f"Large minified {ext} ({sz // 1024}KB)")
                else:
                    _record(rel_p, rel_p, sz, f"Large {ext} asset ({sz // 1024}KB)")
        if scanned > max_files:
            break

    if include_baseline:
        for rule in STANDARD_BLOAT_RULES:
            if rule not in by_pattern:
                by_pattern[rule] = DetectedBloat(
                    pattern=rule,
                    sample_path=rule,
                    size_bytes=0,
                    estimated_tokens=0,
                    reason="Preventive hardfence guardrail rule",
                )

    items = list(by_pattern.values())
    items.sort(key=lambda d: (-d.size_bytes, d.pattern))
    return items


def _looks_minified(fpath: Path, sample_bytes: int = 8192) -> bool:
    try:
        with fpath.open("r", encoding="utf-8", errors="replace") as fh:
            chunk = fh.read(sample_bytes)
        if not chunk:
            return False
        lines = chunk.splitlines()
        if not lines:
            return False
        max_line = max(len(ln) for ln in lines)
        return max_line >= 1500
    except OSError:
        return False


def _read_existing_rules(ignore_path: Path) -> Tuple[str, Set[str], int]:
    if not ignore_path.is_file():
        return ("", set(), 0)
    with ignore_path.open("r", encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    norm_set: Set[str] = set()
    count = 0
    for line in raw.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            norm_set.add(_normalize_rule(stripped))
            count += 1
    return (raw, norm_set, count)


def patch_ignore_files(
    root: Path,
    dry_run: bool = True,
    target_files: Sequence[str] = (".claudeignore", ".cursorignore"),
    extra_rules: Sequence[str] = (),
    include_baseline_if_empty: bool = True,
) -> PatchReport:
    """Losslessly append missing bloat-ignore rules to .claudeignore and .cursorignore."""
    root = root.resolve()
    detected = scan_workspace_bloat(root, include_baseline=False)
    candidate_rules: List[str] = [d.pattern for d in detected]

    for r in extra_rules:
        if r and r not in candidate_rules:
            candidate_rules.append(r)

    if not candidate_rules and include_baseline_if_empty:
        candidate_rules = list(STANDARD_BLOAT_RULES)

    # Deduplicate candidate_rules while preserving order
    deduped_candidates: List[str] = []
    seen_norm: Set[str] = set()
    for rule in candidate_rules:
        nr = _normalize_rule(rule)
        if nr and nr not in seen_norm:
            seen_norm.add(nr)
            deduped_candidates.append(rule)

    plans: List[FilePatchPlan] = []
    for fname in target_files:
        fpath = root / fname
        existed = fpath.is_file()
        existing_raw, existing_norms, existing_count = _read_existing_rules(fpath)

        missing = [r for r in deduped_candidates if _normalize_rule(r) not in existing_norms]
        plan = FilePatchPlan(
            file_path=str(fpath),
            existed=existed,
            added_rules=missing,
            existing_rule_count=existing_count,
            written=False,
        )

        if missing and not dry_run:
            # Open in a+ mode for safe cross-platform locking and lossless append
            fpath.parent.mkdir(parents=True, exist_ok=True)
            with fpath.open("a+", encoding="utf-8", errors="replace") as fh:
                with _cross_platform_file_lock(fh):
                    fh.seek(0)
                    current_content = fh.read()
                    # Re-check existing rules under lock for strict idempotency
                    locked_norms = {
                        _normalize_rule(ln)
                        for ln in current_content.splitlines()
                        if ln.strip() and not ln.strip().startswith("#")
                    }
                    still_missing = [r for r in missing if _normalize_rule(r) not in locked_norms]
                    if still_missing:
                        prefix = ""
                        if current_content and not current_content.endswith("\n"):
                            prefix = "\n"
                        if current_content.strip():
                            prefix += "\n"
                        block_lines = [PATCH_HEADER] + still_missing
                        fh.seek(0, os.SEEK_END)
                        fh.write(prefix + "\n".join(block_lines) + "\n")
                        fh.flush()
                        plan.added_rules = still_missing
                        plan.written = True
                    else:
                        plan.added_rules = []
                        plan.written = False

        plans.append(plan)

    total_bytes = sum(d.size_bytes for d in detected)
    total_tokens = sum(d.estimated_tokens for d in detected)
    return PatchReport(
        root_path=str(root),
        dry_run=dry_run,
        detected=detected,
        plans=plans,
        total_bloat_bytes=total_bytes,
        total_bloat_tokens=total_tokens,
    )
