"""
app.py — Streamlit UI cho Chatbot RAG
======================================
Giao diện chính gồm:
  - Sidebar: Upload files, chọn model, xem thống kê, xóa tri thức
  - Main: Chat window với lịch sử hội thoại và source citations

Chạy: streamlit run app.py
"""

import streamlit as st

from data_loader import get_combined_text, get_supported_extensions, load_file
from domain_detector import detect_domain, get_domain_display_name, get_system_prompt
from rag_engine import ChatbotRAG

# =============================================================================
# CẤU HÌNH TRANG
# =============================================================================

st.set_page_config(
    page_title="Chatbot RAG — Trợ lý Tri thức Doanh nghiệp",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =============================================================================
# CUSTOM CSS — Giao diện đẹp, chuyên nghiệp cho SME
# =============================================================================

st.markdown(
    """
<style>
    /* === GLOBAL === */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    .stApp {
        font-family: 'Inter', sans-serif;
    }

    /* === HEADER === */
    .main-header {
        background: linear-gradient(135deg, #1e3a5f 0%, #2d5f8a 50%, #1a7f6d 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: white;
        text-align: center;
    }
    .main-header h1 {
        margin: 0;
        font-size: 1.8rem;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    .main-header p {
        margin: 0.5rem 0 0 0;
        opacity: 0.85;
        font-size: 0.95rem;
    }

    /* === SIDEBAR STATS === */
    .stat-card {
        background: linear-gradient(135deg, #f0f4f8 0%, #e2e8f0 100%);
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 0.75rem;
        border-left: 4px solid #2d5f8a;
    }
    .stat-card .stat-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: #64748b;
        font-weight: 600;
    }
    .stat-card .stat-value {
        font-size: 1.3rem;
        font-weight: 700;
        color: #1e3a5f;
        margin-top: 0.25rem;
    }

    /* === SOURCE CARD === */
    .source-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin-top: 0.5rem;
        font-size: 0.85rem;
    }
    .source-card .source-title {
        font-weight: 600;
        color: #2d5f8a;
        margin-bottom: 0.25rem;
    }
    .source-card .source-content {
        color: #64748b;
        font-size: 0.8rem;
    }

    /* === DOMAIN BADGE === */
    .domain-badge {
        display: inline-block;
        background: linear-gradient(135deg, #1a7f6d 0%, #2d8f7d 100%);
        color: white;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin: 0.5rem 0;
    }

    /* === UPLOAD SUCCESS === */
    .upload-success {
        background: linear-gradient(135deg, #dcfce7 0%, #bbf7d0 100%);
        border: 1px solid #86efac;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        color: #166534;
        font-weight: 500;
        margin: 0.5rem 0;
    }

    /* === CHAT AREA === */
    .stChatMessage {
        border-radius: 12px !important;
    }

    /* === WELCOME CARD === */
    .welcome-card {
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 50%, #f0fdf4 100%);
        border: 1px solid #bae6fd;
        border-radius: 12px;
        padding: 2rem;
        text-align: center;
        margin: 2rem 0;
    }
    .welcome-card h3 {
        color: #1e3a5f;
        margin-bottom: 1rem;
    }
    .welcome-card p {
        color: #64748b;
        font-size: 0.95rem;
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""",
    unsafe_allow_html=True,
)

# =============================================================================
# KHỞI TẠO SESSION STATE
# =============================================================================

if "rag_engine" not in st.session_state:
    st.session_state.rag_engine = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "domain" not in st.session_state:
    st.session_state.domain = "chung"
if "total_files" not in st.session_state:
    st.session_state.total_files = 0
if "total_chunks" not in st.session_state:
    st.session_state.total_chunks = 0
if "processed_files" not in st.session_state:
    st.session_state.processed_files = []


def get_engine() -> ChatbotRAG:
    """Lấy hoặc khởi tạo RAG engine."""
    if st.session_state.rag_engine is None:
        model = st.session_state.get("selected_model", "gemma2:2b")
        st.session_state.rag_engine = ChatbotRAG(model_name=model)
    return st.session_state.rag_engine


# =============================================================================
# HEADER
# =============================================================================

st.markdown(
    """
<div class="main-header">
    <h1>🤖 Chatbot RAG — Trợ lý Tri thức Doanh nghiệp</h1>
    <p>Nạp tài liệu. Đặt câu hỏi. Nhận câu trả lời chính xác từ dữ liệu của bạn.</p>
</div>
""",
    unsafe_allow_html=True,
)

# =============================================================================
# SIDEBAR
# =============================================================================

with st.sidebar:
    st.markdown("## ⚙️ Cấu hình")

    # --- Chọn Model ---
    model_options = ["qwen2.5:1.5b", "gemma2:2b", "phi3:mini", "llama3.2:1b"]
    selected_model = st.selectbox(
        "🧠 Model LLM",
        model_options,
        index=0,
        help="Chọn model Ollama. Cần đã pull model trước đó.",
    )

    # Cập nhật model nếu thay đổi
    if st.session_state.get("selected_model") != selected_model:
        st.session_state.selected_model = selected_model
        if st.session_state.rag_engine is not None:
            st.session_state.rag_engine.update_model(selected_model)

    st.markdown("---")

    # --- Upload Files ---
    st.markdown("## 📂 Nạp Tri thức")

    extensions = get_supported_extensions()
    uploaded_files = st.file_uploader(
        "Upload tài liệu",
        type=extensions,
        accept_multiple_files=True,
        help=f"Định dạng hỗ trợ: {', '.join(extensions).upper()}",
    )

    if uploaded_files:
        # Lọc ra files chưa xử lý
        new_files = [
            f
            for f in uploaded_files
            if f.name not in st.session_state.processed_files
        ]

        if new_files:
            if st.button("📥 Nạp tài liệu", type="primary", use_container_width=True):
                engine = get_engine()
                all_docs = []
                progress_bar = st.progress(0)

                for i, file in enumerate(new_files):
                    progress_bar.progress(
                        (i + 1) / len(new_files),
                        text=f"Đang xử lý: {file.name}...",
                    )

                    try:
                        docs = load_file(file)
                        all_docs.extend(docs)
                        st.session_state.processed_files.append(file.name)
                        st.session_state.total_files += 1
                    except Exception as e:
                        st.error(f"❌ Lỗi xử lý {file.name}: {str(e)}")

                if all_docs:
                    # Detect domain từ nội dung
                    combined_text = get_combined_text(all_docs)
                    detected = detect_domain(combined_text)
                    st.session_state.domain = detected
                    engine.set_domain(detected)

                    # Nạp vào vector store
                    num_chunks = engine.ingest_documents(all_docs)
                    st.session_state.total_chunks += num_chunks

                    progress_bar.empty()

                    st.markdown(
                        f"""
                    <div class="upload-success">
                        ✅ Đã nạp <b>{len(new_files)}</b> file →
                        <b>{num_chunks}</b> chunks
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )

                    st.rerun()

    st.markdown("---")

    # --- Thống kê ---
    st.markdown("## 📊 Thống kê")

    domain_name = get_domain_display_name(st.session_state.domain)
    st.markdown(
        f"""
    <div class="stat-card">
        <div class="stat-label">Lĩnh vực nhận diện</div>
        <div class="domain-badge">{domain_name}</div>
    </div>
    <div class="stat-card">
        <div class="stat-label">Tài liệu đã nạp</div>
        <div class="stat-value">{st.session_state.total_files} files</div>
    </div>
    <div class="stat-card">
        <div class="stat-label">Chunks trong Vector DB</div>
        <div class="stat-value">{st.session_state.total_chunks} chunks</div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # --- Danh sách files đã nạp ---
    if st.session_state.processed_files:
        with st.expander("📋 Files đã nạp"):
            for fname in st.session_state.processed_files:
                st.markdown(f"- `{fname}`")

    st.markdown("---")

    # --- Xóa tri thức ---
    if st.button("🗑️ Xóa toàn bộ tri thức", use_container_width=True):
        engine = get_engine()
        engine.clear_knowledge()
        st.session_state.chat_history = []
        st.session_state.domain = "chung"
        st.session_state.total_files = 0
        st.session_state.total_chunks = 0
        st.session_state.processed_files = []
        st.success("✅ Đã xóa toàn bộ tri thức. Sẵn sàng nạp bộ dữ liệu mới.")
        st.rerun()

    # --- Thông tin ---
    st.markdown("---")
    st.markdown(
        """
    <div style="font-size: 0.75rem; color: #94a3b8; text-align: center;">
        🔒 100% Local — Dữ liệu không rời máy<br>
        Powered by Ollama + ChromaDB
    </div>
    """,
        unsafe_allow_html=True,
    )

# =============================================================================
# MAIN CHAT AREA
# =============================================================================

# Welcome message nếu chưa có lịch sử chat
if not st.session_state.chat_history:
    st.markdown(
        """
    <div class="welcome-card">
        <h3>👋 Chào mừng bạn đến với Chatbot RAG!</h3>
        <p>
            <b>Bước 1:</b> Upload tài liệu (PDF, DOCX, TXT, ảnh) ở thanh bên trái.<br>
            <b>Bước 2:</b> Nhấn "Nạp tài liệu" để hệ thống xử lý và lưu trữ.<br>
            <b>Bước 3:</b> Đặt câu hỏi — chatbot sẽ trả lời dựa trên dữ liệu của bạn.
        </p>
        <p style="font-size: 0.85rem; margin-top: 1rem; color: #64748b;">
            💡 Hệ thống tự động nhận diện lĩnh vực (BĐS, Y tế, Giáo dục, ...) và
            tùy chỉnh phong cách trả lời phù hợp.
        </p>
    </div>
    """,
        unsafe_allow_html=True,
    )

# Hiển thị lịch sử chat
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- Chat Input ---
if prompt := st.chat_input("💬 Đặt câu hỏi về tài liệu của bạn..."):
    # Hiển thị tin nhắn user
    st.session_state.chat_history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Gọi RAG engine với streaming
    with st.chat_message("assistant"):
        engine = get_engine()
        result = engine.query_stream(prompt)

        if result["stream"] is None:
            # Không có context (chưa nạp tri thức)
            st.markdown(result["answer"])
            answer_text = result["answer"]
        else:
            # Streaming response — hiển thị từng token
            answer_text = st.write_stream(result["stream"])

    # Lưu vào lịch sử
    st.session_state.chat_history.append(
        {
            "role": "assistant",
            "content": answer_text,
        }
    )
