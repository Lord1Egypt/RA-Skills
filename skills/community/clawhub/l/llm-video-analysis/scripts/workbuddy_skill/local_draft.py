"""Prepare a private, versioned input folder for the host's vision model."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from urllib.parse import urlsplit

import httpx

from .client import ApiClient, resource_id
from .config import trusted_base
from .errors import SkillError

MAX_ASSET_BYTES = 5 * 1024**2
MAX_TOTAL_BYTES = 128 * 1024**2


def invalid_materials() -> SkillError:
    return SkillError(
        "INVALID_DRAFT_MATERIALS", "The analysis materials are incomplete or invalid.", 4
    )


def draft_path(job_id: str) -> str:
    return "/api/v1/analysis-jobs/" + resource_id(job_id) + "/local-draft"


def revision_id(value: object) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[a-f0-9]{64}", value) is None:
        raise invalid_materials()
    return value


def instruction(api: ApiClient, job_id: str, revision: str, stage: str) -> dict[str, Any]:
    if stage not in ("analysis", "creative"):
        raise SkillError("INVALID_STAGE", "Choose analysis or creative.", 2)
    result = api.request(
        "GET",
        draft_path(job_id) + "/instructions/" + stage,
        params={"revision": revision_id(revision)},
    )
    if (
        result.get("jobId") != job_id
        or result.get("revision") != revision
        or result.get("stage") != stage
        or not isinstance(result.get("instruction"), str)
        or not result["instruction"].strip()
    ):
        raise invalid_materials()
    return result


async def download(client: httpx.AsyncClient, url: str, size: int) -> bytes:
    # Signed storage requests use a separate HTTP client with no bearer token or cookies.
    async with client.stream("GET", url, headers={"Accept-Encoding": "identity"}) as response:
        if response.status_code != 200:
            raise SkillError(
                "DRAFT_DOWNLOAD_FAILED", "Prepare the materials again for fresh download links.", 4
            )
        result = bytearray()
        async for chunk in response.aiter_raw(chunk_size=64 * 1024):
            result.extend(chunk)
            if len(result) > size:
                raise invalid_materials()
        if len(result) != size:
            raise invalid_materials()
        return bytes(result)


def check_frame_index(data: bytes, grids: int) -> None:
    try:
        frames = json.loads(data)["frames"]
        if not isinstance(frames, list) or not frames or (len(frames) + 15) // 16 != grids:
            raise ValueError
        last = 0.0
        for frame in frames:
            timestamp = frame["timestamp_sec"]
            if (
                type(timestamp) not in (int, float)
                or not math.isfinite(timestamp)
                or timestamp < last
                or not isinstance(frame["file"], str)
            ):
                raise ValueError
            last = timestamp
    except (KeyError, TypeError, ValueError, OverflowError):
        raise invalid_materials() from None


async def fetch_assets(items: object, target: Path, *, dev: bool) -> None:
    if not isinstance(items, list) or not 2 <= len(items) <= 101:
        raise invalid_materials()
    total = 0
    for i, item in enumerate(items):
        name = f"grid_{i:03d}.jpg" if i else "frames.json"
        if (
            not isinstance(item, dict)
            or item.get("name") != name
            or not isinstance(item.get("downloadUrl"), str)
        ):
            raise invalid_materials()
        size = item.get("sizeBytes")
        if type(size) is not int or not 0 < size <= MAX_ASSET_BYTES:
            raise invalid_materials()
        total += size
        if total > MAX_TOTAL_BYTES:
            raise invalid_materials()
        url = item["downloadUrl"]
        parts = urlsplit(url)
        trusted_base(f"{parts.scheme}://{parts.netloc}", dev=dev)
        if parts.fragment or not parts.query:
            raise invalid_materials()
        async with httpx.AsyncClient(
            trust_env=False, follow_redirects=False, timeout=httpx.Timeout(10, connect=5)
        ) as client:
            data = await asyncio.wait_for(download(client, url, size), timeout=25)
        if i == 0:
            check_frame_index(data, len(items) - 1)
        elif not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
            raise invalid_materials()
        (target / name).write_bytes(data)


def _bounded_read(path: Path, limit: int) -> bytes:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise invalid_materials()
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise invalid_materials()
    return data


def _input_names(grids: int) -> list[str]:
    return ["context.json", "frames.json", *(f"grid_{i:03d}.jpg" for i in range(1, grids + 1))]


def resume(job_id: str, revision: str, workspace: Path) -> dict[str, Any]:
    directory = workspace.resolve() / f"{resource_id(job_id)}-{revision_id(revision)}"
    try:
        if directory.is_symlink() or not directory.is_dir():
            raise invalid_materials()
        hashes = json.loads(_bounded_read(directory / "checksums.json", 32_768))
        grids = len(hashes) - 2
        if (
            not isinstance(hashes, dict)
            or not 1 <= grids <= 100
            or set(hashes) != set(_input_names(grids))
        ):
            raise invalid_materials()
        total = 0
        for name, expected in hashes.items():
            data = _bounded_read(directory / name, MAX_ASSET_BYTES)
            total += len(data)
            if (
                total > MAX_TOTAL_BYTES + MAX_ASSET_BYTES
                or hashlib.sha256(data).hexdigest() != expected
            ):
                raise invalid_materials()
        context = json.loads(_bounded_read(directory / "context.json", MAX_ASSET_BYTES))
        if context["jobId"] != job_id or context["revision"] != revision:
            raise invalid_materials()
    except (SkillError, OSError, TypeError, KeyError, ValueError):
        raise SkillError(
            "DRAFT_INPUT_CHANGED",
            "Existing inputs differ or are unavailable. Prepare in a clean workspace or verify the revision.",
            4,
        ) from None
    return {"jobId": job_id, "revision": revision, "directory": str(directory), "gridCount": grids}


def check_observations(prepared: dict[str, Any]) -> dict[str, Any]:
    directory = Path(prepared["directory"])
    try:
        frames = json.loads(_bounded_read(directory / "frames.json", MAX_ASSET_BYTES))["frames"]
        observations = json.loads(_bounded_read(directory / "observations.json", 1_048_576))
        if not isinstance(observations, list) or not 1 <= len(observations) <= len(frames):
            raise ValueError
        covered: set[int] = set()
        seen: set[int] = set()
        for item in observations:
            grid, frame, seconds = item["grid"], item["frame"], item["seconds"]
            if (
                type(grid) is not int
                or type(frame) is not int
                or frame in seen
                or not 1 <= frame <= len(frames)
                or grid != (frame - 1) // 16 + 1
                or type(seconds) not in (int, float)
                or seconds != frames[frame - 1]["timestamp_sec"]
                or not isinstance(item["observation"], str)
                or not item["observation"].strip()
            ):
                raise ValueError
            seen.add(frame)
            covered.add(grid)
        if len(covered) != prepared["gridCount"]:
            raise ValueError
    except (SkillError, OSError, ValueError, KeyError, TypeError):
        raise SkillError(
            "INVALID_OBSERVATIONS",
            "Check grid coverage, frame numbers, timestamps and observations.",
            4,
        ) from None
    return {**prepared, "observedFrames": len(seen)}


def prepare(api: ApiClient, job_id: str, workspace: Path) -> dict[str, Any]:
    if not workspace.is_dir():
        raise SkillError(
            "WORKSPACE_REQUIRED", "Select an existing authorized workspace directory.", 2
        )
    result = api.request("GET", draft_path(job_id) + "/materials")
    if result.get("jobId") != job_id or not isinstance(result.get("transcript"), list):
        raise invalid_materials()
    revision = revision_id(result.get("revision"))
    destination = workspace.resolve() / f"{job_id}-{revision}"
    if not destination.is_symlink() and (destination / "checksums.json").is_file():
        return resume(job_id, revision, workspace)
    try:
        with TemporaryDirectory(dir=workspace, prefix=".draft-") as staging:
            inputs = Path(staging) / "inputs"
            inputs.mkdir(mode=0o700)
            asyncio.run(
                asyncio.wait_for(
                    fetch_assets(result.get("assets"), inputs, dev=api.config.dev), timeout=180
                )
            )
            metadata = {
                key: result[key]
                for key in (
                    "jobId",
                    "revision",
                    "title",
                    "outputLanguage",
                    "durationMs",
                    "video",
                    "transcript",
                )
            }
            (inputs / "context.json").write_text(
                json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
            )
            hashes = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in inputs.iterdir()
            }
            checksum_file = inputs / "checksums.json"
            checksum_file.write_text(json.dumps(hashes, sort_keys=True), encoding="utf-8")
            # Atomic publication avoids a partially populated folder after network failure.
            try:
                if destination.exists() or destination.is_symlink():
                    raise FileExistsError
                inputs.rename(destination)
            except OSError:
                if destination.is_symlink() or not destination.is_dir():
                    raise
                for name in hashes:
                    path = inputs / name
                    existing = destination / path.name
                    if (
                        existing.is_symlink()
                        or not existing.is_file()
                        or existing.stat().st_size != path.stat().st_size
                        or existing.read_bytes() != path.read_bytes()
                    ):
                        raise SkillError(
                            "DRAFT_INPUT_CHANGED",
                            "Existing inputs differ. Choose another workspace to preserve your drafts.",
                            4,
                        ) from None
                # Upgrade a pre-0.3 workspace only after comparing each original input.
                checksum_file.replace(destination / "checksums.json")
    except (httpx.HTTPError, TimeoutError):
        raise SkillError(
            "DRAFT_DOWNLOAD_FAILED", "Material download failed. Retry prepare to renew links.", 4
        ) from None
    except OSError:
        raise SkillError(
            "WORKSPACE_UNAVAILABLE",
            "Could not prepare the workspace; check its path and permissions.",
            2,
        ) from None
    return {
        "jobId": job_id,
        "revision": revision,
        "directory": str(destination),
        "gridCount": len(result["assets"]) - 1,
    }
