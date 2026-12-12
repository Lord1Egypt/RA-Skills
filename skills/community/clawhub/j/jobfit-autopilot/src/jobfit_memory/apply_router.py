"""A provider-neutral application router with explicit human-control checkpoints."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ApplyAdapter(ABC):
    name: str

    @abstractmethod
    def can_handle(self, manifest: dict[str, Any]) -> bool: ...

    def discover_jobs(self, source: dict[str, Any]) -> dict[str, Any]:
        return {"status": "NOT_IMPLEMENTED", "adapter": self.name}

    @abstractmethod
    def open_job(self, manifest: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def ensure_login(self, manifest: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def fill_profile(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def upload_resume(self, manifest: dict[str, Any], resume_path: str | None = None) -> dict[str, Any]: ...

    @abstractmethod
    def fill_extra_fields(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]: ...

    def pre_submit_check(self, manifest: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        return {"status": "NOT_IMPLEMENTED", "adapter": self.name}

    @abstractmethod
    def submit(self, manifest: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def verify_result(self, manifest: dict[str, Any]) -> dict[str, Any]: ...

    def inspect_form(self, manifest: dict[str, Any]) -> dict[str, Any]:
        return {"status": "NOT_IMPLEMENTED", "adapter": self.name}

    def dry_run(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
        steps = [self.open_job(manifest), self.ensure_login(manifest), self.inspect_form(manifest), self.fill_profile(manifest, profile),
                 self.upload_resume(manifest), self.fill_extra_fields(manifest, profile), self.submit(manifest),
                 self.verify_result(manifest)]
        status = "paused" if any(step.get("status") in {"paused", "requires_user"} for step in steps) else "dry_run_complete"
        return {"adapter": self.name, "status": status, "steps": steps}


class ApplyRouter:
    def __init__(self, adapters: list[ApplyAdapter]) -> None:
        self.adapters = adapters

    def route(self, manifest: dict[str, Any]) -> ApplyAdapter:
        for adapter in self.adapters:
            if adapter.can_handle(manifest):
                return adapter
        return UnsupportedAdapter()

    def dry_run(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
        return self.route(manifest).dry_run(manifest, profile)

    def discover_jobs(self, source: dict[str, Any]) -> dict[str, Any]:
        probe = {"source": source.get("source", ""), "official_url": source.get("base_url", source.get("list_url", ""))}
        return self.route(probe).discover_jobs(source)


class UnsupportedAdapter(ApplyAdapter):
    name = "unsupported"

    def can_handle(self, manifest: dict[str, Any]) -> bool:
        return True

    def _unsupported(self, step: str) -> dict[str, Any]:
        return {"step": step, "status": "NOT_IMPLEMENTED", "reason": "unsupported_ats"}

    def open_job(self, manifest: dict[str, Any]) -> dict[str, Any]: return self._unsupported("open_job")
    def ensure_login(self, manifest: dict[str, Any]) -> dict[str, Any]: return self._unsupported("ensure_login")
    def fill_profile(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]: return self._unsupported("fill_profile")
    def upload_resume(self, manifest: dict[str, Any], resume_path: str | None = None) -> dict[str, Any]: return self._unsupported("upload_resume")
    def fill_extra_fields(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]: return self._unsupported("fill_extra_fields")
    def submit(self, manifest: dict[str, Any]) -> dict[str, Any]: return self._unsupported("submit")
    def verify_result(self, manifest: dict[str, Any]) -> dict[str, Any]: return self._unsupported("verify_result")
