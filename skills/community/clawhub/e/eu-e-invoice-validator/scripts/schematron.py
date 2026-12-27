"""A small ISO Schematron runner on top of elementpath's XPath 2.0 engine.

Supports what the EN 16931, XRechnung and Peppol rule files use: <ns>, <let> (schema, pattern and rule level),
<pattern>/<rule>/<assert>, <include> (resolved relative to the including file, also inside a zip), and XSLT
functions (<xsl:function> with param, variable, sequence, choose/when/otherwise) run by a tiny interpreter.
"""
import re
import xml.etree.ElementTree as ET
from decimal import Decimal

import elementpath
from elementpath import XPathContext
from elementpath.xpath30 import XPath30Parser as XPathParser

SCH = "{http://purl.oclc.org/dsdl/schematron}"
XSL = "{http://www.w3.org/1999/XSL/Transform}"
# The rule files only use name() in suffix tests (ends-with(name(), 'Amount')); local-name() gives the same
# answer without needing the document's own prefixes, which ElementTree doesn't keep.
_NAME = re.compile(r"(?<![-\w:])name\(\)")
_DUMMY = elementpath.get_node_tree(ET.ElementTree(ET.Element("x")))


def _x(expr):
    return _NAME.sub("local-name()", expr)


def _split_union(expr):
    """Split an XSLT match pattern on top-level '|' (not inside [] or () or quotes)."""
    parts, depth, cur, quote = [], 0, "", None
    for ch in expr:
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
        elif ch in "[(":
            depth += 1
        elif ch in "])":
            depth -= 1
        elif ch == "|" and depth == 0:
            parts.append(cur.strip())
            cur = ""
            continue
        cur += ch
    parts.append(cur.strip())
    return parts


def match_to_xpath(pattern):
    """An XSLT match pattern selects nodes anywhere: '/a' stays, 'a' becomes '//a'."""
    return " | ".join(p if p.startswith("/") else "//" + p for p in _split_union(pattern))


def _atom(v):
    """Turn an XPath result into one Python value (atomizing nodes to their string value)."""
    if isinstance(v, list):
        if len(v) == 1:
            v = v[0]
        elif not v:
            return None
        else:
            return [_atom(i) for i in v]
    if hasattr(v, "string_value") and not isinstance(v, (str, bytes)):
        return v.string_value
    return v


def _coerce(v, as_):
    v = _atom(v)
    if not as_:
        return v
    t = as_.rstrip("?*+")
    if v is None:
        return "" if t == "xs:string" else v
    try:
        if t == "xs:decimal":
            return Decimal(str(v))
        if t == "xs:integer":
            return int(Decimal(str(v)))
        if t == "xs:string":
            return str(v)
    except Exception:
        return v
    return v


class _XslFunction:
    """Interprets the small subset of XSLT used inside the rule files' <xsl:function> bodies."""

    def __init__(self, el, compile_xpath, globals_):
        self.params = [(p.get("name"), p.get("as")) for p in el.findall(XSL + "param")]
        self.body = [c for c in el if c.tag != XSL + "param"]
        self.xp = compile_xpath
        self.globals = globals_  # the document's global variables, which an XSLT function can also read

    def __call__(self, *args):
        env = dict(self.globals)
        env.update({n: _coerce(a, t) for (n, t), a in zip(self.params, args)})
        return _atom(self._seq(self.body, env))

    def _eval(self, expr, env):
        return self.xp(expr).evaluate(XPathContext(_DUMMY, variables=env))

    def _seq(self, nodes, env):
        result = None
        for n in nodes:
            if not isinstance(n.tag, str):
                continue
            tag = n.tag.replace(XSL, "")
            if tag == "variable":
                env = dict(env)
                if n.get("select") is not None:
                    val = self._eval(n.get("select"), env)
                elif len(n):
                    val = self._seq(list(n), env)
                else:
                    val = n.text or ""
                env[n.get("name")] = _coerce(val, n.get("as")) if n.get("as") else val
            elif tag == "sequence":
                result = self._eval(n.get("select"), env)
            elif tag == "choose":
                for w in n:
                    if w.tag == XSL + "when":
                        tok = self.xp(w.get("test"))
                        if tok.boolean_value(tok.evaluate(XPathContext(_DUMMY, variables=env))):
                            return self._seq(list(w), env)
                    elif w.tag == XSL + "otherwise":
                        return self._seq(list(w), env)
        return result


def _norm(path):
    out = []
    for part in path.split("/"):
        if part == "..":
            if out:
                out.pop()
        elif part not in (".", ""):
            out.append(part)
    return ("/" if path.startswith("/") else "") + "/".join(out)


def _xmlns(data):
    """Prefixes declared anywhere in the file (xmlns:u="utils" on an xsl:function, say)."""
    import io
    out = {}
    for _ev, (prefix, uri) in ET.iterparse(io.BytesIO(data), events=("start-ns",)):
        out.setdefault(prefix, uri)
    return out


def _load(path, opener, declared=None):
    """Parse a rule file, inlining <include href> (relative to the including file) recursively."""
    text = opener(path)
    data = text.encode("utf-8") if isinstance(text, str) else text
    root = ET.fromstring(data)
    if declared is not None:
        for k, v in _xmlns(data).items():
            declared.setdefault(k, v)
    base = path.rsplit("/", 1)[0] + "/" if "/" in path else ""

    def expand(el):
        for i, child in enumerate(list(el)):
            if child.tag == SCH + "include":
                inc, _ = _load(_norm(base + child.get("href")), opener, declared)
                el.remove(child)
                el.insert(i, inc)
            else:
                expand(child)
    expand(root)
    return root, text


class Schematron:
    def __init__(self, path, opener=None):
        opener = opener or (lambda p: open(p, encoding="utf-8").read())
        declared = {}
        root, text = _load(path, opener, declared)
        text = text if isinstance(text, str) else text.decode("utf-8", "replace")
        self.version = "?"
        for pat in (r"Schematron version ([\d.]+\d)", r"release ([\d.]+\d)", r"Schematron Version ([\d.]+\d)",
                    r"(?<!EUPL\) )[Vv]ersion ([\d.]+\d)"):
            m = re.search(pat, text[:4000])
            if m:
                self.version = m.group(1)
                break
        t = root.find(SCH + "title")
        self.title = " ".join(t.itertext()).strip() if t is not None else path.rsplit("/", 1)[-1]
        self.ns = {n.get("prefix"): n.get("uri") for n in root.iter(SCH + "ns")}
        for k, v in declared.items():
            if k and k not in self.ns and v not in (SCH[1:-1], XSL[1:-1]):
                self.ns[k] = v
        self.parser = XPathParser(namespaces=self.ns)
        self._cache = {}
        self._globals = {}
        for f in root.iter(XSL + "function"):
            prefix, local = f.get("name").split(":")
            self.parser.external_function(_XslFunction(f, self._compile, self._globals), name=local, prefix=prefix)
        # The ISO skeleton (which generates the official XSLT) turns schema- and pattern-level <let>s into
        # global variables, so a pattern of shared lets (XRechnung's common.sch) is visible to every pattern.
        self.lets = [(l.get("name"), self._compile(l.get("value"))) for l in root.findall(SCH + "let")]
        for pat in root.iter(SCH + "pattern"):
            self.lets += [(l.get("name"), self._compile(l.get("value"))) for l in pat.findall(SCH + "let")]
        self.patterns = []
        for pat in root.iter(SCH + "pattern"):
            plets = []
            rules = []
            for rule in pat.findall(SCH + "rule"):
                rlets = [(l.get("name"), self._compile(l.get("value"))) for l in rule.findall(SCH + "let")]
                asserts = [(a.get("id"), a.get("flag") or "error", self._compile(a.get("test")),
                            " ".join("".join(a.itertext()).split())) for a in rule.findall(SCH + "assert")]
                rules.append((rule.get("context"), self._compile(match_to_xpath(rule.get("context"))), rlets, asserts))
            self.patterns.append((pat.get("id"), plets, rules))
        self.rule_ids = {a[0] for _p, _l, rs in self.patterns for r in rs for a in r[3]}

    def _compile(self, expr):
        tok = self._cache.get(expr)
        if tok is None:
            tok = self._cache[expr] = self.parser.parse(_x(expr))
        return tok

    def validate(self, root):
        """root: an ElementTree element. Returns failed asserts as (id, flag, message, path).

        Like Saxon, which only evaluates a variable when a rule uses it, a variable that can't be evaluated
        (e.g. normalize-space() over two country codes) is left unset; a rule that then can't be evaluated is
        reported with flag "unchecked" instead of stopping the whole validation.
        """
        tree = elementpath.get_node_tree(ET.ElementTree(root))
        env = _lets(self.lets, tree, None, {})
        self._globals.clear()
        self._globals.update(env)
        failed = []
        for _pid, plets, rules in self.patterns:
            penv = _lets(plets, tree, None, env)
            seen = set()
            for ctx, ctx_tok, rlets, asserts in rules:
                try:
                    nodes = list(ctx_tok.select(XPathContext(tree, variables=penv)))
                except Exception as e:
                    failed += [(a[0], "unchecked", f"{a[3]} (not checked: {_short(e)})", ctx) for a in asserts]
                    continue
                for node in nodes:
                    if id(node) in seen:
                        continue
                    seen.add(id(node))
                    renv = _lets(rlets, tree, node, penv) if rlets else penv
                    for aid, flag, tok, msg in asserts:
                        try:
                            ok = tok.boolean_value(tok.evaluate(XPathContext(tree, item=node, variables=renv)))
                        except Exception as e:
                            failed.append((aid, "unchecked", f"{msg} (not checked: {_short(e)})", _path(node)))
                            continue
                        if not ok:
                            failed.append((aid, flag, msg, _path(node)))
        return failed


def _lets(lets, tree, item, env):
    out = dict(env)
    for name, tok in lets:
        try:
            out[name] = tok.evaluate(XPathContext(tree, item=item, variables=out))
        except Exception:
            out.pop(name, None)
    return out


def _short(e):
    m = re.search(r"\[err:\w+\] (.*)", str(e))
    return (m.group(1) if m else str(e))[:120]


def _path(node):
    parts = []
    while node is not None and getattr(node, "elem", None) is not None:
        tag = node.elem.tag
        parts.append(tag.split("}")[-1] if isinstance(tag, str) else "?")
        node = node.parent
    return "/" + "/".join(reversed(parts))
