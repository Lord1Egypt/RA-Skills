#!/usr/bin/env python3
"""Load a monolithic or channel-sharded yotta-resume question bank."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


METADATA_FIELDS = (
    "schema_version",
    "contract_version",
    "bank_version",
    "generated_at",
)


class QuestionBankError(ValueError):
    """Raised when a question bank cannot be loaded safely."""


def _read_object(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise QuestionBankError("题库文件不存在：" + str(path)) from error
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise QuestionBankError("题库文件无法读取：" + str(error)) from error
    if not isinstance(payload, dict):
        raise QuestionBankError("题库根节点必须是对象：" + str(path))
    return payload


def _resolve_shard_path(base: Path, rel_path: object) -> Path:
    if not isinstance(rel_path, str) or not rel_path.strip():
        raise QuestionBankError("题库分片 path 必须是非空字符串")
    rel = Path(rel_path)
    if rel.is_absolute() or ".." in rel.parts:
        raise QuestionBankError("题库分片路径越界：" + rel_path)
    root = base.resolve()
    target = (base / rel).resolve()
    try:
        target.relative_to(root)
    except ValueError as error:
        raise QuestionBankError("题库分片路径越界：" + rel_path) from error
    return target


def load_question_bank(path: object) -> dict[str, Any]:
    """Load either the monolithic bank or a sharded channel index."""
    main_path = Path(path)
    main = _read_object(main_path)
    questions = main.get("questions")
    shards = main.get("shards")
    if isinstance(questions, list) and shards is None:
        return main
    if shards is None:
        raise QuestionBankError("题库必须包含 questions 或 shards")
    if not isinstance(shards, list) or not shards:
        raise QuestionBankError("题库 shards 必须是非空数组")
    if isinstance(questions, list) and questions:
        raise QuestionBankError("题库不能同时包含非空 questions 和 shards")

    merged: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_prompts: set[str] = set()
    seen_families: set[str] = set()
    family_count = 0
    for entry in shards:
        if not isinstance(entry, dict):
            raise QuestionBankError("题库分片条目必须是对象")
        shard_path = _resolve_shard_path(main_path.parent, entry.get("path"))
        shard = _read_object(shard_path)
        for field in METADATA_FIELDS:
            if shard.get(field) != main.get(field):
                raise QuestionBankError(
                    "题库分片元数据不一致：{} / {}".format(entry.get("path"), field)
                )
        expected_family = entry.get("role_family")
        if not isinstance(expected_family, str) or not expected_family:
            raise QuestionBankError("题库分片 role_family 必须是非空字符串")
        if expected_family in seen_families:
            raise QuestionBankError("题库分片岗位族重复：" + expected_family)
        seen_families.add(expected_family)
        if shard.get("role_family") != expected_family:
            raise QuestionBankError(
                "题库分片 role_family 不一致：" + str(entry.get("path"))
            )
        shard_questions = shard.get("questions")
        if not isinstance(shard_questions, list):
            raise QuestionBankError(
                "题库分片 questions 必须是数组：" + str(entry.get("path"))
            )
        expected_count = entry.get("question_count")
        if expected_count != len(shard_questions):
            raise QuestionBankError(
                "题库分片题目数不一致：" + str(entry.get("path"))
            )
        family_count += 1
        for question in shard_questions:
            if not isinstance(question, dict):
                raise QuestionBankError("题库分片题目必须是对象")
            question_id = question.get("question_id")
            prompt = question.get("prompt")
            if not isinstance(question_id, str) or not question_id:
                raise QuestionBankError("题库分片题目缺少 question_id")
            if question_id in seen_ids:
                raise QuestionBankError("题库分片题目 ID 重复：" + question_id)
            if not isinstance(prompt, str) or not prompt.strip():
                raise QuestionBankError("题库分片题目缺少 prompt：" + question_id)
            if question.get("role_family") != expected_family:
                raise QuestionBankError(
                    "题库题目 role_family 与分片不一致：" + question_id
                )
            if prompt in seen_prompts:
                raise QuestionBankError("题库分片题干重复：" + question_id)
            seen_ids.add(question_id)
            seen_prompts.add(prompt)
            merged.append(question)

    total_questions = main.get("total_questions")
    if total_questions != len(merged):
        raise QuestionBankError("题库总题数不一致")
    expected_family_count = main.get("role_family_count")
    if expected_family_count != family_count:
        raise QuestionBankError("题库岗位族数量不一致")
    result = {field: main.get(field) for field in METADATA_FIELDS}
    result["questions"] = merged
    return result
