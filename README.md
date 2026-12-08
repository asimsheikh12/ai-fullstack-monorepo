# AI monorepo boilerplate

A starter for AI apps with a Next.js frontend, a FastAPI backend, and a LangGraph agent built on LangChain. JavaScript packages are managed with pnpm workspaces, Python packages with uv workspaces, and Turborepo runs tasks across both.

## Layout

```
apps/
  web/          Next.js 16 (App Router, Tailwind v4), streaming chat UI at /chat
  api/          FastAPI: /health, /api/v1/chat, /api/v1/chat/stream (SSE), /api/v1/documents
                Alembic migrations live here too (alembic.ini, migrations/)
  worker/       arq worker that chunks and embeds documents into pgvector
packages/
  py-core/      shared Python used by api and worker
    src/core/
      config.py       settings from env (pydantic-settings)
      llm.py          chat model and embeddings, built from "provider:model" strings
      prompts/        prompt files (.md), loaded by name
      graphs/agent.py the LangGraph agent (agent -> tools -> agent loop)
      tools/          LangChain tools the agent can call
      db/             SQLAlchemy models, async engine and sessions
      rag/            text splitting, ingestion, PGVectorStore over the document_chunks table
  api-client/   TS client generated from the FastAPI OpenAPI schema, plus an SSE helper
  tsconfig/     shared TypeScript configs
evals/          eval datasets and a small runner
infra/          deployment config (empty)
```

The API and worker both import `core`, so the model setup, prompts, tools and vector store exist once.

## Requirements

Node 22+, pnpm 10+, uv, and Docker for Postgres and Redis. uv downloads Python 3.12 on first sync if you don't have it.

## Getting started

```bash
make setup      # pnpm install, uv sync, copies .env.example into each app
# put your keys in apps/api/.env and apps/worker/.env
make services   # Postgres with pgvector, and Redis
make migrate    # create the tables
make dev        # web on :3000, api on :8000, worker
```

Open http://localhost:3000/chat. API docs are at http://localhost:8000/docs.

To give the agent something to search, post a document:

```bash
curl -X POST localhost:8000/api/v1/documents \
  -H 'content-type: application/json' \
  -d '{"source": "handbook.md", "text": "Our office is closed on Fridays."}'
```

The worker embeds it, and the agent's `search_documents` tool can find it on the next question.

## Configuration

Everything is set through environment variables; see `.env.example` for the full list.

| Variable | Default | Notes |
|---|---|---|
| `CHAT_MODEL` | `groq:openai/gpt-oss-120b` | Any `init_chat_model` string. Needs `GROQ_API_KEY` for Groq |
| `EMBEDDING_MODEL` | `fastembed:BAAI/bge-small-en-v1.5` | Runs locally on CPU with no key, since Groq has no embeddings API. Other `init_embeddings` strings also work |
| `DATABASE_URL` | local Postgres | One Postgres for app tables, vectors (pgvector) and the optional checkpointer. Keep the `postgresql+psycopg://` prefix |
| `REDIS_URL` | local Redis | Job queue between api and worker |
| `CHECKPOINTER` | `memory` | Set to `postgres` to keep chat threads across restarts |
| `LANGFUSE_*` | off | Set the public and secret keys to trace runs in Langfuse. Each chat thread is a Langfuse session. `LANGFUSE_BASE_URL` points at a self-hosted or EU/US instance, and `LANGFUSE_ENVIRONMENT` keeps dev and prod traces apart |

Switching providers means changing `CHAT_MODEL` and installing that provider's package (`uv add --package py-core langchain-google-genai`, for example). `langchain-anthropic` is still installed, so `anthropic:...` works with just `ANTHROPIC_API_KEY`.

The first embedding call downloads the FastEmbed model (about 70 MB) into the temp directory. The `document_chunks.embedding` column has a fixed size (`EMBEDDING_DIM = 384` in `core/db/models.py`), and the app refuses to start search if the model's output doesn't match. To switch to a model with a different size, change `EMBEDDING_DIM`, add a migration, and re-ingest your documents.

## Common tasks

| Command | What it does |
|---|---|
| `pnpm dev` | runs every app in watch mode |
| `pnpm test` | pytest for the API (uses a fake model, so no keys needed) |
| `pnpm lint` / `pnpm typecheck` | ESLint, tsc, ruff |
| `pnpm build` | production build of the web app |
| `pnpm db:migrate` / `make migrate` | applies Alembic migrations to `DATABASE_URL` |
| `pnpm db:revision "add users"` | autogenerates a migration from changes in `core/db/models.py` |
| `pnpm gen:client` | exports the API's OpenAPI schema and regenerates `packages/api-client/src/schema.d.ts` |
| `make evals` | runs `evals/datasets/smoke.jsonl` against the real model |
| `make studio` | opens the agent in LangGraph Studio (graph config in `langgraph.json`) |
| `docker compose up --build` | runs the whole stack in containers; a one-off `migrate` service applies migrations before the api and worker start |

Run `pnpm gen:client` whenever you change a Pydantic schema in `apps/api/app/schemas`. CI fails if the generated client is out of date.

## Extending it

To add a tool, write a `@tool` function in `packages/py-core/src/core/tools/` and add it to `DEFAULT_TOOLS`. The agent picks it up on restart.

To add a new graph, create a module in `core/graphs/`, then build and store it in `apps/api/app/deps.py` the same way as the agent. Register it in `langgraph.json` if you want it in Studio.

To add an endpoint, put the router in `apps/api/app/api/v1/`, its request and response models in `app/schemas/`, include it in `app/main.py`, and regenerate the client.

To add a table, write a model in `packages/py-core/src/core/db/models.py`, run `pnpm db:revision "add users"`, read the generated file in `apps/api/migrations/versions/`, then `pnpm db:migrate`. In a route, get a session with `session: Annotated[AsyncSession, Depends(get_session)]` from `app.deps`; it commits when the handler returns and rolls back if it raises. Alembic only manages tables defined in the models, so it leaves LangGraph's checkpoint tables alone.

To add a background job, write an async function in `apps/worker/worker/main.py`, add it to `WorkerSettings.functions`, and enqueue it from the API with `queue.enqueue_job("name", ...)`.

## Using this as a template

Copy the folder, delete `.git`, and run `git init`. Rename the root `name` in `package.json` and `pyproject.toml`. Everything else works under any project name.
