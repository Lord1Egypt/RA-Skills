"""Print JSON with one record per line and no indentation.

Indented output spends most of its size on whitespace. Short values stay on one line, longer lists
and objects put each item on its own line, so the result is still valid JSON that tools can grep.
"""

import json

INLINE_LIMIT = 100
ROW_LIMIT = 600
LISTED_FILE_LIMIT = 20


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def render(value):
    text = compact(value)
    if len(text) <= INLINE_LIMIT or not isinstance(value, (list, dict)):
        return text
    if isinstance(value, list):
        rows = (compact(item) if isinstance(item, dict) and len(compact(item)) <= ROW_LIMIT else render(item)
                for item in value)
        return "[\n" + ",\n".join(rows) + "\n]"
    return "{\n" + ",\n".join(f"{json.dumps(key, ensure_ascii=False)}:{render(item)}"
                              for key, item in value.items()) + "\n}"


def summarize_files_read(result):
    """Past a short list of files, report counts per directory instead of repeating every path."""
    coverage = result.get("coverage") if isinstance(result, dict) else None
    files = coverage.get("files_read") if isinstance(coverage, dict) else None
    if not isinstance(files, list) or len(files) <= LISTED_FILE_LIMIT:
        return result
    folders = {}
    for name in files:
        folder = "/".join(name.split("/")[:-1][:3]) or "."
        folders[folder] = folders.get(folder, 0) + 1
    shortened = {key: value for key, value in coverage.items() if key != "files_read"}
    shortened["files_read_total"] = len(files)
    shortened["files_read_by_directory"] = dict(sorted(folders.items()))
    return {**result, "coverage": shortened}


def dump_json(value):
    return render(summarize_files_read(value))
