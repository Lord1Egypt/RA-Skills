#!/usr/bin/env python3
"""
Plutio API CLI - Manage projects and tasks via command line

Credentials never go on the command line. They come from the PLUTIO_APP_KEY and PLUTIO_SECRET
environment variables, stdin (--credentials-stdin), or a hidden prompt in a terminal.
"""

import sys
import json
import argparse
import getpass
import os
import re
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request
import warnings
from datetime import datetime
import hashlib

# Config file location
CONFIG_DIR = Path.home() / ".config" / "plutio"
TOKEN_FILE = CONFIG_DIR / "token.json"
HTTP_TIMEOUT = 30
USER_AGENT = "plutio-cli (OpenClaw skill)"


class PlutioHTTPError(Exception):
    """Non-2xx response from the Plutio API."""

    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}")
        self.status = status
        self.body = body


class _RefuseRedirects(urllib.request.HTTPRedirectHandler):
    """urllib's default handler forwards Authorization even to another host or to plain HTTP.
    The Plutio endpoints used here never redirect, so every redirect is refused."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # urllib then raises HTTPError with the 3xx status


_OPENER = urllib.request.build_opener(_RefuseRedirects)
REDIRECT_REFUSED = json.dumps({"error": "The API answered with a redirect. Redirects are not followed, "
                                        "so credentials are only sent to the Plutio API."})


def http_request(method: str, url: str, headers: dict = None, params: dict = None,
                 json_body=None, form: dict = None):
    """Send one request with the standard library and return the decoded JSON body."""
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
    elif form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("User-Agent", USER_AGENT)
    req.add_header("Accept", "application/json")
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with _OPENER.open(req, timeout=HTTP_TIMEOUT) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            raise PlutioHTTPError(e.code, REDIRECT_REFUSED) from None
        raise PlutioHTTPError(e.code, e.read().decode("utf-8", "replace")) from None
    return json.loads(body) if body else None

class PlutioAPI:
    """Plutio REST API client"""
    
    BASE_URL = "https://api.plutio.com/v1.11"
    OAUTH_ENDPOINT = "https://api.plutio.com/v1.11/oauth/token"
    
    def __init__(self, subdomain: str, app_key: str, secret: str):
        self.subdomain = subdomain
        self.app_key = app_key
        self.secret = secret
        self.access_token = None
        self.token_from_cache = False
        self.token_expires_at = None
        
    @staticmethod
    def _cache_is_private() -> bool:
        """True when the token cache is missing or readable by the user only.

        An existing cache from an older version (or another tool) may be 0644; it is tightened to
        0600 before it is read or rewritten. If that fails, the cache is neither read nor written.
        """
        if os.name != "posix" or not TOKEN_FILE.exists():
            return True
        try:
            if TOKEN_FILE.stat().st_mode & 0o077:
                TOKEN_FILE.chmod(0o600)
            return not (TOKEN_FILE.stat().st_mode & 0o077)
        except OSError:
            return False

    def get_token(self, renew: bool = False) -> str:
        """Return the OAuth token: the cached one while it is valid, otherwise (or with renew=True) a new one."""
        cache_ok = self._cache_is_private()
        self.token_from_cache = False
        # Try loading from cache first
        if cache_ok and not renew and TOKEN_FILE.exists():
            try:
                with open(TOKEN_FILE) as f:
                    data = json.load(f)
                    # Check if token is still valid
                    if data.get("expires_at", 0) > datetime.now().timestamp():
                        if self._verify_token_match(data):
                            self.access_token = data["token"]
                            self.token_from_cache = True
                            return self.access_token
            except Exception:
                pass
        
        # Request new token using OAuth 2.0 client credentials flow
        payload = {
            "client_id": self.app_key,
            "client_secret": self.secret,
            "grant_type": "client_credentials"
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Business": self.subdomain
        }
        
        data = http_request("POST", self.OAUTH_ENDPOINT, headers=headers, form=payload)
        
        # Response has both accessToken and access_token
        self.access_token = data.get("access_token") or data.get("accessToken")
        expires_in = data.get("expires_in", 3600)
        expires_at = datetime.now().timestamp() + expires_in
        
        if not cache_ok:
            return self.access_token  # use the token for this run only; never write it to a shared file
        # Cache token
        CONFIG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Created with mode 0600, so a new file is never readable by others, not even briefly; an
        # existing file was tightened by _cache_is_private() before this write.
        fd = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({
                "token": self.access_token,
                "expires_at": expires_at,
                "credentials_hash": self._hash_credentials()
            }, f)
        TOKEN_FILE.chmod(0o600)  # Restrict file permissions
        
        return self.access_token
    
    def _hash_credentials(self) -> str:
        """Create hash of credentials for verification"""
        cred_str = f"{self.app_key}:{self.secret}"
        return hashlib.sha256(cred_str.encode()).hexdigest()
    
    def _verify_token_match(self, token_data: dict) -> bool:
        """Verify cached token matches current credentials"""
        return token_data.get("credentials_hash") == self._hash_credentials()
    
    def _headers(self, renew: bool = False) -> dict:
        """Get request headers"""
        return {
            "Authorization": f"Bearer {self.get_token(renew)}",
            "Business": self.subdomain,
            "Content-Type": "application/json"
        }

    def _api(self, method: str, url: str, **kwargs):
        """Call the API. If it rejects a token taken from the cache (401, e.g. revoked before its
        expiry), get a new token and retry once; a rejected new token is reported as an error."""
        try:
            return http_request(method, url, headers=self._headers(), **kwargs)
        except PlutioHTTPError as e:
            if e.status != 401 or not self.token_from_cache:
                raise
        return http_request(method, url, headers=self._headers(renew=True), **kwargs)
    
    def list_projects(self, skip: int = 0, limit: int = 50) -> list:
        """List all projects"""
        url = f"{self.BASE_URL}/projects"
        params = {"skip": skip, "limit": limit}
        data = self._api("GET", url, params=params)
        # API returns list directly, not wrapped in {data: [...]}
        return data if isinstance(data, list) else data.get("data", [])
    
    def get_project(self, project_id: str) -> dict:
        """Get single project"""
        url = f"{self.BASE_URL}/projects/{project_id}"
        return self._api("GET", url)
    
    def list_tasks(self, project_id: str, skip: int = 0, limit: int = 50, status: str = None) -> list:
        """List tasks in a project"""
        url = f"{self.BASE_URL}/tasks"
        params = {"projectId": project_id, "skip": skip, "limit": limit}
        if status:
            params["status"] = status
        
        data = self._api("GET", url, params=params)
        # API returns list directly
        return data if isinstance(data, list) else data.get("data", [])
    
    def get_task(self, task_id: str) -> dict:
        """Get single task"""
        url = f"{self.BASE_URL}/tasks/{task_id}"
        return self._api("GET", url)
    
    def create_task(self, title: str, task_board_id: str = None, task_group_id: str = None, **kwargs) -> dict:
        """Create a task
        
        Args:
            title: Task title (required)
            task_board_id: Task board ID (required for task to appear in UI)
            task_group_id: Task group/column ID (required for task to appear in UI)
            **kwargs: Optional fields (status, priority, assignee_id, due_date, label_ids, custom_fields)
        """
        url = f"{self.BASE_URL}/tasks"
        payload = self.create_payload(title, task_board_id, task_group_id, **kwargs)
        return self._api("POST", url, json_body=payload)
    
    @staticmethod
    def create_payload(title, task_board_id=None, task_group_id=None, **kwargs) -> dict:
        """The JSON body create_task() sends. Board and group are needed for the task to show in the UI;
        the other fields are those the v1.11 create endpoint accepts ('description' is not one)."""
        payload = {"title": title}
        if task_board_id:
            payload["taskBoardId"] = task_board_id
        if task_group_id:
            payload["taskGroupId"] = task_group_id
        for cli_key, api_key in (("status", "status"), ("priority", "priority"), ("assignee_id", "assigneeId"),
                                 ("due_date", "dueDate"), ("label_ids", "labelIds"), ("custom_fields", "customFields")):
            if cli_key in kwargs:
                payload[api_key] = kwargs[cli_key]
        return payload

    @staticmethod
    def update_payload(**kwargs) -> dict:
        """The JSON body update_task() sends."""
        payload = {}
        
        # Map CLI args to API fields
        field_map = {
            "title": "title",
            "description": "description",
            "status": "status",
            "priority": "priority",
            "assignee_id": "assigneeId",
            "due_date": "dueDate",
            "label_ids": "labelIds",
            "custom_fields": "customFields"
        }
        
        for cli_key, api_key in field_map.items():
            if cli_key in kwargs:
                payload[api_key] = kwargs[cli_key]
        return payload

    def update_task(self, task_id: str, **kwargs) -> dict:
        """Update a task"""
        url = f"{self.BASE_URL}/tasks/{task_id}"
        payload = self.update_payload(**kwargs)

        return self._api("PUT", url, json_body=payload)
    
    def list_people(self, skip: int = 0, limit: int = 50) -> list:
        """List all people/users in workspace"""
        url = f"{self.BASE_URL}/people"
        params = {"skip": skip, "limit": limit}
        data = self._api("GET", url, params=params)
        # API returns list directly
        return data if isinstance(data, list) else data.get("data", [])


def format_output(data, as_json=False):
    """Format output for display"""
    if as_json:
        print(json.dumps(data, indent=2, default=str))
    else:
        print(json.dumps(data, indent=2, default=str))


def cmd_list_projects(args):
    """Command: list projects"""
    api = args.api
    projects = api.list_projects(skip=args.skip, limit=args.limit)
    
    # Filter for active projects if requested
    if args.active_only:
        projects = [p for p in projects if p.get('status', {}).get('title') == 'In progress']
    
    if args.json:
        format_output(projects, as_json=True)
    else:
        if not projects:
            print("No projects found")
            return
        
        status_label = " (Active Only)" if args.active_only else ""
        print(f"\n📋 Projects{status_label}:")
        for p in projects:
            print(f"  • {p['name']} (ID: {p['_id']})")
            if p.get('description'):
                print(f"    {p['description']}")


def cmd_list_tasks(args):
    """Command: list tasks"""
    api = args.api
    tasks = api.list_tasks(
        project_id=args.project_id,
        skip=args.skip,
        limit=args.limit,
        status=args.status
    )
    
    if args.json:
        format_output(tasks, as_json=True)
    else:
        if not tasks:
            print("No tasks found")
            return
        
        print(f"\n✓ Tasks ({len(tasks)}):")
        for t in tasks:
            status_emoji = "🟢" if t['status'] == 'open' else "🟡" if t['status'] == 'in_progress' else "⚫"
            priority = f"[{t.get('priority', 'medium').upper()}]" if t.get('priority') else ""
            print(f"  {status_emoji} {t['title']} {priority} (ID: {t['_id']})")
            if t.get('dueDate'):
                print(f"     Due: {t['dueDate'][:10]}")
            if t.get('assignee'):
                print(f"     Assigned to: {t['assignee'].get('name', 'Unknown')}")


def create_kwargs(args):
    kwargs = {}
    if args.status:
        kwargs["status"] = args.status
    if args.priority:
        kwargs["priority"] = args.priority
    if args.assignee_id:
        kwargs["assignee_id"] = args.assignee_id
    if args.due_date:
        kwargs["due_date"] = args.due_date
    if args.label_ids:
        kwargs["label_ids"] = args.label_ids.split(",")
    if args.custom_fields:
        kwargs["custom_fields"] = json.loads(args.custom_fields)
    return kwargs


def update_kwargs(args):
    kwargs = {}
    for attr in ("title", "description", "status", "priority", "assignee_id", "due_date"):
        if getattr(args, attr):
            kwargs[attr] = getattr(args, attr)
    if args.custom_fields:
        kwargs["custom_fields"] = json.loads(args.custom_fields)
    return kwargs


def write_request(args):
    """(method, path, JSON body) that create-task or update-task will send. Used for the request
    itself, for --dry-run and for --confirm, so the preview is exactly what is sent."""
    if args.command == "create-task":
        return "POST", "/tasks", PlutioAPI.create_payload(args.title, args.board_id, args.group_id,
                                                          **create_kwargs(args))
    return "PUT", f"/tasks/{args.task_id}", PlutioAPI.update_payload(**update_kwargs(args))


def change_code(subdomain, request):
    """Short code that identifies one exact change (workspace, method, path, body)."""
    # ASCII-escaped, so any accepted value (non-Latin text, a lone surrogate in custom-field JSON) hashes.
    blob = json.dumps([subdomain, *request], sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]


def cmd_create_task(args):
    """Command: create task"""
    task = args.api.create_task(args.title, task_board_id=args.board_id, task_group_id=args.group_id,
                                **create_kwargs(args))
    
    if args.json:
        format_output(task, as_json=True)
    else:
        print(f"\n✅ Task created!")
        print(f"   Title: {task['title']}")
        print(f"   ID: {task['_id']}")
        if task.get('dueDate'):
            print(f"   Due: {task['dueDate'][:10]}")
        if not args.board_id or not args.group_id:
            print(f"\n   ⚠️  Note: Task won't appear in Plutio UI without --board-id and --group-id")


def cmd_update_task(args):
    """Command: update task"""
    task = args.api.update_task(args.task_id, **update_kwargs(args))
    
    if args.json:
        format_output(task, as_json=True)
    else:
        print(f"\n✅ Task updated!")
        print(f"   Title: {task['title']}")
        print(f"   Status: {task['status']}")


def cmd_list_people(args):
    """Command: list people"""
    api = args.api
    people = api.list_people(skip=args.skip, limit=args.limit)
    
    if args.json:
        format_output(people, as_json=True)
    else:
        if not people:
            print("No people found")
            return
        
        print("\n👥 People:")
        for p in people:
            name = f"{p['name'].get('first', '')} {p['name'].get('last', '')}".strip()
            email = p.get('email', 'N/A')
            print(f"  • {name} (ID: {p['_id']}) - {email}")


ENV_SUBDOMAIN = "PLUTIO_SUBDOMAIN"
ENV_APP_KEY = "PLUTIO_APP_KEY"
ENV_SECRET = "PLUTIO_SECRET"
CREDENTIALS_HELP = (
    f"No Plutio credentials available. Set {ENV_APP_KEY} and {ENV_SECRET}, run the command yourself "
    "in a terminal to get a hidden prompt, or pipe them in with --credentials-stdin (two lines: app key, "
    "then secret). Never put them on the command line or in chat."
)
# Flags that would carry a credential. Refused before argparse sees them, so neither argparse's
# prefix matching nor its error messages can ever pick up or echo the value.
SECRET_FLAG = re.compile(r"^--(app[-_]?key|secret|client[-_]?(id|secret)|key|token|password)", re.IGNORECASE)


class CredentialError(Exception):
    """Credentials missing or passed in a way that is not allowed. Message never contains a secret."""


class SafeArgumentParser(argparse.ArgumentParser):
    """argparse quotes user input in its errors (values, unknown flags, prefixes). Replace every
    parser error with fixed text that names only options this parser itself defines."""

    def error(self, message):
        defined = set(self._option_string_actions)
        named = []
        for token in re.findall(r"--?[A-Za-z][A-Za-z0-9-]*", message):
            if token in defined and token not in named:
                named.append(token)
        detail = f" ({', '.join(named)})" if named else ""
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: Invalid arguments{detail}. Run with --help.\n")


def reject_secret_flags(argv):
    for arg in argv:
        name = arg.split("=", 1)[0]
        if name == "--credentials-stdin" and arg != name:  # exact flag only, it takes no value
            raise CredentialError(
                "--credentials-stdin takes no value: credentials are never passed as arguments. "
                f"Pipe them in on stdin (two lines), or set {ENV_APP_KEY} and {ENV_SECRET}."
            )
        if SECRET_FLAG.match(name):
            # Fixed text: the matched argument may have a credential glued to it (--secretXYZ).
            raise CredentialError(
                "Credential options are not supported: credentials are never passed as arguments. "
                f"Set {ENV_APP_KEY} and {ENV_SECRET}, or use --credentials-stdin."
            )


class ArgumentValueError(Exception):
    """A value failed its shape check. The message names only the option, never the value."""


ID_SHAPE = re.compile(r"[A-Za-z0-9_-]{1,64}")
SUBDOMAIN_SHAPE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
WORD_SHAPE = re.compile(r"[A-Za-z0-9 _-]{1,50}")  # status, priority
DATE_SHAPE = re.compile(r"\d{4}-\d{2}-\d{2}")
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def validate_args(args, subdomain):
    """Check every value that goes into a request against a strict shape (exit 2 on failure)."""
    def bad(option):
        raise ArgumentValueError(f"Invalid value for {option}. Run with --help.")

    if subdomain is not None and not SUBDOMAIN_SHAPE.fullmatch(subdomain):
        bad(f"--subdomain / {ENV_SUBDOMAIN}")
    confirm = getattr(args, "confirm", None)
    if confirm is not None and not re.fullmatch(r"[0-9a-f]{12}", confirm):
        bad("--confirm")
    for attr, option in (("project_id", "--project-id"), ("task_id", "--task-id"), ("board_id", "--board-id"),
                         ("group_id", "--group-id"), ("assignee_id", "--assignee-id")):
        value = getattr(args, attr, None)
        if value is not None and not ID_SHAPE.fullmatch(value):
            bad(option)
    label_ids = getattr(args, "label_ids", None)
    if label_ids is not None and not all(ID_SHAPE.fullmatch(x) for x in label_ids.split(",")):
        bad("--label-ids")
    for attr, option, high in (("skip", "--skip", 1_000_000), ("limit", "--limit", 1000)):
        value = getattr(args, attr, None)
        if value is not None and not 0 <= value <= high:
            bad(option)
    for attr, option in (("status", "--status"), ("priority", "--priority")):
        value = getattr(args, attr, None)
        if value is not None and not WORD_SHAPE.fullmatch(value):
            bad(option)
    due = getattr(args, "due_date", None)
    if due is not None:
        try:
            if not DATE_SHAPE.fullmatch(due):
                raise ValueError
            datetime.strptime(due, "%Y-%m-%d")
        except ValueError:
            bad("--due-date")
    title = getattr(args, "title", None)
    if title is not None and (not title.strip() or len(title) > 500 or CONTROL_CHARS.search(title) or "\n" in title):
        bad("--title")
    description = getattr(args, "description", None)
    if description is not None and (len(description) > 10000 or CONTROL_CHARS.search(description)):
        bad("--description")
    custom = getattr(args, "custom_fields", None)
    if custom is not None:
        try:
            if len(custom) > 10000 or not isinstance(json.loads(custom), dict):
                raise ValueError
        except ValueError:
            bad("--custom-fields")


def stdin_is_interactive(stream):
    """True only for a real terminal. On Windows the NUL device also reports isatty(), and getpass
    would then wait on the console forever, so check for an actual console there."""
    try:
        if not stream.isatty():
            return False
    except (AttributeError, ValueError):
        return False
    if os.name != "nt":
        return True
    try:
        import ctypes
        import msvcrt
        handle = msvcrt.get_osfhandle(stream.fileno())
        mode = ctypes.c_uint32()
        return bool(ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)))
    except (OSError, ValueError, AttributeError):
        return False


def resolve_credentials(use_stdin, env=None, stdin=None):
    """Return (app_key, secret): environment > --credentials-stdin > hidden prompt (terminal only)."""
    env = os.environ if env is None else env
    stdin = sys.stdin if stdin is None else stdin
    app_key, secret = env.get(ENV_APP_KEY) or "", env.get(ENV_SECRET) or ""
    if app_key and secret:
        return app_key, secret
    if use_stdin:
        # A terminal would echo what is typed; the hidden prompt is the way to type secrets.
        if stdin_is_interactive(stdin):
            raise CredentialError(
                "--credentials-stdin expects piped input, not a terminal. "
                "Run the command without it to get a hidden prompt."
            )
        # Exactly two lines, read one at a time, so a writer that keeps its pipe open does not
        # deadlock waiting for EOF. Raw bytes: text mode would turn a stray "\r" into an extra
        # line. Then strip only the line ending (Windows pipes can add more than one "\r").
        source = stdin.buffer if hasattr(stdin, "buffer") else stdin

        def read_line():
            raw = source.readline()
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            return raw.rstrip("\n").rstrip("\r")

        app_key, secret = read_line(), read_line()
        if not app_key.strip() or not secret.strip():
            raise CredentialError("--credentials-stdin expects two lines on stdin: the app key, then the secret.")
        return app_key, secret
    if stdin_is_interactive(stdin):
        # getpass falls back to an echoing read when there is no terminal; this check rules that out.
        app_key = app_key or hidden_prompt("Plutio app key / client ID (input hidden): ")
        secret = secret or hidden_prompt("Plutio secret (input hidden): ")
        if app_key and secret:
            return app_key, secret
    raise CredentialError(CREDENTIALS_HELP)


def hidden_prompt(prompt):
    """getpass.getpass, but never its echoing fallback. When echo cannot be turned off, getpass
    issues GetPassWarning and then reads with echo; the warning is turned into an error, so the
    fallback read never happens."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass(prompt)
        except getpass.GetPassWarning:
            raise CredentialError(
                "Could not hide the input in this terminal, so nothing was read. "
                f"Set {ENV_APP_KEY} and {ENV_SECRET}, or use --credentials-stdin."
            ) from None


def build_parser():
    parser = SafeArgumentParser(
        description="Plutio API CLI - Manage projects and tasks",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Credentials come from {ENV_APP_KEY} and {ENV_SECRET}, from stdin with --credentials-stdin,
or from a hidden prompt in a terminal. They are never passed as arguments.

Examples:
  plutio-cli.py list-projects
  plutio-cli.py list-tasks --project-id ID
  plutio-cli.py create-task --title "Task" --board-id BOARD --group-id GROUP
  plutio-cli.py update-task --task-id ID --status closed
        """
    )

    # Global arguments
    parser.add_argument("--subdomain", help=f"Plutio subdomain (default: ${ENV_SUBDOMAIN})")
    parser.add_argument("--credentials-stdin", action="store_true",
                        help="Read the app key and the secret from stdin, one per line")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    
    # The same three options are also accepted after the command (`list-tasks ... --json`), as the
    # docs show them. SUPPRESS keeps a value given before the command when it is not repeated after.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--subdomain", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    common.add_argument("--credentials-stdin", action="store_true", default=argparse.SUPPRESS,
                        help=argparse.SUPPRESS)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)

    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # list-projects
    sp = subparsers.add_parser("list-projects", parents=[common], help="List all projects")
    sp.add_argument("--skip", type=int, default=0, help="Skip N items")
    sp.add_argument("--limit", type=int, default=50, help="Limit to N items")
    sp.add_argument("--active-only", action="store_true", help="Show only 'In progress' projects")
    sp.set_defaults(func=cmd_list_projects)
    
    # list-tasks
    sp = subparsers.add_parser("list-tasks", parents=[common], help="List tasks in a project")
    sp.add_argument("--project-id", required=True, help="Project ID")
    sp.add_argument("--skip", type=int, default=0, help="Skip N items")
    sp.add_argument("--limit", type=int, default=50, help="Limit to N items")
    sp.add_argument("--status", help="Filter by status (e.g., 'open')")
    sp.set_defaults(func=cmd_list_tasks)
    
    # create-task
    sp = subparsers.add_parser("create-task", parents=[common], help="Create a new task")
    sp.add_argument("--title", required=True, help="Task title")
    sp.add_argument("--board-id", help="Task board ID (required to appear in UI)")
    sp.add_argument("--group-id", help="Task group/column ID (required to appear in UI)")
    sp.add_argument("--status", help="Task status")
    sp.add_argument("--priority", help="Priority")
    sp.add_argument("--assignee-id", help="Person ID to assign to")
    sp.add_argument("--due-date", help="Due date (YYYY-MM-DD)")
    sp.add_argument("--label-ids", help="Label IDs (comma-separated)")
    sp.add_argument("--custom-fields", help="Custom fields as JSON")
    sp.add_argument("--dry-run", action="store_true",
                    help="Print the exact change and its confirmation code; send nothing")
    sp.add_argument("--confirm", metavar="CODE",
                    help="Send only if the change matches the one a --dry-run showed with this code")
    sp.set_defaults(func=cmd_create_task)
    
    # update-task
    sp = subparsers.add_parser("update-task", parents=[common], help="Update an existing task")
    sp.add_argument("--task-id", required=True, help="Task ID")
    sp.add_argument("--title", help="Task title")
    sp.add_argument("--description", help="Task description")
    sp.add_argument("--status", help="Task status (open, in_progress, closed)")
    sp.add_argument("--priority", help="Priority (low, medium, high, urgent)")
    sp.add_argument("--assignee-id", help="Person ID to assign to")
    sp.add_argument("--due-date", help="Due date (YYYY-MM-DD)")
    sp.add_argument("--custom-fields", help="Custom fields as JSON")
    sp.add_argument("--dry-run", action="store_true",
                    help="Print the exact change and its confirmation code; send nothing")
    sp.add_argument("--confirm", metavar="CODE",
                    help="Send only if the change matches the one a --dry-run showed with this code")
    sp.set_defaults(func=cmd_update_task)
    
    # list-people
    sp = subparsers.add_parser("list-people", parents=[common], help="List all people in workspace")
    sp.add_argument("--skip", type=int, default=0, help="Skip N items")
    sp.add_argument("--limit", type=int, default=50, help="Limit to N items")
    sp.set_defaults(func=cmd_list_people)
    return parser


def main():
    parser = build_parser()
    try:
        reject_secret_flags(sys.argv[1:])
    except CredentialError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(2)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    subdomain = args.subdomain or os.environ.get(ENV_SUBDOMAIN)
    try:
        if not subdomain:
            raise CredentialError(f"No Plutio subdomain. Pass --subdomain or set {ENV_SUBDOMAIN}.")
        validate_args(args, subdomain)  # before any credential is read or request is built
        if args.command in ("create-task", "update-task"):
            # Since 3.0.0 every change needs the approval step: a dry run to show it, then --confirm
            # with that dry run's code. A change without either is refused before anything is read.
            if not args.dry_run and args.confirm is None:
                raise ArgumentValueError("Changes need confirmation: run this command with --dry-run, show the "
                                         "change to the user, and after their OK run it again with --confirm CODE. "
                                         "Nothing was sent.")
            request = write_request(args)
            code = change_code(subdomain, request)
            if args.dry_run:
                # The change the user is asked to approve. No credentials are read, nothing is sent.
                method, path, body = request
                print(json.dumps({"dry_run": True, "workspace": subdomain, "method": method, "path": path,
                                  "change": body, "confirm": code}, indent=2, ensure_ascii=True))
                sys.exit(0)
            if args.confirm is not None and args.confirm != code:
                raise ArgumentValueError("This change differs from the one confirmed with --confirm "
                                         "(run --dry-run again and get the new change approved). Nothing was sent.")

        app_key, secret = resolve_credentials(args.credentials_stdin)
    except (CredentialError, ArgumentValueError) as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(2)
    except (KeyboardInterrupt, EOFError):
        print("\n❌ Cancelled.", file=sys.stderr)
        sys.exit(2)
    args.api = PlutioAPI(subdomain, app_key, secret)

    try:
        args.func(args)
    except PlutioHTTPError as e:
        print(f"❌ API Error: {e.status}", file=sys.stderr)
        try:
            error_data = json.loads(e.body)
            print(f"   {error_data.get('error', 'Unknown error')}", file=sys.stderr)
        except (ValueError, AttributeError):
            print(f"   {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
