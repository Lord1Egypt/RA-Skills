"""
DocGuard AI — FastAPI application entry point.

Run locally:
    python -m uvicorn server.main:app --host 127.0.0.1 --port 8765 --reload

Or:
    python -m server.main

The server binds to 127.0.0.1 only (localhost), so no document data ever
leaves the machine. It exposes:
  * /api/*            JSON API for Agent tools and the Demo UI
  * /api/analyze/stream  SSE progress stream
  * /                 Enterprise Demo UI (static)
  * /docs             OpenAPI / Swagger UI
"""
from __future__ import annotations

import sys
import threading
from contextlib import asynccontextmanager
from pathlib import Path

# Windows-safe UTF-8 output (mandatory per local-ai-skill-authoring best practices).
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server import __version__
from server.api import agent, analyze, bid, compare, health, report, search
from server.config import get_settings
from server.services.container import get_container
from server.services.security import get_logger

logger = get_logger("main")
settings = get_settings()


# ----------------------------------------------------------------------
# Lifespan (replaces deprecated @app.on_event in FastAPI >= 0.93).
# ----------------------------------------------------------------------
@asynccontextmanager
async def _lifespan(app: FastAPI):
    logger.info("DocGuard AI %s starting on %s:%s", __version__, settings.host(), settings.port())
    logger.info("Local-only mode: %s", settings.is_local_only())

    # Warm up services in a background thread so the server responds
    # immediately while models load (LLM loading can take time).
    def _warmup():
        try:
            container = get_container()
            logger.info("Initializing embedding service...")
            _ = container.embedder
            logger.info("Embedding: %s (available=%s)",
                        container.embedder.loaded_name, container.embedder.available)
            logger.info("Initializing LLM service...")
            _ = container.llm
            if container.llm.available:
                logger.info("LLM ready: %s on %s",
                            container.llm.loaded_name, container.llm.device)
            else:
                logger.warning("LLM not loaded; rule-based analysis will be used.")
            _ = container.vector_store
            logger.info("Vector store: %d documents, %d chunks indexed.",
                        container.vector_store.document_count(),
                        container.vector_store.chunk_count())
        except Exception as exc:  # noqa: BLE001
            logger.exception("Warmup failed: %s", exc)

    threading.Thread(target=_warmup, daemon=True).start()

    try:
        yield
    finally:
        # Shutdown: 回收本地大模型子进程，避免数 GB 内存的孤儿进程残留
        logger.info("DocGuard AI shutting down.")
        try:
            container = get_container()
            llm = container.llm
            if llm is not None and hasattr(llm, "stop"):
                llm.stop()
                logger.info("Local LLM subprocess recycled.")
        except Exception as exc:  # noqa: BLE001
            logger.warning("LLM shutdown cleanup failed: %s", exc)


app = FastAPI(
    title="DocGuard AI — 企业文档智能审查 Skill",
    description=(
        "本地运行的企业文档智能审查 Agent Skill：OCR + RAG + 文档理解 + "
        "风险分析 + 报告生成。所有模型与文件均在 localhost 运行，不上传云端。"
    ),
    version=__version__,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=_lifespan,
)

# CORS — restricted to localhost origins defined in config.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers.
app.include_router(health.router)
app.include_router(analyze.router)
app.include_router(search.router)
app.include_router(report.router)
app.include_router(compare.router)
app.include_router(bid.router)
app.include_router(agent.router)


# ----------------------------------------------------------------------
# Root endpoint — API info.
# The Skill is driven by the Agent via tools/ (HTTP); no bundled web UI.
# ----------------------------------------------------------------------
@app.get("/", include_in_schema=False)
async def index():
    return {
        "skill": "DocGuard AI",
        "version": __version__,
        "message": "本地企业文档智能审查 Agent Skill",
        "docs": "/docs",
        "local_only": settings.is_local_only(),
    }


def main():
    import uvicorn

    uvicorn.run(
        "server.main:app",
        host=settings.host(),
        port=settings.port(),
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
