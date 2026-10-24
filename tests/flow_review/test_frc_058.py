"""FRC-058: quoted dotenv credentials must retain literal hash characters."""
import os
from pathlib import Path
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-058", raises=AssertionError)
def test_quoted_dotenv_hash_is_preserved(sandbox, monkeypatch):
    from agent.groq_client import _load_dotenv
    key = "FRC058_SYNTHETIC_KEY"
    monkeypatch.delenv(key, raising=False)
    # Undo the fixture's dotenv guard only for this synthetic file.
    dotenv = sandbox / ".env"
    dotenv.write_text(key + '=\"ab#cd\"\n', encoding="utf-8")
    monkeypatch.setattr(Path, "is_file", lambda p: p == dotenv)
    _load_dotenv(sandbox)
    actual = os.environ.pop(key, None)
    assert actual == "ab#cd"
