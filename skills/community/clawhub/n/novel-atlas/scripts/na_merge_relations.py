"""关系归并：重映射实体 id，按 (s, t, type) 去重。"""

from ..book import CONFIDENCE_OF, CONFIDENCE_RANK


def merge_relations(batches, id_map):
    """重映射 id，按 (s,t,type) 去重，weight 取最大。

    `confidence` 与 weight 方向相反：weight 取最大，confidence 取**最差**。
    同一对关系被两批各抽到一次、其中一次标了 low，合并结果就该是 low——
    否则低置信样本会在合并时被高置信那条吃掉，人工复核永远看不到它。
    """
    best = {}
    worst = {}
    for _, b in batches:
        for r in b.get("relations", []):
            s = id_map.get(r.get("s"), r.get("s"))
            t = id_map.get(r.get("t"), r.get("t"))
            if not s or not t or s == t:
                continue
            key = (s, t, r.get("type"))
            w = r.get("weight")
            w = 0.5 if not isinstance(w, (int, float)) else max(0.0, min(1.0, float(w)))
            rec = dict(r)
            rec["s"], rec["t"], rec["weight"] = s, t, w
            conf = CONFIDENCE_RANK.get(r.get("confidence"))
            if conf is not None:
                worst[key] = min(worst.get(key, conf), conf)
            if key not in best or w > best[key]["weight"]:
                best[key] = rec
    out = []
    for key, rec in best.items():
        if key in worst:
            rec["confidence"] = CONFIDENCE_OF[worst[key]]
        out.append(rec)
    return out
