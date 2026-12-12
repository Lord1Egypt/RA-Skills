# -*- coding: utf-8 -*-
"""收藏架：开盒记录的 JSON 持久化。"""

from __future__ import annotations

import json
import os
import threading
import time


class Collection:
    """线程安全的本地收藏架（collection.json，append-only）。"""

    def __init__(self, path: str):
        self.path = path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.isfile(path):
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"items": []}, f, ensure_ascii=False)

    def add(self, record: dict) -> dict:
        record = dict(record)
        record.setdefault("collected_at", time.strftime("%Y-%m-%d %H:%M:%S"))
        with self._lock:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            data["items"].append(record)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        return record

    def items(self) -> list[dict]:
        with self._lock:
            with open(self.path, "r", encoding="utf-8") as f:
                return json.load(f)["items"]

    def summary(self) -> dict:
        items = self.items()
        by_rarity: dict[str, int] = {}
        for it in items:
            by_rarity[it.get("rarity", "?")] = by_rarity.get(it.get("rarity", "?"), 0) + 1
        return {"total": len(items), "by_rarity": by_rarity}
