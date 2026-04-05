"""
api/config.py — Cấu hình API Portal
====================================
Tập trung mọi hằng số cấu hình: paths, CORS, server, model defaults.
Vector DB và partner data lưu cùng thư mục project để dễ quản lý.
"""

import os
from pathlib import Path

# =============================================================================
# PATHS — Tất cả lưu cùng thư mục project
# =============================================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ChromaDB — mỗi partner có collection riêng trong cùng 1 thư mục
CHROMA_PERSIST_DIR = str(PROJECT_ROOT / "chroma_db")

# Partner data — lưu danh sách đối tác
DATA_DIR = PROJECT_ROOT / "data"
PARTNERS_FILE = DATA_DIR / "partners.json"

# Portal static files
PORTAL_DIR = PROJECT_ROOT / "portal"

# =============================================================================
# SERVER
# =============================================================================

API_HOST = "0.0.0.0"
API_PORT = 8000
API_PREFIX = "/api/v1"

# =============================================================================
# CORS — Cho phép mọi origin (đối tác bất kỳ domain)
# =============================================================================

CORS_ORIGINS = ["*"]
CORS_METHODS = ["*"]
CORS_HEADERS = ["*"]

# =============================================================================
# ADMIN — Key quản trị tạo/quản lý partners (thay đổi khi deploy production)
# =============================================================================

ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY", "admin_sk_dev_only")

# =============================================================================
# MODEL DEFAULTS
# =============================================================================

DEFAULT_LLM_MODEL = "qwen2.5:3b"
EMBEDDING_MODEL = "BAAI/bge-m3"

# Cross-Encoder Reranker — re-rank context sau retrieval
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# Chunking — chunk lớn hơn giữ ngữ cảnh tốt hơn cho tiếng Việt
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

# Retrieval — TOP_K cao hơn để recall tốt hơn
TOP_K = 5

# LLM — context window lớn hơn cho câu trả lời đầy đủ
LLM_TEMPERATURE = 0.0
LLM_TOP_P = 0.9
LLM_NUM_PREDICT = 1024
LLM_NUM_CTX = 4096
