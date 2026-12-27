#!/usr/bin/env python3
"""信创数据库迁移 MySQL 向达梦 DM8 DDL/SQL 方言兼容性扫描与改写清单器。"""

import argparse
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import NamedTuple

SKILL_ID = "10_mysql_to_dm8_sql_auditor"
POLICY = "PENDING_POLICY_PARAM（拟议规则、字段映射与字节预算）"
LEVELS = ("CRITICAL", "WARN", "INFO")
RESERVED = {"COMMENT", "LEVEL", "DOMAIN", "USER", "TYPE"}
RULES = {
    "AUTO_INCREMENT": ("CRITICAL", "列改为 IDENTITY(1,1)，核对历史最大值、起点及 ORM 回填。"),
    "UNSIGNED": ("CRITICAL", "扩宽数值类型并加非负 CHECK，核对主外键范围。"),
    "ENGINE": ("INFO", "移除 ENGINE 选项，复核事务与存储配置。"),
    "CHARSET": ("WARN", "移除字符集子句，核对目标库编码与字段长度语义。"),
    "COLLATE": ("WARN", "移除 COLLATE 子句，回归大小写、排序与唯一键。"),
    "ON_UPDATE_TIMESTAMP": ("CRITICAL", "用更新触发器维护时间戳，验证显式赋值及无变化更新。"),
    "BACKTICK": ("WARN", "改用双引号标识符，同步核对引用大小写。"),
    "GROUP_CONCAT": ("CRITICAL", "评估 LISTAGG 或 WM_CONCAT，保留排序、分隔、去重与溢出语义。"),
    "IFNULL": ("WARN", "改用 NVL(expr, fallback)，验证类型转换和空字符串。"),
    "ZEROFILL": ("WARN", "去掉 ZEROFILL，在展示层补零并复核非负范围。"),
    "ENUM": ("CRITICAL", "改用 VARCHAR 和 CHECK 或字典外键，核对枚举排序。"),
    "SET": ("CRITICAL", "拆为关联表并校验成员集合与原位掩码的映射。"),
    "TINYINT_BOOLEAN": ("WARN", "先验证仅有 0、1 或 NULL，再考虑 SMALLINT 加 CHECK 并适配布尔绑定。"),
    "RESERVED_WORD": ("CRITICAL", "重命名或统一使用双引号，检查关联对象与 Mapper 引用。"),
    "IDENTITY_CONFLICT": ("CRITICAL", "同表仅保留一个自增来源，其余列单独设计序列。"),
    "ROUTINE": ("WARN", "按目标过程语法重写，逐项验证游标、触发时机与事务回滚。"),
}


def build_demo_data():
    return {"scripts": [
        {"id": "ddl", "sql": """CREATE TABLE event_log (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  `level` ENUM('A','B'),
  active TINYINT(1),
  detail VARCHAR(300),
  changed TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE INDEX idx_changed ON event_log(changed);"""},
        {"id": "mapper", "sql": "SELECT IFNULL(GROUP_CONCAT(id), '-') FROM event_log LIMIT 10, 5;"},
        {"id": "trigger", "sql": "CREATE TRIGGER stamp BEFORE UPDATE ON event_log FOR EACH ROW SET NEW.changed=CURRENT_TIMESTAMP;"},
    ]}


class Token(NamedTuple):
    raw: str
    line: int
    column: int

    @property
    def key(self):
        return self.raw.upper()


LEX = re.compile(
    r"\s+|--(?=\s|$)[^\n]*|[#$]\{[^{}\n]*\}|(?P<hash_comment>#[^\n]*)|/\*|"
    r"[:@][\w$]+|[^\W\d]\w*|\d+|.", re.DOTALL
)
DIRECTIVE = re.compile(r"DELIMITER[ \t]+(\S+)[ \t]*(?=\n|$)", re.I)


def statements(sql):
    """Split before normalizing, retaining physical coordinates and client delimiters."""
    sql = sql.replace("\r\n", "\n").replace("\r", "\n")
    pos, line, base = 0, 1, 0
    delimiter = ";"
    tokens = []
    while pos < len(sql):
        directive = DIRECTIVE.match(sql, pos) if not tokens else None
        char = sql[pos]
        if directive:
            delimiter = directive[1]
            end = directive.end()
        elif sql.startswith(delimiter, pos):
            if tokens:
                yield tokens
                tokens = []
            end = pos + len(delimiter)
        else:
            match = LEX.match(sql, pos)
            raw, end = match[0], match.end()
            if raw == "/*":
                close = sql.find("*/", end)
                if close == -1:
                    raise ValueError(f"第 {line} 行块注释未闭合")
                end = close + 2
            elif char in "'\"`":
                while end < len(sql):
                    if sql[end] == "\\" and char != "`":
                        end += 2
                    elif sql[end] == char:
                        end += 1
                        if sql[end:end+1] != char:
                            break
                        end += 1
                    else:
                        end += 1
                else:
                    raise ValueError(f"第 {line} 行引号未闭合")
                tokens.append(Token(sql[pos:end], line, pos - base + 1))
            elif not (char.isspace() or raw.startswith("--") or match["hash_comment"]):
                tokens.append(Token(raw, line, pos - base + 1))
        newlines = sql.count("\n", pos, end)
        if newlines:
            line += newlines
            base = sql.rfind("\n", pos, end) + 1
        pos = end
    if tokens:
        yield tokens


def top_level(keys, start, end):
    """Yield outer tokens, including the closing delimiter of the current list."""
    depth = 0
    for i in range(start, end):
        if depth == 0:
            yield i
        if keys[i] == "(":
            depth += 1
        elif keys[i] == ")":
            if not depth:
                return
            depth -= 1


def clauses(keys, start, end):
    for i in top_level(keys, start, end):
        if keys[i] in {",", ")"}:
            yield start, i
            if keys[i] == ")":
                return
            start = i + 1
    yield start, end


CONSTRAINTS = {"PRIMARY", "KEY", "INDEX", "FOREIGN", "UNIQUE", "CHECK",
               "CONSTRAINT", "FULLTEXT", "SPATIAL"}
ALTER_ACTIONS = {
    "DROP", "RENAME", "ALTER", "ORDER", "ENABLE", "DISABLE", "DISCARD", "IMPORT",
    "FORCE", "ALGORITHM", "LOCK", "WITH", "WITHOUT", "PARTITION", "REMOVE", "EXCHANGE",
    "COALESCE", "REORGANIZE", "TRUNCATE", "ANALYZE", "CHECK", "OPTIMIZE", "REBUILD",
    "REPAIR", "UPGRADE", "SECONDARY_LOAD", "SECONDARY_UNLOAD",
}
DATABASE_OPTIONS = {"DEFAULT", "CHARACTER", "CHARSET", "COLLATE", "ENCRYPTION", "READ"}
OBJECT_KEYWORDS = {
    "TABLE", "INTO", "FROM", "JOIN", "UPDATE", "ON", "REFERENCES", "INDEX", "VIEW",
    "EXISTS", ".", "INSERT", "REPLACE", "IGNORE", "LOW_PRIORITY", "HIGH_PRIORITY",
    "DELAYED", "FUNCTION", "PROCEDURE", "CALL",
}
NUMERIC_TYPES = {"TINYINT", "SMALLINT", "MEDIUMINT", "INT", "INTEGER", "BIGINT",
                 "DEC", "DECIMAL", "NUMERIC", "NUMBER", "INT2", "INT4", "INT8"}


def suffix_comments(keys, start, end, *, routine=False):
    """Only inspect options after the index key list or routine parameter list."""
    after_list = routine and keys[0] == "ALTER"  # ALTER PROCEDURE/FUNCTION omits parameters.
    for i in top_level(keys, start, end):
        if not after_list:
            after_list = keys[i] == "("
        elif routine and keys[i] in {"BEGIN", "RETURN", "AS", "SELECT", "UPDATE", "INSERT", "DELETE"}:
            break
        elif keys[i] == "COMMENT":
            # Routine characteristics require a literal. A single-statement body
            # can start with SET comment = ... without a surrounding BEGIN.
            if not routine or (i + 1 < end and keys[i+1].startswith(("'", '"'))):
                yield i


def partition_comments(keys, start):
    """Track (sub)partition definitions separately from their nested expressions."""
    definitions = []
    for i in range(start, len(keys)):
        if keys[i] == "(":
            definitions.append(False)
        elif definitions:
            if keys[i] == ")":
                definitions.pop()
            elif keys[i] == ",":
                definitions[-1] = False
            elif keys[i] in {"PARTITION", "SUBPARTITION"} and keys[i-1] in {"(", ","}:
                definitions[-1] = True
            elif definitions[-1] and keys[i] == "COMMENT":
                yield i


def ddl_ranges(keys, obj):
    """Return column ranges, ordered table/database options and other DDL comments."""
    columns, options, comments = {}, [], set()
    end = len(keys)
    if keys[0] not in {"CREATE", "ALTER"}:
        return columns, options, comments
    if keys[obj:obj+1] == ["TEMPORARY"]:
        obj += 1
    if obj < end and keys[obj] in {"UNIQUE", "FULLTEXT", "SPATIAL"}:
        obj += 1
    if obj < end and keys[obj] in {"INDEX", "FUNCTION", "PROCEDURE"}:
        comments.update(suffix_comments(keys, obj + 2, end, routine=keys[obj] != "INDEX"))
    if obj >= end or keys[obj] not in {"TABLE", "DATABASE", "SCHEMA"}:
        return columns, options, comments
    name = obj + 1
    if keys[name:name+3] == ["IF", "NOT", "EXISTS"]:
        name += 3
    start = name + 1
    if (keys[0] == "ALTER" and keys[obj] in {"DATABASE", "SCHEMA"}
            and name < end and keys[name] in DATABASE_OPTIONS):
        start = name
    elif keys[start:start+1] == ["."]:
        start += 2
    if keys[obj] == "TABLE" and "PARTITION" in keys:
        comments.update(partition_comments(keys, start))

    def column(first, stop):
        if first + 1 >= stop:
            return
        if keys[first] in CONSTRAINTS:
            comments.update(suffix_comments(keys, first, stop))
        elif keys[first] != "PARTITION":
            columns[first + 1] = stop

    if keys[obj] == "TABLE" and keys[0] == "ALTER":
        for first, stop in clauses(keys, start, end):
            if first >= stop:
                continue
            action = keys[first]
            if action in {"ADD", "MODIFY", "CHANGE"}:
                first += 1
                if first < stop and keys[first] == "COLUMN":
                    first += 1
                if keys[first:first+3] == ["IF", "NOT", "EXISTS"]:
                    first += 3
                if action == "CHANGE":
                    first += 1  # old name
                if first < stop and keys[first] == "(":
                    for group_start, group_end in clauses(keys, first + 1, stop):
                        column(group_start, group_end)
                else:
                    column(first, stop)
            elif (action not in ALTER_ACTIONS and first + 1 < stop
                  and keys[first+1] not in {"ASC", "DESC"}):
                # A single clause can contain several space-separated table options.
                # A bare name or name with direction can continue an ORDER BY list.
                options.extend(top_level(keys, first, stop))
        return columns, options, comments

    if keys[obj] == "TABLE" and start < end and keys[start] == "(":
        for first, stop in clauses(keys, start + 1, end):
            column(first, stop)
            start = stop + 1
    for i in top_level(keys, start, end):
        if keys[i] in {"AS", "SELECT", "LIKE", "WITH"}:
            break
        options.append(i)
    return columns, options, comments


def charset(keys, positions, fallback):
    for i in positions:
        if keys[i] == "CHARSET" or keys[i:i+2] == ["CHARACTER", "SET"]:
            j = i + (2 if keys[i] == "CHARACTER" else 1)
            if keys[j:j+1] == ["="]:
                j += 1
            if j < len(keys):
                return keys[j].strip("'\"`")
    return fallback


def scan(tokens, budget, default_charset):
    keys = [t.key for t in tokens]
    object_pos = 3 if keys[1:3] == ["OR", "REPLACE"] else 1
    columns, options, comments = ddl_ranges(keys, object_pos)
    table_charset = charset(keys, options, default_charset)
    option_positions = set(options)
    attributes, column_charsets = {}, {}
    for start, end in columns.items():
        # Exclude expression bodies, constraint names and references to other columns.
        positions = [i for i in top_level(keys, start + 1, end)
                     if keys[i-1] not in {"DEFAULT", "REFERENCES", "CONSTRAINT", "AFTER", "."}]
        attributes.update(dict.fromkeys(positions, keys[start]))
        if keys[start] == "VARCHAR":
            column_charsets[start] = charset(keys, positions, table_charset)
    identities = 0
    findings = []

    def add(rule, severity=None, rewrite=None):
        if severity is None:
            severity, rewrite = RULES[rule]
        findings.append(dict(line=t.line, column=t.column, rule=rule,
                             severity=severity, rewrite=rewrite))

    for i, t in enumerate(tokens):
        k = keys[i]
        prev = keys[i-1] if i else ""
        nxt = keys[i+1] if i+1 < len(keys) else ""
        quoted = k.startswith("`")
        if quoted:
            add("BACKTICK")
        word = k.strip("`")
        in_option = i in option_positions or i in attributes
        comment_option = (k == "COMMENT" and (in_option or i in comments)
                          and (nxt == "=" or nxt.startswith(("'", '"'))))
        user_call = (k == "USER" and keys[i+1:i+3] == ["(", ")"]
                     and prev not in OBJECT_KEYWORDS and i+1 not in columns)
        if word in RESERVED and not (comment_option or user_call):
            add("RESERVED_WORD")
        if k in {"AUTO_INCREMENT", "UNSIGNED", "ZEROFILL"}:
            if k == "AUTO_INCREMENT" and (nxt == "=" or nxt.isdigit()):
                add(k, "WARN", "将表级起点合并到 IDENTITY 或序列，检查导入后的下一值。")
            else:
                add(k)
        if (keys[0] == "CREATE" and i in attributes and
                (k == "AUTO_INCREMENT" or
                 (k == "IDENTITY" and (nxt == "(" or attributes[i] in NUMERIC_TYPES)))):
            identities += 1
            if identities > 1:
                add("IDENTITY_CONFLICT")
        if (k == "ENGINE" and i in option_positions) or (k in {"CHARSET", "COLLATE"} and in_option):
            add(k)
        if k == "CHARACTER" and nxt == "SET" and in_option:
            add("CHARSET")
        if keys[i:i+3] == ["ON", "UPDATE", "CURRENT_TIMESTAMP"]:
            add("ON_UPDATE_TIMESTAMP")
        if k in {"GROUP_CONCAT", "IFNULL", "ENUM", "SET"} and nxt == "(":
            if k != "SET" or i in columns or keys[0] == "ALTER":
                add(k)
        if keys[i:i+4] == ["TINYINT", "(", "1", ")"]:
            add("TINYINT_BOOLEAN")
        if k in {"TRIGGER", "FUNCTION", "PROCEDURE"} and keys[0] == "CREATE" and i == object_pos:
            add("ROUTINE")
        if k == "LIMIT" and keys[i+2:i+3] == [","] and i+3 < len(tokens):
            offset, count = tokens[i+1].raw, tokens[i+3].raw
            if not all(re.fullmatch(r"\d+|\?|[:@]\w+|[#$]\{\w+(?:\.\w+)*\}", x)
                       for x in (offset, count)):
                offset, count = "offset", "count"
            add("LIMIT_OFFSET", "WARN", f"改为 LIMIT {count} OFFSET {offset}，同步交换位置绑定并验证稳定排序。")
        if k == "VARCHAR" and nxt == "(" and keys[i+3:i+4] == [")"] and keys[i+2].isdecimal():
            encoding = column_charsets.get(i, table_charset)
            if encoding == "UTF8MB4":
                length = keys[i+2]
                if len(length) > 12:
                    raise ValueError("VARCHAR 长度超出扫描范围")
                size = Decimal(length) * Decimal("4")
                severity = "CRITICAL" if size > budget else "WARN" if size == budget else "INFO"
                add("UTF8MB4_LENGTH", severity,
                    f"VARCHAR({length}) 按每字符 4 字节估算上界 {size} 字节，拟议预算 {budget} 字节。核对字符/字节语义、行与索引容量，必要时扩列或评估 CLOB。")
    return findings


def run_audit(data):
    if not isinstance(data, dict) or data.keys() - {"scripts", "sql", "varchar_byte_budget", "default_charset"}:
        raise ValueError("根节点须为对象且仅含受支持字段")
    if ("sql" in data) == ("scripts" in data):
        raise ValueError("必须且只能提供 sql 或 scripts")
    scripts = data.get("scripts", [{"id": "sql", "sql": data.get("sql")}])
    if not isinstance(scripts, list) or not scripts:
        raise ValueError("scripts 须为非空数组")
    value = data.get("varchar_byte_budget", 1024)
    if type(value) is not int or value <= 0:
        raise ValueError("varchar_byte_budget 须为正整数")
    budget = Decimal(value)
    encoding = data.get("default_charset", "unknown")
    if not isinstance(encoding, str) or not re.fullmatch(r"[A-Za-z0-9_]+", encoding):
        raise ValueError("default_charset 须为字符集名称")
    seen, results = set(), []
    affected = total = 0
    for index, item in enumerate(scripts, 1):
        if not isinstance(item, dict) or set(item) != {"id", "sql"}:
            raise ValueError(f"脚本 {index} 须包含且仅包含 id 和 sql")
        name, sql = item["id"], item["sql"]
        if not isinstance(name, str) or not re.fullmatch(r"[\w.-]+", name) or name in seen:
            raise ValueError(f"脚本 {index} 的 id 非法或重复")
        seen.add(name)
        if not isinstance(sql, str) or "\x00" in sql:
            raise ValueError(f"脚本 {index} 的 sql 须为无空字符的字符串")
        sql.encode("utf-8")
        count = 0
        for count, tokens in enumerate(statements(sql), 1):
            hits = scan(tokens, budget, encoding.upper())
            total += 1
            affected += bool(hits)
            for hit in hits:
                results.append(dict(script_id=name, statement=count, **hit))
        if not count:
            raise ValueError(f"脚本 {index} 无有效语句")
    counts = {level: sum(f["severity"] == level for f in results) for level in LEVELS}
    pct = (Decimal(affected) * Decimal(100) / Decimal(total)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "skill_id": SKILL_ID, "version": "1.0.0", "policy": POLICY,
        "varchar_byte_budget": value, "default_charset": encoding,
        "summary": {
            "overall_severity": next((s for s in LEVELS if counts[s]), "OK"),
            "scripts": len(seen), "statements": total, "affected_statements": affected,
            "affected_pct": str(pct), "review_items": len(results), "counts": counts,
            "conflicts": sum(f["rule"] == "IDENTITY_CONFLICT" for f in results),
        },
        "findings": results,
    }


def render_markdown(report):
    s = report["summary"]
    counts = " · ".join(f"{key} {n}" for key, n in s["counts"].items())
    lines = [
        f"# {__doc__}", "",
        f"{POLICY}，VARCHAR 预算 {report['varchar_byte_budget']} 字节，默认字符集 {report['default_charset']}。", "",
        f"综合风险 **{s['overall_severity']}**，{counts}，冲突 {s['conflicts']} 项。",
        f"扫描 {s['scripts']} 个脚本、{s['statements']} 条语句，"
        f"命中 {s['affected_statements']} 条（{s['affected_pct']}%），待复核 {s['review_items']} 项。",
        "", "## 改写清单", "",
        "|脚本|语句|行|列|级别|规则|拟议改写|", "|---|---:|---:|---:|---|---|---|",
    ]
    for f in report["findings"]:
        lines.append("|{script_id}|{statement}|{line}|{column}|{severity}|{rule}|{rewrite}|".format(**f))
    if not report["findings"]:
        lines.append("\n未命中拟议规则。")
    lines.extend(["", "静态扫描无法确认执行等价。请在目标环境对账对象与约束，回归结果集、分页、JDBC 事务和峰值慢查询。"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def reject_constant(_):
    raise ValueError("JSON 含非法数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="运行脱敏演练")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 或 .sql 文件")
    parser.add_argument("--format", choices=["json", "md"], default="md")
    parser.add_argument("--strict-exit", action="store_true", help="红线或冲突返回 2")
    try:
        args = parser.parse_args(argv)
        if args.demo:
            data = build_demo_data()
        else:
            raw = args.input.read_text(encoding="utf-8-sig")
            data = {"sql": raw} if args.input.suffix.lower() == ".sql" else json.loads(
                raw, parse_float=Decimal, parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = run_audit(data)
    except (ValueError, OSError, RecursionError, ArithmeticError) as exc:
        print(f"[ERROR] 输入无效：{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["summary"]["counts"]["CRITICAL"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
