"""FRC-026: both successful and failed HTTP replies need secret redaction."""
import io
import json
from pathlib import Path
import urllib.error

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-026", raises=AssertionError)
@pytest.mark.parametrize("http_error", [False, True])
def test_response_log_redacts_secrets(tmp_path, monkeypatch, http_error):
    # Block the client's import-time dotenv search; use a synthetic API credential.
    is_file = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else is_file(p))
    from agent import groq_client as gc

    monkeypatch.setattr(gc, "_REQUEST_LOG", str(tmp_path / "requests.jsonl"))
    monkeypatch.setenv("FRC_TEST_KEY", "synthetic-key")
    secret = "FRC_SYNTHETIC_SECRET"
    text = f"token={secret}"

    def urlopen(*a, **kw):
        if http_error:
            raise urllib.error.HTTPError("https://example.invalid", 400, "bad", {}, io.BytesIO(text.encode()))
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": text}}]}).encode())

    monkeypatch.setattr(gc.urllib.request, "urlopen", urlopen)
    client = gc.GroqClient({"api_key_env": "FRC_TEST_KEY", "model": "test",
                            "endpoint": "https://example.invalid", "request_timeout_s": 1,
                            "max_tokens": 10, "fail_count_disable": 3, "temperature": 0,
                            "_redact_patterns": ["token"]})
    client.chat("test prompt")
    log = (tmp_path / "requests.jsonl").read_text(encoding="utf-8")
    assert secret not in log, log
