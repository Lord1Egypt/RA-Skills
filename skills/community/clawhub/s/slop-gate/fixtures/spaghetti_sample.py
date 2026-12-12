"""Sample spaghetti module for slop-gate AST complexity & nesting verification."""

from __future__ import annotations

from typing import Any, Dict, List


def sync_legacy_records(
    batches: List[Dict[str, Any]],
    db: Any,
    *,
    dry_run: bool = False,
    allow_archived: bool = False,
) -> int:
    """Deeply nested high-complexity function simulating Vibe-coded slop."""
    synced = 0
    for batch in batches:
        if batch.get("enabled") and not batch.get("paused"):
            for item in batch.get("items", []):
                if item.get("status") == "active" or (allow_archived and item.get("status") == "archived"):
                    try:
                        if item.get("email") and item.get("region") in ("us", "eu", "apac"):
                            for retry in range(3):
                                if not dry_run and (retry == 0 or item.get("force")):
                                    email = item["email"]
                                    if item.get("role") == "admin" or item.get("priority", 0) > 5:
                                        db.execute(f"SELECT * FROM users WHERE email = '{email}'")
                                        synced += 1
                                        break
                                    elif item.get("role") == "member":
                                        synced += 1
                                        break
                    except Exception:
                        pass
    return synced
