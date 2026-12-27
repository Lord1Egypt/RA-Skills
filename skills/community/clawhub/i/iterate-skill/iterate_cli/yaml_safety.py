"""Small YAML integrity helpers shared by config readers/writers.

Two YAML features are legal but dangerous for a hand-edited config:

- **Duplicate keys** — PyYAML silently keeps the last one, so ``config set``
  used to rewrite the file and drop the earlier mapping (and its settings)
  without a word.
- **Recursive aliases** — ``goal: &g {a: *g}`` parses fine but later makes
  ``json.dumps`` / ``yaml.safe_dump`` raise ``ValueError`` (a traceback, and
  in the dump paths a half-finished rewrite).

Both checks are pure functions over already-read text/objects, so callers can
report a clean, actionable error before doing any work.
"""

from __future__ import annotations

from typing import Any

import yaml


def has_circular_reference(value: Any) -> bool:
    """Return True when ``value`` contains a container that contains itself.

    Shared (non-cyclic) aliases are allowed: only a node currently on the
    recursion path counts, so a mapping reused twice stays valid.
    """

    def _walk(node: Any, active: set[int]) -> bool:
        if isinstance(node, (dict, list, tuple)):
            marker = id(node)
            if marker in active:
                return True
            active.add(marker)
            try:
                children = node.values() if isinstance(node, dict) else node
                return any(_walk(child, active) for child in children)
            finally:
                active.discard(marker)
        return False

    return _walk(value, set())


def find_duplicate_keys(text: str) -> list[str]:
    """Return duplicate mapping keys found anywhere in a YAML document.

    Keys are compared by their scalar node text so ``2024-01-01`` and ``1``
    are detected too. Unparseable YAML returns an empty list — the caller's
    normal parse handles that error.
    """
    try:
        root = yaml.compose(text)
    except yaml.YAMLError:
        return []
    if root is None:
        return []

    duplicates: list[str] = []
    visited: set[int] = set()

    def _walk(node: yaml.Node) -> None:
        if id(node) in visited:
            return
        visited.add(id(node))
        if isinstance(node, yaml.MappingNode):
            seen: set[str] = set()
            for key_node, value_node in node.value:
                if isinstance(key_node, yaml.ScalarNode):
                    if key_node.value in seen:
                        duplicates.append(key_node.value)
                    seen.add(key_node.value)
                _walk(value_node)
        elif isinstance(node, yaml.SequenceNode):
            for child in node.value:
                _walk(child)

    _walk(root)
    # Stable order, no repeats: one duplicate pair should name one key.
    return list(dict.fromkeys(duplicates))
