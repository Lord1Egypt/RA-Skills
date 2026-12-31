"""部署入口的凭据来源。只接受变量名或凭据库条目名，不在命令行传值。"""
import json
import os
import re
import stat
import sys


class CredentialError(ValueError):
    pass


def add_options(parser, browser=False):
    parser.add_argument("--cookie-env", help="从指定的环境变量读取 Cookie")
    parser.add_argument("--cookie-keyring", help="系统凭据库中的 Cookie 条目名")
    if browser:
        parser.add_argument("--state-env", help="含 Playwright storage state JSON 的环境变量名")
        parser.add_argument("--state-keyring", help="系统凭据库中的 storage state 条目名")
        parser.add_argument("--save-state-keyring", help="将本次隔离浏览器登录态保存至系统凭据库")
    parser.add_argument("--allow-credential-files", action="store_true",
                        help="仅兼容旧项目，允许本次使用明文凭据文件")


def _vault():
    try:
        import keyring
        backend = keyring.get_keyring()
    except Exception:
        raise CredentialError("系统凭据库不可用，请配置 Python keyring 或改用环境变量") from None
    # 拒绝明文文件、空后端或不明确的后备链。
    if not type(backend).__module__.startswith(("keyring.backends.SecretService",
                                                "keyring.backends.macOS",
                                                "keyring.backends.Windows",
                                                "keyring.backends.kwallet")):
        raise CredentialError("请为 keyring 显式选择系统凭据库后端，或改用环境变量")
    return backend


def _lookup(kind, name):
    backend = _vault()
    try:
        return backend.get_password("web-use/" + kind, name)
    except Exception:
        raise CredentialError("系统凭据库读取失败，请检查条目与解锁状态") from None


def save_state(name, data):
    backend = _vault()
    try:
        backend.set_password("web-use/state", name, json.dumps(data))
    except Exception:
        raise CredentialError("登录态写入凭据库失败，请检查后端和大小限制") from None


def _read_file(path):
    try:
        info = os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077
                or (hasattr(os, "getuid") and info.st_uid != os.getuid())):
            raise CredentialError("旧凭据必须是仅属主可读的普通文件，请检查权限（0600）")
        with open(path, encoding="utf-8") as stream:
            return stream.read()
    except (OSError, UnicodeError):
        raise CredentialError("无法读取旧凭据文件，请核对路径和编码") from None


def _load(kind, args, config, path):
    env = kind + "_env"
    vault = kind + "_keyring"
    var, name = getattr(args, env, None), getattr(args, vault, None)
    if var is None and name is None:
        var, name = config.get(env), config.get(vault)
    if sum(bool(x) for x in (var, name, path)) > 1:
        raise CredentialError("同一类凭据只能选择一个来源，请清除冲突配置")
    if var:
        if not isinstance(var, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", var):
            raise CredentialError("请提供有效的环境变量名")
        # 在启动浏览器、驱动或脚手架子进程前移除本进程中的凭据变量。
        value = os.environ.pop(var, None)
    elif name:
        value = _lookup(kind, name)
    elif path:
        if not args.allow_credential_files:
            raise CredentialError("默认禁用凭据文件。请改用环境变量、系统凭据库或显式加 --allow-credential-files")
        value = _read_file(os.path.expanduser(path))
    else:
        return None
    if not value or not value.strip():
        raise CredentialError("指定凭据为空或不存在，请检查凭据来源")
    return value.strip()


def resolve(args, system=None, directory="", browser=None):
    """返回 Cookie 与内存登录态。旧版明确配置的文件也必须由本次调用授权。"""
    system = system or {}
    browser = browser or {}
    cookie_file = getattr(args, "cookie_file", None)
    if not cookie_file and system.get("cookie_file") and not (
            getattr(args, "cookie_env", None) or getattr(args, "cookie_keyring", None)):
        cookie_file = os.path.join(directory, system["cookie_file"])
    state_file = getattr(args, "storage_state", None)
    if not state_file and browser.get("storage_state") and not (
            getattr(args, "state_env", None) or getattr(args, "state_keyring", None)):
        state_file = os.path.join(directory, browser["storage_state"])
    if getattr(args, "save_state", None):
        if not args.allow_credential_files or getattr(args, "save_state_keyring", None):
            raise CredentialError("保存明文登录态需要 --allow-credential-files，且不能同时指定凭据库输出")
    cookie = _load("cookie", args, system, cookie_file)
    raw = _load("state", args, browser, state_file)
    if cookie and ("=" not in cookie or "\n" in cookie or "\r" in cookie):
        raise CredentialError("Cookie 必须为单行键值对")
    if cookie and raw:
        raise CredentialError("Cookie 与 storage state 请选择一种")
    if not raw:
        return cookie, None
    try:
        state = json.loads(raw)
        if not isinstance(state, dict) or not all(isinstance(state.get(k), list)
                                                  for k in ("cookies", "origins")):
            raise ValueError
    except ValueError:
        raise CredentialError("登录态必须是包含 cookies、origins 数组的 JSON 对象") from None
    return None, state


def for_cli(*args, **kwargs):
    try:
        return resolve(*args, **kwargs)
    except CredentialError as exc:
        sys.exit(str(exc))
