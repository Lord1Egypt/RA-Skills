from __future__ import annotations

import base64
from io import BytesIO
import importlib.util
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

from PIL import Image
import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT_PATH = SKILL_DIR / "scripts" / "generate_image.py"
SKILL_MD_PATH = SKILL_DIR / "SKILL.md"


def load_module():
    spec = importlib.util.spec_from_file_location("generate_image", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gen = load_module()


def make_png_bytes(mode: str = "RGBA", size: tuple[int, int] = (32, 32), color=(10, 20, 30, 0)) -> bytes:
    buf = BytesIO()
    img = Image.new(mode, size, color)
    img.save(buf, format="PNG")
    return buf.getvalue()


def make_jpeg_bytes(size: tuple[int, int] = (40, 20)) -> bytes:
    buf = BytesIO()
    img = Image.new("RGB", size, (200, 100, 50))
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_default_model_and_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENROUTER_IMAGE_MODEL", raising=False)
    assert gen.resolve_model(None) == "google/gemini-nano-banana-3"

    monkeypatch.setenv("OPENROUTER_IMAGE_MODEL", "google/gemini-nano-banana-2.1")
    assert gen.resolve_model(None) == "google/gemini-nano-banana-2.1"
    assert gen.resolve_model("openai/gpt-image-2.6-sunburst") == "openai/gpt-image-2.6-sunburst"

    with pytest.raises(ValueError, match="Invalid model ID"):
        gen.resolve_model("not a valid model")


def test_token_resolution_env_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_KEY", raising=False)
    assert gen.resolve_openrouter_token() is None

    monkeypatch.setenv("OPENROUTER_KEY", "legacy-token")
    assert gen.resolve_openrouter_token() == "legacy-token"

    monkeypatch.setenv("OPENROUTER_API_KEY", "preferred-token")
    assert gen.resolve_openrouter_token() == "preferred-token"


def test_cli_forbids_api_key_and_output_dir_flags() -> None:
    parser = gen.build_parser()
    option_strings = {opt for action in parser._actions for opt in action.option_strings}
    assert "--api-key" not in option_strings
    assert "-k" not in option_strings
    assert "--output-dir" not in option_strings
    assert "-o" not in option_strings


def test_output_path_containment_and_overwrite_protection(tmp_path: Path) -> None:
    output_root = tmp_path / "output_images"
    output_root.mkdir()

    safe = gen.resolve_safe_output_path(
        filename="sample.png",
        prompt="test",
        output_format="png",
        subdir="drafts/v1",
        overwrite=False,
        output_root=output_root,
    )
    assert safe == (output_root / "drafts" / "v1" / "sample.png")

    for bad_name in ("../escape.png", "sub/file.png", r"sub\file.png", "C:evil.png", ".hidden.png"):
        with pytest.raises(ValueError):
            gen.resolve_safe_output_path(
                filename=bad_name,
                prompt="test",
                output_format="png",
                output_root=output_root,
            )

    for bad_subdir in ("../outside", "/etc", r"C:\Windows", "ok/../bad", ".secret"):
        with pytest.raises(ValueError):
            gen.resolve_safe_output_path(
                filename="ok.png",
                prompt="test",
                output_format="png",
                subdir=bad_subdir,
                output_root=output_root,
            )

    existing = output_root / "exists.png"
    existing.write_bytes(b"original")
    with pytest.raises(FileExistsError):
        gen.resolve_safe_output_path(
            filename="exists.png",
            prompt="test",
            output_format="png",
            overwrite=False,
            output_root=output_root,
        )

    allowed = gen.resolve_safe_output_path(
        filename="exists.png",
        prompt="test",
        output_format="png",
        overwrite=True,
        output_root=output_root,
    )
    assert allowed == existing


def test_save_image_bytes_preserves_png_alpha_and_flattens_jpeg(tmp_path: Path) -> None:
    rgba_bytes = make_png_bytes(mode="RGBA", size=(16, 16), color=(12, 34, 56, 0))

    png_out = tmp_path / "alpha.png"
    gen.save_image_bytes(rgba_bytes, png_out, output_format="png", overwrite=False)
    with Image.open(png_out) as saved_png:
        assert saved_png.mode == "RGBA"
        assert saved_png.getpixel((0, 0))[3] == 0

    with pytest.raises(FileExistsError):
        gen.save_image_bytes(rgba_bytes, png_out, output_format="png", overwrite=False)

    jpg_out = tmp_path / "flat.jpg"
    gen.save_image_bytes(rgba_bytes, jpg_out, output_format="jpeg", overwrite=False)
    with Image.open(jpg_out) as saved_jpg:
        assert saved_jpg.mode == "RGB"
        assert saved_jpg.getpixel((0, 0)) == (255, 255, 255)


def test_encode_input_image_uses_actual_mime_type(tmp_path: Path) -> None:
    jpg_file = tmp_path / "ref.jpg"
    jpg_file.write_bytes(make_jpeg_bytes((40, 20)))
    data_url, dims = gen.encode_input_image(str(jpg_file))
    assert data_url.startswith("data:image/jpeg;base64,")
    assert dims == (40, 20)

    png_file = tmp_path / "ref.png"
    png_file.write_bytes(make_png_bytes(size=(24, 24)))
    png_url, png_dims = gen.encode_input_image(str(png_file))
    assert png_url.startswith("data:image/png;base64,")
    assert png_dims == (24, 24)


def test_build_image_payload_and_validation() -> None:
    payload = gen.build_image_payload(
        model="google/gemini-nano-banana-3",
        prompt="a studio mug",
        resolution="2K",
        aspect_ratio="16:9",
        output_format="png",
        background="transparent",
        seed=42,
        input_data_urls=["data:image/png;base64,AAAA"],
    )
    assert payload == {
        "model": "google/gemini-nano-banana-3",
        "prompt": "a studio mug",
        "response_format": "b64_json",
        "resolution": "2K",
        "aspect_ratio": "16:9",
        "output_format": "png",
        "background": "transparent",
        "seed": 42,
        "input_references": [
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}}
        ],
    }

    with pytest.raises(ValueError, match="Do not combine"):
        gen.build_image_payload(
            model="openai/gpt-image-2.6-sunburst",
            prompt="test",
            resolution="2K",
            size="2048x1152",
        )


def test_error_parsing_and_secret_redaction() -> None:
    fake_token = "sk" + "-or-v1-fake-token-for-redaction-test"
    resp = MagicMock()
    resp.status_code = 402
    resp.json.return_value = {
        "error": {
            "message": f"Denied for token {fake_token}",
            "metadata": {"limit_source": "openrouter_credits"},
        }
    }
    msg = gen.parse_api_error(resp, token=fake_token)
    assert fake_token not in msg
    assert "[REDACTED]" in msg
    assert "insufficient OpenRouter credits" in msg


def test_extract_b64_rejects_external_url_only() -> None:
    with pytest.raises(RuntimeError, match="does not download arbitrary external URLs"):
        gen.extract_b64_image({"data": [{"url": "https://example.com/generated.png"}]})


def test_post_openrouter_blocks_redirects() -> None:
    redirect_resp = MagicMock()
    redirect_resp.status_code = 302
    redirect_resp.ok = False
    with patch("requests.post", return_value=redirect_resp) as mock_post:
        with pytest.raises(RuntimeError, match="Unexpected HTTP redirect"):
            gen.post_openrouter_images({"model": "google/gemini-nano-banana-3", "prompt": "x"}, "tok")
        _, kwargs = mock_post.call_args
        assert kwargs["allow_redirects"] is False


def test_main_end_to_end_generation_and_multi_ref_edit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    output_root = tmp_path / "output_images"
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-placeholder-token")
    monkeypatch.setattr(gen, "get_output_root", lambda: output_root)

    ref1 = tmp_path / "ref1.png"
    ref2 = tmp_path / "ref2.jpg"
    ref1.write_bytes(make_png_bytes(size=(1800, 1200)))
    ref2.write_bytes(make_jpeg_bytes((600, 400)))

    returned_png = make_png_bytes(mode="RGBA", size=(20, 20), color=(99, 88, 77, 128))
    b64_payload = base64.b64encode(returned_png).decode("ascii")

    captured: dict[str, Any] = {}

    def fake_post(url: str, headers: dict[str, str], json: dict[str, Any], timeout: int, allow_redirects: bool):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        captured["allow_redirects"] = allow_redirects
        resp = MagicMock()
        resp.status_code = 200
        resp.ok = True
        resp.json.return_value = {"data": [{"b64_json": b64_payload, "media_type": "image/png"}]}
        return resp

    with patch("requests.post", side_effect=fake_post):
        exit_code = gen.main(
            [
                "--prompt",
                "Combine the two images with transparent background",
                "--input-image",
                str(ref1),
                "--input-image",
                str(ref2),
                "--aspect-ratio",
                "16:9",
                "--subdir",
                "edits",
                "--filename",
                "result.png",
            ]
        )

    assert exit_code == 0
    assert captured["url"] == "https://openrouter.ai/api/v1/images"
    assert captured["allow_redirects"] is False
    assert captured["json"]["model"] == "google/gemini-nano-banana-3"
    assert captured["json"]["resolution"] == "2K"  # Auto-detected from 1800px ref1
    assert captured["json"]["aspect_ratio"] == "16:9"
    assert len(captured["json"]["input_references"]) == 2
    assert captured["json"]["input_references"][0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert captured["json"]["input_references"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")

    saved_path = output_root / "edits" / "result.png"
    assert saved_path.is_file()
    with Image.open(saved_path) as out_img:
        assert out_img.mode == "RGBA"
        assert out_img.getpixel((0, 0))[3] == 128

    stdout = capsys.readouterr().out
    assert f"Image saved: {saved_path.resolve()}" in stdout
    assert f"MEDIA: {saved_path.resolve()}" in stdout


def test_main_list_models_without_api_key(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_KEY", raising=False)

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.ok = True
    mock_resp.json.return_value = {
        "data": [
            {
                "id": "google/gemini-nano-banana-3",
                "name": "Google: Nano Banana 3",
                "supported_parameters": {
                    "resolution": {"type": "enum", "values": ["1K", "2K", "4K"]},
                    "aspect_ratio": {"type": "enum", "values": ["1:1", "16:9"]},
                    "input_references": {"type": "range", "min": 0, "max": 14},
                },
            },
            {
                "id": "openai/gpt-image-2.6-sunburst",
                "name": "OpenAI GPT Image 2.6",
                "supported_parameters": {},
            },
        ]
    }

    with patch("requests.get", return_value=mock_resp):
        exit_code = gen.main(["--list-models", "--filter", "banana"])

    assert exit_code == 0
    stdout = capsys.readouterr().out
    assert "google/gemini-nano-banana-3" in stdout
    assert "openai/gpt-image-2.6-sunburst" not in stdout


def test_skill_docs_and_bundle_security_invariants() -> None:
    assert not (SKILL_DIR / "scripts" / "generate_and_return.py").exists()
    content = SKILL_MD_PATH.read_text(encoding="utf-8")
    assert "name: openrouter-banana" in content
    assert "google/gemini-nano-banana-3" in content
    assert "Privacy & Data Scope" in content
    assert "Permissions & Least-Privilege Scope" in content
    assert ("clear " + "context") not in content.lower()
    assert "--api-key" not in content
    assert "--output-dir" not in content
    assert "generate_and_return" not in content
    assert "subprocess" not in SCRIPT_PATH.read_text(encoding="utf-8")
