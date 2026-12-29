#!/usr/bin/env python3
"""离线审计 Kubernetes JSON 清单。"""
import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Kubernetes 资源配额、HPA 扩缩容、OOM 风险与 Pod 安全基线静态审计器"
POLICY = "所有风险分级与策略阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = ("仅供部署前静态辅助检查，不是准入控制器或最终审计结论。"
          "缺项按零计入已声明小计，缺限额时总量不代表实际上限。")
ZERO, ONE = D(0), D(1)
MAX_RESOURCE = D("9223372036854775807")
CALC_PRECISION = 90
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
IMAGE_DIGEST = re.compile(r"sha256:[0-9a-f]{64}|sha384:[0-9a-f]{96}|sha512:[0-9a-f]{128}")
WORK = ("Deployment", "StatefulSet", "ReplicaSet", "Pod")
HPA = "HorizontalPodAutoscaler"
RES = ("cpu", "memory")
KEYS = tuple(f"{group}.{r}" for group in ("requests", "limits") for r in RES)
UNITS = {"": ONE, "m": D(".001"), "k": D(1000), "M": D("1e6"),
         "G": D("1e9"), "T": D("1e12"), "P": D("1e15"), "E": D("1e18")}
UNITS.update({u+"i": D(1024) ** i for i, u in enumerate("KMGTPE", 1)})
SECRET = (r"(?:^|[_.-])(?:password|passwd|pwd|secret|token|api[_-]?key|"
          r"private[_-]?key|access[_-]?key|clientsecret|accesstoken)(?:[_.-]value)?$")
ENV_NAME = r"[A-Za-z_][A-Za-z0-9_.-]*"
ENV_ALIAS = re.compile(rf"\$\(({ENV_NAME})\)")


def check(ok, message="字段缺失、类型错误或超出支持范围"):
    if not ok:
        raise ValueError(message)


def check_strings(value):
    """在选择器匹配前检查全部 JSON 字符串，包括键和未参与计算的字段。"""
    if isinstance(value, str):
        check(not CONTROL.search(value), "字符串或键名含控制字符")
    elif isinstance(value, dict):
        for key, item in value.items():
            check_strings(key)
            check_strings(item)
    elif isinstance(value, list):
        for item in value:
            check_strings(item)


def obj(value, allowed=None):
    check(isinstance(value, dict))
    if allowed is not None:
        check(value.keys() <= set(allowed.split()), "存在不支持的字段")
    return value


def rows(value, required=False):
    check(isinstance(value, list) and (value or not required))
    return [obj(item) for item in value]


def name(value):
    check(isinstance(value, str) and len(value) <= 253 and
          all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x)
              for x in value.split(".")), "名称无效")
    return value


def flag(o, key):
    v = o.get(key, False)
    check(type(v) is bool, key + " 应为布尔值")
    return v


def integer(v, low=ZERO, high=D("2147483647")):
    check(type(v) in (int, D) and D(v).is_finite() and low <= D(v) <= high
          and D(v) == D(v).to_integral_value(), "整数越界或类型无效")
    return D(v).quantize(ONE).copy_abs()


def quantity(v, resource):
    check(not isinstance(v, bool) and isinstance(v, (str, int, D)))
    if isinstance(v, str):
        match = re.fullmatch(r"(-?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+))([A-Za-z]*)", v)
        check(match and match[2] in UNITS, "资源单位或格式错误")
        n, factor = D(match[1]), UNITS[match[2]]
    else:
        n, factor = D(v), ONE
    check(n.is_finite() and ZERO <= n
          and len(n.as_tuple().digits) <= 40 and n.as_tuple().exponent >= -24,
          "资源数值无效")
    if not n:
        return ZERO
    # 独立调用时也要保留完整乘积，避免在比较上限前舍掉尾数。
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = CALC_PRECISION, ROUND_HALF_UP
        converted = n * factor
        quantum = D(".001") if resource == "cpu" else ONE
        check(converted <= MAX_RESOURCE and converted == converted.quantize(quantum),
              "资源超界或精度低于毫核、整字节")
        return converted


def resources(o):
    return {r: quantity(v, r) for r, v in obj(o, "cpu memory").items()}


def put(mapping, key, value):
    check(key not in mapping, "标识、目标或字段重复")
    mapping[key] = value


def parse_hpa(s):
    ref = obj(s.get("scaleTargetRef"))
    check(ref.get("kind") in WORK[:-1])
    lo, hi = integer(s.get("minReplicas", 1), ONE), integer(s.get("maxReplicas"), ONE)
    check(lo <= hi, "HPA 副本区间倒置")
    if "metrics" in s:
        metrics = rows(s["metrics"], True)
        check(len(metrics) == 1 and "targetCPUUtilizationPercentage" not in s)
        m = metrics[0]
        resource = obj(m.get("resource"))
        target = obj(resource.get("target"))
        check(m.get("type") == "Resource" and resource.get("name") == "cpu"
              and target.get("type") == "Utilization")
        pct = target.get("averageUtilization")
    else:
        pct = s.get("targetCPUUtilizationPercentage")
    return ref["kind"], name(ref.get("name")), (lo, hi, integer(pct, ONE))


def limit_range(s):
    entries = rows(s.get("limits"), True)
    check(len(entries) == 1 and entries[0].get("type") == "Container")
    e = obj(entries[0], "type min max default defaultRequest maxLimitRequestRatio")
    rules = {k: resources(e.get(k, {})) for k in ("min", "max", "default", "defaultRequest")}
    ratios = obj(e.get("maxLimitRequestRatio", {}), "cpu memory")
    rules["ratio"] = {r: quantity(v, "cpu") for r, v in ratios.items()}
    for r in RES:
        low = rules["min"].get(r, ZERO)
        high = rules["max"].get(r, MAX_RESOURCE)
        req = rules["defaultRequest"].get(r, low)
        lim = rules["default"].get(r, high)
        check(low <= req <= lim <= high and rules["ratio"].get(r, ONE) >= ONE,
              "LimitRange 区间或默认值无效")
    return rules


def quota(s):
    obj(s, "hard")
    hard = obj(s.get("hard"))
    check(hard)
    result = {}
    for key, value in hard.items():
        key = "requests." + key if key in RES else key
        check(key in KEYS + ("pods",))
        if key == "pods":
            check(not isinstance(value, str) or re.fullmatch("[0-9]+", value))
            v = integer(D(value) if isinstance(value, str) else value)
        else:
            v = quantity(value, key.split(".")[1])
        put(result, key, v)
    return result


def labels(o):
    check(all(isinstance(k, str) and k and isinstance(v, str) for k, v in obj(o).items()))
    return o


def index(manifests):
    works, autos, ranges, quotas, budgets, ids = {}, {}, {}, {}, {}, {}
    for m in rows(manifests, True):
        meta, s = obj(m.get("metadata")), obj(m.get("spec"))
        ns, kind, ident = name(meta.get("namespace", "default")), m.get("kind"), name(meta.get("name"))
        check(kind in WORK + (HPA, "ResourceQuota", "PodDisruptionBudget", "LimitRange"),
              "不支持的 kind")
        key = f"{ns}/{kind}/{ident}"
        put(ids, key, True)
        if kind in WORK:
            template = m if kind == "Pod" else obj(s.get("template"))
            replicas = ONE if kind == "Pod" else integer(s.get("replicas", 1))
            works[key] = (ns, replicas, labels(obj(template.get("metadata", {})).get("labels", {})),
                          obj(template.get("spec")))
        elif kind == HPA:
            target, workload, settings = parse_hpa(s)
            put(autos, f"{ns}/{target}/{workload}", settings)
        elif kind == "LimitRange":
            put(ranges, ns, limit_range(s))
        elif kind == "ResourceQuota":
            quotas[key] = (ns, quota(s))
        else:
            selector = obj(s.get("selector"), "matchLabels")
            match = labels(selector.get("matchLabels", {}))
            check(match or m.get("apiVersion") == "policy/v1")
            budgets.setdefault(ns, []).append(match)
    check(works and autos.keys() <= works.keys(), "缺少工作负载或 HPA 目标")
    return works, autos, ranges, quotas, budgets


def check_security_keys(mapping, *fields):
    """只用宽松匹配识别疑似误拼，不改写键或推断其值。"""
    expected = {field.casefold(): field for field in fields}
    for key in mapping:
        if key in fields:
            continue
        folded = "".join(ch for ch in key if not ch.isspace() and unicodedata.category(ch) != "Cf")
        field = expected.get(folded.casefold())
        if field:
            raise ValueError("安全字段拼写无效，请使用 " + field)


def secret_source(source):
    ref = source.get("secretKeyRef")
    return (source.keys() == {"secretKeyRef"} and isinstance(ref, dict)
            and ref.keys() <= {"name", "key", "optional"}
            and type(ref.get("optional", False)) is bool
            and all(isinstance(ref.get(k), str) and ref[k].strip() for k in ("name", "key")))


def check_env(c, emit):
    # 只保存此前各变量的来源标记，不展开或存储凭据内容。
    from_secret = {}
    for env in rows(c.get("env", [])):
        key = env.get("name")
        check(isinstance(key, str) and re.fullmatch(ENV_NAME, key))
        if "valueFrom" in env:
            check("value" not in env and obj(env["valueFrom"]))
            backed = secret_source(env["valueFrom"])
        else:
            value = env.get("value", "")
            check(isinstance(value, str))
            alias = ENV_ALIAS.fullmatch(value)
            backed = alias is not None and from_secret.get(alias[1], False)
            if value and not backed and re.search(SECRET, key, re.I):
                emit("PLAINTEXT_SECRET", "敏感名称环境变量含疑似明文或未确认来源的引用，请核查", True)
        put(from_secret, key, backed)


def security(c, pod_context, emit):
    check_security_keys(c, "securityContext")
    ctx = obj(c.get("securityContext", {}))
    check_security_keys(ctx, "privileged", "allowPrivilegeEscalation", "runAsUser")
    if flag(ctx, "privileged"):
        emit("PRIVILEGED", "容器启用特权模式", True)
    if flag(ctx, "allowPrivilegeEscalation"):
        emit("PRIVILEGE_ESCALATION", "显式允许提权")
    if "runAsUser" in ctx or "runAsUser" in pod_context:
        if integer(ctx.get("runAsUser", pod_context.get("runAsUser")), high=D("4294967295")) == ZERO:
            emit("ROOT_UID", "显式以 UID 0 运行", True)
    image = c.get("image")
    check(isinstance(image, str))
    ref, separator, digest = image.partition("@")
    check(re.fullmatch(r"[A-Za-z0-9._:/-]+", ref))
    if separator:
        check(IMAGE_DIGEST.fullmatch(digest), "镜像摘要算法、长度或编码无效")
    leaf = ref.rsplit("/", 1)[-1]
    check(leaf and not leaf.endswith(":"))
    if not separator and (":" not in leaf or leaf.endswith(":latest")):
        emit("LATEST_IMAGE", "镜像显式或隐式使用 latest")
    check_env(c, emit)


def size(c, rules, cpu_hpa, emit):
    data = obj(c.get("resources", {}), "requests limits")
    req, lim = (resources(data.get(k, {})) for k in ("requests", "limits"))
    values = {}
    for r in RES:
        if not req.get(r):
            emit("MISSING_" + r.upper() + "_REQUEST", f"{r} request 未显式声明正值")
            if cpu_hpa and r == "cpu":
                emit("HPA_CPU_REQUEST", "CPU 利用率扩缩容缺少显式正 CPU request", True)
        if not lim.get(r):
            emit("MISSING_" + r.upper() + "_LIMIT", f"{r} limit 缺失或为零" +
                 ("，有 OOM 连锁风险" if r == "memory" else ""), r == "memory")
        q = req.get(r, lim.get(r, rules.get("defaultRequest", {}).get(r, ZERO)))
        l = lim.get(r, rules.get("default", {}).get(r, ZERO))
        if (r in lim or r in rules.get("default", {})) and q > l:
            emit("REQUEST_OVER_LIMIT", f"{r} request 超过 limit", True)
        minimum, maximum, ratio = (rules.get(k, {}).get(r) for k in ("min", "max", "ratio"))
        if ((minimum is not None and q < minimum) or
                (maximum is not None and (not l or l > maximum or q > maximum)) or
                (ratio is not None and (not q or not l or l > q * ratio))):
            emit("LIMIT_RANGE", f"{r} 不满足 LimitRange", True)
        values["requests."+r], values["limits."+r] = q, l
    return values


def empty():
    return dict.fromkeys(KEYS + ("pods",), ZERO)


def pod_size(pod, rules, scaled, alert, key):
    check(not {"resources", "overhead", "ephemeralContainers"}.intersection(pod))
    check_security_keys(pod, "hostNetwork", "hostPID", "securityContext")
    ctx = obj(pod.get("securityContext", {}))
    check_security_keys(ctx, "runAsUser")
    if "runAsUser" in ctx:
        integer(ctx["runAsUser"], high=D("4294967295"))
    for field in ("hostNetwork", "hostPID"):
        if flag(pod, field):
            alert(key, field.upper(), "启用 " + field, True)
    volumes = {}
    for v in rows(pod.get("volumes", [])):
        check_security_keys(v, "hostPath")
        put(volumes, name(v.get("name")), True)
        if "hostPath" in v:
            path = obj(v["hostPath"]).get("path")
            check(isinstance(path, str) and path.startswith("/"))
            alert(key, "HOST_PATH", "声明宿主机目录卷 " + v["name"], True)

    app, init, containers = empty(), empty(), {}
    complete_cpu = True
    guaranteed = True
    for group in ("containers", "initContainers"):
        for c in rows(pod.get(group, []), group == "containers"):
            ident = name(c.get("name"))
            check("restartPolicy" not in c, "暂不支持可重启初始化容器")
            location = key + "/" + ident

            def emit(code, message, critical=False):
                alert(location, code, message, critical)

            security(c, ctx, emit)
            values = size(c, rules, scaled and group == "containers", emit)
            if group == "containers":
                complete_cpu &= values["limits.cpu"] > ZERO
            put(containers, ident, values)
            for r in RES:
                guaranteed &= ZERO < values["requests."+r] == values["limits."+r]
            for k, value in values.items():
                if group == "containers":
                    app[k] += value
                else:
                    init[k] = max(init[k], value)
    per = {k: max(app[k], init[k]) for k in KEYS}
    qos = "Guaranteed" if guaranteed else "Burstable" if any(per.values()) else "BestEffort"
    if not guaranteed:
        alert(key, "QOS_DOWNGRADE", "QoS 为 " + qos + "，未达到 Guaranteed")
    if scaled and complete_cpu and app["requests.cpu"] * scaled > app["limits.cpu"] * D(100):
        alert(key, "HPA_TARGET_OVER_LIMIT", "目标 CPU 用量高于普通容器 CPU 限额合计")
    return dict(per, pods=ONE), qos, containers


def audit(data):
    check_strings(data)
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = CALC_PRECISION, ROUND_HALF_UP
        return plain(calculate(data))


def calculate(data):
    obj(data, "production nodes manifests")
    prod = flag(data, "production")
    capacity, nodes = dict.fromkeys(RES, ZERO), {}
    for node in rows(data.get("nodes"), True):
        obj(node, "name allocatable")
        alloc = resources(node.get("allocatable"))
        put(nodes, name(node.get("name")), alloc)
        for r in RES:
            check(alloc.get(r), "节点须有正 CPU 与内存容量")
            capacity[r] += alloc[r]
    works, autos, ranges, quotas, budgets = index(data.get("manifests"))
    alerts, results, namespaces = [], [], {}
    totals = {"current": empty(), "peak": empty()}

    def alert(location, code, message, critical=False):
        alerts.append(dict(level="CRITICAL" if critical else "WARN", code=code,
                           location=location, message=message))

    for key, (ns, count, tags, pod) in works.items():
        lo, hi, pct = autos.get(key, (None, None, None))
        if pct and not lo <= count <= hi:
            alert(key, "HPA_RANGE", "声明副本不在 HPA 区间内")
        protected = any(sel.items() <= tags.items() for sel in budgets.get(ns, []))
        if prod and (count == ONE or lo == ONE) and not protected:
            alert(key, "SINGLE_REPLICA", "生产单副本或扩缩下限为一，未匹配 PDB")
        per, qos, containers = pod_size(pod, ranges.get(ns, {}), pct, alert, key)
        results.append(dict(id=key, replicas=count, minReplicas=lo, maxReplicas=hi,
                            targetCPUUtilizationPercentage=pct, pdb=protected, qos=qos,
                            perPod=per, containers=containers))
        local = namespaces.setdefault(ns, {"current": empty(), "peak": empty()})
        for phase, n in (("current", count), ("peak", max(count, hi or count))):
            for k, v in per.items():
                totals[phase][k] += n * v
                local[phase][k] += n * v

    for phase, usage in totals.items():
        for k in KEYS:
            if usage[k] > capacity[k.split(".")[1]]:
                alert("cluster/"+phase, "CAPACITY_EXCEEDED", k + " 超出节点合计可分配量",
                      k.startswith("requests."))
    for key, (ns, hard) in quotas.items():
        for phase, usage in namespaces.get(ns, {}).items():
            for k, bound in hard.items():
                if usage[k] > bound:
                    alert(key+"/"+phase, "QUOTA_EXCEEDED",
                          f"{k} 合计 {plain(usage[k])} 超过配额 {plain(bound)}", True)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, production=prod,
                allocatable=capacity, totals=totals, namespaces=namespaces,
                workloads=results, alerts=alerts)


def plain(v):
    if isinstance(v, D):
        return format(v.normalize(), "f") if v else "0"
    if isinstance(v, dict):
        return {k: plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [plain(x) for x in v]
    return v


def markdown(report):
    cap = report["allocatable"]
    lines = ["# " + TITLE, "", POLICY, "", NOTICE, "", "## 集群资源",
             f"可分配 CPU {cap['cpu']} 核，内存 {cap['memory']} 字节。",
             "", "|范围|Pod 数|请求核|请求字节|限制核|限制字节|", "|---|---:|---:|---:|---:|---:|"]
    for phase, label in (("current", "当前"), ("peak", "峰值")):
        usage = report["totals"][phase]
        lines.append("|" + "|".join([label, usage["pods"]] + [usage[k] for k in KEYS]) + "|")
    lines += ["", "## 工作负载", "", "|对象|QoS|副本|HPA 范围|目标 CPU|PDB 匹配|",
              "|---|---|---:|---|---|---|"]
    for w in report["workloads"]:
        span, target = "—", "—"
        if w["maxReplicas"]:
            span = w["minReplicas"] + " 至 " + w["maxReplicas"]
            target = w["targetCPUUtilizationPercentage"] + "%"
        lines.append(f"|{w['id']}|{w['qos']}|{w['replicas']}|{span}|{target}|"
                     + ("是" if w["pdb"] else "否") + "|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['location']}　{a['message']}"
                 for a in report["alerts"])
    if not report["alerts"]:
        lines.append("未发现规则范围内的风险。")
    return "\n".join(lines)


def demo():
    pair = dict(cpu="250m", memory="128Mi")
    good = dict(name="worker", image="worker:v2", resources=dict(requests=pair, limits=pair))
    bad = dict(name="proxy", image="proxy:latest", securityContext=dict(privileged=True),
               resources=dict(requests=dict(memory="64Mi")))
    return dict(production=True, nodes=[dict(name="node-a", allocatable=dict(cpu="2", memory="2Gi"))],
                manifests=[
                    dict(kind="Pod", metadata=dict(name="worker"), spec=dict(containers=[good])),
                    dict(kind="Deployment", metadata=dict(name="web"),
                         spec=dict(replicas=1, template=dict(spec=dict(containers=[good, bad])))),
                    dict(kind=HPA, metadata=dict(name="scale"),
                         spec=dict(scaleTargetRef=dict(kind="Deployment", name="web"),
                                   maxReplicas=5, targetCPUUtilizationPercentage=75)),
                    dict(kind="ResourceQuota", metadata=dict(name="budget"), spec=dict(hard=dict(pods="5")))
                ])


def unique(pairs):
    result = {}
    for k, v in pairs:
        put(result, k, v)
    return result


def number(token):
    check(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token) and len(token) <= 40,
          "须使用有限普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_float=number, parse_int=number, parse_constant=number)
        report = audit(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as error:
        reason = str(error) if type(error) is ValueError else "无法读取或解析清单"
        print("输入无效，" + reason, file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
