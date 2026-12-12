from __future__ import annotations

import json
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILL_MD = SKILL_DIR / "SKILL.md"
SKILL_CARD = SKILL_DIR / "skill-card.md"
TEST_PROMPTS = SKILL_DIR / "test-prompts.json"


def test_skill_md_frontmatter_and_security_contract() -> None:
    text = SKILL_MD.read_text(encoding="utf-8")

    # Core identity, gateway restart disclosure, & metadata scope
    assert "name: openclaw-skill-manager" in text
    assert "version: 2026.12.9-1" in text
    assert "optionally restart the OpenClaw Gateway after separate user confirmation" in text
    assert "Never install from URLs, archives, local directories, unpinned names, or `--all`." in text
    assert "metadata:" in text
    assert "quarantineStrategy: mktemp-ephemeral-dir" in text
    assert "backupDir: ~/.openclaw-skill-backups" in text
    assert "## Scope, Security Boundaries & Risks" in text

    # No personal paths, no direct active-dir update, no ~/.openclaw mkdir, no local-dir install exception
    assert "/Users/liber" not in text
    assert "~/openclaw/skills" not in text
    assert "curl " not in text
    assert "| tar" not in text
    assert ".backup.*" not in text
    assert "mkdir -p ~/.openclaw" not in text
    assert "本地目录安装仅接受" not in text
    assert "clawhub --workdir \"<space-parent-dir>\" --dir \"<space-skills-dirname>\" update" not in text

    # Unified quarantine staging for both install and update + external rollback backup
    assert 'quarantine_dir="$(mktemp -d -t openclaw-skill-quarantine-XXXXXX)"' in text
    assert 'quarantine_dir="$(mktemp -d -t openclaw-skill-update-XXXXXX)"' in text
    assert 'backup_dir="$HOME/.openclaw-skill-backups/' in text
    assert "clawhub inspect @<owner>/<slug> --version <exact-version> --files" in text
    assert "clawhub inspect @<owner>/<slug> --version <exact-version> --file SKILL.md" in text
    assert "clawhub skill verify <slug> --version <exact-version>" in text

    # Preserves source language in listing output (no forced locale)
    assert "保留 CLI 输出 `Description` 的原文语言" in text


def test_skill_card_aligned_with_release() -> None:
    card = SKILL_CARD.read_text(encoding="utf-8")
    assert "2026.12.9-1" in card
    assert "mktemp -d" in card
    assert "~/.openclaw-skill-backups/" in card
    assert "optionally restart the OpenClaw Gateway" in card


def test_prompts_json_valid_and_explicitly_named() -> None:
    data = json.loads(TEST_PROMPTS.read_text(encoding="utf-8"))
    prompts = data.get("test_prompts")
    assert isinstance(prompts, list) and len(prompts) >= 5
    for item in prompts:
        assert "openclaw-skill-manager" in item["prompt"]
        assert "/Users/liber" not in item["prompt"]
