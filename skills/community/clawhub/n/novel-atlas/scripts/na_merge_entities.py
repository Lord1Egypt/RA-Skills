"""实体归并：正名归并、别名 union-find、阵营修正与归并审计。"""

from collections import Counter
from datetime import datetime, timezone

from ..names import (
    GENERIC_ALIASES,
    GENERIC_ALIAS_RE,
    GENERIC_NAME_RE,
    is_generic_alias,
    norm,
)


def _new_record(e, source=""):
    rec = dict(e)
    rec.setdefault("parent", None)
    rec.setdefault("attrs", {})
    rec.setdefault("power_history", [])
    rec.setdefault("aliases", [])
    rec.setdefault("_freq", 0)
    rec["_groups"] = Counter([e.get("group") or "其他"])
    rec["_last_group"] = (e.get("group") or "").strip() or None
    if rec["_last_group"] == "其他":
        rec["_last_group"] = None
    rec["_ids"] = {e.get("id")} - {None}
    rec["_sources"] = {source} - {""}
    return rec


def _absorb(cur, e, source=""):
    """把 e 的信息补进 cur（保留更全的那份）。"""
    if len(e.get("desc") or "") > len(cur.get("desc") or ""):
        cur["desc"] = e["desc"]
    cur["aliases"] = list(dict.fromkeys(
        (cur.get("aliases") or []) + (e.get("aliases") or [])))
    fc = e.get("first_ch")
    if isinstance(fc, int) and (cur.get("first_ch") is None or fc < cur["first_ch"]):
        cur["first_ch"] = fc
    # last_ch：只要后续批次仍认为“未退场”（null），就清掉早批次的误判退场章
    if e.get("last_ch") is None:
        cur["last_ch"] = None
    elif cur.get("last_ch") is not None:
        cur["last_ch"] = max(cur["last_ch"], e["last_ch"])
    else:
        cur["last_ch"] = e["last_ch"]
    lc = e.get("last_ch")
    if isinstance(lc, int) and (cur.get("last_ch") is None or lc > cur["last_ch"]):
        cur["last_ch"] = lc
    if e.get("attrs"):
        cur.setdefault("attrs", {}).update(e["attrs"])
    for p in (e.get("power_history") or []):
        if isinstance(p.get("ch"), int) and p not in cur.setdefault("power_history", []):
            cur["power_history"].append(p)
    if e.get("parent") and not cur.get("parent"):
        cur["parent"] = e["parent"]
    cur.setdefault("_groups", Counter())[e.get("group") or "其他"] += 1
    _g = (e.get("group") or "").strip()
    if _g and _g != "其他":
        # 后出现的批次更接近「当前所属」；_absorb 按批次顺序调用。
        cur["_last_group"] = _g
    cur["_freq"] = cur.get("_freq", 0) + e.get("_freq", 0)
    cur.setdefault("_ids", set()).update({e.get("id")} - {None})
    cur.setdefault("_sources", set()).update(e.get("_sources") or set())
    cur.setdefault("_sources", set()).update({source} - {""})


def _looks_like_alias_bucket(rec, owner_name):
    """目标记录只是"别名桶"、还是另有独立记载的人物？

    别名恰好等于别人正名时，两种可能：同一人（主角绰号 = 外人眼中的主角），
    或两个人（杜东、紫灵仙子）。宁可少并，不可错并，因此：
    - 目标没有独立简介 → 视为别名桶，沿用旧的自动并簇；
    - 目标简介里点名了 owner → "别人眼中的 X"这类，仍按别名桶处理；
    - 其余一律当独立人物，交给 merge_overrides.json 的 merge 白名单裁决。
    """
    desc = norm(rec.get("desc") or "")
    if not desc:
        return True
    own = norm(owner_name or "")
    return bool(own) and own in desc


def merge_entities(batches, overrides=None):
    """按 (正名, 类型) 归并，再按别名做第二级归并。返回 (entities, id_map, merge_log)。

    `overrides` 来自 merge_overrides.json：
      merge     [[id, id], ...]      强制并簇
      split     {id: [id, ...]}      阻止这两组 id 并簇
      canonical {cluster_id: id}     指定簇的主记录
    """
    overrides = overrides or {}
    pool, index = [], {}
    name_merges = []
    for source, b in batches:
        hints = set()
        for r in b.get("relations", []):
            hints.add(r.get("s"))
            hints.add(r.get("t"))
        summary_hits = Counter()
        for ch in b.get("chapters", []):
            text = ch.get("summary") or ""
            for e in b.get("entities", []):
                for n in [e.get("name")] + list(e.get("aliases") or []):
                    if n and len(n) >= 2 and n in text:
                        summary_hits[e.get("id")] += 1
        for e in b.get("entities", []):
            name = norm(e.get("name", ""))
            if not name:
                continue
            e = dict(e)
            e["_freq"] = summary_hits.get(e.get("id"), 0) + (1 if e.get("id") in hints else 0)
            key = (name, e.get("type") or "character")
            if key in index:
                cur = pool[index[key]]
                if GENERIC_NAME_RE.match(name) and (e.get("group") or "") != (cur.get("group") or ""):
                    pool.append(_new_record(e, source))       # 同名的“李氏”分属两府，各留各的
                    index[key] = len(pool) - 1
                    continue
                name_merges.append({
                    "name": e.get("name"), "type": e.get("type"),
                    "kept_id": cur.get("id"), "merged_id": e.get("id"),
                    "source": source
                })
                _absorb(cur, e, source)
            else:
                index[key] = len(pool)
                pool.append(_new_record(e, source))

    # ---- 第二级：别名归并（union-find）----
    parent = list(range(len(pool)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    split = {}
    for one, others in (overrides.get("split") or {}).items():
        split.setdefault(one, set()).update(others)
        for other in others:
            split.setdefault(other, set()).add(one)

    id_to_idx = {}
    for i, e in enumerate(pool):
        for ident in (e.get("id"), *(e.get("_ids") or set())):
            if ident:
                id_to_idx[ident] = i

    # 同一批次里同时出场的两个 id 一定是两个人：别名并簇若把这两个簇连起来，
    # 说明这个别名在两人之间共用（父子同姓、同门同称谓……），宁可少并。
    cluster_sources = [set(e.get("_sources") or set()) for e in pool]
    cooccur_blocks = 0

    def union(a, b, force=False, allow_cooccur=False):
        nonlocal cooccur_blocks
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        ids_a = set(pool[ra].get("_ids") or set()) | {pool[ra].get("id")}
        ids_b = set(pool[rb].get("_ids") or set()) | {pool[rb].get("id")}
        if any(x in split.get(y, set()) or y in split.get(x, set())
               for x in ids_a for y in ids_b):
            return False
        if not (force or allow_cooccur) and cluster_sources[ra] & cluster_sources[rb]:
            cooccur_blocks += 1
            return False
        root = min(ra, rb)
        parent[max(ra, rb)] = root
        cluster_sources[root] = cluster_sources[ra] | cluster_sources[rb]
        return True

    for pair in overrides.get("merge") or []:
        if len(pair) == 2 and pair[0] in id_to_idx and pair[1] in id_to_idx:
            union(id_to_idx[pair[0]], id_to_idx[pair[1]], force=True)

    name_to_idx = {}
    for i, e in enumerate(pool):
        name_to_idx.setdefault(norm(e.get("name", "")), i)

    alias_owner = {}   # 别名 → {可能指向的实体下标}
    for i, e in enumerate(pool):
        for a in e.get("aliases") or []:
            an = norm(a)
            if is_generic_alias(an):
                continue
            alias_owner.setdefault(an, set()).add(i)

    merged_alias = 0
    alias_merges = []
    alias_conflicts = []
    for an, owners in alias_owner.items():
        target = name_to_idx.get(an)
        # 别名↔别名：共用一个（非通用）别名的实体直接并簇。
        members = sorted(owners)
        if len(members) > 1:
            for other in members[1:]:
                if union(members[0], other):
                    alias_merges.append({
                        "alias": an,
                        "merged_name": pool[other].get("name"),
                        "merged_id": pool[other].get("id"),
                        "target_name": pool[members[0]].get("name"),
                        "target_id": pool[members[0]].get("id"),
                    })
                    merged_alias += 1
        if target is None or target in members:
            continue
        # 别名恰好是另一个实体的正名：可能是绰号桶（主角绰号=外人眼中的主角），
        # 也可能是另一个人（杜东、紫灵仙子）。只有"对方没有独立记载"时才按
        # 别名桶并簇；否则只记冲突，等 merge_overrides.json 的 merge 白名单确认。
        owner_id = pool[members[0]].get("id")
        target_id = pool[target].get("id")
        if not _looks_like_alias_bucket(pool[target], pool[members[0]].get("name")):
            allowed = any(
                (pair[0] in (owner_id, target_id) and pair[1] in (owner_id, target_id))
                for pair in (overrides.get("merge") or []) if len(pair) == 2
            )
            if not allowed:
                alias_conflicts.append({
                    "alias": an,
                    "owner_id": owner_id,
                    "owner_name": pool[members[0]].get("name"),
                    "owner_first_ch": pool[members[0]].get("first_ch"),
                    "target_id": target_id,
                    "target_name": pool[target].get("name"),
                    "target_first_ch": pool[target].get("first_ch"),
                })
                continue
        if union(members[0], target, allow_cooccur=True):
            alias_merges.append({
                "alias": an,
                "merged_name": pool[members[0]].get("name"),
                "merged_id": pool[members[0]].get("id"),
                "target_name": pool[target].get("name"),
                "target_id": pool[target].get("id"),
            })
            merged_alias += 1

    # ---- 按簇合并 ----
    clusters = {}
    for i in range(len(pool)):
        clusters.setdefault(find(i), []).append(i)

    # split 是「别把这两个并在一起」，但它拦不住构建阶段的同名合并，也可能被
    # 间接路径绕开。这里按最终分簇复查一遍：还在一起就明确报出来，别让用户
    # 以为改完 overrides 就生效了（同名只能改名/加限定，共享别名要先删一侧）。
    split_failed = []
    for one, others in (overrides.get("split") or {}).items():
        i = id_to_idx.get(one)
        if i is None:
            continue
        for other in others:
            j = id_to_idx.get(other)
            if j is None or find(i) != find(j):
                continue
            same_name = norm(pool[i].get("name")) == norm(pool[j].get("name"))
            split_failed.append({
                "pair": [one, other],
                "name": pool[i].get("name"),
                "reason": "same_name" if same_name else "indirect_merge",
            })

    # 一个实体只该有一套当前修为。别名并簇后同一个簇里出现两个不同修为值，
    # 要么是跨批次的正常进阶（以时间线为准），要么是把两个人并成了一条。
    realm_conflicts = []

    canonical_overrides = overrides.get("canonical") or {}
    out, id_map, clusters_log = [], {}, []
    for root, members in sorted(clusters.items(), key=lambda kv: min(kv[1])):
        members = sorted(members)
        # 先记下各成员自己的修为值：_absorb 会就地改 head 的 attrs（浅拷贝），
        # 之后再从 pool 读就拿不到原值了。
        realm_vals = {}
        if len(members) > 1:
            for m in members:
                rv = ((pool[m].get("attrs") or {}).get("修为") or "").strip()
                if rv:
                    realm_vals.setdefault(norm(rv), set()).add(pool[m].get("name"))
        # 主记录：出现频次 > 首现章早 > 批次靠前；merge_overrides.json 可覆盖。
        def rank(i):
            rec = pool[i]
            fc = rec.get("first_ch")
            return (-rec.get("_freq", 0), fc if isinstance(fc, int) else 10 ** 9, i)
        head_i = min(members, key=rank)
        for cluster_id, wanted in canonical_overrides.items():
            cluster_ids = {pool[m].get("id") for m in members}
            cluster_ids |= {x for m in members for x in (pool[m].get("_ids") or set())}
            if cluster_id in cluster_ids or wanted in cluster_ids:
                hit = next((m for m in members if pool[m].get("id") == wanted), None)
                if hit is not None:
                    head_i = hit
        head = dict(pool[head_i])
        head["_freq"] = sum(pool[m].get("_freq", 0) for m in members)
        head["_groups"] = Counter()
        head["_ids"] = set()
        head["_sources"] = set()
        for i in members:
            rec = pool[i]
            head["_groups"].update(rec.get("_groups") or Counter())
            head["_ids"].update(rec.get("_ids") or set())
            head["_sources"].update(rec.get("_sources") or set())
            if i != head_i:
                # _absorb 只补字段，不覆盖主记录身份；频率在最后统一回写。
                _absorb(head, rec, "")
        # group 表示「当前所属」：后出现的批次更接近最新状态。只看正名相同的
        # 主条，避免被并进来的别名实体（如「韩家老祖」的 group=韩家）带偏；
        # 都没有时退回频次最高（角色早期阵营往往出现次数最多）。
        # group 表示「当前所属」：取主记录在构建阶段累计到的最后一次 group，
        # 避免被并进来的别名实体（如「韩家老祖」的 group=韩家）覆盖；
        # 都没有时退回频次最高（角色早期阵营往往出现次数最多）。
        head["group"] = pool[head_i].get("_last_group") \
            or head["_groups"].most_common(1)[0][0]
        head.pop("_last_group", None)
        # 被合并掉的正名也要能搜到：全部成员正名 + 别名一起进 aliases。
        all_names = [pool[m].get("name") for m in members]
        all_names += [a for m in members for a in (pool[m].get("aliases") or [])]
        head["aliases"] = [a for a in dict.fromkeys(
            x for x in all_names if x and norm(x) != norm(head["name"]))]
        head["power_history"] = sorted(
            [p for p in head.get("power_history", []) if isinstance(p.get("ch"), int)],
            key=lambda x: x["ch"])
        ids = set(head.pop("_ids", set()))
        head.pop("_groups", None)
        head.pop("_freq", None)
        sources = sorted(head.pop("_sources", set()))
        # 全局 id 唯一：主记录沿用最早那批的 id，冲突时加后缀
        base = head.get("id") or f"e_{len(out) + 1:03d}"
        final, n = base, 2
        while any(x["id"] == final for x in out):
            final = f"{base}_{n}"
            n += 1
        head["id"] = final
        for old in ids:
            id_map[old] = final
        id_map.setdefault(base, final)
        if len(members) > 1:
            if len(realm_vals) > 1:
                realm_conflicts.append({
                    "final_id": final,
                    "name": head.get("name"),
                    "values": [
                        {"realm": v, "names": sorted(ns)}
                        for v, ns in realm_vals.items()
                    ],
                })
            clusters_log.append({
                "final_id": final,
                "name": head.get("name"),
                "type": head.get("type"),
                "group": head.get("group"),
                "merged_ids": sorted(ids),
                "sources": sources,
                "members": [
                    {
                        "id": pool[m].get("id"),
                        "name": pool[m].get("name"),
                        "aliases": pool[m].get("aliases") or [],
                    } for m in members
                ],
            })
        out.append(head)

    if merged_alias:
        print(f"  别名归并 {merged_alias} 组（同一实体在不同批次用了不同名字）")
    if alias_conflicts:
        print(f"  别名跨实体冲突 {len(alias_conflicts)} 处（别名是别人的正名，未并簇；"
              f"确属同一人请写进 merge_overrides.json 的 merge 白名单）")
        for c in alias_conflicts[:5]:
            print(f"    {c['owner_name']}({c['owner_id']}) 的别名「{c['alias']}」"
                  f"= {c['target_name']}({c['target_id']}) 的正名")
    if split_failed:
        print(f"  split 未生效 {len(split_failed)} 组（仍在同一个实体里）：")
        for f in split_failed[:5]:
            why = ("正名相同，构建阶段已合并，只能改名或用限定名区分"
                   if f["reason"] == "same_name"
                   else "经其他别名间接并簇，先删掉一侧共享的别名再重跑")
            print(f"    {f['pair'][0]} ↔ {f['pair'][1]}（{f['name']}）：{why}")
    if realm_conflicts:
        print(f"  同一实体并存多个修为值 {len(realm_conflicts)} 处"
              f"（可能是跨批次进阶，也可能是误并；误并请改批次别名或写 split）：")
        for c in realm_conflicts[:5]:
            vals = " / ".join(f"{x['realm']}（{'、'.join(x['names'])}）"
                              for x in c["values"])
            print(f"    {c['name']}：{vals}")
    merge_log = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "batch_count": len(batches),
        "summary": {
            "input_entities": sum(len(b.get("entities", [])) for _, b in batches),
            "output_entities": len(out),
            "merged_clusters": len(clusters_log),
            "name_merges": len(name_merges),
            "alias_merges": len(alias_merges),
            "alias_name_conflicts": len(alias_conflicts),
            "split_ineffective": len(split_failed),
            "realm_conflicts": len(realm_conflicts),
            "cooccurrence_blocks": cooccur_blocks,
        },
        "clusters": clusters_log,
        "name_merges": name_merges,
        "alias_merges": alias_merges,
        "alias_conflicts": alias_conflicts,
        "split_failures": split_failed,
        "realm_conflicts": realm_conflicts,
    }
    return out, id_map, merge_log


def normalize_groups(ents):
    """修正 group：分批抽取时模型容易把"所属人物"当成"阵营"填。

    规则：
    1. group 等于某个角色名 → 说明误填了人名，改为该角色自己的 group 或"其他"
    2. "无"/"不明"/空 → "其他"
    3. 阵营数超过 8 个时，只保留成员数最多的 8 个，其余并入"其他"；
       但本身有 org 实体（门派/家族/帮会）的阵营一律保留——长篇里 40+ 门派
       若被这条上限吞成"其他"，势力视图会失效
    """
    by_name = {norm(e["name"]): e for e in ents}
    person_names = {norm(e["name"]) for e in ents if e.get("type") == "character"}

    for e in ents:
        g = (e.get("group") or "").strip()
        if not g or g in ("无", "不明", "未知", "—", "-"):
            e["group"] = "其他"
            continue
        if norm(g) in person_names and norm(g) != norm(e["name"]):
            owner = by_name.get(norm(g))
            og = (owner.get("group") or "").strip() if owner else ""
            e["group"] = og if og and norm(og) not in person_names and og not in ("无", "不明") else "其他"

    counts = Counter(e["group"] for e in ents)
    org_names = {norm(e["name"]) for e in ents if e.get("type") == "org"}
    mains = {g for g, _ in counts.most_common(8)}
    mains |= {g for g in counts if norm(g) in org_names}
    for e in ents:
        if e["group"] not in mains:
            e["group"] = "其他"
    return ents
