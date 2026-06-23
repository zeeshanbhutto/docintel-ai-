# DocIntel AI — Agentic RAG Document Intelligence Platform

DocIntel AI is a full-stack AI document intelligence platform that allows users to upload PDF documents, index them into a vector database, ask natural language questions, view grounded source chunks, and provide feedback on answers. The system uses an agentic RAG workflow with LangGraph, Qdrant vector search, FastAPI, Next.js, PostgreSQL, Docker, and Langfuse observability.

## Key Features

* PDF document upload and text extraction
* Document indexing using FastEmbed embeddings
* Vector search using Qdrant
* PostgreSQL storage for document metadata and chat history
* Natural language question answering over uploaded documents
* Groq/Gemini LLM provider support
* Agentic RAG workflow using LangGraph
* Source viewer for retrieved document chunks
* RAG quality guardrails with retrieval threshold and confidence label
* No-answer guardrail to reduce hallucinations
* Chat history per document
* User feedback using Helpful / Not Helpful scoring
* Langfuse tracing for RAG workflow observability
* Langfuse score tracking for human feedback
* Dockerized production setup with FastAPI, Next.js, PostgreSQL, and Qdrant

## Tech Stack

### Frontend

* Next.js
* React
* TypeScript
* CSS

### Backend

* Python
* FastAPI
* SQLAlchemy
* Pydantic Settings

### AI / LLM

* Groq LLM API
* Google Gemini API
* FastEmbed
* LangGraph
* Langfuse

### Data / Vector Search

* PostgreSQL
* Qdrant Vector Database

### DevOps / Deployment

* Docker
* Docker Compose
* Production Dockerfiles
* Health checks
* Environment-based configuration

## Architecture

```mermaid
flowchart TD
    User[User] --> Frontend[Next.js Frontend]
    Frontend --> Backend[FastAPI Backend]

    Backend --> PDF[PDF Text Extraction]
    PDF --> Embed[FastEmbed Embeddings]
    Embed --> Qdrant[Qdrant Vector DB]

    Backend --> Postgres[PostgreSQL Metadata and Chat History]

    Frontend --> Ask[Ask Question]
    Ask --> Backend

    Backend --> LangGraph[LangGraph Agentic RAG Workflow]

    LangGraph --> Analyzer[Question Analyzer Node]
    Analyzer --> Retriever[Retriever Node]
    Retriever --> Guardrail{Reliable Sources?}

    Guardrail -->|Yes| Generator[Answer Generator Node]
    Guardrail -->|No| NoAnswer[No Answer Guardrail Node]

    Generator --> Validator[Source Validator Node]
    NoAnswer --> Validator

    Validator --> LLM[Groq or Gemini LLM]
    LLM --> Backend
    Backend --> Frontend

    Backend --> Langfuse[Langfuse Tracing and Scores]
```

## Agentic RAG Workflow

DocIntel AI uses a LangGraph-based workflow instead of a simple one-step RAG pipeline.

Workflow:

```text
Question Analyzer Node
↓
Retriever Node
↓
Conditional Guardrail
   ├── Reliable sources found → Answer Generator Node
   └── No reliable sources → No Answer Guardrail Node
↓
Source Validator Node
↓
Final Response
```

This improves reliability by validating retrieval quality before generating an answer.

## RAG Quality Guardrails

The system includes retrieval confidence checks:

* Minimum retrieval score threshold
* Minimum reliable source count
* No-answer fallback if sources are weak
* Confidence labels such as low, medium, and high
* Source validation metadata sent to Langfuse

Example fallback:

```text
I could not find reliable information in the selected document to answer this question.
```

## Observability with Langfuse

DocIntel AI traces the full RAG workflow in Langfuse, including:

* User question
* Selected document ID
* Retrieved chunks
* Source scores
* LLM generation
* Final answer preview
* Workflow validation result
* User feedback score

Tracked workflow spans include:

```text
docintel-agentic-rag-workflow
question-analyzer-node
retriever-node
answer-generator-node
llm-answer-generation
source-validator-node
```

User feedback is saved as Langfuse scores using:

```text
user-feedback
```

## Docker Production Setup

The full application can run using Docker Compose.

Services:

```text
frontend  → Next.js app on port 3000
backend   → FastAPI app on port 8000
postgres  → PostgreSQL on port 5432
qdrant    → Qdrant on ports 6333 and 6334
```

## Run with Docker

Start the full project:

```bash
docker compose -f docker-compose.prod.yml up -d
```

Rebuild after code changes:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

Stop the project:

```bash
docker compose -f docker-compose.prod.yml down
```

View backend logs:

```bash
docker compose -f docker-compose.prod.yml logs -f backend
```

View frontend logs:

```bash
docker compose -f docker-compose.prod.yml logs -f frontend
```

Check running containers:

```bash
docker ps
```

Reset all Docker volumes:

```bash
docker compose -f docker-compose.prod.yml down -v
```

Warning: `down -v` removes PostgreSQL and Qdrant data.

## Application URLs

Frontend:

```text
http://localhost:3000
```

Backend health check:

```text
http://localhost:8000/health
```

FastAPI Swagger documentation:

```text
http://localhost:8000/docs
```

Qdrant dashboard/API:

```text
http://localhost:6333
```

## Environment Variables

Create a real environment file from the example file:

```bash
cp backend/.env.example backend/.env
```

Required values:

```text
GROQ_API_KEY
LANGFUSE_PUBLIC_KEY
LANGFUSE_SECRET_KEY
```

Optional values:

```text
GEMINI_API_KEY
HF_TOKEN
```

## Local Development

Start local infrastructure:

```bash
docker compose up -d
```

Run backend locally:

```bash
cd backend
venv\Scripts\activate
python -m uvicorn app.main:app --reload
```

Run frontend locally:

```bash
cd frontend
npm run dev -- --webpack
```

## Project Status

Completed:

* Full-stack frontend and backend
* PDF upload and indexing
* Qdrant vector search
* PostgreSQL document and chat storage
* Groq/Gemini LLM integration
* LangGraph agentic workflow
* RAG guardrails
* Langfuse tracing
* Langfuse scoring
* Docker production setup

Planned:

* AWS EC2 deployment
* Nginx reverse proxy
* GitHub Actions CI/CD
* Authentication
* Multi-user document isolation
* Cloud storage for uploaded files

## Interview Summary

DocIntel AI is a production-style full-stack AI application built to demonstrate modern LLM engineering skills. It combines Next.js, FastAPI, PostgreSQL, Qdrant, LangGraph, Langfuse, Docker, and LLM provider integration to create a document intelligence system with observability, feedback scoring, and RAG quality guardrails.

The project is designed to reflect real-world AI engineering requirements such as RAG pipelines, agentic workflows, vector databases, Dockerized deployment, monitoring, and production-readiness.
