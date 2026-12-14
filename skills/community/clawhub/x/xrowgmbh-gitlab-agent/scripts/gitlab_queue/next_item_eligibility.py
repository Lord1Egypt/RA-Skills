"""Read-only checks before handing a cached GitLab work item to the agent."""

import re
import subprocess
from concurrent.futures import ThreadPoolExecutor


MAX_PIPELINES = 128
PIPELINE_READ_WORKERS = 6


def positive_id(value):
    if type(value) is not int or value <= 0:
        raise ValueError("Missing or invalid GitLab ID")
    return value


def gone(error):
    # glab's exit code alone cannot distinguish a removed item from a failed read.
    return isinstance(error.stderr, str) and re.search(r"\(HTTP (?:404|410)\)\s*$", error.stderr) is not None


def build_check(active):
    """Reuse discovery's access policy, but never mutate assignments or labels."""
    owner = active.configured_owner()
    user = active.api_json("user")
    if not isinstance(user, dict) or not isinstance(user.get("username"), str) or not user["username"]:
        raise ValueError("Incomplete GitLab identity")
    user_id, username = positive_id(user.get("id")), user["username"]
    projects, access = {}, {}

    def check(item):
        project_id = positive_id(item.get("project_id"))
        try:
            if not active.project_is_active(project_id, projects):
                return False
        except subprocess.CalledProcessError as error:
            if gone(error):
                return False
            raise
        if project_id not in access:
            allowed = username == owner or active.owner_created_membership(
                str(project_id), user_id, username, owner
            )
            if allowed is None:
                raise ValueError("Cannot verify current GitLab project membership")
            access[project_id] = allowed
        return access[project_id] and check_eligible(item, user_id, active.api_json)

    return check


def matches_head(pipeline, head, project_id, iid, read):
    sha = pipeline.get("sha")
    if not isinstance(head, str) or not head or not isinstance(sha, str) or not sha:
        raise ValueError("Missing GitLab commit identity")
    if sha == head:
        return True
    # Merged-results CI runs on a temporary merge commit, not the source SHA.
    if (pipeline.get("source") != "merge_request_event"
            or pipeline.get("project_id") != project_id
            or pipeline.get("ref") != f"refs/merge-requests/{iid}/merge"):
        return False
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha):
        raise ValueError("Invalid merged-results commit")
    commit = read(f"projects/{project_id}/repository/commits/{sha}")
    if not isinstance(commit, dict) or commit.get("id") != sha or not isinstance(commit.get("parent_ids"), list):
        raise ValueError("Cannot verify merged-results parents")
    parents = commit["parent_ids"]
    return len(parents) == 2 and parents[1] == head


def pipeline_failures(project, pipeline_id, read):
    """Check current job attempts and collect active same-project children."""
    endpoint = f"projects/{project}/pipelines/{pipeline_id}"
    for collection in ("jobs", "bridges"):
        failures = read(f"{endpoint}/{collection}?scope[]=failed&per_page=1")
        if not isinstance(failures, list) or any(
            not isinstance(job, dict) or job.get("status") != "failed" for job in failures
        ):
            raise ValueError("Invalid GitLab failed-jobs response")
        if failures:
            return True, []
    children = []
    # A mirror trigger can still be running while a child job is already red.
    for page in range(1, 4):
        bridges = read(f"{endpoint}/bridges?scope[]=running&per_page=100&page={page}")
        if not isinstance(bridges, list) or any(
            not isinstance(job, dict) or job.get("status") != "running" for job in bridges
        ):
            raise ValueError("Invalid GitLab running-triggers response")
        for bridge in bridges:
            child = bridge.get("downstream_pipeline")
            if child is None:
                continue
            if not isinstance(child, dict):
                raise ValueError("Invalid GitLab child pipeline")
            if child.get("project_id") != project or child.get("source") != "parent_pipeline":
                continue
            if child.get("status") == "failed":
                return True, []
            children.append(positive_id(child.get("id")))
        if len(bridges) < 100:
            return False, children
    raise ValueError("Too many GitLab running triggers to verify")


def has_failures(pipeline, read):
    """Check CI fan-out with bounded concurrency and a hard traversal limit."""
    project = positive_id(pipeline.get("project_id"))
    root = positive_id(pipeline.get("id"))
    pending = [root]
    seen = {root}
    first_error = None
    with ThreadPoolExecutor(max_workers=PIPELINE_READ_WORKERS) as pool:
        while pending:
            batch, pending = pending[:PIPELINE_READ_WORKERS], pending[PIPELINE_READ_WORKERS:]
            results = [pool.submit(pipeline_failures, project, child, read) for child in batch]
            for future in results:
                try:
                    failed, children = future.result()
                except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
                    first_error = first_error or error
                    continue
                if failed:
                    return True
                for child in children:
                    if child in seen:
                        continue
                    if len(seen) == MAX_PIPELINES:
                        first_error = first_error or ValueError(
                            "Too many active GitLab child pipelines to verify"
                        )
                        break
                    seen.add(child)
                    pending.append(child)
    if first_error is not None:
        raise first_error
    return False


def check_eligible(item, user_id, api_json):
    """Return the verified live record for handoff, or False to skip it."""
    project, iid = positive_id(item.get("project_id")), positive_id(item.get("iid"))
    kind = item.get("kind")
    if kind not in ("issue", "incident", "merge_request"):
        raise ValueError("Unknown GitLab item kind")
    collection = "merge_requests" if kind == "merge_request" else "issues"
    try:
        live = api_json(f"projects/{project}/{collection}/{iid}")
    except subprocess.CalledProcessError as error:
        if gone(error):
            return False
        raise
    if not isinstance(live, dict) or not isinstance(live.get("web_url"), str) or not live.get("state"):
        raise ValueError("Incomplete GitLab work item")
    if live["web_url"] != item.get("web_url") or live["state"] != "opened":
        return False
    labels, assignees = live.get("labels"), live.get("assignees")
    if (not isinstance(labels, list) or not all(isinstance(s, str) for s in labels)
            or not isinstance(assignees, list) or not all(isinstance(a, dict) for a in assignees)):
        raise ValueError("Incomplete GitLab labels or assignments")
    if {"workflow::paused", "workflow::forbidden"}.intersection(labels):
        return False
    if user_id not in [positive_id(a.get("id")) for a in assignees]:
        return False
    if kind != "merge_request":
        return live

    if "head_pipeline" not in live:
        raise ValueError("GitLab head pipeline field is unavailable")
    pipeline = live["head_pipeline"]
    if pipeline is None:
        return live
    if not isinstance(pipeline, dict) or not isinstance(pipeline.get("status"), str) or not pipeline["status"]:
        raise ValueError("Incomplete GitLab head pipeline")
    if pipeline["status"] != "running" or not matches_head(pipeline, live.get("sha"), project, iid, api_json):
        return live

    return live if has_failures(pipeline, api_json) else False
