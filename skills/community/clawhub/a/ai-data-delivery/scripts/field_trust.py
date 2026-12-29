"""Check two host-supplied acquisition paths for one capability and one batch.

The host obtains the observations separately and controls who can supply them.
Consistent fabrications or omissions in both records cannot be detected here.
"""
from collections import defaultdict, namedtuple
from graphlib import CycleError, TopologicalSorter
import re
import unicodedata


_DIGEST = re.compile(r"[0-9a-f]{64}")
_ID = re.compile(r"[\w][\w:./@-]*")
_UNKNOWN = {"unknown", "none", "null", "na", "n/a", "pending", "unverified", "unsure",
            "tbd", "self", "oral", "未知", "不详", "无", "待定", "待核实", "未核实", "自证", "口述"}
_NODE = {"id", "name", "origin", "parents", "channel", "ref"}
_CHECK = _NODE | {"method", "verified"}
_Path = namedtuple("_Path", "origins producers receipts reviewers citations sources channels")


def _key(value):
    if not isinstance(value, str):
        return ""
    key = unicodedata.normalize("NFKC", value).casefold()
    if (not key.isprintable() or key != key.strip() or key in _UNKNOWN
            or not any(c.isalnum() for c in key)):
        return ""
    return key


def _id(value):
    key = _key(value)
    return key if _ID.fullmatch(key) else ""


def _index(rows):
    index = defaultdict(list)
    for number, row in enumerate(rows):
        if isinstance(row, dict):
            index[_id(row.get("id"))].append((number, row))
    return index


class _Gap(Exception):
    def __init__(self, code, reason, action):
        self.issue = dict(code="origin_" + code, reason=reason, next=action)


def _entry(index, alias, where, *, check=False):
    matches = index.get(alias, [])
    table = "checks" if check else "nodes"
    if len(matches) != 1:
        raise _Gap("missing" if not matches else "duplicate",
                   f"{where} 在 {table} 中有 {len(matches)} 条记录",
                   "按节点标识补齐唯一记录，核清冲突后再提交")
    number, row = matches[0]
    location = f"{table}[{number}]"
    fields = _CHECK if check else _NODE
    if fields - row.keys():
        raise _Gap("record", location + " 缺少 " + "、".join(sorted(fields - row.keys())),
                   "从对应渠道取得完整记录，根来源也须明确列出空的 parents")
    if row.keys() - fields:
        raise _Gap("record", location + " 含未约定字段", "按约定的来源或核验记录格式提供材料")
    for field in ("name", "origin", "channel", "ref"):
        valid = _id if field in ("origin", "channel") else _key
        if not valid(row[field]):
            raise _Gap("record", f"{location}.{field} 无效",
                       "提供真实名称、稳定标识和有出处的凭据编号，不能使用占位值")
    if check and row["verified"] is not True:
        raise _Gap("unverified", location + " 尚未核实",
                   "从独立登记、审计记录或档案核实名称、来源标识和完整上游，根来源也要核实")
    if check and row["method"] not in ("registry", "audit", "archive"):
        raise _Gap("unverified", location + ".method 不是可核验的取证方式",
                   "请从独立登记、审计记录或档案核实后重新提交")
    parents = row["parents"]
    if (not isinstance(parents, list) or not all(map(_id, parents))
            or len(set(map(_id, parents))) != len(parents)):
        raise _Gap("parents", location + " 的上游列表无效或重复",
                   "逐项列明直接上游，仅已核实无上游的根来源可填空列表")
    return location, row


def _trace(leaf, role, nodes, checks):
    # Validate only the reachable subgraph. A shared ancestor inside a single
    # path (a diamond) is legal. Resolve aliases before testing for cycles.
    todo, seen = [(leaf, role)], {}
    path = _Path({}, {}, {}, {}, {}, {}, {})
    while todo:
        alias, where = todo.pop()
        if alias in seen:
            continue
        loc, node = _entry(nodes, alias, where)
        audit, check = _entry(checks, alias, loc, check=True)
        origin = _id(node["origin"])
        parents = list(map(_id, node["parents"]))
        for field, a, b in (("name", node["name"], check["name"]),
                            ("origin", origin, _id(check["origin"])),
                            ("parents", set(parents), set(map(_id, check["parents"])))):
            if a != b:
                raise _Gap("conflict", f"{loc} 与 {audit} 的 {field} 不一致",
                           "从独立渠道复查有分歧的节点和所有直接上游")
        seen[alias] = (origin, parents)
        path.origins[origin] = loc
        if not parents:path.sources[origin] = loc
        path.channels[_id(node['channel'])] = loc
        for key in (alias, origin, _id(node["channel"])):
            path.producers[key] = loc
        path.receipts[_key(node["ref"])] = loc
        path.reviewers[_id(check["channel"])] = audit
        path.citations[_key(check["ref"])] = audit
        todo.extend((p, f"{loc}.parents[{i}]") for i, p in enumerate(parents))

    graph = {}
    for origin, parents in seen.values():
        upstream = {seen[p][0] for p in parents}
        if graph.setdefault(origin, upstream) != upstream:
            raise _Gap("conflict", role + " 同一来源的不同别名指向不同上游",
                       "按稳定来源标识重新核对完整上游")
    try:
        TopologicalSorter(graph).prepare()
    except CycleError:
        raise _Gap("cycle", role + " 的来源存在循环依赖", "追溯到实际采集记录，纠正循环引用") from None
    return path


def _disjoint(left, right, code, reason, action):
    for key in left:
        if key in right:
            raise _Gap(code, f"{left[key]} 与 {right[key]} {reason}", action)


def verify(record, project, batch, month, capability, binding, snapshot, proof_hash):
    """Return a scoped discrepancy or []. proof_hash is flow.ledger_hash(proof[capability])."""
    scope = dict(project=project, batch=batch, month=month, capability=capability,
                 binding=binding, snapshot=snapshot, proof_hash=proof_hash)
    try:
        if not isinstance(record, dict):
            raise _Gap("missing", "缺少本项来源核验记录", "请宿主提供本批台账及逐笔对账原件的独立核验记录")
        for field, value in scope.items():
            if (not isinstance(value, str) or not value.strip() or record.get(field) != value
                    or field in ("binding", "snapshot", "proof_hash") and not _DIGEST.fullmatch(value)
                    or field == "month" and not re.fullmatch(r"(?!0000)[0-9]{4}-(0[1-9]|1[0-2])", value)):
                raise _Gap("scope", f"本项来源核验的 {field} 缺失、无效或与当前材料不符",
                           "按本客户、批次、月份和能力定义重新核实快照与该项原件")
        ledger, proof = _id(record.get("ledger")), _id(record.get("proof"))
        if (record.keys() != scope.keys() | {"ledger", "proof", "nodes", "checks"} or not ledger
                or not proof or not isinstance(record["nodes"], list) or not isinstance(record["checks"], list)):
            raise _Gap("record", "来源核验记录结构或入口标识不符",
                       "指定台账和原件入口，并提供来源记录及独立核验记录列表")
        nodes, checks = _index(record["nodes"]), _index(record["checks"])
        left = _trace(ledger, "ledger", nodes, checks)
        right = _trace(proof, "proof", nodes, checks)
        action = "取得未经过共同环节的独立业务原件并重新核对"
        _disjoint(left.origins, right.origins, "shared", "共用来源或加工环节", action)
        _disjoint(left.receipts, right.receipts, "shared", "共用采集凭据", action)
        action = "请由独立于两条数据链的渠道提供另行查得的核验凭据"
        _disjoint(left.reviewers | right.reviewers, left.producers | right.producers,
                  "self", "的核验渠道与数据来源重合", action)
        _disjoint(left.citations | right.citations, left.receipts | right.receipts,
                  "self", "复用了采集凭据作为核验依据", action)
    except _Gap as gap:
        return [gap.issue]
    return []


def outside(record, approved, origin):
    """Compare authenticated paths, including leaf aliases, to exclude recycled evidence."""
    def path(t,role):
        return _trace(_id(t[role]),role,_index(t['nodes']),_index(t['checks']))
    def independent(candidate,other,name):
        # Aliases such as P or D are local to a record. Stable channel,
        # custodian and receipt IDs also identify reuse across different roles.
        action='请另找未参与制表及原件核验的独立保管人复查'
        _disjoint(candidate.channels | candidate.origins | candidate.reviewers,
                  other.channels | other.origins | other.reviewers,
                  'repeat','外部凭证与'+name+'共用来源、采集或核验渠道',action)
        _disjoint(candidate.receipts | candidate.citations,other.receipts | other.citations,
                  'repeat','外部凭证复用了'+name+'的采集或核验凭据',action)
    try:
        candidate=path(record,'proof')
        ledger=path(record,'ledger')
        roots=set(candidate.sources)
        if roots!={_id(origin)}:
            raise _Gap('archive','外部凭证未追到指定原件持有人','请从预先登记的原始档案取得可追溯凭证')
        independent(candidate,ledger,'台账')
        for t in approved:
            ordinary=path(t,'proof')
            prior_ledger=path(t,'ledger')
            if ledger.origins.keys()!=prior_ledger.origins.keys():
                raise _Gap('ledger','外部核对所用台账来源与已核来源不同','核对快照采集路径和台账登记')
            independent(candidate,prior_ledger,'已核台账')
            independent(candidate,ordinary,'已核原件')
            action='请另找未参与制表及原件核验的独立保管人复查'
            _disjoint(candidate.reviewers,candidate.producers | ordinary.producers | ordinary.reviewers,
                      'repeat','外部核验方与原核验或生产方相同',action)
            _disjoint(candidate.producers,ordinary.reviewers,'repeat','档案生产方参与原核验',action)
    except _Gap as gap:
        return [gap.issue]
    return []
