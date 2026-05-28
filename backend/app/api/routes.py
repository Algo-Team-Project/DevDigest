from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status

from app.models.domain import RankedChunk
from app.models.schemas import (
    ClassificationResponse,
    DocumentCreateRequest,
    DocumentCreateResponse,
    HealthResponse,
    QuestionRequest,
    QuestionResponse,
    SummaryResponse,
    UsedChunkResponse,
)
from app.services.container import AppServices
from app.services.solar import preview_text


router = APIRouter()


def get_services(request: Request) -> AppServices:
    return request.app.state.services


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="devdigest-api")


@router.post("/documents", response_model=DocumentCreateResponse)
def create_document(payload: DocumentCreateRequest, request: Request) -> DocumentCreateResponse:
    services = get_services(request)
    try:
        registration = services.documents.register(title=payload.title, content=payload.content)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error

    document = registration.document
    return DocumentCreateResponse(
        document_id=document.document_id,
        title=document.title,
        duplicate=registration.duplicate,
        chunk_count=len(document.chunks),
    )


@router.post("/documents/{document_id}/summary", response_model=SummaryResponse)
def summarize_document(document_id: str, request: Request) -> SummaryResponse:
    services = get_services(request)
    document = services.documents.get(document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    try:
        return services.solar.summarize(title=document.title, chunks=document.chunks)
    except Exception as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error


@router.post("/documents/{document_id}/ask", response_model=QuestionResponse)
def ask_document(document_id: str, payload: QuestionRequest, request: Request) -> QuestionResponse:
    services = get_services(request)
    document = services.documents.get(document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    ranked_chunks = services.retrieval.rank(payload.question, document.chunks, top_k=4)
    try:
        answer = services.solar.answer(question=payload.question, ranked_chunks=ranked_chunks)
    except Exception as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    return QuestionResponse(
        answer=answer,
        used_chunks=[used_chunk_response(item) for item in ranked_chunks],
    )


@router.post("/documents/{document_id}/classify", response_model=ClassificationResponse)
def classify_document(document_id: str, request: Request) -> ClassificationResponse:
    services = get_services(request)
    document = services.documents.get(document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    try:
        return services.solar.classify(title=document.title, chunks=document.chunks)
    except Exception as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error


def used_chunk_response(item: RankedChunk) -> UsedChunkResponse:
    return UsedChunkResponse(
        index=item.chunk.index,
        score=round(item.score, 3),
        preview=preview_text(item.chunk.content, 220),
    )

