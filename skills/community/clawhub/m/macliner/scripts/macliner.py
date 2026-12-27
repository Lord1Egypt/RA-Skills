#!/usr/bin/python3
"""macliner.py - measure a Mac, plan its cleaning, updates and checks, then do exactly the plan.

  macliner.py plan [--json FILE]        read-only: what would go (with sizes), what needs a choice, what is
                                        out of date, what is wrong, what is never touched; saves the plan
  macliner.py apply [FILE]              does every «auto» line of the saved plan
  macliner.py apply [FILE] --only ID …  does only the named lines («ask», «update», «setting» or «auto»)
  macliner.py apply … --keep PATH …     leaves these files or folders in this one run, whatever line holds them
  macliner.py list ID … [--json FILE]   every path behind the named lines of the saved plan
  macliner.py remember --yes ID … --no ID … --protect PATH …
                                        keeps standing answers in ~/.config/macliner/answers.json

The plan is saved to FILE, by default macliner-plan.json in the system's temporary folder, and «apply»
reads the same file. A plan older than 3 hours or from another Mac is refused: make a new one.
Deletes for real (no Trash). Every path is checked again against the never-touch list before it goes.
Never asks for a password: lines that need an administrator are printed as commands for the person.
Python 3.9+ standard library and macOS's own commands; Homebrew and mas are used when installed.
Exit codes: 0 done, 1 some lines failed, 2 plan missing, stale or an unknown id, 64 wrong usage.
"""
import datetime as dt
import fnmatch
import glob
import hashlib
import json
import os
import plistlib
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unicodedata

HOME = os.path.expanduser("~")
H = lambda p: os.path.join(HOME, p)
ENV = dict(os.environ, PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:" + os.environ.get("PATH", ""),
           HOMEBREW_NO_AUTO_UPDATE="1", HOMEBREW_NO_ENV_HINTS="1", HOMEBREW_NO_ASK="1",
           HOMEBREW_NO_AUTOREMOVE="1",  # else «cleanup» and «uninstall» remove unasked what [brew-unused] asks about
           NO_COLOR="1", TERM="dumb")
DEFAULT_PLAN = os.path.join(tempfile.gettempdir(), "macliner-plan.json")
ANSWERS = H(".config/macliner/answers.json")
# Until 0.2.0 (2026-11-18) the skill was named mac-clean and kept its answers here: read once if the new file is
# missing; «remember» then writes the new one.
OLD_ANSWERS = H(".config/mac-clean/answers.json")

# Never deleted, whatever a line of the plan says. Globs, matched against the real path and every parent.
# The person's own files and libraries (cannot be recreated), credentials, cloud folders, assistants' own data,
# and what takes hours to get back (virtual machines, simulators, archives, AI models, browsers that tools
# keep in cache folders). A person adds more with «remember --protect PATH».
PROTECTED = [
    H("Desktop"), H("Documents"), H("Library/Mobile Documents"), H("Library/CloudStorage"),
    H("Pictures/*.photoslibrary"), H("Pictures/Photo Booth Library"), H("Music/Music"), H("Music/iTunes"),
    H("Music/GarageBand"), H("Movies/TV"), H("Movies/*.imovielibrary"), H("Movies/*.fcpbundle"),
    H("Library/Mail"), H("Library/Messages"), H("Library/Keychains"), "/Library/Keychains",
    H("Library/Application Support/MobileSync"),                   # iPhone and iPad backups
    H(".ssh"), H(".gnupg"), H(".config"), H(".local"), H(".aws"), H(".kube"), H(".docker"),
    H(".claude"), H(".claude.json"), H(".codex"), H(".gemini"), H(".agents"), H(".cursor"),
    H(".openclaw"), H(".hermes"), H(".opencode"),
    H("Library/Application Support/Claude"), H("Library/Application Support/Code/User"),
    H(".tart"), H("Parallels"), H("Virtual Machines.localized"), H("Library/Containers/com.utmapp.UTM"),
    H("Library/Containers/com.docker.docker"), H(".colima"), H(".orbstack"),
    H("Library/Developer/CoreSimulator"), H("Library/Developer/Xcode/Archives"), H("Library/Developer/Xcode/UserData"),
    "/Applications/Xcode*.app", "/Library/Developer",
    H(".ollama"), H(".lmstudio"), H(".cache/lm-studio"), H(".cache/huggingface"), H(".cache/torch"), H(".cache/whisper"),
    H("Library/Caches/ms-playwright*"), H("Library/Caches/Cypress"), H("Library/Caches/camoufox"), H(".cache/puppeteer"),
    H("Library/Caches/macliner"),
    # JetBrains IDEs and Android Studio keep Local History (undo of weeks) in their cache folders
    H("Library/Caches/JetBrains"), H("Library/Caches/Google/AndroidStudio*"), H("Library/Caches/IntelliJIdea*"),
    H("Library/Caches/PyCharm*"), H("Library/Caches/WebStorm*"), H("Library/Caches/AndroidStudio*"),
    H("Library/Caches/pypoetry/virtualenvs"),                       # Poetry's environments of living projects
    "/Volumes/*/*",                                                 # files on other disks (their Trash: own line)
    "/System", "/usr", "/bin", "/sbin", "/private/var/db",
]
# Libraries that look like one file in Finder: never deleted wherever they lie, alone or inside a folder that goes.
LIBRARIES = (".photoslibrary", ".migratedphotolibrary", ".aplibrary", ".imovielibrary", ".fcpbundle", ".tvlibrary",
             ".musiclibrary", ".photolibrary", ".lrlibrary")
# Exceptions inside protected globs: the person's own Trash folder on another disk.
UNPROTECTED = ["/Volumes/*/.Trashes/%d/*" % os.getuid()]
# Folders in ~/Library/Caches that are package caches of developer tools: deleting them is safe but the next
# build downloads everything again, so they are a choice, not a sweep.
DEV_CACHES = {"pip", "Yarn", "go-build", "CocoaPods", "org.carthage.CarthageKit", "node-gyp", "pnpm",
              "deno", "bun", "composer", "uv", "Homebrew"}
PACKAGE_CACHES = (".npm/_cacache", ".cache/uv", ".gradle/caches", ".cargo/registry/cache")
# Apple's own caches without a com.apple. prefix: system services manage them (sync state, maps, wallet).
APPLE_CACHE_NAMES = {"CloudKit", "GeoServices", "PassKit", "FamilyCircle", "Animoji", "AppleMediaServices",
                     "SiriTTS", "Metadata", "CrashReporter"}

T0 = time.time()
ITEMS, NOTES, UNFINISHED = [], [], set()


# ------------------------------------------------------------------------------------------------- helpers

def run(cmd, timeout=60):
    """Run a command with a hard time limit; never reads stdin. Returns (exit code, stdout+stderr)."""
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env=ENV, timeout=timeout, universal_newlines=True, errors="replace")
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired as e:
        got = e.stdout or ""
        got = got.decode("utf-8", "replace") if isinstance(got, bytes) else got
        return 124, got.rpartition("\n")[0] + "\ntimed out after %d s" % timeout  # the last line may be cut
    except OSError as e:
        return 127, "%s: %s" % (cmd[0], e)


def have(tool):
    return shutil.which(tool, path=ENV["PATH"]) is not None


def load_answers():
    p = ANSWERS if os.path.exists(ANSWERS) or not os.path.exists(OLD_ANSWERS) else OLD_ANSWERS
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            a = json.load(f)
        if not (isinstance(a, dict) and all(isinstance(a.get(k, []), list) for k in ("yes", "no", "protect"))):
            raise ValueError("not an answers file")
        odd = [x for x in a.get("protect", []) if not isinstance(x, str) or not x.startswith(("/", "~"))]
        if odd:  # a slip of the pen there would protect nothing
            raise ValueError("in «protect», not a path from / or ~: " + ", ".join(map(str, odd)))
        return a
    except (OSError, ValueError) as e:
        # read as empty, it would drop every protected path without a word
        print("%s cannot be read (%s). It holds the protected paths, so nothing is done: mend or delete it first."
              % (p, e), file=sys.stderr)
        sys.exit(2)


ANS = load_answers()


def norm(p):
    """The usual macOS disk takes no notice of letter case or of how an accented letter is stored."""
    return unicodedata.normalize("NFC", p).casefold()


# The person's own paths are taken literally ([2019] in a name is no pattern), as written and as resolved.
OWN = {norm(f(os.path.expanduser(p))) for p in ANS.get("protect", []) for f in (os.path.abspath, os.path.realpath)}
GUARD = [norm(g) for g in PROTECTED]
# but a pattern written into the file by hand (~/Movies/Raw*) goes on working as one
OWN_GLOBS = [norm(os.path.abspath(os.path.expanduser(p))) for p in ANS.get("protect", [])
             if re.search(r"[*?]", p) and not os.path.lexists(os.path.expanduser(p))]
_inside = None


def protected(path):
    full = os.path.expanduser(path)
    real = os.path.realpath(full)
    for cand in {real, os.path.abspath(full)}:
        # the exception holds only for what really lies there: a disk image can carry a Trash that is a link elsewhere
        guard = [] if cand == real and any(fnmatch.fnmatchcase(cand, u) for u in UNPROTECTED) else GUARD
        p = norm(cand)
        while p not in ("/", ""):
            if p in OWN or p.endswith(LIBRARIES) or any(fnmatch.fnmatchcase(p, g) for g in guard + OWN_GLOBS):
                return True
            p = os.path.dirname(p)
    return False


def holds(path, limit=None):
    """What inside a folder must not go with it: a protected path, a photo library, another disk. None when nothing.
    With a limit, a folder too large to look through in time counts as holding something."""
    global _inside
    if os.path.islink(path) or not os.path.isdir(path):
        return None
    if _inside is None:
        _inside = {norm(os.path.realpath(x)): x for g in PROTECTED + ANS.get("protect", [])
                   for x in glob.glob(os.path.expanduser(g))}
        _inside.update((x, x) for x in OWN if x not in _inside)
    here = norm(os.path.realpath(path)).rstrip("/") + "/"
    for x, shown in _inside.items():
        if x.startswith(here):
            return short(shown)
    dev, end = os.lstat(path).st_dev, time.time() + limit if limit else None
    for root, dirs, _ in os.walk(path):
        if end and time.time() > end:
            return "too many files to look through"
        for d in dirs:
            q = os.path.join(root, d)
            try:
                if norm(d).endswith(LIBRARIES) or os.lstat(q).st_dev != dev:
                    return q
            except OSError:
                pass
    return None


# Lines carried out by another program's command name no paths: what the person protects inside its place holds the line.
PLACES = {"brew": (H("Library/Caches/Homebrew"), "/opt/homebrew", "/usr/local/Homebrew", "/usr/local/Cellar", "/usr/local/Caskroom"),
          "brew-unused": ("/opt/homebrew", "/usr/local/Cellar"), "sim-unavailable": (H("Library/Developer/CoreSimulator"),)}


def guarded(id):
    """The person's own protected path that lies in the place of this line's command, or around it; else None."""
    for x in OWN:
        for q in map(norm, PLACES.get(id, ())):
            if (x + "/").startswith(q + "/") or (q + "/").startswith(x.rstrip("/") + "/"):
                return x
    return None


KEPT = []


def stays(p):
    """For the plan: True when P may not go; it is then named in the plan with its size, not passed over in silence."""
    why = "never touched" if protected(p) else None
    if not why:
        x = holds(p, 20)
        why = "holds " + x if x else None
    if why:
        KEPT.append((p, why))
    return bool(why)


def newest(path, limit=20):
    """The latest change anywhere inside: a folder's own date does not move when a file deep in it does.
    A folder too large to look through in time counts as changed now."""
    end = time.time() + limit
    t = os.lstat(path)
    t = max(t.st_mtime, t.st_ctime)
    if os.path.isdir(path) and not os.path.islink(path):
        for root, dirs, files in os.walk(path):
            if time.time() > end:
                return time.time()
            for n in dirs + files:
                try:
                    t = max(t, os.lstat(os.path.join(root, n)).st_mtime)
                except OSError:
                    pass
    return t


def changed(path, since):
    """Written to since then, or something put into it: opening a file and deleting one from a folder do not count."""
    now = time.time()
    fresh = lambda t: since < t <= now  # a date in the future says nothing
    if os.path.islink(path) or not os.path.isdir(path):
        return fresh(os.lstat(path).st_mtime)
    for root, dirs, files in os.walk(path):
        for n in dirs:
            try:
                st = os.lstat(os.path.join(root, n))
                # a folder moved in whole: its record and its new parent's list are new, its own list is not
                if fresh(st.st_ctime) and not fresh(st.st_mtime) and fresh(os.lstat(root).st_mtime):
                    return True
            except OSError:
                pass
        for n in files:
            try:
                st = os.lstat(os.path.join(root, n))
                # a file moved in brings its old date: its own record and its folder's list are new then
                if n != ".DS_Store" and (fresh(st.st_mtime) or fresh(st.st_ctime) and fresh(os.lstat(root).st_mtime)):
                    return True
            except OSError:
                pass
    return False


def digest(p, head=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        if head:
            h.update(f.read(head))
        else:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
    return h.hexdigest()


def clean(text):
    """A file name can hold line breaks and control characters; printed raw they could pass for lines of the plan."""
    # The narrow space macOS writes before AM and PM in the names of screenshots stays, or the printed path would lead nowhere.
    return "".join(c if c.isprintable() or unicodedata.category(c) == "Zs" else "?" for c in text)


def size_of(path, limit=60):
    """Allocated bytes of a file or folder; None when it could not be read in time."""
    if not os.path.lexists(path):
        return 0
    if os.path.islink(path) or not os.path.isdir(path):
        try:
            return os.lstat(path).st_blocks * 512
        except OSError:
            return None
    end, total, stack = time.time() + limit, 0, [path]
    while stack:
        if time.time() > end:
            return None
        try:
            with os.scandir(stack.pop()) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            total += e.stat(follow_symlinks=False).st_blocks * 512
                    except OSError:
                        pass
        except OSError:
            pass
    return total


def human(n):
    if n is None:
        return "?"
    for unit, k in (("TB", 1e12), ("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if n >= k:
            return "%.1f %s" % (n / k, unit)
    return "%d B" % n


def n_(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def short(p):
    return p.replace(HOME, "~", 1) if p.startswith(HOME) else p


# Lines whose content is new every time: yesterday's yes says nothing about today's files.
ASK_EACH_TIME = ("dl-old", "dl-installers", "dl-partial", "brew-unused", "sim-unavailable", "trash-new", "xtrash-new:", "app:", "orphan:",
                 "large:")


def typed(raw):
    """The id as it is typed into a shell in single quotes."""
    id = re.sub(r"[^\w .,:/~+@%#()\[\]=-]", "_", raw)
    if id != raw:  # «Bob's» and «Bob!s» must not share one standing answer
        id += "~" + hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:4]
    return id


def former(id):
    """Until 0.2.4 a large cache was known by its last folder's name."""
    return typed("bigcache:" + os.path.basename(id)) if id.startswith("bigcache:") else id


def add(id, cls, title, size=None, paths=(), action=None, why="", detail=()):
    """cls: auto (done without asking), ask (a person's choice), update, setting (left as macOS has it unless the
    person asks), warn (a problem), report (a fact), keep (never touched), ok (a check that is right)."""
    raw = id
    id = typed(raw)
    # A «no» given to the former name still holds, a «yes» is asked again.
    said = lambda key: bool(({id, raw, re.sub("=.*", "", id)} | ({former(raw)} if key == "no" else set())) & set(ANS.get(key, [])))
    title, detail = clean(title), [clean(d) for d in detail]
    if guarded(id):
        cls, title, action = "keep", title + " (left: holds the protected %s)" % clean(guarded(id)), None
    if cls in ("auto", "ask", "setting") and said("no"):
        cls, title, action = "keep", title + " (left: standing answer)", None
    elif cls in ("ask", "update") and said("yes") and not id.startswith(ASK_EACH_TIME):
        cls, title = "auto", title + " (standing answer: yes)"
    ITEMS.append(dict(id=id, cls=cls, title=title, size=size, paths=list(paths), action=action, why=why,
                      detail=list(detail)))


def listdir(p):
    try:
        return sorted(os.listdir(p))
    except OSError:
        return []


def full_disk_access():
    """Folders macOS guards with Full Disk Access answer «Operation not permitted» without it (no dialog)."""
    for p in (H("Library/Safari"), H("Library/Mail"), H("Library/Messages"), H("Library/Cookies"),
              "/Library/Preferences/com.apple.TimeMachine.plist"):
        if os.path.lexists(p):
            try:
                if os.path.isdir(p):
                    os.listdir(p)
                else:
                    open(p, "rb").close()
                return True
            except PermissionError:
                return False
            except OSError:
                continue
    return False


FDA = full_disk_access() and not os.environ.get("MACLINER_TEST_NO_FDA")


def running_apps():
    """Bundle ids and names of the open apps (lsappinfo: no permission needed)."""
    rc, out = run(["lsappinfo", "list"], 15)
    ids = set(x.lower() for x in re.findall(r'bundleID="([^"]+)"', out))
    names = set(x.lower() for x in re.findall(r'^\s*\d+\) "([^"]+)"', out, re.M))
    # and by the bundle's own file name: Visual Studio Code.app calls itself «Code»
    names |= set(os.path.basename(x)[:-4].lower() for x in re.findall(r'bundle path="([^"]+\.app)"', out))
    return ids, names


RUN_IDS, RUN_NAMES = running_apps()


def is_open(name, ids=None, names=None):
    ids, names = ids or RUN_IDS, names or RUN_NAMES
    n = name.lower()
    return n in ids or n in names or any(i.count(".") >= 2 and i.split(".")[1] == n and not i.startswith("com.apple.")
                                         for i in ids)


# ------------------------------------------------------------------------------------------------ the sweep

def caches():
    """Regenerable caches of apps (~/Library/Caches and, with Full Disk Access, the apps' own containers)."""
    roots = [H("Library/Caches")]
    if FDA:
        roots += sorted(glob.glob(H("Library/Containers/*/Data/Library/Caches")))
    sweep, dev, big, skipped = [], [], [], []
    for root in roots:
        owner = root.split("/Containers/")[1].split("/")[0] if "/Containers/" in root else None
        if owner and (owner.startswith("com.apple.") or is_open(owner)):
            continue
        names = listdir(root)
        # Google's folder holds Chrome's cache beside Android Studio's Local History: then its folders one by one
        inside = [n for n in names if not n.startswith(("com.apple.", ".")) and holds(os.path.join(root, n), 20)]
        names = [n for n in names if n not in inside] + [os.path.join(n, x) for n in inside for x in listdir(os.path.join(root, n))]
        for n in names:
            p = os.path.join(root, n)
            top = n.split("/")[0]
            if n.startswith("com.apple.") or n in APPLE_CACHE_NAMES or n.startswith(".") or top == "pypoetry":
                continue
            if stays(p):
                continue
            if root == H("Library/Caches") and n in DEV_CACHES:
                dev.append(p)
                continue
            if not owner and (is_open(top) or is_open(os.path.basename(n))):
                skipped.append(top)
                continue
            s = size_of(p, 30)  # None: too much to count in time, so surely large
            (big if s is None or s >= 1e9 else sweep).append((p, s))
    if sweep:
        sweep.sort(key=lambda x: -x[1])
        add("caches", "auto", "App caches: " + n_(len(sweep), "folder"), sum(s for _, s in sweep), [p for p, _ in sweep],
            {"kind": "paths", "caches": True}, "apps rebuild their caches when needed",
            ["%s  %s" % (human(s), short(p)) for p, s in sweep[:8]]
            + (["skipped, app open: " + ", ".join(sorted(set(skipped)))] if skipped else []))
    for p, s in big:
        add("bigcache:" + short(p), "ask", "Large cache%s: %s" % (" (too many files to measure)" if s is None
            else "", short(p)), s, [p], {"kind": "paths", "caches": True},
            "a cache this large may hold something slow to get back (offline media, downloaded models)")
    dev = [(p, size_of(p, 60)) for p in dev if p != H("Library/Caches/Homebrew")]
    dev = [(p, s) for p, s in dev if not holds(p)]
    for p in [H("Library/Caches/pypoetry/cache"), H("Library/Caches/pypoetry/artifacts")] + [H(x) for x in PACKAGE_CACHES]:
        if os.path.isdir(p) and not protected(p):
            dev.append((p, size_of(p, 60)))  # None: too much to count in time, so surely large
    dev = [(p, s) for p, s in dev if s is None or s > 1e6]
    if dev:
        add("dev-caches", "ask", "Package caches of developer tools: " + n_(len(dev), "folder")
            + (" (one or more with too many files to measure, not in the size)" if any(s is None for _, s in dev) else ""), sum(s or 0 for _, s in dev),
            [p for p, _ in dev], {"kind": "paths"}, "safe to delete, but the next build downloads them again",
            ["%s  %s" % (human(s), short(p)) for p, s in sorted(dev, key=lambda x: -(x[1] or 1e15))])


def logs():
    paths = [os.path.join(H("Library/Logs"), n) for n in listdir(H("Library/Logs"))]
    paths = [p for p in paths if not os.path.basename(p).startswith(".") and not stays(p)]
    sized = [(p, size_of(p, 20) or 0) for p in paths]
    if sized:
        add("logs", "auto", "App logs and crash reports: " + n_(len(sized), "item"), sum(s for _, s in sized),
            [p for p, _ in sized], {"kind": "paths"}, "written for debugging; apps start new ones")


def trash():
    if not FDA:
        return
    old, fresh, now = [], [], time.time()
    for n in listdir(H(".Trash")):
        p = os.path.join(H(".Trash"), n)
        if n == ".DS_Store" or stays(p):
            continue
        try:
            moved = os.lstat(p).st_ctime  # moving into the Trash changes ctime: «when it was trashed»
        except OSError:
            continue
        (fresh if now - moved < 86400 else old).append((p, size_of(p, 60) or 0))
    if old:
        add("trash", "auto", "Trash: %s trashed more than a day ago" % n_(len(old), "item"), sum(s for _, s in old),
            [p for p, _ in old], {"kind": "paths"}, "the Trash is where deleted things wait to go")
    if fresh:
        add("trash-new", "ask", "Trash: %s trashed in the last day" % n_(len(fresh), "item"), sum(s for _, s in fresh),
            [p for p, _ in fresh], {"kind": "paths"}, "something trashed minutes ago may still be wanted",
            [os.path.basename(p) for p, _ in fresh])
    uid = str(os.getuid())
    for v in glob.glob("/Volumes/*"):
        t = os.path.join(v, ".Trashes", uid)
        # a disk image can carry a «Trash» that is a link to somewhere else: only a real folder of that disk counts
        if os.path.realpath(v) == "/" or os.path.realpath(t) != os.path.join(os.path.realpath(v), ".Trashes", uid):
            continue
        name, old, fresh = os.path.basename(v), [], []
        kind = re.search(r" on %s \((\w+)" % re.escape(os.path.realpath(v)), run(["mount"], 10)[1])
        dated = bool(kind) and kind.group(1) in ("apfs", "hfs")  # USB sticks' formats do not keep the date of a move
        for n in listdir(t):
            p = os.path.join(t, n)
            if n != ".DS_Store" and not stays(p):
                (fresh if not dated or now - os.lstat(p).st_ctime < 86400 else old).append((p, size_of(p, 60) or 0))
        if old:
            add("xtrash:" + name, "auto", "Trash of the disk «%s»: %s trashed more than a day ago" % (name, n_(len(old), "item")),
                sum(x for _, x in old), [p for p, _ in old], {"kind": "paths", "outside": True})
        if fresh:
            add("xtrash-new:" + name, "ask", "Trash of the disk «%s»: %s trashed %s" % (name, n_(len(fresh), "item"),
                "in the last day" if dated else "(this disk keeps no dates of it)"),
                sum(x for _, x in fresh), [p for p, _ in fresh], {"kind": "paths", "outside": True},
                "something trashed minutes ago may still be wanted", [os.path.basename(p) for p, _ in fresh])


def homebrew():
    if not have("brew"):
        return
    rc, out = run(["brew", "cleanup", "--prune=all", "-n"], 300)
    m = re.search(r"free approximately ([\d.]+)\s*([KMGT]?B)", out)
    size = int(float(m.group(1)) * {"B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12}[m.group(2)]) if m else 0
    rc, out2 = run(["brew", "autoremove", "-n"], 120)
    gone = re.findall(r"^([a-z0-9][\w@+./-]*)$", out2, re.M) if rc == 0 else []
    if size:
        add("brew", "auto", "Homebrew: old versions, downloads", size,
            action={"kind": "brew", "cmds": [["brew", "cleanup", "--prune=all"]]},
            why="installers and old copies of what is installed")
    if gone:
        add("brew-unused", "ask", "Homebrew: %s that no other package needs" % n_(len(gone), "formula" if len(gone) == 1 else "formulae").replace("formulaes", "formulae"),
            action={"kind": "brew", "cmds": [["brew", "autoremove"]]}, detail=gone,
            why="they came with another package, but the person may use one of them directly")


def downloads():
    if not FDA:
        return
    d = H("Downloads")
    partial, installers, old, now = [], [], [], time.time()
    for n in listdir(d):
        p = os.path.join(d, n)
        if stays(p):
            continue
        try:
            last = newest(p)
        except OSError:
            continue
        # a folder only as Safari makes it, with this file in it: any other «X.part» is the person's own
        if re.search(r"\.(download|crdownload|part|partial|opdownload)$", n) and (not os.path.isdir(p) or os.path.isfile(p + "/Info.plist")):
            if now - last > 86400:
                partial.append(p)
        elif re.search(r"\.(dmg|pkg|mpkg|iso|xip)$", n, re.I):
            installers.append(p)
        elif now - last > 90 * 86400:
            old.append(p)
    if partial:
        add("dl-partial", "ask", "Unfinished downloads, no progress for a day: " + n_(len(partial), "file"),
            sum(size_of(p) or 0 for p in partial), partial, {"kind": "paths"}, "a paused download could still go on",
            [os.path.basename(p) for p in partial])
    if installers:
        add("dl-installers", "ask", "Installers in Downloads: " + n_(len(installers), "file"),
            sum(size_of(p) or 0 for p in installers), installers, {"kind": "paths"},
            "the app they installed stays; the installer may be kept on purpose",
            [os.path.basename(p) for p in installers])
    if old:
        add("dl-old", "ask", "Not changed for 90 days in Downloads: " + n_(len(old), "item"),
            sum(size_of(p) or 0 for p in old), old, {"kind": "paths"}, "only the person knows what is still needed",
            [os.path.basename(p) for p in old])


def recent_items():
    t = H("Library/Application Support/com.apple.sharedfilelist")
    files = [p for p in glob.glob(t + "/**/*.sfl*", recursive=True)
             if "ApplicationRecentDocuments" in p or re.search(r"LSSharedFileList\.Recent", p)]
    if files:
        add("recent", "ask", "Recent Items lists (documents, apps and servers in the Apple menu and in apps)",
            sum(size_of(p) or 0 for p in files), files, {"kind": "paths", "then": ["killall", "sharedfilelistd"]},
            "privacy: macOS keeps them with no expiry; the lists start empty again")


def safari():
    if not FDA:
        return
    s, c = H("Library/Safari"), H("Library/Containers/com.apple.Safari/Data/Library")
    paths = (glob.glob(s + "/History.db*") + glob.glob(c + "/Cookies/*")
             + [os.path.join(s, x) for x in ("RecentlyClosedTabs.plist", "Downloads.plist", "LocalStorage", "Databases")]
             + [os.path.join(c, x) for x in ("Caches/com.apple.Safari", "Caches/WebKit", "WebKit/WebsiteData")]
             + [H("Library/Caches/com.apple.Safari")])
    paths = [p for p in paths if os.path.lexists(p)]
    if paths:
        op = is_open("com.apple.safari")
        add("safari", "ask", "Safari: history, cookies and website data (signs out of every site; tabs, bookmarks "
            "and passwords stay)" + ("; Safari is open: quit it first" if op else ""),
            sum(size_of(p, 30) or 0 for p in paths), paths,
            {"kind": "paths", "app": "com.apple.Safari", "before": ["pkill", "-x", "com.apple.Safari.History"]},
            "being signed out of every site is the person's call")


def startup():
    """Launch items whose program is gone are leftovers of removed apps; an unsigned program is flagged."""
    for plist in sorted(glob.glob(H("Library/LaunchAgents/*.plist")) + glob.glob("/Library/LaunchAgents/*.plist")
                        + glob.glob("/Library/LaunchDaemons/*.plist")):
        try:
            with open(plist, "rb") as f:
                d = plistlib.load(f)
        except Exception:
            continue
        label = d.get("Label", os.path.basename(plist))
        prog = d.get("Program") or (d.get("ProgramArguments") or [None])[0]
        if not isinstance(prog, str):
            continue
        mine = plist.startswith(HOME)
        try:
            os.stat(prog)
            gone = False
        except (FileNotFoundError, NotADirectoryError):
            gone = not prog.startswith("/Volumes/")  # its disk may only be unplugged
        except OSError:
            gone = False                             # a folder this user may not look into is no proof
        if prog.startswith("/") and gone:
            add("launch:" + label, "auto", "Starts at login, program gone: %s (%s)" % (label, prog), 0, [plist],
                {"kind": "launch", "outside": not mine}, "a leftover of a removed app")
        elif os.path.isfile(prog) and "Mach-O" in run(["file", "-b", prog], 10)[1] \
                and run(["codesign", "-v", prog], 20)[0] != 0:
            add("launch:" + label, "ask", "Unsigned program starts by itself: %s (%s)" % (label, prog), 0, [plist],
                {"kind": "launch", "outside": not mine}, "unsigned is not proof of harm; the person knows what it is")


def developer():
    ds = H("Library/Developer/Xcode/iOS DeviceSupport")
    models = {}
    for p in glob.glob(ds + "/*"):
        m = re.match(r"(\S+) ([\d.]+)", os.path.basename(p))
        if m:
            models.setdefault(m.group(1), []).append((tuple(int(x) for x in m.group(2).split(".") if x), p))
    old = [p for vs in models.values() for _, p in sorted(vs)[:-1]]
    if old:
        add("xcode-ds", "auto", "Xcode device symbols of older iOS versions: " + n_(len(old), "folder"),
            sum(size_of(p) or 0 for p in old), old, {"kind": "paths", "app": "com.apple.dt.Xcode"}, "Xcode copies them again from a device if needed",
            [os.path.basename(p) for p in old])
    dd = H("Library/Developer/Xcode/DerivedData")
    s = size_of(dd)
    if s and s > 50e6:
        add("xcode-dd", "auto", "Xcode build cache (DerivedData)", s,
            [os.path.join(dd, x) for x in listdir(dd)], {"kind": "paths", "app": "com.apple.dt.Xcode"}, "rebuilt on the next build")
    if os.path.isdir(H("Library/Developer/CoreSimulator")) and have("xcrun"):
        rc, out = run(["xcrun", "simctl", "list", "devices", "unavailable"], 60)
        n = len(re.findall(r"\(([0-9A-F-]{36})\)", out))
        if n:
            add("sim-unavailable", "ask", "Simulators the selected Xcode cannot start: %d" % n,
                action={"kind": "cmd", "cmd": ["xcrun", "simctl", "delete", "unavailable"]},
                why="their iOS runtime is gone, or another Xcode is selected; the apps and data inside go too")


def large_files():
    prune = [H("Library"), H(".Trash")] + [g for g in PROTECTED if g.startswith(HOME + "/")]
    prune += [H(x) for x in PACKAGE_CACHES]  # they have their own line, [dev-caches]
    if not FDA:
        prune += [H("Downloads")]
    expr = []
    for g in prune:
        expr += (["-o"] if expr else []) + ["-path", g]
    rc, out = run(["find", HOME, "(", *expr, ")", "-prune", "-o", "-type", "f", "-size", "+1G", "-print"], 300)
    if rc == 124:
        UNFINISHED.add("large_files")
        NOTES.append("the search for files over 1 GB timed out; the list may be incomplete")
    for p in out.splitlines():
        if p.startswith("/") and not protected(p):
            add("large:" + short(p), "ask", "Large file: " + short(p), size_of(p), [p], {"kind": "paths"},
                "a file this size is usually there on purpose")


# Folders that Finder shows as one document, and the files that make a plain folder one project: a second copy inside
# is a part of the work.
DOCUMENTS = LIBRARIES + tuple("." + x for x in (
    "app bundle framework plugin component vst vst3 kext pkg mpkg logicx band fcpproject lrdata lrlibrary cocatalog "
    "theater dvdmedia pages numbers key rtfd scriv sparsebundle xcodeproj xcworkspace xcassets playground workflow "
    "graffle oo3 pvm utm vmwarevm ptx rpp-bak").split())
PROJECTS = (".als", ".flp", ".cpr", ".ptx", ".pts", ".rpp", ".prproj", ".aep", ".drp", ".aup", ".aup3", ".veg", ".blend",
            ".lrcat")


def duplicates():
    """Same content, same size, 1 MB and up, in Downloads, Pictures, Movies, Music (never in libraries)."""
    dirs = [H(x) for x in (("Downloads",) if FDA else ()) + ("Pictures", "Movies", "Music") if os.path.isdir(H(x))]
    by_size, seen, end = {}, set(), time.time() + 240
    for d in dirs:
        for root, subdirs, files in os.walk(d):
            subdirs[:] = [s for s in subdirs if not protected(os.path.join(root, s)) and not s.startswith(".")
                          and not s.lower().endswith(DOCUMENTS)]
            if any(n.lower().endswith(PROJECTS) for n in files):  # its folder is one work: nothing in it is «extra»
                subdirs[:] = []
                continue
            for n in files:
                p = os.path.join(root, n)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if st.st_size >= 1e6 and not os.path.islink(p) and (st.st_dev, st.st_ino) not in seen \
                        and not st.st_flags & 0x40000000 and not protected(p):  # SF_DATALESS: reading it would download it
                    seen.add((st.st_dev, st.st_ino))  # a hard link is the same file, not a copy
                    by_size.setdefault(st.st_size, []).append(p)
            if time.time() > end:
                UNFINISHED.add("duplicates")
                NOTES.append("the duplicate search stopped after 4 minutes; the list may be incomplete")
                break

    groups = []
    for size, ps in sorted(by_size.items(), key=lambda x: -x[0] * (len(x[1]) - 1)):
        if len(ps) < 2:
            continue
        if time.time() > end + 120:
            UNFINISHED.add("duplicates")
            NOTES.append("comparing the duplicates stopped after its time; the largest were compared first")
            break
        for stage in (65536, None):
            buckets = {}
            for p in ps:
                try:
                    buckets.setdefault(digest(p, stage), []).append(p)
                except OSError:
                    pass
            ps = [p for b in buckets.values() if len(b) > 1 for p in b]
            if stage is None:
                groups += [(k, size, b) for k, b in buckets.items() if len(b) > 1]
            if not ps:
                break
    for key, size, ps in sorted(groups, key=lambda g: -g[1] * (len(g[2]) - 1)):
        ps.sort(key=lambda p: (os.lstat(p).st_mtime, len(p)))  # the oldest copy stays: the original
        add("dup:" + key[:10], "ask", "Duplicate: %d copies of %s" % (len(ps), os.path.basename(ps[0])),
            size * (len(ps) - 1), ps[1:], {"kind": "paths", "stays": ps[0], "sha256": key}, "which copy stays is the person's choice",
            ["stays: " + short(ps[0])] + ["goes:  " + short(p) for p in ps[1:]])


def installed():
    """Bundle id -> app path, for every app Spotlight and the Applications folders know."""
    rc, out = run(["mdfind", "kMDItemContentType == 'com.apple.application-bundle'"], 60)
    apps = set(out.splitlines()) | set(glob.glob("/Applications/*.app")) | set(glob.glob("/Applications/*/*.app")) \
        | set(glob.glob(H("Applications/*.app")))
    ids, twice = {}, set()
    for a in sorted(apps):
        try:
            with open(os.path.join(a, "Contents/Info.plist"), "rb") as f:
                i = plistlib.load(f).get("CFBundleIdentifier")
            if i:
                if i.lower() in ids and os.path.realpath(ids[i.lower()]) != os.path.realpath(a):
                    twice.add(i.lower())
                ids[i.lower()] = a
        except Exception:
            pass
    return ids, twice


APPS, TWICE = installed()


def indexed():
    """False when Spotlight does not know even Safari (a new index, switched off, no answer): every app would seem
    removed or never opened."""
    rc, out = run(["mdfind", "kMDItemCFBundleIdentifier == 'com.apple.Safari'"], 30)
    return rc == 0 and any(x.startswith("/") and x.endswith(".app") for x in out.splitlines())  # not an error text


def app_data(bid, name):
    """Where an app keeps its data in the home folder, by bundle id (and by name in Application Support)."""
    L = H("Library")
    if bid.lower() in TWICE:  # another copy of the app uses the same data
        return []
    maker = ".".join(bid.lower().split(".")[:2]) + "."
    shared = maker not in ("com.github.", "io.github.", "com.electron.") and any(
        i.startswith(maker) and i != bid.lower() for i in APPS)  # a folder named «Firefox» serves both editions
    cands = [L + "/Containers/" + bid, L + "/Application Support/" + bid] + ([] if shared else [
             L + "/Application Support/" + name, L + "/Logs/" + name]) + [
             L + "/Caches/" + bid, L + "/HTTPStorages/" + bid, L + "/WebKit/" + bid,
             L + "/Preferences/" + bid + ".plist", L + "/Saved Application State/" + bid + ".savedState"]
    cands += glob.glob(L + "/Group Containers/*." + bid)
    if not FDA:
        cands = [c for c in cands if "/Containers/" not in c]
    return [c for c in cands if os.path.lexists(c) and not protected(c) and not holds(c)]


def orphans():
    """Data in ~/Library named after an app id whose vendor has no app installed any more."""
    if not indexed():
        UNFINISHED.update(("orphans", "unused_apps"))
        NOTES.append("Spotlight does not know the apps (still indexing, switched off or no answer): data of removed apps and "
                     "unused apps were not looked for")
        return
    vendors = {".".join(i.split(".")[:2]) for i in APPS}
    roots = ["Application Support", "HTTPStorages", "WebKit", "Saved Application State", "Preferences"]  # Caches: swept
    if FDA:
        roots += ["Containers", "Group Containers"]
    found = {}
    for r in roots:
        base = H("Library/" + r)
        for n in listdir(base):
            key = re.sub(r"\.(plist|savedState|binarycookies)$", "", n)
            key = re.sub(r"^[A-Z0-9]{10}\.", "", key)  # team id in front of group containers
            key = re.sub(r"^group\.", "", key).lower()
            parts = key.split(".")
            if len(parts) < 3 or parts[0] not in ("com", "org", "net", "io", "app", "dev", "co", "me", "tv", "de", "uk"):
                continue
            if key.startswith("com.apple.") or ".".join(parts[:2]) in vendors:
                continue
            p = os.path.join(base, n)
            if not protected(p) and not holds(p):
                found.setdefault(".".join(parts[:3]), []).append(p)
    for key, paths in sorted(found.items()):
        s = sum(size_of(p, 30) or 0 for p in paths)
        if s >= 1e6:
            add("orphan:" + key, "ask", "Data of an app that is not installed: %s (%s)" % (key, n_(len(paths), "place")), s,
                paths, {"kind": "paths"}, "a command-line tool or a helper can use an app-like name; check before",
                [short(p) for p in paths])


def unused_apps():
    if "unused_apps" in UNFINISHED:
        return
    casks = {}
    if have("brew"):
        rc, out = run(["brew", "info", "--cask", "--installed", "--json=v2"], 120)
        try:
            for c in json.loads(out[out.index("{"):])["casks"]:
                for art in c.get("artifacts", []):
                    for a in (art.get("app", []) if isinstance(art, dict) else []):
                        casks[a["target"] if isinstance(a, dict) else a] = c["token"]
        except (ValueError, KeyError, TypeError):
            pass
    cutoff, unknown = time.time() - 180 * 86400, []
    for a in sorted(glob.glob("/Applications/*.app")):
        name = os.path.basename(a)
        try:
            with open(os.path.join(a, "Contents/Info.plist"), "rb") as f:
                bid = plistlib.load(f).get("CFBundleIdentifier", "")
        except Exception:
            continue
        if not bid or bid.startswith("com.apple.") or name.startswith("Xcode") or protected(a):
            continue
        rc, out = run(["mdls", "-name", "kMDItemLastUsedDate", "-name", "kMDItemDateAdded", a], 10)
        day = {}  # «2026-11-17 6:14:00 PM +0000», a narrow space before PM: only the date is read
        for k, d in re.findall(r"^(\w+)\s*=\s*(\d{4}-\d\d-\d\d)", out, re.M):
            day[k] = time.mktime(time.strptime(d, "%Y-%m-%d"))
        used, added = day.get("kMDItemLastUsedDate"), day.get("kMDItemDateAdded")
        if used is None and added is None:  # Spotlight does not know the app: nothing can be said of its use
            unknown.append(name)
            continue
        if (used or 0) >= cutoff or (used is None and added > time.time() - 30 * 86400):
            continue
        data = app_data(bid, name[:-4])
        store = os.path.isdir(os.path.join(a, "Contents/_MASReceipt"))
        how = ("brew uninstall --cask " + casks[name]) if name in casks else ("App Store app" if store else "deleted")
        when = "never opened" if used is None else "last opened " + time.strftime("%Y-%m-%d", time.localtime(used))
        add("app:" + name, "ask", "App %s: %s" % (when, name), (size_of(a, 60) or 0) + sum(size_of(p, 30) or 0 for p in data),
            [a] + data, {"kind": "app", "app": bid, "cask": casks.get(name), "outside": not os.access(a, os.W_OK)},
            "removing an app and its data is the person's choice",
            ["removed by: " + how] + ["with its data: " + short(p) for p in data]
            + (["stays, another app may use it: " + short(p) for p in (H("Library/Application Support/" + name[:-4]),)
                if os.path.isdir(p) and p not in data]))
    if unknown:
        UNFINISHED.add("unused_apps")
        NOTES.append("Spotlight has no dates for %s, so when they were last opened is not known: %s"
                     % (n_(len(unknown), "app"), ", ".join(clean(x) for x in unknown[:10])))


# ----------------------------------------------------------------------------------- updates and security

def updates():
    if have("brew"):
        rc, out = run(["brew", "outdated", "--json=v2"], 120)
        try:
            j = json.loads(out[out.index("{"):])
            iv = lambda x: x["installed_versions"][-1] if isinstance(x["installed_versions"], list) else x["installed_versions"]
            lines = ["%s %s -> %s" % (x["name"], iv(x), x["current_version"]) for x in j["formulae"] + j["casks"]]
            lists = [os.path.getmtime(p) for p in glob.glob(H("Library/Caches/Homebrew/api/*.jws.json"))]
            if not lines and lists and time.time() - max(lists) > 86400:
                add("upd-brew", "update", "Homebrew: no updates in its list, but the list is of "
                    + time.strftime("%Y-%m-%d", time.localtime(max(lists))), action={"kind": "brew-upgrade"},
                    why="this line refreshes the list and installs what is new")
            if lines:
                add("upd-brew", "update", "Homebrew updates: %d" % len(lines), detail=lines, action={"kind": "brew-upgrade"},
                    why="as of the last «brew update»; apply runs it first, so the list can grow")
        except (ValueError, KeyError):
            add("upd-brew", "warn", "Homebrew: the list of updates could not be read", detail=[out[-300:]])
    if have("mas"):
        rc, out = run(["mas", "outdated"], 120)
        if rc == 0 and out.strip():
            add("upd-mas", "update", "App Store updates", detail=out.strip().splitlines(),
                action={"kind": "cmd", "cmd": ["sudo", "mas", "upgrade"]})
        elif rc == 0:
            add("upd-mas-ok", "ok", "App Store apps are up to date (checked with mas)")
        else:
            add("upd-mas-err", "warn", "App Store: mas could not list updates", detail=[out.strip()[-300:]])
    else:
        add("upd-mas-none", "report", "App Store updates were not checked: the mas tool is not installed" +
            (" (optional: brew install mas)" if have("brew") else " (it is installed with Homebrew, which is not installed either)"))
    rc, out = run(["softwareupdate", "--list"], 180)
    labels = re.findall(r"\* Label: (.*)", out)
    if labels:
        add("upd-macos", "report", "macOS updates waiting: install them in System Settings > General > Software Update "
            "(the Mac restarts)", detail=labels)
    elif rc == 124:
        add("upd-macos", "warn", "The macOS update check timed out (network?)")
    elif rc == 0 and "No new software available" in out:
        add("upd-macos", "ok", "macOS is up to date")
    else:
        add("upd-macos", "warn", "The macOS update check gave no answer (no network?)", detail=[out.strip()[-200:]])


def rd(dom, key, host=False):
    rc, out = run(["defaults"] + (["-currentHost"] if host else []) + ["read", dom, key], 10)
    return out.strip() if rc == 0 else None


def security():
    fw = "/usr/libexec/ApplicationFirewall/socketfilterfw"
    su = "/Library/Preferences/com.apple.SoftwareUpdate"
    def chk(id, good, right, wrong):
        add(id, "ok" if good else "warn", right if good else wrong)

    def tool(id, cmd, yes, no, name):
        """A tool that did not answer is «not known», neither right nor a problem."""
        out = run(cmd, 10)[1]
        if yes in out:
            add(id, "ok", name + ": on")
        elif no in out:
            add(id, "warn", name + ": OFF")
        else:
            add(id, "report", name + ": not known, the check gave no answer")
    tool("sec-sip", ["csrutil", "status"], "enabled.", "disabled", "System Integrity Protection")
    tool("sec-gk", ["spctl", "--status"], "assessments enabled", "assessments disabled", "Gatekeeper")
    tool("sec-fv", ["fdesetup", "status"], "FileVault is On", "FileVault is Off", "FileVault disk encryption")
    m = re.search(r"Version: (\d+) Installed: (\d{4}-\d\d-\d\d)", run(["xprotect", "version"], 20)[1])
    if m:
        age = (dt.date.today() - dt.date(*map(int, m.group(2).split("-")))).days
        t = "XProtect malware definitions %s, %d days old" % (m.group(1), age)
        chk("sec-xprotect", age <= 30, t, t)
    chk("sec-rsr", rd(su, "CriticalUpdateInstall") != "0" and rd(su, "ConfigDataInstall") != "0",
        "Security responses and system data files install automatically",
        "Security responses and system data files do NOT install automatically")
    lw = "/Library/Preferences/com.apple.loginwindow"
    chk("sec-autologin", rd(lw, "autoLoginUser") is None, "No automatic login",
        "Automatic login is ON: the Mac opens without a password")
    chk("sec-guest", rd(lw, "GuestEnabled") != "1", "Guest user off", "Guest user is ON")
    out = run(["sysadminctl", "-screenLock", "status"], 10)[1]
    m = re.search(r"screenLock delay is (.*)", out)
    if m:
        d = m.group(1).strip()
        n = re.match(r"(\d+) seconds", d)
        t = "Password after sleep or screen saver: " + d
        chk("sec-lock", d == "immediate" or bool(n and int(n.group(1)) <= 300), t, t)
    else:
        off = "is off" in out
        add("sec-lock", "warn" if off else "report", "Password after sleep or screen saver: " + ("OFF" if off else "not known, macOS gave no answer"))
    out = run(["profiles", "status", "-type", "enrollment"], 15)[1]
    if "MDM enrollment: Yes" in out:
        add("sec-mdm", "report", "The Mac is managed by an organisation (MDM): its settings may be set by them")

    rc, out = run(["netstat", "-anv", "-p", "tcp"], 15)
    listen = sorted({(m.group(1), m.group(2)) for m in
                     re.finditer(r"^tcp\S*\s+\d+\s+\d+\s+\S*?[.:](\d+)\s+\S+\s+LISTEN\s.*?\s(\S+?):\d+\s", out, re.M)
                     if not re.match(r"(127\.|::1|localhost)", m.group(0).split()[3])})
    known = bool(re.search(r"^tcp\S*\s+\d+\s+\d+\s+\S*?[.:]\d+\s+\S+\s+LISTEN\s.*?\s\S+?:\d+\s", out, re.M))
    if listen:
        add("net-listen", "report", "Programs that accept connections from the network",
            detail=["%s on port %s" % (p, port) for port, p in listen], why="the firewall decides who reaches them")

    # Settings that trade comfort for safety or privacy. The baseline is how macOS ships: the plan names each
    # one as a fact with its trade-off and changes it only when the person asks («apply --only ID»).
    # no line in the known form: netstat failed or prints other columns, so nothing can be said (KNOWN above)

    def state_of(flag, on, off):
        out = run([fw, flag], 10)[1].lower()
        return True if re.search(on, out) else False if re.search(off, out) else None
    fw_on = state_of("--getglobalstate", r"enabled|blocking all", r"disabled")
    stealth = state_of("--getstealthmode", r"stealth mode (is on|enabled)", r"stealth mode (is off|disabled)")
    airplay = any(p.startswith("ControlCe") or p.endswith("Receiver") for port, p in listen if port in ("5000", "7000"))
    analytics = rd("/Library/Application Support/CrashReporter/DiagnosticMessagesHistory.plist", "AutoSubmit") == "1"
    auto_macos = rd(su, "AutomaticallyInstallMacOSUpdates") == "1"
    smb = any(p == "smbd" for _, p in listen)
    ssh = any(port == "22" for port, _ in listen)
    s = "System Settings > "
    for id, state, title, trade, cmd in [
        ("firewall", fw_on, "Firewall", "on: blocks unknown incoming connections, may ask about an app; macOS ships it off",
         ["sudo", fw, "--setglobalstate", "off" if fw_on else "on"]),
        ("stealth", stealth, "Firewall stealth mode", "on: the Mac does not answer pings, harder to find on public Wi-Fi; "
         "off by default", ["sudo", fw, "--setstealthmode", "off" if stealth else "on"]),
        ("airplay", airplay if known else None, "AirPlay Receiver", "on (as shipped): phones on the same network can play to this Mac; off "
         "closes ports 5000 and 7000. " + s + "General > AirDrop & Handoff", None),
        ("analytics", analytics, "Share Mac Analytics with Apple", "a choice made at setup. " + s +
         "Privacy & Security > Analytics & Improvements", None),
        ("macos-auto", auto_macos, "Install macOS updates automatically", "on: macOS may install and restart overnight; "
         "off: the person installs them. " + s + "General > Software Update > Automatic Updates", None),
        ("file-sharing", smb if known else None, "File Sharing", "on: others on the network can open shared folders. " + s +
         "General > Sharing", None),
        ("remote-login", ssh if known else None, "Remote Login (SSH)", "on: others can sign in to this Mac over the network. " + s +
         "General > Sharing", None),
    ]:
        # the id names what the line does, so «turn it on» can never turn it off
        cmd = cmd if state is not None else None
        add("set:" + id + ("=off" if state else "=on") * bool(cmd), "setting",
            "%s: %s" % (title, "not known" if state is None else "on" if state else "off"), why=trade,
            action={"kind": "cmd", "cmd": cmd} if cmd else None)
    rc, out = run(["sharing", "-l"], 10)
    names = re.findall(r"^name:\s+(.*)$", out, re.M)
    if names:
        add("net-shares", "report", "Shared folders: %s (File Sharing %s)" % (", ".join(names), "on" if smb else "off"))


def hardware():
    out = run(["system_profiler", "SPPowerDataType"], 30)[1]
    cyc = re.search(r"Cycle Count: (\d+)", out)
    cond = re.search(r"Condition: (.+)", out)
    cap = re.search(r"Maximum Capacity: (\d+)%", out)
    if cyc or cap:
        c = int(cap.group(1)) if cap else None
        good = (c is None or c >= 80) and (not cond or cond.group(1).strip() == "Normal")
        add("hw-battery", "ok" if good else "warn", "Battery: %s cycles, %s capacity%s" % (
            cyc.group(1) if cyc else "?", "%d %%" % c if c is not None else "?",
            ", " + cond.group(1).strip() if cond else ""))
    out = run(["diskutil", "info", "disk0"], 20)[1]
    m = re.search(r"SMART Status:\s+(.+)", out)
    if m:
        add("hw-ssd", "ok" if m.group(1).strip() == "Verified" else "warn", "Internal disk SMART status: " + m.group(1).strip())
    out = run(["pmset", "-g", "therm"], 10)[1]
    m = re.search(r"CPU_Speed_Limit\s*=\s*(\d+)", out)
    if m and int(m.group(1)) < 100:  # Apple silicon gives no figure: then nothing is said
        add("hw-thermal", "warn", "CPU slowed by heat to %s %%" % m.group(1))
    n = 0
    for d in ("/Library/Logs/DiagnosticReports", H("Library/Logs/DiagnosticReports")):
        for p in listdir(d):
            if p.endswith(".panic") or (p.startswith("Kernel") and p.endswith(".ips")):
                try:
                    n += time.time() - os.lstat(os.path.join(d, p)).st_mtime < 30 * 86400
                except OSError:
                    pass
    add("hw-panics", "warn" if n else "ok", "Kernel panics (sudden restarts) in 30 days: %d" % n)


def kept_back():
    """What the Trash, Downloads, caches and logs hold but may not lose: said, since it can be the largest thing there."""
    seen = set()
    for p, why in KEPT:
        s = size_of(p, 20)
        if p not in seen and (s is None or s >= 50e6):
            add("kept:" + short(p), "keep", "%s (%s)" % (short(p), why), s)
        seen.add(p)


def keep_list():
    for p, title in [("Pictures/Photos Library.photoslibrary", "Photos library"), ("Library/Mail", "Mail"),
                     ("Library/Messages", "Messages"), ("Library/Mobile Documents", "iCloud Drive (local copies)"),
                     ("Library/Application Support/MobileSync/Backup", "iPhone and iPad backups"),
                     ("Library/Developer/CoreSimulator", "Xcode simulators"),
                     ("Library/Developer/Xcode/Archives", "Xcode archives"), (".ollama", "Ollama models"),
                     (".cache/huggingface", "Hugging Face models"), (".lmstudio", "LM Studio models"),
                     (".tart", "Tart virtual machines"), ("Parallels", "Parallels virtual machines"),
                     ("Library/Containers/com.docker.docker", "Docker Desktop disk")]:
        q = H(p)
        if os.path.exists(q) and (FDA or "/Containers/" not in q and "Library/M" not in q):
            rc, out = run(["du", "-sk", q], 120)
            m = re.match(r"(\d+)", out)
            if m and int(m.group(1)) > 0:
                add("keep:" + p, "keep", title + " (" + short(q) + ")", int(m.group(1)) * 1024)
    rc, out = run(["tmutil", "listlocalsnapshots", "/"], 20)
    n = len([l for l in out.splitlines() if "com.apple.TimeMachine" in l])
    if n:
        add("tm-snapshots", "report", "Time Machine local snapshots: %d (macOS frees their space by itself when the disk "
            "fills; Finder counts it as «purgeable»)" % n)


INSIDE = "  (inside a folder of this line)"


def fold_large():
    """A big file in Downloads is asked about in the line that would take it: with a second question of its own a yes to
    one was undone by the other. One with a standing answer keeps its line."""
    lines = [(i, p) for i in ITEMS if i["id"].startswith("dl-") and i["cls"] == "ask" for p in i["paths"]]
    for b in [i for i in ITEMS if i["id"].startswith("large:") and i["cls"] == "ask"]:
        for i, p in lines:
            if (b["paths"][0] + "/").startswith(p + "/"):
                ITEMS.remove(b)
                i["detail"].insert(0, "%s  %s%s" % (human(b["size"]), clean(short(b["paths"][0])), "" if b["paths"][0] == p else INSIDE))
                break


# --------------------------------------------------------------------------------------------------- plan

def free_bytes():
    for v in ("/System/Volumes/Data", "/"):
        try:
            st = os.statvfs(v)
            return st.f_bavail * st.f_frsize
        except OSError:
            pass
    return 0


ORDER = [("auto", "Done without asking"), ("ask", "Needs the person's choice"), ("update", "Updates"),
         ("warn", "Problems found"), ("setting", "Settings, left as they are unless the person asks"),
         ("report", "Facts"), ("keep", "Never touched"), ("ok", "Already right")]


def print_plan(plan):
    out = ["macliner plan  %s  %s  macOS %s  free %s  (%d s, nothing changed)" % (
        plan["date"], plan["host"], plan["macos"], human(plan["free"]), plan["seconds"])]
    for cls, title in ORDER:
        items = [i for i in plan["items"] if i["cls"] == cls]
        if not items:
            continue
        total = sum(i["size"] or 0 for i in items)
        # Thousands of duplicates would push the rest out of what an assistant can read: the largest are printed.
        dups = [i for i in items if i["id"].startswith("dup:")]
        more = dups[20:] if len(dups) > 25 else []
        items = [i for i in items if i not in more] if more else items
        out.append("\n== %s%s" % (title, "  (%s)" % human(total) if cls in ("auto", "ask") and total else ""))
        for i in items:
            sz = "%9s  " % human(i["size"]) if i["size"] else " " * 11
            out.append("  %s%s   [%s]" % (sz, i["title"], i["id"]))
            for d in i["detail"][:12]:
                out.append(" " * 13 + "- " + d)
            if len(i["detail"]) > 12:
                out.append(" " * 13 + "- ... %d more (all: macliner.py list '%s')" % (len(i["detail"]) - 12, i["id"]))
            if i["why"] and cls in ("ask", "setting"):
                out.append(" " * 13 + "(" + i["why"] + ")")
        if more:
            out.append("  %9s  and %d more duplicates, not shown here: macliner.py list 'dup:*' names every file%s"
                       % (human(sum(i["size"] or 0 for i in more)), len(more),
                          "   [dup:*] is all of them and those above" if cls == "ask" else ""))
    for n in plan["notes"]:
        out.append("\nNote: " + n)
    out.append("\nPlan saved: " + plan["file"])
    return "\n".join(out)


def this_mac():
    """The hardware's own id: the network name changes with the network."""
    m = re.search(r'"IOPlatformUUID" = "([^"]+)"', run(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"], 10)[1])
    return m.group(1) if m else socket.gethostname()


def save(path, data):
    """Written whole or not at all, readable by this user only."""
    path = os.path.realpath(path)  # a link kept by a dotfile manager stays a link
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".macliner-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def read_plan(path):
    """The saved plan, or None after saying why not. «apply» does what the file says, so it must be this user's own."""
    try:
        with open(path, encoding="utf-8") as f:
            st = os.fstat(f.fileno())
            if st.st_uid != os.getuid() or st.st_mode & 0o022:
                print("the plan at %s could have been written by someone else: run «macliner.py plan» again" % path)
                return None
            plan = json.load(f)
        age = time.time() - time.mktime(time.strptime(plan["date"], "%Y-%m-%d %H:%M"))
        if age > 3 * 3600 or plan["mac"] != this_mac():
            print("the plan is older than 3 hours or from another Mac: run «macliner.py plan» again")
            return None
        return plan
    except (OSError, ValueError, KeyError, TypeError):
        print("no plan at %s: run «macliner.py plan» first" % path)
        return None


def make_plan(path):
    if not FDA:
        NOTES.append("Full Disk Access is off for the app running this, so Downloads, the Trash, Safari and the apps' "
                     "own containers were not read. To include them: System Settings > Privacy & Security > Full Disk "
                     "Access, turn it on for that app (the terminal or the assistant's app), reopen it, plan again.")
    else:
        NOTES.append("Full Disk Access is on: Downloads, the Trash, Safari and the apps' own containers were read.")
    empty = []
    for fn in (caches, logs, trash, homebrew, downloads, recent_items, safari, startup, developer, large_files,
               duplicates, orphans, unused_apps, updates, security, hardware, kept_back, keep_list):
        t = time.time()
        n = len(ITEMS)
        if fn in (homebrew, large_files, duplicates, updates):  # the steps that can take minutes: silence looks like a hang
            print("reading: " + fn.__name__.replace("_", " ") + " ...", file=sys.stderr, flush=True)
        try:
            fn()
        except Exception as e:  # one broken step must not hide the rest of the plan
            add("error:" + fn.__name__, "warn", "This check failed: %s: %r" % (fn.__name__, e))
        if time.time() - t > 120:
            NOTES.append("slow step: %s took %d s" % (fn.__name__, time.time() - t))
        # Without Full Disk Access these three return unread: the note above says so, «nothing found» would be false.
        unread = not FDA and fn in (trash, downloads, safari)
        if len(ITEMS) == n and fn.__name__ not in ("keep_list", "kept_back") and not unread and fn.__name__ not in UNFINISHED:
            empty.append(fn.__name__.replace("_", " "))
    fold_large()
    lost = [p for p in ANS.get("protect", []) if not re.search(r"[*?]", p) and not os.path.lexists(os.path.expanduser(p))]
    if lost:
        NOTES.append("Protected in answers.json but not on the disk (gone, unplugged or misspelt): " + ", ".join(map(clean, lost)))
    if empty:  # so a group missing from the plan reads as checked and empty, not as skipped
        NOTES.append("Checked, nothing found: " + ", ".join(empty) + ".")
    seen = {}
    for i in ITEMS:  # ids must be unique for --only
        if i["id"] in seen:
            seen[i["id"]] += 1
            i["id"] += "#%d" % seen[i["id"]]
        else:
            seen[i["id"]] = 1
    for i in ITEMS:  # a file put in the place of a listed one, with an old date, is another file: «apply» compares
        if i["id"].startswith(STILL):
            i["inodes"] = {p: os.lstat(p).st_ino for p in i["paths"] if os.path.lexists(p)}
    plan = dict(mac=this_mac(), date=time.strftime("%Y-%m-%d %H:%M"), host=socket.gethostname(),
                macos=run(["sw_vers", "-productVersion"], 5)[1].strip(), free=free_bytes(),
                begun=T0, seconds=int(time.time() - T0), notes=NOTES, items=ITEMS, file=path, fda=FDA)
    save(path, plan)
    print(print_plan(plan))
    return 0


# -------------------------------------------------------------------------------------------------- apply

def delete(path):
    """Delete one path for real after the never-touch check; raises when something could not go."""
    if protected(path):
        raise PermissionError("never-touch list, not deleted: " + short(path))
    if not os.path.lexists(path):
        return
    x = holds(path)
    if x:
        raise PermissionError("not deleted: %s holds %s, which is never touched" % (short(path), clean(x)))
    if os.path.isdir(path) and not os.path.islink(path):
        errs = []
        shutil.rmtree(path, onerror=lambda f, p, e: errs.append(p))
        if errs:
            raise PermissionError("%d files could not be deleted in %s" % (len(errs), short(path)))
    else:
        os.remove(path)


def sudo_ok():
    return run(["sudo", "-n", "true"], 10)[0] == 0


def every_dup(ids, plan, classes=("ask",)):
    """«dup:*» is every duplicate of the plan; no other line can be named by a pattern."""
    dups = [i["id"] for i in plan["items"] if i["id"].startswith("dup:") and i["cls"] in classes]
    return [y for x in ids for y in (dups if x == "dup:*" and dups else [x])]


# Lines about files nobody has touched for long: one that has grown or was edited since is no longer what the yes was to.
STILL = ("dl-partial", "dl-old", "dl-installers", "large:")


def apply(path, only, keep=()):
    plan = read_plan(path)
    if plan is None:
        return 2
    # As good as protected while this plan is worked off (a line run again must not take them), and no longer: a «no» of today
    # is not one for ever.
    held = [norm(f(p)) + "/" for i in plan["items"] for p in i["paths"] + [(i.get("action") or {}).get("stays") or "/nowhere"]
            for f in (os.path.abspath, os.path.realpath)]
    held += [norm(q) + "/" for qs in PLACES.values() for q in qs]
    stray = [k for k in keep if not any(x.startswith(q) or q.startswith(x) for f in (os.path.abspath, os.path.realpath) for x in [norm(f(k)) + "/"] for q in held)]
    if stray:  # a slip in the path would keep nothing, unsaid
        print("--keep: no line of the plan holds this, nothing done: " + clean(", ".join(stray)))
        return 2
    kept = list(dict.fromkeys(plan.get("kept", []) + list(keep)))
    if keep:
        save(path, dict(plan, kept=kept))
    kept = {norm(f(k)) for k in kept for f in (os.path.abspath, os.path.realpath)}
    OWN.update(kept)
    ids = {i["id"] for i in plan["items"]}
    only = every_dup(only, plan)
    unknown = [x for x in only if x not in ids]
    if unknown:
        print("not in the plan: " + ", ".join(unknown) + "  (ids are the words in [brackets] of the plan)")
        return 2
    if only:
        chosen = [i for i in plan["items"] if i["id"] in only]
    else:
        chosen = [i for i in plan["items"] if i["cls"] == "auto"]
    admin, done, failed, skipped = sudo_ok(), [], [], []
    need_admin = []
    open_ids, open_names = running_apps()
    free0 = free_bytes()

    def asked(p):
        """What to say of P when --keep covers it, or something in it; else None."""
        q = norm(p) + "/"
        x = next((x for x in kept if q.startswith(x + "/") or (x + "/").startswith(q)), None)
        return x and "%s: left%s, as asked with --keep" % (short(p), "" if q.startswith(x + "/") else " with all that is in it")
    dups = [(i["id"], [i["action"]["stays"]] + i["paths"]) for i in plan["items"] if (i.get("action") or {}).get("stays")]
    told = 0

    begun = plan.get("begun") or time.mktime(time.strptime(plan["date"], "%Y-%m-%d %H:%M")) - plan["seconds"]

    def last_copy(p):
        """True when P is, or holds, the only copy left of what the plan lists as a duplicate, or the one it said would stay while the rest go."""
        for id, copies in dups:
            mine = [c for c in copies if c == p or c.startswith(p.rstrip("/") + "/")]
            # A folder that holds every copy goes on its own yes, or it could never go; with a yes to the duplicate too, or a
            # copy gone since the plan, one was to stay.
            if len(mine) == len(copies) and id not in only and all(os.path.lexists(c) for c in mine):
                continue
            rest = [c for c in copies if c not in mine and os.path.lexists(c)]
            if any(os.path.lexists(c) for c in mine) and (not rest or copies[0] in mine and all((c + "/").startswith(tuple(going)) for c in rest)):
                return True
        return False

    # A file or an app's data with a line of its own and no yes to it (or a standing no) is not taken by a group's line:
    # a film may stand among the old downloads too.
    single = ("large:", "orphan:")
    # A standing «no» holds for whatever line would take the same path.
    own = [(i, p.rstrip("/") + "/") for i in plan["items"] if (i["cls"] == "keep" or i["cls"] == "ask" and i["id"].startswith(single))
           and i["id"] not in only for p in i["paths"] if os.path.lexists(p)]  # gone: answered in an earlier «apply»
    for i in chosen:
        a = i.get("action") or {}
        if a.get("kind") != "paths" or i["id"].startswith(single):
            continue
        # A yes to a duplicate names the very file, and a cache comes back: there only a standing «no» counts.
        named = a.get("caches") or a.get("stays")
        for p in list(i["paths"]):
            q = p.rstrip("/") + "/"
            by = next((x["id"] for x, o in own if (x["cls"] == "keep" and (x["id"].startswith(single) or not a.get("stays")) or not named) and (q.startswith(o) or o.startswith(q))), None)
            if by:
                i["paths"].remove(p)
                skipped.append("%s: left, %s has a line of its own without a yes" % (short(p), by))

    going = [p.rstrip("/") + "/" for i in chosen if (i.get("action") or {}).get("kind") == "paths" for p in i["paths"] if not protected(p) and not holds(p)]
    for i in chosen:
        for f in failed[told:]:  # said as it happens: a run cut off in the middle must leave a trace
            print("  failed: " + clean(f), flush=True)
        told = len(failed)
        a = i.get("action")
        if not a:
            skipped.append("%s: nothing to run here (%s)" % (i["id"], i["why"] or "a fact"))
            continue
        k = a["kind"]
        try:
            if a.get("app") and a["app"].lower() in open_ids:
                skipped.append("%s: the app is open; quit it and run this line again" % i["id"])
                continue
            if a.get("app") == "com.apple.dt.Xcode" and run(["pgrep", "-qx", "xcodebuild"], 5)[0] == 0:
                skipped.append("%s: a build is running (xcodebuild); run this line again after it" % i["id"])
                continue
            if guarded(i["id"]):  # protected since the plan
                skipped.append("%s: left, it holds the protected %s" % (i["id"], clean(guarded(i["id"]))))
                continue
            if k in ("app", "launch") and asked(i["paths"][0]):
                skipped.append(asked(i["paths"][0]))
                continue
            if k == "paths" and not i["paths"]:
                continue
            if k == "paths":
                if a.get("before"):
                    run(a["before"], 10)
                    time.sleep(1)
                errs, left = [], 0
                if a.get("stays") and (not os.path.isfile(a["stays"]) or digest(a["stays"]) != a["sha256"]):
                    raise RuntimeError("the copy that was to stay is gone or changed; nothing deleted")
                for p in i["paths"]:
                    if not os.path.lexists(p):
                        continue
                    if asked(p):  # so no failure
                        skipped.append(asked(p))
                        left += 1
                        continue
                    try:
                        base = p.split("/Containers/")[1].split("/")[0] if "/Containers/" in p else os.path.basename(p)
                        vendor = short(p).split("/")[3] if short(p).startswith("~/Library/Caches/") else base
                        if a.get("caches") and (is_open(base, open_ids, open_names) or is_open(vendor, open_ids, open_names)):
                            skipped.append("%s: opened since the plan, its cache stays" % short(p))
                            left += 1
                            continue
                        if a.get("stays") and digest(p) != a["sha256"]:
                            raise OSError("changed since the plan, not deleted: " + short(p))
                        if (i["id"].startswith(STILL) and changed(p, begun)
                                or i.get("inodes", {}).get(p, os.lstat(p).st_ino) != os.lstat(p).st_ino):
                            skipped.append("%s: left, it has changed since the plan" % short(p))
                            left += 1
                            continue
                        if not a.get("stays") and last_copy(p):
                            skipped.append("%s: left, the last copy of a duplicate; it goes only on a yes of its own, asked after a new plan" % short(p))
                            left += 1
                            continue
                        delete(p)
                    except OSError as e:
                        errs.append(str(e))
                if a.get("then"):
                    run(a["then"], 10)
                if errs:
                    raise RuntimeError("; ".join(errs[:3]) + (" (+%d more)" % (len(errs) - 3) if len(errs) > 3 else ""))
                if left == len(i["paths"]):
                    continue  # nothing went, so it is not «done»
            elif k == "brew":
                for cmd in a["cmds"]:
                    rc, out = run(cmd, 900)
                    if rc:
                        raise RuntimeError("%s: exit %d: %s" % (" ".join(cmd), rc, out[-300:]))
            elif k == "brew-upgrade":
                rc, out = run(["brew", "update"], 600)
                if rc:
                    raise RuntimeError("brew update: exit %d: %s" % (rc, out[-300:]))
                # An open app's cask is held back: upgrading it quits the app (it could be the assistant itself).
                rc, out = run(["brew", "outdated", "--cask", "--quiet"], 120)
                held = []
                for token in out.split():
                    rc2, info = run(["brew", "info", "--cask", "--json=v2", token], 60)
                    # Any app the cask names, wherever: one that comes as an installer package lists it only among
                    # what it quits or deletes (Zoom).
                    apps = re.findall(r'([^/"]+)\.app\b', info)
                    quits = re.findall(r'"([\w-]+(?:\.[\w-]+)+)"', " ".join(re.findall(r'"quit":\s*(\[[^\]]*\]|"[^"]*")', info)))
                    if any(x.lower() in open_names for x in apps) or any(x.lower() in open_ids for x in quits) \
                            or token.replace("-", " ") in open_names:
                        held.append(token)
                if guarded("brew"):  # an upgrade clears old versions by itself, a protected one among them
                    ENV["HOMEBREW_NO_INSTALL_CLEANUP"] = "1"
                rc, out = run(["brew", "upgrade", "--formula"], 4 * 3600)
                if rc:
                    raise RuntimeError("brew upgrade --formula: exit %d: %s" % (rc, out[-300:]))
                rest = [t for t in run(["brew", "outdated", "--cask", "--quiet"], 120)[1].split() if t not in held]
                if rest:
                    rc, out = run(["brew", "upgrade", "--cask"] + rest, 4 * 3600)
                    if rc:
                        raise RuntimeError("brew upgrade --cask: exit %d: %s" % (rc, out[-300:]))
                if held:
                    skipped.append("upd-brew: held because the app is open: " + ", ".join(held))
            elif k == "cmd":
                cmd = a["cmd"]
                if cmd[0] == "sudo":
                    if not admin:
                        need_admin.append(shlex.join(cmd))
                        continue
                    cmd = ["sudo", "-n"] + cmd[1:]
                rc, out = run(cmd, 1800)
                if rc:
                    raise RuntimeError("exit %d: %s" % (rc, out[-300:]))
            elif k == "launch":
                p = i["paths"][0]
                if protected(p):
                    raise PermissionError("never-touch list, not deleted: " + short(p))
                if a.get("outside"):
                    dom = "gui/%d" % os.getuid() if p.startswith("/Library/LaunchAgents") else "system"
                    cmds = [["sudo", "launchctl", "bootout", dom, p], ["sudo", "rm", "-f", p]]
                    if not admin:
                        need_admin.append(" ; ".join(shlex.join(c) for c in cmds))
                        continue
                    run(["sudo", "-n"] + cmds[0][1:], 20)
                    rc, out = run(["sudo", "-n"] + cmds[1][1:], 20)
                    if rc:
                        raise RuntimeError(out[-200:])
                else:
                    run(["launchctl", "bootout", "gui/%d" % os.getuid(), p], 20)
                    delete(p)
            elif k == "app":
                app = i["paths"][0]
                x = protected(app) or holds(app)
                if x:
                    raise PermissionError("never-touch list, not deleted: " + short(app))
                if not os.path.lexists(app):
                    pass  # removed since by the person's own command: its data is what is left to do
                elif a.get("cask"):
                    rc, out = run(["brew", "uninstall", "--cask", a["cask"]], 600)
                    if rc:
                        raise RuntimeError("brew uninstall: " + out[-300:])
                elif a.get("outside"):
                    if not admin:
                        need_admin.append(shlex.join(["sudo", "rm", "-rf", app]))
                        if i["paths"][1:]:
                            skipped.append("%s: its data stays until the app is gone; after the command below run this line again"
                                           % i["id"])
                        continue
                    else:
                        rc, out = run(["sudo", "-n", "rm", "-rf", app], 120)
                        if rc:
                            raise RuntimeError(out[-200:])
                else:
                    delete(app)
                if os.path.lexists(app):
                    raise RuntimeError("the app is still there, so its data was left")
                errs = []
                for p in i["paths"][1:]:  # one that must stay does not keep the rest: the next plan has no line for them
                    if asked(p):
                        skipped.append(asked(p))
                        continue
                    try:
                        delete(p)
                    except OSError as e:
                        errs.append(str(e))
                if errs:
                    raise RuntimeError("the app went; of its data: " + "; ".join(errs))
            else:
                raise RuntimeError("unknown action " + k)
            done.append(i["id"])
            print("  done: " + i["id"], flush=True)
        except Exception as e:
            failed.append("%s: %s" % (i["id"], e))
    freed = free_bytes() - free0
    print("done %d, failed %d, skipped %d; free space now %s (%s%s)" % (
        len(done), len(failed), len(skipped) + len(need_admin), human(free_bytes()), "+" if freed >= 0 else "-",
        human(abs(freed))))
    for f in failed[told:]:
        print("  failed: " + clean(f))
    for s in skipped:
        print("  skipped: " + clean(s))
    if need_admin:
        print("  needs an administrator; the person can paste these into Terminal:")
        for c in need_admin:
            print("    " + c)
    print("verify: run «macliner.py plan» again; every line done must be gone from it")
    return 1 if failed else 0


def list_lines(path, ids):
    plan = read_plan(path)
    if plan is None:
        return 2
    ids = every_dup(ids, plan, ("ask", "auto", "keep"))  # each title says which have a standing answer
    for i in plan["items"]:
        if i["id"] in ids:
            print("[%s] %s" % (i["id"], i["title"]))
            for x in i["detail"] if i["id"].startswith("dup:") else i["paths"] or i["detail"]:  # which copy stays, which go
                print("  " + clean(short(x)))
            for x in i["detail"] if i["id"].startswith("dl-") else ():  # large files deeper down: the paths do not name them
                if x.endswith(INSIDE):
                    print("  " + x[:-len(INSIDE)].split("  ", 1)[-1])
    unknown = set(ids) - {i["id"] for i in plan["items"]}
    if unknown or not ids:
        print("not in the plan: " + ", ".join(sorted(unknown)) if unknown else "usage: macliner.py list ID ...")
        return 2
    return 0


def remember(argv):
    a = load_answers()
    key, new, needless = None, 0, 0
    for x in argv:
        if x in ("--yes", "--no", "--protect"):
            key = x[2:]
        elif key:
            v = os.path.abspath(os.path.expanduser(x)) if key == "protect" else x
            if key == "protect" and not os.path.lexists(v):
                print("no such path, nothing saved: " + v, file=sys.stderr)
                return 2
            if key == "yes" and v.startswith(ASK_EACH_TIME + ("set:",)):
                print("%s is asked each time, nothing saved: what it holds is different every time" % v, file=sys.stderr)
                return 2
            if key != "protect" and "*" in v:
                print("%s: an answer is kept for one line, by its whole id; nothing saved" % v, file=sys.stderr)
                return 2
            if key == "no" and v.startswith("upd-") and v not in a.get("yes", []):  # else it takes the yes back, below
                print("%s: an update is only done when it is asked for, there is no standing yes to take back" % v, file=sys.stderr)
                needless += 1
                continue
            new += 1
            lst = a.setdefault(key, [])
            if v not in lst and not (key == "no" and v.startswith("upd-")):
                lst.append(v)
            other = {"yes": "no", "no": "yes"}.get(key)
            for x in {v, former(v)} if other else ():
                if x in a.get(other, []):
                    a[other].remove(x)
        else:
            print("usage: macliner.py remember --yes ID ... --no ID ... --protect PATH ...", file=sys.stderr)
            return 64
    if needless and not new:
        return 2
    if not new:
        print("usage: macliner.py remember --yes ID ... --no ID ... --protect PATH ...", file=sys.stderr)
        return 64
    os.makedirs(os.path.dirname(ANSWERS), exist_ok=True)
    a["_about"] = ("Standing answers of the macliner skill: «yes» ids are done without asking, «no» ids are left, "
                   "«protect» paths are never deleted. Edit or delete this file at will.")
    save(ANSWERS, a)
    print("saved: " + ANSWERS)
    return 0


def arg(argv, flag):
    if flag in argv:
        i = argv.index(flag)
        if i + 1 < len(argv):
            return argv[i + 1]
    return None


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if sys.platform != "darwin":
        print("this script runs only on macOS", file=sys.stderr)
        return 64
    if argv[0] == "plan":
        return make_plan(os.path.abspath(arg(argv, "--json") or DEFAULT_PLAN))
    if argv[0] == "apply":
        rest = argv[1:]
        file = arg(rest, "--json")
        if "--json" in rest:
            if not file or file.startswith("--"):
                print("--json needs the name of the plan", file=sys.stderr)
                return 64
            at = rest.index("--json")
            rest[at:at + 2] = []
        got, key, plain = {"--only": [], "--keep": []}, None, []
        for x in rest:
            if x in got:
                key = x
            else:
                (got[key] if key else plain).append(x)
        only, keep, rest = got["--only"], [os.path.abspath(os.path.expanduser(x)) for x in got["--keep"]], plain
        lost = [x for x in keep if not os.path.lexists(x)]
        if lost or "--keep" in argv and not keep:
            print("--keep: " + ("no such path, nothing done: " + ", ".join(lost) if lost else "needs the paths to leave"), file=sys.stderr)
            return 64
        if "--only" in argv and not only:
            print("--only needs the ids of the lines to do", file=sys.stderr)
            return 64
        if "--yes" in rest:
            print("use --only ID ... to name the lines to do", file=sys.stderr)
            return 64
        if len(rest) + bool(file) > 1:
            print("one plan at a time: " + " ".join(([file] if file else []) + rest), file=sys.stderr)
            return 64
        return apply(os.path.abspath(file or rest[0]) if file or rest else DEFAULT_PLAN, only, keep)
    if argv[0] == "list":
        f = arg(argv, "--json")
        ids = [x for x in argv[1:] if x not in ("--json", f)]
        return list_lines(os.path.abspath(f or DEFAULT_PLAN), ids)
    if argv[0] == "remember":
        return remember(argv[1:])
    print("usage: macliner.py plan [--json FILE] | apply [FILE] [--only ID ...] [--keep PATH ...] | list ID ... | remember ... (--help)", file=sys.stderr)
    return 64


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print("\ninterrupted")
        sys.exit(130)
