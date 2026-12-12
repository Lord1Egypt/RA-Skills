# -*- coding: utf-8 -*-
"""Kokoro-82M v1.1-zh × OpenVINO 本地语音合成引擎。

替代云端版 tencentcloud-tts Skill：无密钥、无限量、按稀有度映射音色不变。

推理链路：
1. misaki 中文 G2P（纯 Python，文本 -> 音素，支持中英混读）；
2. 音素 -> token ids（vocab.json）；
3. OpenVINO Runtime 直接加载 kokoro-v1.1-zh.onnx 推理
   （设备优先 iGPU/GPU，失败回退 CPU——Intel AI PC 异构算力叙事）；
4. 510 音素上限自动分片，句间插入静音拼接成完整波形。

模型文件（setup_models.py 下载到 models/kokoro/）：
- kokoro-v1.1-zh.onnx   （82M 参数主模型）
- voices-v1.1-zh.bin    （音色 style 向量库，numpy 序列化 dict）
- vocab.json            （音素 -> id 映射，随 Skill 附带）
"""

from __future__ import annotations

import json
import os
import threading
import traceback

import numpy as np

from .chunk import split_phonemes, split_sentences
from .wav import write_wav

_VOCAB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vocab.json")


def _load_vocab() -> dict:
    with open(_VOCAB_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["vocab"] if "vocab" in data else data


def _tokenize(phonemes: str, vocab: dict) -> list[int]:
    ids = []
    for ch in phonemes:
        if ch in vocab:
            ids.append(vocab[ch])
        elif ch.isspace():
            continue
        # 未知音素符号直接跳过（G2P 输出与 vocab 基本对齐）
    if len(ids) < 2:
        ids = [vocab.get(" ", 16)]
    return ids


class KokoroOpenVINOEngine:

    def __init__(self, model_dir: str):
        self.model_dir = model_dir
        self._compiled = None
        self._device = ""
        self._voices = None
        self._vocab = None
        self._g2p = None
        self._input_map = None
        self._lock = threading.Lock()
        self.status = {"status": "idle", "error": ""}

    # ------------------------------------------------------------------
    @property
    def onnx_path(self) -> str:
        return os.path.join(self.model_dir, "kokoro-v1.1-zh.onnx")

    @property
    def voices_path(self) -> str:
        return os.path.join(self.model_dir, "voices-v1.1-zh.bin")

    def ensure_loaded(self):
        if self._compiled is not None:
            return
        with self._lock:
            if self._compiled is not None:
                return
            self.status = {"status": "loading", "error": ""}
            try:
                import openvino as ov

                if not os.path.isfile(self.onnx_path):
                    raise FileNotFoundError(
                        f"Kokoro ONNX 未找到: {self.onnx_path}，请先执行 setup_models.py")

                core = ov.Core()
                model = core.read_model(self.onnx_path)
                # 设备优先级：iGPU(GPU) -> NPU -> CPU
                device = None
                for dev in ("GPU", "NPU", "CPU"):
                    try:
                        self._compiled = core.compile_model(model, dev)
                        device = dev
                        break
                    except Exception:
                        continue
                if self._compiled is None:
                    raise RuntimeError("OpenVINO 无可用推理设备")

                # ONNX 输入名自适应（不同导出版本存在 tokens/ref_s 与 input/style 差异）
                self._input_map = {}
                for inp in self._compiled.inputs:
                    names = {n for n in inp.get_names()}
                    if names & {"tokens", "input", "token"}:
                        self._input_map["tokens"] = inp
                    elif names & {"style", "ref_s", "voice", "speaker"}:
                        self._input_map["style"] = inp
                    elif names & {"speed"}:
                        self._input_map["speed"] = inp
                self._device = device

                # 音色库：优先 .bin（numpy dict）；兼容目录式 .npy
                if os.path.isfile(self.voices_path):
                    self._voices = np.load(self.voices_path, allow_pickle=True).item()
                else:
                    raise FileNotFoundError(
                        f"音色库未找到: {self.voices_path}，请先执行 setup_models.py")

                self._vocab = _load_vocab()

                # misaki 中文 G2P
                try:
                    from misaki.zh import ZhG2p
                except ImportError as e:
                    raise ImportError("请安装中文 G2P: pip install 'misaki[zh]'") from e
                self._g2p = ZhG2p()

                self.status = {"status": "ready", "error": ""}
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                self.status = {"status": "degraded", "error": str(e)}
                raise

    # ------------------------------------------------------------------
    def _voice_vector(self, voice: str) -> np.ndarray:
        if voice in self._voices:
            v = self._voices[voice]
        else:  # 兜底：取第一个音色
            voice = next(iter(self._voices))
            v = self._voices[voice]
        v = np.asarray(v, dtype=np.float32)
        if v.ndim > 2:      # (num_styles, 1, dim) -> (1, dim)
            v = v[0]
        if v.ndim == 1:
            v = v[None, :]
        return v

    def _run_chunk(self, phonemes: str, voice: str, speed: float) -> np.ndarray:
        tokens = np.asarray([_tokenize(phonemes, self._vocab)], dtype=np.int64)
        style = self._voice_vector(voice)

        infer_input = {}
        if "tokens" in self._input_map:
            infer_input[self._input_map["tokens"].get_any_name()] = tokens
        if "style" in self._input_map:
            infer_input[self._input_map["style"].get_any_name()] = style
        if "speed" in self._input_map:
            infer_input[self._input_map["speed"].get_any_name()] = np.array([speed], dtype=np.float32)

        result = self._compiled(infer_input)
        audio = next(iter(result.values()))
        return np.asarray(audio, dtype=np.float32).ravel()

    def synthesize(self, text: str, voice: str, speed: float = 1.0,
                   out_wav: str = "") -> tuple[str, float]:
        """合成语音，写 WAV，返回 (路径, 时长秒)。"""
        self.ensure_loaded()

        # 文本层按句读切分 -> G2P -> 音素层安全切分
        all_audio: list[np.ndarray] = []
        silence = np.zeros(int(0.18 * 24000), dtype=np.float32)  # 句间停顿
        for sent in split_sentences(text):
            phonemes, _ = self._g2p(sent)
            for ph in split_phonemes(phonemes):
                all_audio.append(self._run_chunk(ph, voice, speed))
                all_audio.append(silence.copy())

        if not all_audio:
            raise ValueError("文本为空或 G2P 未产生音素")
        audio = np.concatenate(all_audio[:-1])  # 去掉末尾多余停顿

        os.makedirs(os.path.dirname(out_wav), exist_ok=True)
        duration = write_wav(out_wav, audio)
        return out_wav, duration

    def state(self) -> dict:
        return {
            "status": self.status.get("status", "idle"),
            "device": self._device,
            "model_dir": self.model_dir,
        }
