"""Read-only, offline review of a repair/v1 proposal. No source data is modified here."""
from base64 import b64encode
from hashlib import sha256
from html import escape
import json

from flow import fingerprint


def _routes(report):
    for change in report.get("schema", []):
        for match in change.get("compare", []):
            yield None, match.get("routes", {})
    for probe in report.get("probes", []):
        for effect in probe.get("effects", []):
            yield effect.get("month"), effect.get("routes", {})


def build(state, report, plan, *, legacy=False):
    """Bind just the relevant labels, consumers and versioned route definitions."""
    active = state.get("active")
    versions = state.get("versions", {})
    model = versions.get(active, {})
    dictionary = model.get("business", {}).get("dictionary", {})
    used, paths, outputs = set(), {}, set()
    for table, key, _, field, _, _ in plan.get("updates", []):
        used.update((f"{table}.{key}", f"{table}.{field}"))
    for table, fields in plan.get("rename", {}).items():
        used.update(f"{table}.{field}" for field in [*fields, *fields.values()])
    for table, fields in plan.get("drop", {}).items():
        used.update(f"{table}.{field}" for field in fields)
    for month, routes in _routes(report):
        outputs.update(routes)
        version = state.get("periods", {}).get(month, {}).get("version", active)
        nodes = versions.get(version, {}).get("spec", {}).get("nodes", {})
        for path in routes.values():
            for name in path:
                if name in nodes:
                    paths.setdefault(month or "当前模型", {})[name] = nodes[name].get("definition", "")
    feeds = {}
    for name, view in state.get("views", {}).items():
        keys = view if isinstance(view, list) else view.get("fields", [])
        shared = [k for k in keys if k in outputs]
        if shared:
            feeds[name] = shared
    summary = {}
    if not legacy:
        if report.get("schema"):
            summary["feeds_kind"] = "potential"
        else:
            # Routes are evidence for a single intervention, not a complete impact list.
            summary["feeds_kind"] = "observed"
            actual = {}
            for record in report.get("history", {}).values():
                for name in record["consumers"]:
                    actual.setdefault(name, set()).update(record.get("feed_fields", {}).get(name, []))
            feeds = {name: sorted(keys) for name, keys in actual.items()}
    scope=model.get("spec", {}).get("scope", "")
    if not legacy and len(versions)>1:
        # A free-text introduction can outlive a change of attribution. The
        # periods and their versioned definitions are authoritative here.
        months=sorted(report.get("history",{}))
        scope=("历史数据修复 · " + "、".join(months)) if months else "核对来件字段映射"
    return dict(**summary, scope=scope, fields={
        k: {p: dictionary[k][p] for p in ("label", "unit") if dictionary[k].get(p)}
        for k in sorted(used) if k in dictionary}, feeds=feeds, paths=paths)


def _value(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def _list(items):
    return "、".join(map(str, items)) or "无"


def _common_evidence(ticket, updates):
    """Group only backed interventions with the same period and route evidence.

    A common path is a review aid, never proof of a common business cause.
    Comparisons use JSON types so 0, "0", null and empty text stay distinct.
    """
    probes = {}
    for p in ticket.get("diagnosis", {}).get("probes", []):
        if len(p.get("key", {})) != 1 or not p.get("effects") or p.get("unresolved"):
            continue
        key, pk = next(iter(p["key"].items()))
        row = [p.get("table"), key, pk, p.get("field"), p.get("observed"), p.get("prior")]
        probes[_value(row)] = p["effects"]
    grouped = {}
    for row in updates:
        effects = probes.get(_value(row), [])
        if not effects or not all(e.get("month") and e.get("routes") and e.get("restored")
                                  and e.get("other_differences") == 0 for e in effects):
            continue
        signature = [(e["month"], sorted(e["routes"].items()), e["restored"]) for e in effects]
        grouped.setdefault(_value([row[0], row[1], row[3], signature]), []).append(row)
    return [(rows, probes[_value(rows[0])]) for rows in grouped.values() if len(rows) > 1]


def _actions(ticket, *, detail=False):
    """Only plan defines the proposed writes. Diagnostics describe the comparison."""
    plan = ticket.get("plan", {})
    fields = ticket.get("review", {}).get("fields", {})

    def field(table, key, numeric=False):
        raw = f"{table}.{key}"
        entry = fields.get(raw, {})
        unit = entry.get("unit") or ("单位未注明" if numeric else "")
        return ((str(entry["label"]) + " " if entry.get("label") else "") +
                raw + (f"（{unit}）" if unit else ""))

    for table, mapping in plan.get("rename", {}).items():
        for old, new in mapping.items():
            yield "action", "改名", f"{field(table, old)} → {field(table, new)}"
    for table, excluded in plan.get("drop", {}).items():
        for col in excluded:
            yield "action", "移除整列", field(table, col)
    groups, updates = {}, []
    for row in plan.get("updates", []):
        if not isinstance(row, list) or len(row) != 6:
            yield "error", "资料不全", _value(row)
            continue
        updates.append(row)
    seen = set()
    common = [] if detail else _common_evidence(ticket, updates)
    for rows, effects in common:
        table, key, _, name, _, _ = rows[0]
        numeric = any(type(v) in (int, float) for row in rows for v in row[4:])
        variants = {}
        for row in rows:
            seen.add(_value(row))
            variants.setdefault(_value(row[4:]), []).append(row)
        reasons = []
        for e in effects:
            month = e["month"]
            paths = ticket.get("review", {}).get("paths", {}).get(month, {})
            nodes = dict.fromkeys(n for route in e["routes"].values() for n in route if paths.get(n))
            rule = _list(dict.fromkeys(paths[n] for n in nodes)) if nodes else _list(e["routes"])
            reasons.append(f"{month}「{rule}」单项试还原各消除 {e['restored']} 处差异")
        yield "impact", f"同因待核 · {len(rows)} 项 · 共同依据　" + "。".join(reasons)
        yield "columns", field(table, key), f"{field(table, name, numeric)} · 来件值 → 拟改值"
        for index, batch in enumerate(sorted(variants.values(), key=len, reverse=True)):
            _, _, pk, _, observed, prior = batch[0]
            desc = ("例外 · " if index else "") + _value(pk)
            if len(batch) > 1:
                desc = ("例外 · " if index else "") + f"{len(batch)} 项，样本 " + _value(pk)
            yield "action", desc, f"{_value(observed)} → {_value(prior)}"
    if common and len(seen) < len(updates):
        yield "warn", "例外 · 其余动作未纳入上述共同依据，请单独核对。"
    for row in updates:
        if _value(row) in seen:
            continue
        table, key, pk, name, observed, prior = row
        groups.setdefault((table, key, name), []).append((pk, observed, prior))
    for (table, key, name), rows in groups.items():
        numeric = any(type(v) in (int, float) for _, a, b in rows for v in (a, b))
        yield "columns", field(table, key), f"{field(table, name, numeric)} · 来件值 → 拟改值"
        for pk, observed, prior in rows:
            yield "action", _value(pk), f"{_value(observed)} → {_value(prior)}"


def _mapping(ticket):
    plan = ticket.get("plan", {})
    return bool(ticket.get("requires_mapping_confirmation") or plan.get("rename") or plan.get("drop"))


def _exclusions(ticket):
    return any(ticket.get("plan", {}).get("drop", {}).values())


def _recipients(names, fields):
    return _list(f"{name}（{_list(fields[name])}）" if fields.get(name) else name for name in names)


def _summary(ticket):
    """The same decision surface for offline HTML and anonymous text review."""
    mapping = _mapping(ticket)
    drops = _exclusions(ticket)
    title = ("字段映射与排除" if drops else "字段映射") if mapping else "历史数据还原"
    yield "title", title, "仅改新副本 · 未提交"
    history = ticket.get("refusal_history")
    if ticket.get("project") and not history:
        yield "impact", f"项目 {ticket['project']}"
    if history:
        scope = history["scope"]
        yield "impact", (f"项目 {scope['project']} · 主体 {scope['entity']} · 规则 {scope['rule']} · "
                         f"{scope['period']} · 本次依据 {scope['evidence']}")
        if history["matches"]:
            labels = {"evidence": "证据变更", "targets": "动作范围变更",
                      "change": "来件值或拟改动作变更", "expired": "适用期已过"}
            for m in history["matches"]:
                changes = _list(labels[d] for d in m["differences"]) if m["differences"] else "整单动作和依据相同"
                yield "warn", (f"既往退回 · {changes} · {m['period']} 至 {m['until']} · "
                               f"依据 {m['evidence']} · 退回原因 {_value(m['basis'])}")
            yield "warn", "请按本次凭据重新判断。历史退回仅供参考，不能代替本次决定。"
    yield from _actions(ticket)
    if mapping:
        feeds = ticket.get("review", {}).get("feeds", {})
        possible = "可能涉及 " + _recipients(feeds, feeds) if feeds else "未提供下游清单"
        yield "impact", possible + "。改名前无法确认实际影响。"
        permission = "改名及整列移除" if drops else "改名"
        yield "warn", (f"涉及全部行（含新增记录）。请按业务凭据核对字段含义、单位、适用范围和{permission}授权。"
                       "历史值相同不能证明业务等价。未核实先退回。")
        return
    # Only the monthly comparison accounts for filters and joint effects.
    # Old tickets have consumers but no field-level comparison.
    history = ticket.get("diagnosis", {}).get("history", {})
    for month, item in sorted(history.items()):
        names = item.get("consumers")
        affected = _recipients(names, item.get("feed_fields", {})) if names is not None else "未提供"
        yield "impact", f"{month} · 受影响下游 {affected}"
    yield "warn", "其余来件值保留。请凭原始单据逐项核对。若来件是已授权的更正，或依据不足，请先退回。"


def _grouped_size(ticket):
    updates = ticket.get("plan", {}).get("updates", [])
    if all(isinstance(row, list) and len(row) == 6 for row in updates) and _common_evidence(ticket, updates):
        return len(updates)
    return 0


def plain(ticket, *, detail=False):
    """Anonymous review. Include the HTML disclosure panel when the viewer cannot expand it."""
    lines = [" ".join(cells) for _, *cells in _summary(ticket)]
    if detail and (count := _grouped_size(ticket)):
        lines.append(f"核对全部 {count} 项动作明细")
        lines.extend(" ".join(cells) for _, *cells in _actions(ticket, detail=True))
    return "\n".join(lines)


def _facts(ticket):
    report = ticket.get("diagnosis", {})
    scope = ticket.get("review", {}).get("scope")
    if scope:
        yield "工单范围 · " + str(scope)
    if _mapping(ticket):
        for issue in report.get("schema", []):
            for match in issue.get("compare", []):
                counts = _list(f"{k} 相同 {v}/{match.get('shared', '?')}"
                               for k, v in match.get("equal", {}).items())
                yield f"与原列 {issue.get('table')}.{match.get('field')} 比对 · {counts}"
                case = match.get("example")
                if case:
                    yield (f"样例 {_value(case.get('key'))} · 原值 {_value(case.get('prior'))}"
                           f" · 来件 {_value(case.get('now'))}")
    for m, item in report.get("history", {}).items():
        yield f"{m} 来件与已发布结果相差 {item.get('differences', '?')} 处"
        for ex in item.get("examples", []):
            yield (f"例 {'/'.join(map(str, ex.get('path', [])))} · 已发布 {_value(ex.get('before'))}"
                   f" · 来件 {_value(ex.get('after'))}")
    left = [f"{p.get('table')} {_value(p.get('key'))}.{p.get('field')}"
            for p in report.get("probes", []) if not p.get("effects")]
    if left:
        yield "单项试还原未消除历史差异，保留来件值 · " + _list(left)
    new = [f"{k} {v['new']} 条" for k, v in report.get("unmatched_keys", {}).items() if v.get("new")]
    if new:
        yield "新增主键未参与历史比对 · " + _list(new)
    paths = {}
    for _, routes in _routes(report):
        for route in routes.values():
            if route:
                paths.setdefault(tuple(route[:-1]), {})[route[-1]] = None
    for steps, targets in paths.items():
        yield "静态排查路径 " + " → ".join([*map(str, steps), _list(targets)])
    months = ticket.get("verified_history", [])
    if months:
        yield f"临时副本已回放 {_list(months)}，各月结果与下游输出均与已发布记录一致。"
    else:
        yield "缺少历史回放凭据。"


def _valid(ticket):
    payload = {k: v for k, v in ticket.items() if k != "revision"}
    plan = ticket.get("plan", {})
    months = ticket.get("verified_history")
    diag = ticket.get("diagnosis", {})
    if not (ticket.get("format") == "repair/v1" and ticket.get("status") == "pending_review"
            and all(ticket.get(k) for k in ("source", "baseline", "receipt", "verified_history", "diagnosis"))
            and isinstance(months, list) and all(isinstance(m, str) and m.strip() for m in months)
            and not diag.get("truncated", True) and not diag.get("without_key")
            and not any(x.get("missing") for x in diag.get("unmatched_keys", {}).values())
            and ((set(plan) == {"updates"} and plan["updates"] and diag.get("probes") and diag.get("history"))
                 or (set(plan) <= {"rename", "drop"} and plan.get("rename") and diag.get("schema")
                     and ticket.get("requires_mapping_confirmation") is True))
            and all(kind != "error" for kind, *_ in _actions(ticket))):
        return False
    return fingerprint(payload) == ticket.get("revision")


_SCRIPT = """
'use strict';
const el=id=>document.getElementById(id);
const form=el('form'), mapping=el('mapping'), out=el('download');
function validate(){
  const approve=el('yes').checked;
  mapping.disabled=!approve;
  if(!approve) mapping.checked=false;
  out.disabled=!(el('reviewer').value.trim() && el('basis').value.trim() &&
    (el('no').checked || (approve && (mapping.hidden || mapping.checked))));
}
window.addEventListener('pageshow',()=>{form.reset();validate();});
form.addEventListener('input',validate);
form.addEventListener('submit',event=>{
  event.preventDefault();
  validate();
  if(out.disabled) return;
  const result={ticket:el('revision').textContent,approve:el('yes').checked,
    reviewer:el('reviewer').value.trim(),basis:el('basis').value.trim(),
    confirm_mapping_and_exclusions:!mapping.hidden && mapping.checked && el('yes').checked};
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));
  link.download=(result.approve?'approval-':'return-')+result.ticket.slice(0,12)+'.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  el('feedback').textContent='已请求下载'+(result.approve?'通过':'退回')+'决定。请核对下载文件，尚未执行数据修复。';
});
"""

_STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f0f4f5;color:#172c3d;font:16px/1.65 system-ui,'Microsoft YaHei',sans-serif}
main{max-width:960px;margin:auto;padding:24px;overflow-wrap:anywhere}
h1{font-size:1.45rem;line-height:1.35;margin:0 0 16px;display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center}
h1 small{font-size:.92rem;font-weight:500}h2{font-size:1.06rem;margin:0 0 12px}
small,code{color:#485e6a}
section,details,form{padding:20px;background:white;border-radius:10px;border:1px solid #cedbdd;margin:0 0 14px}
section{border-top:5px solid #157768}
table{width:100%;table-layout:fixed;border-collapse:collapse;margin:12px 0;font-variant-numeric:tabular-nums}
th,td{padding:9px 12px;text-align:left;vertical-align:top;border-bottom:1px solid #dce5e7;white-space:pre-wrap;unicode-bidi:plaintext}
th:first-child{width:36%}th[scope=col]{font-size:.92rem;background:#eaf2f2}
td{font-size:1.06rem;font-weight:600;color:#086453}
.impact{font-weight:600}.warn{margin:14px 0 0;padding:10px 14px;background:#fff1de;border-left:4px solid #c25b1e}
details{padding:12px 20px}
p{margin:6px 0}summary,label,button{cursor:pointer}summary{font-weight:bold}
pre{white-space:pre-wrap;font-size:.875rem;max-height:55vh;overflow:auto;background:#f2f6f6;padding:12px}
input,button,textarea{font:inherit;accent-color:#086453}
input[type=text],textarea{display:block;width:100%;padding:8px;border:1px solid #9eb1b6;border-radius:5px;margin:5px 0 12px}
input[type=radio],input[type=checkbox]{width:1.1em;height:1.1em;vertical-align:middle}
button{border:none;border-radius:6px;padding:10px 16px;background:#086453;color:white;margin:10px 0}
button:disabled{background:#dfe7ea;color:#475563;cursor:not-allowed}
@media(max-width:600px){main,section,details,form{padding:12px}th,td{padding:8px 5px}h1{flex-direction:column;align-items:start}}
@media print{form{display:none}body{background:white}tr{break-inside:avoid}}
"""


def _form(mapping, exclusions):
    hidden = "" if mapping else " hidden"
    permission = "改名及整列移除" if exclusions else "改名"
    return f"""
<form id="form" autocomplete="off">
<h2>审核决定</h2>
<label><input id="yes" type="radio" name="choice" required> 通过本单全部动作</label>
　<label><input id="no" type="radio" name="choice"> 退回复核</label>
<p{hidden}><label><input id="mapping" type="checkbox" disabled{hidden}>
我已按业务凭据核准上述{permission}，允许在新副本中执行。</label></p>
<label>审核人<input type="text" id="reviewer" placeholder="填写姓名或工号" required></label>
<label>审核依据或退回原因<textarea id="basis" rows="2" required
 placeholder="填写工单编号、原始凭据引用及判断理由。请勿填写密码或密钥。"></textarea></label>
<small>此页仅在本机生成决定文件，无身份认证或电子签名。请通过已授权的渠道交回文件。
退回时不得执行修复。通过后仍须核验原单、生成新副本并核对当期业务。</small><br>
<button type="submit" id="download" disabled>下载审核决定 JSON</button>
<p id="feedback" role="status"></p>
</form><script>{_SCRIPT}</script>"""


def _trace(ticket):
    for p in ticket.get("diagnosis", {}).get("probes", []):
        for e in p.get("effects", []):
            yield (f"{p.get('table')} {_value(p.get('key'))}.{p.get('field')} · {e.get('month')} "
                   f"单项试还原消除 {e.get('restored', '?')} 处差异，"
                   f"另改变 {e.get('other_differences', '?')} 处且未恢复原结果。")
            for path in e.get("routes", {}).values():
                yield " → ".join(map(str, path))
            for ex in e.get("examples", []):
                yield (f"{'/'.join(map(str, ex.get('path', [])))} · 已发布 {_value(ex.get('before'))}"
                       f" · 来件 {_value(ex.get('after'))}")
    for period, nodes in ticket.get("review", {}).get("paths", {}).items():
        for name, definition in nodes.items():
            yield f"{period} · {name} · {definition}"


def _rows_html(rows):
    in_table = False
    for kind, *cells in rows:
        if in_table and kind not in ("action", "error"):
            yield "</table>"
            in_table = False
        values = list(map(escape, cells))
        if kind == "title":
            yield f"<h1>{values[0]} <small>{values[1]}</small></h1>"
        elif kind in ("columns", "action", "error"):
            if not in_table:
                yield "<table>"
                in_table = True
            if kind == "columns":
                yield f'<tr><th scope="col">{values[0]}</th> <th scope="col">{values[1]}</th></tr>'
            else:
                yield f'<tr><th scope="row">{values[0]}</th> <td>{values[1]}</td></tr>'
        else:
            yield f'<p class="{kind}">{values[0]}</p>'
    if in_table:
        yield "</table>"


def _decision_html(ticket):
    yield '<section id="changes">'
    yield from _rows_html(_summary(ticket))
    yield "</section>"


def render(ticket):
    """Self-contained HTML. All dynamic data is text, never executable content."""
    try:
        return _render(ticket)
    except (KeyError, AttributeError, TypeError, ValueError, IndexError):
        return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
                '<title>工单格式错误</title><p>无法核对动作或证据，请重新生成完整工单。</p></html>')


def _render(ticket):
    seal = b64encode(sha256(_SCRIPT.encode("utf-8")).digest()).decode("ascii")
    html = [f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none';
form-action 'none'; style-src 'unsafe-inline'; script-src 'sha256-{seal}'">
<title>数据修复审核单</title><style>{_STYLE}</style></head><body><main>"""]
    valid = _valid(ticket)
    if not valid:
        html.append('<p class="warn">仅供查阅。工单不完整、状态不符或内容已变更，请重新生成待审核原单。</p>')
    html.append("\n".join(_decision_html(ticket)))
    if count := _grouped_size(ticket):
        html.append(f"<details><summary>核对全部 {count} 项动作明细</summary>")
        html.extend(_rows_html(_actions(ticket, detail=True)))
        html.append("</details>")
    html.append("<details><summary>核对范围、比对样例与历史回放</summary>")
    html.extend("<p>" + escape(fact) + "</p>" for fact in _facts(ticket))
    html.append("</details>")
    trace = list(_trace(ticket))
    if trace:
        html.append("<details><summary>查看业务对象与计算证据</summary>")
        html.extend("<p>" + escape(line) + "</p>" for line in trace)
        html.append("</details>")
    raw = escape(json.dumps(ticket, ensure_ascii=False, indent=2))
    html.append(f"""<details><summary>原始工单、输入指纹与完整链路</summary>
<p>原始差异样例中 before 为已发布值，after 为来件值。</p><pre>{raw}</pre></details>""")
    if valid:
        html.append(_form(_mapping(ticket), _exclusions(ticket)))
    html.append(f'<p><small>绑定的工单版本　</small><code id="revision">{escape(str(ticket.get("revision","缺失")))}</code></p>')
    return "".join(html) + "</main></body></html>"
