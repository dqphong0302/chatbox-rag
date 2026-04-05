# 🤖 Chatbot RAG — AI Chatbot as a Service

> **Nền tảng chatbot AI white-label cho doanh nghiệp SME Việt Nam**
> Đăng ký → Upload tài liệu → Dán 1 dòng script → Chatbot hoạt động.

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Ollama-local_LLM-black?logo=ollama" alt="Ollama">
  <img src="https://img.shields.io/badge/ChromaDB-vector_store-orange" alt="ChromaDB">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
</p>

---

## ✨ Tính năng nổi bật

| Tính năng | Mô tả |
|-----------|--------|
| 🏢 **Multi-tenant** | Mỗi doanh nghiệp có API key, dữ liệu và chatbot riêng biệt |
| 🔍 **Multi-Agent RAG** | Pipeline 3 agents: RAG (retrieval tối ưu) → LLM (response thông minh) → Demo (tự test) |
| 🎨 **Widget nhúng 1 dòng** | Tùy chỉnh logo, màu sắc, welcome message — dán `<script>` vào website là xong |
| 🇻🇳 **Tối ưu tiếng Việt** | Embedding `bge-m3` + Cross-Encoder reranker + chunking phù hợp ngữ pháp VN |
| 💬 **Chat history** | Hiểu ngữ cảnh follow-up qua multi-turn conversation (10 tin nhắn) |
| ⚡ **Streaming SSE** | Real-time token-by-token response, không phải chờ đợi |
| 🧠 **Tự nhận diện ngành** | Phân tích tài liệu → nhận diện BĐS, Y tế, Giáo dục, Thương mại, Pháp lý |
| 📊 **Lead capture** | Tự động thu thập thông tin khách hàng tiềm năng |
| 🏠 **100% Local** | Toàn bộ dữ liệu và xử lý AI trên server riêng, không cloud, không phí API |

---

## 🚀 Cài đặt nhanh

### Yêu cầu hệ thống

| Thành phần | Yêu cầu tối thiểu |
|-----------|-------------------|
| Python | 3.10+ |
| RAM | 8 GB (khuyến nghị 16 GB) |
| Ollama | Đã cài đặt và chạy `ollama serve` |
| Disk | ~5 GB (model + dependencies) |

### Cách 1: Script tự động (khuyến nghị)

```bash
git clone https://github.com/your-org/chatbox-rag.git
cd chatbox-rag
bash setup.sh
python api_server.py
```

### Cách 2: Docker Compose

```bash
git clone https://github.com/your-org/chatbox-rag.git
cd chatbox-rag
docker-compose up -d
# Chờ ~60s cho Ollama pull model lần đầu
```

### Cách 3: Cài thủ công

```bash
# 1. Clone và cài dependencies
git clone https://github.com/your-org/chatbox-rag.git
cd chatbox-rag
pip install -r requirements.txt

# 2. Pull model LLM
ollama pull qwen2.5:3b

# 3. Khởi chạy
python api_server.py
```

Truy cập: **http://localhost:8000** · Swagger Docs: **http://localhost:8000/docs**

---

## 📋 Hướng dẫn tích hợp cho doanh nghiệp

### Bước 1 — Đăng ký partner

```bash
curl -X POST http://your-server/api/v1/partners/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Công ty ABC",
    "website": "https://abc.vn",
    "industry": "bat_dong_san"
  }'
```

Response trả về `api_key` — lưu lại để dùng cho các bước tiếp theo.

### Bước 2 — Upload tài liệu tri thức

```bash
curl -X POST http://your-server/api/v1/knowledge/upload \
  -H "X-API-Key: pk_your_key_here" \
  -F "file=@brochure.pdf"
```

Hỗ trợ: `.pdf`, `.txt`, `.docx`, `.png/.jpg` (OCR).

### Bước 3 — Nhúng widget vào website

```html
<script src="http://your-server/portal/widget.js"
        data-api-key="pk_your_key_here"
        data-server="http://your-server"></script>
```

**Done!** 🎉 Widget chatbot xuất hiện ở góc phải website của bạn.

### Tùy chỉnh giao diện widget

```html
<script src="http://your-server/portal/widget.js"
        data-api-key="pk_your_key_here"
        data-server="http://your-server"
        data-color="#e11d48"
        data-title="ABC Support"
        data-welcome="Xin chào! ABC có thể giúp gì?"></script>
```

Hoặc qua API:

```bash
curl -X PUT http://your-server/api/v1/partners/widget \
  -H "X-API-Key: pk_your_key_here" \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "Công ty ABC",
    "primary_color": "#e11d48",
    "welcome_message": "Xin chào! ABC có thể giúp gì cho bạn?",
    "logo_url": "https://abc.vn/logo.png"
  }'
```

---

## 🏗 Kiến trúc hệ thống

```
                                ┌──────────────────────────────────┐
                                │         API Server (FastAPI)     │
                                │         :8000 / api/v1           │
┌──────────┐    HTTP/SSE        │                                  │
│ Widget   │ ──────────────────►│  ┌─────────┐  ┌──────────────┐  │
│ (client) │ ◄──────────────────│  │  Auth    │  │ Engine Mgr   │  │
└──────────┘                    │  │ (API Key)│  │ (per-partner)│  │
                                │  └────┬────┘  └──────┬───────┘  │
                                │       │              │          │
                                │  ┌────▼──────────────▼───────┐  │
                                │  │     Agent Pipeline         │  │
                                │  │                            │  │
                                │  │  ┌────────────────────┐    │  │
                                │  │  │ 🔍 RAG Agent       │    │  │
                                │  │  │ Query Rewrite      │    │  │
                                │  │  │ Multi-Query        │    │  │
                                │  │  │ Cross-Encoder      │    │  │
                                │  │  │ Rerank + Compress  │    │  │
                                │  │  └────────┬───────────┘    │  │
                                │  │           │ contexts       │  │
                                │  │  ┌────────▼───────────┐    │  │
                                │  │  │ 🤖 LLM Agent       │    │  │
                                │  │  │ Question Classify  │    │  │
                                │  │  │ Dynamic Prompt     │    │  │
                                │  │  │ Tone Enforcement   │    │  │
                                │  │  └────────────────────┘    │  │
                                │  └────────────────────────────┘  │
                                │                                  │
                                │  ┌────────────┐ ┌────────────┐  │
                                │  │  ChromaDB  │ │  Ollama    │  │
                                │  │ (vectors)  │ │  (LLM)    │  │
                                │  └────────────┘ └────────────┘  │
                                └──────────────────────────────────┘
```

---

## 📡 API Reference

### 💬 Chat

| Method | Endpoint | Auth | Mô tả |
|--------|----------|------|--------|
| `POST` | `/api/v1/chat` | API Key | Chat và nhận JSON response |
| `POST` | `/api/v1/chat/stream` | API Key | Chat streaming qua SSE |

### 📚 Tri thức (Knowledge)

| Method | Endpoint | Auth | Mô tả |
|--------|----------|------|--------|
| `POST` | `/api/v1/knowledge/upload` | API Key | Upload file tri thức |
| `GET` | `/api/v1/knowledge/stats` | API Key | Thống kê chunks, model |
| `DELETE` | `/api/v1/knowledge` | API Key | Xóa toàn bộ tri thức |

### 🤝 Đối tác (Partners)

| Method | Endpoint | Auth | Mô tả |
|--------|----------|------|--------|
| `POST` | `/api/v1/partners/register` | Public | Đăng ký doanh nghiệp mới |
| `POST` | `/api/v1/partners` | Admin | Tạo partner (admin) |
| `GET` | `/api/v1/partners` | Admin | Liệt kê tất cả partners |
| `GET` | `/api/v1/partners/me` | API Key | Thông tin DN hiện tại |
| `PUT` | `/api/v1/partners/widget` | API Key | Cập nhật widget config |
| `GET` | `/api/v1/partners/widget?key=` | Public | Lấy config widget |
| `DELETE` | `/api/v1/partners/{id}` | Admin | Xóa partner |

### 📊 Leads & Demo

| Method | Endpoint | Auth | Mô tả |
|--------|----------|------|--------|
| `POST` | `/api/v1/leads` | API Key | Lưu lead mới |
| `GET` | `/api/v1/leads` | API Key | Danh sách leads |
| `POST` | `/api/v1/demo/test` | API Key | Chạy test tự động |

### 🏥 Health

| Method | Endpoint | Auth | Mô tả |
|--------|----------|------|--------|
| `GET` | `/health` | Public | Kiểm tra server |

> 📖 **Swagger UI** đầy đủ tại: `http://localhost:8000/docs`

---

## ⚙️ Cấu hình

File `api/config.py`:

| Biến | Mặc định | Mô tả |
|------|----------|--------|
| `DEFAULT_LLM_MODEL` | `qwen2.5:3b` | Model LLM dùng Ollama |
| `EMBEDDING_MODEL` | `BAAI/bge-m3` | Model embedding cho vector search |
| `RERANKER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-Encoder reranker |
| `CHUNK_SIZE` | `800` | Kích thước mỗi text chunk (chars) |
| `CHUNK_OVERLAP` | `150` | Overlap giữa các chunks |
| `TOP_K` | `5` | Số contexts retrieve |
| `LLM_TEMPERATURE` | `0.0` | Temperature (0 = deterministic) |
| `LLM_NUM_CTX` | `4096` | Context window size |
| `API_PORT` | `8000` | Port server |
| `ADMIN_API_KEY` | `admin_sk_chatbot_rag_2024` | Admin key (đổi khi deploy) |

---

## 🗂 Cấu trúc dự án

```
chatbox-rag/
├── api_server.py            # Entry point — FastAPI server
├── api/                     # API module
│   ├── config.py            # Cấu hình tập trung
│   ├── auth.py              # Xác thực API Key & PartnerManager
│   ├── models.py            # Pydantic schemas
│   ├── engine_manager.py    # Quản lý RAG engine per partner
│   ├── leads.py             # Quản lý leads
│   └── routes/
│       ├── chat.py          # POST /chat & /chat/stream
│       ├── knowledge.py     # CRUD tri thức
│       ├── partners.py      # CRUD đối tác
│       ├── leads.py         # API leads
│       └── demo.py          # Test tự động
├── agents/                  # Multi-Agent Architecture
│   ├── base.py              # BaseAgent interface
│   ├── rag_agent.py         # RAG tối ưu: rewrite, multi-query, rerank
│   ├── llm_agent.py         # LLM tối ưu: classify, dynamic prompt, tone
│   ├── demo_agent.py        # Auto test & report
│   └── pipeline.py          # Orchestrator: RAG → LLM → Answer
├── rag_engine.py            # Core RAG engine (standalone)
├── data_loader.py           # Nạp PDF/TXT/DOCX/ảnh (OCR)
├── domain_detector.py       # Tự nhận diện ngành nghề
├── portal/                  # Frontend
│   ├── index.html           # Developer Portal UI
│   ├── upload.html          # Trang upload tri thức
│   ├── leads.html           # Quản lý khách hàng
│   ├── demo.html            # Trang demo chatbot
│   └── widget.js            # Widget nhúng (embeddable)
├── setup.sh                 # Script cài đặt tự động
├── Dockerfile               # Container build
├── docker-compose.yml       # Orchestration (API + Ollama)
├── requirements.txt         # Python dependencies
└── data/                    # Runtime data (git-ignored)
    └── partners.json        # Danh sách đối tác
```

---

## 📊 Ngành nghề hỗ trợ

Hệ thống **tự động nhận diện ngành** từ nội dung tài liệu upload:

| Ngành | Keyword examples | System Prompt đặc biệt |
|-------|-----------------|----------------------|
| 🏠 Bất động sản | căn hộ, dự án, m², sổ đỏ | Thuật ngữ BĐS, tư vấn chuyên nghiệp |
| 🏥 Y tế | phác đồ, chẩn đoán, bệnh nhân | Thuật ngữ y khoa, cẩn trọng |
| 📚 Giáo dục | khóa học, sinh viên, tín chỉ | Thuật ngữ giáo dục |
| 🛒 Thương mại | đơn hàng, sản phẩm, doanh thu | Thuật ngữ kinh doanh |
| ⚖️ Pháp lý | luật, nghị định, hợp đồng | Thuật ngữ pháp luật |
| 💼 Tổng hợp | (mặc định) | Prompt chung |

---

## 📄 Tài liệu chi tiết

- 📘 [Kiến trúc hệ thống](docs/architecture.md)
- 📗 [Hướng dẫn API chi tiết](docs/api-guide.md)
- 📙 [Hướng dẫn triển khai](docs/deployment.md)

---

## 📄 License

MIT — Sử dụng tự do cho mục đích thương mại và phi thương mại.
