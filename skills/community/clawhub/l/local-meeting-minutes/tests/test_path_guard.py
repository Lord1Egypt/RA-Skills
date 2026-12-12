"""path_guard 模块单元测试。"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from path_guard import check, PathCheckResult


def _create_temp_file(suffix, content=b"RIFF\x00\x00\x00\x00"):
    fd, path = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        f.write(content)
    return path


def test_check_nonexistent_file():
    result = check("/nonexistent/file.wav", ["/nonexistent"])
    assert not result.ok
    assert result.error_code == "ERR_FILE_NOT_FOUND"


def test_check_file_not_in_whitelist():
    path = _create_temp_file(".wav")
    try:
        result = check(path, ["/some/other/dir"])
        assert not result.ok
        assert result.error_code == "ERR_PATH_FORBIDDEN"
    finally:
        os.unlink(path)


def test_check_unsupported_format():
    path = _create_temp_file(".txt", b"hello")
    try:
        whitelist = [os.path.dirname(path)]
        result = check(path, whitelist)
        assert not result.ok
        assert result.error_code == "ERR_FORMAT_UNSUPPORTED"
    finally:
        os.unlink(path)


def test_check_valid_wav():
    path = _create_temp_file(".wav", b"RIFF\x00\x00\x00\x00WAVEfmt ")
    try:
        whitelist = [os.path.dirname(path)]
        result = check(path, whitelist)
        assert result.ok
        assert result.resolved_path != ""
    finally:
        os.unlink(path)


def test_check_allowed_extensions():
    for ext in [".wav", ".mp3", ".m4a", ".flac", ".mp4"]:
        path = _create_temp_file(ext)
        try:
            whitelist = [os.path.dirname(path)]
            result = check(path, whitelist)
            assert result.ok, f"Extension {ext} should be allowed"
        finally:
            os.unlink(path)


def test_path_check_result_defaults():
    r = PathCheckResult(True)
    assert r.ok
    assert r.resolved_path == ""
    assert r.error_code == ""
    assert r.error_message == ""
