"""Local-only adapter for the llama_gate BitNet completion protocol."""
import http.client
import json
import re
from urllib.parse import urlsplit

from .evidence import digest, parse


def configuration(root):
    registry = root / "configs" / "production"
    version = (registry / "ACTIVE_VERSION").read_text(encoding="utf-8-sig").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", version):
        raise ValueError("Invalid ACTIVE_VERSION")
    raw = (registry / (version + ".json")).read_bytes()
    gate = json.loads(raw.decode("utf-8-sig"))["llama_gate"]
    return gate, {"active_version": version, "config_sha256": digest(raw)}


def local_completion(gate, system, task, timeout):
    url = urlsplit(gate["server_url"])
    if (url.scheme != "http" or url.hostname not in ("localhost", "127.0.0.1", "::1")
            or url.username is not None or url.query or url.fragment):
        raise ValueError("Expected loopback HTTP llama_gate.server_url without credentials")
    host = "127.0.0.1" if url.hostname == "localhost" else url.hostname
    payload = {
        "prompt": f"<|system|>\n{system}\n<|user|>\n{task}\n<|assistant|>",
        "n_predict": gate["chat_max_tokens"], "temperature": gate["chat_temperature"],
        "stop": gate["chat_stop_sequences"], "cache_prompt": False,
    }
    conn = http.client.HTTPConnection(host, url.port or 80, timeout=timeout)
    try:
        conn.request("POST", url.path or "/", json.dumps(payload).encode(),
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Local model returned HTTP {response.status}")
        raw = response.read(1048577)
        if len(raw) > 1048576:
            raise ValueError("Local model response too large")
        content = parse(raw.decode("utf-8"))["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Local model returned no text")
        return content.strip()
    finally:
        conn.close()
