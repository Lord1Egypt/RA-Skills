"""Declarative monthly objects -> validated relational nodes, without evaluating Python."""
import ast
import business
import copy
import re

from flow import NAME, text, shape, require, names, encode


def ident(name):
    require(isinstance(name, str) and NAME.fullmatch(name), f"invalid identifier {name}")
    # SQLite can reinterpret double quoted unknown columns as literal strings.
    return "[" + name + "]"


def words(value):
    return value.split() if isinstance(value, str) else value


def cols(value):
    xs = words(value)
    require(names(xs) and xs and len(xs) == len(set(xs)), "expected distinct column names")
    return [ident(x) for x in xs]


def relation(name):
    tokens = name.split()
    require(1 <= len(tokens) <= 2, f"expected table and optional alias: {name}")
    return " AS ".join(map(ident, tokens)), ident(tokens[-1])


OPS = {ast.Add:"+",ast.Sub:"-",ast.Mult:"*",ast.FloorDiv:"/",ast.Mod:"%",
       ast.Lt:"<",ast.LtE:"<=",ast.Eq:"=",ast.NotEq:"<>",ast.Gt:">",ast.GtE:">=",
       ast.And:"AND",ast.Or:"OR",ast.USub:"-",ast.Not:"NOT",ast.Is:"IS",ast.IsNot:"IS NOT"}
FUNCS = {"sum","min","max","abs","coalesce","count","nullif","date","substr","length",
         "lower","upper","julianday","round","strftime","trim"}


def expr(node):
    if isinstance(node, ast.Name):
        return ":"+node.id if node.id in ("month","start","end") else ident(node.id)
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        if node.value.id == "p":
            ident(node.attr)
            return ":"+node.attr
        return ident(node.value.id)+"."+ident(node.attr)
    if isinstance(node, ast.Constant):
        v = node.value
        if v is None:
            return "NULL"
        if type(v) is str and "\0" not in v:
            return "'" + v.replace("'", "''") + "'"
        if type(v) is int and -(2**63) <= v < 2**63:
            return str(v)
    if isinstance(node, ast.IfExp):
        return f"(CASE WHEN {expr(node.test)} THEN {expr(node.body)} ELSE {expr(node.orelse)} END)"
    if isinstance(node, ast.Compare):
        pieces = []
        left = expr(node.left)
        for op, other in zip(node.ops, node.comparators):
            if isinstance(op, (ast.In, ast.NotIn)):
                require(isinstance(other, (ast.Tuple, ast.List)) and other.elts, "in requires a list")
                optext = "NOT IN" if isinstance(op,ast.NotIn) else "IN"
                right = "(" + ",".join(map(expr,other.elts)) + ")"
            else:
                right = expr(other)
                optext = OPS[type(op)]
                if right == "NULL" or left == "NULL":
                    require(optext in ("IS", "IS NOT"), "test missing values with is None")
            pieces.append(f"({left} {optext} {right})")
            left = right
        return "("+" AND ".join(pieces)+")"
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return f"({expr(node.left)} {OPS[type(node.op)]} {expr(node.right)})"
    if isinstance(node, ast.BoolOp):
        return "(" + (" "+OPS[type(node.op)]+" ").join(map(expr,node.values)) + ")"
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return "("+OPS[type(node.op)]+" "+expr(node.operand)+")"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        fn, args = node.func.id, list(map(expr,node.args))
        if fn in FUNCS:
            return fn+"("+",".join(args)+")"
        if fn == "distinct" and len(args)==1:
            return f"count(DISTINCT {args[0]})"
        if fn == "total" and len(args)>=2:
            return f"sum({args[0]}) OVER (PARTITION BY {','.join(args[1:])})"
        if fn == "first" and len(args)==3:
            group, weight, key = args
            return f"(row_number() OVER (PARTITION BY {group} ORDER BY {weight} DESC,{key} ASC)=1)"
    raise ValueError("unsupported formula element "+type(node).__name__)


def formula(s):
    require(type(s) in (str,int), "expected a field expression or integer")
    try:
        return expr(ast.parse(str(s).strip(),mode="eval").body)
    except (SyntaxError, RecursionError, KeyError, ValueError) as exc:
        raise ValueError(f"formula {str(s)[:90]}: {exc}") from exc


def render(obj):
    shape(obj, "from join keep fields where latest by key title cite", "from title cite", "object")
    source, alias = relation(obj["from"])
    sql = " FROM "+source
    for name, predicate in obj.get("join", {}).items():
        table, _ = relation(name)
        sql += " LEFT JOIN "+table+" ON "+formula(predicate)
    if "where" in obj:
        sql += " WHERE "+formula(obj["where"])
    if "latest" in obj:
        require("by" not in obj and not obj.get("join"), "resolve latest before joining or grouping")
        group, order = obj["latest"]
        keys = ",".join(cols(group))
        priority = ",".join(c+" DESC" for c in cols(order))
        sql = (" FROM (SELECT "+alias+".*,row_number() OVER (PARTITION BY "+keys+
               " ORDER BY "+priority+") AS __pick"+sql+") AS "+alias+" WHERE __pick=1")
        require("keep" in obj and obj["keep"]!="*", "latest requires explicit keep columns")
    fields = obj.get("fields", {})
    if "by" in obj:
        require("keep" not in obj and fields, "by outputs grouping keys and aggregate fields")
        select = cols(obj["by"])
        require(not set(words(obj["by"])) & fields.keys(), "group keys are already projected")
        sql += " GROUP BY "+",".join(select)
        for value in fields.values():
            check_aggregate(ast.parse(str(value).strip(),mode="eval").body)
    else:
        keep = obj.get("keep", "" if fields else "*")
        select = ([alias+".*"] if keep=="*" else [alias+"."+x for x in cols(keep)] if keep else [])
    select.extend(formula(v)+" AS "+ident(k) for k,v in fields.items())
    require(select, "no output columns")
    node = dict(definition=obj["title"],cite=words(obj["cite"]),sql="SELECT "+",".join(select)+sql)
    if "key" in obj or "by" in obj:
        node["key"] = words(obj.get("key",obj.get("by")))
    return node


def check_aggregate(node):
    if (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
            and node.func.id in {"sum","min","max","count","distinct"} and len(node.args)==1):
        return
    require(not isinstance(node,(ast.Name,ast.Attribute)), "by requires aggregates, use a separate derived object")
    for child in ast.iter_child_nodes(node):
        if isinstance(node, ast.Call) and child is node.func:
            continue
        check_aggregate(child)


def compile_objects(task, old, meta=None):
    """A patch never supplies generated SQL. Rebuild the changed objects from their definitions."""
    require(not set(task) & {"nodes","edits","checks"}, "use objects and set for semantic jobs")
    if old:
        require("objects" in old, "start a semantic job before editing objects")
    objects = copy.deepcopy(old["objects"]) if old else {}
    added = task.pop("objects",{})
    require(isinstance(added,dict) and not set(added) & objects.keys(), "edit existing objects with set")
    changed = set(added)
    objects.update(added)
    evidence = list(task["evidence"])
    require(objects and evidence, "objects need evidence")
    for name,obj in added.items():
        obj.setdefault("cite",evidence)
        obj.setdefault("title",name)
    edits = task.pop("set", {})
    require(isinstance(edits,dict) and (old or not edits), "set requires a prior model")
    paths = [key.split(".") for key in edits]
    for path, value in zip(paths, edits.values()):
        name, *parts = path
        require(name in objects and name not in added and
                (len(parts)==1 or (len(parts)==2 and parts[0]=="fields")) and parts[0]!="cite",
                f"use object.property or object.fields.field: {name}")
        require(not any(path[:len(p)]==p and path!=p for p in paths), "overlapping edits")
        dest=objects[name]
        if len(parts)==2:
            dest=dest.setdefault("fields",{})
        prop=parts[-1]
        require(prop not in dest or encode(dest[prop])!=encode(value), f"{name}.{prop}: unchanged")
        if value is None:
            require(prop in dest, f"{name}.{prop}: not found")
            del dest[prop]
        else:
            dest[prop]=value
        changed.add(name)
    if old:
        require(changed or task.get("params"), "no semantic edits")
        for name in changed-set(added):
            obj=objects[name]
            obj["cite"]=list(dict.fromkeys([*words(obj["cite"]),*evidence]))
    task["nodes"]={}
    for name,obj in objects.items():
        if name in changed:
            try:
                task["nodes"][name]=render(business.resolve(obj,meta))
                if old and name not in added and "key" not in task["nodes"][name]:
                    task["nodes"][name]["key"]=[]
            except (AttributeError, TypeError, ValueError, SyntaxError, KeyError) as exc:
                raise ValueError(f"object {name}: {exc}") from exc
    return objects
