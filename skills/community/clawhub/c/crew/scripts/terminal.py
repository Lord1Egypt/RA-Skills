"""Where crew opens panes: cmux (through its CLI) or iTerm2 (through AppleScript).

Everything else in crew talks to tmux and is the same in both. A pane is identified by
its tty, which both terminals can look up, so one group may even span the two.

The cmux part also covers what only cmux offers: which state its hooks last recorded for
an agent, messages that reach Claude without touching the input box, and the sidebar.
Those are extras: every one of them returns None / False when cmux is not there, and the
caller falls back to what works everywhere.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import time

ITERM = "/Applications/iTerm.app"
CMUX_APP = "/Applications/cmux.app"
NAMES = ("cmux", "iterm2")
UUID = r"[0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}"


class Error(Exception):
    """The terminal refused or did not answer; the message is for the user."""


def _run(argv, stdin=None, timeout=15, env=None):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, input=stdin,
                           timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, "", str(e)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


# ---------- cmux ----------

_ready = None


def cmux_cli():
    for p in (os.environ.get("CMUX_BUNDLED_CLI_PATH"), shutil.which("cmux"),
              CMUX_APP + "/Contents/Resources/bin/cmux"):
        if p and os.access(p, os.X_OK):
            return p
    return None


def cmux(*argv, stdin=None):
    """(exit code, output) of a cmux command; never raises."""
    cli = cmux_cli()
    if not cli:
        return 127, ""
    rc, out, err = _run([cli, *argv], stdin=stdin, env=dict(os.environ, CMUX_QUIET="1"))
    return rc, out if rc == 0 else (err or out)


def cmux_json(*argv, stdin=None):
    rc, out = cmux("--json", "--id-format", "both", *argv, stdin=stdin)
    if rc != 0:
        return None
    try:
        return json.loads(out)
    except ValueError:
        return None


def cmux_ready():
    """Can this process control cmux? cmux only answers processes started inside it."""
    global _ready
    if _ready is None:
        _ready = cmux("ping")[0] == 0
    return _ready


def inside_cmux():
    # an iTerm2 launched from a cmux pane inherits cmux's variables
    return bool(os.environ.get("CMUX_SURFACE_ID")) and cmux_ready() \
        and os.environ.get("TERM_PROGRAM") != "iTerm.app"


def surfaces():
    """Every cmux terminal: {tty, id, title, workspace, window} (ids are UUIDs)."""
    out = []
    tree = cmux_json("tree", "--all") if cmux_ready() else None
    for w in (tree or {}).get("windows", []):
        for ws in w.get("workspaces", []):
            for p in ws.get("panes", []):
                for s in p.get("surfaces", []):
                    if s.get("tty"):
                        out.append({"tty": "/dev/" + os.path.basename(s["tty"]), "id": s["id"],
                                    "title": s.get("title"), "workspace": ws["id"],
                                    "window": w["id"]})
    return out


def surface_at(tty):
    return next((s for s in surfaces() if s["tty"] == tty), None) if tty else None


def surface_by_id(sid):
    return next((s for s in surfaces() if s["id"] == sid), None) if sid else None


def _where(s):
    return ["--window", s["window"], "--workspace", s["workspace"], "--surface", s["id"]]


def _cmux_command(argv, env):
    """cmux types the command into a new shell. Put it in a private file that deletes
    itself: no length limit on the typed line, no quoting surprises, nothing in history.
    `exec` makes the pane close when the agent's tmux session ends."""
    fd, path = tempfile.mkstemp(prefix="crew-launch-", suffix=".zsh")
    with os.fdopen(fd, "w") as f:
        f.write('rm -f -- "$0"\n')
        for k, v in env.items():
            f.write("export %s=%s\n" % (k, shlex.quote(v)))
        f.write("exec %s\n" % " ".join(shlex.quote(a) for a in argv))
    return "exec /bin/zsh " + shlex.quote(path)


def _cmux_split(src, dirn, argv, title, env):
    rc, out = cmux("--id-format", "both", "new-split", "right" if dirn == "v" else "down",
                   *_where(src), "--focus", "false", "--command", _cmux_command(argv, env))
    if rc != 0:
        raise Error("cmux 分屏失败：" + out)
    new = re.search(r"\((%s)\)" % UUID, out)
    if new and title:
        cmux("rename-tab", "--workspace", src["workspace"], "--surface", new.group(1), title)
    return "cmux"


def _cmux_window(argv, title, cwd, env):
    rc, out = cmux("new-workspace", "--name", title, "--cwd", cwd, "--focus", "true",
                   "--command", _cmux_command(argv, env))
    if rc != 0:
        raise Error("cmux 新建 workspace 失败：" + out)


def own_workspace():
    """The workspace of this process's pane when cmux opened it just to run a launcher:
    nothing else in it, and its shell started moments ago. Else None."""
    s = surface_by_id(os.environ.get("CMUX_SURFACE_ID"))
    if not s or sum(x["workspace"] == s["workspace"] for x in surfaces()) != 1:
        return None
    rc, age, _ = _run(["/bin/ps", "-o", "etime=", "-p", str(os.getppid())])
    young = re.fullmatch(r"00:(\d\d)", age) if rc == 0 else None
    return s["workspace"] if young and int(young.group(1)) < 20 else None


def close_workspace(workspace):
    cmux("close-workspace", "--workspace", workspace, "--force")


def open_in_cmux(path):
    """Let the cmux app run a .command file. Works from outside cmux, where its CLI is
    refused: that is how double-clicking the launcher gets back in."""
    return _run(["/usr/bin/open", "-a", CMUX_APP, path])[0] == 0


# ---------- cmux extras ----------

def hook_records():
    """What cmux's agent hooks last reported, by process id: {pid: record}."""
    if not cmux_cli():
        return {}
    d = cmux_json("sessions", "--all") or {}
    return {r["pid"]: r for r in d.get("sessions", [])
            if r.get("pid") and r.get("stored_pid_exists")}


def agent_message(surface, sender, text):
    """Hand text to the agent in this surface through cmux's hooks: never touches the
    input box. cmux tells the receiver it is not an instruction from its operator."""
    if not cmux_ready():
        return False
    d = cmux_json("agent", "message", surface, "--from", sender[:64], "-", stdin=text)
    return bool(d and d.get("recipient_has_agent") and d.get("state") != "failed")


def notify(s, title, body, banner):
    cmux("notify", "--title", title, "--body", body, "--desktop", "true" if banner else "false",
         "--workspace", s["workspace"], "--surface", s["id"])


def set_pill(workspace, key, text, icon="person.fill"):
    cmux("set-status", key, text, "--icon", icon, "--workspace", workspace)


def clear_pill(workspace, key):
    cmux("clear-status", key, "--workspace", workspace)


def set_progress(workspace, value, label):
    if value is None:
        cmux("clear-progress", "--workspace", workspace)
    else:
        cmux("set-progress", "%.2f" % value, "--label", label, "--workspace", workspace)


# ---------- iTerm2 ----------

_SPLIT = '''
on run argv
  set {fromTTY, dirn, cmd} to argv
  tell application "%s"
    repeat with w in windows
      repeat with t in tabs of w
        repeat with s in sessions of t
          if (tty of s) is fromTTY then
            if dirn is "v" then
              tell s to set n to (split vertically with default profile command cmd)
            else
              tell s to set n to (split horizontally with default profile command cmd)
            end if
            set newTTY to tty of n
            tell s to select
            return newTTY
          end if
        end repeat
      end repeat
    end repeat
  end tell
  return "NOTFOUND"
end run
''' % ITERM

_WINDOW = '''
on run argv
  tell application "%s"
    activate
    set w to (create window with default profile command (item 1 of argv))
    set zoomed of w to true
    return tty of current session of w
  end tell
end run
''' % ITERM

_FOCUS = '''
on run argv
  tell application "%s"
    repeat with w in windows
      repeat with t in tabs of w
        repeat with s in sessions of t
          if (tty of s) is (item 1 of argv) then
            activate
            select w
            select t
            tell s to select
            return "OK"
          end if
        end repeat
      end repeat
    end repeat
  end tell
  return "NOTFOUND"
end run
''' % ITERM


def iterm_running():
    """Asking a quit iTerm2 for its windows would launch it. -a: pgrep leaves out its own
    ancestors otherwise, and inside iTerm2 that is iTerm2."""
    return _run(["/usr/bin/pgrep", "-a", "-x", "iTerm2"])[0] == 0


def _osa(script, *argv, detached=False):
    if detached:
        return _osa_via_tmux(script, *argv)
    rc, out, err = _run(["/usr/bin/osascript", "-", *argv], stdin=script, timeout=60)
    if rc == 127:
        raise Error("iTerm2 没有响应 AppleScript。检查 系统设置 > 隐私与安全性 > 自动化 里"
                    "当前终端或 agent 是否被允许控制 iTerm。")
    if rc != 0:
        raise Error("iTerm2 AppleScript 失败：" + err)
    return out


def _osa_via_tmux(script, *argv):
    """codex runs tool calls from a background daemon that macOS will not let drive
    iTerm2 (the consent prompt never appears and the AppleEvent times out). The tmux
    server was started from an iTerm2 pane and is allowed to, so let it run osascript."""
    if _run(["tmux", "list-sessions"])[0] != 0:
        raise Error("Codex 的后台进程不能直接控制 iTerm2，需要借助一个已经在 iTerm2 里运行的 tmux。"
                    "先在 iTerm2 里运行 tmux（在 tmux 里启动 codex 最简单），再重试。")
    base = os.path.join(tempfile.gettempdir(), "crew-osa-%d" % os.getpid())
    with open(base + ".scpt", "w") as f:
        f.write(script)
    with open(base + ".sh", "w") as f:  # a file, so tmux does not expand # in the arguments
        f.write("/usr/bin/osascript %s > %s 2> %s\necho $? > %s\n" % (
            " ".join(shlex.quote(a) for a in (base + ".scpt",) + argv),
            shlex.quote(base + ".out"), shlex.quote(base + ".err"), shlex.quote(base + ".rc")))
    _run(["tmux", "run-shell", "/bin/sh " + shlex.quote(base + ".sh")], timeout=90)

    def slurp(ext):
        try:
            with open(base + ext) as f:
                return f.read().strip()
        except OSError:
            return ""
    rc, out, err = slurp(".rc"), slurp(".out"), slurp(".err")
    for ext in (".scpt", ".sh", ".out", ".err", ".rc"):
        try:
            os.remove(base + ext)
        except OSError:
            pass
    if rc != "0":
        raise Error("iTerm2 AppleScript 失败（经 tmux 执行）：" + (err or "没有返回结果"))
    return out


def _dq(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _iterm_command(argv):
    return " ".join([argv[0]] + [_dq(a) for a in argv[1:]])


# ---------- what crew calls ----------

def split(src_tty, dirn, argv, title=None, env=None, detached=False):
    """Split the pane at src_tty ("v" side by side, "h" stacked) and run argv in the new
    one. The terminal's name, or None when neither terminal shows that tty. `env` is set
    for cmux panes only; `detached` says the caller is codex's background daemon."""
    s = surface_at(src_tty)
    if s:
        return _cmux_split(s, dirn, argv, title, env or {})
    if iterm_running() and _osa(_SPLIT, src_tty, dirn, _iterm_command(argv),
                                detached=detached) != "NOTFOUND":
        return "iterm2"
    return None


def window(which, argv, title, cwd, detached=False):
    """A new cmux workspace or iTerm2 window running argv."""
    if which == "cmux":
        _cmux_window(argv, title, cwd, {})
    else:
        _osa(_WINDOW, _iterm_command(argv), detached=detached)


def focus(tty, detached=False):
    """Bring the pane at tty to the front; False when neither terminal shows it."""
    s = surface_at(tty)
    if s:
        cmux("focus-window", "--window", s["window"])
        cmux("select-workspace", "--window", s["window"], "--workspace", s["workspace"])
        return cmux("focus-panel", "--panel", s["id"], "--workspace", s["workspace"],
                    "--window", s["window"])[0] == 0
    return iterm_running() and _osa(_FOCUS, tty, detached=detached) == "OK"


def name_pane(tty, title):
    s = surface_at(tty)
    if s:
        cmux("rename-tab", "--workspace", s["workspace"], "--surface", s["id"], title)


def show_patch(tty, patch, colored, title, detached=False):
    """Show a diff beside the pane at tty: cmux's diff viewer, or `less` in an iTerm2
    split (`colored`: the same diff with terminal colours). The terminal's name or None."""
    s = surface_at(tty)
    if s:
        for _ in range(4):  # cmux 0.65 now and then drops this connection, opening nothing
            rc, out = cmux("diff", patch, "--title", title, "--focus", "false", *_where(s))
            if rc == 0 or "Broken pipe" not in out:
                break
            time.sleep(0.5)
        if rc != 0:
            raise Error("cmux 打不开改动视图：" + out)
        return "cmux"
    return split(tty, "h", ["/usr/bin/less", "-R", colored], detached=detached)


def of(tty):
    """Which terminal shows this tty, as far as can be told without asking iTerm2."""
    if surface_at(tty):
        return "cmux"
    return "iterm2" if tty and iterm_running() else None
