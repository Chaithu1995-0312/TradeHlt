"""Who may call the control plane, which files it may serve or list, and what its log may hold.

The server has no authentication, so it relies on being reachable only from this machine.
A browser on this machine can still be steered at it by any website, so every request must
name a loopback Host (blocks DNS rebinding) and, when it carries an Origin, a loopback
Origin on this server's port (blocks cross-site reads and writes). Requests without an
Origin (scripts, curl, plain page navigation) are allowed.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
_DEFAULT_PORTS = {"http": 80, "https": 443}


def _loopback_port(url: str) -> int | None:
    """Port of a bare ``scheme://loopback-host[:port]`` string, else None."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in _DEFAULT_PORTS or "@" in parts.netloc:
        return None
    if parts.path or parts.query or parts.fragment:
        return None
    if parts.hostname not in LOOPBACK_HOSTS:
        return None
    return _DEFAULT_PORTS[parts.scheme] if port is None else port


def origin_allowed(origin: str | None, host: str | None, server_port: int) -> bool:
    """True for a loopback Origin on the listening port or the port named in Host.

    ``null`` is refused: file:// pages send it, but so do sandboxed frames on any website.
    """
    if not origin:
        return False
    port = _loopback_port(origin)
    if port is None:
        return False
    return port in (server_port, _loopback_port("http://" + (host or "")))


def refusal(host: str | None, origin: str | None, server_port: int) -> str | None:
    """Why a request must be refused, or None when it may proceed."""
    if not host or _loopback_port("http://" + host) is None:
        return "Request Host must be localhost, 127.0.0.1 or [::1]."
    if origin is not None and not origin_allowed(origin, host, server_port):
        return "Cross-origin requests are refused."
    return None


def resolve_ui_file(repo_root: Path, url_path: str) -> Path | None:
    """Filesystem target of a /ui_kits/ URL path, or None if it leaves ui_kits/."""
    try:
        base = (repo_root / "ui_kits").resolve()
        target = (repo_root / url_path.lstrip("/")).resolve()
    except (OSError, ValueError):
        return None
    return target if target.is_relative_to(base) else None


def glob_files(repo_root: Path, pattern: str) -> list[str]:
    """Repo-relative files matching ``pattern``; nothing outside ``repo_root`` is listed.

    A pattern with a ``..`` segment, a drive or a leading slash is refused outright, and
    each match is resolved so a symlink cannot point the listing elsewhere.
    """
    parts = pattern.replace("\\", "/").split("/")
    if not pattern or pattern.startswith(("/", "\\")) or ":" in pattern or ".." in parts:
        return []
    root = repo_root.resolve()
    matches: list[str] = []
    for path in repo_root.glob(pattern):
        try:
            if path.is_file() and path.resolve().is_relative_to(root):
                matches.append(path.relative_to(repo_root).as_posix())
        except (OSError, ValueError):
            continue
    return sorted(matches)


_SECRET_KEYS = frozenset({"token", "api_key", "password", "secret"})


def redact(payload):
    """Copy of a JSON payload with secret-named fields masked, for the request log."""
    if isinstance(payload, dict):
        return {
            k: "<redacted>" if str(k).lower() in _SECRET_KEYS else redact(v)
            for k, v in payload.items()
        }
    if isinstance(payload, list):
        return [redact(v) for v in payload]
    return payload
