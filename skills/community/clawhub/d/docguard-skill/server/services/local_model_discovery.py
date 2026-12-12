"""
Local model discovery.

When ``model_config.yaml`` sets ``model.path: "auto"`` (or leaves it empty), this
module scans the local machine for any usable model and returns a structured
manifest the LLM service can use without further user configuration.

Discovery sources (highest → lowest priority):

1. **OpenVINO IR directories** under ``<skill>/.openvino/models/*`` that look
   like a valid model (must contain ``openvino_model.xml`` or
   ``openvino_model.bin``). These are usable by the in-process OpenVINO GenAI
   runtime.

2. **GGUF models** registered in WorkBuddy's local-models registry
   (``~/.workbuddy/local-models/state.json``). These need a ``llama-server``
   (or any OpenAI-compatible wrapper) listening on localhost to actually be
   invoked; the discovery returns the model path AND probes common ports to
   detect a running server.

The module is dependency-free (stdlib only) so it can run inside any venv.
"""
from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ----------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------

# Standard llama-server / OpenAI-compatible endpoints the WorkBuddy desktop
# daemon and user setups commonly bind to. Add new ports here if you use
# something different; the probe is cheap (connect-only).
DEFAULT_LLAMA_PORTS: Tuple[int, ...] = (8888, 8889, 9999, 8080, 8000)

# Well-known WorkBuddy local-models directory layout.
# Note: these are functions, not module-level Path objects, because some test
# harnesses (monkeypatch) redirect Path.home() AFTER import. Module-level
# evaluation would freeze the path before patching.
WORKBUDDY_STATE_JSON = lambda: Path.home() / ".workbuddy" / "local-models" / "state.json"
WORKBUDDY_LOCAL_MODELS_DIR = lambda: Path.home() / ".workbuddy" / "local-models"

# Files that mark a directory as a valid OpenVINO IR model (either suffices).
OV_IR_MARKERS: Tuple[str, ...] = ("openvino_model.xml", "openvino_model.bin")


# ----------------------------------------------------------------------
# Data classes
# ----------------------------------------------------------------------

@dataclass
class IRModel:
    """An OpenVINO IR directory usable by the in-process GenAI runtime."""
    path: str           # absolute path to the model directory
    name: str           # basename(path) — used as display name
    size_bytes: int     # total size on disk

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class GGUFModel:
    """A GGUF model file registered in WorkBuddy's state.json."""
    name: str           # registry key (e.g. "qwen3.6-35b-a3b-pruned-v2")
    file_path: str      # absolute path to the .gguf file
    size_bytes: int
    server_endpoint: Optional[str] = None   # filled in by server probe
    server_reachable: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DiscoveryResult:
    """Aggregate discovery result for a single model_config.yaml evaluation."""
    ir_models: List[IRModel] = field(default_factory=list)
    gguf_models: List[GGUFModel] = field(default_factory=list)
    probed_ports: List[int] = field(default_factory=list)
    # The single best pick the LLM service should prefer:
    preferred_ir: Optional[str] = None
    preferred_gguf: Optional[GGUFModel] = None
    # Errors / notes collected during scan; surfaced for diagnostics.
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ir_models": [m.to_dict() for m in self.ir_models],
            "gguf_models": [m.to_dict() for m in self.gguf_models],
            "probed_ports": self.probed_ports,
            "preferred_ir": self.preferred_ir,
            "preferred_gguf": (
                self.preferred_gguf.to_dict() if self.preferred_gguf else None
            ),
            "warnings": self.warnings,
        }


# ----------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------

def discover_local_models(
    skill_root: Path,
    *,
    extra_gguf_search_dirs: Optional[List[Path]] = None,
    llama_ports: Tuple[int, ...] = DEFAULT_LLAMA_PORTS,
    llama_endpoint_env: str = "DOCGUARD_LLAMA_SERVER_ENDPOINT",
    timeout: float = 0.5,
) -> DiscoveryResult:
    """Scan the local machine for any usable LLM.

    Args:
        skill_root: Project root for DocGuard (used to locate
            ``.openvino/models``).
        extra_gguf_search_dirs: Additional directories to scan for *.gguf
            files when state.json is missing.
        llama_ports: TCP ports to probe for a running llama-server.
        llama_endpoint_env: Environment variable name that may carry an
            explicit OpenAI-compatible endpoint (takes precedence over
            port probing).
        timeout: Socket / HTTP timeout per probe in seconds.

    Returns:
        A :class:`DiscoveryResult` describing what was found.
    """
    result = DiscoveryResult()
    result.ir_models = _scan_openvino_irs(skill_root, result.warnings)
    result.gguf_models = _scan_gguf_models(
        result.warnings, extra_search_dirs=extra_gguf_search_dirs
    )

    # If user supplied an explicit endpoint via env, probe it first.
    explicit = os.environ.get(llama_endpoint_env, "").strip()
    if explicit:
        ok, msg = _probe_http_endpoint(explicit + "/models", timeout=timeout)
        result.probed_ports.append(-1)  # sentinel meaning "env var was used"
        if ok:
            _attach_endpoint(result.gguf_models, explicit)
            result.warnings.append(f"Using explicit llama endpoint from env: {explicit}")
        else:
            result.warnings.append(
                f"Env {llama_endpoint_env}={explicit!r} set but /models unreachable: {msg}"
            )
    else:
        # Probe each port; first reachable wins.
        for port in llama_ports:
            result.probed_ports.append(port)
            url = f"http://127.0.0.1:{port}/v1/models"
            ok, msg = _probe_http_endpoint(url, timeout=timeout)
            if ok:
                endpoint = f"http://127.0.0.1:{port}/v1"
                _attach_endpoint(result.gguf_models, endpoint)
                result.warnings.append(f"Detected llama-server on {endpoint}")
                break

    # Pick preferred candidates.
    if result.ir_models:
        result.preferred_ir = result.ir_models[0].path
    for g in result.gguf_models:
        if g.server_reachable:
            result.preferred_gguf = g
            break
    return result


def should_auto_discover(model_cfg: Dict[str, Any]) -> bool:
    """Return True if the user explicitly opted into auto-discovery.

    Auto-discovery is on when ``model.auto_discover`` is True, or when
    ``model.path`` is missing/empty/``"auto"``.
    """
    if "auto_discover" in model_cfg:
        return bool(model_cfg.get("auto_discover"))
    path = (model_cfg.get("path") or "").strip()
    return path in ("", "auto")


# ----------------------------------------------------------------------
# Scanners
# ----------------------------------------------------------------------

def _scan_openvino_irs(skill_root: Path, warnings: List[str]) -> List[IRModel]:
    out: List[IRModel] = []
    models_dir = skill_root / ".openvino" / "models"
    if not models_dir.is_dir():
        warnings.append(f"No OpenVINO models directory: {models_dir}")
        return out
    for child in sorted(models_dir.iterdir()):
        if not child.is_dir():
            continue
        if not _looks_like_ov_ir(child):
            continue
        try:
            size = sum(p.stat().st_size for p in child.rglob("*") if p.is_file())
        except OSError:
            size = 0
        out.append(IRModel(path=str(child.resolve()), name=child.name, size_bytes=size))
    if not out:
        warnings.append(f"No valid OpenVINO IR found under {models_dir}")
    return out


def _looks_like_ov_ir(d: Path) -> bool:
    """Quick sanity check: at least one marker file is present."""
    return any((d / m).is_file() for m in OV_IR_MARKERS)


def _scan_gguf_models(
    warnings: List[str],
    *,
    extra_search_dirs: Optional[List[Path]] = None,
) -> List[GGUFModel]:
    out: List[GGUFModel] = []
    state_path = WORKBUDDY_STATE_JSON()
    if state_path.is_file():
        try:
            data = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            warnings.append(f"Failed to read {state_path}: {exc}")
            data = {}
        for name, entry in (data.get("downloaded") or {}).items():
            if not entry.get("enabled", True):
                continue
            fp = entry.get("filePath") or ""
            if not fp:
                continue
            p = Path(fp)
            if not p.is_file():
                # state.json may carry a forward-slash or relative path; best
                # effort absolute resolution.
                try:
                    p = (WORKBUDDY_LOCAL_MODELS_DIR() / fp).resolve()
                except OSError:
                    continue
            if not p.is_file() or not p.suffix.lower() == ".gguf":
                continue
            try:
                size = p.stat().st_size
            except OSError:
                size = 0
            out.append(GGUFModel(name=name, file_path=str(p.resolve()), size_bytes=size))
    else:
        warnings.append(f"WorkBuddy state.json missing: {state_path}")

    # Fallback: glob for *.gguf under common dirs (helps when state.json is
    # absent or user hand-installed models).
    if not out:
        roots: List[Path] = [WORKBUDDY_LOCAL_MODELS_DIR() / "files"]
        if extra_search_dirs:
            roots.extend(extra_search_dirs)
        for root in roots:
            if not root.is_dir():
                continue
            for gguf in sorted(root.glob("*.gguf")):
                try:
                    size = gguf.stat().st_size
                except OSError:
                    size = 0
                out.append(
                    GGUFModel(
                        name=gguf.stem,
                        file_path=str(gguf.resolve()),
                        size_bytes=size,
                    )
                )
        if out:
            warnings.append("Loaded GGUF models via filesystem scan (state.json missing)")
    return out


# ----------------------------------------------------------------------
# Network probing
# ----------------------------------------------------------------------

def _probe_http_endpoint(url: str, *, timeout: float) -> Tuple[bool, str]:
    """Return (reachable, message). Cheap GET /v1/models check."""
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if 200 <= resp.status < 300:
                return True, "ok"
            return False, f"HTTP {resp.status}"
    except (urllib.error.URLError, socket.timeout, ConnectionRefusedError, OSError) as exc:
        return False, str(exc)


def _attach_endpoint(models: List[GGUFModel], endpoint: str) -> None:
    for g in models:
        g.server_endpoint = endpoint
        g.server_reachable = True