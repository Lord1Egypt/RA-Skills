#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只读依赖图谱工具：抽取项目内的文件引用关系与决策锚点，输出紧凑子图。

默认只读，不执行项目代码，不修改源码。仅 --save 时把索引写到项目记忆目录。
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict, deque

EXTS = ('.py', '.js', '.jsx', '.ts', '.tsx', '.php', '.java', '.go')
SKIP_DIRS = {'.git', '.hg', '.svn', 'node_modules', 'vendor', 'venv', '.venv',
             '__pycache__', 'dist', 'build', 'target', '.agent-memory'}
MAX_NODES = 80
MAX_FILE_BYTES = 2 * 1024 * 1024

PY_FROM = re.compile(r'^\s*from\s+([.\w]+)\s+import\s+([^\s#]+)', re.M)
PY_IMPORT = re.compile(r'^\s*import\s+([.\w][\w.]*)', re.M)
JS_IMPORT = re.compile(r'''(?:import|export)\s+(?:[^;'"]*?\s+from\s+)?['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\)''')
PHP_INCLUDE = re.compile(r'''\b(?:require|include)(?:_once)?\s*\(?\s*['"]([^'"]+)['"]''')
JAVA_IMPORT = re.compile(r'^\s*import\s+(?:static\s+)?([\w.]+)\s*;', re.M)
GO_IMPORT = re.compile(r'^\s*"([^"]+)"', re.M)
DECISION = re.compile(r'@why\s+(\S+)\s+(.+?)(?=\n|$)', re.M)


def rel(path, root):
    return os.path.relpath(path, root).replace(os.sep, '/')


def scan_files(root):
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith('.')]
        for name in files:
            if not name.lower().endswith(EXTS):
                continue
            path = os.path.join(base, name)
            try:
                if os.path.getsize(path) > MAX_FILE_BYTES:
                    continue
                with open(path, encoding='utf-8', errors='replace') as f:
                    text = f.read()
            except OSError:
                continue
            out.append((rel(path, root), text))
    return out


def candidates(spec, importer, ext):
    spec = spec.strip()
    if not spec or spec.startswith(('http://', 'https://', 'data:')):
        return []
    base = os.path.dirname(importer)
    if spec.startswith('.'):
        target = os.path.normpath(os.path.join(base, spec))
    elif ext == '.py':
        target = spec.replace('.', '/')
    else:
        target = spec
    out = []
    for suffix in ('', '.py', '.js', '.jsx', '.ts', '.tsx', '.php', '.java', '.go', '/__init__.py'):
        out.append(target + suffix)
    return list(dict.fromkeys(out))


def extract_refs(rel_path, text):
    ext = os.path.splitext(rel_path)[1].lower()
    refs = []
    if ext == '.py':
        for m in PY_FROM.finditer(text):
            mod = m.group(1)
            if mod.startswith('.'):
                refs.extend(candidates(mod, rel_path, ext))
            else:
                refs.extend(candidates(mod, rel_path, ext))
        for m in PY_IMPORT.finditer(text):
            refs.extend(candidates(m.group(1), rel_path, ext))
    elif ext in ('.js', '.jsx', '.ts', '.tsx'):
        for m in JS_IMPORT.finditer(text):
            refs.extend(candidates(m.group(1) or m.group(2), rel_path, ext))
    elif ext == '.php':
        for m in PHP_INCLUDE.finditer(text):
            refs.extend(candidates(m.group(1), rel_path, ext))
    elif ext == '.java':
        for m in JAVA_IMPORT.finditer(text):
            refs.extend(candidates(m.group(1), rel_path, ext))
    elif ext == '.go':
        for m in GO_IMPORT.finditer(text):
            refs.extend(candidates(m.group(1), rel_path, ext))
    return list(dict.fromkeys(refs))


def build_graph(root):
    files = scan_files(root)
    paths = {p for p, _ in files}
    out = defaultdict(set)
    incoming = defaultdict(set)
    decisions = []
    for rel_path, text in files:
        for ref in extract_refs(rel_path, text):
            if ref in paths and ref != rel_path:
                out[rel_path].add(ref)
                incoming[ref].add(rel_path)
        for m in DECISION.finditer(text):
            decisions.append({
                'id': m.group(1),
                'text': m.group(2).strip(),
                'file': rel_path,
                'line': text.count('\n', 0, m.start()) + 1,
            })
    return {
        'root': root,
        'files': sorted(paths),
        'outgoing': {k: sorted(v) for k, v in out.items() if v},
        'incoming': {k: sorted(v) for k, v in incoming.items() if v},
        'decisions': decisions,
    }


def resolve_query(graph, query):
    q = query.lower()
    hits = [p for p in graph['files'] if q in p.lower() or q == os.path.basename(p).lower()]
    if hits:
        return sorted(hits, key=lambda p: (len(p), p))[:8]
    symbols = []
    for p in graph['files']:
        stem = os.path.splitext(os.path.basename(p))[0].lower()
        if stem == q or q in stem:
            symbols.append(p)
    return sorted(symbols, key=lambda p: (len(p), p))[:8]


def subgraph(graph, starts, direction, depth):
    seen = set(starts)
    edges = []
    queue = deque((s, 0) for s in starts)
    while queue and len(seen) < MAX_NODES:
        node, d = queue.popleft()
        if d >= depth:
            continue
        nxt = []
        if direction in ('down', 'both'):
            nxt += graph['outgoing'].get(node, [])
        if direction in ('up', 'both'):
            nxt += graph['incoming'].get(node, [])
        for target in nxt:
            if target not in seen:
                seen.add(target)
                queue.append((target, d + 1))
            edges.append({'from': node if direction in ('down', 'both') else target,
                          'to': target if direction in ('down', 'both') else node})
    nodes = sorted(seen)
    dec = [d for d in graph['decisions'] if d['file'] in seen]
    return {'nodes': nodes, 'edges': edges, 'decisions': dec}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', default='.', help='项目根目录（默认当前目录）')
    parser.add_argument('--query', default='', help='按文件路径或符号名查询子图')
    parser.add_argument('--direction', choices=['up', 'down', 'both'], default='both', help='依赖方向（默认 both）')
    parser.add_argument('--depth', type=int, default=2, help='查询深度（默认 2）')
    parser.add_argument('--save', action='store_true', help='把完整索引写到项目记忆目录')
    parser.add_argument('--build', action='store_true', help='仅构建索引；与 --save 配合可落盘')
    parser.add_argument('--json', action='store_true', help='以 JSON 输出')
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        parser.error('root 不是目录: %s' % root)
    graph = build_graph(root)
    result = {
        'root': root,
        'file_count': len(graph['files']),
        'edge_count': sum(len(v) for v in graph['outgoing'].values()),
        'decision_count': len(graph['decisions']),
    }
    if args.query:
        starts = resolve_query(graph, args.query)
        result['query'] = args.query
        result['matches'] = starts
        result['subgraph'] = subgraph(graph, starts, args.direction, max(1, args.depth)) if starts else {'nodes': [], 'edges': [], 'decisions': []}
    elif args.json:
        result['files'] = graph['files']
        result['outgoing'] = graph['outgoing']
        result['incoming'] = graph['incoming']
        result['decisions'] = graph['decisions']

    if args.save:
        dest_dir = os.path.join(root, '.agent-memory')
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, 'graph.json')
        with open(dest, 'w', encoding='utf-8') as f:
            json.dump(graph, f, ensure_ascii=False, indent=2)
        result['saved_to'] = dest

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print('[GRAPH] root=%s files=%d edges=%d decisions=%d' % (
            root, result['file_count'], result['edge_count'], result['decision_count']))
        if args.query:
            sub = result['subgraph']
            print('  查询: %s' % args.query)
            print('  命中: %s' % (', '.join(result['matches']) or '无'))
            print('  子图: %d 节点 / %d 边 / %d 决策锚点' % (
                len(sub['nodes']), len(sub['edges']), len(sub['decisions'])))
            for node in sub['nodes'][:20]:
                print('    - %s' % node)
            if len(sub['nodes']) > 20:
                print('    ... 其余 %d 个节点省略' % (len(sub['nodes']) - 20))
        if args.save:
            print('  索引已写入: %s' % result['saved_to'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
