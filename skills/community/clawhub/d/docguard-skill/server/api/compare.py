"""
Compare API — diff two document versions.

POST /api/compare  -> structured comparison with change summary
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from server.config import get_settings
from server.models.schemas import CompareRequest, StandardResponse
from server.services.container import get_container
from server.services.document_compare import compare_documents
from server.services.security import get_logger, resolve_input_file

logger = get_logger("api.compare")
router = APIRouter(prefix="/api", tags=["compare"])
settings = get_settings()


@router.post("/compare", response_model=StandardResponse)
async def compare(req: CompareRequest):
    try:
        path_a = resolve_input_file(req.file_path_a, settings)
        path_b = resolve_input_file(req.file_path_b, settings)
    except (FileNotFoundError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    container = get_container()
    try:
        result = compare_documents(
            path_a, path_b,
            ocr_service=container.ocr if container.ocr.available else None,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Comparison failed")
        raise HTTPException(status_code=500, detail=f"Comparison failed: {exc}")

    # 可选的大模型变更影响分析。
    # 原先 compare 通道完全没接 LLM，尽管 document_compare 的 docstring 承诺
    # "the LLM (when available) can summarize the impact of changes"。
    llm = container.llm if req.use_llm else None
    if llm is not None:
        if req.use_cloud:
            if settings.is_local_only():
                logger.info("compare use_cloud requested but local_only is enforced; staying local.")
            elif hasattr(llm, "set_provider"):
                llm.set_provider("cloud")
        try:
            llm_ready = (
                llm.available
                if llm.current_provider() == "local"
                else llm._cloud_available
            )
        except Exception:  # noqa: BLE001
            llm_ready = False
        if llm_ready:
            try:
                analysis = _llm_change_analysis(llm, result)
            except Exception as exc:  # noqa: BLE001
                logger.warning("LLM change analysis failed: %s", exc)
                analysis = ""
            if analysis:
                result.llm_analysis = analysis
                result.llm_used = True

    return StandardResponse(success=True, data=result.model_dump(mode="json"))


def _llm_change_analysis(llm, result) -> str:
    """Ask the LLM to assess the business/legal impact of the detected changes."""
    changed = [s for s in result.segments if s.type != "unchanged"]
    if not changed:
        return ""
    lines = []
    for i, seg in enumerate(changed[:20], 1):
        old = (seg.text_a or "").strip()
        new = (seg.text_b or "").strip()
        if seg.type == "added":
            lines.append(f"{i}. [新增] {new}")
        elif seg.type == "removed":
            lines.append(f"{i}. [删除] {old}")
        else:
            lines.append(f"{i}. [修改] 原文：{old}\n        改为：{new}")
    diff_block = "\n".join(lines)

    system = (
        "你是资深企业法务。请基于两版文档的差异，评估这些变更对甲方的利弊影响。"
        "输出严谨、客观、可执行的中文结论，不要复述差异本身。"
    )
    prompt = (
        f"以下是《{result.document_a}》与《{result.document_b}》之间的差异，"
        f"共 {len(changed)} 处变更：\n\n{diff_block}\n\n"
        "请输出：\n"
        "1. 影响评估：这些变更整体上对哪一方更有利，风险点在哪；\n"
        "2. 需重点谈判的条款：列出最应当争取修改的 2-3 项，并说明理由；\n"
        "3. 结论：是否建议直接签署。\n"
        "请控制在 400 字以内。"
    )
    return llm.generate(prompt, system=system, max_new_tokens=800) or ""
