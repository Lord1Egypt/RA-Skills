#!/usr/bin/env python3
"""contacts.py — macOS「通讯录」(Apple Contacts) 命令行助手。

命令（默认只干跑，写操作必须显式 --apply）：
  list    查询联系人
  show    显示单个联系人
  stats   统计（按公司/部门/职务）
  set     改字段 / 增删电话邮箱（单张或多张）
  map     按映射规则批量改字段
  add     新增联系人
  delete  删除联系人（对话里必须先取得用户明确批准）
  dedupe  查疑似重复组
  merge   合并重复卡（把重复卡独有的字段补到保留卡）
  export  备份导出 vCard（每人一个文件）

示例：
  contacts.py list --query 示例公司
  contacts.py show --id 'UUID:ABPerson'
  contacts.py stats --by org
  contacts.py set --ids 'UUID-1:ABPerson,UUID-2:ABPerson' --org 新公司名 --apply
  contacts.py set --ids 'UUID:ABPerson' --remove-phone mobile=13800000000 --apply
  contacts.py map --field org --rules rules.json --apply
  contacts.py add --first Jane --last Doe --phone mobile=13800000000 --apply
  contacts.py delete --ids 'UUID-1:ABPerson,UUID-2:ABPerson' --apply
  contacts.py dedupe
  contacts.py merge --keep 'UUID:ABPerson' --dups 'UUID-2:ABPerson' --apply
  contacts.py export --to /path/to/backup
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import time
from collections import Counter, defaultdict
from pathlib import Path

MISSING = "missing value"
FS = "\x1f"  # 字段分隔
RS = "\x1e"  # 记录分隔
RETRY_SECONDS = 5  # 回读校验不通过后等多久再重读
MAP_BATCH = 500  # map 每批提交的目标卡数（每张 3 个命令参数）

FIELD_ARGS = {
    "first": "first name",
    "last": "last name",
    "org": "organization",
    "dept": "department",
    "title": "job title",
    "note": "note",
}
SCALARS = ["org", "dept", "title", "note"]
OSA_ERROR_HINTS = {
    "-1743": "没有授权：需允许运行本脚本的进程（通常是网关 node）控制「通讯录」",
    "-1712": "「通讯录」App 没有响应（卡死或正在弹窗）：打开通讯录确认后重试",
}


# ---------------------------------------------------------------------------
# osascript 基础
# ---------------------------------------------------------------------------

def _fail(msg: str) -> None:
    """脚本报错：输出 {"ok": false, "message": ...} 后退出码 1。"""
    print(json.dumps({"ok": False, "message": msg}, ensure_ascii=False))
    sys.exit(1)


def run_osa(script: str, *args: str, timeout: int = 300) -> str:
    """把 AppleScript 写临时文件后执行，多余的参数作为 on run argv 传入。"""
    with tempfile.NamedTemporaryFile("w", suffix=".applescript", delete=False, encoding="utf-8") as f:
        f.write(script)
        path = f.name
    try:
        p = subprocess.run(
            ["osascript", path, *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"osascript 超时（{timeout}s）") from None
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
    if p.returncode != 0:
        msg = (p.stderr or p.stdout).strip() or "osascript failed"
        for code, hint in OSA_ERROR_HINTS.items():
            if code in msg:
                msg = f"{msg}（{hint}）"
                break
        raise RuntimeError(msg)
    return p.stdout.rstrip("\n")


DUMP_SCRIPT = r'''
set FS to ASCII character 31
set RS to ASCII character 30
tell application "Contacts"
  set ids to id of every person
  set nms to name of every person
  set fns to first name of every person
  set lns to last name of every person
  set orgs to organization of every person
  set deps to department of every person
  set tits to job title of every person
  set nts to note of every person
  set phs to value of every phone of every person
  set phl to label of every phone of every person
  set ems to value of every email of every person
  set eml to label of every email of every person
  set out to ""
  repeat with i from 1 to count of ids
    set ph to ""
    set pv to item i of phs
    set pl to item i of phl
    try
      repeat with j from 1 to count of pv
        set ph to ph & (item j of pl as text) & "=" & (item j of pv as text) & ";"
      end repeat
    end try
    set em to ""
    set ev to item i of ems
    set el to item i of eml
    try
      repeat with j from 1 to count of ev
        set em to em & (item j of el as text) & "=" & (item j of ev as text) & ";"
      end repeat
    end try
    set out to out & (item i of ids) & FS & (item i of nms as text) & FS & (item i of fns as text) & FS & (item i of lns as text) & FS & (item i of orgs as text) & FS & (item i of deps as text) & FS & (item i of tits as text) & FS & (item i of nts as text) & FS & ph & FS & em & RS
  end repeat
  return out
end tell
'''


_SET_FIELD_RULES = '''if fieldName is "first name" then
  set first name of p to newValue
else if fieldName is "last name" then
  set last name of p to newValue
else if fieldName is "organization" then
  set organization of p to newValue
else if fieldName is "department" then
  set department of p to newValue
else if fieldName is "job title" then
  set job title of p to newValue
else if fieldName is "note" then
  set note of p to newValue
else
  error "unknown field: " & fieldName
end if'''

SET_SCRIPT = (
    "on run argv\n"
    "  set targetId to item 1 of argv\n"
    "  set fieldName to item 2 of argv\n"
    "  set newValue to item 3 of argv\n"
    '  tell application "Contacts"\n'
    "    set p to first person whose id is targetId\n"
    + textwrap.indent(_SET_FIELD_RULES, "    ") + "\n"
    "    save\n"
    "  end tell\n"
    "end run\n"
)

SET_MANY_SCRIPT = (
    "on run argv\n"
    '  tell application "Contacts"\n'
    "    set i to 1\n"
    "    set n to count of argv\n"
    "    repeat while i + 2 <= n\n"
    "      set targetId to item i of argv\n"
    "      set fieldName to item (i + 1) of argv\n"
    "      set newValue to item (i + 2) of argv\n"
    "      set p to first person whose id is targetId\n"
    + textwrap.indent(_SET_FIELD_RULES, "      ") + "\n"
    "      set i to i + 3\n"
    "    end repeat\n"
    "    save\n"
    "  end tell\n"
    "end run\n"
)


def _add_info_script(kind: str) -> str:
    item, items = ("phone", "phones") if kind == "phone" else ("email", "emails")
    return (
        "on run argv\n"
        "  set targetId to item 1 of argv\n"
        "  set lab to item 2 of argv\n"
        "  set val to item 3 of argv\n"
        '  tell application "Contacts"\n'
        "    set p to first person whose id is targetId\n"
        "    tell p\n"
        f"      make new {item} at end of {items} with properties {{label:lab, value:val}}\n"
        "    end tell\n"
        "    save\n"
        "  end tell\n"
        "end run\n"
    )


def _delete_info_script(kind: str) -> str:
    item, _items = ("phone", "phones") if kind == "phone" else ("email", "emails")
    return f'''on run argv
  set targetId to item 1 of argv
  set val to item 2 of argv
  set wantLabel to (count of argv) >= 3
  tell application "Contacts"
    set p to first person whose id is targetId
    set xs to every {item} of p
    set removed to 0
    repeat with i from (count of xs) to 1 by -1
      set x to item i of xs
      if (value of x as text) is val then
        set hit to true
        if wantLabel then
          set hit to false
          set lb to (label of x as text)
          repeat with k from 3 to (count of argv)
            if lb is (item k of argv) then set hit to true
          end repeat
        end if
        if hit then
          delete x
          set removed to removed + 1
        end if
      end if
    end repeat
    save
    return removed
  end tell
end run
'''


ADD_PHONE_SCRIPT = _add_info_script("phone")
ADD_EMAIL_SCRIPT = _add_info_script("email")
DELETE_PHONE_SCRIPT = _delete_info_script("phone")
DELETE_EMAIL_SCRIPT = _delete_info_script("email")

ADD_PERSON_SCRIPT = r'''
on run argv
  tell application "Contacts"
    set p to make new person with properties {first name:(item 1 of argv), last name:(item 2 of argv), organization:(item 3 of argv), department:(item 4 of argv), job title:(item 5 of argv), note:(item 6 of argv)}
    save
    return id of p
  end tell
end run
'''

DELETE_PERSON_SCRIPT = r'''
on run argv
  set targetId to item 1 of argv
  tell application "Contacts"
    delete (first person whose id is targetId)
    save
  end tell
end run
'''

VCARD_SCRIPT = r'''
set FS to ASCII character 31
set RS to ASCII character 30
tell application "Contacts"
  set ids to id of every person
  set vs to vcard of every person
  set out to ""
  repeat with i from 1 to count of ids
    set out to out & (item i of ids) & FS & (item i of vs) & RS
  end repeat
  return out
end tell
'''


# ---------------------------------------------------------------------------
# 读取 / 解析
# ---------------------------------------------------------------------------

def _clean(v: str) -> str:
    return "" if v == MISSING else v


_OSA_LABEL_RE = re.compile(r"^_\$!<(.+)>!\$_$")


def _norm_label(label: str) -> str:
    """把 AppleScript 的 _$!<Mobile>!$_ 这类标签转成 mobile；无标签时的本地化占位（电话/电子邮件）转空。"""
    label = label.strip()
    if label in ("电话", "电子邮件"):
        return ""
    m = _OSA_LABEL_RE.match(label)
    if m:
        return m.group(1).replace(" ", "").lower()
    return label


def _pairs(s: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for item in s.split(";"):
        if "=" in item:
            label, value = item.split("=", 1)
            out.append((_norm_label(label), value.strip()))
    return out


def load_contacts() -> list[dict]:
    raw = run_osa(DUMP_SCRIPT)
    recs: list[dict] = []
    for chunk in raw.split(RS):
        if not chunk:
            continue
        p = chunk.split(FS)
        if len(p) < 10:
            continue
        recs.append({
            "id": p[0],
            "name": _clean(p[1]),
            "first": _clean(p[2]),
            "last": _clean(p[3]),
            "org": _clean(p[4]),
            "dept": _clean(p[5]),
            "title": _clean(p[6]),
            "note": _clean(p[7]),
            "phones": _pairs(p[8]),
            "emails": _pairs(p[9]),
        })
    return recs


def find_by_id(recs: list[dict], cid: str) -> dict | None:
    for r in recs:
        if r["id"] == cid:
            return r
    return None


def require_id(recs: list[dict], cid: str) -> dict:
    r = find_by_id(recs, cid)
    if not r:
        _fail(f"找不到 id 为 {cid} 的联系人")
    return r


def parse_pair_arg(s: str) -> tuple[str, str]:
    if "=" not in s:
        _fail(f"{s!r} 应为 label=value 形式")
    label, value = s.split("=", 1)
    label, value = label.strip(), value.strip()
    if not label or not value:
        _fail(f"{s!r} 的 label 和 value 都不能为空")
    return _std_label(label), value


_RAW_LABELS = {
    "mobile": "_$!<Mobile>!$_",
    "home": "_$!<Home>!$_",
    "work": "_$!<Work>!$_",
    "main": "_$!<Main>!$_",
    "other": "_$!<Other>!$_",
    "homefax": "_$!<HomeFAX>!$_",
    "workfax": "_$!<WorkFAX>!$_",
    "pager": "_$!<Pager>!$_",
}


def _std_label(label: str) -> str:
    """新建电话/邮箱时，把 mobile、home 这类标准标签名换成通讯录内部标识（否则会存成自定义标签）。"""
    return _RAW_LABELS.get(re.sub(r"[\s_]", "", label).lower(), label)


def parse_remove_arg(s: str) -> tuple[str, str]:
    """删除项：标签=值。"""
    if "=" not in s:
        _fail(f"{s!r} 应为 标签=值 形式")
    label, value = s.split("=", 1)
    label, value = label.strip(), value.strip()
    if not label or not value:
        _fail(f"{s!r} 的标签和值都不能为空")
    return _norm_label(label), value


def _digits(v: str) -> str:
    return re.sub(r"\D", "", v)


def _value_hit(kind: str, value: str, spec_value: str) -> bool:
    """电话按去掉非数字后的号码完全相同比对；邮箱按原值完全相同比对。"""
    if kind == "phone":
        return _digits(value) == _digits(spec_value)
    return value == spec_value


def _rm_hit(kind: str, label: str, value: str, spec: tuple[str, str]) -> bool:
    sl, sv = spec
    return label == sl and _value_hit(kind, value, sv)


def _raw_label_candidates(label: str) -> list[str]:
    raw = _RAW_LABELS.get(label)
    return [raw, label] if raw else [label]


def parse_ids(vals: list[str]) -> list[str]:
    ids: list[str] = []
    for v in vals:
        for x in v.split(","):
            x = x.strip()
            if x and x not in ids:
                ids.append(x)
    if not ids:
        _fail("没有给出 id")
    return ids


# ---------------------------------------------------------------------------
# 校验
# ---------------------------------------------------------------------------

def _verify_check(check, tries: int = 3) -> bool:
    """写入后回读校验：立即读一次；未通过则等 RETRY_SECONDS 再读，最多 3 次。"""
    for attempt in range(tries):
        if attempt:
            time.sleep(RETRY_SECONDS)
        if check(load_contacts()):
            return True
    return False


def _emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def _pairs_json(pairs: list[tuple[str, str]]) -> list[dict]:
    return [{"label": _norm_label(l), "value": v} for l, v in pairs]


def _check(ok: bool, msg: str, **extra) -> None:
    _emit({"ok": ok, "message": msg, **extra})
    if not ok:
        sys.exit(1)


def _finish_write(base: dict, do_apply: bool, apply_fn, check, ok_msg: str, fail_msg: str,
                  *, nothing: bool = False, nothing_msg: str = "", dry_msg: str = "",
                  rollback=None) -> None:
    """写命令的统一尾部：空计划提示 / dry-run 输出 / 落盘、回读校验、失败回滚。

    rollback 为可选函数，返回 (是否恢复成功, 说明)；为 None 时不做回滚。
    """
    if nothing:
        _emit({**base, "applied": False, "message": nothing_msg})
        return
    if not do_apply:
        out = {**base, "applied": False}
        if dry_msg:
            out["message"] = dry_msg
        _emit(out)
        return
    try:
        apply_fn()
    except RuntimeError as e:
        if rollback is None:
            _check(False, f"写入失败：{e}", **base, applied=True, rolled_back=False)
        ok_rb, detail = rollback()
        if ok_rb:
            _check(False, f"写入失败：{e}；已自动回滚到写入前状态", **base, applied=False, rolled_back=True)
        _check(False, f"写入失败：{e}；自动回滚失败（{detail}）", **base, applied=True, rolled_back=False)
    ok = _verify_check(check)
    if ok:
        _check(True, ok_msg, **base, applied=True)
        return
    if rollback is None:
        _check(False, fail_msg, **base, applied=True)
    ok_rb, detail = rollback()
    if ok_rb:
        _check(False, f"{fail_msg}；已自动回滚到写入前状态", **base, applied=False, rolled_back=True)
    _check(False, f"{fail_msg}；自动回滚失败（{detail}）", **base, applied=True, rolled_back=False)


def _restore_records(old_recs: dict[str, dict]) -> tuple[bool, str]:
    """把受影响卡恢复成快照内容（字段、电话、邮箱），再重读确认；返回 (是否成功, 说明)。"""
    try:
        cur = load_contacts()
    except Exception as e:
        return False, f"回滚时读取失败：{e}"
    cur_idx = {r["id"]: r for r in cur}
    fields = ("first", "last", "org", "dept", "title", "note")
    for cid, old in old_recs.items():
        c = cur_idx.get(cid)
        if c is None:
            return False, f"回滚时找不到 {cid}"
        for fld in fields:
            if c.get(fld, "") != old.get(fld, ""):
                try:
                    run_osa(SET_SCRIPT, cid, FIELD_ARGS[fld], old.get(fld, ""))
                except RuntimeError as e:
                    return False, f"回滚字段 {fld} 失败：{e}"
        for key, add_script, del_script in (
            ("phones", ADD_PHONE_SCRIPT, DELETE_PHONE_SCRIPT),
            ("emails", ADD_EMAIL_SCRIPT, DELETE_EMAIL_SCRIPT),
        ):
            old_pairs = list(old.get(key, []))
            cur_pairs = list(c.get(key, []))
            to_del = list((Counter(cur_pairs) - Counter(old_pairs)).elements())
            to_add = list((Counter(old_pairs) - Counter(cur_pairs)).elements())
            for l, v in to_del:
                try:
                    run_osa(del_script, cid, v, *_raw_label_candidates(l))
                except RuntimeError as e:
                    return False, f"回滚删除 {key} 失败：{e}"
            for l, v in to_add:
                try:
                    run_osa(add_script, cid, _std_label(l), v)
                except RuntimeError as e:
                    return False, f"回滚补回 {key} 失败：{e}"
    try:
        after = {r["id"]: r for r in load_contacts()}
    except Exception as e:
        return False, f"回滚后重读失败：{e}"
    for cid, old in old_recs.items():
        a = after.get(cid)
        if a is None:
            return False, f"回滚后找不到 {cid}"
        if any(a.get(f, "") != old.get(f, "") for f in fields):
            return False, "回滚后字段与写入前不一致"
        if Counter(a.get("phones", [])) != Counter(old.get("phones", [])) or \
                Counter(a.get("emails", [])) != Counter(old.get("emails", [])):
            return False, "回滚后电话/邮箱与写入前不一致"
    return True, "已恢复"


# ---------------------------------------------------------------------------
# 命令
# ---------------------------------------------------------------------------

def cmd_list(args) -> None:
    recs = load_contacts()
    q = (args.query or "").casefold()
    field = args.field

    def hay(r: dict) -> str:
        if field == "name":
            return f"{r['name']} {r['first']} {r['last']}"
        if field == "org":
            return r["org"]
        if field == "phone":
            return " ".join(v for _, v in r["phones"])
        if field == "email":
            return " ".join(v for _, v in r["emails"])
        if field == "note":
            return r["note"]
        return " ".join([
            r["id"], r["name"], r["first"], r["last"], r["org"], r["dept"], r["title"], r["note"],
            " ".join(v for _, v in r["phones"]), " ".join(v for _, v in r["emails"]),
        ])

    hits = [r for r in recs if not q or q in hay(r).casefold()]
    for r in hits:
        row = {
            "id": r["id"],
            "name": r["name"],
            "org": r["org"],
            "phones": _pairs_json(r["phones"]),
            "emails": _pairs_json(r["emails"]),
        }
        print(json.dumps(row, ensure_ascii=False))


def cmd_show(args) -> None:
    recs = load_contacts()
    r = require_id(recs, args.id)
    _emit({
        "id": r["id"],
        "name": r["name"],
        "first": r["first"],
        "last": r["last"],
        "org": r["org"],
        "dept": r["dept"],
        "title": r["title"],
        "note": r["note"],
        "phones": _pairs_json(r["phones"]),
        "emails": _pairs_json(r["emails"]),
    })


def cmd_stats(args) -> None:
    recs = load_contacts()
    key = args.by
    c = Counter(r[key] or "" for r in recs)
    total = len(recs)
    rows = [{"value": k or None, "count": n} for k, n in c.most_common(args.top)]
    _emit({"total": total, "field": key, "distinct": len(c), "rows": rows})


def cmd_set(args) -> None:
    ids = parse_ids(args.ids)
    rm_p_specs = [parse_remove_arg(x) for x in (args.remove_phone or [])]
    rm_e_specs = [parse_remove_arg(x) for x in (args.remove_email or [])]
    recs = load_contacts()
    targets = [require_id(recs, i) for i in ids]
    before = len(recs)

    plans = []
    for r in targets:
        changes: list[tuple[str, str, str]] = []  # (cli field, osa field, new value)
        for cli_name, osa_name in FIELD_ARGS.items():
            val = getattr(args, cli_name)
            if val is not None and r.get(cli_name, "") != val:
                changes.append((cli_name, osa_name, val))

        rm_phones = [(l, v) for l, v in r["phones"] if any(_rm_hit("phone", l, v, sp) for sp in rm_p_specs)]
        rm_emails = [(l, v) for l, v in r["emails"] if any(_rm_hit("email", l, v, sp) for sp in rm_e_specs)]
        # 判断“是否已存在”时不看将被删除的项：这样 删旧标签 + 加新标签（同一个值）不会把号码弄丢
        keep_p = [v for l, v in r["phones"] if (l, v) not in rm_phones]
        keep_e = [v for l, v in r["emails"] if (l, v) not in rm_emails]
        new_phones: list[tuple[str, str]] = []
        for item in args.add_phone or []:
            l, v = parse_pair_arg(item)
            if v not in keep_p and v not in [x for _, x in new_phones]:
                new_phones.append((l, v))
        new_emails: list[tuple[str, str]] = []
        for item in args.add_email or []:
            l, v = parse_pair_arg(item)
            if v not in keep_e and v not in [x for _, x in new_emails]:
                new_emails.append((l, v))
        if changes or new_phones or new_emails or rm_phones or rm_emails:
            plans.append((r, changes, new_phones, new_emails, rm_phones, rm_emails))

    def eff(specs, kind, pairs):
        return [sp for sp in specs if any(_rm_hit(kind, l, v, sp) for l, v in pairs)]

    eff_p = sorted({sp for r, _, _, _, rp, _ in plans for sp in eff(rm_p_specs, "phone", rp)})
    eff_e = sorted({sp for r, _, _, _, _, re_ in plans for sp in eff(rm_e_specs, "email", re_)})
    unmatched = [
        f"--remove-phone {sl}={sv}" for sl, sv in rm_p_specs if (sl, sv) not in eff_p
    ] + [
        f"--remove-email {sl}={sv}" for sl, sv in rm_e_specs if (sl, sv) not in eff_e
    ]

    targets_out = [
        {
            "id": r["id"],
            "name": r["name"],
            "changes": {f: {"from": r.get(f, ""), "to": v} for f, _, v in changes},
            "add_phones": _pairs_json(new_phones),
            "add_emails": _pairs_json(new_emails),
            "remove_phones": _pairs_json(rm_phones),
            "remove_emails": _pairs_json(rm_emails),
        }
        for r, changes, new_phones, new_emails, rm_phones, rm_emails in plans
    ]
    extra = {"unmatched_remove": unmatched} if unmatched else {}
    base = {"count": len(plans), "targets": targets_out, **extra}

    def _do() -> None:
        for r, changes, new_phones, new_emails, rm_phones, rm_emails in plans:
            for _, osa_field, val in changes:
                run_osa(SET_SCRIPT, r["id"], osa_field, val)
            # 按读到的具体 (标签, 值) 删除
            for l, v in rm_phones:
                run_osa(DELETE_PHONE_SCRIPT, r["id"], v, *_raw_label_candidates(l))
            for l, v in rm_emails:
                run_osa(DELETE_EMAIL_SCRIPT, r["id"], v, *_raw_label_candidates(l))
            for l, v in new_phones:
                run_osa(ADD_PHONE_SCRIPT, r["id"], l, v)
            for l, v in new_emails:
                run_osa(ADD_EMAIL_SCRIPT, r["id"], l, v)

    def _ok(after: list[dict]) -> bool:
        if len(after) != before:
            return False
        idx = {x["id"]: x for x in after}
        for r, changes, new_phones, new_emails, _, _ in plans:
            r2 = idx.get(r["id"])
            if r2 is None:
                return False
            for field, _, val in changes:
                if r2.get(field, "") != val:
                    return False
            added_p = {(_norm_label(l), v) for l, v in new_phones}
            added_e = {(_norm_label(l), v) for l, v in new_emails}
            for _, v in new_phones:
                if v not in [x for _, x in r2["phones"]]:
                    return False
            for _, v in new_emails:
                if v not in [x for _, x in r2["emails"]]:
                    return False
            for sp in eff_p:
                if any(_rm_hit("phone", l, v, sp) and (l, v) not in added_p for l, v in r2["phones"]):
                    return False
            for sp in eff_e:
                if any(_rm_hit("email", l, v, sp) and (l, v) not in added_e for l, v in r2["emails"]):
                    return False
        return True

    _finish_write(base, args.apply, _do, _ok, f"已写入并回读验证 ({len(plans)} 张)",
                  f"回读校验未通过，改动未确认 ({len(plans)} 张)",
                  nothing=not plans, nothing_msg="没有变化",
                  rollback=lambda: _restore_records({r["id"]: r for r, *_ in plans}))


def _load_rules(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as f:
            rules = json.load(f)
    except OSError as e:
        _fail(f"读不了规则文件 {path}: {e}")
    except json.JSONDecodeError as e:
        _fail(f"规则文件不是合法 JSON: {e}")
    if not isinstance(rules, list) or not rules:
        _fail("规则文件必须是非空 JSON 数组")
    out = []
    for i, r in enumerate(rules, 1):
        if not isinstance(r, dict) or "from" not in r or "to" not in r:
            _fail(f'第 {i} 条规则须为 {{"from":"旧","to":"新"}}')
        if not isinstance(r["from"], str) or not isinstance(r["to"], str):
            _fail(f"第 {i} 条规则的 from / to 必须是字符串")
        out.append({"from": r["from"], "to": r["to"]})
    return out


def cmd_map(args) -> None:
    field = args.field
    osa_field = FIELD_ARGS[field]
    rules = _load_rules(args.rules)
    recs = load_contacts()
    before = len(recs)

    matches: dict[int, list[tuple[dict, str]]] = {i: [] for i in range(len(rules))}
    targets: list[tuple[dict, str, str]] = []  # (rec, old, new)
    for r in recs:
        old = r.get(field, "")
        for i, rule in enumerate(rules):
            if old == rule["from"]:
                matches[i].append((r, old))
                if old != rule["to"]:
                    targets.append((r, old, rule["to"]))
                break

    rules_out = []
    for i, rule in enumerate(rules):
        hits = matches[i]
        rules_out.append({
            "from": rule["from"],
            "to": rule["to"],
            "hit_count": len(hits),
            "hits": [{"id": r["id"], "name": r["name"], "old": old} for r, old in hits[: args.limit]],
        })
    base = {"field": field, "total": before, "target_count": len(targets), "rules": rules_out}

    def _do() -> None:
        for i in range(0, len(targets), MAP_BATCH):
            argv: list[str] = []
            for r, _, new in targets[i:i + MAP_BATCH]:
                argv.extend([r["id"], osa_field, new])
            run_osa(SET_MANY_SCRIPT, *argv)

    def _ok(after: list[dict]) -> bool:
        if len(after) != before:
            return False
        idx = {x["id"]: x for x in after}
        for r, _, new in targets:
            r2 = idx.get(r["id"])
            if r2 is None or r2.get(field, "") != new:
                return False
        return True

    _finish_write(base, args.apply, _do, _ok, f"已按 {field} 映射写入并回读验证 ({len(targets)} 张)",
                  f"回读校验未通过，改动未确认 ({len(targets)} 张)",
                  nothing=not targets, nothing_msg="没有需要修改的卡",
                  rollback=lambda: _restore_records({r["id"]: r for r, _, _ in targets}))


def cmd_add(args) -> None:
    fields = [args.first, args.last, args.org, args.dept, args.title, args.note]
    phones = [parse_pair_arg(x) for x in (args.phone or [])]
    emails = [parse_pair_arg(x) for x in (args.email or [])]
    if not args.first and not args.last and not args.org:
        _fail("至少要给出 first / last / org 之一")

    recs = load_contacts()
    dups = _find_duplicates(recs, args.first, args.last, phones, emails)
    if dups:
        detail = "；".join(
            f"{d['name'] or d['id']}（{d['id']}，{'、'.join(d['reasons'])}）" for d in dups
        )
        _fail(f"发现疑似重复联系人：{detail}。未新建")

    contact = {
        "first": args.first,
        "last": args.last,
        "org": args.org,
        "dept": args.dept,
        "title": args.title,
        "note": args.note,
        "phones": _pairs_json(phones),
        "emails": _pairs_json(emails),
    }
    if not args.apply:
        _emit({"applied": False, "contact": contact})
        return

    before = len(recs)
    new_id = ""

    def _ok(after: list[dict]) -> bool:
        r = find_by_id(after, new_id)
        if r is None or len(after) != before + 1:
            return False
        if not (r["first"] == args.first and r["last"] == args.last and r["org"] == args.org
                and r["dept"] == args.dept and r["title"] == args.title and r["note"] == args.note):
            return False
        for _, v in phones:
            if v not in [x for _, x in r["phones"]]:
                return False
        for _, v in emails:
            if v not in [x for _, x in r["emails"]]:
                return False
        return True

    try:
        new_id = run_osa(ADD_PERSON_SCRIPT, *fields).strip()
        for l, v in phones:
            run_osa(ADD_PHONE_SCRIPT, new_id, l, v)
        for l, v in emails:
            run_osa(ADD_EMAIL_SCRIPT, new_id, l, v)
    except RuntimeError as e:
        if not new_id:
            _check(False, f"新建失败：{e}", applied=False, contact=contact)
        try:
            run_osa(DELETE_PERSON_SCRIPT, new_id)
            _check(False, f"新建中途失败：{e}；已删除这张新建的卡", applied=False, contact=contact)
        except RuntimeError as e2:
            _check(False, f"新建中途失败：{e}；且删除刚建的卡失败：{e2}",
                   applied=True, id=new_id, contact=contact)

    if _verify_check(_ok):
        _check(True, "已新建并回读验证", applied=True, id=new_id, contact=contact)
        return
    # 校验失败：这张卡是刚建的，删掉它，不留半张卡
    try:
        run_osa(DELETE_PERSON_SCRIPT, new_id)
        _check(False, "新建后回读校验失败，已删除这张新建的卡", applied=False, contact=contact)
    except RuntimeError as e:
        _check(False, f"新建后回读校验失败，且删除失败，请手动检查这张卡（id {new_id}）：{e}",
               applied=False, id=new_id, contact=contact)


def cmd_delete(args) -> None:
    ids = parse_ids(args.ids)
    recs = load_contacts()
    targets = []
    for cid in ids:
        r = find_by_id(recs, cid)
        if not r:
            _fail(f"找不到 id 为 {cid} 的联系人")
        targets.append(r)

    targets_out = [{"id": r["id"], "name": r["name"], "org": r["org"]} for r in targets]
    before = len(recs)

    def _do() -> None:
        for cid in ids:
            run_osa(DELETE_PERSON_SCRIPT, cid)

    def _ok(after: list[dict]) -> bool:
        return len(after) == before - len(ids) and all(find_by_id(after, cid) is None for cid in ids)

    _finish_write({"delete": targets_out}, args.apply, _do, _ok,
                  f"已删除 {len(ids)} 条并回读验证", f"回读校验未通过，删除未确认 ({len(ids)} 条)",
                  dry_msg="删除前须在对话里取得用户明确批准，再带 --apply 执行")


def _norm_phone(s: str) -> str:
    return re.sub(r"\D", "", s)


def _phone_key(v: str) -> str:
    """电话归组用的键：去非数字，再去掉中国国家码（86 / 0086）。"""
    d = _norm_phone(v)
    if len(d) == 15 and d.startswith("0086"):
        return d[4:]
    if len(d) == 13 and d.startswith("86"):
        return d[2:]
    return d


def _find_duplicates(recs: list[dict], first: str, last: str,
                     phones: list[tuple[str, str]], emails: list[tuple[str, str]]) -> list[dict]:
    """新建前查重：同姓名、同电话、同邮箱均可命中；返回 [{"id", "name", "reasons"}]。"""
    phone_keys = {k for k in (_phone_key(v) for _, v in phones) if len(k) >= 7}
    email_keys = {v.strip().lower() for _, v in emails if v.strip()}
    name_key = f"{first} {last}".strip().lower()
    hits: list[dict] = []
    for r in recs:
        reasons: list[str] = []
        if name_key and f"{r['first']} {r['last']}".strip().lower() == name_key:
            reasons.append("同姓名")
        if phone_keys and any(
            len(_phone_key(v)) >= 7 and _phone_key(v) in phone_keys for _, v in r["phones"]
        ):
            reasons.append("同电话")
        if email_keys and any(v.strip().lower() in email_keys for _, v in r["emails"]):
            reasons.append("同邮箱")
        if reasons:
            hits.append({"id": r["id"], "name": r["name"], "reasons": reasons})
    return hits


def _dedupe_groups(recs: list[dict], by: set[str]) -> dict[str, list[str]]:
    groups: dict[str, set[str]] = defaultdict(set)
    for r in recs:
        if "phone" in by:
            for _, v in r["phones"]:
                n = _phone_key(v)
                if len(n) >= 7:
                    groups[f"phone:{n}"].add(r["id"])
        if "email" in by:
            for _, v in r["emails"]:
                v = v.strip().lower()
                if v:
                    groups[f"email:{v}"].add(r["id"])
        if "name" in by:
            nm = f"{r['first']} {r['last']}".strip().lower()
            if nm:
                groups[f"name:{nm}"].add(r["id"])
    return {k: sorted(v) for k, v in groups.items() if len(v) > 1}


def cmd_dedupe(args) -> None:
    recs = load_contacts()
    by = set()
    for x in (args.by or ["phone,email,name"]):
        by.update(p.strip() for p in x.split(",") if p.strip())
    unknown = by - {"phone", "email", "name"}
    if unknown:
        _fail(f"未知 --by 值 {sorted(unknown)}")
    groups = _dedupe_groups(recs, by)
    index = {r["id"]: r for r in recs}
    if not groups:
        _emit({"group_count": 0, "groups": []})
        return
    groups_out = []
    for key in sorted(groups, key=lambda k: (-len(groups[k]), k)):
        contacts = []
        for cid in groups[key]:
            r = index[cid]
            contacts.append({
                "id": r["id"],
                "name": r["name"],
                "org": r["org"],
                "phones": _pairs_json(r["phones"]),
                "emails": _pairs_json(r["emails"]),
            })
        groups_out.append({"key": key, "contacts": contacts})
    _emit({"group_count": len(groups), "groups": groups_out})


def cmd_merge(args) -> None:
    recs = load_contacts()
    keep = require_id(recs, args.keep)
    dups = [require_id(recs, d) for d in parse_ids(args.dups)]
    dups = [d for d in dups if d["id"] != keep["id"]]

    fill: list[tuple[str, str]] = []  # (field, value) 仅当 keep 为空时
    for f in SCALARS:
        if not keep[f]:
            for d in dups:
                if d[f]:
                    fill.append((f, d[f]))
                    break

    have_p = [v for _, v in keep["phones"]]
    add_p: list[tuple[str, str]] = []
    for d in dups:
        for l, v in d["phones"]:
            if v not in have_p and v not in [x for _, x in add_p]:
                add_p.append((l, v))

    have_e = [v for _, v in keep["emails"]]
    add_e: list[tuple[str, str]] = []
    for d in dups:
        for l, v in d["emails"]:
            if v not in have_e and v not in [x for _, x in add_e]:
                add_e.append((l, v))

    base = {
        "keep": {"id": keep["id"], "name": keep["name"]},
        "fill": {f: v for f, v in fill},
        "add_phones": _pairs_json(add_p),
        "add_emails": _pairs_json(add_e),
    }
    before = len(recs)

    def _do() -> None:
        for f, v in fill:
            run_osa(SET_SCRIPT, keep["id"], FIELD_ARGS[f], v)
        for l, v in add_p:
            run_osa(ADD_PHONE_SCRIPT, keep["id"], _std_label(l), v)
        for l, v in add_e:
            run_osa(ADD_EMAIL_SCRIPT, keep["id"], _std_label(l), v)

    def _ok(after: list[dict]) -> bool:
        r2 = find_by_id(after, keep["id"])
        if r2 is None or len(after) != before:
            return False
        for f, v in fill:
            if r2.get(f, "") != v:
                return False
        for _, v in add_p:
            if v not in [x for _, x in r2["phones"]]:
                return False
        for _, v in add_e:
            if v not in [x for _, x in r2["emails"]]:
                return False
        return True

    _finish_write(base, args.apply, _do, _ok,
                  "已合并到保留卡并回读验证（重复卡仍在，删除需用户批准后跑 delete --apply）",
                  "回读校验未通过，改动未确认",
                  nothing=not (fill or add_p or add_e),
                  nothing_msg="保留卡没有缺口；无需合并字段（重复卡可用 delete 删除，需用户批准）",
                  rollback=lambda: _restore_records({keep["id"]: keep}))


def cmd_export(args) -> None:
    out = Path(args.to).expanduser()
    vcard_dir = out / "vcards"
    if out.exists():
        if not out.is_dir():
            _fail(f"{out} 已存在且不是目录")
        if any(out.iterdir()) and not args.overwrite:
            _fail(f"{out} 已存在且非空；换个目录或加 --overwrite")
    vcard_dir.mkdir(parents=True, exist_ok=True)
    if args.overwrite:
        for old in vcard_dir.glob("contact-*.vcf"):
            old.unlink()

    raw = run_osa(VCARD_SCRIPT)
    vcs: list[str] = []
    for rec in raw.split(RS):
        if not rec:
            continue
        cid, sep, vc = rec.partition(FS)
        if sep:
            vcs.append(vc)
    for i, v in enumerate(vcs, 1):
        (vcard_dir / f"contact-{i:04d}.vcf").write_text(v + "\n", encoding="utf-8")
    _emit({"vcard_count": len(vcs), "dir": str(vcard_dir)})


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

APPLY_HELP = "真正写入；写后回读校验（通常几秒，未通过会重试），校验失败退出码 1"


def _add_apply(p: argparse.ArgumentParser) -> None:
    p.add_argument("--apply", action="store_true", help=APPLY_HELP)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="contacts.py", description="macOS 通讯录 CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list", help="查询联系人（每行一条 JSON）")
    p.add_argument("--query", "-q", default="")
    p.add_argument("--field", choices=["all", "name", "org", "phone", "email", "note"], default="all")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("show", help="显示单个联系人")
    p.add_argument("--id", required=True)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("stats", help="统计")
    p.add_argument("--by", choices=["org", "dept", "title"], default="org")
    p.add_argument("--top", type=int, default=50)
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("set", help="改字段/增删电话邮箱（默认 dry-run）")
    p.add_argument("--ids", nargs="+", required=True, metavar="ID", help="一个或多个 id（逗号或空格分隔）")
    for name in FIELD_ARGS:
        p.add_argument("--" + name, default=None)
    p.add_argument("--add-phone", action="append", metavar="LABEL=VALUE")
    p.add_argument("--add-email", action="append", metavar="LABEL=VALUE")
    p.add_argument("--remove-phone", action="append", metavar="LABEL=VALUE",
                   help="删电话：标签=值（可重复）")
    p.add_argument("--remove-email", action="append", metavar="LABEL=VALUE",
                   help="删邮箱：标签=值（可重复）")
    _add_apply(p)
    p.set_defaults(func=cmd_set)

    p = sub.add_parser("map", help="按映射规则批量改字段（默认 dry-run）")
    p.add_argument("--field", choices=["org", "dept", "title"], required=True)
    p.add_argument("--rules", required=True, metavar="RULES.json", help='[{"from":"旧","to":"新"}]')
    p.add_argument("--limit", type=int, default=10, help="每条规则最多展示多少张（默认 10）")
    _add_apply(p)
    p.set_defaults(func=cmd_map)

    p = sub.add_parser("add", help="新增联系人（默认 dry-run）")
    p.add_argument("--first", default="")
    p.add_argument("--last", default="")
    p.add_argument("--org", default="")
    p.add_argument("--dept", default="")
    p.add_argument("--title", default="")
    p.add_argument("--note", default="")
    p.add_argument("--phone", action="append", metavar="LABEL=VALUE")
    p.add_argument("--email", action="append", metavar="LABEL=VALUE")
    _add_apply(p)
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("delete", help="删除联系人（默认 dry-run；需用户批准后 --apply）")
    p.add_argument("--ids", nargs="+", required=True)
    _add_apply(p)
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("dedupe", help="查疑似重复组（只读）")
    p.add_argument("--by", nargs="*", default=["phone,email,name"])
    p.set_defaults(func=cmd_dedupe)

    p = sub.add_parser("merge", help="把重复卡独有的字段补到保留卡（默认 dry-run）")
    p.add_argument("--keep", required=True)
    p.add_argument("--dups", nargs="+", required=True)
    _add_apply(p)
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser("export", help="备份导出 vCard（每人一个文件）")
    p.add_argument("--to", required=True)
    p.add_argument("--overwrite", action="store_true", help="清掉 vcards/ 里旧的 contact-*.vcf 后重新导出")
    p.set_defaults(func=cmd_export)

    return ap


def main() -> None:
    ap = build_parser()
    args = ap.parse_args()
    try:
        args.func(args)
    except RuntimeError as e:
        _fail(f"{e}")
    except BrokenPipeError:
        # 输出被下游提前关闭（如 | head）；静默退出
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
        except OSError:
            pass
        sys.exit(0)


if __name__ == "__main__":
    main()
