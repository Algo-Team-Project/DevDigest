# DevDigest

DevDigest is a local web application that helps developers summarize, classify, question, and understand technical documents faster.

The V1 MVP supports text and Markdown documents. It uses a FastAPI backend for document processing, ranking, local storage, and LLM calls, while the React frontend provides the document workspace.

## Architecture

```text
React Frontend
  -> FastAPI Backend
    -> DocumentService
    -> ChunkingService
    -> RetrievalService
    -> LLMService
    -> StorageService
```

The backend owns external LLM configuration and the document pipeline. This keeps API keys hidden from the browser, makes the algorithms testable without an LLM, and allows the LLM provider or ranking strategy to change later behind one service boundary.

## Features

- Text and Markdown document input
- SHA-256 document hashing and duplicate detection
- Greedy paragraph-based chunking
- Keyword search, scoring, sorting, and top-k retrieval
- Mock, Solar, or Ollama-backed summaries, Q&A, classification, and recommendations
- Mock LLM fallback for local development without an external model
- Local JSON storage for the MVP

## Backend Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend uses `LLM_PROVIDER` to choose the LLM backend:

```env
LLM_PROVIDER=mock
```

Use Solar:

```env
LLM_PROVIDER=solar
UPSTAGE_API_KEY=your_api_key
UPSTAGE_BASE_URL=https://api.upstage.ai/v1
UPSTAGE_MODEL=solar-pro3
```

Use Ollama locally:

```bash
ollama serve
ollama pull mistral
```

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
OLLAMA_MODEL=mistral
```

`DEV_DIGEST_USE_MOCK_LLM` is still supported for compatibility when `LLM_PROVIDER` is not set. Prefer `LLM_PROVIDER` for new configuration.

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal, usually `http://127.0.0.1:5173`.

## Tests

```bash
source .venv/bin/activate
cd backend
pytest
```

## API

Base path: `/api`.

- `GET /api/health`
- `POST /api/documents`
- `POST /api/documents/{document_id}/summary`
- `POST /api/documents/{document_id}/ask`
- `POST /api/documents/{document_id}/classify`

See `ROADMAP.md` for the project roadmap and future extensions.
