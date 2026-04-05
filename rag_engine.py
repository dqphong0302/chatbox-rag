"""
rag_engine.py — Core RAG Engine (Embedding → ChromaDB → Retrieval → LLM)
=========================================================================
Class ChatbotRAG đóng gói toàn bộ pipeline:
  1. Nhận documents → chunk text → tạo embeddings
  2. Lưu vào ChromaDB (local, persistent)
  3. Khi user hỏi: retrieve top-K chunks → build prompt → gọi Ollama LLM
  4. Strict guardrailing: CHỈ trả lời từ context, không hallucinate

Thiết kế cho SME Việt Nam — chạy 100% local, không gửi dữ liệu lên cloud.
"""

import os
import shutil

import chromadb
from chromadb.api.types import EmbeddingFunction, Documents, Embeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaLLM
from sentence_transformers import SentenceTransformer

from domain_detector import get_system_prompt

# =============================================================================
# CẤU HÌNH MẶC ĐỊNH
# =============================================================================

DEFAULT_MODEL = "qwen2.5:1.5b"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHROMA_PERSIST_DIR = "./chroma_db"
COLLECTION_NAME = "knowledge_base"

# Chunking params
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# Retrieval params
TOP_K = 3

# LLM params — Temperature 0 để giảm hallucination tối đa
LLM_TEMPERATURE = 0.0
LLM_TOP_P = 0.9


# =============================================================================
# LOCAL EMBEDDING FUNCTION
# Dùng sentence-transformers đã cài sẵn thay vì ChromaDB default (cần internet)
# =============================================================================


class LocalEmbeddingFunction(EmbeddingFunction):
    """Embedding function sử dụng sentence-transformers local."""

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        self._model = SentenceTransformer(model_name)

    def __call__(self, input: Documents) -> Embeddings:
        embeddings = self._model.encode(input, show_progress_bar=False)
        return embeddings.tolist()


class ChatbotRAG:
    """
    Engine RAG chính — xử lý toàn bộ flow từ nạp tri thức đến trả lời.

    Attributes:
        model_name: Tên model Ollama (vd: "gemma2:2b", "phi3:mini").
        domain: Lĩnh vực đã detect (vd: "bat_dong_san", "y_te").
        doc_count: Số lượng document chunks đã nạp.
    """

    def __init__(self, model_name: str = DEFAULT_MODEL):
        """
        Khởi tạo RAG engine.

        Args:
            model_name: Model Ollama để sử dụng.
        """
        self.model_name = model_name
        self.domain = "chung"
        self.doc_count = 0

        # --- Text Splitter ---
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", ", ", " ", ""],
        )

        # --- Embedding Model (local, không cần internet) ---
        self._embedding_fn = LocalEmbeddingFunction(EMBEDDING_MODEL)

        # --- ChromaDB (local, persistent) ---
        self._chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        self._collection = self._chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self._embedding_fn,
        )

        # --- Ollama LLM ---
        self._llm = OllamaLLM(
            model=model_name,
            temperature=LLM_TEMPERATURE,
            top_p=LLM_TOP_P,
            num_predict=512,
            num_ctx=2048,  # Context window nhỏ hơn → nhanh hơn
        )

        # Cập nhật doc_count từ collection sẵn có
        self.doc_count = self._collection.count()

    # =========================================================================
    # NẠP TRI THỨC
    # =========================================================================

    def ingest_documents(self, documents: list[Document]) -> int:
        """
        Nạp documents vào vector store.

        Flow: Documents → Chunk → Embed (local) → Lưu ChromaDB

        Args:
            documents: List LangChain Document objects.

        Returns:
            Số lượng chunks đã nạp.
        """
        if not documents:
            return 0

        # Chunk documents
        chunks = self._splitter.split_documents(documents)

        if not chunks:
            return 0

        # Chuẩn bị data cho ChromaDB
        ids = []
        texts = []
        metadatas = []

        existing_count = self._collection.count()

        for i, chunk in enumerate(chunks):
            chunk_id = f"doc_{existing_count + i}"
            ids.append(chunk_id)
            texts.append(chunk.page_content)
            metadatas.append(chunk.metadata)

        # Nạp vào ChromaDB (embed bằng LocalEmbeddingFunction)
        self._collection.add(
            ids=ids,
            documents=texts,
            metadatas=metadatas,
        )

        self.doc_count = self._collection.count()
        return len(chunks)

    # =========================================================================
    # TRUY VẤN
    # =========================================================================

    def _build_prompt(self, question: str) -> tuple[str, bool]:
        """
        Retrieve context + build prompt. Dùng chung cho cả query() và query_stream().

        Returns:
            Tuple (full_prompt, has_context)
        """
        if self.doc_count == 0:
            return "", False

        # --- Retrieve top-K chunks ---
        results = self._collection.query(
            query_texts=[question],
            n_results=min(TOP_K, self.doc_count),
        )

        contexts = []
        if results and results["documents"] and results["documents"][0]:
            for doc_text in results["documents"][0]:
                contexts.append(doc_text)

        if not contexts:
            return "", False

        context_text = "\n\n---\n\n".join(contexts)
        system_prompt = get_system_prompt(self.domain)

        full_prompt = f"""{system_prompt}

[TÀI LIỆU]:
{context_text}

CÂU HỎI: {question}
TRẢ LỜI:"""

        return full_prompt, True

    def query(self, question: str) -> dict:
        """Truy vấn RAG (non-streaming, dùng cho testing)."""
        prompt, has_context = self._build_prompt(question)

        if not has_context:
            return {
                "answer": (
                    "⚠️ Chưa có tri thức nào được nạp. "
                    "Vui lòng upload tài liệu ở sidebar trước khi đặt câu hỏi."
                ),
                "context_found": False,
            }

        try:
            answer = self._llm.invoke(prompt)
        except Exception as e:
            answer = (
                f"❌ Lỗi kết nối Ollama: {str(e)}\n\n"
                "Hãy đảm bảo Ollama đang chạy (`ollama serve`) "
                f"và đã pull model (`ollama pull {self.model_name}`)."
            )

        return {"answer": answer, "context_found": True}

    def query_stream(self, question: str) -> dict:
        """
        Truy vấn RAG với streaming — trả về generator để Streamlit hiển thị
        từng token real-time, giúp người dùng không phải chờ toàn bộ response.

        Returns:
            Dict chứa:
                - "stream": Generator[str] hoặc None nếu chưa nạp tri thức.
                - "answer": Câu trả lời tĩnh (chỉ khi không có context).
        """
        prompt, has_context = self._build_prompt(question)

        if not has_context:
            return {
                "stream": None,
                "answer": (
                    "⚠️ Chưa có tri thức nào được nạp. "
                    "Vui lòng upload tài liệu ở sidebar trước khi đặt câu hỏi."
                ),
            }

        def _generate():
            try:
                for chunk in self._llm.stream(prompt):
                    yield chunk
            except Exception as e:
                yield (
                    f"\n\n❌ Lỗi kết nối Ollama: {str(e)}\n\n"
                    "Hãy đảm bảo Ollama đang chạy (`ollama serve`) "
                    f"và đã pull model (`ollama pull {self.model_name}`)."
                )

        return {"stream": _generate(), "answer": ""}

    # =========================================================================
    # QUẢN LÝ TRI THỨC
    # =========================================================================

    def clear_knowledge(self) -> None:
        """Xóa toàn bộ vector store để nạp bộ tri thức mới."""
        self._chroma_client.delete_collection(COLLECTION_NAME)
        self._collection = self._chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self._embedding_fn,
        )
        self.doc_count = 0
        self.domain = "chung"

    def set_domain(self, domain: str) -> None:
        """Cập nhật domain (lĩnh vực) cho engine."""
        self.domain = domain

    def update_model(self, model_name: str) -> None:
        """Đổi model Ollama đang sử dụng."""
        self.model_name = model_name
        self._llm = OllamaLLM(
            model=model_name,
            temperature=LLM_TEMPERATURE,
            top_p=LLM_TOP_P,
            num_predict=512,
            num_ctx=2048,
        )

    def get_stats(self) -> dict:
        """Trả về thống kê hiện tại của engine."""
        return {
            "model": self.model_name,
            "domain": self.domain,
            "doc_count": self.doc_count,
            "chroma_dir": CHROMA_PERSIST_DIR,
        }
