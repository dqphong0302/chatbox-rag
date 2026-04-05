#!/bin/bash
# =============================================================================
# setup.sh — Cài đặt Chatbot RAG Server
# =============================================================================
# Chạy: bash setup.sh
#
# Script sẽ tự động:
# 1. Kiểm tra Python, pip, Ollama
# 2. Cài đặt dependencies
# 3. Pull model LLM
# 4. Khởi chạy server
# =============================================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}"
echo "╔══════════════════════════════════════════╗"
echo "║   🤖 Chatbot RAG — Setup Script         ║"
echo "║   AI Chatbot as a Service                ║"
echo "╚══════════════════════════════════════════╝"
echo -e "${NC}"

# --- 1. Python ---
echo -e "${YELLOW}[1/5] Kiểm tra Python...${NC}"
if command -v python3 &>/dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1)
    echo -e "  ✅ $PYTHON_VERSION"
else
    echo -e "  ${RED}❌ Cần cài Python 3.10+${NC}"
    echo "  👉 https://www.python.org/downloads/"
    exit 1
fi

# --- 2. Ollama ---
echo -e "${YELLOW}[2/5] Kiểm tra Ollama...${NC}"
if command -v ollama &>/dev/null; then
    echo -e "  ✅ Ollama đã cài đặt"
else
    echo -e "  ${YELLOW}⚠️ Ollama chưa cài. Đang cài đặt...${NC}"
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo "  👉 Tải Ollama tại: https://ollama.com/download"
        echo "  Sau khi cài xong, chạy lại script này."
        exit 1
    else
        curl -fsSL https://ollama.com/install.sh | sh
    fi
fi

# --- 3. Dependencies ---
echo -e "${YELLOW}[3/5] Cài đặt dependencies...${NC}"
pip install -q -r requirements.txt 2>&1 | tail -1
echo -e "  ✅ Dependencies đã cài"

# --- 4. Pull LLM Model ---
echo -e "${YELLOW}[4/5] Pull model qwen2.5:3b...${NC}"
if ollama list | grep -q "qwen2.5:3b"; then
    echo -e "  ✅ Model đã có sẵn"
else
    echo -e "  ⏳ Đang tải model (~1.9 GB)..."
    ollama pull qwen2.5:3b
    echo -e "  ✅ Model đã tải xong"
fi

# --- 5. Create data dir ---
echo -e "${YELLOW}[5/5] Khởi tạo thư mục data...${NC}"
mkdir -p data
echo -e "  ✅ Thư mục data sẵn sàng"

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════╗"
echo "║   ✅ Setup hoàn tất!                     ║"
echo "║                                          ║"
echo "║   Chạy server:                           ║"
echo "║     python api_server.py                 ║"
echo "║                                          ║"
echo "║   Truy cập:                              ║"
echo "║     http://localhost:8000                 ║"
echo "╚══════════════════════════════════════════╝"
echo -e "${NC}"
