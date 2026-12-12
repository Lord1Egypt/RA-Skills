from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from socket import socket
from typing import Any, cast
from urllib.parse import parse_qs, urlencode, urlsplit

import jwt

from .config import API_AUDIENCE, CALLBACK_PATH, CLIENT_ID, SCOPES, Config
from .errors import SkillError
from .http import Transport, require_success
from .store import CredentialStore, StateStore, identity_key


def validate_token(
    token: str, jwks: dict[str, Any], *, issuer: str, audience: str
) -> dict[str, Any]:
    try:
        if len(token) > 32768:
            raise ValueError
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
            raise ValueError
        keys = jwks.get("keys", [])
        if not isinstance(keys, list) or len(keys) > 64:
            raise ValueError
        matches = [key for key in keys if isinstance(key, dict) and key.get("kid") == header["kid"]]
        if len(matches) != 1:
            raise ValueError
        key = matches[0]
        if (
            key.get("kty") != "RSA"
            or key.get("alg", "RS256") != "RS256"
            or key.get("use", "sig") != "sig"
            or any(field in key for field in ("d", "p", "q", "dp", "dq", "qi", "oth"))
        ):
            raise ValueError
        if "key_ops" in key and key["key_ops"] != ["verify"]:
            raise ValueError
        # Parse only the selected public key, never an attacker-controlled whole JWK set.
        signing_key = jwt.PyJWK.from_dict(key, algorithm="RS256").key
        result: dict[str, Any] = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            audience=audience,
            issuer=issuer,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
        if not isinstance(result["sub"], str) or not result["sub"]:
            raise ValueError
        return result
    except (jwt.PyJWTError, ValueError, TypeError, KeyError, RecursionError):
        raise SkillError(
            "INVALID_TOKEN", "The authorization server returned an invalid signed token.", 3
        ) from None


def validate_id_token(
    token: str, jwks: dict[str, Any], *, issuer: str, nonce: str | None
) -> dict[str, Any]:
    claims = validate_token(token, jwks, issuer=issuer, audience=CLIENT_ID)
    if nonce is not None and not hmac.compare_digest(str(claims.get("nonce", "")), nonce):
        raise SkillError("INVALID_NONCE", "Authorization nonce did not match.", 3)
    if claims.get("azp", CLIENT_ID) != CLIENT_ID:
        raise SkillError("INVALID_TOKEN", "Authorization token is for another client.", 3)
    if (
        isinstance(claims["aud"], list)
        and len(claims["aud"]) > 1
        and claims.get("azp") != CLIENT_ID
    ):
        raise SkillError("INVALID_TOKEN", "Multi-audience token must identify this client.", 3)
    return claims


def callback_code(query: str, expected_state: str) -> str:
    values = parse_qs(query, keep_blank_values=True)
    state = values.get("state", [])
    code = values.get("code", [])
    if len(state) != 1 or not hmac.compare_digest(state[0], expected_state):
        raise SkillError("INVALID_STATE", "Browser authorization state did not match.", 3)
    if "error" in values or len(code) != 1 or not code[0] or len(code[0]) > 8192:
        raise SkillError("AUTHORIZATION_DENIED", "Browser authorization was denied or invalid.", 3)
    return code[0]


class OAuth:
    def __init__(
        self, config: Config, state: StateStore, credentials: CredentialStore, network: Transport
    ) -> None:
        self.config = config
        self.state = state
        self.credentials = credentials
        self.network = network

    def _endpoint(self, endpoint: str) -> str:
        return self.config.issuer + "/protocol/openid-connect/" + endpoint

    def _jwks(self) -> dict[str, Any]:
        status, jwks = self.network.send("GET", self._endpoint("certs"))
        require_success(status)
        return jwks

    def login(self, *, timeout: float = 120) -> dict[str, Any]:
        nonce = secrets.token_urlsafe(32)
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        captured: dict[str, str] = {}

        class Callback(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return  # callback query contains the authorization code

            def do_GET(self) -> None:
                parsed = urlsplit(self.path)
                expected_host = f"127.0.0.1:{cast(HTTPServer, self.server).server_port}"
                if (
                    parsed.path != CALLBACK_PATH
                    or self.headers.get("Host") != expected_host
                    or self.headers.get("Origin")
                ):
                    self.send_error(400)
                    return
                try:
                    captured["code"] = callback_code(parsed.query, state)
                    status = 200
                    body = b"Authorization received. You may close this window."
                except SkillError:
                    status = 400
                    body = b"Authorization rejected. Return to your assistant."
                self.send_response(status)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        class BoundedServer(HTTPServer):
            def get_request(self) -> tuple[socket, Any]:
                connection, address = super().get_request()
                connection.settimeout(2)
                return connection, address

        with self.state.guard("login", timeout=1):
            with BoundedServer(("127.0.0.1", 0), Callback) as server:
                server.timeout = 0.5
                redirect = f"http://127.0.0.1:{server.server_port}{CALLBACK_PATH}"
                authorize = (
                    self._endpoint("auth")
                    + "?"
                    + urlencode(
                        {
                            "client_id": CLIENT_ID,
                            "response_type": "code",
                            "redirect_uri": redirect,
                            "scope": SCOPES,
                            "state": state,
                            "nonce": nonce,
                            "code_challenge": challenge,
                            "code_challenge_method": "S256",
                        }
                    )
                )
                if not webbrowser.open(authorize):
                    raise SkillError(
                        "BROWSER_UNAVAILABLE",
                        "Open a supported desktop browser and retry login.",
                        3,
                    )
                deadline = time.monotonic() + timeout
                while "code" not in captured and time.monotonic() < deadline:
                    server.handle_request()
                if "code" not in captured:
                    raise SkillError(
                        "LOGIN_TIMEOUT",
                        "本次浏览器授权已超时。首次注册请先完成邮箱验证和页面要求的密码设置，"
                        "再回到 WorkBuddy 重新运行 login，用同一账号在新授权页继续。",
                        3,
                    )
            status, tokens = self.network.send(
                "POST",
                self._endpoint("token"),
                data={
                    "client_id": CLIENT_ID,
                    "grant_type": "authorization_code",
                    "code": captured["code"],
                    "redirect_uri": redirect,
                    "code_verifier": verifier,
                },
            )
            require_success(status)
            jwks = self._jwks()
            id_claims = validate_id_token(
                str(tokens.get("id_token", "")), jwks, issuer=self.config.issuer, nonce=nonce
            )
            access_claims = validate_token(
                str(tokens.get("access_token", "")),
                jwks,
                issuer=self.config.issuer,
                audience=API_AUDIENCE,
            )
            subject = id_claims["sub"]
            if subject != access_claims["sub"]:
                raise SkillError(
                    "INVALID_TOKEN", "ID and access tokens refer to different accounts.", 3
                )
            tokens["expires_at"] = min(
                access_claims["exp"], time.time() + int(tokens.get("expires_in", 300))
            )
            tokens.pop("id_token", None)
            with self.state.guard(
                "refresh:" + identity_key(self.config.base_url, subject), timeout=25
            ):
                self.credentials.save(self.config.base_url, subject, tokens)
                self.state.set_account(self.config.base_url, subject)
        return {"authenticated": True, "accountId": subject, "baseUrl": self.config.base_url}

    def refresh(self, subject: str, previous_access: str) -> dict[str, Any]:
        with self.state.guard(
            "refresh:" + identity_key(self.config.base_url, subject),
            timeout=self.network.remaining(),
        ):
            current = self.credentials.load(self.config.base_url, subject)
            if not current:
                raise SkillError("LOGIN_REQUIRED", "Log in again.", 3)
            if current.get("access_token") != previous_access:
                return current
            if not current.get("refresh_token"):
                raise SkillError("LOGIN_REQUIRED", "Session cannot be refreshed; log in again.", 3)
            status, tokens = self.network.send(
                "POST",
                self._endpoint("token"),
                data={
                    "client_id": CLIENT_ID,
                    "grant_type": "refresh_token",
                    "refresh_token": current["refresh_token"],
                },
            )
            if status in (400, 401):
                self.credentials.delete(self.config.base_url, subject)
                raise SkillError(
                    "LOGIN_REQUIRED",
                    "Refresh authorization expired or was revoked; log in again.",
                    3,
                )
            require_success(status)
            if not isinstance(tokens.get("access_token"), str) or not tokens["access_token"]:
                raise SkillError("INVALID_TOKEN", "Refresh returned no access token.", 3)
            # API independently verifies signature/issuer/audience/owner for every request.
            # Initial login verifies both signed tokens; refresh is trusted HTTPS from that issuer.
            if "id_token" in tokens:
                claims = validate_id_token(
                    str(tokens["id_token"]), self._jwks(), issuer=self.config.issuer, nonce=None
                )
                if claims["sub"] != subject:
                    raise SkillError(
                        "INVALID_TOKEN", "Refreshed account does not match this credential slot.", 3
                    )
                tokens.pop("id_token")
            tokens["refresh_token"] = tokens.get("refresh_token", current["refresh_token"])
            tokens["expires_at"] = time.time() + min(int(tokens.get("expires_in", 300)), 300)
            self.credentials.save(self.config.base_url, subject, tokens)
            return tokens

    def logout(self, *, local_only: bool = False) -> dict[str, Any]:
        subject = self.state.account(self.config.base_url)
        with self.state.guard("refresh:" + identity_key(self.config.base_url, subject), timeout=25):
            current = self.credentials.load(self.config.base_url, subject)
            verified = False
            if not local_only:
                if not current or not current.get("refresh_token"):
                    raise SkillError(
                        "REVOCATION_UNVERIFIED",
                        "No refresh token is available for server revocation; use account authorization management.",
                        3,
                    )
                status, _ = self.network.send(
                    "POST",
                    self._endpoint("revoke"),
                    data={
                        "client_id": CLIENT_ID,
                        "token_type_hint": "refresh_token",
                        "token": current["refresh_token"],
                    },
                )
                require_success(status)
                # A successful revocation HTTP response also covers nonexistent tokens.
                # Verify the original refresh authorization can no longer issue tokens.
                probe_status, probe = self.network.send(
                    "POST",
                    self._endpoint("token"),
                    data={
                        "client_id": CLIENT_ID,
                        "grant_type": "refresh_token",
                        "refresh_token": current["refresh_token"],
                    },
                )
                verified = probe_status == 400 and probe.get("error") == "invalid_grant"
                if not verified:
                    if 200 <= probe_status < 300 and isinstance(probe.get("access_token"), str):
                        # Preserve any newly rotated credential for a subsequent verified revoke.
                        current.update(probe)
                        current["expires_at"] = time.time() + min(
                            int(probe.get("expires_in", 300)), 300
                        )
                        self.credentials.save(self.config.base_url, subject, current)
                    raise SkillError(
                        "REVOCATION_UNVERIFIED",
                        "Refresh authorization was not proven revoked; credentials were retained for recovery.",
                        3,
                    )
            self.credentials.delete(self.config.base_url, subject)
            self.state.set_account(self.config.base_url, None)
        return {
            "localCredentialsRemoved": True,
            "serverRevocationRequested": not local_only,
            "serverRevocationVerified": verified,
            "accessTokenResidualSeconds": 300 if verified else None,
            "residualWindowStartsAt": time.time() if verified else None,
            "message": "Original refresh authorization is invalid; already issued access tokens retain their configured remaining lifetime."
            if verified
            else "Local removal only; server authorization was not revoked.",
        }
