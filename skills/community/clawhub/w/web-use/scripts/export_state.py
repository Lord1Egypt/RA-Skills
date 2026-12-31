#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""export_state — 增量导出的「去重状态」与「列结构快照」（幂等 + 漂移检测）。

任何周期性导出都需要这两件事：
1. **去重（幂等）**：记住已导出的唯一标识，重复运行不产生重复数据；失败的 ID 不写入，
   下次自动重试。
2. **列漂移检测**：记住上次导出的列结构，网页/接口新增或删除列时报警（下游 schema 依赖时
   用严格模式中止）。

用法
====
    from export_state import ExportState, ColumnSnapshot

    st = ExportState(".export_state.json")
    pending = st.pending(all_ids)          # 过滤掉已导出的
    ...
    st.mark(exported_ids)                  # 只标记真正写出的
    st.add_run(date="2026-09-17", pending=3, done=3, files=["a.xlsx"])
    st.save()

    snap = ColumnSnapshot(".column_snapshot.json")
    drift = snap.detect("demo", visible_fields)   # Drift 命名元组
    if drift.changed and strict: sys.exit(...)
    snap.update("demo", visible_fields)           # 导出成功后更新

命令行：
    python3 export_state.py --selftest                 # 自测
    python3 export_state.py --show .export_state.json  # 查看状态摘要
"""
import json
import os
import sys
import tempfile
from collections import namedtuple

# ---------------------------------------------------------------------------
# 原子 JSON 读写
# ---------------------------------------------------------------------------
def load_json(path, default=None):
    """读 JSON 文件；不存在或解析失败时返回 default（不抛异常，导出工具要能自愈）。"""
    if default is None:
        default = {}
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return default
    return data if isinstance(data, type(default)) else default


def save_json_atomic(path, data):
    """原子写 JSON：先写同目录临时文件再 os.replace，避免中途崩溃留下截断文件。"""
    d = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return path


# ---------------------------------------------------------------------------
# 去重状态
# ---------------------------------------------------------------------------
class ExportState(object):
    """已导出 ID 集合 + 运行历史，落盘为单个 JSON。

    文件格式：{"exported_ids": [...], "runs": [{date, pending, done, files, ts}, ...]}
    """

    def __init__(self, path, keep_runs=60, strict=False):
        self.path = path
        self.keep_runs = keep_runs
        if strict and os.path.exists(path):
            with open(path, encoding="utf-8") as stream:
                data = json.load(stream)
            if (not isinstance(data, dict) or not isinstance(data.get("exported_ids"), list)
                    or not all(isinstance(k, str) and k.strip() for k in data["exported_ids"])
                    or not isinstance(data.get("runs", []), list)):
                raise ValueError("增量状态格式错误，请先恢复有效的状态文件")
        else:
            data = load_json(path, {})
        ids = data.get("exported_ids")
        runs = data.get("runs")
        self.exported = set(ids) if isinstance(ids, list) else set()
        self.runs = runs if isinstance(runs, list) else []

    # -- 查询 ---------------------------------------------------------------
    def __contains__(self, item):
        return str(item) in self.exported

    def __len__(self):
        return len(self.exported)

    def pending(self, ids):
        """过滤出尚未导出的 ID（保持原顺序、去重）。"""
        out, seen = [], set()
        for x in ids or []:
            k = str(x)
            if not k or k in self.exported or k in seen:
                continue
            seen.add(k)
            out.append(k)
        return out

    # -- 变更 ---------------------------------------------------------------
    def mark(self, ids):
        """标记已导出（在 save() 之前只改内存）。返回新增个数。"""
        before = len(self.exported)
        self.exported.update(str(x) for x in (ids or []) if str(x))
        return len(self.exported) - before

    def add_run(self, date=None, pending=0, done=0, files=None, note=None):
        """追加一条运行记录。"""
        import datetime as _dt
        self.runs.append({
            "date": date or _dt.date.today().strftime("%Y-%m-%d"),
            "pending": pending,
            "done": done,
            "files": [os.path.basename(f) for f in (files or [])],
            "ts": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": note,
        })

    def save(self):
        """落盘（原子写）。"""
        self.runs = self.runs[-self.keep_runs:] if self.keep_runs else self.runs
        return save_json_atomic(self.path, {
            "exported_ids": sorted(self.exported),
            "runs": [r for r in self.runs],
        })

    def summary(self):
        last = self.runs[-1] if self.runs else {}
        return "已导出 %d 个 ID，历史运行 %d 次，最近: %s" % (
            len(self.exported), len(self.runs), last.get("ts", "-"))


def _row_id(row, index):
    if index is None:
        # 兼容旧项目在 id_column 留空时使用的整行指纹。
        import hashlib
        return hashlib.md5("\x1f".join(row).encode("utf-8")).hexdigest()
    key = str(row[index]).strip() if index < len(row) and row[index] is not None else ""
    if not key:
        raise ValueError("增量导出遇到空 ID，请检查唯一标识列")
    return key


def index_rows(rows, columns, id_column):
    """按输出列生成保序 ID 索引，相同 ID 的不同内容必须先人工核对。"""
    if not id_column:
        index = None
    elif columns.count(id_column) == 1:
        index = columns.index(id_column)
    else:
        raise ValueError("增量导出需在输出中包含唯一的 ID 列：%s" % id_column)
    unique = {}
    for row in rows:
        key = _row_id(row, index)
        if key in unique and unique[key] != row:
            raise ValueError("同一 ID 对应不同数据，请核对唯一标识列")
        unique[key] = row
    return unique, index


def pending_rows(state, rows, columns, id_column):
    unique, index = index_rows(rows, columns, id_column)
    return [row for key, row in unique.items() if key not in state], index


def write_verified(path, headers, rows, sheet_name, state=None, id_index=None):
    """同目录写入与回读，核验完成后才替换目标文件并用实读 ID 更新状态。"""
    import xlsx_lite
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".xlsx")
    os.close(fd)
    try:
        xlsx_lite.write_xlsx(tmp, headers, rows, sheet_name=sheet_name)
        actual_headers, actual_rows = xlsx_lite.read_xlsx(tmp)
        if actual_headers != headers or len(actual_rows) != len(rows):
            raise ValueError("工作簿回读失败：表头或行数不一致")
        for number, (actual, expected) in enumerate(zip(actual_rows, rows), 2):
            if actual != expected:
                raise ValueError("工作簿回读失败：第 %d 行与预期不一致" % number)
        if state is not None:
            keys = [_row_id(row, id_index) for row in actual_rows]
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    if state is not None:
        state.mark(keys)
        state.add_run(pending=len(rows), done=len(keys), files=[path])
        state.save()


# ---------------------------------------------------------------------------
# 列结构快照 / 漂移检测
# ---------------------------------------------------------------------------
Drift = namedtuple("Drift", "changed added removed is_new prev_count curr_count")


class ColumnSnapshot(object):
    """记录每个数据源（视图 / 接口 / 报表）的列结构，检测新增 / 移除列。

    文件格式：{"<key>": {"columns": [...], "count": n, "updated": "..."}}
    """

    def __init__(self, path):
        self.path = path
        self.data = load_json(path, {})

    def detect(self, key, columns):
        """对比当前列与快照，返回 Drift。

        is_new=True 表示首次见到该 key（不算漂移）。
        """
        columns = list(columns or [])
        curr = set(columns)
        prev_entry = self.data.get(str(key))
        if prev_entry is None:
            return Drift(False, set(), set(), True, 0, len(columns))
        prev = list(prev_entry.get("columns", []))
        added, removed = curr - set(prev), set(prev) - curr
        return Drift(bool(added or removed), added, removed, False, len(prev), len(columns))

    def update(self, key, columns):
        """更新快照并落盘（导出成功后调用，用本次实际导出的列做基准）。"""
        import datetime as _dt
        columns = list(columns or [])
        self.data[str(key)] = {
            "columns": columns,
            "count": len(columns),
            "updated": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        return save_json_atomic(self.path, self.data)

    def describe(self, key, drift, limit=8):
        """把 Drift 渲染成人类可读的多行文本（用于日志/告警）。"""
        if drift.is_new:
            return "%s: 新数据源，列 %d 个（已建立基线）" % (key, drift.curr_count)
        if not drift.changed:
            return "%s: 列无变化（%d 列）" % (key, drift.curr_count)
        lines = ["%s: 列 %d -> %d [变化!]" % (key, drift.prev_count, drift.curr_count)]
        if drift.added:
            lines.append("  + 新增 %d: %s" % (len(drift.added), ", ".join(sorted(drift.added)[:limit])))
        if drift.removed:
            lines.append("  - 移除 %d: %s" % (len(drift.removed), ", ".join(sorted(drift.removed)[:limit])))
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# 运行日志（可选）
# ---------------------------------------------------------------------------
def append_log(path, line):
    """追加一行时间戳日志；写失败静默忽略（日志不能拖垮主流程）。"""
    try:
        import datetime as _dt
        d = os.path.dirname(os.path.abspath(path))
        if d:
            os.makedirs(d, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write("%s | %s\n" % (_dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), line))
    except Exception:
        pass


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _selftest():
    import shutil
    tmp = tempfile.mkdtemp(prefix="export_state_")
    try:
        st = ExportState(os.path.join(tmp, ".export_state.json"))
        assert st.pending(["a", "b", "a", ""]) == ["a", "b"]
        assert st.mark(["a"]) == 1
        assert st.pending(["a", "b"]) == ["b"]
        st.add_run(pending=2, done=1, files=["x.xlsx"])
        st.save()
        st2 = ExportState(os.path.join(tmp, ".export_state.json"))
        assert st2.exported == {"a"} and len(st2.runs) == 1

        snap = ColumnSnapshot(os.path.join(tmp, ".column_snapshot.json"))
        d1 = snap.detect("demo", ["f1", "f2"])
        assert d1.is_new and not d1.changed
        snap.update("demo", ["f1", "f2"])
        d2 = snap.detect("demo", ["f1", "f3"])
        assert d2.changed and d2.added == {"f3"} and d2.removed == {"f2"}
        assert "变化" in snap.describe("demo", d2)
        print("export_state selftest OK")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--selftest" in args:
        _selftest()
    elif "--show" in args:
        i = args.index("--show")
        path = args[i + 1] if len(args) > i + 1 else ".export_state.json"
        print(ExportState(path).summary())
    else:
        print(__doc__)
