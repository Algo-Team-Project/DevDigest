from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str


class DocumentCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=120)
    content: str = Field(min_length=1)


class DocumentCreateResponse(BaseModel):
    document_id: str
    title: str
    duplicate: bool
    chunk_count: int


class SummaryResponse(BaseModel):
    short_summary: str
    detailed_summary: str
    key_terms: list[str]
    important_points: list[str]


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class UsedChunkResponse(BaseModel):
    index: int
    score: float
    preview: str


class QuestionResponse(BaseModel):
    answer: str
    used_chunks: list[UsedChunkResponse]


class ClassificationResponse(BaseModel):
    document_type: str
    difficulty: str
    missing_information: list[str]
    recommended_next_steps: list[str]

