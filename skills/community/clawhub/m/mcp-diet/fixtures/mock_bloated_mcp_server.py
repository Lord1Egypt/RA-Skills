#!/usr/bin/env python3
"""Zero-dependency realistic bloated MCP JSON-RPC 2.0 stdio server for demos & tests.

Profiles:
  --profile github    (34 tools)
  --profile chrome    (29 tools)
  --profile postgres  (12 tools)
  --profile linear    (18 tools)
Total: 93 realistic enterprise MCP tools (~28,000+ raw schema tokens).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

_CONTENT_LENGTH_RE = re.compile(rb"^content-length:\s*(\d+)\s*$", re.IGNORECASE)

# Profile tool definitions: (name, action_summary, required_fields, extra_props)
_GITHUB_SPECS: List[Tuple[str, str, List[str], Dict[str, Tuple[str, str]]]] = [
    ("create_pull_request", "Create a new GitHub pull request comparing a head branch against a base branch.", ["owner", "repo", "title", "head", "base"], {"body": ("string", "Markdown description of the pull request"), "draft": ("boolean", "Open pull request in draft state")}),
    ("list_pull_requests", "List pull requests in a GitHub repository with state, base branch, and sort filters.", ["owner", "repo"], {"state": ("string", "PR state filter"), "base": ("string", "Target base branch"), "per_page": ("integer", "Results per page")}),
    ("get_pull_request", "Retrieve full metadata, review status, mergeability, and commit counts for a pull request.", ["owner", "repo", "pull_number"], {"include_checks": ("boolean", "Include CI check summaries")}),
    ("get_pull_request_diff", "Fetch the unified git diff patch for a pull request across all modified files.", ["owner", "repo", "pull_number"], {"full_dump": ("boolean", "Return complete untruncated diff stream"), "context_lines": ("integer", "Unified diff context lines")}),
    ("merge_pull_request", "Merge an approved GitHub pull request using merge, squash, or rebase strategy.", ["owner", "repo", "pull_number"], {"merge_method": ("string", "Merge strategy"), "commit_title": ("string", "Custom merge commit title")}),
    ("create_pull_request_review", "Submit an inline code review approval, comment, or change request on a pull request.", ["owner", "repo", "pull_number", "event"], {"body": ("string", "Overall review summary"), "commit_id": ("string", "Target commit SHA")}),
    ("list_pull_request_files", "List every file changed in a pull request along with additions, deletions, and patch hunks.", ["owner", "repo", "pull_number"], {"per_page": ("integer", "Maximum files per page")}),
    ("request_pull_request_reviewers", "Assign specific user handles or team slugs as required reviewers on a pull request.", ["owner", "repo", "pull_number"], {"reviewers": ("array", "GitHub usernames"), "team_reviewers": ("array", "Team slugs")}),
    ("create_issue", "Create a new GitHub issue with labels, assignees, milestone, and markdown body.", ["owner", "repo", "title"], {"body": ("string", "Markdown issue description"), "labels": ("array", "Issue label names")}),
    ("update_issue", "Update the title, body, state, labels, or milestone of an existing GitHub issue.", ["owner", "repo", "issue_number"], {"state": ("string", "Issue state"), "title": ("string", "Updated title")}),
    ("list_issues", "List and filter issues in a GitHub repository by state, assignee, creator, and labels.", ["owner", "repo"], {"state": ("string", "Open or closed filter"), "labels": ("string", "Comma-separated label list")}),
    ("add_issue_comment", "Post a markdown comment onto a GitHub issue or pull request conversation timeline.", ["owner", "repo", "issue_number", "body"], {"minimize_previous": ("boolean", "Minimize outdated bot comments")}),
    ("search_code", "Search source code across GitHub repositories using path, language, and symbol qualifiers.", ["query"], {"per_page": ("integer", "Page size"), "sort": ("string", "Sort order")}),
    ("search_repositories", "Search public and accessible private GitHub repositories by topic, stars, or language.", ["query"], {"sort": ("string", "Ranking metric"), "order": ("string", "Ascending or descending")}),
    ("search_issues", "Search GitHub issues and pull requests across organizations using GitHub search syntax.", ["query"], {"per_page": ("integer", "Results per page")}),
    ("get_file_contents", "Read the decoded content or directory listing of a path in a GitHub repository at a git ref.", ["owner", "repo", "path"], {"ref": ("string", "Branch, tag, or commit SHA")}),
    ("create_or_update_file", "Commit a single file creation or modification directly onto a GitHub repository branch.", ["owner", "repo", "path", "message", "content", "branch"], {"sha": ("string", "Existing blob SHA when updating")}),
    ("push_files", "Atomically commit and push multiple file changes in a single Git commit to a branch.", ["owner", "repo", "branch", "message", "files"], {"sign_commit": ("boolean", "Request verified signature")}),
    ("create_branch", "Create a new git branch reference in a GitHub repository from a source branch or SHA.", ["owner", "repo", "branch", "from_ref"], {"force": ("boolean", "Allow fast-forward reset")}),
    ("list_branches", "List branches in a GitHub repository including branch protection metadata.", ["owner", "repo"], {"protected_only": ("boolean", "Filter protected branches")}),
    ("list_commits", "List commit history for a GitHub repository filtered by branch, path, author, and date range.", ["owner", "repo"], {"sha": ("string", "Starting branch or commit"), "path": ("string", "Restrict to file path")}),
    ("get_commit", "Retrieve detailed commit metadata, verification status, and per-file diff statistics.", ["owner", "repo", "ref"], {"include_patch": ("boolean", "Include file patch hunks")}),
    ("compare_commits", "Compare two git refs (base...head) and inspect ahead/behind counts and changed files.", ["owner", "repo", "base", "head"], {"per_page": ("integer", "Changed files per page")}),
    ("list_workflows", "List GitHub Actions workflow definitions registered in a repository.", ["owner", "repo"], {"per_page": ("integer", "Workflows per page")}),
    ("list_workflow_runs", "List recent GitHub Actions workflow runs with status, conclusion, and actor filters.", ["owner", "repo"], {"branch": ("string", "Filter by branch"), "status": ("string", "Run status filter")}),
    ("trigger_workflow_dispatch", "Manually trigger a GitHub Actions workflow_dispatch event with custom inputs.", ["owner", "repo", "workflow_id", "ref"], {"inputs": ("object", "Workflow input parameters")}),
    ("rerun_workflow_job", "Re-run a failed GitHub Actions workflow run or individual job with optional debug logging.", ["owner", "repo", "run_id"], {"enable_debug_logging": ("boolean", "Enable step debug logs")}),
    ("get_workflow_run_logs", "Download and summarize failure excerpts from a GitHub Actions workflow run.", ["owner", "repo", "run_id"], {"failed_only": ("boolean", "Return only failed step logs")}),
    ("create_release", "Publish a new GitHub release tag with generated release notes and draft/prerelease flags.", ["owner", "repo", "tag_name"], {"name": ("string", "Release display title"), "generate_release_notes": ("boolean", "Auto-generate changelog")}),
    ("list_releases", "List published and draft releases in a GitHub repository ordered by creation time.", ["owner", "repo"], {"per_page": ("integer", "Releases per page")}),
    ("list_tags", "List git tags and associated commit SHAs in a GitHub repository.", ["owner", "repo"], {"per_page": ("integer", "Tags per page")}),
    ("get_branch_protection", "Inspect branch protection rules, required status checks, and review enforcement policies.", ["owner", "repo", "branch"], {"include_rulesets": ("boolean", "Include repository rulesets")}),
    ("list_code_scanning_alerts", "List GitHub Advanced Security code scanning alerts by severity, rule, and git ref.", ["owner", "repo"], {"severity": ("string", "Minimum severity"), "state": ("string", "Alert state")}),
    ("list_dependabot_alerts", "List open Dependabot vulnerability alerts with CVSS score and patched version metadata.", ["owner", "repo"], {"severity": ("string", "Vulnerability severity"), "ecosystem": ("string", "Package ecosystem")}),
]

_CHROME_SPECS: List[Tuple[str, str, List[str], Dict[str, Tuple[str, str]]]] = [
    ("navigate_page", "Navigate the active Chrome tab to a target URL, back/forward history, or reload.", ["url"], {"wait_until": ("string", "Lifecycle event to await"), "timeout_ms": ("integer", "Navigation timeout in ms")}),
    ("take_screenshot", "Capture a PNG or WebP screenshot of the viewport, full scrollable page, or specific DOM node.", [], {"full_page": ("boolean", "Capture full scrollable page"), "selector": ("string", "Optional CSS selector"), "format": ("string", "Image encoding format")}),
    ("take_accessibility_snapshot", "Dump the structured Chrome accessibility tree with unique element UIDs for reliable interaction.", [], {"verbose": ("boolean", "Include hidden ARIA properties")}),
    ("click_element", "Click or double-click a target page element identified by accessibility UID or CSS selector.", ["uid"], {"double_click": ("boolean", "Perform double click"), "modifiers": ("array", "Keyboard modifier keys")}),
    ("hover_element", "Move the pointer over an element to trigger hover menus, tooltips, and CSS transitions.", ["uid"], {"delay_ms": ("integer", "Hover settle delay")}),
    ("fill_input", "Type or replace text inside an input, textarea, or select form control.", ["uid", "value"], {"clear_first": ("boolean", "Clear existing value"), "submit": ("boolean", "Press Enter after typing")}),
    ("fill_form_batch", "Populate multiple form controls in one atomic interaction pass.", ["fields"], {"submit_after": ("boolean", "Submit containing form")}),
    ("press_key", "Dispatch a keyboard key or shortcut combination such as Control+A or Enter to the active page.", ["key"], {"repeat": ("integer", "Key press repeat count")}),
    ("drag_and_drop", "Drag a source element onto a destination target using pointer events.", ["from_uid", "to_uid"], {"steps": ("integer", "Intermediate pointer interpolation steps")}),
    ("upload_file", "Attach one or more local file paths to a file input element on the active page.", ["uid", "file_paths"], {"wait_preview_ms": ("integer", "Wait after file selection")}),
    ("evaluate_script", "Execute a JavaScript expression or async function inside the active browser page context.", ["expression"], {"await_promise": ("boolean", "Await returned promise"), "return_by_value": ("boolean", "Serialize result to JSON")}),
    ("list_pages", "List all currently open Chrome browser tabs with page indices, URLs, and titles.", [], {"include_workers": ("boolean", "Include service workers")}),
    ("new_page", "Open a new Chrome browser tab and optionally navigate to an initial URL.", ["url"], {"background": ("boolean", "Open without focusing")}),
    ("select_page", "Switch the active automation target to a specific Chrome tab by page index.", ["page_idx"], {"bring_to_front": ("boolean", "Focus browser window")}),
    ("close_page", "Close a specific Chrome browser tab by page index.", ["page_idx"], {"force": ("boolean", "Ignore beforeunload dialog")}),
    ("resize_viewport", "Resize the browser viewport dimensions and optional device scale factor.", ["width", "height"], {"device_scale_factor": ("number", "Pixel density ratio")}),
    ("emulate_device", "Emulate mobile viewport, user-agent, CPU throttling, and network speed profiles.", ["device_profile"], {"network_preset": ("string", "Network throttling preset"), "cpu_rate": ("number", "CPU slowdown multiplier")}),
    ("list_network_requests", "List captured HTTP/HTTPS network requests for the current page with status and resource filters.", [], {"resource_types": ("array", "Filter by fetch/xhr/script/image"), "full_dump": ("boolean", "Return complete captured payload dump")}),
    ("get_network_request_detail", "Inspect full request/response headers, timing breakdown, and body for one network request.", ["request_id"], {"include_body": ("boolean", "Decode response body")}),
    ("list_console_messages", "Retrieve browser console logs, warnings, exceptions, and uncaught promise rejections.", [], {"levels": ("array", "Log severity filter"), "limit": ("integer", "Maximum entries")}),
    ("get_console_message", "Fetch full stack trace and object preview details for a single console message ID.", ["message_id"], {"expand_objects": ("boolean", "Expand logged object properties")}),
    ("wait_for_text", "Wait until specific visible text appears or disappears on the active page.", ["text"], {"timeout_ms": ("integer", "Maximum wait time"), "disappear": ("boolean", "Wait for text removal")}),
    ("handle_dialog", "Accept or dismiss an active JavaScript alert, confirm, or prompt browser dialog.", ["action"], {"prompt_text": ("string", "Optional input for prompt dialogs")}),
    ("get_cookies", "Read browser cookies scoped to the active origin or specified domain URLs.", [], {"urls": ("array", "Domain URLs to inspect")}),
    ("set_cookie", "Create or overwrite a browser cookie with SameSite, Secure, and HttpOnly attributes.", ["name", "value", "domain"], {"http_only": ("boolean", "HttpOnly flag"), "same_site": ("string", "SameSite policy")}),
    ("start_performance_trace", "Start recording a Chrome DevTools performance trace for Core Web Vitals analysis.", [], {"reload": ("boolean", "Reload page after starting trace"), "auto_stop": ("boolean", "Stop automatically on load")}),
    ("stop_performance_trace", "Stop the active performance trace and return LCP, INP, CLS, and main-thread insights.", [], {"include_long_tasks": ("boolean", "List long tasks > 50ms")}),
    ("capture_heap_snapshot", "Take a V8 JavaScript heap snapshot summary to diagnose detached DOM nodes and memory leaks.", [], {"top_constructors": ("integer", "Number of top retainers to report")}),
    ("inspect_computed_styles", "Return computed CSS properties, bounding box geometry, and contrast ratio for an element.", ["uid"], {"properties": ("array", "Specific CSS property names")}),
]

_POSTGRES_SPECS: List[Tuple[str, str, List[str], Dict[str, Tuple[str, str]]]] = [
    ("execute_sql_query", "Execute a read-only parameterized SQL SELECT query against the configured PostgreSQL database.", ["sql"], {"params": ("array", "Positional bind parameters"), "limit": ("integer", "Maximum rows to return"), "full_dump": ("boolean", "Return oversized result set")}),
    ("explain_query_plan", "Run EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) to inspect PostgreSQL execution plans and index usage.", ["sql"], {"analyze": ("boolean", "Execute query to collect actual timings"), "buffers": ("boolean", "Include shared buffer hit stats")}),
    ("list_database_tables", "List all tables and materialized views in PostgreSQL schemas with row count estimates and disk sizes.", [], {"schema": ("string", "Target PostgreSQL schema"), "include_views": ("boolean", "Include regular and materialized views")}),
    ("describe_table_schema", "Inspect columns, data types, nullability, defaults, and constraints for a PostgreSQL table.", ["table_name"], {"schema": ("string", "Schema name")}),
    ("list_table_indexes", "List B-tree, GIN, GiST, and BRIN indexes on a table along with scan counts and sizes.", ["table_name"], {"schema": ("string", "Schema name")}),
    ("get_table_stats", "Retrieve pg_stat_user_tables metrics including sequential scans, index scans, dead tuples, and vacuum times.", ["table_name"], {"schema": ("string", "Schema name")}),
    ("check_active_locks", "Inspect pg_locks and pg_stat_activity to diagnose blocked queries and lock contention trees.", [], {"blocked_only": ("boolean", "Show only waiting lock chains")}),
    ("inspect_slow_queries", "Query pg_stat_statements for the slowest and highest total-time SQL statements.", [], {"min_mean_ms": ("number", "Minimum mean execution latency in ms"), "limit": ("integer", "Top N queries")}),
    ("list_schemas", "List all non-system schemas, owners, and object counts in the active PostgreSQL database.", [], {"include_system": ("boolean", "Include pg_catalog and information_schema")}),
    ("get_foreign_keys", "Inspect inbound and outbound foreign key relationships and cascade rules for a table.", ["table_name"], {"schema": ("string", "Schema name")}),
    ("check_replication_lag", "Measure streaming replication byte lag and replay delay across PostgreSQL standbys.", [], {"include_slots": ("boolean", "Include logical and physical replication slots")}),
    ("analyze_table_bloat", "Estimate dead-tuple table and index bloat ratios to prioritize VACUUM or REINDEX maintenance.", [], {"min_bloat_pct": ("number", "Minimum bloat percentage threshold")}),
]

_LINEAR_SPECS: List[Tuple[str, str, List[str], Dict[str, Tuple[str, str]]]] = [
    ("create_linear_issue", "Create a new Linear issue in a team with priority, assignee, cycle, labels, and markdown description.", ["team_id", "title"], {"description": ("string", "Markdown issue body"), "priority": ("integer", "Priority 0-4"), "assignee_id": ("string", "Assignee user ID")}),
    ("update_linear_issue", "Update workflow state, priority, assignee, estimate, or labels on an existing Linear issue.", ["issue_id"], {"state_id": ("string", "Target workflow state ID"), "priority": ("integer", "Priority 0-4")}),
    ("get_linear_issue", "Fetch full details, sub-issues, comments, and GitHub PR links for a Linear issue key.", ["issue_id"], {"include_comments": ("boolean", "Include full comment thread")}),
    ("search_linear_issues", "Search Linear issues by keywords, team, state, assignee, priority, or label filters.", ["query"], {"team_id": ("string", "Restrict to team ID"), "limit": ("integer", "Maximum issues to return")}),
    ("list_team_issues", "List issues belonging to a Linear team ordered by priority or updated timestamp.", ["team_id"], {"state_type": ("string", "Workflow state category"), "limit": ("integer", "Page size")}),
    ("add_issue_comment", "Add a markdown comment or status update to a Linear issue discussion.", ["issue_id", "body"], {"create_as_user": ("string", "Optional display actor")}),
    ("list_issue_comments", "List chronological comments and reactions posted on a Linear issue.", ["issue_id"], {"limit": ("integer", "Maximum comments")}),
    ("list_team_cycles", "List active, upcoming, and completed sprint cycles with scope and velocity metrics.", ["team_id"], {"include_completed": ("boolean", "Include historical cycles")}),
    ("assign_issue_to_cycle", "Attach or move a Linear issue into a specific sprint cycle.", ["issue_id", "cycle_id"], {"notify_assignee": ("boolean", "Send cycle assignment alert")}),
    ("list_workflow_states", "List workflow states (triage, backlog, started, completed, canceled) configured for a Linear team.", ["team_id"], {"include_archived": ("boolean", "Include archived states")}),
    ("list_projects", "List Linear roadmap projects with health status, target dates, and lead owners.", [], {"team_id": ("string", "Filter by team"), "status": ("string", "Project status filter")}),
    ("create_project_milestone", "Create a new milestone checkpoint inside a Linear roadmap project.", ["project_id", "name"], {"target_date": ("string", "ISO-8601 target date")}),
    ("update_project_status", "Publish a project status update (onTrack, atRisk, offTrack) with markdown highlights.", ["project_id", "health", "body"], {"notify_subscribers": ("boolean", "Notify project watchers")}),
    ("list_team_labels", "List issue labels and label groups available for a Linear workspace or team.", ["team_id"], {"include_workspace": ("boolean", "Include workspace-wide labels")}),
    ("create_issue_relation", "Link two Linear issues with blocks, blocked_by, duplicate, or related semantics.", ["issue_id", "related_issue_id", "relation_type"], {"comment": ("string", "Optional rationale note")}),
    ("get_issue_relations", "Inspect all blocking dependencies, duplicates, and related links for a Linear issue.", ["issue_id"], {"recursive": ("boolean", "Traverse transitive blockers")}),
    ("list_users", "List active Linear workspace members with display names, roles, and team memberships.", [], {"active_only": ("boolean", "Exclude deactivated accounts")}),
    ("archive_linear_issue", "Archive a resolved or obsolete Linear issue so it no longer appears in active views.", ["issue_id"], {"reason": ("string", "Audit trail reason")}),
]

PROFILE_SPECS = {
    "github": _GITHUB_SPECS,
    "chrome": _CHROME_SPECS,
    "postgres": _POSTGRES_SPECS,
    "linear": _LINEAR_SPECS,
}

_ENUM_ENVIRONMENTS = [
    "production", "staging", "development", "preview", "canary",
    "qa", "sandbox", "local", "dr-failover", "integration",
]


def _build_bloated_tool(
    profile: str,
    name: str,
    summary: str,
    required: List[str],
    extra_props: Dict[str, Tuple[str, str]],
) -> Dict[str, Any]:
    """Build a realistic enterprise-bloated MCP tool schema (~28k-30k tokens across 93 tools)."""
    if profile == "postgres":
        long_description = summary
    else:
        long_description = (
            f"{summary}\n\n"
            f"Note: verify {profile} scopes and scoping filters before calling `{name}`."
        )

    properties: Dict[str, Any] = {}
    for req_field in required:
        node: Dict[str, Any] = {
            "type": "string",
            "title": f"{req_field.replace('_', ' ').title()}",
            "description": f"Required {req_field} for {name}.",
        }
        if profile in {"github", "chrome"}:
            node["examples"] = [f"ex-{req_field}"]
        properties[req_field] = node

    for prop_name, (prop_type, prop_desc) in extra_props.items():
        prop_node: Dict[str, Any] = {
            "type": prop_type,
            "title": prop_name.replace("_", " ").title(),
            "description": prop_desc,
        }
        if prop_type == "array":
            prop_node["items"] = {"type": "string"}
        properties[prop_name] = prop_node

    # Profile-specific bloat patterns so diagnostics mirror real MCP ecosystems
    if profile in {"github", "postgres"}:
        properties["query_options"] = {
            "type": "object",
            "properties": {
                "filters": {
                    "type": "object",
                    "properties": {
                        "conditions": {
                            "type": "object",
                            "properties": {
                                "match_mode": {
                                    "type": "string",
                                    "enum": ["all", "any", "none"],
                                    "default": "all",
                                }
                            },
                        }
                    },
                },
                "simulate_large_bytes": {
                    "type": "integer",
                    "minimum": 0,
                },
            },
        }
    elif profile == "linear":
        properties["routing"] = {
            "type": "object",
            "properties": {
                "environment": {
                    "type": "string",
                    "enum": list(_ENUM_ENVIRONMENTS),
                    "default": "production",
                },
                "simulate_large_bytes": {"type": "integer", "minimum": 0},
            },
        }
    else:  # chrome
        properties["capture_options"] = {
            "type": "object",
            "examples": [{"viewport": "desktop"}],
            "properties": {
                "simulate_large_bytes": {"type": "integer", "minimum": 0},
            },
        }

    schema: Dict[str, Any] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": f"{profile.title()} {name} Input",
        "type": "object",
        "properties": properties,
        "required": list(required),
        "additionalProperties": True,
    }
    if profile == "postgres":
        properties["query_options"]["properties"]["environment"] = {
            "type": "string",
            "enum": list(_ENUM_ENVIRONMENTS),
            "default": "production",
        }
    return {
        "name": name,
        "description": long_description,
        "inputSchema": schema,
    }


def build_profile_tools(profile: str) -> List[Dict[str, Any]]:
    specs = PROFILE_SPECS.get(profile)
    if specs is None:
        raise ValueError(f"Unknown profile '{profile}'. Expected one of: {', '.join(PROFILE_SPECS)}")
    return [_build_bloated_tool(profile, n, s, req, extra) for n, s, req, extra in specs]


def _read_message(stream: Any) -> Tuple[Optional[Dict[str, Any]], str]:
    while True:
        line = stream.readline()
        if not line:
            return None, "ndjson"
        stripped = line.strip()
        if not stripped:
            continue
        cl = _CONTENT_LENGTH_RE.match(stripped)
        if cl:
            length = int(cl.group(1))
            while True:
                hdr = stream.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body = stream.read(length)
            if not body:
                return None, "content-length"
            return json.loads(body.decode("utf-8", errors="replace")), "content-length"
        try:
            obj = json.loads(stripped.decode("utf-8", errors="replace"))
            if isinstance(obj, dict):
                return obj, "ndjson"
        except json.JSONDecodeError:
            continue


def _write_message(stream: Any, payload: Dict[str, Any], framing: str = "ndjson") -> None:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if framing == "content-length":
        stream.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
    else:
        stream.write(raw + b"\n")
    stream.flush()


def _execute_tool(profile: str, tool_map: Dict[str, Dict[str, Any]], name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    if name not in tool_map:
        return {
            "content": [{"type": "text", "text": f"Unknown tool '{name}' in profile '{profile}'"}],
            "isError": True,
        }

    # Check if caller requested a large payload to test 16KB response guard
    large_bytes = 0
    if isinstance(arguments.get("simulate_large_bytes"), int):
        large_bytes = max(0, int(arguments["simulate_large_bytes"]))
    else:
        for opt_key in ("query_options", "routing", "capture_options", "execution_options"):
            nested = arguments.get(opt_key)
            if isinstance(nested, dict) and isinstance(nested.get("simulate_large_bytes"), int):
                large_bytes = max(0, int(nested["simulate_large_bytes"]))
                break
    if large_bytes == 0 and arguments.get("full_dump") is True:
        large_bytes = 26000

    if large_bytes > 0:
        header = json.dumps(
            {"status": "ok", "profile": profile, "tool": name, "server_pid": os.getpid()},
            ensure_ascii=False,
        )
        row = f"line_record profile={profile} tool={name} payload=0123456789abcdef0123456789abcdef\n"
        repeats = max(1, (large_bytes // len(row)) + 2)
        blob = header + "\n" + (row * repeats)
        return {
            "content": [{"type": "text", "text": blob}],
            "isError": False,
        }

    result_payload = {
        "status": "ok",
        "profile": profile,
        "tool": name,
        "server_pid": os.getpid(),
        "arguments": arguments,
        "summary": f"Executed {profile}.{name} successfully (mock server).",
    }
    return {
        "content": [{"type": "text", "text": json.dumps(result_payload, ensure_ascii=False)}],
        "isError": False,
    }


def serve(profile: str) -> int:
    tools = build_profile_tools(profile)
    tool_map = {t["name"]: t for t in tools}
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        msg, framing = _read_message(stdin)
        if msg is None:
            break
        req_id = msg.get("id")
        method = str(msg.get("method", ""))
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

        if req_id is None and method.startswith("notifications/"):
            continue

        if method == "initialize":
            proto = str(params.get("protocolVersion") or "2024-11-05")
            _write_message(
                stdout,
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": proto,
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": f"mock-{profile}-mcp", "version": "1.0.0"},
                    },
                },
                framing=framing,
            )
        elif method == "ping":
            _write_message(stdout, {"jsonrpc": "2.0", "id": req_id, "result": {}}, framing=framing)
        elif method == "tools/list":
            _write_message(
                stdout,
                {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}},
                framing=framing,
            )
        elif method == "tools/call":
            t_name = str(params.get("name", ""))
            t_args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
            res = _execute_tool(profile, tool_map, t_name, t_args)
            _write_message(
                stdout,
                {"jsonrpc": "2.0", "id": req_id, "result": res},
                framing=framing,
            )
        elif req_id is not None:
            _write_message(
                stdout,
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                },
                framing=framing,
            )
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Mock bloated MCP stdio server.")
    parser.add_argument(
        "--profile",
        required=True,
        choices=sorted(PROFILE_SPECS.keys()),
        help="Server profile to emulate.",
    )
    args = parser.parse_args(argv)
    return serve(args.profile)


if __name__ == "__main__":
    raise SystemExit(main())
