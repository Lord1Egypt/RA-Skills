#!/usr/bin/env python3
"""tax_loader.py - 全国城市包加载器 + schema 校验（纯标准库）

设计要点：
1. 不依赖 PyYAML —— 用户环境默认没有 PyYAML，城市包用极简 YAML 子集，
   由本模块自解析，保证零依赖可用。
2. 同省兜底：目标城市无独立文件时，取 fallback_from 或同省参考，
   输出必须带 coverage_note 标注。
3. schema 校验：按 schema.yaml 的 validation_rules 逐条检查。
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TAX_DATA_DIR = os.path.join(HERE, "references", "tax_data")
INDEX_FILE = os.path.join(TAX_DATA_DIR, "index.yaml")
SCHEMA_FILE = os.path.join(TAX_DATA_DIR, "schema.yaml")

# 极简 YAML 解析（仅支持本数据包用到的结构：单层/双层 key: value、行内 { } 映射）
_NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")


def _parse_scalar(s):
    s = s.strip()
    if s == "" or s == "{}":
        return {}
    if s.startswith("{") and s.endswith("}"):
        inner = s[1:-1].strip()
        out = {}
        if not inner:
            return out
        for part in inner.split(","):
            k, _, v = part.partition(":")
            out[k.strip()] = _parse_scalar(v)
        return out
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    if _NUM_RE.match(s):
        f = float(s)
        return int(f) if f.is_integer() else f
    if s.lower() in ("true", "false"):
        return s.lower() == "true"
    return s


def parse_simple_yaml(text):
    """解析本数据包用到的 YAML 子集，返回 dict。不支持列表、锚点、多行字符串。"""
    root = {}
    stack = [(-1, root)]
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip() if not raw.lstrip().startswith("#") else ""
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        key, sep, val = line.strip().partition(":")
        if not sep:
            continue
        key = key.strip()
        val = val.strip()
        if val == "":
            child = {}
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = _parse_scalar(val)
    return root


def load_index():
    with open(INDEX_FILE, encoding="utf-8") as f:
        return parse_simple_yaml(f.read())


def list_cities(index=None):
    index = index or load_index()
    return {code: meta for code, meta in index.get("cities", {}).items()}


def city_alias_map(index=None):
    """中文城市名 -> code，用于自然语言输入匹配。"""
    index = index or load_index()
    out = {}
    for code in index.get("cities", {}):
        out.setdefault(code, code)
    for code, meta in list_cities(index).items():
        # 从城市文件读取中文名
        path = os.path.join(TAX_DATA_DIR, meta["file"])
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = parse_simple_yaml(f.read())
            name = data.get("name")
            if name:
                out[name] = code
    return out


def load_city(code, index=None, allow_fallback=True):
    """加载单个城市配置。返回 (data, warnings[])。
    未收录时按 fallback_from / 同省省会兜底，并在 data 中标注 coverage_note。"""
    index = index or load_index()
    warnings = []
    cities = index.get("cities", {})

    if code in cities:
        meta = cities[code]
        path = os.path.join(TAX_DATA_DIR, meta["file"])
        with open(path, encoding="utf-8") as f:
            data = parse_simple_yaml(f.read())
        if data.get("fallback_from"):
            warnings.append(
                "⚠️ %s未单独公布基数，采用%s（同省）参考值，实际以当地社保局公布为准"
                % (data.get("name", code), data["fallback_from"])
            )
        return data, warnings

    if not allow_fallback:
        return None, ["❌ 未收录城市：%s" % code]

    # 同省兜底：先按 index 的 province 字段找同省首个有独立文件的城市
    target_province = cities.get(code, {}).get("province")
    if target_province:
        for c, m in cities.items():
            if c == code or m.get("province") != target_province:
                continue
            p = os.path.join(TAX_DATA_DIR, m["file"])
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    data = parse_simple_yaml(f.read())
                ref_name = data.get("name", c)
                warnings.append(
                    "⚠️ 未收录「%s」，采用同省 %s 参考值，实际以当地社保局公布为准"
                    % (code, ref_name)
                )
                return data, warnings
    return None, ["❌ 未收录城市：%s（且无法确定同省兜底），用 list_cities() 查看支持列表" % code]


def validate_city(code, data):
    """按 schema.yaml 规则校验单个城市包，返回错误列表（空 = 通过）。"""
    errors = []
    with open(SCHEMA_FILE, encoding="utf-8") as f:
        schema = parse_simple_yaml(f.read())

    for field in schema.get("required_fields", []):
        if field not in data:
            errors.append("%s: 缺少必填字段 %s" % (code, field))

    bases = data.get("bases", {})
    for bt in schema.get("base_types", []):
        b = bases.get(bt)
        if not b:
            errors.append("%s: bases.%s 缺失" % (code, bt))
            continue
        lo, up = b.get("lower"), b.get("upper")
        if not isinstance(lo, (int, float)) or not isinstance(up, (int, float)):
            errors.append("%s: bases.%s lower/upper 非数字" % (code, bt))
        elif lo > up:
            errors.append("%s: bases.%s lower(%s) > upper(%s)" % (code, bt, lo, up))

    src = data.get("source")
    if src is not None and not str(src).strip():
        errors.append("%s: source 为空（违反 R005）" % code)

    upd = data.get("updated")
    if upd is not None and not re.match(r"^\d{4}-\d{2}-\d{2}$", str(upd)):
        errors.append("%s: updated 格式应为 YYYY-MM-DD（违反 R006）" % code)

    rates = data.get("rates", {})
    personal = rates.get("personal", {}) if isinstance(rates, dict) else {}
    if personal:
        hf = personal.get("housing_fund")
        rng = schema.get("ranges", {}).get("housing_fund_rate", {})
        if isinstance(hf, (int, float)) and rng:
            if not (rng["min"] <= hf <= rng["max"]):
                errors.append("%s: 公积金比例 %.2f 超出法定区间 %.2f-%.2f（违反 R003）"
                              % (code, hf, rng["min"], rng["max"]))
        for k in ("injury", "maternity"):
            v = personal.get(k)
            if isinstance(v, (int, float)) and v != 0:
                errors.append("%s: personal.%s 应为 0（个人不缴，违反 R004）" % (code, k))

    return errors


def validate_all():
    """全量校验，返回 (passed, failed[][code, errors])。"""
    index = load_index()
    passed, failed = [], []
    for code in list_cities(index):
        meta = index["cities"][code]
        path = os.path.join(TAX_DATA_DIR, meta["file"])
        if not os.path.exists(path):
            failed.append([code, ["文件不存在: %s" % meta["file"]]])
            continue
        with open(path, encoding="utf-8") as f:
            data = parse_simple_yaml(f.read())
        errs = validate_city(code, data)
        (failed if errs else passed).append([code, errs])
    return passed, failed


if __name__ == "__main__":
    idx = load_index()
    print("索引版本:", idx.get("meta", {}).get("version"))
    print("收录城市数:", len(list_cities(idx)))
    p, f = validate_all()
    print("校验通过: %d 个 / 失败: %d 个" % (len(p), len(f)))
    for code, errs in f:
        print("  ❌", code, errs)
