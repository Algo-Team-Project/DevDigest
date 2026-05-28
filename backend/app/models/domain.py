from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentChunk:
    index: int
    content: str
    section_title: str | None = None


@dataclass(frozen=True)
class DocumentRecord:
    document_id: str
    title: str
    content: str
    chunks: list[DocumentChunk]
    created_at: str


@dataclass(frozen=True)
class DocumentRegistration:
    document: DocumentRecord
    duplicate: bool


@dataclass(frozen=True)
class RankedChunk:
    chunk: DocumentChunk
    score: float

