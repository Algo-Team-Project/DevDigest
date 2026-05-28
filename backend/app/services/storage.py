from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import Any

from app.models.domain import DocumentChunk, DocumentRecord


class StorageService:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = Lock()

    def has_document(self, document_id: str) -> bool:
        return document_id in self._read()["documents"]

    def get_document(self, document_id: str) -> DocumentRecord | None:
        payload = self._read()["documents"].get(document_id)
        if payload is None:
            return None
        return self._record_from_dict(payload)

    def save_document(self, document: DocumentRecord) -> None:
        with self._lock:
            database = self._read()
            database["documents"][document.document_id] = self._record_to_dict(document)
            self._write(database)

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"documents": {}}

        with self.path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        if not isinstance(payload, dict) or not isinstance(payload.get("documents"), dict):
            return {"documents": {}}
        return payload

    def _write(self, payload: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.path.with_suffix(f"{self.path.suffix}.tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)
        temporary_path.replace(self.path)

    @staticmethod
    def _record_to_dict(document: DocumentRecord) -> dict[str, Any]:
        return {
            "document_id": document.document_id,
            "title": document.title,
            "content": document.content,
            "created_at": document.created_at,
            "chunks": [
                {
                    "index": chunk.index,
                    "content": chunk.content,
                    "section_title": chunk.section_title,
                }
                for chunk in document.chunks
            ],
        }

    @staticmethod
    def _record_from_dict(payload: dict[str, Any]) -> DocumentRecord:
        return DocumentRecord(
            document_id=payload["document_id"],
            title=payload["title"],
            content=payload["content"],
            created_at=payload["created_at"],
            chunks=[
                DocumentChunk(
                    index=chunk["index"],
                    content=chunk["content"],
                    section_title=chunk.get("section_title"),
                )
                for chunk in payload.get("chunks", [])
            ],
        )

