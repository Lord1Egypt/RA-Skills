"""Liber SpeechAPI 客户端纯函数测试。"""

from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

import pytest
import requests

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import liber_speech_client as client


def _config(tmp_path: Path, **overrides) -> dict:
    data = {
        "asr": {"language": "zh", "task": "transcribe", "model": "default", "options": {}},
        "tts": {
            "model": "multilingual_v3",
            "language": "zh",
            "format": "wav",
            "audio_prompt_path": "default",
            "options": {},
        },
        "vc": {"model": "seed-vc", "convert_all": True, "options": {}},
        "global": {
            "voice_summary_limit": 100,
            "default_clone_audio": "tmp/clone.wav",
            "telegram_tts_format": "ogg_opus",
            "asr_output": "json",
            "api_version": "auto",
        },
    }
    for section, values in overrides.items():
        data[section].update(values)
    return {
        "base_url": "http://speech:5555/api/v1",
        "origin": "http://speech:5555",
        "api_version": "v1",
        "api_key": "k",
        "config_json": data,
        "skill_dir": tmp_path,
    }


def test_split_api_base() -> None:
    assert client.split_api_base("http://h:5555/api/v1") == ("http://h:5555", "v1")
    assert client.split_api_base("http://h:5555/api/v2") == ("http://h:5555", "v2")
    assert client.split_api_base("http://h:5555") == ("http://h:5555", "auto")
    assert client.split_api_base("http://h:5555/api/v1/") == ("http://h:5555", "v1")


def test_audio_extension_ogg_opus() -> None:
    assert client.audio_extension("ogg_opus") == "ogg"
    assert client.audio_extension("ogg") == "ogg"
    assert client.audio_extension("wav") == "wav"


def test_same_origin() -> None:
    assert client.same_origin("http://speech:5555/api/v1/results/a.ogg", "http://speech:5555")
    assert not client.same_origin("https://evil.example/steal", "http://speech:5555")


def test_build_headers_empty_key() -> None:
    assert client.build_headers("") == {}
    assert client.build_headers("  ") == {}
    assert client.build_headers("secret") == {"Authorization": "Bearer secret"}


def test_build_asr_payload_omits_default() -> None:
    payload = client.build_asr_payload(_config(Path(".")), {})
    assert payload == {"language": "zh", "task": "transcribe"}


def test_build_asr_payload_merges_options() -> None:
    config = _config(
        Path("."),
        asr={"options": {"timestamps": "word", "vad_filter": True, "initial_prompt": "术语"}},
    )
    payload = client.build_asr_payload(config, {"hotwords": "LiberAstra"})
    assert payload["timestamps"] == "word"
    assert payload["vad_filter"] is True
    assert payload["initial_prompt"] == "术语"
    assert payload["hotwords"] == "LiberAstra"


def test_build_tts_payload_includes_text_and_options() -> None:
    config = _config(
        Path("."),
        tts={"options": {"speed": 0.9, "exaggeration": 0.7, "cfg_weight": 0.3}},
    )
    payload = client.build_tts_payload(config, {"text": "hello", "speed": 1.1})
    assert payload["text"] == "hello"
    assert payload["model"] == "multilingual_v3"
    assert payload["format"] == "wav"
    assert payload["speed"] == 1.1
    assert payload["exaggeration"] == 0.7
    assert payload["cfg_weight"] == 0.3
    assert "audio_prompt_path" not in payload


def test_build_vc_payload() -> None:
    config = _config(
        Path("."),
        vc={"options": {"diffusion_steps": 20, "seed": 42, "denoise": True}},
    )
    payload = client.build_vc_payload(
        config,
        {"file_id": "f_in", "prompt_file_id": "f_ref"},
    )
    assert payload["file_id"] == "f_in"
    assert payload["prompt_file_id"] == "f_ref"
    assert payload["model"] == "seed-vc"
    assert payload["convert_all"] is True
    assert payload["diffusion_steps"] == 20
    assert payload["seed"] == 42
    assert payload["denoise"] is True


def test_resolve_clone_audio_requires_existing_file(tmp_path: Path) -> None:
    config = _config(tmp_path, tts={"audio_prompt_path": "missing.wav"})
    assert client.resolve_clone_audio(config) is None

    clone = tmp_path / "clone.wav"
    clone.write_bytes(b"wav")
    config = _config(tmp_path, tts={"audio_prompt_path": "clone.wav"})
    assert client.resolve_clone_audio(config) == clone


def test_expand_audio_paths(tmp_path: Path) -> None:
    (tmp_path / "a.wav").write_bytes(b"a")
    (tmp_path / "b.mp3").write_bytes(b"b")
    (tmp_path / "note.txt").write_text("x")
    result = client.expand_audio_paths([str(tmp_path)])
    assert [path.name for path in result] == ["a.wav", "b.mp3"]


def test_exit_codes() -> None:
    assert client._exit_code(client.ConfigError("x")) == 2
    assert client._exit_code(FileNotFoundError("x")) == 2
    assert client._exit_code(ValueError("x")) == 2
    assert client._exit_code(client.ApiError("x")) == 4
    assert client._exit_code(RuntimeError("x")) == 1


def test_ensure_v1_compatible_rejects_v2_params() -> None:
    with pytest.raises(client.ConfigError, match="不支持参数"):
        client.ensure_v1_compatible("tts", {"text": "hi", "speed": 0.9})
    with pytest.raises(client.ConfigError, match="不支持参数"):
        client.ensure_v1_compatible("asr", {"language": "zh", "timestamps": "word"})


def test_load_env_overrides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIBER_API_BASE_URL", "http://env:5555/api/v1")
    monkeypatch.setenv("LIBER_API_KEY", "env-key")
    config_path = tmp_path / "speechapi_config.json"
    config_path.write_text(
        '{"asr": {"language": "en"}, "tts": {"format": "ogg_opus"}, "global": {}}',
        encoding="utf-8",
    )

    env = client.load_env(
        "http://override:5555/api/v2/", "override-key", str(config_path)
    )
    assert env["base_url"] == "http://override:5555/api/v2"
    assert env["origin"] == "http://override:5555"
    assert env["api_version"] == "v2"
    assert env["api_key"] == "override-key"
    assert env["config_json"]["asr"]["language"] == "en"
    assert env["config_json"]["tts"]["format"] == "ogg_opus"
    assert env["config_json"]["global"]["asr_output"] == "json"
    # 无 vc 段时仍有默认 vc
    assert env["config_json"]["vc"]["model"] == "seed-vc"


def test_load_env_allows_empty_api_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LIBER_API_KEY", raising=False)
    monkeypatch.setenv("LIBER_API_BASE_URL", "http://open:5555")
    config_path = tmp_path / "speechapi_config.json"
    config_path.write_text("{}", encoding="utf-8")
    env = client.load_env(
        "http://open:5555", "", str(config_path), api_version_override="v1"
    )
    assert env["api_key"] == ""
    assert env["origin"] == "http://open:5555"


def test_load_dotenv_only_reads_liber_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "UNRELATED_SETTING=should-not-load\nLIBER_API_KEY=liber-only\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("UNRELATED_SETTING", raising=False)
    monkeypatch.delenv("LIBER_API_KEY", raising=False)
    client.load_dotenv(env_file)
    assert os.environ.get("LIBER_API_KEY") == "liber-only"
    assert os.environ.get("UNRELATED_SETTING") is None


def test_load_env_does_not_read_cwd_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """cwd 下的 .env 不属于本技能配置，不能被读入。"""
    work = tmp_path / "work"
    work.mkdir()
    (work / ".env").write_text(
        "LIBER_API_BASE_URL=http://from-cwd:5555\nLIBER_API_KEY=from-cwd\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(work)
    seen: list[Path] = []
    original = client.load_dotenv

    def wrapped(path: Path) -> None:
        seen.append(Path(path))
        return original(path)

    monkeypatch.setattr(client, "load_dotenv", wrapped)
    monkeypatch.delenv("LIBER_API_KEY", raising=False)
    client.load_env("http://speech:5555", None, str(tmp_path / "missing.json"))
    assert all(path.resolve() != (work / ".env").resolve() for path in seen)


def test_builtin_default_omits_language(tmp_path: Path) -> None:
    loaded = client.load_config_json(tmp_path / "missing.json")
    config = {"config_json": loaded}
    assert "language" not in client.build_asr_payload(config, {})
    assert "language" not in client.build_tts_payload(config, {"text": "hello"})


def test_shipped_config_does_not_lock_language() -> None:
    path = Path(__file__).resolve().parents[1] / "speechapi_config.json"
    loaded = client.load_config_json(path)
    config = {"config_json": loaded}
    assert loaded["asr"]["language"] == "default"
    assert loaded["tts"]["language"] == "default"
    assert "language" not in client.build_asr_payload(config, {})
    assert "language" not in client.build_tts_payload(config, {})


def test_legacy_secret_field_warning_redacts_value(tmp_path: Path) -> None:
    secret = "hf_live_token_do_not_echo"
    legacy = {"asr": {"hf_token": secret, "language": "en"}, "tts": {}, "global": {}}
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(legacy), encoding="utf-8")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        loaded = client.load_config_json(path)
    assert "hf_token" not in loaded["asr"]
    messages = " ".join(str(item.message) for item in caught)
    assert secret not in messages
    assert "<redacted>" in messages


def test_resolve_output_file_rejects_credential_paths(tmp_path: Path) -> None:
    with pytest.raises(client.ConfigError):
        client.resolve_output_file(str(tmp_path / ".env"), "fallback.wav")
    with pytest.raises(client.ConfigError):
        client.resolve_output_file(str(tmp_path / ".ssh" / "id_rsa"), "fallback.wav")


def test_resolve_api_version_auto_v2_and_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client._version_cache.clear()
    config = _config(Path("."))
    config["api_version"] = "auto"

    class Response:
        status_code = 200

    monkeypatch.setattr(client, "_request", lambda *a, **k: Response())
    assert client.resolve_api_version(config) == "v2"

    class Unauthorized:
        status_code = 401

    monkeypatch.setattr(client, "_request", lambda *a, **k: Unauthorized())
    config["origin"] = "http://auth:5555"
    config["api_version"] = "auto"
    assert client.resolve_api_version(config) == "v2"

    class Missing:
        status_code = 404

    monkeypatch.setattr(client, "_request", lambda *a, **k: Missing())
    config["origin"] = "http://other:5555"
    config["api_version"] = "auto"
    assert client.resolve_api_version(config) == "v1"


def test_list_models_parses_response(monkeypatch: pytest.MonkeyPatch) -> None:
    class Response:
        status_code = 200
        text = "{}"

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"models": ["large-v3"], "default_tts_model": "multilingual_v3"}

    monkeypatch.setattr(client._session, "request", lambda *a, **k: Response())
    result = client.list_models(
        {
            "origin": "http://speech:5555",
            "api_version": "v1",
            "api_key": "k",
        }
    )
    assert result["default_tts_model"] == "multilingual_v3"


def test_download_rejects_cross_origin_absolute_url(tmp_path: Path) -> None:
    config = _config(tmp_path)
    with pytest.raises(client.ApiError, match="跨源"):
        client.download_audio_file(
            config,
            "https://evil.example/steal.ogg",
            str(tmp_path / "out.ogg"),
            "ogg_opus",
        )


def test_download_same_origin_sends_authorization(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _config(tmp_path)
    captured: dict = {}

    class Response:
        status_code = 200
        headers = {"Content-Type": "audio/ogg"}
        content = b"ogg-bytes"
        text = ""

        def raise_for_status(self) -> None:
            return None

    def fake_request(method, url, **kwargs):
        captured["url"] = url
        captured["headers"] = kwargs.get("headers") or {}
        return Response()

    monkeypatch.setattr(client, "_request", fake_request)
    out = tmp_path / "tts_out.ogg"
    path = client.download_audio_file(
        config,
        "http://speech:5555/api/v1/results/a.ogg",
        str(out),
        "ogg_opus",
    )
    assert path == out
    assert out.read_bytes() == b"ogg-bytes"
    assert captured["headers"].get("Authorization") == "Bearer k"


def test_download_relative_url_uses_ogg_extension(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _config(tmp_path)

    class Response:
        status_code = 200
        headers = {"Content-Type": "audio/ogg"}
        content = b"ogg"
        text = ""

        def raise_for_status(self) -> None:
            return None

    monkeypatch.setattr(client, "_request", lambda *a, **k: Response())
    monkeypatch.setattr(client, "skill_results_dir", lambda: tmp_path)
    path = client.download_audio_file(config, "/api/v1/results/x.ogg", None, "ogg_opus")
    assert path is not None
    assert path.parent == tmp_path
    assert path.suffix == ".ogg"
    assert not str(path).endswith(".ogg_opus")


def test_v1_tts_clone_uses_prompt_field_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = tmp_path / "clone.wav"
    clone.write_bytes(b"RIFF")
    config_path = tmp_path / "speechapi_config.json"
    config_path.write_text(
        json.dumps(
            {
                "tts": {"audio_prompt_path": "clone.wav", "model": "multilingual_v3"},
                "global": {"api_version": "v1"},
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("LIBER_API_BASE_URL", "http://speech:5555")
    monkeypatch.setenv("LIBER_API_KEY", "k")
    monkeypatch.setenv("LIBER_API_VERSION", "v1")

    captured: dict = {}

    class SynthResponse:
        status_code = 200
        text = "{}"

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"audio_url": "/api/v1/results/tts.wav"}

    class DownloadResponse:
        status_code = 200
        headers = {"Content-Type": "audio/wav"}
        content = b"wavdata"
        text = ""

        def raise_for_status(self) -> None:
            return None

    def fake_request(method, url, **kwargs):
        if method == "POST":
            captured["files"] = kwargs.get("files")
            captured["data"] = kwargs.get("data")
            return SynthResponse()
        return DownloadResponse()

    monkeypatch.setattr(client, "_request", fake_request)
    # 让 load_env 使用 tmp 配置：覆盖 skill_dir 通过 config_path
    # synthesize_text 内部 load_env；传入 base_url/api_key，并借助 monkeypatch 配置路径
    original_load_env = client.load_env

    def load_env_with_config(*args, **kwargs):
        kwargs.setdefault("config_path_override", str(config_path))
        if len(args) >= 3 and args[2] is None:
            args = list(args)
            args[2] = str(config_path)
            return original_load_env(*args, **kwargs)
        if "config_path_override" not in kwargs or kwargs["config_path_override"] is None:
            kwargs["config_path_override"] = str(config_path)
        return original_load_env(*args, **kwargs)

    monkeypatch.setattr(client, "load_env", load_env_with_config)
    result = client.synthesize_text(
        "你好",
        base_url="http://speech:5555",
        api_key="k",
        clone_audio=str(clone),
        fmt="wav",
        output_path=str(tmp_path / "out.wav"),
    )
    assert result["local_path"]
    assert captured["files"] is not None
    assert "prompt" in captured["files"]
    assert "audio_prompt" not in captured["files"]


def test_legacy_speechapi_config_loads_compatibly(tmp_path: Path) -> None:
    """旧版无 vc/options、含 default 废弃字段与 chunk 时间戳，加载不崩溃。"""
    legacy = {
        "asr": {
            "model": "openai/whisper-large-v3",
            "language": "zh",
            "task": "transcribe",
            "timestamps": "chunk",
            "batch_size": "default",
            "flash": "default",
            "hf_token": "default",
            "diarization_model": "default",
            "num_speakers": "default",
            "min_speakers": "default",
            "max_speakers": "default",
            "transcript_path": "default",
        },
        "tts": {
            "model": "multilingual",
            "language": "zh",
            "format": "wav",
            "repetition_penalty": "default",
            "temperature": "default",
            "top_p": "default",
            "top_k": "default",
            "norm_loudness": "default",
            "exaggeration": "default",
            "cfg_weight": "default",
            "audio_prompt_path": "default",
        },
        "global": {
            "voice_summary_limit": 100,
            "default_clone_audio": "tmp/clone.wav",
            "telegram_tts_format": "ogg_opus",
            "asr_output": "json",
        },
    }
    path = tmp_path / "speechapi_config.json"
    path.write_text(json.dumps(legacy), encoding="utf-8")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        loaded = client.load_config_json(path)

    assert loaded["asr"]["model"] == "large-v3"
    assert loaded["asr"]["timestamps"] == "segment"
    assert "batch_size" not in loaded["asr"]
    assert "flash" not in loaded["asr"]
    assert loaded["asr"]["options"] == {}
    assert loaded["tts"]["model"] == "multilingual_v3"
    assert "repetition_penalty" not in loaded["tts"]
    assert loaded["tts"]["options"] == {}
    assert loaded["vc"]["model"] == "seed-vc"
    assert loaded["global"]["api_version"] == "auto"
    assert any("规范化" in str(w.message) for w in caught)


def test_legacy_non_default_discarded_fields_warn(tmp_path: Path) -> None:
    legacy = {
        "asr": {
            "language": "zh",
            "task": "transcribe",
            "model": "default",
            "batch_size": 8,
            "flash": True,
        },
        "tts": {"model": "turbo", "exaggeration": 0.8},
        "global": {},
    }
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(legacy), encoding="utf-8")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        loaded = client.load_config_json(path)
    assert "batch_size" not in loaded["asr"]
    assert loaded["tts"]["options"].get("exaggeration") == 0.8
    assert any("废弃" in str(w.message) or "迁入" in str(w.message) for w in caught)


@pytest.mark.parametrize(
    "audio_url",
    [
        "@evil.example/steal.ogg",
        "//evil.example/steal.ogg",
        "HTTPS://evil.example/steal.ogg",
        "http://user:pass@evil.example/steal.ogg",
        ":pass@evil.example/steal.ogg",
    ],
)
def test_download_rejects_url_bypass_forms(tmp_path: Path, audio_url: str) -> None:
    """M-1：非 http 前缀 / 协议相对 / 大小写 / userinfo 均不得绕过同源校验。"""
    config = _config(tmp_path)
    with pytest.raises(client.ApiError):
        client.download_audio_file(
            config, audio_url, str(tmp_path / "out.ogg"), "ogg_opus"
        )


def test_resolve_audio_download_url_same_origin_relative() -> None:
    assert (
        client.resolve_audio_download_url(
            "http://speech:5555", "/api/v1/results/a.ogg"
        )
        == "http://speech:5555/api/v1/results/a.ogg"
    )


def test_synthesize_text_respects_api_version_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """M-2：synthesize_text 透传 api_version，强制走 v1。"""
    config_path = tmp_path / "speechapi_config.json"
    config_path.write_text(
        json.dumps({"tts": {"model": "multilingual_v3"}, "global": {"api_version": "auto"}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("LIBER_API_BASE_URL", "http://speech:5555")
    monkeypatch.setenv("LIBER_API_KEY", "secret-key")
    captured: dict = {}

    class SynthResponse:
        status_code = 200
        text = "{}"

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"audio_url": "/api/v1/results/tts.wav"}

    class DownloadResponse:
        status_code = 200
        headers = {"Content-Type": "audio/wav"}
        content = b"wav"
        text = ""

        def raise_for_status(self) -> None:
            return None

    def fake_request(method, url, **kwargs):
        if method == "POST":
            captured["url"] = url
            return SynthResponse()
        return DownloadResponse()

    monkeypatch.setattr(client, "_request", fake_request)
    original_load_env = client.load_env

    def load_env_with_config(*args, **kwargs):
        kwargs["config_path_override"] = str(config_path)
        return original_load_env(*args, **kwargs)

    monkeypatch.setattr(client, "load_env", load_env_with_config)
    client.synthesize_text(
        "你好",
        base_url="http://speech:5555",
        api_key="secret-key",
        api_version="v1",
        fmt="wav",
        output_path=str(tmp_path / "out.wav"),
    )
    assert "/api/v1/tts/synthesize" in captured["url"]


def test_transcribe_file_respects_api_version_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """M-2：transcribe_file 透传 api_version=v1，不走 v2 上传。"""
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"RIFF")
    config_path = tmp_path / "speechapi_config.json"
    config_path.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("LIBER_API_BASE_URL", "http://speech:5555")
    monkeypatch.setenv("LIBER_API_KEY", "k")
    captured: dict = {}

    class Response:
        status_code = 200
        text = "{}"

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"text": "你好"}

    def fake_request(method, url, **kwargs):
        captured["url"] = url
        captured["files"] = kwargs.get("files")
        return Response()

    def boom_upload(*a, **k):
        raise AssertionError("v1 路径不应调用 upload_file")

    monkeypatch.setattr(client, "_request", fake_request)
    monkeypatch.setattr(client, "upload_file", boom_upload)
    original_load_env = client.load_env

    def load_env_with_config(*args, **kwargs):
        kwargs["config_path_override"] = str(config_path)
        return original_load_env(*args, **kwargs)

    monkeypatch.setattr(client, "load_env", load_env_with_config)
    result = client.transcribe_file(
        str(audio),
        base_url="http://speech:5555",
        api_key="k",
        api_version="v1",
    )
    assert result["text"] == "你好"
    assert "/api/v1/asr/transcribe" in captured["url"]
    assert captured["files"] is not None


def test_raise_for_status_redacts_api_key() -> None:
    """M-3：ApiError 不得回显 api_key。"""
    secret = "super-secret-api-key-xyz"

    class Response:
        status_code = 401
        text = f"unauthorized token={secret}"

        def raise_for_status(self) -> None:
            raise requests.HTTPError("401")

    with pytest.raises(client.ApiError) as exc_info:
        client._raise_for_status(Response(), "boom", api_key=secret)
    message = str(exc_info.value)
    assert secret not in message
    assert "***" in message


def test_download_json_error_redacts_api_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """M-3：download_audio_file JSON 错误路径脱敏。"""
    secret = "leak-me-please-123"
    config = _config(tmp_path)
    config["api_key"] = secret

    class Response:
        status_code = 200
        headers = {"Content-Type": "application/json"}
        content = b"{}"
        text = f'{{"detail":"bad key {secret}"}}'

        def raise_for_status(self) -> None:
            return None

    monkeypatch.setattr(client, "_request", lambda *a, **k: Response())
    with pytest.raises(client.ApiError) as exc_info:
        client.download_audio_file(
            config, "/api/v1/results/x.ogg", str(tmp_path / "o.ogg"), "ogg"
        )
    assert secret not in str(exc_info.value)


def test_legacy_tts_options_prefer_explicit_options(tmp_path: Path) -> None:
    """m-5：显式 tts.options 优先于旧顶层字段。"""
    legacy = {
        "tts": {
            "model": "turbo",
            "exaggeration": 0.1,
            "options": {"exaggeration": 0.9},
        },
        "global": {},
    }
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(legacy), encoding="utf-8")
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        loaded = client.load_config_json(path)
    assert loaded["tts"]["options"]["exaggeration"] == 0.9
