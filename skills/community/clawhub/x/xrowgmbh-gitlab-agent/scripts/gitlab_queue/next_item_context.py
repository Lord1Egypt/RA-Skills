"""Small, read-only handoff for one eligible item; links are context, not assignments."""

import subprocess
from concurrent.futures import ThreadPoolExecutor

from .next_item_eligibility import positive_id


MAX_RELATED = 10
MAX_MR_PIPELINES = 2
MAX_DESCRIPTION = 2400
READ_ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)


def fields(record, *keys):
    return {key: record[key] for key in keys if key in record}


def head_pipeline(record):
    if "head_pipeline" not in record:
        raise ValueError("Missing pipeline field")
    pipeline = record["head_pipeline"]
    if pipeline is None:
        return None
    if not isinstance(pipeline, dict) or not isinstance(pipeline.get("status"), str) or not pipeline["status"]:
        raise ValueError("Invalid pipeline")
    return fields(pipeline, "project_id", "id", "status", "source", "sha", "ref", "web_url")


def related_pipeline(read, project, row):
    try:
        iid = positive_id(row.get("iid"))
        if "head_pipeline" not in row:
            row = read(f"projects/{project}/merge_requests/{iid}")
            if not isinstance(row, dict) or row.get("iid") != iid or row.get("project_id") != project:
                raise ValueError("Invalid related merge request")
        return {"head_pipeline": head_pipeline(row)}
    except READ_ERRORS:
        return {"head_pipeline_unavailable": True}


def relations(read, endpoint, pipeline_project=None):
    # Some GitLab versions don't paginate these endpoints. Bound the handoff
    # even when the server ignores per_page. Never follow a returned URL.
    rows = read(f"{endpoint}?per_page={MAX_RELATED + 1}")
    if not isinstance(rows, list):
        raise ValueError("Invalid relation list")
    result = []
    for row in rows[:MAX_RELATED]:
        if not isinstance(row, dict) or not isinstance(row.get("title"), str):
            raise ValueError("Invalid relation")
        # External issue trackers may expose just an ID and a title.
        result.append(fields(row, "id", "project_id", "iid", "title", "state",
                             "web_url", "link_type", "draft", "detailed_merge_status"))
    if pipeline_project is not None:
        pending = []
        with ThreadPoolExecutor(max_workers=MAX_MR_PIPELINES) as pool:
            for summary, row in zip(result, rows):
                if row.get("state") != "opened":
                    summary["head_pipeline_omitted"] = "not_open"
                elif type(row.get("project_id")) is not int or row["project_id"] != pipeline_project:
                    summary["head_pipeline_omitted"] = "outside_project"
                elif len(pending) >= MAX_MR_PIPELINES:
                    summary["head_pipeline_omitted"] = "limit"
                else:
                    pending.append((summary, pool.submit(related_pipeline, read, pipeline_project, row)))
            for summary, future in pending:
                summary.update(future.result())
    return result, len(rows) > MAX_RELATED


def item_details(live, mr, context, unavailable, truncated):
    description = live.get("description")
    if isinstance(description, str):
        context["description"] = description[:MAX_DESCRIPTION]
        if len(description) > MAX_DESCRIPTION:
            truncated.append("description")
    if not mr:
        context.update(fields(live, "issue_type", "due_date", "severity"))
        return

    context.update(fields(live, "source_project_id", "source_branch", "target_project_id",
                          "target_branch", "sha", "draft", "detailed_merge_status",
                          "blocking_discussions_resolved"))
    reviewers = live.get("reviewers")
    if isinstance(reviewers, list) and all(
        isinstance(r, dict) and isinstance(r.get("username"), str) for r in reviewers
    ):
        context["reviewers"] = [r["username"] for r in reviewers]
    else:
        unavailable.append("reviewers")

    try:
        context["head_pipeline"] = head_pipeline(live)
    except ValueError:
        unavailable.append("head_pipeline")


def refresh_summary(item, live):
    result = dict(item)
    if isinstance(live.get("title"), str):
        result["title"] = live["title"]
    if isinstance(live.get("labels"), list) and all(isinstance(s, str) for s in live["labels"]):
        result["labels"] = live["labels"]
    assignees = live.get("assignees")
    if isinstance(assignees, list) and all(
        isinstance(a, dict) and isinstance(a.get("username"), str) for a in assignees
    ):
        result["assignees"] = [a["username"] for a in assignees]
    # The timestamp and note count form one activity cursor; never mix snapshots.
    updated, count = live.get("updated_at"), live.get("user_notes_count")
    if isinstance(updated, str) and updated and type(count) is int and count >= 0:
        result.update(updated_at=updated, activity_cursor={"updated_at": updated, "user_notes_count": count})
    return result


def enrich(item, live=None, *, read=None):
    """Reuse the selector's live object. Missing optional context never drops the item."""
    if item is None:
        return None
    if read is None:
        from .active_items import api_json as read

    project, iid = positive_id(item.get("project_id")), positive_id(item.get("iid"))
    mr = item["kind"] == "merge_request"
    collection = "merge_requests" if mr else "issues"
    endpoint = f"projects/{project}/{collection}/{iid}"
    context, unavailable, truncated = {}, [], []
    try:
        if live is None:
            live = read(endpoint)
        if not isinstance(live, dict) or not live or live.get("web_url") != item["web_url"]:
            raise ValueError("Invalid GitLab work item")
        item = refresh_summary(item, live)
        item_details(live, mr, context, unavailable, truncated)
    except READ_ERRORS:
        unavailable.append("details")

    paths = (("related_issues", "related_issues"), ("closing_issues", "closes_issues")) if mr else (
        ("linked_issues", "links"), ("related_merge_requests", "related_merge_requests"))
    with ThreadPoolExecutor(max_workers=2) as pool:
        reads = [(key, pool.submit(relations, read, f"{endpoint}/{path}",
                                   project if key == "related_merge_requests" else None))
                 for key, path in paths]
        for key, future in reads:
            try:
                context[key], more = future.result()
                if more:
                    truncated.append(key)
            except READ_ERRORS:
                # A permission error, timeout, etc. is not proof of no links.
                unavailable.append(key)
    if unavailable:
        context["unavailable"] = unavailable
    if truncated:
        context["truncated"] = truncated
    return {**item, "context": context}
