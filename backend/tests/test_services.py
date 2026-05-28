from __future__ import annotations

from pathlib import Path

from app.core.config import Settings
from app.models.domain import DocumentChunk
from app.services.chunking import ChunkingService
from app.services.container import build_services
from app.services.document_service import hash_document_content, normalize_document_content
from app.services.retrieval import RetrievalService
from app.services.solar import SolarService


def test_document_hashing_is_stable() -> None:
    first = normalize_document_content("Hello\r\nWorld  \n")
    second = normalize_document_content("Hello\nWorld")

    assert first == second
    assert hash_document_content(first) == hash_document_content(second)


def test_duplicate_detection_uses_document_hash(tmp_path: Path) -> None:
    services = build_services(make_settings(tmp_path))

    first = services.documents.register("Doc", "# Setup\n\nInstall the package.")
    second = services.documents.register("Another title", "# Setup\n\nInstall the package.")

    assert first.duplicate is False
    assert second.duplicate is True
    assert first.document.document_id == second.document.document_id


def test_greedy_chunking_respects_max_size_where_possible() -> None:
    chunker = ChunkingService(max_chars=320)
    content = "\n\n".join(
        [
            "# API",
            "Endpoint request response authentication token.",
            "Configuration values and setup instructions.",
            "Usage examples and implementation notes.",
        ]
    )

    chunks = chunker.chunk(content)

    assert chunks
    assert all(len(chunk.content) <= 320 for chunk in chunks)
    assert chunks[0].section_title == "API"


def test_retrieval_ranks_matching_chunks_higher() -> None:
    retrieval = RetrievalService()
    chunks = [
        DocumentChunk(index=0, content="Installation and setup instructions."),
        DocumentChunk(index=1, content="API endpoints include request and response schemas."),
    ]

    ranked = retrieval.rank("Which API endpoints are mentioned?", chunks, top_k=2)

    assert ranked[0].chunk.index == 1
    assert ranked[0].score > ranked[1].score


def test_mock_solar_service_returns_valid_shapes(tmp_path: Path) -> None:
    solar = SolarService(make_settings(tmp_path))
    chunks = [
        DocumentChunk(index=0, content="# API\n\nThe API exposes request and response schemas.", section_title="API"),
    ]

    summary = solar.summarize("API Guide", chunks)
    answer = solar.answer("Which API details exist?", RetrievalService().rank("API details", chunks))
    classification = solar.classify("API Guide", chunks)

    assert summary.short_summary
    assert summary.key_terms
    assert answer
    assert classification.document_type == "API documentation"


def make_settings(tmp_path: Path) -> Settings:
    return Settings(
        upstage_api_key=None,
        upstage_base_url="https://api.upstage.ai/v1",
        upstage_model="solar-pro3",
        use_mock_llm=True,
        storage_path=tmp_path / "devdigest.json",
        chunk_max_chars=1200,
    )
