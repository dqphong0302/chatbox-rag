"""
api/routes/knowledge.py — Endpoint Quản lý Tri thức
=====================================================
Upload file, xóa tri thức, xem thống kê — tất cả scoped theo partner.
"""

import io
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, status

from api.auth import get_current_partner
from api.models import KnowledgeUploadResponse, KnowledgeStatsResponse, KnowledgeClearResponse
from api.engine_manager import get_partner_engine
from data_loader import load_file as load_file_raw, get_supported_extensions, get_combined_text
from domain_detector import detect_domain, get_domain_display_name

router = APIRouter(prefix="/knowledge", tags=["📚 Tri thức"])


# =============================================================================
# HELPER — Chuyển FastAPI UploadFile → format tương thích data_loader
# =============================================================================


class _UploadFileAdapter:
    """Adapter để data_loader.load_file() nhận FastAPI UploadFile."""

    def __init__(self, upload_file: UploadFile, content: bytes):
        self.name = upload_file.filename
        self._content = content
        self._stream = io.BytesIO(content)

    def read(self) -> bytes:
        self._stream.seek(0)
        return self._stream.read()


# =============================================================================
# POST /knowledge/upload — Upload file tri thức
# =============================================================================


@router.post(
    "/upload",
    response_model=KnowledgeUploadResponse,
    summary="Upload tài liệu tri thức",
    description="Upload file (PDF, TXT, DOCX, ảnh) để chatbot học từ nội dung.",
)
async def upload_knowledge(
    file: UploadFile = File(..., description="File tài liệu cần nạp"),
    partner: dict = Depends(get_current_partner),
):
    """Upload và nạp file vào vector store của partner."""

    # Validate extension
    filename = file.filename or "unknown"
    suffix = Path(filename).suffix.lower().lstrip(".")
    supported = get_supported_extensions()

    if suffix not in supported:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Định dạng '.{suffix}' không hỗ trợ. Chấp nhận: {', '.join(supported)}",
        )

    # Đọc nội dung file
    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File rỗng, không có nội dung để xử lý.",
        )

    # Chuyển qua adapter cho data_loader
    adapter = _UploadFileAdapter(file, content)

    try:
        docs = load_file_raw(adapter)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Lỗi xử lý file '{filename}': {str(e)}",
        )

    if not docs:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Không trích xuất được nội dung từ file '{filename}'.",
        )

    # Nạp vào engine
    engine = get_partner_engine(partner)

    # Detect domain từ nội dung
    combined_text = get_combined_text(docs)
    detected_domain = detect_domain(combined_text)
    engine.set_domain(detected_domain)

    chunks_added = engine.ingest_documents(docs)

    return KnowledgeUploadResponse(
        success=True,
        filename=filename,
        chunks_added=chunks_added,
        total_chunks=engine.doc_count,
        domain_detected=get_domain_display_name(detected_domain),
    )


# =============================================================================
# DELETE /knowledge — Xóa toàn bộ tri thức
# =============================================================================


@router.delete(
    "",
    response_model=KnowledgeClearResponse,
    summary="Xóa toàn bộ tri thức",
    description="Xóa tất cả dữ liệu tri thức đã nạp. Hành động không thể hoàn tác.",
)
async def clear_knowledge(
    partner: dict = Depends(get_current_partner),
):
    """Xóa toàn bộ vector store của partner."""
    engine = get_partner_engine(partner)
    engine.clear_knowledge()

    return KnowledgeClearResponse(
        success=True,
        message="Đã xóa toàn bộ tri thức. Sẵn sàng nạp bộ dữ liệu mới.",
    )


# =============================================================================
# GET /knowledge/stats — Thống kê
# =============================================================================


@router.get(
    "/stats",
    response_model=KnowledgeStatsResponse,
    summary="Thống kê tri thức",
    description="Xem số lượng chunks, lĩnh vực nhận diện, và model đang sử dụng.",
)
async def get_stats(
    partner: dict = Depends(get_current_partner),
):
    """Trả về thống kê tri thức của partner."""
    engine = get_partner_engine(partner)
    stats = engine.get_stats()

    return KnowledgeStatsResponse(
        partner_name=partner["name"],
        domain=get_domain_display_name(stats["domain"]),
        total_chunks=stats["doc_count"],
        model=stats["model"],
    )
