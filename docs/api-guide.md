# 📗 Hướng dẫn API chi tiết — Chatbot RAG

## Mục lục

- [Xác thực](#xác-thực)
- [Chat API](#-chat-api)
- [Knowledge API](#-knowledge-api)
- [Partners API](#-partners-api)
- [Leads API](#-leads-api)
- [Demo API](#-demo-api)
- [Error Handling](#-error-handling)
- [Widget Integration](#-widget-integration)

---

## Xác thực

### API Key (Partner)

Tất cả endpoint protected yêu cầu header:

```
X-API-Key: pk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

API key nhận được khi đăng ký partner qua `POST /api/v1/partners/register`.

### Admin Key

Các endpoint quản trị (tạo/xóa partner, liệt kê tất cả partners) yêu cầu admin API key:

```
X-API-Key: admin_sk_chatbot_rag_2024
```

> ⚠️ **Quan trọng**: Thay đổi `ADMIN_API_KEY` trong `api/config.py` trước khi deploy production.

---

## 💬 Chat API

### POST `/api/v1/chat` — Chat (JSON response)

Gửi câu hỏi và nhận trả lời dạng JSON.

**Request:**

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: pk_your_key" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Dự án có bao nhiêu căn hộ?",
    "conversation_id": "conv_001",
    "history": [
      {"role": "user", "content": "Cho tôi xem dự án Sunrise"},
      {"role": "bot", "content": "Dạ, dự án Sunrise City..."}
    ]
  }'
```

**Request Body:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `message` | string | ✅ | Câu hỏi (1-2000 ký tự) |
| `conversation_id` | string | ❌ | ID cuộc hội thoại (tracking) |
| `history` | array | ❌ | Lịch sử chat (tối đa 10 messages) |

**`history` item:**

| Field | Type | Description |
|-------|------|-------------|
| `role` | string | `"user"` hoặc `"bot"` |
| `content` | string | Nội dung tin nhắn |

**Response (200):**

```json
{
  "answer": "Dạ, dự án Sunrise City có tổng cộng 500 căn hộ...",
  "domain": "bat_dong_san",
  "context_found": true,
  "conversation_id": "conv_001"
}
```

---

### POST `/api/v1/chat/stream` — Chat (SSE Streaming)

Giống `/chat` nhưng trả về response từng token qua Server-Sent Events.

**Request:** Giống `/api/v1/chat`.

**Response (SSE stream):**

```
data: {"token": "Dạ", "done": false}

data: {"token": ", ", "done": false}

data: {"token": "dự án", "done": false}

...

data: {"answer": "Dạ, dự án Sunrise City...", "done": true, "domain": "bat_dong_san"}
```

**JavaScript Client Example:**

```javascript
const response = await fetch('/api/v1/chat/stream', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'X-API-Key': 'pk_your_key'
  },
  body: JSON.stringify({ message: 'Giá căn hộ 2PN?', history: [] })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const lines = decoder.decode(value).split('\n');
  for (const line of lines) {
    if (line.startsWith('data: ')) {
      const data = JSON.parse(line.slice(6));
      if (data.token) {
        // Append token to UI
        chatBox.innerHTML += data.token;
      }
      if (data.done) break;
    }
  }
}
```

---

## 📚 Knowledge API

### POST `/api/v1/knowledge/upload` — Upload tri thức

**Request:**

```bash
curl -X POST http://localhost:8000/api/v1/knowledge/upload \
  -H "X-API-Key: pk_your_key" \
  -F "file=@brochure.pdf"
```

**Định dạng hỗ trợ:**

| Format | Extension | Ghi chú |
|--------|-----------|---------|
| PDF | `.pdf` | Trích xuất text bằng pypdf |
| Text | `.txt` | UTF-8 encoding |
| Word | `.docx` | Paragraphs extraction |
| Ảnh | `.png`, `.jpg`, `.jpeg` | OCR bằng pytesseract (cần cài Tesseract) |

**Response (200):**

```json
{
  "success": true,
  "filename": "brochure.pdf",
  "chunks_added": 42,
  "total_chunks": 42,
  "domain_detected": "🏠 Bất động sản"
}
```

---

### GET `/api/v1/knowledge/stats` — Thống kê tri thức

**Request:**

```bash
curl -H "X-API-Key: pk_your_key" http://localhost:8000/api/v1/knowledge/stats
```

**Response (200):**

```json
{
  "partner_name": "Công ty ABC",
  "domain": "🏠 Bất động sản",
  "total_chunks": 42,
  "model": "qwen2.5:3b"
}
```

---

### DELETE `/api/v1/knowledge` — Xóa toàn bộ

```bash
curl -X DELETE -H "X-API-Key: pk_your_key" http://localhost:8000/api/v1/knowledge
```

**Response (200):**

```json
{
  "success": true,
  "message": "Đã xóa toàn bộ tri thức. Sẵn sàng nạp bộ dữ liệu mới."
}
```

---

## 🤝 Partners API

### POST `/api/v1/partners/register` — Đăng ký (Public)

**Request:**

```bash
curl -X POST http://localhost:8000/api/v1/partners/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Công ty ABC",
    "website": "https://abc.vn",
    "industry": "bat_dong_san"
  }'
```

**Request Body:**

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `name` | string | ✅ | — | Tên doanh nghiệp (2-200 chars) |
| `website` | string | ❌ | `""` | URL website |
| `industry` | string | ❌ | `"chung"` | Ngành: `bat_dong_san`, `y_te`, `giao_duc`, `nha_hang`, `chung` |

**Response (201):**

```json
{
  "id": "a1b2c3d4",
  "name": "Công ty ABC",
  "website": "https://abc.vn",
  "api_key": "pk_1a2b3c4d5e6f...",
  "domain": "bat_dong_san",
  "model": "qwen2.5:3b",
  "created_at": "2024-01-15T10:30:00Z",
  "total_chunks": 0,
  "widget_config": {
    "company_name": "Công ty ABC",
    "primary_color": "#2563eb",
    "welcome_message": "Xin chào! Công ty ABC có thể giúp gì cho bạn?",
    "logo_url": "",
    "position": "bottom-right"
  }
}
```

---

### POST `/api/v1/partners` — Tạo partner (Admin)

```bash
curl -X POST http://localhost:8000/api/v1/partners \
  -H "X-API-Key: admin_sk_chatbot_rag_2024" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Partner",
    "website": "https://test.vn",
    "domain": "y_te",
    "model": "qwen2.5:3b"
  }'
```

---

### GET `/api/v1/partners` — Liệt kê (Admin)

```bash
curl -H "X-API-Key: admin_sk_chatbot_rag_2024" http://localhost:8000/api/v1/partners
```

---

### GET `/api/v1/partners/me` — Thông tin hiện tại

```bash
curl -H "X-API-Key: pk_your_key" http://localhost:8000/api/v1/partners/me
```

---

### PUT `/api/v1/partners/widget` — Cập nhật widget

```bash
curl -X PUT http://localhost:8000/api/v1/partners/widget \
  -H "X-API-Key: pk_your_key" \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "ABC Corp",
    "primary_color": "#e11d48",
    "welcome_message": "Xin chào!",
    "logo_url": "https://abc.vn/logo.png",
    "position": "bottom-right"
  }'
```

**Widget Config Fields:**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `company_name` | string | Partner name | Tên hiển thị trên widget |
| `primary_color` | string | `#2563eb` | Màu chủ đạo (hex) |
| `welcome_message` | string | Auto | Tin nhắn chào mừng |
| `logo_url` | string | `""` | URL logo |
| `position` | string | `bottom-right` | Vị trí: `bottom-right` hoặc `bottom-left` |

---

### GET `/api/v1/partners/widget?key=` — Lấy widget config (Public)

```bash
curl "http://localhost:8000/api/v1/partners/widget?key=pk_your_key"
```

---

### DELETE `/api/v1/partners/{partner_id}` — Xóa (Admin)

```bash
curl -X DELETE \
  -H "X-API-Key: admin_sk_chatbot_rag_2024" \
  http://localhost:8000/api/v1/partners/a1b2c3d4
```

---

## 📊 Leads API

### POST `/api/v1/leads` — Lưu lead

```bash
curl -X POST http://localhost:8000/api/v1/leads \
  -H "X-API-Key: pk_your_key" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Nguyễn Văn A",
    "phone": "0901234567",
    "source": "widget",
    "notes": "Quan tâm căn 2PN"
  }'
```

### GET `/api/v1/leads` — Danh sách leads

```bash
curl -H "X-API-Key: pk_your_key" "http://localhost:8000/api/v1/leads?status=new"
```

---

## 🎨 Demo API

### POST `/api/v1/demo/test` — Chạy test tự động

```bash
curl -X POST http://localhost:8000/api/v1/demo/test \
  -H "X-API-Key: pk_your_key" \
  -H "Content-Type: application/json" \
  -d '{"industry": "bat_dong_san"}'
```

Chạy bộ câu hỏi mẫu cho ngành → xuất CSV report.

**Industries hỗ trợ:** `bat_dong_san`, `y_te`, `giao_duc`, `nha_hang`

---

## ❌ Error Handling

### HTTP Status Codes

| Code | Ý nghĩa |
|------|---------|
| `200` | Thành công |
| `201` | Tạo mới thành công |
| `400` | Request không hợp lệ (thiếu field, format sai) |
| `401` | API Key không hợp lệ |
| `403` | Không phải admin key |
| `404` | Không tìm thấy resource |
| `422` | File không xử lý được |

### Error Response Format

```json
{
  "detail": "API Key không hợp lệ. Vui lòng kiểm tra lại hoặc liên hệ admin."
}
```

---

## 🧩 Widget Integration

### Cách đơn giản nhất

Dán 1 dòng script vào trước `</body>`:

```html
<script src="http://your-server/portal/widget.js"
        data-api-key="pk_your_key"
        data-server="http://your-server"></script>
```

### HTML Attributes tùy chỉnh

| Attribute | Description | Default |
|-----------|-------------|---------|
| `data-api-key` | API Key (bắt buộc) | — |
| `data-server` | URL server (bắt buộc) | — |
| `data-color` | Màu chủ đạo | Từ widget config |
| `data-title` | Tiêu đề widget | Từ widget config |
| `data-welcome` | Tin nhắn chào mừng | Từ widget config |

### Widget Features

- 💬 Chat streaming real-time (SSE)
- 📱 Responsive (mobile + desktop)
- 🔄 History localStorage (client-side)
- 📋 Lead capture form
- 🎨 Tùy chỉnh theme qua API hoặc HTML attributes
- 🚫 No-cache — luôn load phiên bản mới nhất
