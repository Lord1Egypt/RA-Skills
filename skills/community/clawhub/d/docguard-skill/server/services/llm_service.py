"""
LLM reasoning service with local/cloud hybrid support.

Default backend: OpenVINO-optimized local LLM (Qwen3 / Qwen2.5 <= 35B).
Fallback: HuggingFace transformers.
Optional cloud backend: any OpenAI-compatible chat endpoint
(e.g. DashScope, DeepSeek, OpenAI).

The service is intentionally resilient: if no model can be loaded and cloud
is disabled, `available` is False and the analysis engine falls back to
deterministic rule-based analysis. The LLM enriches summaries and explanations
but is NOT required for the product to function.

Switching providers:
  - UI / Agent sends `use_cloud=true`.
  - The engine calls `llm.set_provider("cloud")` for that request.
  - Cloud is rejected when `security.local_only=true` or cloud.enabled=false.
  - API keys are read from the environment variable configured in
    `providers.cloud.api_key_env` and are never logged.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from typing import Any, Dict, List, Optional

from server.config import Settings
from server.services.local_model_discovery import (
    DiscoveryResult,
    discover_local_models,
    should_auto_discover,
)
from server.services.security import get_logger, redact_text
from server.services.local_llm_bridge import LocalLLMBridge

logger = get_logger("llm")


class LLMService:
    def __init__(self, settings: Settings):
        self.settings = settings
        cfg = settings.model
        self.name: str = cfg.get("name", "Qwen3-8B")
        self.path: str = cfg.get("path", "")
        self.runtime: str = cfg.get("runtime", "openvino")
        self.device: str = cfg.get("device", "AUTO")
        self.max_new_tokens: int = int(cfg.get("max_new_tokens", 2048))
        self.temperature: float = float(cfg.get("temperature", 0.1))
        self.top_p: float = float(cfg.get("top_p", 0.9))
        self.context_window: int = int(cfg.get("context_window", 32768))

        self._pipe = None
        self._backend = None
        self._openvino_bridge = None
        self.available = False
        self.loaded_name = ""
        self.last_error = ""

        # Provider configuration (local/cloud hybrid) — MUST be set before
        # _load_model(), since backend selection reads providers.local.python.
        self._providers_cfg = settings.raw_config.get("providers", {})
        self._current_provider = "local"
        self._cloud_available = False  # updated below after auto-discovery

        # Auto-discovery: scan local machine for any usable LLM and use the
        # best candidate when model_config.yaml asks for "auto" or leaves
        # the path empty. Result is exposed via list_providers() / info().
        self._discovery: Optional[DiscoveryResult] = None
        self._model_source: str = ""  # "config" | "auto-discover-ir" |
                                     # "auto-discover-gguf" | "fallback"
        if should_auto_discover(self.settings.model):
            try:
                self._discovery = discover_local_models(self.settings.project_root)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Local model discovery failed: %s", exc)
                self._discovery = None
            self._apply_discovery()

        self._cloud_available = self._check_cloud_config()
        self._load_model()

    # ------------------------------------------------------------------
    def stop(self) -> None:
        """回收本地 OpenVINO 子进程（服务退出时调用，防止数 GB 孤儿进程残留）。"""
        bridge = self._openvino_bridge
        if bridge is not None:
            try:
                bridge.stop()
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------------------------
    # Provider management
    # ------------------------------------------------------------------
    def list_providers(self) -> List[Dict[str, Any]]:
        """Return the list of configured providers and availability."""
        local_cfg = self._providers_cfg.get("local", {})
        cloud_cfg = self._providers_cfg.get("cloud", {})
        local_only = self.settings.is_local_only()
        cloud_on = self.settings.cloud_enabled()
        return [
            {
                "id": "local",
                "name": local_cfg.get("display_name", "本地 OpenVINO"),
                "description": local_cfg.get("description", "本地大模型"),
                "enabled": local_cfg.get("enabled", True),
                "available": self.available,
                "active": self._current_provider == "local",
                "model": self.loaded_name or self.name,
                "device": self.device,
                "backend": self._backend,
                "source": self._model_source,  # "config" | "auto-discover-..."
            },
            {
                "id": "cloud",
                "name": cloud_cfg.get("display_name", "云端大模型"),
                "description": cloud_cfg.get("description", "OpenAI 兼容接口"),
                "enabled": cloud_on and not local_only,
                "available": self._cloud_available and not local_only,
                "active": self._current_provider == "cloud",
                "model": cloud_cfg.get("model", ""),
                "endpoint": cloud_cfg.get("endpoint", ""),
                "data_scope": cloud_cfg.get("data_scope", "text_summary"),
            },
        ]

    def set_provider(self, provider_id: str) -> bool:
        """Switch active provider. Returns True if the switch succeeded."""
        provider_id = (provider_id or "local").lower()
        if provider_id == self._current_provider:
            return True

        local_only = self.settings.is_local_only()
        if provider_id == "cloud":
            cloud_cfg = self._providers_cfg.get("cloud", {})
            if local_only:
                logger.warning("Cloud provider rejected: security.local_only=true")
                return False
            if not self.settings.cloud_enabled():
                logger.warning("Cloud provider rejected: providers.cloud.enabled=false")
                return False
            # Re-check the env var on every switch — the API key may have been
            # exported after the service started, and the cached
            # _cloud_available flag from __init__ would otherwise lock the
            # provider permanently disabled for the lifetime of the process.
            if not self._check_cloud_config():
                logger.warning("Cloud provider rejected: missing API key or config")
                self._cloud_available = False
                return False
            self._cloud_available = True
            self._current_provider = "cloud"
            logger.info("Switched LLM provider to cloud (%s)", cloud_cfg.get("model", ""))
            return True

        if provider_id == "local":
            self._current_provider = "local"
            logger.info("Switched LLM provider to local")
            return True

        logger.warning("Unknown provider: %s", provider_id)
        return False

    def current_provider(self) -> str:
        return self._current_provider

    def _check_cloud_config(self) -> bool:
        cloud_cfg = self._providers_cfg.get("cloud", {})
        # 统一走 Settings 的判定：yaml enabled 或演示环境变量 FORCE_ENABLE=1 都算启用。
        if not self.settings.cloud_enabled():
            return False
        endpoint = cloud_cfg.get("endpoint", "").strip()
        model = cloud_cfg.get("model", "").strip()
        api_key_env = cloud_cfg.get("api_key_env", "DOCGUARD_CLOUD_API_KEY")
        api_key = os.environ.get(api_key_env, "").strip()
        return bool(endpoint and model and api_key)

    # ------------------------------------------------------------------
    # Auto-discovery → inject model.path / providers.cloud
    # ------------------------------------------------------------------
    def _apply_discovery(self) -> None:
        """Mutate self.path and self._providers_cfg.cloud based on discovery.

        Priority:
          1. OpenVINO IR (real local CPU/GPU/NPU inference via GenAI);
          2. GGUF + reachable llama-server (routed through providers.cloud);
          3. fall through → user-configured fallback or rule engine.
        """
        if self._discovery is None:
            self._model_source = "config"
            return

        d = self._discovery

        # (1) OpenVINO IR wins — gives the strongest privacy story.
        if d.preferred_ir:
            self.path = d.preferred_ir
            self.name = Path(self.path).name
            self._model_source = "auto-discover-ir"
            logger.info("Auto-discover: using OpenVINO IR %s", self.path)
            return

        # (2) GGUF + llama-server → inject into providers.cloud.
        # 注意：只填充空字段（endpoint/model/display_name），【不】把 cloud.enabled
        # 翻成 true —— 该开关只由用户在 yaml 里显式打开，或用演示环境变量
        # DOCGUARD_CLOUD_FORCE_ENABLE=1（见 Settings.cloud_enabled）。这样跨机分发时，
        # 对方机器即使 8888/8000 端口恰好有别的 OpenAI 兼容服务也不会自动外发。
        if d.preferred_gguf and d.preferred_gguf.server_reachable:
            g = d.preferred_gguf
            cloud = self._providers_cfg.setdefault("cloud", {})
            # Only fill blank slots; respect explicit user overrides.
            if not cloud.get("endpoint"):
                cloud["endpoint"] = g.server_endpoint
            if not cloud.get("model"):
                cloud["model"] = g.file_path
            if not cloud.get("display_name"):
                cloud["display_name"] = f"本机 llama-server ({g.name})"
            if not cloud.get("description"):
                cloud["description"] = (
                    f"OpenAI 兼容接口，自动发现于 {g.server_endpoint}"
                )
            cloud.setdefault("api_key_env", "DOCGUARD_CLOUD_API_KEY")
            cloud.setdefault("data_scope", "text_summary")
            self._model_source = "auto-discover-gguf"
            logger.info(
                "Auto-discover: filled cloud channel endpoint=%s model=%s "
                "(enabled=%s, effective=%s)",
                g.server_endpoint, g.file_path,
                cloud.get("enabled", False),
                self.settings.cloud_enabled(),
            )
            return

        self._model_source = "fallback"
        if d.warnings:
            for w in d.warnings:
                logger.info("Discovery note: %s", w)

    # ------------------------------------------------------------------
    # Local model loading
    # ------------------------------------------------------------------
    def _load_model(self) -> None:
        """Resolve candidate model dirs, then try backends in priority order.

        Priority: OpenVINO GenAI (subprocess, uses the prepared runtime) ->
        optimum-intel OpenVINO -> transformers. The first that succeeds wins.
        If none loads, the engine falls back to deterministic rule analysis.

        Each candidate carries its own device: the primary uses the configured
        device; the fallback respects ``fallback.device`` (e.g. CPU) when
        declared, otherwise inherits the primary device. This guarantees the
        intent "主模型 AUTO、fallback 锁 CPU" is honored instead of every
        candidate silently sharing ``self.device``.
        """
        candidates: List[Tuple[Optional[Path], str]] = []
        primary = self.settings.resolve_model_path(self.path) if self.path else None
        if primary:
            candidates.append((primary, self.device))
        fb = self.settings.model.get("fallback", {})
        fb_path = fb.get("path", "")
        if fb_path:
            fb_resolved = self.settings.resolve_model_path(fb_path)
            if fb_resolved not in [c[0] for c in candidates]:
                # fallback 显式声明了 device（如 CPU）就尊重它；否则跟随主设备。
                fb_dev = (fb.get("device") or "").strip().upper() or self.device
                candidates.append((fb_resolved, fb_dev))

        # 1) OpenVINO GenAI via the prepared runtime (real local INT4 inference)
        for c, dev in candidates:
            if c and getattr(c, "exists", lambda: False)() and self._try_openvino_genai_subprocess(str(c), device=dev):
                return

        # 2) optimum-intel OpenVINO pipeline (needs optimum + transformers)
        for c, dev in candidates:
            if c and getattr(c, "exists", lambda: False)() and self._try_openvino(c, device=dev):
                return

        # 3) HuggingFace model id (will attempt download; not expected offline)
        if self._try_openvino(self.name):
            return
        if self._try_transformers(self.name):
            return

        logger.warning(
            "No local LLM could be loaded. Rule-based analysis will be used. "
            "Convert a model with scripts/convert_model.py or point providers.local.python "
            "to a Python that has openvino-genai installed."
        )
        self.available = False

    def _try_openvino_genai_subprocess(self, model_dir: str, device: Optional[str] = None) -> bool:
        """Use the OpenVINO GenAI runtime prepared in another Python env.

        The host DocGuard venv may not have openvino-genai; instead we spawn a
        subprocess running openvino_gen_server.py under a Python that does, and
        communicate via a JSONL line protocol. This keeps the model 100% local.

        ``device`` is the device declared for THIS candidate (primary or
        fallback). When omitted it falls back to ``self.device``.

        Fallback chain:
            device: AUTO  → 候选链 (GPU, CPU)，GPU 加载失败自动重试 CPU；
            device: GPU   → 候选链 (GPU, CPU)，同上；
            device: CPU   → 候选链 (CPU,)，只降级不升级，绝不"自作主张"用 GPU；
            device: NPU   → 候选链 (NPU, CPU)。

        start_timeout 自动按设备等级调整：
            含 GPU/NPU → 900s（首次编译可能数分钟）；
            仅 CPU     → 180s（默认）；用户可在 model_config.yaml 显式覆盖。
        """
        device = (device or self.device or "CPU").strip().upper()
        local_cfg = self._providers_cfg.get("local", {})
        # Env var overrides the shipped config so operators can point to a
        # different openvino-genai runtime without editing model_config.yaml.
        # Falls back to the configured python when the env var is unset/empty.
        env_python = os.environ.get("DOCGUARD_OPENVINO_PYTHON", "").strip()
        cfg_python = local_cfg.get("python", "").strip()
        python_exe = env_python or cfg_python
        if not python_exe or not os.path.isfile(python_exe):
            logger.info("OpenVINO GenAI backend skipped: providers.local.python not set/invalid")
            return False
        if not os.path.isdir(model_dir):
            logger.warning("OpenVINO GenAI backend skipped: model dir missing %s", model_dir)
            return False

        # Validate the runtime can import openvino_genai (no weight load yet)
        try:
            probe = subprocess.run(
                [python_exe, "-c", "import openvino_genai, sys; print(openvino_genai.__version__)"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
            )
            if probe.returncode != 0:
                logger.warning("openvino_genai import failed in %s: %s", python_exe, probe.stderr.strip())
                return False
            ov_ver = probe.stdout.strip()
        except Exception as exc:  # noqa: BLE001
            logger.warning("python probe failed: %s", exc)
            return False

        # 设备候选链：AUTO 默认展开成 (GPU, CPU)；显式 CPU 只走 CPU
        candidates = self._resolve_device_candidates(device)

        # start_timeout 按设备等级自动放大（GPU 首次编译要数分钟）
        cfg_timeout = int(local_cfg.get("start_timeout", 0))
        if cfg_timeout > 0:
            start_timeout = cfg_timeout
        else:
            has_accel = any(d in {"GPU", "NPU"} for d in candidates)
            start_timeout = 900 if has_accel else 180

        cfg_gen_timeout = int(local_cfg.get("gen_timeout", 0))
        gen_timeout = cfg_gen_timeout if cfg_gen_timeout > 0 else 300

        server_script = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "openvino_gen_server.py"
        )

        # 沿候选链逐个试，失败换下一个 device
        last_err = ""
        for dev in candidates:
            logger.info("OpenVINO GenAI: trying device=%s (start_timeout=%ds)", dev, start_timeout)
            bridge = LocalLLMBridge(
                python_exe=python_exe,
                server_script=server_script,
                model_dir=model_dir,
                device=dev,
                candidate_devices=(dev,),  # 桥接内已按"只降级不升级"再次过滤
                start_timeout=start_timeout,
                gen_timeout=gen_timeout,
                context_window=self.context_window,
            )
            if bridge.ensure_started():
                self._openvino_bridge = bridge
                self._backend = "openvino-genai"
                self.available = True
                self.loaded_name = os.path.basename(model_dir)
                # 把实际生效的设备回写到 self.device，便于后续 query/报告
                self.device = bridge.current_device or dev
                logger.info(
                    "Local LLM backend = openvino-genai (%s) | runtime %s | model %s | device %s",
                    python_exe, ov_ver, model_dir, self.device,
                )
                return True
            last_err = bridge.last_error
            logger.warning("OpenVINO GenAI device=%s failed: %s", dev, last_err)

        logger.error(
            "OpenVINO GenAI: all candidate devices failed for model=%s | last=%s",
            model_dir, last_err,
        )
        self.last_error = last_err  # 暴露给上层
        return False

    # ------------------------------------------------------------------
    @staticmethod
    def _resolve_device_candidates(device: str) -> tuple:
        """把声明的 device 解析成实际尝试的候选链。

        设计原则：
          - AUTO / GPU / NPU: 加速设备打头，失败用 CPU 兜底；
          - CPU: 只用 CPU，绝不"自作主张"升 GPU（避免用户意图被违背）。
        """
        d = (device or "CPU").upper()
        if d == "AUTO":
            return ("GPU", "CPU")
        if d == "GPU":
            return ("GPU", "CPU")
        if d == "NPU":
            return ("NPU", "CPU")
        return (d,)

    def _try_openvino(self, source: Any, device: Optional[str] = None) -> bool:
        """Try loading via optimum-intel OpenVINO pipeline."""
        try:
            from optimum.intel.openvino import OVModelForCausalLM  # type: ignore
            from transformers import AutoTokenizer

            source_str = str(source)
            dev = (device or self.device or "CPU").strip().upper()
            logger.info("Loading LLM via OpenVINO: %s (device=%s)", source_str, dev)
            tokenizer = AutoTokenizer.from_pretrained(source_str, trust_remote_code=True)
            model = OVModelForCausalLM.from_pretrained(
                source_str,
                device=dev,
                trust_remote_code=True,
            )
            from transformers import pipeline as hf_pipeline

            self._pipe = hf_pipeline(
                "text-generation",
                model=model,
                tokenizer=tokenizer,
                max_new_tokens=self.max_new_tokens,
                temperature=max(self.temperature, 1e-3),
                top_p=self.top_p,
                do_sample=self.temperature > 0,
                repetition_penalty=1.05,
                device=-1,  # OV handles device itself
            )
            self._backend = "openvino"
            self.available = True
            self.loaded_name = source_str
            logger.info("LLM loaded via OpenVINO: %s", source_str)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("OpenVINO load failed for %s: %s", source, exc)
            return False

    def _try_transformers(self, model_id: str) -> bool:
        try:
            from transformers import pipeline as hf_pipeline  # type: ignore

            logger.info("Loading LLM via transformers: %s", model_id)
            self._pipe = hf_pipeline(
                "text-generation",
                model=model_id,
                max_new_tokens=self.max_new_tokens,
                temperature=max(self.temperature, 1e-3),
                top_p=self.top_p,
                do_sample=self.temperature > 0,
                repetition_penalty=1.05,
                trust_remote_code=True,
            )
            self._backend = "transformers"
            self.available = True
            self.loaded_name = model_id
            logger.info("LLM loaded via transformers: %s", model_id)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("Transformers load failed for %s: %s", model_id, exc)
            return False

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_new_tokens: Optional[int] = None,
    ) -> str:
        if self._current_provider == "cloud":
            return self._generate_cloud(prompt, system=system, max_new_tokens=max_new_tokens)
        return self._generate_local(prompt, system=system, max_new_tokens=max_new_tokens)

    def _generate_local(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_new_tokens: Optional[int] = None,
    ) -> str:
        if not self.available:
            return ""
        # Route real local OpenVINO GenAI inference through the subprocess bridge.
        if self._backend == "openvino-genai" and self._openvino_bridge is not None:
            text = self._openvino_bridge.generate(
                user=prompt,
                system=system,
                max_new_tokens=int(max_new_tokens or self.max_new_tokens),
            )
            return text.strip() if text else ""
        if self._pipe is None:
            return ""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        # Apply chat template when available (Qwen models use ChatML).
        tokenizer = getattr(self._pipe, "tokenizer", None)
        try:
            if tokenizer is not None and hasattr(tokenizer, "apply_chat_template"):
                input_text = tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
            else:
                input_text = self._fallback_format(messages)
        except Exception:  # noqa: BLE001
            input_text = self._fallback_format(messages)

        try:
            output = self._pipe(
                input_text,
                max_new_tokens=max_new_tokens or self.max_new_tokens,
                return_full_text=False,
            )
            text = output[0]["generated_text"] if isinstance(output, list) else str(output)
            return text.strip()
        except Exception as exc:  # noqa: BLE001
            logger.error("LLM generation failed: %s", redact_text(str(exc)))
            return ""

    def _generate_cloud(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_new_tokens: Optional[int] = None,
    ) -> str:
        """Call an OpenAI-compatible chat endpoint."""
        cloud_cfg = self._providers_cfg.get("cloud", {})
        endpoint = cloud_cfg.get("endpoint", "").rstrip("/")
        model = cloud_cfg.get("model", "")
        api_key_env = cloud_cfg.get("api_key_env", "DOCGUARD_CLOUD_API_KEY")
        api_key = os.environ.get(api_key_env, "").strip()
        timeout = int(cloud_cfg.get("timeout", 60))
        max_tokens = int(max_new_tokens or cloud_cfg.get("max_tokens", 2048))
        temperature = float(cloud_cfg.get("temperature", 0.1))
        top_p = float(cloud_cfg.get("top_p", 0.9))

        if not endpoint or not model or not api_key:
            logger.error("Cloud provider not configured correctly")
            return ""

        try:
            import requests
        except ImportError as exc:
            logger.error("Cloud provider requires 'requests': %s", exc)
            return ""

        # 数据安全：向云端发送前对文本做 PII 脱敏（身份证/手机号/银行卡/邮箱等），
        # 原始文件字节永不出机，仅脱敏后的文本摘要/片段外发。
        prompt = redact_text(prompt)
        if system:
            system = redact_text(system)

        url = f"{endpoint}/chat/completions"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "stream": False,
        }
        # 后端专属附加字段（可选）。默认不发送，避免影响标准 OpenAI 服务。
        # 例：llama.cpp 需 {"chat_template_kwargs": {"enable_thinking": false}} 关闭思考模式。
        extras = cloud_cfg.get("request_extras")
        if isinstance(extras, dict) and extras:
            payload.update(extras)
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        try:
            logger.info("Calling cloud LLM: %s model=%s", endpoint, model)
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices", [])
            if choices and "message" in choices[0]:
                msg = choices[0]["message"]
                content = (msg.get("content") or "").strip()
                if not content:
                    # 推理型模型（如 Qwen3）在 token 耗尽时可能只输出 reasoning_content
                    content = (msg.get("reasoning_content") or "").strip()
                return content
            return ""
        except Exception as exc:  # noqa: BLE001
            logger.error("Cloud LLM call failed: %s", redact_text(str(exc)))
            return ""

    @staticmethod
    def _fallback_format(messages: List[Dict[str, str]]) -> str:
        parts = []
        for m in messages:
            role = m["role"]
            if role == "system":
                parts.append(f"<|im_start|>system\n{m['content']}<|im_end|>")
            elif role == "user":
                parts.append(f"<|im_start|>user\n{m['content']}<|im_end|>")
            parts.append("<|im_start|>assistant\n")
        return "\n".join(parts)

    # ------------------------------------------------------------------
    # Structured helpers
    # ------------------------------------------------------------------
    def generate_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_new_tokens: Optional[int] = None,
    ) -> Optional[Any]:
        """Generate and parse a JSON object/array. Returns None on failure."""
        text = self.generate(prompt, system=system, max_new_tokens=max_new_tokens)
        if not text:
            return None
        return self._extract_json(text)

    @classmethod
    def _extract_json(cls, text: str) -> Optional[Any]:
        # Strip <|im_end|> style tags and code fences.
        text = re.sub(r"<\|im_end\|>", "", text)
        fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
        if fence:
            text = fence.group(1)
        # Find first {...} or [...].
        for opener, closer in (("{", "}"), ("[", "]")):
            start = text.find(opener)
            end = text.rfind(closer)
            if start != -1 and end != -1 and end > start:
                candidate = text[start : end + 1]
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    # 输出可能被 max_new_tokens 截断，尝试抢救已完整的部分
                    repaired = cls._repair_truncated(candidate)
                    if repaired is not None:
                        return repaired
                    continue
        return None

    @classmethod
    def _repair_truncated(cls, text: str) -> Optional[Any]:
        """Best-effort salvage of JSON cut off by the token limit.

        扫描时跟踪字符串与转义，记录「最后一个完整元素结束」的位置，
        然后补齐未闭合的括号。无法抢救时返回 None。
        """
        stack: List[str] = []
        in_str = False
        esc = False
        last_safe = -1
        for i, ch in enumerate(text):
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
                continue
            if ch in "{[":
                stack.append(ch)
            elif ch in "}]":
                if not stack:
                    continue
                stack.pop()
                # 回到「容器层」说明刚结束一个完整元素
                if len(stack) <= 2:
                    last_safe = i
        if last_safe <= 0 or not stack:
            return None
        head = text[: last_safe + 1].rstrip()
        if head.endswith(","):
            head = head[:-1]
        closers = "".join("}" if c == "{" else "]" for c in reversed(stack))
        try:
            return json.loads(head + closers)
        except json.JSONDecodeError:
            return None

    # ------------------------------------------------------------------
    # Info
    # ------------------------------------------------------------------
    def info(self) -> Dict[str, Any]:
        return {
            "available": self.available or self._current_provider == "cloud",
            "loaded_name": self.loaded_name,
            "configured_name": self.name,
            "backend": self._backend if self._current_provider == "local" else "cloud",
            "device": self.device if self._current_provider == "local" else "cloud",
            "runtime": self.runtime if self._current_provider == "local" else "openai-compatible",
            "provider": self._current_provider,
            "source": self._model_source,
            "cloud_available": self._cloud_available,
            "cloud_enabled": self.settings.cloud_enabled(),
            "local_only": self.settings.is_local_only(),
            "discovery": self._discovery.to_dict() if self._discovery else None,
        }
