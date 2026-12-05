#!/usr/bin/env python3
"""统一读计划：配置 JSON 与 plan.json 两种入口，统一成同一份任务结构。

为什么单独一个文件：前锋线、资源图、单代号图三个脚本的读入逻辑
（字段别名 pred/preds、日期换算成 es/ef 偏移、有没有紧前关系决定跑不跑 CPM）
完全一样，抄三份必然有一天改一处忘两处。

统一后的任务字段（其余字段原样保留）：
    id / name / dur / preds     原始
    es / ef                     距开工日的天数偏移（0 基：start+es = 开始日，start+ef = 完成日）
    tf / critical               有紧前关系时由 CPM 算出，否则为 0 / False
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_engine as pe  # noqa: E402


def _from_config(cfg_path, template=None):
    doc = json.load(open(cfg_path, encoding="utf-8"))
    # 容错：把 plan.json 当位置参数传进来（很自然，但原先会走配置分支，
    # 报"缺少开工日期"，把真因藏起来）。配置模板没有 tasks 键，不会误判。
    if isinstance(doc, dict) and isinstance(doc.get("tasks"), list) and doc["tasks"]:
        return _from_plan(cfg_path)
    cfg = doc
    # 配置里的 template 是相对配置文件所在目录写的，得把目录带上
    cfg.setdefault("_cfg_dir", str(Path(cfg_path).resolve().parent))
    tasks, cal, tc, tp, issues, nrows = pe.prepare(cfg, template)
    start = pe.parse_date(cfg.get("start_date"))
    return tasks, cfg, start, list(issues), tc


def _from_plan(plan_path):
    doc = json.load(open(plan_path, encoding="utf-8"))
    cfg = dict(doc.get("meta") or {})
    issues = []
    tasks = []
    for raw in doc.get("tasks") or []:
        t = dict(raw)
        # import_plan 写出来的字段叫 pred，plan_engine 里叫 preds，两种都收；
        # import_plan 的每条形如 {"id":"1","type":"FS","lag":0}，
        # 直接 list() 会得到 4 个键，下游按 [id,type,lag] 解包就崩（实测网络图报
        # "too many values to unpack"）。这里统一成三元组。
        raw_preds = t.get("preds") or t.get("pred") or []
        preds = []
        for p in raw_preds:
            if isinstance(p, dict):
                pid = p.get("id") or p.get("pred") or p.get("pred_id")
                if not pid:
                    continue
                preds.append([str(pid), str(p.get("type") or "FS"),
                              float(p.get("lag") or 0)])
            else:
                p = list(p)
                pid = p[0] if p else None
                if not pid:
                    continue
                preds.append([str(pid),
                              str(p[1]) if len(p) > 1 and p[1] else "FS",
                              float(p[2]) if len(p) > 2 and p[2] is not None else 0.0])
        t["preds"] = preds
        s = pe.parse_date(t.get("start"))
        e = pe.parse_date(t.get("end"))
        if not s:
            continue
        if not e:
            e = s + timedelta(days=max(int(t.get("dur") or 1), 1) - 1)
        t["_s"], t["_e"] = s, e
        t["dur"] = float(max((e - s).days + 1, 1))
        t["id"] = str(t.get("id") or ("T%d" % (len(tasks) + 1)))
        # 下游（fold_tasks / 资源图 / 台账）按 prepare 的完整字段表取值，
        # 外部 plan.json 通常只有 id/name/start/end/dur/pred。这里补齐空壳，
        # 缺的填"没有"，不填 0 顶替——0 人 0 方量会被当成真实数据算进资源峰值。
        t.setdefault("tf", 0.0)
        t.setdefault("critical", False)
        t.setdefault("ls", t.get("es", 0.0))
        t.setdefault("lf", t.get("ef", 0.0))
        t.setdefault("ff", 0.0)
        t.setdefault("qty", None)
        t.setdefault("unit", "")
        t.setdefault("cat", "")
        t.setdefault("level", 0)
        t.setdefault("building", "")
        t.setdefault("prod", None)
        t.setdefault("crew", None)
        tasks.append(t)
    if not tasks:
        sys.exit("plan.json 里没有可用任务（每项至少要 name + start）")

    start = min(t["_s"] for t in tasks)
    for t in tasks:
        t["es"] = float((t["_s"] - start).days)
        t["ef"] = float((t["_e"] - start).days + 1)

    # 有紧前关系就重算一遍：关键线路和总时差必须由逻辑推演得出，
    # 不能拿文件里手填的值当准——那份表的日期常常是"拍的"。
    if any(t["preds"] for t in tasks):
        backup = {t["id"]: (t["es"], t["ef"]) for t in tasks}
        for t in tasks:
            t["es"], t["ef"] = 0.0, t["dur"]
        try:
            tc = pe.cpm(tasks)[0]
            # CPM 得到的是相对天数，按它重新对齐到真实日期
            for t in tasks:
                t["_s"] = start + timedelta(days=int(round(t["es"])))
                t["_e"] = start + timedelta(days=int(round(t["ef"])))
        except Exception as exc:  # noqa: BLE001
            for t in tasks:
                t["es"], t["ef"] = backup[t["id"]]
            issues.append("plan.json 逻辑推演失败（%s），按文件里的日期出图" % exc)
    else:
        issues.append("plan.json 没有紧前关系：判不出关键线路与总时差，"
                      "图上全部按非关键处理；要判请先 import_plan.py --infer")
    tc = max(t["ef"] for t in tasks)
    return tasks, cfg, start, issues, tc


def load(config=None, plan=None, template=None):
    """统一入口。config 优先。返回 (tasks, cfg, start, issues, tc)。"""
    if config:
        return _from_config(config, template)
    if plan:
        return _from_plan(plan)
    raise ValueError("要么给配置 JSON，要么给 plan.json")


def order_rows(tasks, cfg, mode="building"):
    """行序：前期 → 各栋全流程 → 室外 → 验收移交。

    按栋成组后，同栋上下工序相邻，虚箭线只跨一两行；
    若按"分部"排（所有栋的基础在一起），栋内依赖就会跨十几行，图面成栅栏。
    """
    names = [x.get("name", "") for x in (cfg.get("buildings") or [])]

    def chapter(t):
        parts = tuple(int(x) for x in str(t.get("wbs", "")).split(".") if x.isdigit())
        return (parts, t["es"], -t["dur"])

    def building(t):
        parts = tuple(int(x) for x in str(t.get("wbs", "")).split(".") if x.isdigit())
        c1 = parts[0] if parts else 0
        b = t.get("building") or ""
        if c1 <= 2:
            g = 0
        elif c1 == 3:
            g = (names.index(b) + 1) if b in names else len(names) + 1
        else:
            g = len(names) + 2
        return (g, parts, t["es"], -t["dur"])

    return sorted(tasks, key=chapter if mode == "chapter" else building)
