"""Local inventory. Shortcuts are evidence only, never executed."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import cdp
import doubao_work

_cache = None
_scan = r"""
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$ErrorActionPreference='SilentlyContinue'
$ws=New-Object -ComObject WScript.Shell
$roots='StartMenu','CommonStartMenu','DesktopDirectory','CommonDesktopDirectory'|ForEach-Object {[Environment]::GetFolderPath($_)}|Where-Object {$_}
$items=@{}
$pattern='^(Antigravity|Doubao|豆包|DeepSeek Harness|Muse|WorkBuddy|CodeBuddy|Claude|Gemini|Codex|Kimi|OpenCode|酷表ChatExcel|ChatExcel|酷表)(\.lnk)?$'
foreach($r in $roots){
 $opts=@{LiteralPath=$r;Filter='*.lnk';File=$true;Recurse=($r -like '*Start Menu')}
 Get-ChildItem @opts|Where-Object Name -match $pattern|ForEach-Object {
 $t=$ws.CreateShortcut($_.FullName).TargetPath
 if($t -match '^[A-Za-z]:\\' -and (Test-Path -LiteralPath $t -PathType Leaf)){$items[$_.BaseName.ToLowerInvariant()]=$t}
 }
}
Get-StartApps |Where-Object Name -match $pattern |ForEach-Object {
 $k=$_.Name.ToLowerInvariant()
 if(!$items[$k]){$items[$k]='shell:AppsFolder\'+$_.AppID}
}
ConvertTo-Json -InputObject $items -Compress
"""


def desktop():
    global _cache
    if os.name != "nt" or not os.getenv("SystemRoot"):
        return {}
    if _cache and time.monotonic() - _cache[0] < 120:
        return _cache[1]
    try:
        ps = (
            Path(os.environ["SystemRoot"])
            / "System32/WindowsPowerShell/v1.0/powershell.exe"
        )
        out = subprocess.run(
            [str(ps), "-NoProfile", "-NonInteractive", "-Command", _scan],
            capture_output=True,
            timeout=12,
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=True,
        )
        hits = json.loads(out.stdout.decode("utf-8-sig"))
    except (ValueError, subprocess.SubprocessError, OSError):
        hits = {}
    _cache = (time.monotonic(), hits)
    return hits


def enrich(result):
    hits = desktop()
    browser = None
    try:
        browser = cdp.find_browser()
    except ValueError:
        browser = None
    for name in ("doubao", "muse", "chatexcel", "workbuddy", "kimi"):
        result.setdefault(
            name, dict(path=None, adapter=False, login="unknown", verified=False)
        )
    for name, t in result.items():
        aliases = {
            "dsh": ["deepseek harness"],
            "doubao": ["豆包", "doubao"],
            "chatexcel": ["酷表chatexcel", "chatexcel", "酷表"],
        }.get(name, [name])
        app = next((hits[k] for k in aliases if k in hits), None)
        t["desktop"] = app
        t["source"] = "PATH" if t["path"] else ""
        if name == "codebuddy" and os.getenv("AGENTCREW_CODEBUDDY"):
            t["source"] = "指定入口"
        if (
            name == "dsh"
            and not t["path"]
            and app
            and Path(app).name.lower() == "deepseek harness.exe"
        ):
            cli = Path(app).parent / "resources/runtime/cli/bin/dsh.cmd"
            if cli.is_file():
                t.update(path=str(cli), source="桌面程序内置 CLI")
        if not t["path"]:
            for alias in ["agy", "antigravity"] if name == "antigravity" else [name]:
                path = shutil.which(alias)
                if path:
                    t.update(path=path, source="PATH")
                    break
        if name == "codex" and os.name == "nt":
            cur_p = t.get("path") or ""
            if not cur_p or cur_p.lower().endswith(".cmd"):
                local_app = Path(os.getenv("LOCALAPPDATA", str(Path.home())))
                bins = sorted(
                    (local_app / "OpenAI/Codex/bin").glob("*/codex.exe"),
                    key=lambda p: p.stat().st_mtime,
                    reverse=True,
                ) if (local_app / "OpenAI/Codex/bin").is_dir() else []
                if bins:
                    t.update(path=str(bins[0]), adapter=True, source="Codex Desktop Bin")
        if name == "antigravity":
            local_app = Path(os.getenv("LOCALAPPDATA", str(Path.home())))
            agy_candidates = [
                os.getenv("AGENTCREW_AGY"),
                shutil.which("agy"),
                str(local_app / "agy/bin/agy.exe"),
                str(local_app / "Programs/antigravity/resources/app/bin/agy.exe"),
                str(Path.home() / ".local/bin/agy.exe"),
                str(Path.home() / ".gemini/antigravity/bin/agy.exe"),
                str(Path.home() / ".antigravity/antigravity/bin/agy.exe"),
                t["path"],
            ]
            agy = next(
                (
                    v
                    for v in agy_candidates
                    if v
                    and Path(v).is_absolute()
                    and Path(v).is_file()
                    and Path(v).name.lower() in ("agy", "agy.exe")
                ),
                None,
            )
            t["adapter"] = bool(agy)
            if agy:
                t.update(path=agy, source="Antigravity CLI")
            elif not t["path"]:
                api_bat = Path.home() / ".gemini/antigravity/bin/agentapi.bat"
                if api_bat.is_file():
                    t.update(path=str(api_bat), source="用户目录")

    cb = result.get("codebuddy", {})
    if os.name == "nt" and not cb.get("path") and os.environ.get("LOCALAPPDATA"):
        native = Path(os.environ["LOCALAPPDATA"]) / "codebuddy/bin/codebuddy.exe"
        if native.is_absolute() and native.is_file():
            cb.update(path=str(native), adapter=True, source="CodeBuddy 用户安装目录")
    if cb.get("path") and (not result["workbuddy"].get("path") or
                           os.getenv("AGENTCREW_CODEBUDDY") or
                           Path(result["workbuddy"]["path"]).suffix.lower() == ".exe" and
                           result["workbuddy"].get("desktop") == result["workbuddy"]["path"]):
        result["workbuddy"].update(
            path=cb["path"],
            adapter=True,
            source="共用 CodeBuddy CLI",
        )

    # Preserve the legacy browser adapter for non-selected ledgers. An installed
    # doubao.cmd must not accidentally be passed to the browser CDP adapter.
    d = result["doubao"]
    d["work_cli_path"] = doubao_work.detect()
    d.update(path=None, adapter=False, source="")
    for name in ("doubao", "muse", "chatexcel"):
        t = result[name]
        if browser and not t["path"]:
            t.update(
                path=browser,
                adapter=True,
                source="CDP 浏览器宿主",
            )

    for name, t in result.items():
        app = t.get("desktop")
        if not t.get("path"):
            t["adapter"] = False
        if name in ("doubao", "muse", "chatexcel") and t["adapter"]:
            t["level"] = "实验适配 · CDP 后台"
        elif name == "workbuddy" and t["adapter"]:
            t["level"] = "已适配 · 经 CodeBuddy"
        else:
            t["level"] = (
                (
                    "实验适配"
                    if name == "dsh"
                    else "已适配"
                    if t["adapter"]
                    else "命令行待验证"
                )
                if t["path"]
                else "仅桌面"
                if app
                else "未检测到"
            )
        if (
            name == "antigravity"
            and t["path"]
            and Path(t["path"]).name.lower() == "agentapi.bat"
        ):
            t["level"] = "Agent API · 回传待验证"
    return result
