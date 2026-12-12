from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections.abc import Sequence
from importlib import metadata
from pathlib import Path
from typing import Any, NoReturn
from urllib.parse import parse_qs, urlsplit

from . import __version__
from .client import ApiClient, resource_id
from .config import Config
from .errors import SkillError
from .local_draft import check_observations, instruction, prepare, resume, revision_id
from .store import CredentialStore, StateStore


def state_directory() -> Path:
    if sys.platform == "win32":
        location = os.environ.get("LOCALAPPDATA")
        if not location:
            raise SkillError(
                "STATE_DIRECTORY_UNAVAILABLE", "Windows LOCALAPPDATA is not available.", 2
            )
        return Path(location) / "LLMAnalyzeVideo" / "WorkBuddy"
    return Path.home() / "Library" / "Application Support" / "LLMAnalyzeVideo" / "WorkBuddy"


def safe_json(value: Any) -> Any:
    sensitive = {
        "access_token",
        "refresh_token",
        "id_token",
        "authorization",
        "password",
        "cookie",
        "code_verifier",
        "client_secret",
    }
    if isinstance(value, dict):
        return {key: safe_json(item) for key, item in value.items() if key.lower() not in sensitive}
    if isinstance(value, list):
        return [safe_json(item) for item in value]
    if isinstance(value, str):
        value = re.sub(
            r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b", "[redacted-token]", value
        )

        def redact(match: re.Match[str]) -> str:
            text = match.group(0)
            parsed = urlsplit(text)
            queries = {key.lower() for key in parse_qs(parsed.query)}
            if parsed.username or queries.intersection(
                {
                    "x-amz-signature",
                    "signature",
                    "token",
                    "access_token",
                    "refresh_token",
                    "sig",
                    "code",
                }
            ):
                return "[redacted-url]"
            return text

        return re.sub(r"https?://[^\s<>]+", redact, value)
    return value


class JsonParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise SkillError(
            "INVALID_ARGUMENTS", "Invalid arguments; use --help for command syntax.", 2
        )


def parser() -> argparse.ArgumentParser:
    root = JsonParser(description="LLMAnalyzeVideo independent Skill API client")
    root.add_argument(
        "--state-dir",
        type=Path,
        help="Private client state directory (contains no access/refresh tokens)",
    )
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="command", required=True, parser_class=JsonParser)
    commands.add_parser("doctor")
    configure = commands.add_parser("configure")
    configure.add_argument("--base-url", required=True)
    configure.add_argument("--issuer")
    configure.add_argument("--dev", action="store_true")
    commands.add_parser("login")
    commands.add_parser("auth-status")
    logout = commands.add_parser("logout")
    logout.add_argument("--local-only", action="store_true")
    commands.add_parser("usage")
    submit = commands.add_parser("submit")
    submit.add_argument("--source-url", required=True)
    submit.add_argument("--options", default="{}", help="JSON analysis options")
    submit.add_argument(
        "--confirm-charge",
        action="store_true",
        help="User authorized the cloud task and disclosed credit policy",
    )
    submit.add_argument("--wait", action="store_true")
    preprocess = commands.add_parser("preprocess")
    preprocess.add_argument("--source-url", required=True)
    preprocess.add_argument("--rate", type=int, required=True, help="Confirmed credits per started minute")
    preprocess.add_argument("--confirm-charge", action="store_true")
    preprocess.add_argument("--wait", action="store_true")
    jobs = commands.add_parser("jobs")
    jobs.add_argument("--limit", type=int, default=20)
    jobs.add_argument("--cursor")
    status = commands.add_parser("status")
    status.add_argument("job_id")
    status.add_argument("--wait", action="store_true")
    status.add_argument("--interval", type=float, default=5)
    status.add_argument("--budget", type=float, default=120)
    report = commands.add_parser("report")
    report.add_argument("job_id")
    report.add_argument(
        "--view", choices=["summary", "analysis", "creative", "all"], default="summary"
    )
    draft = commands.add_parser("draft-prepare")
    draft.add_argument("job_id")
    draft.add_argument("--workspace", type=Path, required=True)
    stage = commands.add_parser("draft-instruction")
    stage.add_argument("job_id")
    stage.add_argument("--revision", required=True)
    stage.add_argument("--stage", choices=["analysis", "creative"], required=True)
    for command in ("draft-resume", "draft-check-observations"):
        offline = commands.add_parser(command)
        offline.add_argument("job_id")
        offline.add_argument("--revision", required=True)
        offline.add_argument("--workspace", type=Path, required=True)
    return root


def run(args: argparse.Namespace, *, release_path: Path | None = None) -> dict[str, Any]:
    if release_path is None:
        release_path = Path(__file__).resolve().parents[1] / "release.json"
    if args.command in ("draft-resume", "draft-check-observations"):
        inputs = resume(resource_id(args.job_id), revision_id(args.revision), args.workspace)
        if args.command == "draft-check-observations":
            return check_observations(inputs)
        return inputs
    state = StateStore(args.state_dir or state_directory())
    if args.command == "configure":
        config = Config.create(args.base_url, issuer=args.issuer, dev=args.dev)
        state.configure(config.as_dict())
        return {"configured": True, **config.as_dict()}
    if args.command == "doctor":
        credentials = CredentialStore()
        configured = state.config()
        if not configured and release_path.exists():
            configured = json.loads(release_path.read_text(encoding="utf-8"))
        if configured:
            Config.create(
                str(configured["base_url"]),
                issuer=configured.get("issuer"),
                dev=bool(configured.get("dev", False)),
            )
        return {
            "version": __version__,
            "python": sys.version.split()[0],
            "pythonSupported": sys.version_info[:2] == (3, 12),
            "platform": sys.platform,
            "credentialBackend": type(credentials.backend).__name__,
            "networkChecked": False,
            "configured": bool(configured),
            "baseUrl": configured.get("base_url"),
            "dependencies": {
                name: metadata.version(name)
                for name in ("httpx", "PyJWT", "keyring", "cryptography")
            },
            "credentialAccessChecked": False,
            "message": "Run login then usage to verify TLS, browser authorization and API reachability.",
        }
    raw_config = state.config()
    if not raw_config:
        # release.json is injected by the deterministic builder, never read project environment files.
        if not release_path.exists():
            raise SkillError(
                "NOT_CONFIGURED", "Run configure with the verified public service origin.", 2
            )
        raw_config = json.loads(release_path.read_text(encoding="utf-8"))
    config = Config.create(
        str(raw_config["base_url"]),
        issuer=raw_config.get("issuer"),
        dev=bool(raw_config.get("dev", False)),
    )
    credentials = CredentialStore()
    api = ApiClient(config, state, credentials)
    if args.command == "draft-prepare":
        return prepare(api, resource_id(args.job_id), args.workspace)
    if args.command == "draft-instruction":
        return instruction(api, resource_id(args.job_id), args.revision, args.stage)
    if args.command == "login":
        return api.oauth.login()
    if args.command == "auth-status":
        login_guidance = {
            "authenticated": False,
            "networkChecked": False,
            "nextCommand": "login",
            "message": (
                "在 WorkBuddy 运行 login，用 LLMAnalyzeVideo 账号完成浏览器授权。"
                "首次使用请在该授权页选择「免费注册」，填写邮箱，打开验证邮件，"
                "按页面提示设置密码并完成授权，再回到 WorkBuddy。"
            ),
        }
        try:
            subject = state.account(config.base_url)
        except SkillError as error:
            if error.code != "LOGIN_REQUIRED":
                raise
            return login_guidance
        tokens = credentials.load(config.base_url, subject)
        if not tokens:
            return {
                **login_guidance,
                "accountId": subject,
                "accessTokenExpired": False,
                "refreshAvailable": False,
            }
        return {
            "authenticated": True,
            "accessTokenExpired": float(tokens.get("expires_at", 0)) <= time.time(),
            "refreshAvailable": bool(tokens.get("refresh_token")),
            "accountId": subject,
            "networkChecked": False,
        }
    if args.command == "logout":
        return api.oauth.logout(local_only=args.local_only)
    if args.command == "usage":
        result = api.request("GET", "/api/v1/usage/client-capabilities")
        result.pop("actionUrl", None)
        balance = result.get("creditsBalance")
        policy = result.get("policy")
        rates = (
            policy.get("creditsPerStartedMinute") if isinstance(policy, dict) else None,
            result.get("preprocessingCreditsPerStartedMinute"),
        )
        if type(balance) is int and (
            balance <= 0 or any(type(rate) is int and balance < rate for rate in rates)
        ):
            result["actionUrl"] = config.base_url + "/credits"
        return result
    if args.command == "preprocess":
        if not args.confirm_charge or not 1 <= args.rate <= 429496729:
            raise SkillError("CONFIRMATION_REQUIRED", "Confirm the current preprocessing rate.", 2)
        result = api.submit(args.source_url, {"localPreprocessingRate": args.rate})
        if args.wait:
            result["job"] = api.poll(resource_id(result["jobId"]))
        return result
    if args.command == "submit":
        if not args.confirm_charge:
            raise SkillError(
                "CONFIRMATION_REQUIRED",
                "Confirm cloud upload, credit policy and this task before passing --confirm-charge.",
                2,
            )
        try:
            options = json.loads(args.options)
        except ValueError:
            raise SkillError("INVALID_OPTIONS", "Options must be a JSON object.", 2) from None
        if not isinstance(options, dict):
            raise SkillError("INVALID_OPTIONS", "Options must be a JSON object.", 2)
        if "localPreprocessingRate" in options:
            raise SkillError("INVALID_OPTIONS", "Use preprocess to confirm a local preparation.", 2)
        result = api.submit(args.source_url, options)
        if args.wait:
            result["job"] = api.poll(resource_id(result["jobId"]))
        return result
    if args.command == "jobs":
        return api.jobs(limit=args.limit, cursor=args.cursor)
    if args.command == "status":
        job_id = resource_id(args.job_id)
        return (
            api.poll(job_id, interval=args.interval, budget=args.budget)
            if args.wait
            else api.status(job_id)
        )
    if args.command == "report":
        return api.report(resource_id(args.job_id), args.view)
    raise SkillError("INVALID_COMMAND", "Unknown command.", 2)


def main(argv: Sequence[str] | None = None, *, release_path: Path | None = None) -> int:
    ascii_output = (sys.stdout.encoding or "").lower() not in {"utf-8", "utf8"}
    try:
        if sys.version_info[:2] != (3, 12):
            raise SkillError(
                "UNSUPPORTED_PYTHON", "Use Python 3.12; run bootstrap with that interpreter.", 2
            )
        result = run(parser().parse_args(argv), release_path=release_path)
        print(json.dumps(safe_json({"ok": True, "data": result}), ensure_ascii=ascii_output))
        return 0
    except SkillError as error:
        failure = {"code": error.code, "message": error.message}
        if error.action_url is not None:
            failure["actionUrl"] = error.action_url
        print(
            json.dumps(
                {"ok": False, "error": failure},
                ensure_ascii=ascii_output,
            )
        )
        return error.exit_code
    except KeyboardInterrupt:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "INTERRUPTED",
                        "message": "Interrupted; any pending submission retains its existing key.",
                    },
                }
            )
        )
        return 130
    except Exception:  # noqa: BLE001 - terminal JSON boundary must never print secrets/tracebacks
        # Never dump raw exceptions, HTTP bodies, callback URLs, credentials or stack traces.
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "CLIENT_FAILURE",
                        "message": "Client could not complete the operation. No raw exception was logged.",
                    },
                }
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
