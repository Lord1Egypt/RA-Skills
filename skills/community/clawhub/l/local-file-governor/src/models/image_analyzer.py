"""
CLIP/OCR 图片分析封装 (ImageAnalyzer)

职责：
- 加载 Chinese-CLIP 视觉模型（可选，需 torch）
- 图片分类（UI截图/现场照片/文档截图等）
- 轻量级降级分类（基于图片属性 + 文件名关键词）
- 轻量 OCR 提取图片内文字
- 通过 ModelServer 调度推理
"""

import os
import numpy as np
from typing import Optional, List


class ImageAnalyzer:
    """
    图片分析器

    特性：
    - Chinese-CLIP 图文匹配（可选，需 torch）
    - 轻量级降级分类（基于图片属性 + 文件名关键词）
    - 预定义类别分类
    - 按需加载释放
    """

    def __init__(self, config: dict):
        """
        初始化图片分析器

        Args:
            config: 来自 default_config.yaml 的配置
        """
        self._config = config
        self._model_name = config.get("models", {}).get(
            "image_model", "chinese-clip-vit-base-patch16"
        )
        self._clip_model = None
        self._ocr_model = None

        # 预定义分类 prompt（用于 CLIP）
        self._category_prompts = [
            "UI界面截图",
            "现场取证照片",
            "办公文档截图",
            "活动物料图片",
            "设备实拍图",
            "其他图片",
        ]

        # 文件名关键词 → 分类映射（降级分类使用）
        self._keyword_map = {
            "截图": "UI界面截图",
            "screenshot": "UI界面截图",
            "screen": "UI界面截图",
            "现场": "现场取证照片",
            "取证": "现场取证照片",
            "照片": "现场取证照片",
            "photo": "现场取证照片",
            "文档": "办公文档截图",
            "扫描": "办公文档截图",
            "scan": "办公文档截图",
            "海报": "活动物料图片",
            "物料": "活动物料图片",
            "banner": "活动物料图片",
            "设备": "设备实拍图",
            "机器": "设备实拍图",
            "机房": "设备实拍图",
            "服务器": "设备实拍图",
        }

    def _load_clip(self) -> bool:
        """延迟加载 CLIP 模型"""
        if self._clip_model is not None:
            return True

        try:
            import cn_clip.clip as clip
            import torch
            device = "cpu"
            model, preprocess = clip.load_from_name(self._model_name, device=device)
            self._clip_model = {"model": model, "preprocess": preprocess, "device": device}
            return True
        except (ImportError, Exception):
            return False

    def _load_ocr(self) -> bool:
        """延迟加载 OCR 模型"""
        if self._ocr_model is not None:
            return True

        try:
            from paddleocr import PaddleOCR
            self._ocr_model = PaddleOCR(use_angle_cls=True, lang='ch', show_log=False)
            return True
        except ImportError:
            return False

    def classify(self, image_path: str) -> str:
        """
        分类图片

        两级策略：
        1. 优先使用 Chinese-CLIP（如已安装）
        2. 降级为图片属性 + 文件名关键词分类

        Args:
            image_path: 图片文件路径

        Returns:
            分类标签
        """
        if not os.path.exists(image_path):
            return "其他图片"

        # 第一级：CLIP 模型（精度最高）
        if self._load_clip():
            result = self._classify_clip(image_path)
            if result != "其他图片":
                return result

        # 第二级：降级分类（图片属性 + 文件名关键词）
        return self._classify_lightweight(image_path)

    def _classify_clip(self, image_path: str) -> str:
        """使用 CLIP 模型分类"""
        try:
            import cn_clip.clip as clip
            import torch
            from PIL import Image

            model = self._clip_model["model"]
            preprocess = self._clip_model["preprocess"]
            device = self._clip_model["device"]

            image = preprocess(Image.open(image_path)).unsqueeze(0).to(device)
            text_inputs = clip.tokenize(self._category_prompts).to(device)

            with torch.no_grad():
                image_features = model.encode_image(image)
                text_features = model.encode_text(text_inputs)

            similarity = (image_features @ text_features.T).softmax(dim=-1)
            best_idx = similarity[0].argmax().item()
            confidence = similarity[0][best_idx].item()

            # 置信度阈值
            if confidence > 0.3:
                return self._category_prompts[best_idx]
            return "其他图片"
        except Exception:
            return "其他图片"

    def _classify_lightweight(self, image_path: str) -> str:
        """
        轻量级降级分类

        基于：图片属性（尺寸、宽高比、色彩分布） + 文件名关键词
        """
        # 1. 文件名关键词匹配
        fname = os.path.basename(image_path).lower()
        for keyword, category in self._keyword_map.items():
            if keyword in fname:
                return category

        # 2. 图片属性分析
        try:
            from PIL import Image
            img = Image.open(image_path)
            width, height = img.size
            aspect_ratio = width / max(height, 1)

            # UI截图特征：宽屏比例、高分辨率
            if aspect_ratio > 1.5 and width >= 1280 and height >= 720:
                return "UI界面截图"

            # 文档扫描件特征：纵向、高分辨率
            if aspect_ratio < 0.8 and height >= 2000:
                return "办公文档截图"

            # 手机照片特征：标准4:3或3:4比例
            if 0.7 <= aspect_ratio <= 0.8 or 1.2 <= aspect_ratio <= 1.4:
                return "现场取证照片"

            # 物料/海报特征：竖向或标准比例
            if aspect_ratio < 1.0:
                return "活动物料图片"

            # 默认：根据尺寸判断
            if width * height > 2_000_000:  # 大于200万像素
                return "现场取证照片"

        except Exception:
            pass

        return "其他图片"

    def extract_text(self, image_path: str) -> str:
        """
        OCR 提取图片内文字

        Args:
            image_path: 图片文件路径

        Returns:
            提取的文字内容
        """
        if not os.path.exists(image_path):
            return ""

        if not self._load_ocr():
            return ""

        try:
            result = self._ocr_model.ocr(image_path, cls=True)
            texts = []
            if result and result[0]:
                for line in result[0]:
                    if line[1]:
                        texts.append(line[1][0])
            return " ".join(texts)
        except Exception:
            return ""

    def encode_image(self, image_path: str) -> Optional[np.ndarray]:
        """
        生成图片特征向量（用于向量索引）

        优先使用 CLIP，降级为文件名编码

        Args:
            image_path: 图片路径

        Returns:
            numpy 特征向量或 None
        """
        # CLIP 编码
        if self._load_clip():
            try:
                import cn_clip.clip as clip
                import torch
                from PIL import Image

                model = self._clip_model["model"]
                preprocess = self._clip_model["preprocess"]
                device = self._clip_model["device"]

                image = preprocess(Image.open(image_path)).unsqueeze(0).to(device)

                with torch.no_grad():
                    features = model.encode_image(image)

                return features[0].cpu().numpy().astype(np.float32)
            except Exception:
                pass

        # 降级：基于文件名的文本向量（使用 text_embedder 编码）
        return None

    def unload(self) -> None:
        """释放模型内存"""
        self._clip_model = None
        self._ocr_model = None
