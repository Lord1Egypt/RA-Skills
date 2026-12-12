"""
本地大模型子进程桥接管理器。

DocGuard 主服务（运行在自身 venv，可能未安装 openvino-genai）通过本桥接
惰性拉起一个「已装好 openvino-genai 的 Python 子进程」(openvino_gen_server.py)，
并以行协议请求本地推理。这样既复用了宿主准备好的 OpenVINO 运行时，
又保证了「模型纯本地、文档不出机」的可验证性。

用法：
    bridge = LocalLLMBridge(python_exe, server_script, model_dir, device="CPU",
                            candidate_devices=("CPU",))
    text = bridge.generate(user="...", system="...", max_new_tokens=256)

设计要点（修复了一批与 GPU / 协议相关的稳定性 bug）：
  - 真超时：readline 在后台线程跑，Queue.get(timeout=...) 让主线程能按秒级别
    取消；旧实现用阻塞 readline，子进程静默期时整个 start_timeout 失效。
  - 立即启 stderr pump：原版要等 READY 才启动消费线程，GPU 编译期 stderr
    写满管道会死锁。现在 Popen 一返回就启两个 pump 线程。
  - 设备回退链：candidate_devices=("GPU","CPU") 时，GPU 加载失败会自动
    用 CPU 重启；用户显式 device="CPU" 时只走 CPU（只降级不升级）。
  - 协议失步保护：连续若干行非 JSON 即判定协议失步，回收子进程，
    防止 stdout 混入日志时无限 continue 卡死 gen_timeout。
  - 子进程收尾：调用方负责 stop()；本桥接不主动 os._exit，由 gen_server
    自己负责跳过 OpenVINO 析构（参见 openvino_gen_server.py）。
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import time
from collections import deque
from typing import Iterable, Optional, Tuple


# 协议失步容忍度：连续收到 N 行非 JSON 行 + 仍然没收到任何有效响应 → 视作失步。
# GPU 编译期的 stderr 不会写到我们的 stdout 管道（被 stderr 线程消费了），
# 所以这个阈值给得很小；纯 stdout 端任何长时间的非 JSON 文本都属异常。
DESYNC_MAX_BAD_LINES = 5

# Queue.get 默认阻塞片段（秒），越小越"准时"，但太小浪费 CPU。
_QUEUE_POLL = 0.2


class LocalLLMBridge:
    def __init__(
        self,
        python_exe: str,
        server_script: str,
        model_dir: str,
        device: str = "CPU",
        candidate_devices: Optional[Iterable[str]] = None,
        start_timeout: int = 180,
        gen_timeout: int = 300,
        context_window: int = 32768,
        stderr_tail_capacity: int = 20,
    ):
        self.python_exe = python_exe
        self.server_script = server_script
        self.model_dir = model_dir
        # 主设备 = 用户指定；候选链 = 实际尝试顺序（含主设备）
        self.device = device
        self.candidates: Tuple[str, ...] = self._build_candidates(device, candidate_devices)

        self.start_timeout = start_timeout
        self.gen_timeout = gen_timeout
        self.context_window = int(context_window)
        self._proc = None
        self._proc_device: str = ""
        self._lock = threading.Lock()
        self._ready = False
        self.last_error = ""
        self._stderr_tail: deque = deque(maxlen=stderr_tail_capacity)
        self._stderr_thread: Optional[threading.Thread] = None
        self._stdout_thread: Optional[threading.Thread] = None
        self._line_queue: "queue.Queue[Tuple[bool, str]]" = queue.Queue()
        # (True, line) = 待解析行；(False, "") = 子进程退出哨兵

    # ------------------------------------------------------------------
    # 设备优先级（用于"只降级不升级"判定）
    # ------------------------------------------------------------------
    @staticmethod
    def _build_candidates(device: str, candidate_devices) -> Tuple[str, ...]:
        """根据主设备 + 候选链算出最终尝试顺序。

        规则：
          - AUTO: 用户授权"任意设备"，保留完整候选链；
          - 显式 CPU/GPU/NPU: "只降级不升级"，剔除 rank 高于主设备的项。
        """
        explicit = (device or "CPU").upper()
        raw = list(candidate_devices) if candidate_devices else [explicit]
        # 去重保序
        seen, ordered = set(), []
        for d in raw:
            du = d.upper()
            if du not in seen:
                seen.add(du)
                ordered.append(du)

        if explicit == "AUTO":
            return tuple(ordered)

        rank = _DEVICE_RANK.get(explicit, 0)
        lowered = [d for d in ordered if _DEVICE_RANK.get(d, 0) <= rank]
        return tuple(lowered) or (explicit,)

    # ------------------------------------------------------------------
    # 后台线程：消费 stderr（防管道写满阻塞）
    # ------------------------------------------------------------------
    def _drain_stderr(self) -> None:
        proc = self._proc
        if proc is None or proc.stderr is None:
            return
        try:
            for line in iter(proc.stderr.readline, ""):
                line = line.rstrip()
                if line:
                    self._stderr_tail.append(line)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # 后台线程：消费 stdout，把行塞进 Queue
    # ------------------------------------------------------------------
    def _pump_stdout(self) -> None:
        proc = self._proc
        if proc is None or proc.stdout is None:
            self._line_queue.put((False, ""))
            return
        try:
            for line in iter(proc.stdout.readline, ""):
                self._line_queue.put((True, line))
        except Exception:
            pass
        finally:
            # 哨兵：标记 EOF/异常
            self._line_queue.put((False, ""))

    # ------------------------------------------------------------------
    def _stop_threads(self) -> None:
        # 关闭管道会令 readline 抛错 / 返回，线程自然退出
        proc = self._proc
        if proc is not None:
            for s in (proc.stdin, proc.stdout, proc.stderr):
                try:
                    if s is not None:
                        s.close()
                except Exception:
                    pass

    def _kill_locked(self) -> None:
        """终止并回收子进程。调用方必须已持有 self._lock。"""
        proc = self._proc
        self._proc = None
        self._proc_device = ""
        self._ready = False
        if proc is None:
            return
        try:
            proc.terminate()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=5)
            except Exception:
                pass
        self._stop_threads()
        # 等线程退出
        for t in (self._stderr_thread, self._stdout_thread):
            if t is not None and t.is_alive():
                t.join(timeout=2)
        self._stderr_thread = None
        self._stdout_thread = None
        # 清空残留行
        try:
            while True:
                self._line_queue.get_nowait()
        except queue.Empty:
            pass

    # ------------------------------------------------------------------
    def _spawn(self, device: str) -> Tuple[bool, str]:
        """真正 Popen 一次。失败返回 (False, 错误信息)。"""
        try:
            env = os.environ.copy()
            env["OV_DEVICE"] = device
            self._proc = subprocess.Popen(
                [self.python_exe, self.server_script, self.model_dir],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            self._proc_device = device
        except Exception as exc:  # noqa: BLE001
            return False, "popen failed: %s" % exc

        # ★ 关键：Popen 一返回就立即启两个 pump 线程，READY 之前就开始消费 stderr/stdout
        self._stderr_thread = threading.Thread(
            target=self._drain_stderr, daemon=True, name="dg-llm-stderr"
        )
        self._stderr_thread.start()
        self._stdout_thread = threading.Thread(
            target=self._pump_stdout, daemon=True, name="dg-llm-stdout"
        )
        self._stdout_thread.start()

        # 等 READY 行（用 Queue 实现真超时）
        start = time.time()
        deadline = start + self.start_timeout
        last_seen = ""
        bad = 0
        try:
            while True:
                now = time.time()
                if now >= deadline:
                    return False, "start timeout (last=%r, stderr_tail=%s)" % (
                        last_seen, self.stderr_tail(3)
                    )
                try:
                    kind, line = self._line_queue.get(timeout=_QUEUE_POLL)
                except queue.Empty:
                    # 子进程死了？
                    if self._proc.poll() is not None:
                        return False, "subprocess died before READY (code=%s, stderr=%s)" % (
                            self._proc.returncode, self.stderr_tail(3)
                        )
                    continue
                if not kind:
                    return False, "stdout EOF before READY (stderr=%s)" % self.stderr_tail(3)
                s = line.strip()
                if s.startswith("READY"):
                    self._ready = True
                    return True, ""
                last_seen = s
                bad += 1
                if bad > DESYNC_MAX_BAD_LINES:
                    return False, "stdout desync during startup (last=%r)" % last_seen
        except Exception as exc:  # noqa: BLE001
            return False, "startup error: %s" % exc

    # ------------------------------------------------------------------
    def ensure_started(self) -> bool:
        """惰性启动子进程并等待 READY。已启动则直接返回。"""
        with self._lock:
            if self._proc is not None and self._proc.poll() is None and self._ready:
                return True
            # 清掉旧实例
            self._kill_locked()

            # 沿候选链尝试，捕获最早的具体失败信息
            first_error = ""
            for dev in self.candidates:
                ok, err = self._spawn(dev)
                if ok:
                    return True
                # 回收失败实例，准备下一个候选
                self._kill_locked()
                if not first_error:
                    first_error = err
                self.last_error = "device=%s failed: %s" % (dev, err)

            # 全失败
            self.last_error = first_error or "no candidate device succeeded"
            return False

    # ------------------------------------------------------------------
    # Prompt 截断（CJK 1 字/token, 其它 3.5 字符/token, head+tail 保留）
    # ------------------------------------------------------------------
    @staticmethod
    def _estimate_tokens(text: str) -> int:
        if not text:
            return 0
        cjk = sum(1 for c in text if "\u4e00" <= c <= "\u9fff" or
                  "\u3040" <= c <= "\u30ff" or
                  "\uac00" <= c <= "\ud7af")
        other = len(text) - cjk
        # 经验值：CJK 约 1 字/token，英文 3.5 字符/token
        return cjk + max(1, int(other / 3.5))

    def _fit_to_context(
        self,
        user: str,
        system: Optional[str],
        reserve_for_output: int,
    ) -> Tuple[str, Optional[str]]:
        """按 context_window 截断输入；保留 head + tail，去掉中间。

        system 与 user 共享 token 预算；预留 reserve_for_output 留给生成。
        """
        budget = max(256, self.context_window - reserve_for_output - 64)  # 64: 系统提示余量
        sys_text = system or ""
        sys_tokens = self._estimate_tokens(sys_text)
        user_budget = max(64, budget - sys_tokens)
        user_tokens = self._estimate_tokens(user)
        if user_tokens <= user_budget:
            return user, system

        # 头尾各占一半
        half = user_budget // 2
        # 按字符截（CJK 一字一字符不会破坏）
        if len(user) <= user_budget * 2:  # 估算太粗，按 char 直接截更稳
            return user, system
        head = user[: half * 2]  # 保守按 2 字符/token
        tail = user[-half * 2:]
        truncated = head + "\n...[truncated for context window]...\n" + tail
        return truncated, system

    # ------------------------------------------------------------------
    def generate(
        self,
        user: str,
        system: Optional[str] = None,
        max_new_tokens: int = 256,
    ) -> str:
        # prompt 截断（避免换小窗口模型时直接爆 OOM / 越界）
        user, system = self._fit_to_context(user, system, reserve_for_output=int(max_new_tokens))

        if not self.ensure_started():
            return ""
        req = json.dumps(
            {"user": user, "system": system, "max_new_tokens": int(max_new_tokens)}
        )

        with self._lock:
            try:
                self._proc.stdin.write(req + "\n")
                self._proc.stdin.flush()
            except Exception as exc:  # noqa: BLE001
                self.last_error = "stdin write failed: %s" % exc
                self._kill_locked()
                return ""

            # 真超时循环：Queue.get(timeout=...)
            start = time.time()
            deadline = start + self.gen_timeout
            bad = 0
            while True:
                now = time.time()
                if now >= deadline:
                    self.last_error = "generation timeout (stderr=%s)" % self.stderr_tail(3)
                    self._kill_locked()
                    return ""
                if self._proc.poll() is not None:
                    self.last_error = "llm subprocess exited (code=%s, stderr=%s)" % (
                        self._proc.returncode, self.stderr_tail(3)
                    )
                    self._kill_locked()
                    return ""
                try:
                    kind, line = self._line_queue.get(timeout=_QUEUE_POLL)
                except queue.Empty:
                    continue
                if not kind:
                    # stdout EOF
                    self.last_error = "stdout EOF (stderr=%s)" % self.stderr_tail(3)
                    self._kill_locked()
                    return ""
                s = line.strip()
                if not s:
                    continue
                try:
                    resp = json.loads(s)
                except Exception:
                    # 非 JSON：可能是协议失步
                    bad += 1
                    if bad > DESYNC_MAX_BAD_LINES:
                        self.last_error = "stdout desync (last=%r, stderr=%s)" % (
                            s, self.stderr_tail(3)
                        )
                        self._kill_locked()
                        return ""
                    continue
                bad = 0
                if "ok" not in resp:
                    continue
                if resp["ok"]:
                    return resp.get("text", "")
                self.last_error = resp.get("error", "unknown")
                return ""

    # ------------------------------------------------------------------
    def stderr_tail(self, n: int = 5) -> str:
        """返回最近 n 条子进程 stderr 输出，用于诊断。"""
        return " / ".join(list(self._stderr_tail)[-n:])

    @property
    def current_device(self) -> str:
        return self._proc_device or self.device

    # ------------------------------------------------------------------
    def stop(self) -> None:
        """回收子进程（服务退出时必须调用，否则残留数 GB 孤儿进程）。"""
        with self._lock:
            self._kill_locked()


# 设备加速能力从高到低排序：用于"只降级不升级"判定
_DEVICE_RANK = {"GPU": 3, "NPU": 2, "AUTO": 1, "CPU": 0}