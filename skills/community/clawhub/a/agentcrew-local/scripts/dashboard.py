"""Start or reuse the private dashboard. Does not launch an AI worker."""

import argparse
import contextlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentcrew as crew  # noqa: E402


@contextlib.contextmanager
def lock(home):
    with (home / "dashboard.lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX)
        yield


def publish(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf8")
    for retry in range(8):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if retry == 7:
                raise
            time.sleep(.04)


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--home",
        type=Path,
        default=Path(os.getenv("AGENTCREW_HOME", Path.home() / ".agentcrew")),
    )
    g = p.add_mutually_exclusive_group()
    for flag in ("open", "no-open", "stop", "disable-open", "enable-open"):
        g.add_argument("--" + flag, action="store_true")
    a = p.parse_args()
    home = a.home.expanduser().resolve()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    state = home / "dashboard.json"
    pref = home / "dashboard-settings.json"
    with lock(home):
        old = json.loads(state.read_text()) if state.exists() else {}
        running = 0 <= time.time() - old.get("heartbeat", 0) < 10
        if running and old.get("port"):
            import socket
            try:
                with socket.create_connection(("127.0.0.1", int(old["port"])), timeout=1):
                    pass
            except ConnectionRefusedError:
                running = False
            except OSError:
                raise SystemExit("Dashboard probe failed. Retry before starting a second instance.")
        if a.stop:
            if running:
                (home / "dashboard.stop").touch()
                for _ in range(100):
                    if not state.exists():
                        break
                    time.sleep(0.1)
                if state.exists():
                    raise SystemExit("Stop not confirmed")
            crew.say({"stopped": True})
            return
        settings = (
            json.loads(pref.read_text())
            if pref.exists()
            else {"token": secrets.token_urlsafe(24), "auto": True}
        )
        if a.disable_open or a.enable_open:
            settings["auto"] = a.enable_open
        publish(pref, settings)
        if not running:
            if not (home / "crew.sqlite").exists():
                with contextlib.redirect_stdout(None):
                    crew.init(home, "eco", 0)
            state.unlink(missing_ok=True)
            (home / "dashboard.stop").unlink(missing_ok=True)
            py_exe = sys.executable
            # Keep the current interpreter and virtual environment. CREATE_NO_WINDOW
            # already hides the child and avoids switching to a different firewall identity.
            with (home / "dashboard.log").open("ab") as err:
                proc = subprocess.Popen(
                    [
                        py_exe,
                        "-I",
                        "-B",
                        str(Path(__file__).with_name("monitor.py")),
                        "--home",
                        str(home),
                        "--managed",
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=err,
                    start_new_session=os.name != "nt",
                    creationflags=(
                        getattr(subprocess, "CREATE_NO_WINDOW", 0)
                        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                    ),
                )
            for _ in range(250):
                if state.exists():
                    break
                if proc.poll() is not None:
                    break
                time.sleep(0.1)
            if not state.exists():
                raise SystemExit(
                    "Dashboard unavailable. Check " + str(home / "dashboard.log")
                )
        data = json.loads(state.read_text())
        port = data["port"]
        url = (
            (home / "dashboard.html").as_uri()
            if not port
            else f"http://127.0.0.1:{int(port)}/{settings['token']}/"
        )
        if not crew.re.fullmatch("[a-zA-Z0-9_-]{32}", settings["token"]):
            raise SystemExit("Invalid dashboard settings")
        opened = False
        if a.open or (not running and settings["auto"] and not a.no_open):
            try:
                opened = webbrowser.open(url, new=2)
            except (OSError, webbrowser.Error):
                pass
        crew.say(
            dict(
                url=url,
                home=str(home),
                reused=running,
                open_requested=opened,
                mode="http" if port else "file",
                auto_open=settings["auto"],
            )
        )


if __name__ == "__main__":
    main()
