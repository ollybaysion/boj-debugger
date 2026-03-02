import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.models.schemas import DebugRequest
from app.services.claude_client import stream_analysis
from app.services.prompt_builder import build_user_prompt
from app.services.scraper import fetch_problem

router = APIRouter()


@router.post("/api/debug")
async def debug_code(req: DebugRequest):
    # 1. Fetch problem
    try:
        problem = await fetch_problem(req.problem_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"문제 조회 실패: {e}")

    # 2. Build prompt
    user_prompt = build_user_prompt(problem, req.code, req.language)

    # 3. Stream Claude response via SSE
    async def event_stream():
        try:
            async for text in stream_analysis(user_prompt, req.model):
                data = json.dumps({"text": text}, ensure_ascii=False)
                yield f"data: {data}\n\n"
        except Exception as e:
            err = json.dumps({"error": str(e)}, ensure_ascii=False)
            yield f"data: {err}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
