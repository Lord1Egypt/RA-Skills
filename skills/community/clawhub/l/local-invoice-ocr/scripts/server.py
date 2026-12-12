"""server.py — long-lived model server for local-invoice-ocr.

Listens on the named pipe, downloads/loads models in a background thread,
keeps them resident, and serves status / request / shutdown per the
local-ai-skill protocol. Runs from the temp script copy; logs to
~/.openvino/log/.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import traceback
from contextlib import contextmanager
from multiprocessing.connection import Client, Listener
from pathlib import Path

SKILL_NAME = "local-invoice-ocr"
PIPE_ADDRESS = rf"\\.\pipe\{SKILL_NAME}"
AUTHKEY = SKILL_NAME.encode("utf-8")

BASE_DIR = Path.home() / ".openvino"
LOG_DIR = BASE_DIR / "log"


def _configure_stream_encoding(stream) -> None:
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")


_configure_stream_encoding(sys.stdout)
_configure_stream_encoding(sys.stderr)


class Log:
    def __init__(self) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        ts = time.strftime("%Y%m%d-%H%M%S")
        self.path = LOG_DIR / f"{SKILL_NAME}-server-py-{ts}.log"
        self._fh = open(self.path, "a", encoding="utf-8")

    def __call__(self, msg: str) -> None:
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [server pid={os.getpid()}] {msg}"
        self._fh.write(line + "\n")
        self._fh.flush()


class Server:
    def __init__(self, log: Log) -> None:
        self.log = log
        self.state = "starting"
        self.error = ""
        self.started_at = time.time()
        self.last_used_at = time.time()
        self.engine = None
        script_dir = Path(__file__).resolve().parent
        self.info = json.loads((script_dir / "info.json").read_text(encoding="utf-8"))

    def init_async(self) -> None:
        threading.Thread(target=self._init, daemon=True).start()

    def _init(self) -> None:
        try:
            import model_download

            self.state = "downloading"
            self.log("state=downloading")
            model_download.ensure_models(self.info, log=self.log)

            self.state = "loading"
            self.log("state=loading")
            from invoice_engine import InvoiceEngine

            model_dir = model_download.models_root() / self.info["models"][0]["dir_name"]
            self.engine = InvoiceEngine(model_dir, log=self.log)
            self.log("warmup...")
            self.engine.warmup()

            self.state = "running"
            self.log("state=running")
        except Exception:
            self.error = traceback.format_exc()
            self.state = "error"
            self.log(f"state=error\n{self.error}")

    def start_keepalive(self) -> None:
        timeout = self.info.get("server_alive_timeout", 300)
        if timeout is None or timeout < 0:
            return

        def _watch() -> None:
            while True:
                time.sleep(30)
                if self.state == "running" and time.time() - self.last_used_at > timeout:
                    self.log(f"idle > {timeout}s, exiting")
                    os._exit(0)

        threading.Thread(target=_watch, daemon=True).start()

    @contextmanager
    def _processing_heartbeat(self):
        """Keep last_used_at fresh during long-running requests so the
        keepalive watchdog does not kill the server mid-processing."""
        stop = threading.Event()

        def _beat():
            while not stop.wait(15):
                self.last_used_at = time.time()

        t = threading.Thread(target=_beat, daemon=True)
        t.start()
        try:
            yield
        finally:
            stop.set()

    def handle(self, msg: dict) -> dict:
        op = msg.get("op")
        self.last_used_at = time.time()
        if op == "status":
            return {
                "ok": True,
                "state": self.state,
                "pid": os.getpid(),
                "uptime_s": round(time.time() - self.started_at, 1),
                "error": self.error,
            }
        if op == "request":
            if self.state != "running":
                return {"ok": False, "error": f"not ready: {self.state}"}
            try:
                path = msg.get("path")
                self.log(f"request: {path} fast={msg.get('fast', False)}")
                with self._processing_heartbeat():
                    records = self.engine.process_file(path, fast=bool(msg.get("fast")))
                self.last_used_at = time.time()
                return {"ok": True, "records": records}
            except Exception as exc:
                self.log(f"request failed: {traceback.format_exc()}")
                return {"ok": False, "error": str(exc)}
        if op == "shutdown":
            return {"ok": True, "state": "shutting_down"}
        return {"ok": False, "error": f"unknown op: {op}"}


def _another_server_alive() -> bool:
    try:
        with Client(PIPE_ADDRESS, authkey=AUTHKEY) as conn:
            conn.send({"op": "status"})
            st = conn.recv()
            return bool(st.get("ok"))
    except Exception:
        return False


def main() -> int:
    log = Log()
    if _another_server_alive():
        log("another server already alive, exiting")
        return 0
    log(f"listening on {PIPE_ADDRESS}")
    srv = Server(log)
    srv.init_async()
    srv.start_keepalive()
    with Listener(PIPE_ADDRESS, authkey=AUTHKEY) as listener:
        while True:
            try:
                with listener.accept() as conn:
                    msg = conn.recv()
                    resp = srv.handle(msg)
                    conn.send(resp)
                    if msg.get("op") == "shutdown":
                        log("shutdown requested, exiting")
                        return 0
            except Exception:
                log(f"connection error: {traceback.format_exc()}")


if __name__ == "__main__":
    sys.exit(main())
