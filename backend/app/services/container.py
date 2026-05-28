from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings
from app.services.chunking import ChunkingService
from app.services.document_service import DocumentService
from app.services.retrieval import RetrievalService
from app.services.solar import SolarService
from app.services.storage import StorageService


@dataclass(frozen=True)
class AppServices:
    documents: DocumentService
    retrieval: RetrievalService
    solar: SolarService


def build_services(settings: Settings | None = None) -> AppServices:
    resolved_settings = settings or Settings.from_env()
    storage = StorageService(resolved_settings.storage_path)
    chunking = ChunkingService(max_chars=resolved_settings.chunk_max_chars)
    return AppServices(
        documents=DocumentService(storage=storage, chunking=chunking),
        retrieval=RetrievalService(),
        solar=SolarService(settings=resolved_settings),
    )

