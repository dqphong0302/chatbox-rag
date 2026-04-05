# 📙 Hướng dẫn triển khai — Chatbot RAG

## Mục lục

- [Triển khai Local](#triển-khai-local)
- [Triển khai Docker](#triển-khai-docker)
- [Triển khai Production](#triển-khai-production)
- [Cấu hình nâng cao](#cấu-hình-nâng-cao)
- [Monitoring & Debug](#monitoring--debug)
- [FAQ](#faq)

---

## Triển khai Local

### Yêu cầu hệ thống

| Component | Version | Ghi chú |
|-----------|---------|---------|
| Python | 3.10+ | Khuyến nghị 3.12 |
| Ollama | Latest | LLM inference engine |
| RAM | 8 GB+ | Model qwen2.5:3b cần ~2 GB RAM |
| Disk | 5 GB+ | Model + embeddings + ChromaDB |

---

### Bước 1: Cài đặt Ollama

Ollama là LLM inference engine chạy model AI trên máy local. **Bắt buộc phải cài trước** khi chạy Chatbot RAG.

#### macOS

```bash
# Cách 1: Tải app từ website (khuyến nghị)
# Truy cập https://ollama.com/download → tải file .dmg → kéo vào Applications

# Cách 2: Homebrew
brew install ollama
```

Sau khi cài, Ollama tự chạy ở background khi mở app. Kiểm tra:

```bash
ollama --version
# ollama version 0.x.x
```

#### Linux (Ubuntu/Debian)

```bash
# Script cài đặt tự động
curl -fsSL https://ollama.com/install.sh | sh

# Khởi động Ollama service
sudo systemctl enable ollama
sudo systemctl start ollama
```

#### Windows

Tải installer từ [ollama.com/download](https://ollama.com/download) → chạy file `.exe` → cài đặt.

#### Xác nhận Ollama đã chạy

```bash
# Kiểm tra service đang chạy
curl http://localhost:11434
# Output: "Ollama is running"

# Hoặc
ollama list
# Hiển thị danh sách model đã pull
```

> ⚠️ **Nếu lỗi "connection refused"**: Ollama chưa chạy. Khởi động thủ công:
> ```bash
> ollama serve
> ```
> Trên macOS, mở app Ollama từ Applications.

---

### Bước 2: Pull model LLM

Chatbot RAG dùng model `qwen2.5:3b` làm mặc định:

```bash
ollama pull qwen2.5:3b
# ⏳ Tải ~1.9 GB lần đầu, các lần sau dùng cache
```

Xác nhận model đã sẵn sàng:

```bash
ollama list
# NAME            SIZE
# qwen2.5:3b      1.9 GB

# Test model hoạt động:
ollama run qwen2.5:3b "Xin chào"
# Model sẽ trả lời bằng tiếng Việt
```

**Các model thay thế:**

| Model | Size | RAM cần | Tốc độ | Chất lượng VN |
|-------|------|---------|--------|--------------|
| `qwen2.5:1.5b` | ~1 GB | ~2 GB | ⚡⚡⚡ Nhanh | ★★☆ Cơ bản |
| `qwen2.5:3b` | ~1.9 GB | ~4 GB | ⚡⚡ Tốt | ★★★ **Mặc định** |
| `qwen2.5:7b` | ~4.4 GB | ~8 GB | ⚡ Chậm | ★★★★ Tốt nhất |
| `gemma2:2b` | ~1.6 GB | ~3 GB | ⚡⚡ Tốt | ★★☆ Đôi khi lỗi VN |

---

### Bước 3: Cài đặt Chatbot RAG

```bash
# Clone project
git clone https://github.com/your-org/chatbox-rag.git
cd chatbox-rag

# Cài Python dependencies
pip install -r requirements.txt
```

> 💡 **Khuyến nghị**: Dùng virtual environment
> ```bash
> python3 -m venv venv
> source venv/bin/activate   # Linux/macOS
> pip install -r requirements.txt
> ```

**Hoặc dùng script tự động** (kiểm tra Python + Ollama + cài deps + pull model):

```bash
bash setup.sh
```

---

### Bước 4: Kết nối Ollama ↔ Chatbot RAG

Chatbot RAG kết nối tới Ollama qua HTTP tại `http://localhost:11434` (mặc định).

**Kiểm tra kết nối:**

```bash
# Ollama phải trả về "Ollama is running"
curl http://localhost:11434
```

**Nếu Ollama chạy trên máy khác hoặc port khác**, set biến môi trường trước khi chạy server:

```bash
# Ví dụ: Ollama chạy trên server 192.168.1.100
export OLLAMA_HOST=http://192.168.1.100:11434
python api_server.py
```

**Với Docker Compose**, kết nối tự động qua service name:

```yaml
# docker-compose.yml đã cấu hình sẵn:
environment:
  - OLLAMA_HOST=http://ollama:11434
```

---

### Bước 5: Chạy server

```bash
python api_server.py
```

**Output khi khởi động thành công:**

```
🚀 API Portal đang khởi động...
📂 Data dir: /path/to/chatbox-rag/data
📋 Chưa có đối tác nào. Tạo partner qua POST /api/v1/partners

✅ API Portal sẵn sàng tại http://localhost:8000
📖 Swagger Docs: http://localhost:8000/docs
🌐 Developer Portal: http://localhost:8000/portal/
```

**Nếu đã có partners đăng ký trước đó:**

```
🔥 Đang warmup LLM cho 2 đối tác...
  ✅ Công ty ABC (qwen2.5:3b) — sẵn sàng
  ✅ Test Corp (qwen2.5:3b) — sẵn sàng
```

---

### Bước 6: Kiểm tra hoạt động

```bash
# 1. Health check
curl http://localhost:8000/health
# → {"status":"ok","version":"1.0.0","timestamp":"..."}

# 2. Mở Developer Portal trên browser
open http://localhost:8000          # macOS
xdg-open http://localhost:8000     # Linux

# 3. Mở Swagger API docs
open http://localhost:8000/docs

# 4. Đăng ký partner đầu tiên
curl -X POST http://localhost:8000/api/v1/partners/register \
  -H "Content-Type: application/json" \
  -d '{"name": "Test Company", "website": "https://test.vn"}'
# → Nhận api_key: "pk_xxxxx..."

# 5. Upload tài liệu test
curl -X POST http://localhost:8000/api/v1/knowledge/upload \
  -H "X-API-Key: pk_xxxxx" \
  -F "file=@your_document.pdf"

# 6. Chat thử
curl -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: pk_xxxxx" \
  -H "Content-Type: application/json" \
  -d '{"message": "Giới thiệu về công ty?"}'
```

---

### Tóm tắt lệnh chạy từ đầu

```bash
# Terminal 1: Đảm bảo Ollama đang chạy
ollama serve                     # hoặc mở Ollama app trên macOS

# Terminal 2: Chạy Chatbot RAG
cd chatbox-rag
pip install -r requirements.txt  # lần đầu
ollama pull qwen2.5:3b           # lần đầu
python api_server.py             # chạy server
```

---

## Triển khai Docker

### docker-compose (khuyến nghị)

```bash
docker-compose up -d
```

File `docker-compose.yml` tự động:
- Khởi tạo container Ollama (port 11434)
- Build và chạy API server (port 8000)
- Mount volumes cho data persistence

### Kiểm tra

```bash
# Xem logs
docker-compose logs -f api

# Health check
curl http://localhost:8000/health
```

### Persistent data

| Volume | Mô tả |
|--------|--------|
| `./data/` | Partner data, leads |
| `./chroma_db/` | Vector database |
| `ollama_data` | Downloaded models |

---

## Triển khai Production

### Checklist bảo mật

- [ ] Đổi `ADMIN_API_KEY` trong `api/config.py`
- [ ] Cấu hình CORS origins cụ thể (thay vì `*`)
- [ ] Sử dụng HTTPS (reverse proxy: Nginx/Caddy)
- [ ] Đặt firewall rules cho port 8000 và 11434
- [ ] Backup định kỳ `data/` và `chroma_db/`

### Reverse Proxy (Nginx)

```nginx
server {
    listen 443 ssl;
    server_name chatbot.example.com;

    ssl_certificate     /etc/ssl/cert.pem;
    ssl_certificate_key /etc/ssl/key.pem;

    # API & Portal
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # SSE streaming
    location /api/v1/chat/stream {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }
}
```

### Systemd Service

```ini
# /etc/systemd/system/chatbot-rag.service

[Unit]
Description=Chatbot RAG API Server
After=network.target ollama.service

[Service]
Type=simple
User=chatbot
WorkingDirectory=/opt/chatbox-rag
ExecStart=/opt/chatbox-rag/venv/bin/python api_server.py
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable chatbot-rag
sudo systemctl start chatbot-rag
```

---

## Cấu hình nâng cao

### Đổi model LLM

1. Pull model mới:

```bash
ollama pull qwen2.5:7b
```

2. Sửa `api/config.py`:

```python
DEFAULT_LLM_MODEL = "qwen2.5:7b"
```

3. Restart server.

**Hoặc** tạo partner với model riêng:

```bash
curl -X POST http://localhost:8000/api/v1/partners \
  -H "X-API-Key: admin_key" \
  -H "Content-Type: application/json" \
  -d '{"name": "VIP Partner", "website": "...", "model": "qwen2.5:7b"}'
```

### Tùy chỉnh chunking

Trong `api/config.py`:

```python
CHUNK_SIZE = 800      # Tăng để giữ context dài hơn
CHUNK_OVERLAP = 150   # Tăng để tránh mất thông tin ở biên chunk
TOP_K = 5             # Số chunks retrieve (tăng = nhiều context, chậm hơn)
```

### Tùy chỉnh LLM parameters

```python
LLM_TEMPERATURE = 0.0    # 0 = deterministic, tăng = creative hơn
LLM_TOP_P = 0.9          # Nucleus sampling
LLM_NUM_PREDICT = 1024   # Max tokens output
LLM_NUM_CTX = 4096       # Context window
```

### Thêm ngành nghề mới

Sửa `domain_detector.py`:

```python
DOMAIN_KEYWORDS["du_lich"] = [
    "tour", "khách sạn", "resort", "vé máy bay",
    "visa", "hành trình", "điểm đến", ...
]

DOMAIN_NAMES["du_lich"] = "✈️ Du lịch"

SYSTEM_PROMPTS["du_lich"] = """BẠN LÀ: Trợ lý tư vấn du lịch...
..."""
```

---

## Monitoring & Debug

### Health Check

```bash
curl http://localhost:8000/health
# {"status":"ok","version":"1.0.0","timestamp":"..."}
```

### Xem logs

```bash
# Local
python api_server.py  # Logs hiển thị trên console

# Docker
docker-compose logs -f api

# Systemd
journalctl -u chatbot-rag -f
```

### Debug RAG pipeline

Bật logging chi tiết:

```python
import logging
logging.basicConfig(level=logging.INFO)
```

Log output sẽ hiển thị:

```
[RAG Agent] Rewrite: 'có loại nào' → 'Sunrise City có loại nào'
[RAG Agent] query='...' → rewrite='...' → 4 contexts
[LLM Agent] type=detail, contexts=4, answer_len=350
[Pipeline] RAG: 4 contexts, LLM: type=detail len=350
```

### Test tự động

```bash
# Chạy test 50 câu hỏi
python test_chatbot_50.py

# Hoặc dùng Demo Agent qua API
curl -X POST http://localhost:8000/api/v1/demo/test \
  -H "X-API-Key: pk_your_key" \
  -d '{"industry": "bat_dong_san"}'
```

---

## FAQ

### 1. Lỗi "ollama connection refused"

Ollama chưa chạy. Khởi động:

```bash
ollama serve
```

### 2. Model trả lời bằng tiếng Trung

Model `qwen` đôi khi output tiếng Trung. Hệ thống đã có prompt enforcement tiếng Việt. Nếu vẫn xảy ra, thử:

- Sử dụng model khác: `gemma2:2b`
- Hoặc kiểm tra prompt trong `agents/llm_agent.py`

### 3. Response chậm lần đầu

Lần request đầu tiên sau khởi động, Ollama cần load model vào RAM (~5-10s). Các request sau sẽ nhanh hơn nhờ:

- `keep_alive=-1` giữ model trong RAM
- Warmup khi server startup

### 4. Muốn dùng GPU

Ollama tự động detect NVIDIA GPU. Kiểm tra:

```bash
ollama run qwen2.5:3b "test"
# Logs sẽ hiện "using CUDA" nếu có GPU
```

macOS với Apple Silicon tự động dùng Metal acceleration.

### 5. Upload file lớn

Mặc định FastAPI nhận file tối đa ~100 MB. Tăng limit trong `api_server.py` nếu cần:

```python
app = FastAPI(..., max_upload_size=200 * 1024 * 1024)  # 200 MB
```

### 6. Backup dữ liệu

```bash
# Backup
tar -czf backup_$(date +%Y%m%d).tar.gz data/ chroma_db/

# Restore
tar -xzf backup_20240115.tar.gz
```
