"""Snapshots of a project's files, so that `crew changes` can show what a member did.

They live in a private bare repository, <project>/.crew/snap.git. The project's own git
(index, objects, refs) is never written to, and the project need not be a git repository.

A snapshot holds the content of text files up to a budget, and the names of the files it
leaves out (media, big files, credentials, whatever exceeds the budget). Of those, only
the fact that they changed can be told. A snapshot id is "<tree>.<blob of those names>".
"""
import collections
import contextlib
import fcntl
import json
import os
import re
import stat
import subprocess
import time

REPO = os.path.join(".crew", "snap.git")
MAX_BYTES = 1000000
MAX_FILES = 6000          # files whose content is kept
MAX_TOTAL = 60000000     # bytes of them
MAX_SCAN = 300000        # files looked at
MAX_LOOSE = 20000        # objects kept before unused ones are dropped
TIMEOUT = 60
SKIP_DIRS = {".git", ".hg", ".svn", ".crew", "node_modules", "__pycache__", ".venv", "venv",
             ".tox", ".cache", ".gradle", ".next", "Pods", "DerivedData"}
SKIP_FILES = re.compile(r"(\.crew\.json|.*-crew\.command|\.DS_Store)$")
SECRET = re.compile(r"(\.env(\..+)?|.*\.(pem|key|p12|pfx|tfvars|keystore)|id_(rsa|dsa|ecdsa|ed25519)"
                    r"|credentials(\.json)?|\.netrc|\.npmrc|\.pypirc)$", re.I)
BINARY = re.compile(r".*\.(mp4|mov|mkv|webm|avi|mp3|wav|m4a|aac|flac|ogg|png|jpe?g|gif|webp|bmp|ico"
                    r"|tiff?|heic|psd|pdf|docx?|xlsx?|pptx?|zip|gz|tgz|bz2|xz|zst|7z|rar|dmg|jar|whl"
                    r"|woff2?|ttf|otf|so|dylib|dll|exe|o|a|class|pyc|npy|npz|pt|pth|onnx|safetensors"
                    r"|gguf|parquet|sqlite3?|db)$", re.I)


class Error(Exception):
    pass


def _env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


# every setting git init and take() write there, and every file they leave at its top
OWN = {"core": {"repositoryformatversion", "filemode", "bare", "ignorecase", "precomposeunicode",
                "symlinks", "autocrlf", "safecrlf", "quotepath"}, "gc": {"auto"}}
OWN_FILES = {"config", "config.lock", "HEAD", "index", "index.lock", "objects", "refs", "packed-refs",
             "description"}


def _own(d):
    """Error when the private repository is not as crew makes it. One that came with the
    project (a cloned repository) can name a command in its settings or hooks, or point
    git at another folder that does, and git would run it."""
    repo = os.path.join(d, REPO)
    bad = Error("快照仓库 %s 不是 crew 建的样子（设置被改过，或多了别的文件）。"
                "确认来源后删掉这个文件夹，下次交办时会重建。" % repo)
    if not os.path.lexists(repo):
        return  # not created yet
    if os.path.islink(repo) or not os.path.isdir(repo):
        raise bad
    names = os.listdir(repo)
    if set(names) - OWN_FILES or any(os.path.islink(os.path.join(repo, x)) for x in names):
        raise bad
    try:
        with open(os.path.join(repo, "config"), encoding="utf-8") as f:
            lines = [x.strip() for x in f.read().splitlines()]
    except OSError:
        return  # git init has not written it yet
    section = None
    for line in lines:
        if not line or line[0] in "#;":
            continue
        head = re.fullmatch(r"\[(\w+)\]", line)
        if head:
            section = head.group(1).lower()
        if section not in OWN or not head and line.split("=", 1)[0].strip().lower() not in OWN[section]:
            raise bad


def _git(d, *argv, stdin=None):
    """Run git on the private repository with the project as its work tree."""
    _own(d)
    try:
        r = subprocess.run(["git", "--git-dir", os.path.join(d, REPO), "--work-tree", d, *argv],
                           cwd=d, input=stdin, capture_output=True, env=_env(), timeout=TIMEOUT)
    except FileNotFoundError:
        raise Error("没有安装 git")
    except subprocess.TimeoutExpired:
        raise Error("git 超过 %d 秒没有完成" % TIMEOUT)
    if r.returncode != 0:
        raise Error(r.stderr.decode("utf-8", "replace").strip()[:300] or "git %s 失败" % argv[0])
    return r.stdout


def _project_git(d, *argv):
    try:
        r = subprocess.run(["git", "-C", d, *argv], capture_output=True, env=_env(), timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def files(d, known=()):
    """(paths to record, paths left out), relative to d. In a git project: tracked files
    and untracked ones that are not ignored. `known`, recorded before, stay in. New ones
    come in by directory, the smallest first: a folder of thousands is downloaded or
    generated more often than written by hand."""
    listed = None
    if _project_git(d, "check-ignore", "-q", d) is None:  # not inside an ignored folder
        listed = _project_git(d, "ls-files", "-co", "--exclude-standard", "-z")
    if listed is not None:
        paths = [p for p in os.fsdecode(listed).split("\0") if p and not p.startswith(".crew/")]
    else:
        paths = []
        for root, dirs, names in os.walk(d):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            paths += [os.path.relpath(os.path.join(root, n), d) for n in names]
            if len(paths) > MAX_SCAN:
                break
    if len(paths) > MAX_SCAN:
        raise Error("文件超过 %d 个" % MAX_SCAN)
    known, size, out = set(known), {}, []
    for p in set(paths):
        full, name = os.path.join(d, p), os.path.basename(p)
        if SKIP_FILES.match(name):
            continue
        try:
            st = os.lstat(full)
        except OSError:
            continue
        if stat.S_ISLNK(st.st_mode):
            size[p] = 0
        elif stat.S_ISREG(st.st_mode):
            if st.st_size > MAX_BYTES or SECRET.match(name) or BINARY.match(name) \
                    or not os.access(full, os.R_OK):
                out.append(p)
            else:
                size[p] = st.st_size

    def folder(p):
        return tuple(p.split("/")[:-1][:2])
    crowd = collections.Counter(map(folder, size))
    keep = [p for p in size if p in known]
    total = sum(size[p] for p in keep)
    for p in sorted(size.keys() - known, key=lambda p: (crowd[folder(p)], p)):
        if len(keep) < MAX_FILES and total + size[p] <= MAX_TOTAL:
            keep.append(p)
            total += size[p]
        else:
            out.append(p)
    return sorted(keep), sorted(out)


@contextlib.contextmanager
def _lock(d):
    with open(os.path.join(d, ".crew", "snap.lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def take(d, keep=()):
    """Record the project's files as they are now; the snapshot id. `keep`: ids still
    needed, everything else may be dropped when the store has grown."""
    os.makedirs(os.path.join(d, ".crew"), exist_ok=True)
    with _lock(d):
        if not os.path.exists(os.path.join(d, REPO, "HEAD")):
            # an empty template: no sample hooks, and none of the user's own
            if _project_git(d, "init", "-q", "--bare", "--template=", REPO) is None:
                raise Error("建不了快照仓库（没有安装 git，或目录不可写）")
            for k, v in (("core.autocrlf", "false"), ("core.safecrlf", "false"), ("gc.auto", "0"),
                         ("core.quotepath", "false")):
                _git(d, "config", k, v)
        was = [p for p in os.fsdecode(_git(d, "ls-files", "-z")).split("\0") if p]
        now, out = files(d, was)
        gone = sorted(set(was) - set(now))
        if gone:
            _git(d, "update-index", "--force-remove", "-z", "--stdin",
                 stdin=os.fsencode("\0".join(gone) + "\0"))
        if now:
            _git(d, "update-index", "--add", "--remove", "--replace", "-z", "--stdin",
                 stdin=os.fsencode("\0".join(now) + "\0"))
        blob = _git(d, "hash-object", "-w", "--stdin", stdin=json.dumps(out).encode())
        ids = [_git(d, "write-tree").decode().strip(), blob.decode().strip()]
        loose = re.match(rb"(\d+) objects", _git(d, "count-objects"))
        if loose and int(loose.group(1)) > MAX_LOOSE:
            _git(d, "prune", "--expire=now", "--", *ids, *[x for k in keep if k for x in k.split(".")])
        return ".".join(ids)


def _tree(snap):
    return snap.split(".")[0]


def left_out(d, snap):
    return set(json.loads(_git(d, "cat-file", "blob", snap.split(".")[1])))


def changed(d, a, b, since, until):
    """What differs between snapshots a and b, taken at `since` and `until`:
    ([{path, status, added, removed}], paths of which only the fact is known)."""
    opts = ("--no-ext-diff", "--no-textconv", "--no-renames", "-z", _tree(a), _tree(b))
    st = os.fsdecode(_git(d, "diff", "--name-status", *opts)).split("\0")
    status = dict(zip(st[1::2], st[0::2]))
    out_a, out_b, rows, hidden = left_out(d, a), left_out(d, b), [], set()
    for line in os.fsdecode(_git(d, "diff", "--numstat", *opts)).split("\0"):
        if not line:
            continue
        add, rem, path = line.split("\t", 2)
        kind = status.get(path, "M")
        if (kind == "A" and path in out_a) or (kind == "D" and path in out_b):
            hidden.add(path)  # moved in or out of the recorded set, not created or deleted
            continue
        rows.append({"path": path, "status": {"A": "新增", "D": "删除"}.get(kind, "修改"),
                     "added": None if add == "-" else int(add),
                     "removed": None if rem == "-" else int(rem)})
    recorded = {r["path"] for r in rows}
    for p in out_b - recorded:
        try:
            t = os.lstat(os.path.join(d, p)).st_mtime
        except OSError:
            continue
        if since <= t <= until:
            hidden.add(p)
    gone = {p for p in out_a - out_b - recorded if not os.path.lexists(os.path.join(d, p))}
    return rows, sorted(hidden | gone)


def patch(d, a, b, hidden=(), color=False):
    return _git(d, "diff", "--no-ext-diff", "--no-textconv", "-M",
                "--color=always" if color else "--no-color", _tree(a), _tree(b), "--", ".",
                *[":(exclude,literal)" + p for p in hidden if len(hidden) < 500])


def clock(at):
    return time.strftime("%m-%d %H:%M", time.localtime(at))
