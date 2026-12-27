#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S2 声明式任务图执行器 — 可运行骨架。

设计来源：Phoenix WorkflowPathGenerator/WorkflowExecutor（仅借鉴模式，不照抄代码）。
核心思想：依赖由 produces/consumes 自动推导，而非人工编排步骤顺序。
零依赖、零联网。

节点格式：
{
  "nodes": [
    {"id": "registry", "produces": ["trials.json"], "consumes": [],
     "run": "python scripts/ct_registry.py --out {out}/trials.json"},
    {"id": "safety", "produces": ["signals.json"], "consumes": ["trials.json"],
     "run": "python scripts/ct_safety.py --in {in}/trials.json --out {out}/signals.json"},
    {"id": "merge", "produces": ["brief.json"], "consumes": ["signals.json"],
     "on_failure": "isolate"}
  ]
}
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set

NODE_STATUS = ("pending", "ready", "running", "succeeded", "failed", "skipped", "blocked")


@dataclass
class Node:
    id: str
    produces: List[str] = field(default_factory=list)
    consumes: List[str] = field(default_factory=list)
    requires: List[str] = field(default_factory=list)   # 显式前置（除数据依赖外）
    run: Optional[str] = None                            # shell 命令模板
    callable: Optional[Callable] = None                  # 或 Python 可调用对象
    on_failure: str = "fail"                             # fail / isolate / retry
    retries: int = 0
    can_cache: bool = False                              # 复用上次结果（Phoenix LastExecutionResult）
    level: int = 0
    status: str = "pending"
    result: Any = None
    error: Optional[str] = None

    def __post_init__(self):
        if self.on_failure not in ("fail", "isolate", "retry"):
            raise ValueError(f"invalid on_failure: {self.on_failure}")


class TaskGraph:
    def __init__(self, nodes: List[Node], workdir: str = ".", cache_dir: str = ".task_cache"):
        self.nodes: Dict[str, Node] = {n.id: n for n in nodes}
        self.workdir = workdir
        self.cache_dir = cache_dir
        self._build_edges()

    # ---- 依赖推导（核心）----
    def _build_edges(self) -> None:
        producers: Dict[str, List[str]] = {}
        for n in self.nodes.values():
            for art in n.produces:
                producers.setdefault(art, []).append(n.id)

        for n in self.nodes.values():
            # 数据依赖：consumes 的 artifact 由谁产出
            for art in n.consumes:
                for pid in producers.get(art, []):
                    if pid != n.id and pid not in n.requires:
                        n.requires.append(pid)
            # 显式 requires 去重
            n.requires = list(dict.fromkeys(n.requires))

        # 拓扑排序（Kahn）+ 层级计算
        indeg = {k: len(v.requires) for k, v in self.nodes.items()}
        dependents: Dict[str, List[str]] = {k: [] for k in self.nodes}
        for nid, node in self.nodes.items():
            for req in node.requires:
                if req not in self.nodes:
                    raise ValueError(f"node {nid} requires unknown node {req}")
                dependents[req].append(nid)

        queue = [k for k, d in indeg.items() if d == 0]
        self.order: List[str] = []
        while queue:
            nid = queue.pop(0)
            self.order.append(nid)
            node = self.nodes[nid]
            if node.requires:
                node.level = max(self.nodes[r].level for r in node.requires) + 1
            for dep in dependents[nid]:
                indeg[dep] -= 1
                if indeg[dep] == 0:
                    queue.append(dep)
        if len(self.order) != len(self.nodes):
            raise ValueError("cycle detected in task graph")

    # ---- 缓存 ----
    def _cache_key(self, node: Node) -> str:
        raw = json.dumps({"id": node.id, "run": node.run,
                          "requires": node.requires}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def _cache_path(self, node: Node) -> str:
        return os.path.join(self.cache_dir, f"{node.id}.{self._cache_key(node)}.json")

    # ---- 执行 ----
    def run(self, variables: Optional[Dict[str, str]] = None) -> Dict[str, Node]:
        """按拓扑序执行。

        使用工作队列而非单次线性遍历：失败可重试的节点会重新入队并在其后继被
        检查前完成；fail 模式才停止整个图，isolate 模式则继续执行其余分支。
        """
        variables = variables or {}
        os.makedirs(self.cache_dir, exist_ok=True)
        queue = list(self.order)
        hard_stop = False
        while queue:
            nid = queue.pop(0)
            node = self.nodes[nid]
            if node.status in ("succeeded", "skipped", "blocked"):
                continue

            # 前驱状态检查（失败传播）
            failed_reqs = [r for r in node.requires
                           if self.nodes[r].status in ("failed", "blocked")]
            if failed_reqs:
                node.status = "blocked"
                node.error = f"upstream failed: {failed_reqs}"
                if node.on_failure == "fail":
                    hard_stop = True
                continue
            if hard_stop:
                node.status = "blocked"
                node.error = "hard stop: an upstream node failed in fail mode"
                continue

            # 缓存复用
            cp = self._cache_path(node)
            if node.can_cache and os.path.exists(cp):
                with open(cp, encoding="utf-8") as f:
                    node.result = json.load(f)
                node.status = "succeeded"
                continue

            # 执行
            node.status = "running"
            try:
                if node.callable:
                    node.result = node.callable(variables)
                elif node.run:
                    cmd = node.run
                    for k, v in variables.items():
                        cmd = cmd.replace("{" + k + "}", v)
                    env = dict(os.environ)
                    env["CT_GRAPH_NODE"] = node.id
                    p = subprocess.run(cmd, shell=True, cwd=self.workdir,
                                       env=env, capture_output=True, text=True)
                    if p.returncode != 0:
                        raise RuntimeError(f"exit={p.returncode}: {p.stderr[-500:]}")
                    node.result = {"stdout": p.stdout[-2000:], "returncode": p.returncode}
                else:
                    node.result = None
                node.status = "succeeded"
                if node.can_cache:
                    with open(cp, "w", encoding="utf-8") as f:
                        json.dump(node.result, f, ensure_ascii=False, default=str)
            except Exception as e:
                node.error = str(e)
                if node.retries > 0:
                    node.retries -= 1
                    node.status = "pending"
                    # 重新排到队尾，保证本轮后继检查前先重试
                    queue.append(nid)
                    continue
                node.status = "failed" if node.on_failure != "isolate" else "skipped"
                if node.on_failure == "fail":
                    hard_stop = True
        return self.nodes

    def summary(self) -> Dict[str, Any]:
        counts: Dict[str, int] = {}
        for n in self.nodes.values():
            counts[n.status] = counts.get(n.status, 0) + 1
        return {"order": self.order, "counts": counts}


def from_spec(spec: Dict[str, Any], **kw) -> TaskGraph:
    return TaskGraph([Node(**n) for n in spec.get("nodes", [])], **kw)


__all__ = ["Node", "TaskGraph", "from_spec", "NODE_STATUS"]
