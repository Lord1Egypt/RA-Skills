"""FastAPI 服务层 - HTTP 路由/鉴权/异步任务。"""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any, Dict, Optional

from fastapi import FastAPI, BackgroundTasks, Header, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from pydantic import BaseModel, Field

from config import get_settings
from tracing import new_trace_id
from orchestrator import run as orchestrator_run
import metrics
import audit_logger

app = FastAPI(title="Local Meeting Minutes Skill", version="1.0.0")

_semaphore = asyncio.Semaphore(2)
_active_tasks: Dict[str, Any] = {}


class MinutesRequest(BaseModel):
    file_path: str
    output_format: str = "markdown"
    output_dir: Optional[str] = None
    style: str = "concise"
    disable_mask: bool = False
    enable_diarization: bool = True
    speaker_hints: Optional[Dict[str, str]] = None
    speaker_count_hint: int = 0
    content_hint: Optional[str] = None


class AcceptedResponse(BaseModel):
    status: str = "accepted"
    task_id: str
    trace_id: str


class TaskStatusResponse(BaseModel):
    status: str
    progress: float = 0.0
    current_stage: str = ""
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


@app.on_event("startup")
async def startup():
    audit_logger.cleanup_old_logs()


@app.post("/v1/minutes", response_model=AcceptedResponse)
async def create_minutes(
    req: MinutesRequest,
    background_tasks: BackgroundTasks,
    authorization: Optional[str] = Header(None),
):
    settings = get_settings()
    if settings.auth_token:
        if authorization != f"Bearer {settings.auth_token}":
            raise HTTPException(status_code=401, detail="ERR_UNAUTHORIZED")

    task_id = uuid.uuid4().hex[:12]
    trace_id = new_trace_id()

    async def process():
        async with _semaphore:
            metrics.inc_active()
            try:
                result = await orchestrator_run(
                    file_path=req.file_path,
                    output_format=req.output_format,
                    output_dir=req.output_dir,
                    style=req.style,
                    disable_mask=req.disable_mask,
                    enable_diarization=req.enable_diarization,
                    speaker_hints=req.speaker_hints,
                    speaker_count_hint=req.speaker_count_hint,
                    content_hint=req.content_hint,
                    settings=settings,
                    trace_id=trace_id,
                )
                _active_tasks[task_id] = result
            except Exception as exc:
                _active_tasks[task_id] = {"status": "error", "error": str(exc)}
            finally:
                metrics.dec_active()

    background_tasks.add_task(process)
    return AcceptedResponse(task_id=task_id, trace_id=trace_id)


@app.get("/v1/minutes/{task_id}", response_model=TaskStatusResponse)
async def get_minutes(task_id: str):
    result = _active_tasks.get(task_id)
    if result is None:
        return TaskStatusResponse(status="processing")
    if isinstance(result, dict) and "error" in result:
        return TaskStatusResponse(status="error", error=result["error"])
    return TaskStatusResponse(
        status=result.status,
        result={"meta": result.meta, "warnings": result.warnings} if result.data else None,
    )


@app.get("/v1/health")
async def health():
    return {
        "status": "healthy",
        "active_tasks": len(_active_tasks),
        "uptime_seconds": time.time(),
    }


@app.get("/metrics")
async def get_metrics():
    return PlainTextResponse(content=metrics.get_metrics().decode("utf-8", errors="replace"))


if __name__ == "__main__":
    import uvicorn
    from config import get_settings

    settings = get_settings()
    port = settings.service_port
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")