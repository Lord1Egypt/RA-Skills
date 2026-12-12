"""model_download.py — atomic model download per the local-ai-skill spec.

Downloads into `<dir_name>.partial/`, validates `required_files`, then
atomically renames to `<dir_name>`. A half-finished download is therefore
never mistaken for a complete model, and re-runs resume into the same
`.partial` directory (modelscope skips finished files).
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def base_dir() -> Path:
    return Path.home() / ".openvino"


def models_root() -> Path:
    return base_dir() / "models"


def model_complete(target: Path, required_files: list[str]) -> bool:
    return all(
        (target / f).is_file() and (target / f).stat().st_size > 0
        for f in required_files
    )


def ensure_models(info: dict, log=print) -> None:
    root = models_root()
    root.mkdir(parents=True, exist_ok=True)
    for m in info.get("models", []):
        target = root / m["dir_name"]
        required = m.get("required_files", [])
        if model_complete(target, required):
            log(f"model ready: {target}")
            continue
        partial = root / (m["dir_name"] + ".partial")
        log(f"downloading {m['model_id']} -> {partial}")
        from modelscope import snapshot_download

        snapshot_download(m["model_id"], local_dir=str(partial))
        if not model_complete(partial, required):
            missing = [f for f in required if not (partial / f).is_file()]
            raise RuntimeError(f"model download incomplete, missing: {missing}")
        if target.exists():
            shutil.rmtree(target)
        os.replace(str(partial), str(target))
        log(f"model ready: {target}")
