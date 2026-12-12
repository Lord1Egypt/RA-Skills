"""
AI 智能文件归档引擎 (AIArchiver)

职责：
- 成套项目自动识别与目录保护
- 零散文件语义自动分类归档
- 二进制重复文件智能识别与备份
- 分级处理策略（文本优先，视觉按需）
- 异步分片预处理，不阻塞办公
"""

import os
import hashlib
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, field
from collections import defaultdict

from src.core.security_guard import SecurityGuard, ValidationResult, Operation
from src.core.file_lock_detector import FileLockDetector


@dataclass
class ClassificationResult:
    """分类结果"""
    doc_count: int = 0
    image_count: int = 0
    protected_projects: List[str] = field(default_factory=list)
    doc_classifications: Dict[str, List[str]] = field(default_factory=dict)  # category -> [file_paths]
    image_classifications: Dict[str, List[str]] = field(default_factory=dict)
    total_size_bytes: int = 0


@dataclass
class DuplicateGroup:
    """重复文件组"""
    hash_value: str
    files: List[str]  # 文件路径列表（按修改时间降序，第一个为最新）
    keep_file: str    # 保留的文件（最新）
    remove_files: List[str]  # 待备份的老旧重复文件
    file_size: int = 0


@dataclass
class ArchiveResult:
    """归档执行结果"""
    archived_count: int = 0
    duplicate_backup_count: int = 0
    skipped_count: int = 0
    archive_path: str = ""
    errors: List[str] = field(default_factory=list)


class AIArchiver:
    """
    AI 智能文件归档引擎

    特性：
    - 轻量文本 Embedding 分类（覆盖 80% 场景）
    - CLIP/OCR 视觉分析（仅对无意义命名文件）
    - 成套项目目录自动识别保护
    - 二进制哈希重复检测
    - 异步分片，全程不阻塞
    """

    # 文档类型后缀
    DOC_EXTENSIONS = {'.doc', '.docx', '.pdf', '.xls', '.xlsx', '.ppt', '.pptx',
                      '.txt', '.csv', '.rtf', '.odt', '.wps'}
    # 图片类型后缀
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp', '.tiff', '.svg'}

    def __init__(self, config: dict, guard: SecurityGuard):
        """
        初始化 AI 归档引擎

        Args:
            config: 来自 default_config.yaml 的配置
            guard: 安全防护拦截层
        """
        self._config = config
        self._guard = guard
        self._lock_detector = FileLockDetector()
        self._doc_categories = config.get("doc_categories", [])
        self._image_categories = config.get("image_categories", [])

        # 项目目录特征关键词
        self._project_keywords = [
            "项目", "工程", "project", "workspace", "src",
            "台账", "审计", "评审", "需求", "设计文档",
            ".git", ".svn", "node_modules", "venv",
        ]

        # 模型客户端（延迟初始化）
        self._text_embedder = None
        self._image_analyzer = None
        self._category_vectors = []  # 分类描述向量缓存

    def scan_and_classify(self, partitions: list,
                          progress_callback: Optional[Callable] = None) -> ClassificationResult:
        """
        扫描并分类文件（预处理阶段，不修改文件）

        Args:
            partitions: 可扫描分区列表
            progress_callback: 进度回调

        Returns:
            ClassificationResult 分类结果
        """
        result = ClassificationResult()
        all_files = []

        # 阶段1：遍历收集文件
        for partition in partitions:
            drive = partition.drive_letter if hasattr(partition, 'drive_letter') else str(partition)
            scan_roots = self._guard.get_scan_roots(drive.rstrip(":"))

            for root_dir in scan_roots:
                if os.path.isdir(root_dir):
                    self._collect_files(root_dir, all_files, result)

        if progress_callback:
            progress_callback(50.0)

        # 阶段2：分类
        for file_path, ext in all_files:
            if ext in self.DOC_EXTENSIONS:
                category = self._classify_document(file_path)
                if category not in result.doc_classifications:
                    result.doc_classifications[category] = []
                result.doc_classifications[category].append(file_path)
                result.doc_count += 1
            elif ext in self.IMAGE_EXTENSIONS:
                category = self._classify_image(file_path)
                if category not in result.image_classifications:
                    result.image_classifications[category] = []
                result.image_classifications[category].append(file_path)
                result.image_count += 1

        if progress_callback:
            progress_callback(100.0)

        return result

    def _collect_files(self, directory: str, file_list: list,
                       result: ClassificationResult) -> None:
        """递归收集文件"""
        try:
            for root, dirs, files in os.walk(directory):
                if self._guard.is_system_path(root):
                    dirs.clear()
                    continue

                # 检测是否为成套项目目录
                if self._is_project_directory(root, dirs, files):
                    result.protected_projects.append(root)
                    self._guard.add_protected_project_dir(root)
                    dirs.clear()
                    continue

                dirs[:] = [d for d in dirs if not d.startswith('.') and
                           not self._guard.is_system_path(os.path.join(root, d))]

                for filename in files:
                    file_path = os.path.join(root, filename)
                    ext = os.path.splitext(filename)[1].lower()
                    if ext in self.DOC_EXTENSIONS or ext in self.IMAGE_EXTENSIONS:
                        try:
                            size = os.path.getsize(file_path)
                            result.total_size_bytes += size
                            file_list.append((file_path, ext))
                        except OSError:
                            pass
        except PermissionError:
            pass

    def _is_project_directory(self, root: str, dirs: list, files: list) -> bool:
        """判断是否为成套项目目录"""
        root_lower = root.lower()
        dir_names = [d.lower() for d in dirs]
        file_names = [f.lower() for f in files]

        # 强信号：包含版本控制目录
        if any(d in dir_names for d in ['.git', '.svn', '.hg']):
            return True

        # 强信号：包含典型项目结构
        project_markers = ['package.json', 'requirements.txt', 'setup.py',
                          'pom.xml', 'build.gradle', 'cargo.toml', 'go.mod']
        if any(f in file_names for f in project_markers):
            return True

        # 弱信号：目录名包含项目关键词
        root_name = os.path.basename(root_lower)
        if any(kw in root_name for kw in self._project_keywords[:6]):
            # 需要额外验证：子目录数量 > 3 或文件数量 > 10
            if len(dirs) >= 3 or len(files) >= 10:
                return True

        return False

    def _semantic_classify_document(self, file_path: str) -> str:
        """
        语义分类文档（使用 TextEmbedder 对文件名进行语义匹配）

        当关键词匹配失败时，使用轻量 Embedding 模型计算文件名向量，
        与各分类描述向量计算余弦相似度，选择最高匹配类别。

        Args:
            file_path: 文件路径

        Returns:
            分类标签
        """
        if self._text_embedder is None:
            try:
                from src.models.text_embedder import TextEmbedder
                self._text_embedder = TextEmbedder(self._config)
            except Exception:
                return "其他文档"

        filename = os.path.basename(file_path)
        name_no_ext = os.path.splitext(filename)[0]

        # 如果文件名太短或无意义，尝试读取文件内容前几行
        if len(name_no_ext) < 4:
            from src.utils.file_ops import read_text_preview
            preview = read_text_preview(file_path, max_chars=200)
            if preview:
                name_no_ext = preview[:100]

        try:
            import numpy as np
            # 编码文件名
            file_vector = self._text_embedder.encode(name_no_ext)

            # 构建分类描述向量（延迟缓存）
            if not self._category_vectors:
                category_descriptions = [
                    "等保资料 安全评估 信息安全等级保护",
                    "会议纪要 会议记录 讨论决议",
                    "财务报表 预算 收支 账目",
                    "产品PRD 需求文档 产品规划",
                    "测试报告 测试用例 质量检验",
                    "市场文案 推广方案 营销策划",
                    "人事档案 简历 员工资料",
                    "合同协议 商务合同 服务协议",
                    "培训资料 学习课件 培训记录",
                    "其他文档 通用文件",
                ]
                self._category_vectors = self._text_embedder.encode_batch(category_descriptions)

            # 计算余弦相似度
            best_score = -1
            best_category = "其他文档"
            for i, cat_vec in enumerate(self._category_vectors):
                norm_a = np.linalg.norm(file_vector)
                norm_b = np.linalg.norm(cat_vec)
                if norm_a > 0 and norm_b > 0:
                    score = np.dot(file_vector, cat_vec) / (norm_a * norm_b)
                    if score > best_score:
                        best_score = score
                        best_category = self._doc_categories[i] if i < len(self._doc_categories) else "其他文档"

            # 相似度阈值过滤
            if best_score > 0.3:
                return best_category
        except Exception:
            pass

        return "其他文档"

    def _classify_document(self, file_path: str) -> str:
        """
        分类文档（两级策略：关键词优先，语义兜底）

        第一优先级：基于文件名+路径的关键词匹配（零算力消耗）
        第二优先级：关键词未命中时，使用 TextEmbedder 语义分类

        Args:
            file_path: 文件路径

        Returns:
            分类标签
        """
        # 第一级：关键词快速匹配
        keyword_result = self._keyword_classify(file_path)
        if keyword_result != "其他文档":
            return keyword_result

        # 第二级：语义分类（需 AI 算力）
        return self._semantic_classify_document(file_path)

    def _keyword_classify(self, file_path: str) -> str:
        """基于关键词的轻量分类"""
        path_lower = file_path.lower()

        keyword_map = {
            "等保": "等保资料",
            "安全评估": "等保资料",
            "会议": "会议纪要",
            "纪要": "会议纪要",
            "财务": "财务报表",
            "报表": "财务报表",
            "预算": "财务报表",
            "prd": "产品PRD",
            "需求": "产品PRD",
            "测试": "测试报告",
            "报告": "测试报告",
            "市场": "市场文案",
            "推广": "市场文案",
            "简历": "人事档案",
            "合同": "合同协议",
            "协议": "合同协议",
            "培训": "培训资料",
        }

        for keyword, category in keyword_map.items():
            if keyword in path_lower:
                return category

        return "其他文档"

    def _classify_image(self, file_path: str) -> str:
        """
        分类图片（优先文件名，按需使用视觉模型）

        Args:
            file_path: 图片路径

        Returns:
            分类标签
        """
        filename = os.path.basename(file_path).lower()

        # 有意义命名：直接分类
        keyword_map = {
            "screenshot": "UI界面截图",
            "截图": "UI界面截图",
            "ui": "UI界面截图",
            "interface": "UI界面截图",
            "现场": "现场取证照片",
            "取证": "现场取证照片",
            "活动": "活动物料图片",
            "物料": "活动物料图片",
            "设备": "设备实拍图",
        }

        for keyword, category in keyword_map.items():
            if keyword in filename:
                return category

        # 无意义命名（如 微信图片_xxx、IMG_xxx）：需要视觉分析
        # 此处为框架占位，实际实现时调用 image_analyzer
        if self._is_meaningless_name(filename):
            return self._analyze_image_visual(file_path)

        return "其他图片"

    def _is_meaningless_name(self, filename: str) -> bool:
        """判断文件名是否为无意义命名"""
        meaningless_patterns = [
            "微信图片", "weixin", "wx_camera",
            "img_", "image", "photo_",
            "screenshot_", "截屏",
            "clip", "paste",
        ]
        name_lower = filename.lower()
        return any(p in name_lower for p in meaningless_patterns)

    def _analyze_image_visual(self, file_path: str) -> str:
        """使用视觉模型分析图片（延迟加载）"""
        try:
            from src.models.image_analyzer import ImageAnalyzer
            if not hasattr(self, '_image_analyzer') or self._image_analyzer is None:
                self._image_analyzer = ImageAnalyzer(self._config)
            return self._image_analyzer.classify(file_path)
        except Exception:
            return "其他图片"

    def detect_duplicates(self, partitions: list,
                          progress_callback: Optional[Callable] = None) -> List[DuplicateGroup]:
        """
        检测二进制重复文件

        Args:
            partitions: 可扫描分区列表
            progress_callback: 进度回调

        Returns:
            重复文件组列表
        """
        hash_map: Dict[str, List[tuple]] = defaultdict(list)  # hash -> [(path, mtime)]

        for partition in partitions:
            drive = partition.drive_letter if hasattr(partition, 'drive_letter') else str(partition)
            scan_roots = self._guard.get_scan_roots(drive.rstrip(":"))

            for root_dir in scan_roots:
                if os.path.isdir(root_dir):
                    self._compute_hashes(root_dir, hash_map)

        # 筛选重复组
        duplicates = []
        for hash_val, file_entries in hash_map.items():
            if len(file_entries) > 1:
                # 按修改时间降序排列
                file_entries.sort(key=lambda x: x[1], reverse=True)
                paths = [f[0] for f in file_entries]
                try:
                    file_size = os.path.getsize(paths[0])
                except OSError:
                    file_size = 0

                duplicates.append(DuplicateGroup(
                    hash_value=hash_val,
                    files=paths,
                    keep_file=paths[0],  # 保留最新
                    remove_files=paths[1:],  # 备份旧的
                    file_size=file_size
                ))

        if progress_callback:
            progress_callback(100.0)

        return duplicates

    def _compute_hashes(self, directory: str, hash_map: dict) -> None:
        """计算文件哈希值"""
        try:
            for root, dirs, files in os.walk(directory):
                if self._guard.is_system_path(root):
                    dirs.clear()
                    continue

                dirs[:] = [d for d in dirs if not d.startswith('.')]

                for filename in files:
                    file_path = os.path.join(root, filename)
                    try:
                        stat = os.stat(file_path)
                        mtime = stat.st_mtime
                        file_hash = self._quick_hash(file_path)
                        if file_hash:
                            hash_map[file_hash].append((file_path, mtime))
                    except (PermissionError, OSError):
                        continue
        except PermissionError:
            pass

    def _quick_hash(self, file_path: str) -> Optional[str]:
        """
        快速计算文件哈希（先比较大小，再计算内容）

        策略：读取首尾各 4KB + 文件大小作为快速指纹
        """
        try:
            size = os.path.getsize(file_path)
            if size == 0:
                return None

            hasher = hashlib.md5()
            with open(file_path, 'rb') as f:
                # 读取前 4KB
                hasher.update(f.read(4096))
                # 如果文件较大，跳到末尾读取 4KB
                if size > 8192:
                    f.seek(-4096, 2)
                    hasher.update(f.read(4096))
            # 加入文件大小作为额外标识
            hasher.update(str(size).encode())
            return hasher.hexdigest()
        except (PermissionError, OSError):
            return None

    def execute_archive(self, classification: ClassificationResult,
                        duplicates: List[DuplicateGroup],
                        archive_drive: str) -> ArchiveResult:
        """
        执行归档操作（变更阶段）

        Args:
            classification: 分类结果
            duplicates: 重复文件组
            archive_drive: 归档盘

        Returns:
            ArchiveResult 归档结果
        """
        result = ArchiveResult()
        archive_root = os.path.join(
            archive_drive.rstrip("\\") + "\\",
            self._config.get("archive", {}).get("root_dir_name", "本地AI归档库")
        )
        doc_dir = os.path.join(archive_root, self._config.get("archive", {}).get("doc_subdir", "语义文档集"))
        dup_dir = os.path.join(archive_root, "DuplicateRecycle")

        os.makedirs(doc_dir, exist_ok=True)
        os.makedirs(dup_dir, exist_ok=True)
        result.archive_path = archive_root

        # 归档文档
        for category, files in classification.doc_classifications.items():
            cat_dir = os.path.join(doc_dir, category)
            os.makedirs(cat_dir, exist_ok=True)
            for file_path in files:
                success, error = self._move_file(file_path, cat_dir)
                if success:
                    result.archived_count += 1
                else:
                    result.errors.append(error)
                    result.skipped_count += 1

        # 归档图片
        img_dir = os.path.join(archive_root, self._config.get("archive", {}).get("image_subdir", "语义图片集"))
        for category, files in classification.image_classifications.items():
            cat_dir = os.path.join(img_dir, category)
            os.makedirs(cat_dir, exist_ok=True)
            for file_path in files:
                success, error = self._move_file(file_path, cat_dir)
                if success:
                    result.archived_count += 1
                else:
                    result.errors.append(error)
                    result.skipped_count += 1

        # 备份重复文件（保留最新，备份旧的）
        for group in duplicates:
            for old_file in group.remove_files:
                success, error = self._move_file(old_file, dup_dir)
                if success:
                    result.duplicate_backup_count += 1
                else:
                    result.errors.append(error)
                    result.skipped_count += 1

        return result

    def _move_file(self, source: str, target_dir: str) -> tuple:
        """安全移动单个文件"""
        # 安全校验
        op = Operation(operation_type="archive", source_path=source, target_path=target_dir)
        validation = self._guard.validate_operation(op)
        if validation != ValidationResult.ALLOWED:
            return False, f"安全拦截: {source} ({validation.value})"

        # 占用检测
        lock_info = self._lock_detector.is_file_locked(source)
        if lock_info.is_locked:
            return False, f"文件被占用: {source}"

        try:
            filename = os.path.basename(source)
            target = os.path.join(target_dir, filename)
            # 处理重名
            if os.path.exists(target):
                name, ext = os.path.splitext(filename)
                target = os.path.join(target_dir, f"{name}_{hash(source) % 10000}{ext}")
            os.rename(source, target)
            return True, None
        except Exception as e:
            return False, f"移动失败: {source} -> {str(e)}"
