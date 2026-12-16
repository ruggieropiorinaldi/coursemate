# CourseMate

A RAG assistant for university courses. A teacher uploads the course PDFs; students ask
questions in a chat and get answers that use only that material, with the file and page
of each source.

Project for *Software Architecture and Pattern Design* (2026/2027), Politecnico di Bari,
Group 47 (macro-theme: Artificial Intelligence).

## Quick start

Requirements: Docker Desktop and Git.

```bash
git clone <this repository>
cd coursemate
cp .env.example .env          # on Windows PowerShell: copy .env.example .env
docker compose up -d --build
```

The first start downloads the models (about 2.3 GB) in the `ollama-init` container.
Follow it with `docker compose logs -f ollama-init`; it exits when the download is done.

- App: http://localhost:8080
- API docs (Swagger): http://localhost:8000/docs
- Default teacher: `teacher@coursemate.local` / `teacher123` (change it in `.env`)
- Students create their own account from the login page.

With an NVIDIA GPU (Docker Desktop with WSL 2):

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```

## Architecture

Five containers: `frontend` (React + Nginx), `backend` (FastAPI), `postgres`, `chroma`,
`ollama`. The backend is a modular monolith with four layers (ports and adapters):

```
backend/app/
├── api/              API layer: routers, Pydantic schemas, Depends, composition root
│   ├── container.py  creates and connects all objects (Dependency Injection)
│   ├── deps.py       FastAPI dependencies, role checks
│   └── routers/      auth, courses, documents, chat
├── application/      use cases
│   ├── rag_service.py        RAGService.ask()            -> Facade
│   ├── ingestion_pipeline.py IngestionPipeline.run()     -> Template Method, Pipe-and-Filter
│   ├── ingestion_service.py  upload + background indexing
│   ├── course_service.py     courses, feedback, statistics
│   ├── auth_service.py       register, login, JWT
│   └── prompts.py            versioned prompts
├── domain/           no framework or vendor code
│   ├── entities.py
│   ├── ports.py      LLMProvider, EmbeddingProvider, VectorStore, ChunkingStrategy,
│   │                 DocumentLoader, repositories                -> Ports, Strategy
│   └── events.py     DocumentStatusPublisher / Observer          -> Observer
├── infrastructure/   adapters
│   ├── llm/          OllamaLLM, OllamaEmbeddings, OpenAILLM, OpenAIEmbeddings -> Adapter
│   ├── vectorstore/  ChromaVectorStore, InMemoryVectorStore                   -> Adapter
│   ├── chunking/     RecursiveChunking, FixedSizeChunking, PageChunking       -> Strategy
│   ├── pdf/          PyMuPDFLoader
│   ├── db/           SQLAlchemy models and Sql*Repository                     -> Repository
│   ├── observers.py  DatabaseStatusObserver, LoggingStatusObserver            -> Observer
│   └── factory.py    ProviderFactory                                          -> Factory Method
└── evaluation/       scripts for RQ1-RQ3
```

Dependencies point towards `domain/`: the domain imports nothing from the other layers.

## Changing a component (RQ3)

Everything is chosen in `.env`, read by `ProviderFactory`:

| Change | Setting |
|---|---|
| Local LLM -> OpenAI | `LLM_PROVIDER=openai` and `OPENAI_API_KEY=...` |
| Embeddings -> OpenAI | `EMBEDDING_PROVIDER=openai` (index the documents again) |
| Chunking strategy | `CHUNKING_STRATEGY=fixed` or `page` (index the documents again) |
| Another Ollama model | `OLLAMA_LLM_MODEL=...` then `docker compose exec ollama ollama pull ...` |

To add a provider that does not exist yet, write a new adapter class that implements the
port and add one branch in `ProviderFactory`. Count the changed files with
`git diff --stat <before> <after>`.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

The tests use fake adapters (`tests/fakes.py`), so they need no LLM, no Chroma and no
PostgreSQL. GitHub Actions runs them on each push.

## Evaluation (RQ1, RQ2)

1. Write the questions in `evaluation/testset.csv` (see the example rows).
2. Upload the course PDFs and note the course id.
3. Run:
   ```bash
   docker compose exec backend python -m app.evaluation.run --course-id 1 --runs 3
   ```
4. Label the CSV in `evaluation/results/` following `evaluation/LABELING_RULES.md`.
5. Summary:
   ```bash
   docker compose exec backend python -m app.evaluation.summary /evaluation/results/<file>.csv
   ```
