"""ming-doc-intel 服务端：FastAPI 本地服务，承载八官署编排。

启动：bash scripts/start_server.sh  （默认 127.0.0.1:8899）
Qoder 触发后执行：python scripts/client.py --input <file>
"""
from __future__ import annotations

import os
import sys

# 允许从任意工作目录启动（兼容 `python -m scripts.server` 与直接运行）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from offices import mijuanfang_parse, orchestrate
from llm_backends import get_backend

app = FastAPI(title="ming-doc-intel", version="0.1.0")
_BACKEND = None


def backend():
    global _BACKEND
    if _BACKEND is None:
        _BACKEND = get_backend()
    return _BACKEND


class AnalyzeReq(BaseModel):
    text: str | None = None
    file_path: str | None = None


def render(report: dict) -> str:
    """按四色卡片模板渲染 Markdown 报告。"""
    tpl_path = os.path.join(os.path.dirname(__file__), "..", "templates",
                            "four_color_card.md")
    try:
        with open(tpl_path, "r", encoding="utf-8") as f:
            tpl = f.read()
    except FileNotFoundError:
        tpl = "# 四色卡片报告\n\n{blue}\n{green}\n{yellow}\n{red}"

    def block(color: str, cards: list[dict]) -> str:
        if not cards:
            return f"_{color}：无_"
        lines = []
        for c in cards:
            refs = f"  (溯源: {', '.join(c.get('refs', []))})" if c.get("refs") else ""
            lines.append(f"- **{c['title']}**：{c['body']}{refs}")
        return "\n".join(lines)

    return (tpl
            .replace("{blue}", block("蓝", report.get("blue", [])))
            .replace("{green}", block("绿", report.get("green", [])))
            .replace("{yellow}", block("黄", report.get("yellow", [])))
            .replace("{red}", block("红", report.get("red", []))))


@app.get("/health")
def health():
    return {"status": "ok", "backend": type(backend()).__name__}


@app.post("/analyze")
def analyze(req: AnalyzeReq):
    try:
        doc = mijuanfang_parse(req.file_path, req.text)
    except NotImplementedError as e:
        raise HTTPException(status_code=422, detail=str(e))
    if not doc.strip():
        raise HTTPException(status_code=400, detail="空文档")
    report = orchestrate(doc, backend())
    if report.get("blocked"):
        raise HTTPException(status_code=403,
                            detail=f"锦衣卫拦截：{report['security_flags']}")
    return {"report": report, "markdown": render(report)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("MING_PORT", "8899")))
