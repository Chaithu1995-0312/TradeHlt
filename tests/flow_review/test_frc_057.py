"""FRC-057: dotenv export is a token, not a key prefix; no real .env is read."""
from pathlib import Path
import os
import pytest


@pytest.mark.xfail(strict=True, reason="FRC-057", raises=AssertionError)
def test_export_prefixed_key_is_preserved(tmp_path, monkeypatch):
    original = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else original(p))
    from agent import groq_client
    fake = tmp_path / ".env"
    monkeypatch.setattr(Path, "is_file", lambda p: p == fake)
    original_read = Path.read_text
    monkeypatch.setattr(Path, "read_text",
                        lambda p, *a, **kw: "exported_at=1\nexport FRC057_VALID=2\n"
                        if p == fake else original_read(p, *a, **kw))
    # setenv records restoration even for variables subsequently inserted by the loader.
    for key in ("exported_at", "ed_at", "FRC057_VALID"):
        monkeypatch.setenv(key, "placeholder")
        monkeypatch.delenv(key)
    groq_client._load_dotenv(tmp_path)
    valid_value = os.environ.get("FRC057_VALID")
    preserved_value = os.environ.get("exported_at")
    renamed_value = os.environ.get("ed_at")
    assert valid_value == "2"
    assert renamed_value == "1"
    assert preserved_value == "1", (
        "exported_at was renamed to ed_at by removeprefix('export')")

