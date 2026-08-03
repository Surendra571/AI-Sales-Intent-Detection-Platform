from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.middleware import error_middleware, log_request_middleware
from app.api.v1.companies import router as companies_router
from app.api.v1.generate import router as generate_router
from app.api.v1.health import router as health_router
from app.api.v1.outreach import router as outreach_router
from app.api.v1.research import router as research_router
from app.api.v1.runs import router as runs_router
from app.api.v1.scores import router as scores_router
from app.api.v1.signals import router as signals_router
from app.core.monitoring import increment_error_count, increment_request_count, metrics_snapshot


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.started = True
    yield
    app.state.started = False


app = FastAPI(
    title="AI Sales Intent Detection Platform",
    version="1.0.0",
    description="REST API for research, extraction, scoring, ranking, and outreach orchestration.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.middleware("http")(log_request_middleware)
app.middleware("http")(error_middleware)

app.include_router(health_router)
app.include_router(research_router)
app.include_router(companies_router)
app.include_router(signals_router)
app.include_router(scores_router)
app.include_router(outreach_router)
app.include_router(runs_router)
app.include_router(generate_router)


@app.exception_handler(Exception)
async def handle_unexpected_exception(request: Request, exc: Exception):
    increment_error_count()
    return JSONResponse(status_code=500, content={"success": False, "error": {"code": "internal_error", "message": str(exc)}})


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def metrics() -> dict[str, float | int | bool]:
    increment_request_count()
    return metrics_snapshot()
