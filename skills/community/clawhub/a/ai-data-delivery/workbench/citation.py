"""Resolve an exact authorized citation in the current extraction."""
from workbench.semantic_package import PackageError


def check_object(value, path, allowed=None):
    if not isinstance(value, dict):
        raise ValueError(f"{path} must be an object / 请使用 JSON 对象")
    if allowed is not None and set(value) - allowed:
        raise ValueError(f"{path}: unknown keys / 不支持的字段 {sorted(set(value) - allowed)}")
    return value


def text(value, path):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{path} requires text / 需要非空文字")
    return value


def locate(name, spec, sources):
    """Only match an exact passage in one fragment of the current extraction."""
    path = f"evidence.{name}"
    manual = check_object(spec, path).get("type") == "manual"
    check_object(spec, path, {"type", "actor", "quote"} if manual else {"source", "source_id", "fragment_id", "quote"})
    quote = text(spec.get("quote"), path + ".quote")
    if manual:
        text(spec.get("actor"), path + ".actor")
        return spec.copy()
    if ("source" in spec) == ("source_id" in spec):
        raise ValueError(f"{path}: choose source (filename) or source_id / 用文件名或来源 ID 定位，二选一")
    key = "source_id" if "source_id" in spec else "source"
    locator = text(spec[key], path + "." + key)
    candidates = [s for s in sources if s["id" if key == "source_id" else "name"] == locator]
    if len(candidates) != 1:
        raise PackageError("SOURCE_SELECTION", f"{path} / {locator}: {len(candidates)} sources. "
                           "Choose source_id from state --summary / 请按范围核对来源并使用 source_id",
                           candidates=[{k: s.get(k) for k in ("id", "domain", "scope")} for s in candidates[:10]])
    source = candidates[0]
    revision = next(r for r in source["revisions"] if r["revision"] == source["current_revision"])
    selected = text(spec["fragment_id"], path + ".fragment_id") if "fragment_id" in spec else None
    fragments = [f for f in revision["parsed"].get("fragments", [])
                 if (not selected or f["id"] == selected) and quote in f["text"]]
    if len(fragments) != 1 or fragments[0]["text"].count(quote) != 1:
        raise PackageError("QUOTE_SELECTION", f"{path} / {locator}: {len(fragments)} matching fragments. "
                           "Use a unique exact quote or fragment_id / 请核对当前原文，延长引文或指定 fragment_id",
                           source_id=source["id"], revision=revision["revision"],
                           fragment_ids=[f["id"] for f in fragments[:10]])
    return {"source_id": source["id"], "revision": revision["revision"], "fragment_id": fragments[0]["id"],
            **({"extraction_id": revision["current_extraction"]} if revision.get("current_extraction") else {}),
            "quote": quote}
