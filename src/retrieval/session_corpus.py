"""
retrieval/session_corpus.py — LLM session discovery for truth-tier RAG.

Discovers LLM conversation exports outside the repo and converts them into
Document objects (truth_class=HISTORICAL) consumable by the standard
discover -> chunk -> index pipeline.

Supported sources:
  * Claude:   <user-home>/.claude/projects/<encoded-project>/<sessionId>.jsonl
              plain JSONL, one message per line.
  * Codex:    <user-home>/.codex/sessions/<year>/<month>/<day>/rollout-*.jsonl.zst
              zstd-compressed JSONL; skipped with a clear warning when zstd
              decompression is unavailable.

Sessions are point-in-time records: truth_class HISTORICAL (weight 0.55),
lifecycle LIVE (immutable transcripts). They are never production truth.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from retrieval.config import RetrievalConfig
from retrieval.corpus import Document

_SESSION_ID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)

_MAX_OUTPUT = 64 * 1024 * 1024  # 64 MB cap on a single decompressed session


@dataclass
class SessionRef:
    """A discovered session export file with provenance."""

    path: Path
    source: str            # "claude" | "codex"
    session_id: str
    project: str           # repo-relative path from the source root (display)
    title: str
    started_at: str        # ISO-8601, "" when unknown
    updated_at: str        # ISO-8601, "" when unknown
    message_count: int
    content_sha: str       # sha256 of the raw export file


class SessionCorpusDiscoverer:
    """Discover LLM session export files outside the repo."""

    def __init__(self, config: RetrievalConfig) -> None:
        self.config = config
        self._roots: list[Path] = []
        for src in config.session_sources:
            p = Path(src)
            if p.exists() and p.is_dir():
                self._roots.append(p)

    # ── public API ──────────────────────────────────────────────────────

    def discover(self) -> list[SessionRef]:
        """Return all session refs, newest first."""
        refs: list[SessionRef] = []
        for root in self._roots:
            source = self._detect_source(root)
            if source is None:
                continue
            for path in sorted(root.rglob("*")):
                if not path.is_file():
                    continue
                try:
                    rel = path.relative_to(root).as_posix()
                except ValueError:
                    rel = path.name
                ref = self._try_session(path, source, rel)
                if ref is not None:
                    refs.append(ref)
        refs.sort(key=lambda r: r.updated_at, reverse=True)
        return refs

    def discover_documents(self) -> list[Document]:
        """Discover sessions and convert each to a Document (truth_class HISTORICAL)."""
        docs: list[Document] = []
        for ref in self.discover():
            text = self._read_text(ref)
            if text is None:
                continue
            doc = Document(
                path=ref.path,
                truth_class="HISTORICAL",
                authority_rank=0,
                tier_rule=f"session.{ref.source}",
                content=text,
                content_sha=ref.content_sha,
                ids=(),
                metadata={
                    "filepath": str(ref.path),
                    "filename": ref.path.name,
                    "extension": ref.path.suffix,
                    "truth_class": "HISTORICAL",
                    "authority_rank": "0",
                    "tier_rule": f"session.{ref.source}",
                    "source": ref.source,
                    "session_id": ref.session_id,
                    "project": ref.project,
                    "title": ref.title,
                    "started_at": ref.started_at,
                    "updated_at": ref.updated_at,
                    "message_count": str(ref.message_count),
                },
            )
            docs.append(doc)
        return docs

    # ── helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _detect_source(root: Path) -> str | None:
        name = root.name.lower()
        if name == ".claude":
            return "claude"
        if name == ".codex":
            return "codex"
        return None

    def _try_session(self, path: Path, source: str, rel: str) -> SessionRef | None:
        """Attempt to parse a single export file into a SessionRef."""
        try:
            stat = path.stat()
            if stat.st_size > self.config.max_file_bytes:
                return None
            raw = path.read_bytes()
        except OSError:
            return None
        content_sha = hashlib.sha256(raw).hexdigest()

        if source == "claude":
            return self._parse_claude(path, rel, raw, content_sha)
        if source == "codex":
            return self._parse_codex(path, rel, raw, content_sha)
        return None

    def _parse_claude(
        self, path: Path, rel: str, raw: bytes, content_sha: str
    ) -> SessionRef | None:
        """Parse a Claude projects/<project>/<sessionId>.jsonl export."""
        try:
            text = raw.decode("utf-8", errors="replace")
        except (OSError, ValueError):
            return None

        session_id = ""
        project = rel
        title = ""
        started_at = ""
        updated_at = ""
        message_count = 0

        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            sid = str(obj.get("sessionId", "") or "")
            if sid and not session_id:
                session_id = sid
            msg_type = str(obj.get("type", ""))
            if msg_type in ("user", "assistant"):
                message_count += 1
            ts = str(obj.get("timestamp", ""))
            if ts:
                if not started_at or ts < started_at:
                    started_at = ts
                if not updated_at or ts > updated_at:
                    updated_at = ts
            if msg_type == "custom-title" and obj.get("customTitle"):
                title = str(obj["customTitle"])
            elif msg_type == "ai-title" and obj.get("aiTitle") and not title:
                title = str(obj["aiTitle"])

        if not session_id:
            session_id = path.stem
        if not title:
            title = f"claude:{rel}:{session_id[:8]}"
        if not updated_at:
            updated_at = started_at

        return SessionRef(
            path=path,
            source="claude",
            session_id=session_id,
            project=project,
            title=title,
            started_at=started_at,
            updated_at=updated_at,
            message_count=message_count,
            content_sha=content_sha,
        )

    def _parse_codex(
        self, path: Path, rel: str, raw: bytes, content_sha: str
    ) -> SessionRef | None:
        """Parse a Codex rollout-*.jsonl.zst export."""
        text = self._decompress_zst_bytes(raw)
        if text is None:
            return None

        session_id = ""
        project = rel
        title = f"codex:{rel}"
        started_at = ""
        updated_at = ""
        message_count = 0

        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            sid = str(
                obj.get("session_id", "")
                or obj.get("id", "")
                or obj.get("sessionId", "")
            )
            if sid and not session_id:
                session_id = sid
            msg_type = str(obj.get("type", "") or obj.get("role", "") or "")
            if msg_type:
                message_count += 1
            ts = (
                str(obj.get("timestamp", "") or obj.get("ts", "") or obj.get("time", ""))
            )
            if ts:
                if not started_at or ts < started_at:
                    started_at = ts
                if not updated_at or ts > updated_at:
                    updated_at = ts

        if not session_id:
            m = _SESSION_ID_RE.search(path.name)
            session_id = m.group(0) if m else path.stem
        if not updated_at:
            updated_at = started_at

        return SessionRef(
            path=path,
            source="codex",
            session_id=session_id,
            project=project,
            title=title,
            started_at=started_at,
            updated_at=updated_at,
            message_count=message_count,
            content_sha=content_sha,
        )

    def _read_text(self, ref: SessionRef) -> str | None:
        """Return decoded text, decompressing codex zst when possible."""
        if ref.source == "codex":
            return self._decompress_zst_bytes(ref.path.read_bytes())
        try:
            return ref.path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

    @staticmethod
    def _decompress_zst_bytes(raw: bytes) -> str | None:
        """Decompress a zstd frame; None when zstd is unavailable."""
        # Try the python zstandard module first.
        try:
            import zstandard  # type: ignore

            dctx = zstandard.ZstdDecompressor()
            return dctx.decompress(raw, max_output_size=_MAX_OUTPUT).decode(
                "utf-8", errors="replace"
            )
        except Exception:
            pass
        # Fall back to the zstd CLI via subprocess.
        try:
            proc = subprocess.run(
                ["zstd", "-d", "-c", "--force"],
                input=raw,
                capture_output=True,
            )
            if proc.returncode == 0:
                return proc.stdout.decode("utf-8", errors="replace")
        except (OSError, FileNotFoundError):
            pass
        return None
