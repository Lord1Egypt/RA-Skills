from pathlib import PurePosixPath

from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import types

def project_path(value, name="write path"):
    """A path relative to the project. A trailing slash or a leading ./ is spelling, not meaning: both are dropped."""
    sent = types.string(value, name, single_line=True)
    value = sent.rstrip("/") or sent
    while value.startswith("./"):
        # Only the ./ prefix is spelling: a slash after it stays, so .//a is refused like a//b.
        value = value[2:] or "."
    path = PurePosixPath(value)
    require(not path.is_absolute() and ".." not in path.parts and value == path.as_posix()
            and not any(ch in value for ch in "*?[\\]\x00"),
            f"Each {name} must be a normalized path relative to the project, without glob patterns.", field=name,
            value=sent, hint="Write it as a/b.py or a/dir: relative, without .., //, \\, NUL or glob characters.")
    return value


def within(path, root):
    return root == "." or path == root or path.startswith(root + "/")


def overlaps(left, right):
    return any(within(x, y) or within(y, x) for x in left for y in right)


def disjoint(left, right):
    a, b = left["files"], right["files"]
    return bool(a and b) and not overlaps(a, b)
