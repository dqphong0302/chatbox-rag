"""
api/models.py — Pydantic Schemas cho API Portal
=================================================
Định nghĩa tất cả request/response models để FastAPI tự validate
và tạo Swagger docs.
"""

from datetime import datetime

from pydantic import BaseModel, Field


# =============================================================================
# CHAT
# =============================================================================


class ChatMessage(BaseModel):
    """Một tin nhắn trong lịch sử hội thoại."""
    role: str = Field(..., description="'user' hoặc 'bot'")
    content: str = Field(..., description="Nội dung tin nhắn")


class ChatRequest(BaseModel):
    """Request body cho endpoint chat."""

    message: str = Field(..., min_length=1, max_length=2000, description="Câu hỏi của người dùng")
    conversation_id: str | None = Field(None, description="ID cuộc hội thoại (để tracking)")
    history: list[ChatMessage] = Field(default_factory=list, max_length=10, description="Lịch sử hội thoại gần nhất (tối đa 5 cặp)")


class ChatResponse(BaseModel):
    """Response từ endpoint chat."""

    answer: str = Field(..., description="Câu trả lời từ chatbot")
    domain: str = Field(..., description="Lĩnh vực nhận diện")
    context_found: bool = Field(..., description="Có tìm thấy context trong tri thức không")
    conversation_id: str | None = Field(None, description="ID cuộc hội thoại")


# =============================================================================
# KNOWLEDGE
# =============================================================================


class KnowledgeUploadResponse(BaseModel):
    """Response sau khi upload tri thức."""

    success: bool
    filename: str
    chunks_added: int = Field(..., description="Số chunks đã thêm")
    total_chunks: int = Field(..., description="Tổng chunks hiện tại")
    domain_detected: str = Field(..., description="Lĩnh vực nhận diện từ nội dung")


class KnowledgeStatsResponse(BaseModel):
    """Thống kê tri thức của partner."""

    partner_name: str
    domain: str
    total_chunks: int
    model: str


class KnowledgeClearResponse(BaseModel):
    """Response sau khi xóa tri thức."""

    success: bool
    message: str


# =============================================================================
# PARTNER
# =============================================================================


class PartnerCreate(BaseModel):
    """Request tạo partner mới (Admin)."""

    name: str = Field(..., min_length=1, max_length=200, description="Tên đối tác")
    website: str = Field(..., description="URL website đối tác")
    domain: str = Field("chung", description="Lĩnh vực mặc định")
    model: str = Field("qwen2.5:3b", description="Model LLM sử dụng")


class PartnerRegister(BaseModel):
    """Request đăng ký partner (Public — self-service)."""

    name: str = Field(..., min_length=2, max_length=200, description="Tên doanh nghiệp")
    website: str = Field("", description="URL website (tuỳ chọn)")
    industry: str = Field("chung", description="Ngành nghề: bat_dong_san, y_te, giao_duc, nha_hang, chung")


class WidgetConfig(BaseModel):
    """Cấu hình widget cho từng partner."""

    company_name: str = Field("", description="Tên hiển thị trên widget")
    primary_color: str = Field("#2563eb", description="Màu chủ đạo (hex)")
    welcome_message: str = Field("Xin chào! Tôi có thể giúp gì cho bạn?", description="Tin nhắn chào mừng")
    logo_url: str = Field("", description="URL logo doanh nghiệp")
    position: str = Field("bottom-right", description="Vị trí widget: bottom-right, bottom-left")


class PartnerResponse(BaseModel):
    """Thông tin partner trả về."""

    id: str
    name: str
    website: str
    api_key: str
    domain: str
    model: str
    created_at: str
    total_chunks: int = 0
    widget_config: WidgetConfig | None = None


class PartnerListResponse(BaseModel):
    """Danh sách partners."""

    total: int
    partners: list[PartnerResponse]


# =============================================================================
# GENERAL
# =============================================================================


class ErrorResponse(BaseModel):
    """Response lỗi chuẩn."""

    error: str
    detail: str | None = None


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str = "1.0.0"
    timestamp: str
