"""
test_school_calendar_sync.py — Smoke tests for school_calendar_sync.py

After the OpenClaw agentic refactor, school_calendar_sync.py only owns PDF
text extraction and image attachment download. The old per-school
attribution / event-formatting / sync logic was moved up to the agent layer.

These tests cover the surviving Python surface only.
"""
from __future__ import annotations

import base64
import os
import sys
import time
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))


import features.school.school_calendar_sync as scs


class TestCollectImageParts:
    def test_finds_top_level_image(self):
        out: list = []
        scs._collect_image_parts({"mimeType": "image/jpeg", "filename": "photo.jpg"}, out)
        assert len(out) == 1

    def test_recurses_into_multipart(self):
        payload = {
            "mimeType": "multipart/mixed",
            "parts": [
                {"mimeType": "text/plain"},
                {"mimeType": "image/png", "filename": "a.png"},
                {"mimeType": "multipart/related", "parts": [
                    {"mimeType": "image/jpeg", "filename": "b.jpg"},
                ]},
            ],
        }
        out: list = []
        scs._collect_image_parts(payload, out)
        assert len(out) == 2

    def test_ignores_non_image(self):
        out: list = []
        scs._collect_image_parts({"mimeType": "application/pdf"}, out)
        assert out == []


class TestDownloadImageAttachments:
    def test_downloads_inline_data(self, tmp_path):
        """Image with inline base64 data is saved to disk."""
        img_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
        payload = {
            "mimeType": "image/png",
            "filename": "newsletter.png",
            "body": {"data": base64.urlsafe_b64encode(img_bytes).decode()},
        }
        paths = scs.download_image_attachments("msg123", payload, str(tmp_path))
        assert len(paths) == 1
        assert os.path.isfile(paths[0])
        with open(paths[0], "rb") as f:
            assert f.read() == img_bytes

    def test_downloads_attachment_by_id(self, tmp_path):
        """Image with attachmentId is fetched through core.gmail (gog)."""
        img_bytes = b"\xff\xd8\xff" + b"\x00" * 50
        payload = {
            "mimeType": "image/jpeg",
            "filename": "photo.jpg",
            "body": {"attachmentId": "att_abc"},
        }
        with patch("core.gmail.get_attachment", return_value=img_bytes):
            paths = scs.download_image_attachments("msg456", payload, str(tmp_path))
        assert len(paths) == 1
        assert os.path.isfile(paths[0])

    def test_skips_when_no_data(self, tmp_path):
        """Part with neither attachmentId nor data is skipped."""
        payload = {"mimeType": "image/jpeg", "body": {}}
        paths = scs.download_image_attachments("msg789", payload, str(tmp_path))
        assert paths == []

    def test_returns_empty_for_no_image_parts(self, tmp_path):
        """Non-image payload returns empty list."""
        payload = {"mimeType": "text/plain", "body": {"data": "dGVzdA=="}}
        paths = scs.download_image_attachments("msg000", payload, str(tmp_path))
        assert paths == []


class TestCleanupOldAttachments:
    def test_removes_old_files(self, tmp_path):
        old_file = tmp_path / "old_image.jpg"
        old_file.write_bytes(b"old")
        # Set mtime to 10 days ago
        old_time = time.time() - (10 * 86400)
        os.utime(old_file, (old_time, old_time))

        new_file = tmp_path / "new_image.jpg"
        new_file.write_bytes(b"new")

        scs.cleanup_old_attachments(str(tmp_path), max_age_days=7)
        assert not old_file.exists()
        assert new_file.exists()

    def test_handles_nonexistent_dir(self):
        scs.cleanup_old_attachments("/nonexistent/dir/12345")


class TestMimeToExt:
    def test_known_types(self):
        assert scs._mime_to_ext("image/jpeg") == ".jpg"
        assert scs._mime_to_ext("image/png") == ".png"
        assert scs._mime_to_ext("image/gif") == ".gif"

    def test_unknown_defaults_to_jpg(self):
        assert scs._mime_to_ext("image/tiff") == ".jpg"


# ─── 2026-11-28 audit ─────────────────────────────────────────────────────────

def _image_payload():
    return {"mimeType": "multipart/mixed", "parts": [
        {"mimeType": "image/jpeg", "filename": "flyer.jpg",
         "body": {"attachmentId": "att-1"}}]}


def test_saved_images_are_private_whatever_the_umask(tmp_path):
    import os
    import stat
    from features.school.school_calendar_sync import download_image_attachments
    save_dir = tmp_path / "attachments"
    old = os.umask(0o022)
    try:
        with patch("core.gmail.get_attachment", return_value=b"\xff\xd8jpeg"):
            paths = download_image_attachments("m1", _image_payload(), str(save_dir))
    finally:
        os.umask(old)
    assert len(paths) == 1
    assert stat.S_IMODE(os.stat(paths[0]).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(save_dir).st_mode) == 0o700


def test_an_unreadable_image_is_reported(tmp_path):
    from features.school.school_calendar_sync import download_image_attachments
    unread = []
    with patch("core.gmail.get_attachment", return_value=None):
        paths = download_image_attachments("m1", _image_payload(), str(tmp_path), unread=unread)
    assert paths == [] and unread == ["flyer.jpg"]


def test_school_response_names_an_unread_flyer(tmp_path):
    """E3 at the public tool: a bodyless notice whose flyer could not be read
    came back with image_paths=[] and nothing else."""
    import json
    import tools
    email = {"id": "m1", "subject": "Picture day", "date": "", "sender": "s",
             "body": "", "has_pdf_attachment": False, "has_inline_image": True,
             "_payload": _image_payload()}
    monitor = MagicMock(auth_status=None)
    monitor.fetch_recent_school_emails.return_value = [email]
    with patch.object(tools, "SKILL_DIR", str(tmp_path)), \
         patch("features.school.school_email_monitor.SchoolEmailMonitor", return_value=monitor), \
         patch("core.gmail.get_attachment", return_value=None), \
         patch("core.docx_attachments.extract_docx_attachments", return_value=[]):
        out = json.loads(tools.fetch_school_emails())
    assert out[0]["image_paths"] == []
    assert out[0]["images_unread"] == ["flyer.jpg"]
