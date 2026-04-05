"""
api/routes/chat.py — Endpoint Chat (Query & Stream)
=====================================================
Xử lý câu hỏi từ website đối tác → RAG Engine → trả lời.
Hỗ trợ cả JSON response và Server-Sent Events (SSE) streaming.
"""

import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from api.auth import get_current_partner
from api.models import ChatRequest, ChatResponse
from api.engine_manager import get_partner_engine

router = APIRouter(prefix="/chat", tags=["💬 Chat"])


# =============================================================================
# POST /chat — Trả lời JSON
# =============================================================================


@router.post(
    "",
    response_model=ChatResponse,
    summary="Gửi câu hỏi và nhận trả lời",
    description="Gửi message tới chatbot, nhận answer dạng JSON. Chatbot chỉ trả lời dựa trên tri thức đã nạp.",
)
async def chat(
    request: ChatRequest,
    partner: dict = Depends(get_current_partner),
):
    """Chat endpoint — non-streaming."""
    engine = get_partner_engine(partner)
    history = [{"role": m.role, "content": m.content} for m in request.history[-10:]]
    result = engine.query(request.message, history=history)

    return ChatResponse(
        answer=result["answer"],
        domain=engine.domain,
        context_found=result["context_found"],
        conversation_id=request.conversation_id,
    )


# =============================================================================
# POST /chat/stream — Server-Sent Events (SSE)
# =============================================================================


@router.post(
    "/stream",
    summary="Chat streaming (SSE)",
    description="Gửi message, nhận response từng token qua Server-Sent Events. Dùng cho UX real-time.",
)
async def chat_stream(
    request: ChatRequest,
    partner: dict = Depends(get_current_partner),
):
    """Chat endpoint — streaming via SSE."""
    engine = get_partner_engine(partner)
    history = [{"role": m.role, "content": m.content} for m in request.history[-10:]]
    result = engine.query_stream(request.message, history=history)

    if result["stream"] is None:
        # Chưa có tri thức → trả JSON thường
        async def no_context():
            data = json.dumps({"answer": result["answer"], "done": True}, ensure_ascii=False)
            yield f"data: {data}\n\n"

        return StreamingResponse(no_context(), media_type="text/event-stream")

    # Streaming từng token
    async def generate():
        full_answer = ""
        try:
            for chunk in result["stream"]:
                full_answer += chunk
                data = json.dumps({"token": chunk, "done": False}, ensure_ascii=False)
                yield f"data: {data}\n\n"

            # Signal hoàn thành
            data = json.dumps({"answer": full_answer, "done": True, "domain": engine.domain}, ensure_ascii=False)
            yield f"data: {data}\n\n"
        except Exception as e:
            data = json.dumps({"error": str(e), "done": True}, ensure_ascii=False)
            yield f"data: {data}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
