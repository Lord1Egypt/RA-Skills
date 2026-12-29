# -*- coding: utf-8 -*-
"""分层依赖检查器：扫描 #include，按目录判层，报告越层依赖。

用法：
    python check_layers.py check --root <project> --config <layers.json> [--format text|md|json]
    python check_layers.py sample --out <layers.json>

配置格式（JSON）：
{
  "layers": [
    {"name": "App",     "prefix": ["app/", "src/app/"], "allow": ["Service", "HAL", "Driver"]},
    {"name": "Service", "prefix": ["service/"],         "allow": ["HAL", "Driver"]},
    {"name": "HAL",     "prefix": ["hal/"],             "allow": ["Driver"]},
    {"name": "Driver",  "prefix": ["driver/", "bsp/"],  "allow": []}
  ],
  "external_ok": ["std", "cmsis", "hal", "driver", "freertos", "esp", "nrf", "rtthread"]
}

判据：源文件的层 -> include 所属层；目标层不在 allow 里 -> 越层报错。
external_ok 里的头（标准库/RTOS/厂商库）不参与判层。识别不了的 include 记为 unknown，
默认不报（宁漏勿误）；--strict-unknown 才报。
退出码：0=无越层；1=发现越层；2=配置或路径错误。
"""
import argparse
import io
import json
import os
import re
import sys

INCLUDE_RE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', re.M)
# 条件编译：只识别能确定真假的常量条件，宏条件保守放行（宁可报错不漏报）
IF0_RE = re.compile(r'^\s*#\s*if\s+0\s*(?://.*)?$')
IF1_RE = re.compile(r'^\s*#\s*if\s+1\s*(?://.*)?$')
IF_ANY_RE = re.compile(r'^\s*#\s*if(?:def|ndef)?\s+')
ELIF0_RE = re.compile(r'^\s*#\s*elif\s+0\s*(?://.*)?$')
ELIF1_RE = re.compile(r'^\s*#\s*elif\s+1\s*(?://.*)?$')
ELIF_ANY_RE = re.compile(r'^\s*#\s*elif\s+')
ENDIF_RE = re.compile(r'^\s*#\s*endif\b')
ELSE_RE = re.compile(r'^\s*#\s*else\b')
# 剥离注释：块注释跨行，行注释到行尾。用于避免注释里的伪 include 被当真依赖。
BLOCK_COMMENT_RE = re.compile(r'/\*.*?\*/', re.S)
LINE_COMMENT_RE = re.compile(r'//[^\n]*')


def strip_comments(text):
    """保留行数（块注释内的换行替换成换行），这样行号仍准确。"""
    def keep_newlines(m):
        return "\n" * m.group(0).count("\n")
    text = BLOCK_COMMENT_RE.sub(keep_newlines, text)
    return LINE_COMMENT_RE.sub("", text)


def validate_config(cfg):
    """配置校验：宁可明确报错，也不静默假绿。返回错误列表。"""
    errs = []
    layers = cfg.get("layers")
    if not isinstance(layers, list) or not layers:
        return ["layers 为空或不是数组——没有任何层规则，检查会静默全绿"]
    names = [lay.get("name") for lay in layers]
    if any(not n for n in names):
        errs.append("存在无名层（name 缺失）")
    dup = sorted({n for n in names if names.count(n) > 1 and n})
    if dup:
        errs.append("层名重复: %s" % dup)
    known = set(names)
    for lay in layers:
        if not lay.get("prefix"):
            errs.append("层 %s 无 prefix——永远匹配不到" % lay.get("name"))
        unknown = set(lay.get("allow", [])) - known
        if unknown:
            errs.append("层 %s 的 allow 引用未定义层: %s" % (lay.get("name"), sorted(unknown)))
    return errs


def dead_include_lines(text):
    """返回确定不会编译的 include 行号集合（条件编译死分支内）。

    状态机：栈元素 = (active, taken)
      active = 当前分支是否会被编译
      taken  = 本组 #if 是否已有分支确定命中（#if 1 / #elif 1）
    规则：
      #if 0      -> active=False, taken=False
      #if 1      -> active=True,  taken=True
      #if 宏     -> active=True,  taken=False（保守：else 分支也查）
      #elif 0    -> active=False（不改变 taken）
      #elif 1    -> active=not taken；若 active 则 taken=True
      #elif 宏   -> active=not taken（保守，不改变 taken）
      #else      -> active=not taken
      #endif     -> pop
    只有 active=False 的分支里的 include 算死代码。
    """
    dead = set()
    stack = []  # list of [active, taken]
    for lineno, line in enumerate(text.splitlines(), 1):
        if IF0_RE.match(line):
            stack.append([False, False])
        elif IF1_RE.match(line):
            stack.append([True, True])
        elif IF_ANY_RE.match(line):
            stack.append([True, False])  # 宏条件：本分支查，else 也查
        elif ELIF0_RE.match(line) and stack:
            stack[-1][0] = False
        elif ELIF1_RE.match(line) and stack:
            act = not stack[-1][1]
            stack[-1][0] = act
            if act:
                stack[-1][1] = True
        elif ELIF_ANY_RE.match(line) and stack:
            stack[-1][0] = not stack[-1][1]
        elif ELSE_RE.match(line) and stack:
            stack[-1][0] = not stack[-1][1]
        elif ENDIF_RE.match(line) and stack:
            stack.pop()
        elif INCLUDE_RE.match(line) and any(not act for act, _ in stack):
            dead.add(lineno)
    return dead


def normalize_include(inc, src_rel):
    """把相对 include 归一化到项目根相对路径。

    driver/ringbuf.c 里的 "../hal/gpio.h" -> "hal/gpio.h"，才能正确判层。
    归一化失败（如绝对路径）原样返回，由后续 unknown 逻辑兜底。
    """
    norm = inc.replace("\\", "/")
    if not norm.startswith("../") and not norm.startswith("./"):
        return norm
    src_dir = os.path.dirname(src_rel.replace("\\", "/"))
    parts = src_dir.split("/") if src_dir else []
    for seg in norm.split("/"):
        if seg == "..":
            if parts:
                parts.pop()
        elif seg in ("", "."):
            continue
        else:
            parts.append(seg)
    return "/".join(parts)
SAMPLE = {
    "layers": [
        {"name": "App", "prefix": ["app/", "src/app/"],
         "allow": ["Service", "HAL", "Driver"]},
        {"name": "Service", "prefix": ["service/", "src/service/"],
         "allow": ["HAL", "Driver"]},
        {"name": "HAL", "prefix": ["hal/", "src/hal/"], "allow": ["Driver"]},
        {"name": "Driver", "prefix": ["driver/", "bsp/", "src/driver/"], "allow": []}
    ],
    "external_ok": ["std", "cmsis", "hal", "driver", "freertos", "esp", "nrf",
                    "rtthread", "stm32", "gd32", "nrf5", "esp32"]
}
SRC_EXT = (".c", ".h", ".cc", ".cpp", ".hpp")


def load_json(path):
    with io.open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def layer_of(rel, cfg):
    rel = rel.replace("\\", "/")
    for lay in cfg["layers"]:
        for pre in lay["prefix"]:
            if rel.startswith(pre):
                return lay["name"]
    return None


def internal_layers(cfg):
    """本配置里声明的层名集合（小写）——判层优先于外部白名单。

    关键修复：external_ok 里若有 hal/driver 这类既是外部库名、又是本项目层名的词，
    必须让"能判到内部层"优先，否则所有指向 HAL/Driver 的 include 会被当成外部库
    直接跳过，越层检查静默失效（实测 driver -> hal 漏报）。
    """
    return {lay["name"].lower() for lay in cfg["layers"]}


def is_external(inc, cfg):
    head = inc.split("/")[0].lower()
    base = head.split(".")[0]
    ext = cfg.get("external_ok", [])
    # 先看是否能判成内部层：能判层就不算外部
    for lay in cfg["layers"]:
        norm = inc.replace("\\", "/")
        for pre in lay["prefix"]:
            if norm.startswith(pre):
                return False
    if head in internal_layers(cfg) or base in internal_layers(cfg):
        return False
    return head in ext or base in ext


def allow_map(cfg):
    # 同层引用天然合法（如 driver/ringbuf.c include driver/ringbuf.h），
    # 不必在 allow 里写自己。外部白名单修复后这类引用不再被吞，必须显式放行。
    return {lay["name"]: set(lay.get("allow", [])) | {lay["name"]}
            for lay in cfg["layers"]}


def scan(root, cfg):
    amap = allow_map(cfg)
    viol, unknown = [], []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in (".git", "build", "out", "__pycache__", ".state")]
        for fn in filenames:
            if not fn.endswith(SRC_EXT):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace("\\", "/")
            src_layer = layer_of(rel, cfg)
            if src_layer is None:
                continue
            text = io.open(full, encoding="utf-8", errors="ignore").read()
            clean = strip_comments(text)  # 注释里的伪 include 不算依赖；行数保持不变
            dead = dead_include_lines(clean)
            for m in INCLUDE_RE.finditer(clean):
                line = clean.count("\n", 0, m.start()) + 1
                inc = m.group(1)
                if line in dead:
                    continue  # 条件编译死分支里的 include 不算依赖
                norm_inc = normalize_include(inc, rel)
                if is_external(norm_inc, cfg):
                    continue
                tgt_layer = layer_of(norm_inc, cfg)
                if tgt_layer is None:
                    unknown.append((rel, line, inc, src_layer))
                    continue
                if tgt_layer not in amap.get(src_layer, set()):
                    viol.append({"file": rel, "line": line, "from": src_layer,
                                 "include": norm_inc, "to": tgt_layer})
    return viol, unknown


def fmt(viol, unknown, fmt_name):
    if fmt_name == "json":
        return json.dumps({"violations": viol, "unknown_count": len(unknown)},
                          ensure_ascii=False, indent=2)
    if fmt_name == "md":
        out = ["# 分层依赖检查", "", "越层依赖：**%d** 处；未判层：%d 处。"
               % (len(viol), len(unknown)), "",
               "| 文件 | 行 | 源层 | include | 目标层 |", "|---|---|---|---|---|"]
        for v in viol:
            out.append("| %s | %d | %s | %s | %s |"
                       % (v["file"], v["line"], v["from"], v["include"], v["to"]))
        return "\n".join(out)
    out = ["分层依赖检查：越层 %d 处，未判层 %d 处" % (len(viol), len(unknown))]
    for v in viol:
        out.append("  X %s:%d  %s -> %s (%s)" %
                   (v["file"], v["line"], v["from"], v["to"], v["include"]))
    return "\n".join(out)


def violation_key(v):
    """基线匹配键：忽略行号，只认 文件/源层/include/目标层。
    行号会因无关改动漂移，用它做键会把老问题误报成新增。"""
    return (v["file"], v["from"], v["include"], v["to"])


def load_baseline(path):
    if not path or not os.path.isfile(path):
        return set()
    try:
        data = json.load(io.open(path, encoding="utf-8-sig"))
        return {tuple(x) for x in data.get("violations", [])}
    except Exception as e:
        print("[error] 基线文件解析失败: %s" % e)
        sys.exit(2)


def save_baseline(path, viol):
    data = {"note": "存量越层基线：这些是已知老问题，不阻断；新增越层仍会报",
            "count": len(viol),
            "violations": [list(violation_key(v)) for v in viol]}
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    print("[ok] 基线已写入 %s（%d 条存量越层）" % (path, len(viol)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("check")
    p.add_argument("--root", required=True)
    p.add_argument("--config", required=True)
    p.add_argument("--format", choices=["text", "md", "json"], default="text")
    p.add_argument("--strict-unknown", action="store_true")
    p.add_argument("--baseline", help="基线文件：其中的越层视为存量，不阻断；只报新增")
    pb = sub.add_parser("baseline")
    pb.add_argument("--root", required=True)
    pb.add_argument("--config", required=True)
    pb.add_argument("--out", required=True)
    p2 = sub.add_parser("sample")
    p2.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.cmd == "sample":
        try:
            parent = os.path.dirname(os.path.abspath(args.out))
            os.makedirs(parent, exist_ok=True)
            with io.open(args.out, "w", encoding="utf-8", newline="\n") as write:
                json.dump(SAMPLE, write, ensure_ascii=False, indent=2, allow_nan=False)
                write.write("\n")
            with io.open(args.out, encoding="utf-8") as rb:
                readback = json.load(rb)
            rb_errs = validate_config(readback)
            if rb_errs:
                print("[error] 写入后回读配置校验失败: %s" % rb_errs)
                return 2
        except (OSError, ValueError) as e:
            print("[error] 样例写出或回读失败: %s" % e)
            return 2
        print("[ok] 配置样例已写入 %s" % args.out)
        return 0
    if not os.path.isdir(args.root) or not os.path.isfile(args.config):
        print("[error] root 目录或 config 文件不存在")
        return 2
    try:
        cfg = load_json(args.config)
    except Exception as e:
        print("[error] 配置文件不是合法 JSON: %s" % e)
        return 2
    errs = validate_config(cfg)
    if errs:
        print("[error] 配置不合法（拒绝静默假绿）：")
        for e in errs:
            print("  - %s" % e)
        return 2
    viol, unknown = scan(args.root, cfg)
    if args.cmd == "baseline":
        save_baseline(args.out, viol)
        return 0
    total = len(viol)
    baseline = load_baseline(getattr(args, "baseline", None))
    if baseline:
        kept = [v for v in viol if violation_key(v) not in baseline]
        print("[baseline] 存量 %d 条已豁免，新增 %d 条" % (total - len(kept), len(kept)))
        viol = kept
    print(fmt(viol, unknown, args.format))
    if viol or (args.strict_unknown and unknown):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
