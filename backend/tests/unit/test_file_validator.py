"""Tests for upload metadata and file-signature validation."""
from app.extraction.file_validator import validate_upload_file


def test_accepts_pdf_with_matching_signature():
    result = validate_upload_file("lab-report.pdf", 128, b"%PDF-1.7")
    assert result.is_valid is True
    assert result.file_type == "pdf"


def test_rejects_extension_content_mismatch():
    result = validate_upload_file("lab-report.pdf", 128, b"<html>")
    assert result.is_valid is False
    assert "does not match" in result.error


def test_rejects_empty_upload():
    result = validate_upload_file("lab-report.pdf", 0, b"")
    assert result.is_valid is False
    assert result.error == "File is empty"


def test_rejects_upload_above_configured_limit():
    from app.core.config import settings
    result = validate_upload_file(
        "lab-report.pdf",
        settings.MAX_FILE_SIZE_MB * 1024 * 1024 + 1,
        b"%PDF-1.7"
    )
    assert result.is_valid is False
    assert "exceeds maximum" in result.error
