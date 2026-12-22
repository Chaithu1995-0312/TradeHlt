"""Local-only model adapters: the llama_gate BitNet completion protocol (default) or Ollama."""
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


def ollama_spec(url, model):
    """Validate an opt-in loopback Ollama endpoint (the default backend is BitNet via llama_gate)."""
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", model):
        raise ValueError("Invalid Ollama model name")
    parts = urlsplit(url)
    if (parts.scheme != "http" or parts.hostname not in ("localhost", "127.0.0.1", "::1")
            or parts.username is not None or parts.path not in ("", "/") or parts.query or parts.fragment):
        raise ValueError("Expected loopback HTTP Ollama URL without credentials or path")
    return {"provider": "local_ollama", "host": "127.0.0.1" if parts.hostname == "localhost" else parts.hostname,
            "port": parts.port or 11434, "model": model}


def ollama_completion(spec, gate, system, task, timeout):
    """Ollama /api/chat with the same sampling settings as llama_gate in the active config."""
    payload = {"model": spec["model"], "stream": False, "format": "json",
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": task}],
               "options": {"temperature": gate["chat_temperature"], "num_predict": gate["chat_max_tokens"],
                           "stop": gate["chat_stop_sequences"]}}
    conn = http.client.HTTPConnection(spec["host"], spec["port"], timeout=timeout)
    try:
        conn.request("POST", "/api/chat", json.dumps(payload).encode(), {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Ollama returned HTTP {response.status}")
        raw = response.read(1048577)
        if len(raw) > 1048576:
            raise ValueError("Local model response too large")
        message = parse(raw.decode("utf-8")).get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Local model returned no text")
        return content.strip()
    finally:
        conn.close()


def complete(gate, system, task, timeout, spec=None):
    """One call site for both local backends; spec None keeps the BitNet llama_gate default."""
    if spec is None:
        return local_completion(gate, system, task, timeout)
    return ollama_completion(spec, gate, system, task, timeout)


def provider(spec):
    return "local_llama_gate" if spec is None else spec["provider"]


def described(spec):
    return {"provider": provider(spec)} if spec is None else {"provider": spec["provider"], "model": spec["model"]}
