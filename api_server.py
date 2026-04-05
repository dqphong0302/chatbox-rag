"""
api_server.py — Entry Point cho API Portal
============================================
Chạy: python api_server.py

FastAPI server phục vụ:
  - REST API cho đối tác tích hợp chatbot
  - Developer Portal UI (static files)
  - Swagger docs tự động tại /docs
  - Model warmup khi khởi động để giảm latency
"""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from api.config import (
    API_HOST,
    API_PORT,
    API_PREFIX,
    CORS_ORIGINS,
    CORS_METHODS,
    CORS_HEADERS,
    PORTAL_DIR,
    DATA_DIR,
    DEFAULT_LLM_MODEL,
)
from api.models import HealthResponse
from api.routes import chat, knowledge, partners, demo, leads
from api.auth import partner_manager
from api.engine_manager import get_partner_engine


# =============================================================================
# LIFESPAN — Warmup models khi server khởi động
# =============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan event:
    - Startup: Warmup LLM cho các partners đã tồn tại → giảm latency request đầu tiên.
    - Shutdown: Cleanup.
    """
    print("🚀 API Portal đang khởi động...")
    print(f"📂 Data dir: {DATA_DIR}")

    # Đảm bảo thư mục cần thiết
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PORTAL_DIR.mkdir(parents=True, exist_ok=True)

    # Warmup engines cho các partners đã có
    existing_partners = partner_manager.get_all()
    if existing_partners:
        print(f"🔥 Đang warmup LLM cho {len(existing_partners)} đối tác...")
        for p in existing_partners:
            try:
                engine = get_partner_engine(p)
                engine.warmup()
                print(f"  ✅ {p['name']} ({p['model']}) — sẵn sàng")
            except Exception as e:
                print(f"  ⚠️ {p['name']} — lỗi warmup: {e}")
    else:
        print("📋 Chưa có đối tác nào. Tạo partner qua POST /api/v1/partners")

    print(f"\n✅ API Portal sẵn sàng tại http://localhost:{API_PORT}")
    print(f"📖 Swagger Docs: http://localhost:{API_PORT}/docs")
    print(f"🌐 Developer Portal: http://localhost:{API_PORT}/portal/")

    yield

    print("\n👋 API Portal đã tắt.")


# =============================================================================
# FASTAPI APP
# =============================================================================

app = FastAPI(
    title="🤖 Chatbot RAG — API Portal",
    description=(
        "## Cổng API kết nối Chatbot RAG cho đối tác\n\n"
        "Cho phép website đối tác tích hợp chatbot tri thức doanh nghiệp "
        "thông qua REST API đơn giản.\n\n"
        "### Tính năng chính\n"
        "- 🔐 **Xác thực API Key** — Mỗi đối tác có key riêng\n"
        "- 💬 **Chat API** — JSON response hoặc SSE streaming\n"
        "- 📚 **Knowledge API** — Upload/xóa tri thức\n"
        "- 🤝 **Partner API** — Quản lý đối tác\n"
        "- 🧩 **Widget nhúng** — 1 dòng script tích hợp chatbox\n\n"
        "### Xác thực\n"
        "Truyền API Key qua header: `X-API-Key: pk_xxxxx`"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=CORS_METHODS,
    allow_headers=CORS_HEADERS,
)


# --- No-Cache cho Portal files (tránh browser cache widget.js cũ) ---
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class NoCachePortalMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/portal/"):
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response


app.add_middleware(NoCachePortalMiddleware)

# --- Routes ---
app.include_router(chat.router, prefix=API_PREFIX)
app.include_router(knowledge.router, prefix=API_PREFIX)
app.include_router(partners.router, prefix=API_PREFIX)
app.include_router(demo.router, prefix=API_PREFIX)
app.include_router(leads.router, prefix=API_PREFIX)


# --- Health Check ---
@app.get("/health", response_model=HealthResponse, tags=["🏥 Health"])
async def health_check():
    """Kiểm tra server đang chạy."""
    return HealthResponse(
        status="ok",
        version="1.0.0",
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


# --- Portal UI (static files) ---
@app.get("/", include_in_schema=False)
async def portal_home():
    """Redirect tới Developer Portal."""
    index_path = PORTAL_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "🤖 Chatbot RAG API Portal", "docs": "/docs"}


# Mount static files cho portal
if PORTAL_DIR.exists():
    app.mount("/portal", StaticFiles(directory=str(PORTAL_DIR), html=True), name="portal")


# =============================================================================
# RUN
# =============================================================================

if __name__ == "__main__":
    uvicorn.run(
        "api_server:app",
        host=API_HOST,
        port=API_PORT,
        reload=True,
        log_level="info",
    )
