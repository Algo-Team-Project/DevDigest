from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime

from app.models.domain import DocumentRecord, DocumentRegistration
from app.services.chunking import ChunkingService
from app.services.storage import StorageService


class DocumentService:
    def __init__(self, storage: StorageService, chunking: ChunkingService) -> None:
        self.storage = storage
        self.chunking = chunking

    def register(self, title: str | None, content: str) -> DocumentRegistration:
        normalized_content = normalize_document_content(content)
        if not normalized_content:
            raise ValueError("Document content cannot be empty.")

        document_id = hash_document_content(normalized_content)
        existing_document = self.storage.get_document(document_id)
        if existing_document is not None:
            return DocumentRegistration(document=existing_document, duplicate=True)

        document = DocumentRecord(
            document_id=document_id,
            title=resolve_document_title(title, normalized_content),
            content=normalized_content,
            chunks=self.chunking.chunk(normalized_content),
            created_at=datetime.now(UTC).isoformat(),
        )
        self.storage.save_document(document)
        return DocumentRegistration(document=document, duplicate=False)

    def get(self, document_id: str) -> DocumentRecord | None:
        return self.storage.get_document(document_id)


def normalize_document_content(content: str) -> str:
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in normalized.split("\n")]
    return "\n".join(lines).strip()


def hash_document_content(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def resolve_document_title(title: str | None, content: str) -> str:
    if title and title.strip():
        return title.strip()

    for line in content.splitlines():
        heading_match = re.match(r"^#{1,6}\s+(.+)$", line.strip())
        if heading_match:
            return heading_match.group(1).strip()[:120]

    first_line = next((line.strip() for line in content.splitlines() if line.strip()), "")
    if first_line:
        return first_line[:80]

    return "Untitled document"

