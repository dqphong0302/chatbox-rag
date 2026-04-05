# 🏗 Kiến trúc hệ thống — Chatbot RAG

## Tổng quan

Chatbot RAG là nền tảng **Chatbot-as-a-Service (CaaS)** cho phép doanh nghiệp SME Việt Nam tích hợp chatbot AI tri thức vào website chỉ với 1 dòng script. Hệ thống chạy **100% local** — không gửi dữ liệu lên cloud, không phát sinh phí API.

---

## Sơ đồ tổng thể

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  CLIENT LAYER                                                               │
│                                                                             │
│  ┌───────────────┐   ┌───────────────┐   ┌───────────────┐                 │
│  │  Website A    │   │  Website B    │   │  Website C    │                 │
│  │  (widget.js)  │   │  (widget.js)  │   │  (widget.js)  │                 │
│  └───────┬───────┘   └───────┬───────┘   └───────┬───────┘                 │
│          │                   │                   │                          │
│          └───────────────────┼───────────────────┘                          │
│                              │ HTTP/SSE (X-API-Key header)                  │
└──────────────────────────────┼──────────────────────────────────────────────┘
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  API LAYER — FastAPI (:8000)                                                │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │  Middleware: CORS (allow *) + NoCachePortal                         │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                                                              │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐       │
│  │ /chat        │ │ /knowledge   │ │ /partners    │ │ /leads       │       │
│  │ /chat/stream │ │ /upload      │ │ /register    │ │ /demo/test   │       │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────┘ └──────┬───────┘       │
│         │                │                │                │                │
│  ┌──────▼────────────────▼────────────────▼────────────────▼───────┐        │
│  │  Auth Layer: API Key validation (X-API-Key header)             │        │
│  │  PartnerManager — CRUD partners, lưu data/partners.json       │        │
│  └──────────────────────────┬─────────────────────────────────────┘        │
│                              │                                              │
│  ┌──────────────────────────▼─────────────────────────────────────┐        │
│  │  Engine Manager — 1 PartnerRAGEngine per partner (cached)     │        │
│  └──────────────────────────┬─────────────────────────────────────┘        │
└──────────────────────────────┼──────────────────────────────────────────────┘
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  AGENT LAYER — Multi-Agent Pipeline                                         │
│                                                                              │
│  AgentPipeline orchestrates:                                                │
│                                                                              │
│  ┌───────────────────────────────┐    ┌───────────────────────────────┐     │
│  │  🔍 RAG Agent                 │    │  🤖 LLM Agent                 │     │
│  │                               │    │                               │     │
│  │  1. Query Rewriting           │    │  1. Question Classification   │     │
│  │     - Phát hiện câu mơ hồ     │    │     - greeting / listing /    │     │
│  │     - Bổ sung topic từ history │    │       detail / comparison /  │     │
│  │                               │    │       yes_no / advice        │     │
│  │  2. Multi-Query Retrieval     │    │                               │     │
│  │     - Query gốc + enriched    │    │  2. Dynamic Prompt            │     │
│  │     - Dedup contexts          │    │     - Prompt riêng cho loại   │     │
│  │                               │    │     - Đánh số tài liệu       │     │
│  │  3. Cross-Encoder Reranking   │──►│     - Format history          │     │
│  │     - ms-marco-MiniLM-L-6    │ctx │                               │     │
│  │     - Score semantic sim      │    │  3. Tone Enforcement          │     │
│  │                               │    │     - Mở đầu "Dạ", xưng "em"│     │
│  │  4. Context Compression       │    │     - Gọi khách "anh/chị"    │     │
│  │     - Top-4 contexts          │    │     - Kết thúc "ạ"           │     │
│  │     - Cắt >800 chars          │    │                               │     │
│  └───────────────────────────────┘    └───────────────────────────────┘     │
│                                                                              │
│  ┌───────────────────────────────┐                                          │
│  │  🎨 Demo Agent                │                                          │
│  │  - Sample questions per ngành │                                          │
│  │  - Auto test → CSV report    │                                          │
│  │  - HTML report generator     │                                          │
│  └───────────────────────────────┘                                          │
└──────────────────────────────────────────────────────────────────────────────┘
                               ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  DATA LAYER                                                                  │
│                                                                              │
│  ┌────────────────────────┐   ┌────────────────────────┐                    │
│  │  ChromaDB              │   │  Ollama                │                    │
│  │  - Persistent storage  │   │  - qwen2.5:3b (mặc định)│                   │
│  │  - 1 collection/partner│   │  - keep_alive=-1       │                    │
│  │  - HNSW cosine index   │   │  - Warm up on startup  │                    │
│  │  - bge-m3 embeddings   │   │  - Streaming support   │                    │
│  └────────────────────────┘   └────────────────────────┘                    │
│                                                                              │
│  ┌────────────────────────┐   ┌────────────────────────┐                    │
│  │  data/partners.json    │   │  data/leads_{id}.json  │                    │
│  │  - Partner registry    │   │  - Leads per partner   │                    │
│  └────────────────────────┘   └────────────────────────┘                    │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## Modules chi tiết

### 1. API Server (`api_server.py`)

Entry point FastAPI application:

- **Lifespan management**: Warmup LLM cho tất cả partners khi khởi động
- **CORS**: Cho phép mọi origin (để widget nhúng từ bất kỳ domain)
- **NoCachePortal middleware**: Ngăn browser cache `widget.js` cũ
- **Static files**: Mount thư mục `portal/` cho Developer Portal UI

### 2. Auth & Partner Management (`api/auth.py`)

- **PartnerManager**: CRUD partners, lưu trữ `data/partners.json`
- **API Key**: Format `pk_{uuid}`, validate qua header `X-API-Key`
- **Admin Key**: Riêng cho quản trị (config trong `api/config.py`)
- **FastAPI Dependency Injection**: `get_current_partner()` inject vào mọi protected endpoint

### 3. Engine Manager (`api/engine_manager.py`)

- **PartnerRAGEngine**: Mỗi partner có engine riêng với:
  - ChromaDB collection riêng: `partner_{id}_kb`
  - LLM instance riêng (cùng model, config khác nhau)
  - Multi-Agent Pipeline instance
- **Cache**: Engine lưu trong memory dict, tái sử dụng giữa requests
- **Warmup**: Gọi `llm.invoke("hi")` khi startup để preload model vào RAM

### 4. Multi-Agent Architecture (`agents/`)

#### BaseAgent (`base.py`)
Interface ABC với `execute()` method trả về `AgentResult(data, metadata, success, error)`.

#### RAG Agent (`rag_agent.py`)
Pipeline retrieval tối ưu 4 bước:

| Bước | Kỹ thuật | Mục đích |
|------|----------|----------|
| 1 | Query Rewriting | Làm rõ câu mơ hồ bằng history context |
| 2 | Multi-Query Retrieval | Tăng recall bằng nhiều biến thể query |
| 3 | Cross-Encoder Reranking | Re-rank chính xác hơn cosine distance |
| 4 | Context Compression | Giữ top-4, cắt text >800 chars |

#### LLM Agent (`llm_agent.py`)
Pipeline response tối ưu 4 bước:

| Bước | Kỹ thuật | Mục đích |
|------|----------|----------|
| 1 | Question Classification | 7 loại: greeting, listing, detail, comparison, yes_no, advice, general |
| 2 | Dynamic Prompt | Prompt khác nhau cho từng loại câu hỏi |
| 3 | Generate | Gọi Ollama LLM |
| 4 | Tone Enforcement | Đảm bảo văn phong "Dạ/ạ" lịch sự |

#### Demo Agent (`demo_agent.py`)
- Template câu hỏi mẫu cho 4 ngành (BĐS, Y tế, Giáo dục, F&B)
- Auto test qua chat API → xuất CSV
- Tạo HTML report đánh giá

#### Pipeline (`pipeline.py`)
Orchestrator: `RAG Agent → contexts → LLM Agent → answer`.
Có cả mode `run()` (non-streaming) và `run_stream()` (SSE).

### 5. Data Processing

#### Data Loader (`data_loader.py`)
- Hỗ trợ: PDF (pypdf), TXT (UTF-8), DOCX (python-docx), ảnh (pytesseract OCR)
- Trả về `List[Document]` (LangChain format)

#### Domain Detector (`domain_detector.py`)
- Keyword frequency matching trên 5 domain
- Cần ≥3 keywords match để xác nhận domain
- System Prompt riêng cho từng ngành (guardrailing)

### 6. Widget (`portal/widget.js`)

Widget nhúng client-side:
- Auto-load config từ `/api/v1/partners/widget?key=`
- Chat history lưu client-side (localStorage)
- SSE streaming hiển thị real-time
- Lead capture form tích hợp
- Responsive, mobile-friendly

---

## Data Flow

### Chat Request Flow

```
User gõ câu hỏi
    │
    ▼
Widget.js gửi POST /api/v1/chat/stream
    │   Headers: X-API-Key: pk_xxx
    │   Body: { message, history[] }
    │
    ▼
Auth middleware validate API key
    │
    ▼
Engine Manager lấy/tạo PartnerRAGEngine
    │
    ▼
AgentPipeline.run_stream()
    │
    ├──► RAG Agent.execute()
    │    ├── Rewrite query (nếu mơ hồ)
    │    ├── Multi-query ChromaDB
    │    ├── Cross-Encoder rerank
    │    └── Return top-4 contexts
    │
    └──► LLM Agent (build prompt only)
         ├── Classify question type
         └── Build optimal prompt
    │
    ▼
Ollama LLM.stream(prompt) → SSE tokens
    │
    ▼
Widget hiển thị từng token real-time
```

### Knowledge Upload Flow

```
Partner upload file.pdf
    │
    ▼
FastAPI nhận UploadFile
    │
    ▼
data_loader.load_file()
    ├── Detect format → PDF/TXT/DOCX/Image
    └── Extract text → List[Document]
    │
    ▼
domain_detector.detect_domain(text)
    └── Keyword matching → "bat_dong_san"
    │
    ▼
engine.set_domain() + engine.ingest_documents()
    ├── RecursiveCharacterTextSplitter
    │   chunk_size=800, overlap=150
    ├── bge-m3 embedding (local)
    └── ChromaDB.add() → persist
```

---

## Multi-Tenancy Model

```
ChromaDB (./chroma_db/)
├── partner_abc123_kb    ← Collection cho Partner A
├── partner_def456_kb    ← Collection cho Partner B  
└── partner_ghi789_kb    ← Collection cho Partner C

data/
├── partners.json        ← Registry tất cả partners
├── leads_abc123.json    ← Leads riêng Partner A
├── leads_def456.json    ← Leads riêng Partner B
└── leads_ghi789.json    ← Leads riêng Partner C
```

**Isolation**: Mỗi partner có collection vector riêng, file leads riêng. Không có cross-partner data access.

---

## Thiết kế tối ưu cho tiếng Việt

| Aspect | Giải pháp |
|--------|-----------|
| Embedding | `BAAI/bge-m3` — multilingual, hỗ trợ tốt tiếng Việt |
| Chunking | Separators: `\n\n\n`, `\n\n`, `\n`, `. `, `? `, `: `, `, ` — phù hợp ngữ pháp VN |
| Reranking | Cross-Encoder score chính xác hơn cosine cho ngữ cảnh VN |
| Tone | Tự động enforce "Dạ/Vâng", xưng "em", gọi "anh/chị", kết thúc "ạ" |
| OCR | pytesseract với `lang="vie+eng"` |
| Domain | Keyword map cho 5 ngành VN phổ biến |
