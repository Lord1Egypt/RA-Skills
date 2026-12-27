"""MaxKB v3 can import or preview temporary file IDs without re-uploading."""

from client import FILE_ROUTES, Plan, SkillError


def documents(client, job, dry_run):
    method, suffix = FILE_ROUTES[("document", job.action)]
    uploads = [Plan("POST", "/oss/file", files=(path,)) for path in job.files]
    if dry_run:
        final = Plan(method, job.root + suffix, job.options)
        return [client.describe(step) for step in uploads] + [
            {**client.describe(final), "file_id_list_from": "uploads"}
        ]
    ids = []
    try:
        for upload in uploads:
            ids.append(client.execute(upload)["file_id"])
        if len(set(ids)) != len(ids):
            raise SkillError("Upload returned duplicate file IDs. Nothing was imported.")
        return client.execute(Plan(method, job.root + suffix, {"file_id_list": ids, **job.options}))
    except (SkillError, OSError) as exc:
        if not ids:
            raise
        raise SkillError(
            f"{exc} Uploaded file IDs: {', '.join(ids)}. Check the target before retrying. Do not re-upload these files."
        ) from exc
