from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

from app.core.config import Settings
from app.models.domain import DocumentChunk, RankedChunk
from app.models.schemas import ClassificationResponse, SummaryResponse
from app.services.retrieval import tokenize


SUMMARY_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "short_summary": {"type": "string"},
        "detailed_summary": {"type": "string"},
        "key_terms": {"type": "array", "items": {"type": "string"}},
        "important_points": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["short_summary", "detailed_summary", "key_terms", "important_points"],
}

ANSWER_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
}

CLASSIFICATION_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "document_type": {"type": "string"},
        "difficulty": {"type": "string"},
        "missing_information": {"type": "array", "items": {"type": "string"}},
        "recommended_next_steps": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["document_type", "difficulty", "missing_information", "recommended_next_steps"],
}


class SolarService:
    """LLM service supporting mock, Solar, and Ollama providers."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def summarize(self, title: str, chunks: list[DocumentChunk]) -> SummaryResponse:
        if self.settings.should_use_mock_llm:
            return self._mock_summary(title, chunks)

        payload = self._chat_json(
            system="You summarize technical documents for developers. Return valid JSON only.",
            user=(
                "Create a developer-focused summary for this document.\n"
                "Return exactly one JSON object with these keys: "
                "short_summary, detailed_summary, key_terms, important_points.\n"
                "Do not return a JSON schema. Fill the fields with real content from the document.\n"
                f"Title: {title}\n\n"
                f"Document context:\n{self._context_from_chunks(chunks)}"
            ),
            json_schema=SUMMARY_JSON_SCHEMA,
        )
        return SummaryResponse.model_validate(
            extract_object_with_keys(payload, set(SUMMARY_JSON_SCHEMA["required"]))
        )

    def answer(self, question: str, ranked_chunks: list[RankedChunk]) -> str:
        if self.settings.should_use_mock_llm:
            return self._mock_answer(question, ranked_chunks)

        context = self._context_from_chunks([item.chunk for item in ranked_chunks])
        payload = self._chat_json(
            system="You answer questions using only the provided document context. Return valid JSON only.",
            user=(
                "Return exactly one JSON object with the key: answer.\n"
                f"Question: {question}\n\n"
                f"Relevant document context:\n{context}"
            ),
            json_schema=ANSWER_JSON_SCHEMA,
        )
        answer_payload = extract_object_with_keys(payload, set(ANSWER_JSON_SCHEMA["required"]))
        answer = answer_payload.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("LLM response did not include an answer.")
        return answer.strip()

    def classify(self, title: str, chunks: list[DocumentChunk]) -> ClassificationResponse:
        if self.settings.should_use_mock_llm:
            return self._mock_classification(title, chunks)

        payload = self._chat_json(
            system="You classify technical documents for developers. Return valid JSON only.",
            user=(
                "Classify this technical document and recommend next actions.\n"
                "Return exactly one JSON object with these keys: "
                "document_type, difficulty, missing_information, recommended_next_steps.\n"
                "Do not return a JSON schema. Fill the fields with real content from the document.\n"
                f"Title: {title}\n\n"
                f"Document context:\n{self._context_from_chunks(chunks)}"
            ),
            json_schema=CLASSIFICATION_JSON_SCHEMA,
        )
        return ClassificationResponse.model_validate(
            extract_object_with_keys(payload, set(CLASSIFICATION_JSON_SCHEMA["required"]))
        )

    def _chat_json(
        self,
        system: str,
        user: str,
        json_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self.settings.active_llm_provider == "ollama":
            return self._ollama_chat_json(system=system, user=user, json_schema=json_schema)
        return self._openai_compatible_chat_json(system=system, user=user)

    def _openai_compatible_chat_json(self, system: str, user: str) -> dict[str, Any]:
        from openai import OpenAI

        provider = self.settings.active_llm_provider
        api_key = self.settings.active_llm_api_key
        if not api_key:
            raise ValueError("UPSTAGE_API_KEY is required when LLM_PROVIDER=solar.")

        client = OpenAI(
            api_key=api_key,
            base_url=self.settings.active_llm_base_url,
        )
        completion = client.chat.completions.create(
            model=self.settings.active_llm_model,
            messages=[
                {"role": "system", "content": provider_system_prompt(provider, system)},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
        )
        content = completion.choices[0].message.content or ""
        return parse_json_object(content)

    def _ollama_chat_json(
        self,
        system: str,
        user: str,
        json_schema: dict[str, Any] | None,
    ) -> dict[str, Any]:
        import httpx

        response = httpx.post(
            ollama_chat_url(self.settings.ollama_base_url),
            json={
                "model": self.settings.ollama_model,
                "messages": [
                    {"role": "system", "content": provider_system_prompt("ollama", system)},
                    {"role": "user", "content": user},
                ],
                "stream": False,
                "format": json_schema or "json",
                "options": {"temperature": 0.2},
            },
            timeout=90.0,
        )
        response.raise_for_status()

        payload = response.json()
        content = payload.get("message", {}).get("content", "")
        if not isinstance(content, str):
            raise ValueError("Ollama response did not include message content.")
        return parse_json_object(content)

    def _mock_summary(self, title: str, chunks: list[DocumentChunk]) -> SummaryResponse:
        text = self._plain_text(chunks)
        sentences = split_sentences(text)
        key_terms = top_terms(text, limit=8)
        headings = [chunk.section_title for chunk in chunks if chunk.section_title]
        important_points = unique_non_empty([*headings[:3], *sentences[:3]])[:5]

        short_summary = sentences[0] if sentences else f"{title} is a technical document."
        detailed_summary = " ".join(sentences[:4]) if sentences else short_summary

        return SummaryResponse(
            short_summary=short_summary,
            detailed_summary=detailed_summary,
            key_terms=key_terms,
            important_points=important_points or ["Review the main document sections before implementation."],
        )

    def _mock_answer(self, question: str, ranked_chunks: list[RankedChunk]) -> str:
        if not ranked_chunks:
            return "No relevant document section was found for this question."

        best = ranked_chunks[0].chunk
        question_terms = set(tokenize(question))
        implement_intent = {"implement", "first", "start", "build"}.intersection(question_terms)

        if implement_intent:
            return (
                "Start with the highest-priority section found in the document: "
                f"{preview_text(best.content, 260)}"
            )

        return (
            "Based on the most relevant document section, the answer is grounded in this passage: "
            f"{preview_text(best.content, 300)}"
        )

    def _mock_classification(self, title: str, chunks: list[DocumentChunk]) -> ClassificationResponse:
        text = f"{title}\n{self._plain_text(chunks)}"
        lowered = text.lower()
        word_count = len(tokenize(text))

        if any(term in lowered for term in ["endpoint", "api", "request", "response"]):
            document_type = "API documentation"
        elif any(term in lowered for term in ["install", "setup", "usage", "readme"]):
            document_type = "README"
        elif any(term in lowered for term in ["requirement", "shall", "specification"]):
            document_type = "Specification"
        elif any(term in lowered for term in ["assignment", "week", "deliverable"]):
            document_type = "Assignment"
        else:
            document_type = "Technical document"

        if word_count > 1800:
            difficulty = "high"
        elif word_count > 700:
            difficulty = "medium"
        else:
            difficulty = "low"

        missing_information = []
        if "install" not in lowered and "setup" not in lowered:
            missing_information.append("Installation or setup steps are not explicit.")
        if "example" not in lowered:
            missing_information.append("Concrete examples are limited or missing.")
        if "requirement" not in lowered and "must" not in lowered:
            missing_information.append("Mandatory requirements are not clearly labeled.")

        recommended_next_steps = [
            "Review the highest-ranked sections before implementation.",
            "Extract unclear requirements into a short checklist.",
            "Ask targeted questions about endpoints, inputs, outputs, or setup steps.",
        ]

        return ClassificationResponse(
            document_type=document_type,
            difficulty=difficulty,
            missing_information=missing_information or ["No major missing information was detected by the mock classifier."],
            recommended_next_steps=recommended_next_steps,
        )

    @staticmethod
    def _context_from_chunks(chunks: list[DocumentChunk], max_chars: int = 6500) -> str:
        sections: list[str] = []
        total = 0
        for chunk in chunks:
            heading = f"[Chunk {chunk.index}"
            if chunk.section_title:
                heading += f" | {chunk.section_title}"
            heading += "]"
            block = f"{heading}\n{chunk.content}"
            if total + len(block) > max_chars:
                break
            sections.append(block)
            total += len(block)
        return "\n\n".join(sections)

    @staticmethod
    def _plain_text(chunks: list[DocumentChunk]) -> str:
        return "\n\n".join(chunk.content for chunk in chunks)


def parse_json_object(content: str) -> dict[str, Any]:
    cleaned = content.strip()
    fence_match = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("LLM response did not contain a JSON object.")

    payload = json.loads(cleaned[start : end + 1])
    if not isinstance(payload, dict):
        raise ValueError("LLM response JSON must be an object.")
    return payload


def provider_system_prompt(provider: str, system: str) -> str:
    if provider == "ollama":
        return (
            f"{system} Do not include markdown fences, commentary, examples, schemas, "
            "or text outside the final JSON object."
        )
    return system


def ollama_chat_url(base_url: str) -> str:
    normalized = base_url.rstrip("/")
    for suffix in ("/v1", "/api"):
        if normalized.endswith(suffix):
            normalized = normalized[: -len(suffix)]
            break
    return f"{normalized}/api/chat"


def extract_object_with_keys(payload: dict[str, Any], required_keys: set[str]) -> dict[str, Any]:
    if required_keys.issubset(payload.keys()):
        return payload

    for value in payload.values():
        if isinstance(value, dict):
            nested = extract_object_with_keys(value, required_keys)
            if required_keys.issubset(nested.keys()):
                return nested

    return payload


def split_sentences(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    sentences = re.split(r"(?<=[.!?])\s+", normalized)
    return [sentence.strip() for sentence in sentences if sentence.strip()]


def top_terms(text: str, limit: int) -> list[str]:
    counts = Counter(tokenize(text))
    return [term for term, _ in counts.most_common(limit)]


def unique_non_empty(values: list[str | None]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if not value:
            continue
        normalized = value.strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def preview_text(text: str, max_chars: int) -> str:
    normalized = re.sub(r"\s+", " ", text).strip()
    if len(normalized) <= max_chars:
        return normalized
    return normalized[: max_chars - 3].rstrip() + "..."
