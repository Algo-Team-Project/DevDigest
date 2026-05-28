# DevDigest Roadmap

## Project Goal

DevDigest is a web-based developer document assistant that helps users summarize, classify, question, and understand technical documents faster.

The MVP focuses on text and Markdown documents, with Solar used for LLM-based reasoning and backend algorithms used for chunking, retrieval, ranking, caching, and duplicate detection.

## Architecture Direction

```text
React Frontend
  -> FastAPI Backend
    -> Document Processing Service
    -> Chunking Service
    -> Retrieval / Ranking Service
    -> Solar LLM Service
    -> Local Storage / Cache
```

## Why This Architecture

The frontend is responsible for the user experience: document input, summaries, Q&A, classifications, and recommendations.

The backend is responsible for document processing, algorithmic logic, cache management, and Solar API calls. This keeps the API key protected, makes the system easier to test, and allows the LLM provider or ranking algorithm to be replaced later without rewriting the whole application.

This service-oriented structure is preferable to putting all logic in a single API route because each part of the pipeline has a clear responsibility. Document storage, chunking, retrieval, and LLM calls can evolve independently while keeping the MVP simple.

## MVP Scope

### Included

- Text and Markdown input
- Document hashing for duplicate detection
- Greedy document chunking
- Keyword-based search and ranking
- Solar-powered summary generation
- Solar-powered Q&A
- Document classification
- Recommendation generation
- Local cache or lightweight storage
- Simple React interface
- README with setup instructions and screenshots

### Excluded From MVP

- PDF parsing
- Semantic embeddings
- User authentication
- Public deployment
- Advanced document version comparison
- Graph-based recommendation paths

These features can be added after the MVP is stable.

## Phase 1: Project Setup

### Goals

Prepare the repository, define the structure, and create a working frontend/backend base.

### Tasks

- Create public GitHub repository
- Define project structure
- Set up FastAPI backend
- Set up React frontend
- Configure environment variables
- Add `.env.example`
- Add basic README
- Create initial API health check
- Confirm Solar API access

### Deliverables

- Running React app
- Running FastAPI server
- Backend health endpoint
- Basic setup documentation

## Phase 2: Document Input and Storage

### Goals

Allow users to submit documents and store processed document metadata.

### Tasks

- Add text/Markdown input in frontend
- Create document submission API
- Generate `document_id` using a hash of document content
- Detect duplicate documents
- Store raw document and metadata locally
- Return document metadata to frontend

### Algorithm Concepts

- Hashing
- Duplicate detection
- Cache key generation

### Deliverables

- User can submit a document
- Backend returns stable document ID
- Duplicate documents are detected

## Phase 3: Document Chunking

### Goals

Split long documents into manageable chunks for search and LLM input.

### Tasks

- Implement greedy chunking
- Preserve section titles when possible
- Store chunk index, content, and metadata
- Add chunk size configuration
- Add tests for chunking behavior

### Algorithm Concepts

- Greedy algorithm
- Text segmentation
- Sequential processing

### Deliverables

- Documents are split into chunks
- Chunks can be retrieved by document ID
- Chunking logic is testable without Solar

## Phase 4: Search and Ranking

### Goals

Retrieve the most relevant chunks before sending context to Solar.

### Tasks

- Implement keyword extraction from user questions
- Score chunks based on keyword overlap
- Sort chunks by relevance score
- Return top-k chunks
- Add an API endpoint for retrieval debugging

### Algorithm Concepts

- Searching
- Sorting
- Scoring
- Top-k selection

### Deliverables

- User questions retrieve relevant chunks
- Backend sends only useful context to Solar
- Ranking logic is explainable in the report

## Phase 5: Solar LLM Integration

### Goals

Use Solar for summaries, Q&A, classification, and recommendations.

### Tasks

- Create `SolarService`
- Add prompt templates
- Implement short summary generation
- Implement detailed summary generation
- Implement key term extraction
- Implement Q&A using top-ranked chunks
- Implement document classification
- Implement recommendation generation
- Add error handling for Solar failures

### Deliverables

- Solar generates summaries
- Solar answers document-specific questions
- Solar classifies document type and difficulty
- Solar suggests next actions

## Phase 6: Frontend Workspace

### Goals

Build a usable developer-focused interface.

### Tasks

- Create document input view
- Add summary panel
- Add Q&A chat panel
- Add classification panel
- Add recommendations panel
- Display loading and error states
- Show current document metadata
- Keep layout simple and readable

### Deliverables

- Functional document workspace
- User can upload or paste, summarize, ask questions, and view recommendations
- UI is ready for screenshots

## Phase 7: Documentation and Report

### Goals

Prepare final project documentation and explain the algorithmic contribution clearly.

### Tasks

- Write README setup instructions
- Add screenshots
- Document architecture
- Explain Solar integration
- Explain algorithms used
- Write development process document
- Prepare final technical report
- Prepare final presentation slides in English

### Deliverables

- README
- Technical report
- Development process document
- Final presentation slides

## Optional Phase 8: Extensions

### Possible Features

- PDF upload using Upstage document parsing
- Semantic search with embeddings
- Document version comparison using dynamic programming
- Graph-based section recommendation paths
- Persistent database
- Public deployment
- User history

These should only be started after the MVP is complete.

## Recommended Milestones

### Milestone 1: Working Skeleton

React and FastAPI run locally, with a basic health check and document input.

### Milestone 2: Algorithmic Pipeline

Documents are hashed, chunked, searched, scored, and ranked.

### Milestone 3: Solar-Powered Assistant

Summaries, Q&A, classification, and recommendations work through Solar.

### Milestone 4: Final MVP

The app is usable end-to-end with documentation, screenshots, and report material.

## Definition of Done for MVP

- A user can paste a technical document
- The backend generates a stable document ID
- The document is chunked and cached
- The user can generate summaries
- The user can ask questions about the document
- The system retrieves relevant chunks before calling Solar
- The system classifies the document
- The system recommends useful next steps
- The README explains how to run the project
- The report explains the architecture and algorithms

