"""统一错误模型与退出码（04 §4）。"""

from __future__ import annotations

from typing import Any

ERROR_EXIT_CODES: dict[str, int] = {
    "INTERNAL_ERROR": 1,
    "USAGE_INVALID": 2,
    "CONFIG_INVALID": 2,
    "DEPENDENCY_MISSING": 3,
    "ENCODER_MISSING": 3,
    "INPUT_NOT_FOUND": 4,
    "INPUT_INVALID": 4,
    "INPUT_RANGE": 4,
    "PROBE_FAILED": 4,
    "NO_AUDIO": 4,
    "OUTPUT_EXISTS": 4,
    "DETECT_FAILED": 5,
    "INTERVALS_INVALID": 5,
    "CUT_FAILED": 5,
    "VERIFY_FAILED": 5,
    "MEDIA_FAILED": 5,
}

_DEFAULT_HINTS: dict[str, str] = {
    "USAGE_INVALID": "查看 `--help` 确认命令与参数格式",
    "CONFIG_INVALID": "检查 --config JSON 的键名、类型与取值范围",
    "DEPENDENCY_MISSING": "安装缺失依赖并加入 PATH，或查看 `ops doctor` 输出",
    "INPUT_NOT_FOUND": "确认输入文件路径存在且为文件",
    "INPUT_RANGE": "确保区间满足 0 <= start < end 且不超过媒体时长",
    "OUTPUT_EXISTS": "更换输出路径或显式传入 --force",
}


class SegError(Exception):
    """所有业务错误的统一异常，由 run.py 转换为错误 JSON 信封。"""

    def __init__(
        self,
        code: str,
        message: str,
        hint: str = "",
        details: dict[str, Any] | None = None,
        exit_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint or _DEFAULT_HINTS.get(code, "检查输入与命令参数后重试")
        self.details = details or {}
        self.exit_code = exit_code if exit_code is not None else ERROR_EXIT_CODES.get(code, 1)

    def to_payload(self) -> dict[str, Any]:
        return {
            "ok": False,
            "code": self.code,
            "message": self.message,
            "hint": self.hint,
            "details": self.details,
        }
