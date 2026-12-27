"""Conversions shared by the two MaxKB document APIs."""

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from client import Plan, SkillError


@dataclass
class LocalDocuments:
    root: str
    action: str
    files: tuple[Path, ...]
    options: dict


def batch_plan(root, preview, version):
    """Translate the server's split output as the MaxKB document editor does."""
    if not isinstance(preview, list) or not preview:
        raise SkillError("No split documents returned. Nothing was imported.")
    documents = []
    for item in preview:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip():
            raise SkillError("Split document has no valid name. Nothing was imported.")
        paragraphs = item.get("content")
        if not isinstance(paragraphs, list) or not paragraphs:
            raise SkillError("Missing or empty split paragraphs. Check the file before importing.")
        if not all(isinstance(p, dict) and isinstance(p.get("content"), str) for p in paragraphs):
            raise SkillError("Invalid split paragraphs. Nothing was imported.")
        if not any(p["content"].strip() for p in paragraphs):
            raise SkillError("Split returned no text. Nothing was imported.")
        doc = {"name": item["name"], "paragraphs": paragraphs}
        strategy = item.get("doc_strategy")
        if strategy is not None:
            if version != "v3" or not isinstance(strategy, dict):
                raise SkillError("Unexpected doc_strategy in split response. Nothing was imported.")
            doc["doc_strategy"] = strategy
        source = item.get("source_file_id")
        if source is not None:
            try:
                doc["source_file_id"] = str(UUID(source))
            except (ValueError, AttributeError, TypeError) as exc:
                raise SkillError("Invalid source_file_id in split response") from exc
        documents.append(doc)
    return Plan("PUT", root + "/document/batch_create", documents, requires_version=version)
