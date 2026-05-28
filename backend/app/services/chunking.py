from __future__ import annotations

import re

from app.models.domain import DocumentChunk


class ChunkingService:
    def __init__(self, max_chars: int = 1200) -> None:
        if max_chars < 300:
            raise ValueError("max_chars must be at least 300")
        self.max_chars = max_chars

    def chunk(self, content: str) -> list[DocumentChunk]:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", content) if part.strip()]
        chunks: list[DocumentChunk] = []
        buffer: list[str] = []
        buffer_section: str | None = None
        current_section: str | None = None

        def flush() -> None:
            nonlocal buffer, buffer_section
            if not buffer:
                return
            chunk_content = "\n\n".join(buffer).strip()
            chunks.append(
                DocumentChunk(
                    index=len(chunks),
                    content=chunk_content,
                    section_title=buffer_section,
                )
            )
            buffer = []
            buffer_section = None

        for paragraph in paragraphs:
            heading = self._extract_heading(paragraph)
            if heading is not None:
                current_section = heading

            pieces = self._split_oversized_paragraph(paragraph)
            for piece in pieces:
                piece_len = len(piece)
                buffer_len = len("\n\n".join(buffer))
                next_len = buffer_len + piece_len + (2 if buffer else 0)

                if buffer and next_len > self.max_chars:
                    flush()

                if not buffer:
                    buffer_section = current_section
                buffer.append(piece)

        flush()
        return chunks

    def _split_oversized_paragraph(self, paragraph: str) -> list[str]:
        if len(paragraph) <= self.max_chars:
            return [paragraph]

        words = paragraph.split()
        pieces: list[str] = []
        buffer: list[str] = []

        for word in words:
            candidate = " ".join([*buffer, word])
            if buffer and len(candidate) > self.max_chars:
                pieces.append(" ".join(buffer))
                buffer = [word]
            else:
                buffer.append(word)

        if buffer:
            pieces.append(" ".join(buffer))

        return pieces

    @staticmethod
    def _extract_heading(paragraph: str) -> str | None:
        first_line = paragraph.splitlines()[0].strip()
        match = re.match(r"^#{1,6}\s+(.+)$", first_line)
        if not match:
            return None
        return match.group(1).strip()

