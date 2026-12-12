from __future__ import annotations

import ipaddress
from dataclasses import asdict, dataclass
from urllib.parse import urlsplit

from .errors import SkillError

CLIENT_ID = "video-intelligence-workbuddy"
API_AUDIENCE = "video-intelligence-api"
SCOPES = "openid profile email analysis:submit analysis:read reports:read usage:read"
CALLBACK_PATH = "/oauth/callback"


def trusted_base(value: str, *, dev: bool = False) -> str:
    parsed = urlsplit(value)
    host = parsed.hostname or ""
    if (
        parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise SkillError("INVALID_BASE_URL", "Use an HTTPS origin without credentials or path.", 2)
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if dev and parsed.scheme == "http" and host in ("127.0.0.1", "localhost", "::1"):
        return value.rstrip("/")
    if parsed.scheme != "https" or not host or address is not None:
        raise SkillError("INVALID_BASE_URL", "Production requires a public HTTPS hostname.", 2)
    if (
        host == "localhost"
        or "." not in host
        or any(
            host == p or host.endswith("." + p)
            for p in (
                "example.cn",
                "example.com",
                "example.org",
                "example.net",
                "test",
                "invalid",
                "local",
            )
        )
    ):
        raise SkillError("INVALID_BASE_URL", "A real production hostname is required.", 2)
    return value.rstrip("/")


@dataclass(frozen=True)
class Config:
    base_url: str
    issuer: str
    dev: bool = False

    @classmethod
    def create(cls, base_url: str, *, issuer: str | None = None, dev: bool = False) -> Config:
        base = trusted_base(base_url, dev=dev)
        expected = base + "/auth/realms/video-intelligence"
        target = issuer or expected
        parsed = urlsplit(target)
        if target != expected and not (
            dev
            and parsed.scheme == "http"
            and parsed.hostname in ("127.0.0.1", "localhost", "::1")
            and parsed.path == "/realms/video-intelligence"
            and not parsed.query
            and not parsed.fragment
            and not parsed.username
        ):
            raise SkillError(
                "INVALID_ISSUER",
                "Issuer must match the production origin or explicit loopback development realm.",
                2,
            )
        return cls(base, target, dev)

    def as_dict(self) -> dict[str, str | bool]:
        return asdict(self)
