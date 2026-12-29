#!/usr/bin/env python3
"""离线审计已渲染的 GitOps 清单、快照及 Helm 环境配置。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "GitOps / Helm 清单漂移、Sync-Wave 依赖拓扑与生产环境配置差异审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作静态辅助工具，不构成最终审计结论。漂移原因及删除影响需人工核实。"
PHASE = {"PreSync": D("0"), "Sync": D("1"), "PostSync": D("2")}
WAVE = "argocd.argoproj.io/sync-wave"
HOOK = "argocd.argoproj.io/hook"
STATEFUL = {"PersistentVolumeClaim", "PersistentVolume", "PVC", "StatefulSet",
            "Database", "DB", "PostgreSQL", "MySQL", "MongoDB"}
POD_PATHS = {
    "Pod": (),
    "CronJob": ("jobTemplate", "spec", "template", "spec"),
    **dict.fromkeys(("Deployment", "StatefulSet", "DaemonSet", "ReplicaSet", "Job"),
                    ("template", "spec")),
}
ZERO = D("0")
MAX = D("999999999999999999999999999999")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    value = D(token)
    return value if value else ZERO


def loads(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_float=decimal_token,
                      parse_int=decimal_token, parse_constant=decimal_token)


def validate_tree(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                raise ValueError("键必须为字符串")
            validate_tree(key)
            validate_tree(child)
    elif isinstance(value, list):
        for child in value:
            validate_tree(child)
    elif isinstance(value, str):
        if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
               or 0xd800 <= ord(c) <= 0xdfff for c in value):
            raise ValueError("文本包含控制字符或无效码位")
    elif value is None or isinstance(value, bool):
        return
    elif isinstance(value, (D, int)):
        number = D(value)
        if not number.is_finite():
            raise ValueError("非有限数")
        if number.copy_abs() > MAX and number == number.to_integral_value(rounding=ROUND_HALF_UP):
            raise ValueError("整数绝对值超过 30 位上限")
    else:
        raise ValueError("非法 JSON 值")


def integer(value, key, low=ZERO, high=MAX):
    if isinstance(value, str):
        value = decimal_token(value)
    if isinstance(value, bool) or not isinstance(value, (D, int)):
        raise ValueError(f"{key} 必须是整数")
    number = D(value)
    if not low <= number <= high or number != number.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 超界或非整数")
    return number.quantize(D("1"), rounding=ROUND_HALF_UP) if number else ZERO


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]*", value):
        raise ValueError("资源标识或类型无效")
    return value


def strings(items):
    if (not isinstance(items, list) or not all(isinstance(x, str) for x in items)
            or len(set(items)) != len(items)):
        raise ValueError("需要无重复的字符串数组")
    return items


def pointer(path, key):
    return path + "/" + str(key).replace("~", "~0").replace("/", "~1")


def differences(left, right, path):
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(left.keys() | right.keys()):
            child = pointer(path, key)
            if key not in left or key not in right:
                yield child
            else:
                yield from differences(left[key], right[key], child)
    elif isinstance(left, list) and isinstance(right, list):
        for i in range(max(len(left), len(right))):
            child = pointer(path, i)
            if i >= min(len(left), len(right)):
                yield child
            else:
                yield from differences(left[i], right[i], child)
    elif left != right or isinstance(left, bool) != isinstance(right, bool):
        yield path


def order(row):
    metadata = row.get("metadata", {})
    fields(metadata, "", "annotations")
    annotations = metadata.get("annotations", {})
    if not isinstance(annotations, dict):
        raise ValueError("annotations 必须为对象")
    phase = annotations.get(HOOK, "Sync")
    if not isinstance(phase, str) or phase not in PHASE:
        raise ValueError("hook 须为 PreSync、Sync 或 PostSync")
    return PHASE[phase], integer(annotations.get(WAVE, ZERO), "sync-wave", -MAX)


def index_resources(rows, desired):
    if not isinstance(rows, list):
        raise ValueError("资源清单必须为数组")
    result = {}
    for row in rows:
        fields(row, "id kind spec", "metadata depends_on" if desired else "stateful")
        name = identifier(row["id"])
        identifier(row["kind"])
        if name in result or not isinstance(row["spec"], dict):
            raise ValueError("资源 ID 重复或 spec 非对象")
        if type(row.get("stateful", False)) is not bool:
            raise ValueError("stateful 必须为布尔值")
        if not desired:
            images(row)
        result[name] = row
    return result


def cycles(graph):
    """显式 DFS 栈，返回回边对应的闭合路径，避免长链递归溢出。"""
    visited = set()
    active = {}
    for root in sorted(graph):
        if root in visited:
            continue
        stack = [(root, iter(graph[root]))]
        active[root] = 0
        visited.add(root)
        while stack:
            node, edges = stack[-1]
            target = next(edges, None)
            if target is None:
                stack.pop()
                del active[node]
            elif target in active:
                yield [n for n, _ in stack[active[target]:]] + [target]
            elif target not in visited:
                active[target] = len(stack)
                visited.add(target)
                stack.append((target, iter(graph[target])))


def topology(resources, alert):
    orders = {name: order(row) for name, row in resources.items()}
    graph = {}
    for name in sorted(resources):
        graph[name] = []
        for dep in sorted(strings(resources[name].get("depends_on", []))):
            identifier(dep)
            if dep not in resources:
                alert("CRITICAL", "MISSING_DEPENDENCY", name, dep)
                continue
            graph[name].append(dep)
            if orders[name] < orders[dep]:
                alert("CRITICAL", "ORDER_INVERSION", name, dep)
            elif orders[name] == orders[dep] and name != dep:
                alert("WARN", "SAME_WAVE", name, dep)
    for cycle in cycles(graph):
        alert("CRITICAL", "CYCLE", cycle[0], " -> ".join(cycle))
    return orders


def images(row, alert=None):
    """两侧均校验工作负载结构，仅期望清单传入镜像告警回调。"""
    kind = row["kind"]
    if kind not in POD_PATHS:
        return
    pod = row["spec"]
    path = "/spec"
    for key in POD_PATHS[kind]:
        if not isinstance(pod, dict):
            raise ValueError("Pod 模板必须为对象")
        pod = pod.get(key, {})
        path = pointer(path, key)
    if not isinstance(pod, dict):
        raise ValueError("Pod spec 必须为对象")
    for group in ("containers", "initContainers", "ephemeralContainers"):
        containers = pod.get(group, [])
        if not isinstance(containers, list):
            raise ValueError("容器必须为数组")
        if alert is not None and group == "containers" and not containers:
            alert("WARN", "IMAGE_UNKNOWN", row["id"], pointer(path, group))
        for i, container in enumerate(containers):
            if not isinstance(container, dict) or not isinstance(container.get("image", ""), str):
                raise ValueError("容器或 image 无效")
            if alert is not None and not re.fullmatch(
                    r"[a-zA-Z0-9][a-zA-Z0-9._:/-]*@sha256:[0-9a-f]{64}", container.get("image", "")):
                alert("WARN", "IMAGE_UNPINNED", row["id"], f"{path}/{group}/{i}/image")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        validate_tree(data)
        return audit(data)


def audit(data):
    fields(data, "environments", "policy")
    envs = data["environments"]
    fields(envs, "prod", "dev staging")
    policy = data.get("policy", {})
    fields(policy, "", "min_revisions critical_cap")
    minimum = integer(policy.get("min_revisions", 3), "min_revisions", D("1"))
    cap = integer(policy.get("critical_cap", 59), "critical_cap", high=D("100"))
    alerts = []
    schedule = []
    snapshots = {}
    for env in ("dev", "staging", "prod"):
        if env not in envs:
            continue
        item = envs[env]
        fields(item, "desired live values auto_prune revisions",
               "allowed_diff" if env != "prod" else "")
        if type(item["auto_prune"]) is not bool or not isinstance(item["values"], dict):
            raise ValueError("auto_prune 必须为布尔值，values 必须为对象")
        desired = index_resources(item["desired"], True)
        live = index_resources(item["live"], False)
        if not desired and not live:
            raise ValueError("期望和在线清单不可同时为空")
        snapshots[env] = {"values": item["values"],
                          "resources": {k: {"kind": v["kind"], "spec": v["spec"]}
                                        for k, v in desired.items()}}

        def alert(level, code, resource, detail):
            alerts.append(dict(level=level, code=code, env=env, resource=resource, detail=detail))

        revisions = integer(item["revisions"], "revisions")
        if revisions < minimum:
            alert("WARN", "LOW_RETENTION", "", f"{revisions} < {minimum}")
        orders = topology(desired, alert)
        for name in sorted(desired, key=lambda n: (orders[n], n)):
            row = desired[name]
            rank, wave = orders[name]
            phase = next(key for key in PHASE if PHASE[key] == rank)
            schedule.append(dict(env=env, resource=name, phase=phase, wave=str(wave)))
            images(row, alert)
            if name not in live:
                alert("WARN", "MISSING_LIVE", name, "在线快照缺失")
            elif row["kind"] != live[name]["kind"]:
                alert("CRITICAL", "KIND_CONFLICT", name, "同一标识的类型冲突")
            else:
                for path in differences(row["spec"], live[name]["spec"], "/spec"):
                    alert("WARN", "SPEC_DRIFT", name, path)
        for name in sorted(live.keys() - desired.keys()):
            row = live[name]
            if item["auto_prune"] and (row["kind"] in STATEFUL or row.get("stateful")):
                alert("CRITICAL", "STATEFUL_PRUNE", name, row["kind"])
            else:
                alert("WARN", "LIVE_ONLY", name, row["kind"])

    for env in ("dev", "staging"):
        if env not in snapshots:
            continue
        allowed = set(strings(envs[env].get("allowed_diff", [])))
        if any(not re.fullmatch(r"/(?:values|resources)/(?:[^~]|~[01])*", p) for p in allowed):
            raise ValueError("allowed_diff 路径无效")
        for path in differences(snapshots[env], snapshots["prod"], ""):
            if path not in allowed:
                alerts.append(dict(level="WARN", code="ENV_DIFF", env=env, resource="", detail=path))
    critical = sum((D("1") for a in alerts if a["level"] == "CRITICAL"), ZERO)
    warnings = D(len(alerts)) - critical
    score = max(ZERO, D("100") - D("25") * critical - D("5") * warnings)
    if critical:
        score = min(score, cap)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                min_revisions=str(minimum), critical_cap=str(cap),
                critical=str(critical), warnings=str(warnings), score=str(score),
                schedule=schedule, alerts=alerts)


def demo():
    rows = [
        dict(id="base", kind="Namespace", spec={}, metadata={"annotations": {WAVE: "-2"}}),
        dict(id="migrate", kind="Job", metadata={"annotations": {HOOK: "PostSync"}},
             spec={"template": {"spec": {"containers": [{"image": "db@sha256:" + "a" * 64}]}}}),
        dict(id="api", kind="Deployment", depends_on=["base", "migrate"],
             spec={"replicas": 3, "template": {"spec": {"containers": [{"image": "api:latest"}]}}}),
    ]
    live = [{k: row[k] for k in ("id", "kind", "spec")} for row in rows]
    prod_live = live[:2] + [dict(live[2], spec=dict(rows[2]["spec"], replicas=1)),
                           dict(id="storage", kind="PersistentVolumeClaim", spec={})]
    return {"environments": {
        "staging": dict(desired=rows, live=live, auto_prune=False, revisions=4, values={"audit": True}),
        "prod": dict(desired=rows, live=prod_live, auto_prune=True, revisions=2, values={"audit": False}),
    }}


def inline_pointer(path):
    """路径中的反引号不能闭合代码段，末尾反引号须与分隔符隔开。"""
    if "`" not in path:
        return f"`{path}`"
    fence = "`" * (1 + max(map(len, re.findall(r"`+", path))))
    return f"{fence} {path} {fence}"


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 同步就绪度 {report['score']} / 100",
             f"严重 {report['critical']}，警告 {report['warnings']}。",
             f"评分及阈值均为{POLICY}。最低保留 {report['min_revisions']}，严重风险封顶 {report['critical_cap']}。",
             "", "## 声明同步顺序", "", "|环境|资源|阶段|波次|", "|---|---|---|---:|"]
    lines.extend("|{env}|`{resource}`|{phase}|{wave}|".format(**row) for row in report["schedule"])
    lines.extend(["", "## 风险提示", ""])
    for a in report["alerts"]:
        resource = f" `{a['resource']}`" if a["resource"] else ""
        if a["code"] in {"MISSING_DEPENDENCY", "ORDER_INVERSION", "SAME_WAVE", "CYCLE"}:
            detail = " -> ".join(f"`{name}`" for name in a["detail"].split(" -> "))
        elif a["code"] == "ENV_DIFF" and a["detail"].startswith("/resources/"):
            detail = inline_pointer(a["detail"])
        else:
            detail = re.sub(r"([\\\x60*_{}\[\]()<>|!&])", r"\\\1", a["detail"])
        lines.append(f"- **{a['level']}** {a['code']} · {a['env']}{resource} · {detail}")
    if not report["alerts"]:
        lines.append("未发现风险。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，仅 - 表示标准输入，./- 读取文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        elif args.input == "-":
            data = loads(sys.stdin.read().removeprefix("\ufeff"))
        else:
            data = loads(Path(args.input).read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    except RecursionError:
        print("[ERROR] 输入无效，JSON 嵌套过深，请减少对象或数组的嵌套层数", file=sys.stderr)
        return 1
    except (ValueError, OSError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["critical"] != "0" else 0


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
