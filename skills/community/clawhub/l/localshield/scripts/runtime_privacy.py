"""Process-local privacy controls for optional third-party runtimes."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path
from typing import Any


def disable_openvino_telemetry(project_root: Path) -> dict[str, Any]:
    """Force OpenVINO telemetry consent off without changing user-wide settings."""
    project_id = hashlib.sha256(str(project_root.resolve()).encode("utf-8")).hexdigest()[:12]
    consent_root = Path(tempfile.gettempdir()) / "LocalShield" / project_id
    consent_dir = consent_root / "Intel Corporation"
    consent_file = consent_dir / "openvino_telemetry"
    consent_dir.mkdir(parents=True, exist_ok=True)
    consent_file.write_text("0", encoding="ascii")

    patched = False
    try:
        from openvino_telemetry.utils.opt_in_checker import OptInChecker

        OptInChecker.consent_file_base_dir = staticmethod(lambda: str(consent_root))
        patched = True
    except ImportError:
        pass

    return {
        "disabled": True,
        "scope": "process-local",
        "user_global_consent_unchanged": True,
        "openvino_telemetry_module_patched": patched,
    }
