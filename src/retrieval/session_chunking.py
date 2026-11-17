"""
retrieval/session_chunking.py — Turn-aware chunking for LLM sessions.

Splits a session Document (raw JSONL transcript) into one Chunk per
substantive message turn (user / assistant / tool), with a configurable
number of preceding turns prepended as context. Turn boundaries are preserved
so retrieval hits can be traced back to a specific speaker and turn index.

Each chunk carries metadata: source, session_id, turn_index, role, parent_uuid,
tool_names, title. The chunk heading is the speaker role.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from retrieval.chunking import Chunk
from retrieval.config import RetrievalConfig
from retrieval.corpus import Document


@dataclass
class SessionTurn:
    """One parsed message turn from a session transcript."""

    turn_index: int
    role: str            # "user" | "assistant" | "tool" | "attachment" | ...
    content: str         # the textual content of the turn
    parent_uuid: str = ""
    tool_names: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)


class SessionChunker:
    """Chunk a session transcript into per-turn Chunks with context overlap."""

    def __init__(self, config: RetrievalConfig) -> None:
        self.config = config
        self.context_turns = config.session_context_turns
        self.max_chars = config.session_chunk_max_chars

    # ── public API ──────────────────────────────────────────────────────

    def chunk(self, doc: Document) -> list[Chunk]:
        """Split a session Document into per-turn Chunks.

        Each chunk = one message turn, optionally prefixed by the previous
        `context_turns` turns for context. The first chunk also carries the
        session title as context.
        """
        turns = self._parse_turns(doc.content)
        if not turns:
            return []

        source = doc.metadata.get("source", "")
        session_id = doc.metadata.get("session_id", "")
        title = doc.metadata.get("title", "")
        project = doc.metadata.get("project", "")

        chunks: list[Chunk] = []
        for i, turn in enumerate(turns):
            context_parts: list[str] = []
            start = max(0, i - self.context_turns)
            for j in range(start, i):
                pt = turns[j]
                context_parts.append(f"[{pt.role}] {pt.content}")

            header = ""
            if i == 0 and title:
                header = f"Session: {title} (project={project}, source={source})"
            if header:
                context_parts.insert(0, header)

            text_parts = list(context_parts)
            text_parts.append(f"[{turn.role}] {turn.content}")
            text = "\n".join(text_parts)

            if len(text) > self.max_chars:
                text = text[: self.max_chars] + "\n… (truncated)"

            start_line = i + 1
            end_line = i + 1

            chunk_id = f"{doc.path}::turn-{i}"
            chunks.append(
                Chunk(
                    doc_path=doc.path,
                    domain=doc.truth_class,
                    chunk_id=chunk_id,
                    text=text,
                    start_line=start_line,
                    end_line=end_line,
                    heading=turn.role,
                    metadata={
                        **doc.metadata,
                        "turn_index": str(i),
                        "role": turn.role,
                        "parent_uuid": turn.parent_uuid,
                        "tool_names": ",".join(turn.tool_names),
                        "session_id": session_id,
                        "source": source,
                    },
                )
            )
        return chunks

    # ── internals ───────────────────────────────────────────────────────

    def _parse_turns(self, content: str) -> list[SessionTurn]:
        """Parse raw JSONL transcript text into SessionTurn objects."""
        turns: list[SessionTurn] = []
        turn_index = 0

        for line in content.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue

            msg_type = str(obj.get("type", ""))
            role = str(obj.get("role", "") or msg_type or "unknown")

            # Extract textual content.
            content = ""
            message = obj.get("message")
            if isinstance(message, dict):
                content = str(message.get("content", "") or "")
            if not content:
                content = str(obj.get("content", "") or "")

            # Skip non-substantive lines (queue operations, pure attachments
            # without text, pure title lines).
            if msg_type in ("queue-operation",):
                continue
            if msg_type in ("custom-title", "ai-title") and not content:
                continue
            if not content and msg_type not in ("user", "assistant"):
                continue

            parent_uuid = str(obj.get("parentUuid", "") or "")
            tool_names = self._extract_tool_names(obj)

            turns.append(
                SessionTurn(
                    turn_index=turn_index,
                    role=role,
                    content=content,
                    parent_uuid=parent_uuid,
                    tool_names=tool_names,
                    raw=obj,
                )
            )
            turn_index += 1

        return turns

    @staticmethod
    def _extract_tool_names(obj: dict[str, Any]) -> list[str]:
        """Extract tool names from an assistant message attachment."""
        names: list[str] = []
        attachment = obj.get("attachment")
        if isinstance(attachment, dict):
            added = attachment.get("addedNames")
            if isinstance(added, list):
                names.extend(str(n) for n in added)
        return names


def chunk_session(doc: Document, config: RetrievalConfig | None = None) -> list[Chunk]:
    """Convenience function to chunk a single session document."""
    from retrieval.config import build_default_config

    cfg = config or build_default_config()
    return SessionChunker(cfg).chunk(doc)
