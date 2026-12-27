"""MaxKB v2 accepts multipart source files, then a batch of parsed documents."""

from client import IMAGE_EXTENSIONS, Plan, SkillError

from . import batch_plan


def unsupported_reason(plan):
    # The v2 list view silently ignores resource_type, returning ordinary documents.
    body = plan.payload if isinstance(plan.payload, dict) else {}
    if (
        plan.query.get("resource_type") == "image"
        or "/document/image/" in plan.path
        or "image_list" in body
        or any(p.suffix.lower() in IMAGE_EXTENSIONS for p in plan.files)
    ):
        return "MaxKB v2 不支持独立图片管理和以图搜图，请使用 v3。"
    if "doc_strategy" in body:
        return "MaxKB v2 不支持 doc_strategy，不能忽略策略继续写入。"
    if "file_id_list" in body:
        return "MaxKB v2 文档分段和导入需要本地文件。请使用 document split --file PATH 或 document import --file PATH。"


def validate(plan):
    reason = unsupported_reason(plan)
    if reason:
        raise SkillError(reason)


def documents(client, job, dry_run):
    split = Plan("POST", job.root + "/document/split", job.options, files=job.files)
    if dry_run:
        steps = [client.describe(split)]
        if job.action == "import":
            steps.append({**client.describe(Plan("PUT", job.root + "/document/batch_create")), "body_from": "split"})
        return steps
    preview = client.execute(split)
    if job.action == "split":
        return preview
    return client.execute(batch_plan(job.root, preview, "v2"))
