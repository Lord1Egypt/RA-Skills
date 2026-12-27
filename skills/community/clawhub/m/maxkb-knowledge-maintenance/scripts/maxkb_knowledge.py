#!/usr/bin/env python3
"""Maintain a MaxKB v2 or v3 knowledge base with Python 3.10+."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
import uuid

from adapters import LocalDocuments, batch_plan, v2, v3
from client import FILE_ROUTES, IMAGE_EXTENSIONS, IMAGE_HELP, Client, Config, Plan, SkillError


SKILL_DIR = Path(__file__).resolve().parents[1]
ENV_KEYS = {"MAXKB_API_BASE", "MAXKB_USER_API_KEY", "MAXKB_WORKSPACE_ID", "MAXKB_KNOWLEDGE_ID", "MAXKB_VERSION"}
ADAPTERS = {"v2": v2, "v3": v3}
FIELDS = {
    ("knowledge", "create"): (
        {"name", "folder_id", "embedding_model_id", "desc"},
        {"name", "folder_id", "embedding_model_id"},
    ),
    ("knowledge", "update"): ({"name", "desc"}, set()),
    ("document", "create"): ({"name", "paragraphs", "doc_strategy"}, {"name"}),
    ("document", "update"): ({"name", "is_active", "hit_handling_method", "directly_return_similarity"}, set()),
    ("document", "import"): ({"file_id_list", "doc_strategy"}, {"file_id_list"}),
    ("document", "split"): ({"file_id_list", "doc_strategy", "limit", "patterns", "with_filter"}, {"file_id_list"}),
    ("image", "preview"): ({"file_id_list", "doc_strategy"}, {"file_id_list"}),
    ("image", "import"): ({"file_id_list", "doc_strategy", "preview_list"}, {"file_id_list"}),
    ("paragraph", "create"): ({"title", "content", "problem_list", "is_active"}, {"content"}),
    ("paragraph", "update"): ({"title", "content", "problem_list", "is_active"}, set()),
}


def load_config(args, env_path=None):
    values = {}
    path = env_path if env_path is not None else SKILL_DIR / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, separator, value = line.partition("=")
            key, value = key.strip(), value.strip()
            if separator and key in ENV_KEYS:
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    value = value[1:-1]
                values[key] = value
    values.update({key: os.environ[key] for key in ENV_KEYS if key in os.environ})
    base = values.get("MAXKB_API_BASE", "").rstrip("/")
    try:
        parts = urlsplit(base)
        parts.port
        valid_url = (
            parts.scheme in {"https", "http"}
            and parts.hostname
            and not parts.username
            and not parts.password
            and not parts.query
            and not parts.fragment
            and not re.search(r"[\s\\\x00-\x1f\x7f]", base)
        )
    except ValueError:
        valid_url = False
    if not valid_url:
        raise SkillError("Set MAXKB_API_BASE to the admin API URL, e.g. https://maxkb.example/admin/api")
    version = args.maxkb_version or values.get("MAXKB_VERSION", "auto").lower()
    if version not in ("auto", *ADAPTERS):
        raise SkillError("Set MAXKB_VERSION to auto, v2 or v3")
    key = values.get("MAXKB_USER_API_KEY", "")
    if not args.dry_run and args.resource != "version" and not re.fullmatch(r"user-[A-Za-z0-9._-]+", key):
        raise SkillError("Set MAXKB_USER_API_KEY to a user- key; chat/application keys cannot maintain knowledge")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise SkillError("--timeout must be a finite positive number of seconds")
    return Config(
        base,
        key,
        args.workspace_id or values.get("MAXKB_WORKSPACE_ID", ""),
        args.knowledge_id or values.get("MAXKB_KNOWLEDGE_ID", ""),
        args.timeout,
        version,
    )


def resource_id(value, label):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value or ""):
        raise SkillError(f"Provide {label} as an ID, not a name or URL")
    return value


def uploaded_file_ids(ids):
    if not isinstance(ids, list) or not ids:
        raise SkillError("file_id_list must be a nonempty list of uploaded file UUIDs")
    try:
        normalized = [str(uuid.UUID(value)) for value in ids]
    except (ValueError, TypeError, AttributeError) as exc:
        raise SkillError("file_id_list must contain uploaded file UUIDs") from exc
    if len(set(normalized)) != len(normalized):
        raise SkillError("file_id_list must not contain duplicates")
    return normalized


def read_json(source):
    try:
        raw = sys.stdin.read() if source == "-" else Path(source).expanduser().read_text(encoding="utf-8-sig")
        data = json.loads(raw)
        json.dumps(data, allow_nan=False)
        return data
    except (ValueError, OSError) as exc:
        raise SkillError("Expected a readable UTF-8 JSON file, or - for stdin, with finite JSON numbers") from exc


def read_payload(args):
    if (args.resource, args.action) not in FIELDS:
        return None
    data = {"file_id_list": args.file_id} if getattr(args, "file_id", None) else read_json(args.input)
    if not isinstance(data, dict) or not data:
        raise SkillError("--input must contain a nonempty JSON object")
    allowed, required = FIELDS[(args.resource, args.action)]
    if data.keys() - allowed:
        raise SkillError(f"Unsupported fields: {', '.join(sorted(data.keys() - allowed))}")
    if any(name not in data or data[name] is None for name in required):
        raise SkillError(f"Required fields: {', '.join(sorted(required))}")
    if "file_id_list" in data:
        data["file_id_list"] = uploaded_file_ids(data["file_id_list"])
    return data


def local_file(value):
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        raise SkillError("Upload path must be a readable file")
    return path


def document_input(args, config, root):
    if getattr(args, "from_preview", None):
        preview = read_json(args.from_preview)
        if not isinstance(preview, dict) or preview.get("ok") is not True:
            raise SkillError("Use the JSON output of document split with --from-preview")
        if preview.get("workspace_id") != config.workspace_id or preview.get("knowledge_id") != config.knowledge_id:
            raise SkillError("Preview workspace or knowledge ID does not match the target")
        if preview.get("api_base") != config.api_base or preview.get("version") not in tuple(ADAPTERS):
            raise SkillError("Expected a split preview from this MaxKB instance with a known version")
        return batch_plan(root, preview.get("data"), preview["version"])

    options = {}
    if args.action == "split":
        options = {k: v for k, v in vars(args).items() if k in ("limit", "patterns", "with_filter") and v is not None}
        if options and not args.file:
            raise SkillError("Split options require --file. For --input include these fields in the JSON.")
        if args.limit is not None and args.limit <= 0:
            raise SkillError("--limit must be positive")
    if args.file:
        paths = tuple(local_file(value) for value in args.file)
        if len(set(paths)) != len(paths):
            raise SkillError("Duplicate source files")
        if any(p.suffix.lower() in IMAGE_EXTENSIONS for p in paths):
            raise SkillError("Standalone images require MaxKB v3. Use file upload and image import --file-id.")
        return LocalDocuments(root, args.action, paths, options)
    method, suffix = FILE_ROUTES[("document", args.action)]
    return Plan(method, root + suffix, read_payload(args))


def make_plan(args, config):
    if args.resource == "file":
        return Plan("POST", "/oss/file", files=(local_file(args.path),))
    workspace = f"/workspace/{resource_id(config.workspace_id, '--workspace-id or MAXKB_WORKSPACE_ID')}"
    root = workspace + "/knowledge"
    if args.resource == "document" and args.action in ("split", "import"):
        root += "/" + resource_id(config.knowledge_id, "--knowledge-id or MAXKB_KNOWLEDGE_ID")
        return document_input(args, config, root)
    payload = read_payload(args)
    if args.resource == "knowledge":
        if args.action == "list":
            query = {"name": args.name} if args.name is not None else {}
            if args.folder_id:
                query["folder_id"] = resource_id(args.folder_id, "--folder-id")
            return Plan("GET", root, query=query)
        if args.action == "models":
            return Plan("GET", workspace + "/model_list", query={"model_type": "EMBEDDING"})
        if args.action == "create":
            return Plan("POST", root + "/base", payload)
    root += "/" + resource_id(config.knowledge_id, "--knowledge-id or MAXKB_KNOWLEDGE_ID")
    if (args.resource, args.action) in FILE_ROUTES:
        method, suffix = FILE_ROUTES[args.resource, args.action]
        return Plan(method, root + suffix, payload)
    if args.resource == "knowledge" and args.action == "hit-test":
        if not args.query.strip() and not args.image_file_id:
            raise SkillError("Provide --query or --image-file-id")
        if not 1 <= args.top_number <= 10000 or not 0 <= args.similarity <= 2:
            raise SkillError("Provide top-number in 1..10000 and similarity in 0..2")
        body = {
            "query_text": args.query,
            "top_number": args.top_number,
            "similarity": args.similarity,
            "search_mode": args.mode,
        }
        if args.image_file_id:
            if args.mode == "keywords" or len(args.image_file_id) > 10:
                raise SkillError("Image queries support up to 10 images with embedding or blend mode")
            body["image_list"] = [{"file_id": item} for item in uploaded_file_ids(args.image_file_id)]
        return Plan("POST", root + "/hit_test", body)
    if args.resource in {"document", "image", "paragraph"}:
        root += "/document"
        if args.resource == "paragraph":
            root += f"/{resource_id(args.document_id, '--document-id')}/paragraph"
        if args.action == "list":
            if args.page < 1 or args.page_size < 1:
                raise SkillError("--page and --page-size must be positive")
            query = {"resource_type": "image"} if args.resource == "image" else {}
            if args.resource in {"document", "image"} and args.name is not None:
                query["name"] = args.name
            return Plan("GET", f"{root}/{args.page}/{args.page_size}", query=query)
        if args.action in {"get", "update", "delete", "refresh"}:
            root += "/" + resource_id(args.id, "--id")
        if args.action == "refresh":
            return Plan("PUT", root + "/refresh", {"state_list": args.state or list("012345n")})
    method = {"get": "GET", "create": "POST", "update": "PUT", "delete": "DELETE"}[args.action]
    return Plan(method, root, payload)


def model_summaries(data):
    # Keep the CLI's flat list and never expose credentials or provider settings.
    fields = ("id", "name", "model_name", "model_type", "provider", "status")
    result = []
    for group, source in (("shared_model", "shared"), ("model", "workspace")):
        models = data.get(group) if isinstance(data, dict) else None
        if not isinstance(models, list) or not all(isinstance(model, dict) for model in models):
            raise SkillError("Expected model and shared_model lists from the workspace model API")
        for model in models:
            summary = {key: model[key] for key in fields if key in model}
            result.append({**summary, "source": source})
    return result


def parser():
    root = argparse.ArgumentParser(description=__doc__, epilog=IMAGE_HELP)
    root.add_argument(
        "--maxkb-version", "--version", choices=["auto", *ADAPTERS], help="Override MAXKB_VERSION (default auto)"
    )
    root.add_argument("--workspace-id", help="Overrides MAXKB_WORKSPACE_ID")
    root.add_argument("--knowledge-id", help="Overrides MAXKB_KNOWLEDGE_ID")
    root.add_argument("--timeout", type=float, default=60, help="Request timeout in seconds (default: 60)")
    root.add_argument("--dry-run", action="store_true", help="Print request plan without making network calls")
    groups = root.add_subparsers(dest="resource", required=True)
    groups.add_parser("version", help="Show the selected API version. Auto reads GET /profile without sending a key.")
    actions = {
        "knowledge": ["list", "get", "create", "update", "delete", "models", "hit-test"],
        "document": ["list", "get", "create", "update", "delete", "split", "import", "refresh"],
        "image": ["list", "preview", "import"],
        "paragraph": ["list", "get", "create", "update", "delete"],
        "file": ["upload"],
    }
    for resource, names in actions.items():
        group = groups.add_parser(resource, description=IMAGE_HELP if resource == "image" else None)
        verbs = group.add_subparsers(dest="action", required=True)
        for name in names:
            command = verbs.add_parser(name)
            if (resource, name) in FILE_ROUTES:
                source = command.add_mutually_exclusive_group(required=True)
                source.add_argument("--file-id", action="append", help="Uploaded file UUID on v3 (repeat for a batch)")
                source.add_argument("--input", help="JSON object file, or - for stdin")
                if resource == "document":
                    source.add_argument("--file", action="append", help="Local document path on v2 or v3 (repeatable)")
                    if name == "import":
                        source.add_argument(
                            "--from-preview", help="Use the saved JSON output of document split, or - for stdin"
                        )
                    else:
                        command.add_argument("--limit", type=int, help="Split length for --file")
                        command.add_argument(
                            "--pattern", dest="patterns", action="append", help="Split pattern (repeatable)"
                        )
                        command.add_argument("--with-filter", action=argparse.BooleanOptionalAction, default=None)
            elif (resource, name) in FIELDS:
                command.add_argument("--input", required=True, help="JSON object file, or - for stdin")
            if resource == "paragraph":
                command.add_argument("--document-id", required=True)
            if resource in {"document", "paragraph"} and name in {"get", "update", "delete", "refresh"}:
                command.add_argument("--id", required=True)
            if name == "list":
                if resource in {"knowledge", "document", "image"}:
                    command.add_argument("--name")
                if resource == "knowledge":
                    command.add_argument("--folder-id")
                else:
                    command.add_argument("--page", type=int, default=1)
                    command.add_argument("--page-size", type=int, default=50)
            if name == "hit-test":
                command.add_argument("--query", default="")
                command.add_argument("--image-file-id", action="append", help="Query image UUID (repeat up to 10)")
                command.add_argument("--top-number", type=int, default=5)
                command.add_argument("--similarity", type=float, default=0)
                command.add_argument("--mode", choices=["embedding", "keywords", "blend"], default="embedding")
            if name == "refresh":
                command.add_argument(
                    "--state", action="append", choices=list("012345n"), help="Repeat to filter task states"
                )
            if name == "upload":
                command.add_argument("path")
    return root


def emit(value, key="", stream=None):
    output = json.dumps(value, ensure_ascii=False, indent=2)
    if key:
        output = output.replace(key, "[REDACTED]")
    print(output, file=stream or sys.stdout)


def dry_run(client, plan, version):
    # Never probe a server during a dry run, even when the default is auto.
    result = {"dry_run": True, "version": version}
    if isinstance(plan, LocalDocuments):
        if version == "auto":
            result["variants"] = {name: adapter.documents(client, plan, True) for name, adapter in ADAPTERS.items()}
        else:
            result["steps"] = ADAPTERS[version].documents(client, plan, True)
    else:
        if plan.requires_version:
            result["requires_version"] = plan.requires_version
        elif version == "auto" and v2.unsupported_reason(plan):
            result["requires_version"] = "v3"
        result.update(client.describe(plan))
    return result


def run(args, config, client):
    if args.resource == "version":
        if args.dry_run:
            result = {"dry_run": True, "version": config.version}
            if config.version == "auto":
                result.update(client.describe(Plan("GET", "/profile")))
            return result
        version = client.resolve_version()
        return {
            "ok": True,
            "data": {"version": version, "source": "profile" if config.version == "auto" else "override"},
        }

    plan = make_plan(args, config)
    version = config.version if args.dry_run else client.resolve_version()
    if isinstance(plan, Plan):
        if plan.requires_version and version not in ("auto", plan.requires_version):
            raise SkillError(
                f"Preview requires MaxKB {plan.requires_version}, selected {version}. Nothing was imported."
            )
        if version == "v2":
            v2.validate(plan)
    if args.dry_run:
        return dry_run(client, plan, version)
    if isinstance(plan, LocalDocuments):
        data = ADAPTERS[version].documents(client, plan, False)
    else:
        data = client.execute(plan)
    if args.resource == "knowledge" and args.action == "models":
        data = model_summaries(data)
    result = {"ok": True, "version": version, "data": data}
    if args.resource == "document" and args.action == "split":
        result.update(api_base=config.api_base, workspace_id=config.workspace_id, knowledge_id=config.knowledge_id)
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    config = None
    try:
        config = load_config(args)
        result = run(args, config, Client(config))
        emit(result, config.api_key)
        return 0
    except (SkillError, OSError, UnicodeError) as exc:
        key = config.api_key if config else os.environ.get("MAXKB_USER_API_KEY", "")
        emit({"ok": False, "error": str(exc)}, key, sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
