"""联系人 / 项目别名映射与可解释归属线索（v2.12，纯标准库、零副作用）。

定位：
  - 不访问、不解密、不解析微信聊天数据库；只依据文件名、落盘路径、用户手动标注
    与用户维护的别名表做保守推断。
  - 输出「规范发送人/项目 + 置信度 + 依据清单」，供界面解释与人工确认；
    推断結果是辅助线索，不作为自动删除/移动任何文件的依据。

别名组结构：
  {"id": "a...", "kind": "contact"|"project", "canonical": "张三",
   "aliases": ["张工", "zs"], "project": "华东项目", "note": ""}
  - contact：canonical 为规范发送人/群名，命中的别名归一到它；可关联项目。
  - project：canonical 为规范项目名，命中的别名只归属项目，不推断发送人。

对外接口：
  normalize_groups(raw)                    清洗/去重/限长，返回可用组列表
  group_id(group)                          生成确定性组 ID
  explain(name, path="", marks=None, groups=None, prefix="")  多线索推断
"""
import hashlib
import os
import re

MAX_GROUPS = 100
MAX_ALIASES = 12
MIN_TERM = 2
MAX_TERM = 40
MAX_CANONICAL = 40
KINDS = ("contact", "project")
_ASCII_WORD = re.compile(r"^[A-Za-z0-9_.-]+$")
_SPLIT = re.compile(r"[,，;；、\n\r\t]+")


def _clean_term(s, max_len=MAX_TERM):
    s = str(s or "").strip()
    if len(s) < MIN_TERM or len(s) > max_len:
        return ""
    if any(ch in s for ch in "\\/*?<>|\r\n\t"):
        return ""
    if re.fullmatch(r"[\d\W_]+", s, re.U):
        return ""
    return s


def group_id(group):
    """按类型 + 规范名生成稳定 ID，避免用户可控字符进入 ID。"""
    if isinstance(group, dict):
        seed = "%s|%s" % (group.get("kind", ""), group.get("canonical", ""))
    else:
        seed = str(group or "")
    return "a" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:12]


def normalize_groups(raw):
    """清洗用户提交的别名组：过滤非法词、去重、限长、补稳定 ID。"""
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        kind = str(item.get("kind") or "contact").strip().lower()
        if kind not in KINDS:
            kind = "contact"
        canonical = _clean_term(item.get("canonical"), MAX_CANONICAL)
        if not canonical:
            continue
        key = (kind, canonical.lower())
        if key in seen:
            continue
        seen.add(key)

        raw_aliases = item.get("aliases")
        if isinstance(raw_aliases, str):
            raw_aliases = _SPLIT.split(raw_aliases)
        if not isinstance(raw_aliases, (list, tuple)):
            raw_aliases = []
        aliases = []
        for a in raw_aliases:
            a = _clean_term(a)
            if a and a.lower() not in aliases and a.lower() != canonical.lower():
                aliases.append(a)
            if len(aliases) >= MAX_ALIASES:
                break

        project = _clean_term(item.get("project"), MAX_CANONICAL) if kind == "contact" else ""
        note = str(item.get("note") or "").strip()[:120]
        g = {"id": group_id({"kind": kind, "canonical": canonical}),
             "kind": kind, "canonical": canonical, "aliases": aliases,
             "project": project, "note": note}
        out.append(g)
        if len(out) >= MAX_GROUPS:
            break
    return out


def _has_term(haystack, term):
    """ASCII 别名要求词边界，中文等按子串匹配；haystack 已小写。"""
    t = term.lower()
    if not t or t not in haystack:
        return False
    if not _ASCII_WORD.match(t):
        return True
    idx = 0
    while True:
        pos = haystack.find(t, idx)
        if pos < 0:
            return False
        before = haystack[pos - 1] if pos > 0 else " "
        after = haystack[pos + len(t)] if pos + len(t) < len(haystack) else " "
        ascii_word = lambda c: c.isascii() and (c.isalnum() or c == "_")
        if not ascii_word(before) and not ascii_word(after):
            return True
        idx = pos + 1


def _haystack(name, path):
    """文件名 + 所在目录（统一分隔符，目录与文件名之间留边界）。"""
    parts = [str(name or "")]
    if path:
        d = os.path.dirname(str(path).replace("\\", "/"))
        if d:
            parts.append(d.replace("/", " "))
    return " ".join(parts).lower()


def _match_group(hay, group):
    """返回组内命中的最长词；取 canonical 与 aliases 中最长者优先。"""
    terms = [group.get("canonical", "")] + list(group.get("aliases") or [])
    best = ""
    for t in sorted({x for x in terms if x}, key=len, reverse=True):
        if _has_term(hay, t):
            best = t
            break
    return best


def explain(name, path="", marks=None, groups=None, prefix=""):
    """多线索合并推断归属，返回带置信度与依据的字典，纯计算无副作用。

    置信度口径（0-100，非精确概率，仅用于排序与提示人工核对）：
      100  用户手动标注
       82  别名命中且与文件名前缀推断一致
       72  唯一联系人/群别名命中
       55  仅文件名前缀保守推断（弱线索）
       50  仅项目别名命中
       45  别名与文件名前缀推断冲突（需人工核对）
       35  多个联系人/群别名同时命中（歧义，不猜测）
        0  无来源线索（不读取微信加密数据库）
    """
    ev = []
    mark = ""
    if marks and path:
        mark = str(marks.get(os.path.abspath(path)) or "").strip()
    if mark:
        ev.append({"kind": "manual", "value": mark})
        sender, project, conf, source = mark, "", 100, "manual"
        ambiguous = False
    else:
        sender, project, conf, source = "", "", 0, "unknown"
        ambiguous = False

    hay = _haystack(name, path)
    contacts, projects = [], []
    for g in normalize_groups(groups):
        term = _match_group(hay, g)
        if not term:
            continue
        if g["kind"] == "contact":
            contacts.append((g, term))
        else:
            projects.append((g, term))

    # 项目线索：项目别名组 + 命中联系人组关联项目（手动标注同样补充，但不改 100 置信度）
    proj_hits = list(projects) + [({"canonical": g["project"]}, term)
                                  for g, term in contacts if g.get("project")]
    unique_projects = []
    for g, term in sorted(proj_hits, key=lambda x: -len(x[1])):
        if g["canonical"] not in unique_projects:
            unique_projects.append(g["canonical"])
            ev.append({"kind": "alias_project", "value": g["canonical"], "term": term})

    if not mark:
        uniq = {}
        for g, term in contacts:
            k = g["canonical"].lower()
            if k not in uniq or len(term) > len(uniq[k][1]):
                uniq[k] = (g, term)
        if len(uniq) > 1:
            sender = ""
            conf = 35
            source = "conflict"
            ambiguous = True
            for g, term in uniq.values():
                ev.append({"kind": "alias_contact", "value": g["canonical"], "term": term})
            ev.append({"kind": "conflict", "value": "contact"})
        elif len(uniq) == 1:
            g, term = next(iter(uniq.values()))
            sender = g["canonical"]
            conf = 72
            source = "alias"
            ev.append({"kind": "alias_contact", "value": g["canonical"], "term": term})
            known = {x.lower() for x in [g["canonical"]] + list(g.get("aliases") or [])}
            if prefix and prefix.lower() not in known:
                conf = 45
                ambiguous = True
                ev.append({"kind": "conflict", "value": "prefix"})
                ev.append({"kind": "filename", "value": prefix})
            elif prefix:
                conf = 82
                ev.append({"kind": "filename", "value": prefix})
        elif prefix:
            sender = prefix
            conf = 55
            source = "filename"
            ev.append({"kind": "filename", "value": prefix})
        if not sender and unique_projects:
            conf = max(conf, 50)
            source = "project_alias"
        elif not sender and not unique_projects:
            ev.append({"kind": "unknown", "value": ""})
        if len(unique_projects) > 1:
            ambiguous = True
            conf = min(conf, 45)
            ev.append({"kind": "conflict", "value": "project"})
        if ambiguous:
            conf = min(conf, 45)
    elif prefix and prefix.lower() != mark.lower():
        ev.append({"kind": "filename", "value": prefix})

    if len(unique_projects) == 1 or mark:
        project = unique_projects[0] if unique_projects else ""
    return {"sender": sender, "project": project, "confidence": int(conf),
            "source": source, "ambiguous": bool(ambiguous), "evidence": ev}
