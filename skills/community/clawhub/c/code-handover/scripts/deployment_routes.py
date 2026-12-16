"""Find route candidates in selected Compose and Nginx declarations."""

import posixpath
import re
from pathlib import Path
from urllib.parse import urlsplit

from nuxt_requests import simple_path


LOCAL = r'[\w./-]+'
VARIABLE_VALUE = re.compile(r'\$\{|\$[A-Za-z_]')
TOKEN = re.compile(r'''(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\#[^\n]*|[{};]|[^\s{};"'\#]+)''')
TARGET = re.compile(r'https?://([\w.-]+)(?::(\d+))?(/[\w./~-]*)?')
MOUNT = re.compile(r'\s*-\s+(' + LOCAL + r'):(/etc/nginx/(?:conf.d/[^:/]+\.conf|nginx\.conf))(?::(?:ro|rw))?$')


def local_ref(path, value):
    if not re.fullmatch(LOCAL, value) or value.startswith("/"):
        return None
    resolved = posixpath.normpath(posixpath.join(path.parent.as_posix(), value))
    if resolved != ".." and not resolved.startswith("../"):
        return resolved
    return None


def compose_services(path, lines, wanted):
    """Read literal service blocks, selected environment keys, build paths and mounts."""
    services = {}
    declarations = {}
    service_indent = property_indent = nested_indent = None
    section = None
    in_services = False
    service = None
    for line, raw in enumerate(lines, 1):
        value = raw.split("#", 1)[0].rstrip()
        if not value:
            continue

        depth = len(value) - len(value.lstrip(" "))
        location = {"path": path.as_posix(), "line": line}
        if depth == 0:
            in_services = value == "services:"
            service_indent = None
            continue
        if not in_services:
            continue
        if service_indent is None:
            service_indent = depth

        if depth == service_indent:
            property_indent = None
            section = None
            name = re.fullmatch(r'\s*([\w.-]+):(?:\s+&[\w-]+)?', value)
            service = name[1] if name else None
            if service:
                services[service] = location
            continue
        if not service:
            continue

        details = services[service]
        if property_indent is None or depth == property_indent:
            property_indent = depth
            nested_indent = None
            section, _, setting = value.strip().partition(":")
            setting = setting.strip()
            if section == "build" and (context := local_ref(path, setting)):
                details["build"] = dict(location, context=context)
            if setting and not setting.startswith("&"):
                section = None
            continue
        if nested_indent is None:
            nested_indent = depth
        if depth != nested_indent:
            continue

        if section == "environment":
            key = re.fullmatch(r'\s*(?:-\s+)?(\w+)\s*[:=]\s*(.*)', value)
            if key and key[1] in wanted:
                mode = "interpolated" if VARIABLE_VALUE.search(key[2]) else "declared"
                declarations.setdefault(key[1], []).append(dict(location, service=service, value_kind=mode))
        elif section == "build":
            key = re.fullmatch(r'\s*context:\s*(\S+)', value)
            if key and (context := local_ref(path, key[1])):
                details["build"] = dict(location, context=context)
        elif section == "volumes":
            match = MOUNT.fullmatch(value)
            if match:
                details.setdefault("nginx_mounts", []).append(
                    dict(location, source=local_ref(path, match[1]), target=match[2], service=service)
                )
    return services, declarations


def gateway_blocks(path, lines):
    stack = []
    root = dict(head=[], statements=[], children=[])
    words = []
    text = "\n".join(lines)
    line = 1
    previous = 0
    start = 1
    for token in TOKEN.finditer(text):
        line += text.count("\n", previous, token.start())
        previous = token.start()
        value = token.group()
        if value.startswith("#"):
            continue
        parent = stack[-1] if stack else root
        if value == "{":
            if not words:
                return {}
            block = dict(head=words, location={"path": path.as_posix(), "line": start}, statements=[], children=[])
            parent["children"].append(block)
            stack.append(block)
            words = []
        elif value == "}":
            if not stack or words:
                return {}
            stack.pop()
        elif value == ";":
            if words:
                parent["statements"].append((words, {"path": path.as_posix(), "line": start}))
            words = []
        else:
            if not words:
                start = line
            words.append(value)
    return {} if stack or words else root


def literal_locations(server, uri):
    matches = []
    for block in server["children"]:
        head = block["head"]
        if head[:1] != ["location"] or len(head) < 2:
            continue
        prefix = head[-1].strip("'\"")
        if not simple_path(prefix) or not prefix.startswith("/"):
            continue
        modifier = head[1:-1]
        if modifier == ["="] and prefix == uri:
            matches.append((True, len(prefix), block))
        elif modifier in ([], ["^~"]) and uri.startswith(prefix):
            matches.append((False, len(prefix), block))
    if not matches:
        return
    rank = max(item[:2] for item in matches)
    for exact, length, block in matches:
        if (exact, length) == rank:
            yield exact, length, block


def proxy_candidates(root, services, uri, *, origin=None, mounts=()):
    if not root:
        return
    contexts = [root, *(b for b in root["children"] if b["head"] == ["http"])]
    blocks = [child for ctx in contexts for child in ctx["children"]]
    pools = {b["head"][1]: b for b in blocks if len(b["head"]) == 2 and b["head"][0] == "upstream"}
    include = any(w[0] == "include" for ctx in contexts for w, _ in ctx["statements"])
    parsed = urlsplit(origin) if origin else None
    mount_services = {m["service"] for m in mounts if m["matches_selection"]}
    for server in (b for b in blocks if b["head"] == ["server"]):
        names = [v.strip("'\"") for w, _ in server["statements"] if w[0] == "server_name" for v in w[1:]]
        listen = [" ".join(w[1:]) for w, _ in server["statements"] if w[0] == "listen"]
        # A source default with an absolute origin does not use the current page's gateway.
        if parsed and parsed.hostname not in {*names, *mount_services}:
            continue

        regex_location = any(c["head"][:1] == ["location"] and c["head"][1:2] in (["~"], ["~*"])
                             for c in server["children"])
        for exact, length, block in literal_locations(server, uri):
            conditions = set()
            if regex_location and not exact and block["head"][1:-1] != ["^~"]:
                conditions.add("regex_location_precedence")
            if block["children"]:
                conditions.add("nested_rules")
            if include:
                conditions.add("include")
            if not mount_services:
                conditions.add("selected_gateway_mount")
            routing_directives = {"include", "rewrite", "try_files", "return", "proxy_method", "error_page"}
            conditions.update(w[0] for scope in (server, block) for w, _ in scope["statements"]
                              if w[0] in routing_directives)

            for words, location in block["statements"]:
                if words[:1] != ["proxy_pass"] or len(words) != 2:
                    continue
                target = TARGET.fullmatch(words[1].strip("'\""))
                if not target:
                    continue
                pool = pools.get(target[1])
                if pool:
                    nodes = [(w[1], loc) for w, loc in pool["statements"] if w[0] == "server" and len(w) > 1]
                else:
                    address = target[1] + (":" + target[2] if target[2] else "")
                    nodes = [(address, location)]
                members = [
                    {"address": node, "declaration": loc, "compose_service": services.get(node.split(":")[0])}
                    for node, loc in nodes if re.fullmatch(r'[\w.-]+(?::\d+)?', node)
                ]
                path = uri if target[3] is None else target[3] + uri[length:]
                yield {"location": block["location"], "proxy_pass": location, "server": server["location"],
                       "server_names": names, "listen": listen, "path": path,
                       "upstream": target[1], "members": members, "conditions_to_verify": sorted(conditions)}


def deployment_context(root, args, result, read_text):
    coverage = result["coverage"]
    selected = {}
    for name in (args.compose, args.gateway):
        if not name or name in selected:
            continue
        path = Path(name)
        if any(Path(item) in (path, *path.parents) for item in args.exclude):
            selected[name] = []
            coverage["skipped"][path.as_posix()] = "excluded"
        elif len(coverage["files_read"]) >= args.max_files:
            selected[name] = []
            coverage["stopped_at"] = "file limit"
        else:
            selected[name] = read_text(root, path, coverage) or []

    settings = [step for trace in result["route_traces"] for step in trace["steps"] if "runtime_env" in step]
    wanted = {name for step in settings for name in [step["runtime_env"], *step["expression_env_names"]]}
    services, declarations = compose_services(Path(args.compose), selected[args.compose], wanted) if args.compose else ({}, {})
    for step in settings:
        step["compose_env_declarations"] = {
            key: declarations[key] for key in [step["runtime_env"], *step["expression_env_names"]]
            if key in declarations
        }

    mounts = [
        dict(mount, matches_selection=mount["source"] == Path(args.gateway).as_posix())
        for service in services.values() for mount in service.get("nginx_mounts", [])
    ] if args.gateway else []
    blocks = gateway_blocks(Path(args.gateway), selected[args.gateway]) if args.gateway else {}
    result["deployment"] = {"environment": args.environment, "compose": args.compose, "gateway": args.gateway,
                            "basis": "selected_declarations", "gateway_parsed": bool(blocks), "gateway_mounts": mounts}
    handlers = {g["key"]: g["evidence"]["handler"] for g in result["candidates"]
                if g["family"] == "http" and "handler" in g["evidence"]}
    for trace in result["route_traces"]:
        if not trace["candidate_path"] or not blocks:
            continue
        origin = next((step["default_origin"] for step in trace["steps"] if "default_origin" in step), None)
        matches = list(proxy_candidates(blocks, services, trace["candidate_path"], origin=origin, mounts=mounts))
        for candidate in matches:
            key = trace["request"]["method"] + " " + candidate["path"]
            hits = handlers.get(key, [])
            candidate["handler_candidates"] = hits
            for member in candidate["members"]:
                build = (member["compose_service"] or {}).get("build")
                if build and build["context"] != ".":
                    context = Path(build["context"])
                    member["build_context_handler_candidates"] = [h for h in hits if context in Path(h["path"]).parents]
        trace["proxy_candidates"] = matches
        if not matches:
            continue

        plausible = set()
        for candidate in matches:
            members = candidate["members"]
            narrowed = [member.get("build_context_handler_candidates") for member in members]
            if members and all(group for group in narrowed):
                plausible.update((hit["path"], hit["line"]) for group in narrowed for hit in group)
            else:
                plausible.update((hit["path"], hit["line"]) for hit in candidate["handler_candidates"])
        if plausible:
            trace["status"] = "ambiguous" if len(plausible) > 1 else "conditional"
            if all("selected_gateway_mount" in item["conditions_to_verify"] for item in matches):
                trace["boundary"] = "selected_gateway_mount"
            else:
                trace["boundary"] = "deployment_binding"
