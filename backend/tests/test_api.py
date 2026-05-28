from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services.container import build_services


def test_health_endpoint(tmp_path: Path) -> None:
    client = make_client(tmp_path)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "devdigest-api"}


def test_document_creation_and_duplicate_detection(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    payload = {"title": "API Guide", "content": "# API\n\nEndpoints return JSON responses."}

    first = client.post("/api/documents", json=payload)
    second = client.post("/api/documents", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["duplicate"] is False
    assert second.json()["duplicate"] is True
    assert first.json()["document_id"] == second.json()["document_id"]


def test_summary_question_and_classification_endpoints_use_mock_fallback(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    created = client.post(
        "/api/documents",
        json={
            "title": "README",
            "content": "# Installation\n\nRun setup first.\n\n# API\n\nThe API returns request and response data.",
        },
    )
    document_id = created.json()["document_id"]

    summary = client.post(f"/api/documents/{document_id}/summary")
    question = client.post(
        f"/api/documents/{document_id}/ask",
        json={"question": "Which API response is mentioned?"},
    )
    classification = client.post(f"/api/documents/{document_id}/classify")

    assert summary.status_code == 200
    assert summary.json()["short_summary"]
    assert question.status_code == 200
    assert question.json()["answer"]
    assert question.json()["used_chunks"]
    assert classification.status_code == 200
    assert classification.json()["recommended_next_steps"]


def make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        upstage_api_key=None,
        upstage_base_url="https://api.upstage.ai/v1",
        upstage_model="solar-pro3",
        use_mock_llm=True,
        storage_path=tmp_path / "devdigest.json",
        chunk_max_chars=1200,
    )
    app = create_app(services=build_services(settings))
    return TestClient(app)
