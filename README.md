# AI Sales Intent Detection Platform

A production-oriented FastAPI platform for turning public brand signals into a ranked buying-intent outlook for sales teams. The service coordinates research collection, grounded signal extraction, weighted intent scoring, and report generation inside a layered architecture with runtime health, readiness, and metrics guardrails.

## Business value

This repository solves a practical sales-intelligence problem: it converts fragmented external signals into a structured, explainable buying-intent view that can support account prioritization and outreach strategy.

## Architecture

The system is organized into a clear layered flow:

- API layer: FastAPI exposes health, readiness, metrics, and generation routes.
- Orchestration layer: research, signal extraction, scoring, and reporting services coordinate the end-to-end business workflow.
- Domain layer: strategy-based research collection, registry-backed signal definitions, and weighted scoring create a buyer-intent summary.
- Data layer: SQLAlchemy and repository boundaries persist brand, source, signal, and report artifacts.
- Async backbone: Redis + Celery provide a task-ready foundation for research and retry workflows.
- Runtime reliability: middleware, rate limiting, metrics snapshots, and health checks give the platform an operational safety surface.

## Verified demo path

1. Start the API on port `8001`.
2. Verify the runtime contract through the health, readiness, and metrics endpoints.
3. Run the research and scoring flow to persist source material and compute a brand-level intent signal.
4. Generate the output artifacts into the repository’s `output/` directory.

## Tech stack

- FastAPI for the API surface
- SQLAlchemy and Alembic for persistence and migration support
- Redis + Celery as the asynchronous task foundation
- Pydantic settings for environment validation
- Docker Compose for local service orchestration
- Pytest for regression verification
- Loguru and middleware-based observability for request logging and metrics

## Quick start

1. Create or activate the workspace virtual environment.
2. Install dependencies:

   ```powershell
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

3. Copy the sample environment file:

   ```powershell
   copy .env.example .env
   ```

4. Start the API locally:

   ```powershell
   .venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8001
   ```

   > Port `8000` may already be in use in the current Windows environment, so `8001` is the verified local port for this repository.

5. Open the API docs:

   ```text
   http://localhost:8001/docs
   ```

## Verified runtime endpoints

- `GET /health`
- `GET /api/v1/health/ready`
- `GET /metrics`

## Testing

Run the full suite with:

```powershell
.venv\Scripts\python -m pytest -q
```

## Docker and deployment notes

A Docker Compose stack is included for service orchestration. The default environment file is [.env.example](.env.example).

## Roadmap

- replace the current task scaffolding with fully production queue execution
- integrate a real LLM/provider adapter for live extraction
- extend metrics and observability with structured logs and alerting
- add multi-stage Docker optimization for production deployment

## Clarification policy

If a requirement is ambiguous, ask for clarification early. A well-formed clarifying question reduces rework and improves the resulting architecture.

