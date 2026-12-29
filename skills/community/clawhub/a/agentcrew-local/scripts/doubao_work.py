"""Official Doubao Work CLI route. No browser fallback or billing guesses.

The documented quota order can consume personal paid points after included points.
An explicit owner confirmation that no personal paid points exist and authorization
to use existing points is distinct from an independently verified provider balance.
Require live official account/model entitlement; never purchase, recharge or retry.
"""
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

ROUTE = "work-cli"
MODEL = "doubao-work-cli"
LABEL = "豆包工作（官方 CLI）"
_lock = threading.Lock()
_cached = {}

def selected(home):
    if not home:
        return False
    # The user chose Work for the one production pilot. Treat a missing or
    # malformed routing file there as Work (blocked when unavailable), not as
    # permission to silently go back to ordinary chat. Other ledgers retain
    # their existing routes for compatibility.
    pilot = Path(__file__).resolve().parents[2] / "local-checks" / "pilot"
    is_pilot = Path(home).resolve() == pilot.resolve()
    try:
        p = json.loads((Path(home) / "room-policy.json").read_text("utf-8-sig"))
        if not isinstance(p, dict):
            return is_pilot
        mode = p.get("doubao_route")
        if mode == "legacy-web":
            return False
        return mode == ROUTE or is_pilot
    except (OSError, ValueError, AttributeError):
        return is_pilot

def detect():
    # The official npm package installed this native executable. Never run a
    # browser, the ordinary desktop launcher or an arbitrary PATH name.
    if os.name != "nt" or not os.environ.get("LOCALAPPDATA"):
        return None
    exe = Path(os.environ["LOCALAPPDATA"]) / "doubao_cli/app/current/doubao.exe"
    return str(exe.resolve()) if exe.is_file() else None

def safe_env():
    return {k: v for k, v in os.environ.items()
            if not any(x in k.upper() for x in ("API_KEY", "SECRET", "PASSWORD", "TOKEN", "CREDENTIALS"))}

def _native(exe, args, *, folder=None, text=None, timeout=20):
    return subprocess.run([exe, *args], cwd=folder, env=safe_env(),
                          input=text if text is not None else b"",
                          capture_output=True, timeout=timeout,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

def _auth(exe):
    try:
        p = _native(exe, ["auth", "status", "--verify"])
        s = (p.stdout + p.stderr).decode("utf-8-sig", "replace")
        if p.returncode == 4 and re.search("未登录|请.{0,6}登录|not logged.in|no saved.session", s, re.I):
            return "login"
        if p.returncode == 7 and "正在切换账号" in s:
            return "authorizing"
        if p.returncode == 0 and re.search("登录成功|已通过验证|已登录|verified", s, re.I):
            return "verified"
        return "unknown"
    except (OSError, subprocess.SubprocessError, ValueError):
        return "unknown"

def user_authorized_existing_points(home):
    # Owner specifically authorized non-Codex trials using existing subscription /
    # sign-in points and confirmed they have no personal paid points. Record that
    # authorization separately from a provider quota measurement.
    if not home:
        return False
    pilot = Path(__file__).resolve().parents[2] / "local-checks" / "pilot"
    try:
        policy=json.loads((Path(home)/"room-policy.json").read_text("utf-8-sig"))
        return ((Path(home).resolve()==pilot.resolve() or policy.get("doubao_route")==ROUTE) and policy.get("billing")=="included-only" and policy.get("doubao_existing_points_policy")==
                "owner-confirmed-no-paid-points")
    except (OSError,ValueError,AttributeError):
        return False

def _model_entitlement(exe):
    """Read the official available-model catalog; no inference or user history."""
    try:
        p=_native(exe,["model","list","--json"],timeout=25)
        if p.returncode != 0:
            return False
        data=json.loads(p.stdout.decode("utf-8-sig"))
        if isinstance(data,dict):
            if data.get("error") or data.get("is_error") or data.get("success") is False:
                return False
            data=data.get("models") or data.get("result")
            if isinstance(data,dict):
                data=data.get("models") or data.get("items") or data.get("data")
        return isinstance(data,list) and any(isinstance(x,(str,dict)) and bool(x) for x in data)
    except (ValueError, OSError, subprocess.SubprocessError):
        return False

def confirmed_included_only(exe):
    """No approved documented live query is available. Fail closed.

    A human saying a plan usually gives points, successful authentication, a
    local config or a countdown is not proof that paid fallback is impossible.
    Replace this with a provider-authenticated per-account quota/charging check
    only when the provider exposes it, without fetching session credentials.
    """
    return False

def probe(home=None, *, fresh=False):
    exe = detect()
    state = "offline"
    eligible=False
    if exe:
        with _lock:
            old = _cached.get(exe)
            if not fresh and old and time.monotonic()-old[0] < (60 if old[1]=='verified' else 5):
                state,eligible = old[1:]
            else:
                state = _auth(exe)
                eligible = state=="verified" and _model_entitlement(exe)
                _cached[exe] = (time.monotonic(), state,eligible)
    safe = bool(exe and state == "verified" and eligible and confirmed_included_only(exe))
    user_authorized=user_authorized_existing_points(home)
    allowed=bool(exe and state=="verified" and eligible and (safe or user_authorized))
    desc = {"offline": "官方 CLI 未安装", "login": "官方 CLI 等待独立扫码授权（个人桌面登录不是 CLI 授权）",
            "unknown": "CLI 登录或订阅资格待核实",
            "authorizing": "豆包工作 CLI 正在等待扫码确认",
            "verified": "CLI 登录已验证；无法证实仅扣签到或套餐点数，保护性暂停"}[state]
    if state=="verified" and not eligible:
        desc="CLI登录已验证；当前账号的工作模型资格尚未确认"
    elif safe:
        desc="登录及仅用签到/套餐点数已核实，调用前重新校验"
    elif allowed:
        desc="工作模型资格通过；群主授权使用现有点数并确认无个人付费点数，实际余量未知，禁止充值/加购"
    return dict(kind="doubao_cli", route=ROUTE, plan=LABEL, auth_state=state,
                path=exe, billing_safe=safe, entitlement_verified=eligible,
                owner_existing_points_authorized=user_authorized, dispatch_authorized=allowed,
                paused=not allowed, status_text=desc,
                five_hour=None, weekly=None, provider_quota="unknown",
                paid_features_authorized=False)

def command(exe, folder, remote=""):
    if remote and not re.fullmatch(r"[a-zA-Z0-9_-]{8,128}", remote):
        raise ValueError("invalid native session ID")
    # Never include raw user text in command-line arguments. The official
    # noninteractive stdin mode transmits it as one UTF-8 prompt.
    return [exe, "-C", str(folder), *(["--resume", remote] if remote else []),
            "--permission-mode", "ask_always", "--effort", "low", "-p", "-", "--output-format", "json"]

def parse_response(raw, remote=""):
    """Conservative structured parser. Unknown layouts cannot masquerade as replies."""
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data,dict) or data.get("error") or data.get("is_error") or data.get("success") is False:
        raise ValueError("豆包工作未完成")
    if data.get("subtype") not in (None,"success","completed") or data.get("tool_calls"):
        raise ValueError("豆包工作未返回纯文本完成回执")
    final = data.get("result")
    session = data.get("session_id") or data.get("sessionId") or ""
    if isinstance(final,dict):
        session = session or final.get("session_id") or final.get("sessionId") or ""
        if final.get("tool_calls") or final.get("error") or final.get("is_error"):
            raise ValueError("豆包工作未返回纯文本完成回执")
        content = final.get("content")
        if isinstance(content,list):
            if not all(isinstance(piece,dict) and piece.get("type") in ("text","output_text") and
                       isinstance(piece.get("text"),str) for piece in content):
                raise ValueError("豆包工作返回了非文本结果")
            content = "".join(piece["text"] for piece in content)
        final = final.get("response") or final.get("text") or content
    if not isinstance(final,str) or not final.strip() or len(final.encode("utf8")) > 65536:
        raise ValueError("豆包工作输出结构未验收，未伪造回复")
    if session and (not isinstance(session,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{8,128}",session)):
        raise ValueError("豆包工作会话编号不合法")
    if remote and session and remote != session:
        raise ValueError("豆包工作返回了另一会话，未回写")
    return final,session or remote

def run(text, folder, *, home=None, remote="", before_launch=None):
    report = probe(home,fresh=True)
    if report["dispatch_authorized"] is not True:
        raise RuntimeError(report["status_text"])
    exe = report["path"]
    cmd = command(exe,folder,remote)
    if before_launch:
        before_launch()
    p = subprocess.run(cmd, cwd=folder, env=safe_env(), input=text.encode("utf-8"),
                       capture_output=True, timeout=120,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if p.returncode != 0:
        raise RuntimeError("豆包工作 CLI 本轮失败，未重试")
    return parse_response(p.stdout,remote)

_login_process = None

def open_login_window(home):
    import sys
    global _login_process
    with _lock:
        if _login_process is not None and _login_process.poll() is None:
            return {"hint":"请查看已打开的豆包扫码窗口"}
        exe = detect()
        if not exe or not selected(home) or _auth(exe) != "login":
            raise ValueError("未确认需要登录，请刷新豆包 CLI 状态")
        _cached.pop(exe, None)
        _login_process = subprocess.Popen(
            [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--login"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env=safe_env(), creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    return {"hint":"请用手机豆包扫描白底二维码，确认后刷新状态"}

def _show_login():
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    root.title("豆包工作 CLI · 官方登录")
    root.configure(bg="white")
    root.attributes("-topmost", True)
    proc = subprocess.Popen([detect(), "auth", "login", "--qr=png"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=safe_env(), creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    images = []
    def read_output():
        for line in proc.stdout:
            match = re.search(r"([A-Za-z]:[\\/][^\r\n]*?\.png)",line.decode("utf8","replace"),re.I)
            if match and Path(match[1]).is_file():
                images.append(match[1])
    threading.Thread(target=read_output,daemon=True).start()
    title = tk.Label(root,bg="white",fg="black",font=("Microsoft YaHei UI",14),
                     text="请用手机豆包扫一扫，确认登录")
    title.pack(pady=(16,0))
    panel = tk.Label(root,bg="white",bd=0)
    panel.pack(padx=40,pady=35)
    deadline = time.monotonic()+180
    def poll():
        if proc.poll() is not None or time.monotonic()>deadline:
            if proc.returncode != 0:
                root.withdraw()
                messagebox.showwarning("豆包工作 CLI","登录未完成或二维码已过期，请重新扫码。",parent=root)
            root.destroy()
            return
        if images:
            try:
                img = tk.PhotoImage(file=images.pop())
                scale = max(1,min(6,int(min(root.winfo_screenheight()*.61,560)/img.width())))
                panel.image = img.zoom(scale)
                panel.configure(image=panel.image)
                root.update_idletasks()
                root.geometry("+%d+%d"%((root.winfo_screenwidth()-root.winfo_reqwidth())//2,
                                        (root.winfo_screenheight()-root.winfo_reqheight())//2))
                root.deiconify()
                root.lift()
            except tk.TclError:
                root.destroy()
                return
        root.after(350,poll)
    try:
        root.after(100,poll)
        root.mainloop()
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=5)

if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--login"]:
        _show_login()

    elif len(sys.argv)==3 and sys.argv[1]=="--project":
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from room_context import isolated_dir
        home=Path(sys.argv[2]).resolve()
        try:
            if not selected(home):
                raise ValueError("No CLI route")
            with isolated_dir(home) as folder:
                reply,_=run(sys.stdin.buffer.read().decode("utf8"),folder,home=home)
            print(json.dumps(dict(status="ok",response=reply)))
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):
            print(json.dumps(dict(status="error",error="Doubao CLI failed; no fallback or retry")))
            sys.exit(1)
