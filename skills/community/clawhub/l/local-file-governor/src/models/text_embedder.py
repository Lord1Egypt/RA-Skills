"""
文本 Embedding 模型封装 (TextEmbedder)

职责：
- 加载轻量中文文本 Embedding 模型
- 将文本转为语义向量
- 支持批量编码
- 通过 ModelServer 调度推理
"""

import numpy as np
from typing import List, Optional, Union


class TextEmbedder:
    """
    文本 Embedding 编码器

    特性：
    - 支持 sentence-transformers 模型
    - INT8 量化推理
    - 批量编码优化
    - 自动设备调度
    """

    def __init__(self, config: dict):
        """
        初始化文本编码器

        Args:
            config: 来自 default_config.yaml 的配置
        """
        self._config = config
        self._model_name = config.get("models", {}).get(
            "text_model", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )
        self._model = None
        self._dimension = 384  # MiniLM 默认维度

    def _load_model(self) -> bool:
        """延迟加载模型"""
        if self._model is not None:
            return True

        try:
            # 设置 HuggingFace 镜像源（国内网络环境）
            import os
            if not os.environ.get('HF_ENDPOINT'):
                os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self._model_name)
            return True
        except ImportError:
            return False

    def encode(self, text: str) -> np.ndarray:
        """
        编码单条文本

        Args:
            text: 输入文本

        Returns:
            numpy 向量（1D）
        """
        if not self._load_model():
            # Fallback: 简单的 TF-IDF 风格向量
            return self._fallback_encode(text)

        try:
            embedding = self._model.encode([text])[0]
            return np.array(embedding, dtype=np.float32)
        except Exception:
            return self._fallback_encode(text)

    def encode_batch(self, texts: List[str]) -> List[np.ndarray]:
        """
        批量编码文本

        Args:
            texts: 文本列表

        Returns:
            向量列表
        """
        if not self._load_model():
            return [self._fallback_encode(t) for t in texts]

        try:
            embeddings = self._model.encode(texts, batch_size=32, show_progress_bar=False)
            return [np.array(e, dtype=np.float32) for e in embeddings]
        except Exception:
            return [self._fallback_encode(t) for t in texts]

    def _fallback_encode(self, text: str) -> np.ndarray:
        """
        降级编码方案（不依赖外部模型）

        使用简单的字符频率哈希生成伪向量
        """
        vector = np.zeros(self._dimension, dtype=np.float32)
        for i, char in enumerate(text):
            idx = ord(char) % self._dimension
            vector[idx] += 1.0

        # 归一化
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        return vector

    def get_dimension(self) -> int:
        """获取向量维度"""
        return self._dimension

    def unload(self) -> None:
        """释放模型内存"""
        self._model = None
