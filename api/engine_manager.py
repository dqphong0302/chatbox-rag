"""
api/engine_manager.py — Quản lý RAG Engine per Partner
=======================================================
Mỗi partner có 1 RAG engine riêng với ChromaDB collection tách biệt.
Engine được cache trong memory để tái sử dụng giữa các request.
"""

import chromadb
from chromadb.api.types import EmbeddingFunction, Documents, Embeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaLLM
from sentence_transformers import SentenceTransformer

from api.config import (
    CHROMA_PERSIST_DIR,
    EMBEDDING_MODEL,
    DEFAULT_LLM_MODEL,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    TOP_K,
    LLM_TEMPERATURE,
    LLM_TOP_P,
    LLM_NUM_PREDICT,
    LLM_NUM_CTX,
)
from domain_detector import get_system_prompt
from agents.rag_agent import RAGAgent
from agents.llm_agent import LLMAgent
from agents.pipeline import AgentPipeline


# =============================================================================
# LOCAL EMBEDDING (tái sử dụng logic từ rag_engine.py)
# =============================================================================


class LocalEmbeddingFunction(EmbeddingFunction):
    """Embedding function sử dụng sentence-transformers local."""

    _instance = None
    _model = None

    @classmethod
    def get_instance(cls, model_name: str = EMBEDDING_MODEL):
        """Singleton — chỉ load model 1 lần."""
        if cls._instance is None:
            cls._instance = cls(model_name)
        return cls._instance

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        if LocalEmbeddingFunction._model is None:
            LocalEmbeddingFunction._model = SentenceTransformer(model_name)

    def __call__(self, input: Documents) -> Embeddings:
        embeddings = self._model.encode(input, show_progress_bar=False)
        return embeddings.tolist()


# =============================================================================
# PARTNER ENGINE — RAG engine riêng cho từng đối tác
# =============================================================================


class PartnerRAGEngine:
    """
    RAG Engine cho 1 partner cụ thể.

    Mỗi partner có collection riêng trong ChromaDB (cùng thư mục ./chroma_db/),
    sử dụng convention: partner_{id}_kb
    """

    def __init__(self, partner_id: str, model_name: str = DEFAULT_LLM_MODEL, domain: str = "chung"):
        self.partner_id = partner_id
        self.model_name = model_name
        self.domain = domain
        self.doc_count = 0

        # Collection name riêng cho partner
        self._collection_name = f"partner_{partner_id}_kb"

        # Text Splitter — separators tối ưu cho tiếng Việt
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=[
                "\n\n\n",    # Multi-paragraph boundary
                "\n\n",      # Paragraph boundary
                "\n",        # Line break
                ". ",        # Sentence end (Vietnamese/English)
                "! ",        # Exclamation
                "? ",        # Question mark
                "; ",        # Semicolon
                ": ",        # Colon — common in Vietnamese docs
                ", ",        # Comma
                " ",         # Word
                "",          # Character
            ],
        )

        # Embedding (singleton — chia sẻ giữa các partners)
        self._embedding_fn = LocalEmbeddingFunction.get_instance(EMBEDDING_MODEL)

        # ChromaDB
        self._chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        self._collection = self._chroma_client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self._embedding_fn,
        )

        # Ollama LLM — keep_alive=-1 giữ model trong RAM vĩnh viễn, giảm latency
        self._llm = OllamaLLM(
            model=model_name,
            temperature=LLM_TEMPERATURE,
            top_p=LLM_TOP_P,
            num_predict=LLM_NUM_PREDICT,
            num_ctx=LLM_NUM_CTX,
            keep_alive=-1,  # Không unload model — phản hồi tức thì
        )

        # Cập nhật doc_count từ collection sẵn có
        self.doc_count = self._collection.count()

        # ----- Multi-Agent Pipeline -----
        self._rag_agent = RAGAgent(
            collection=self._collection, llm=self._llm, top_k=TOP_K,
        )
        self._llm_agent = LLMAgent(llm=self._llm, domain=domain)
        self._pipeline = AgentPipeline(
            rag_agent=self._rag_agent, llm_agent=self._llm_agent,
        )

    def warmup(self) -> None:
        """
        Gọi 1 prompt nhỏ để Ollama load model vào RAM trước.
        Sau warmup, mọi request sẽ phản hồi tức thì không cần chờ load.
        """
        try:
            self._llm.invoke("hi")
        except Exception:
            pass  # Ignore — sẽ retry khi có request thật

    # -------------------------------------------------------------------------
    # NẠP TRI THỨC
    # -------------------------------------------------------------------------

    def ingest_documents(self, documents: list[Document]) -> int:
        """Nạp documents vào vector store. Trả về số chunks đã nạp."""
        if not documents:
            return 0

        chunks = self._splitter.split_documents(documents)
        if not chunks:
            return 0

        ids = []
        texts = []
        metadatas = []
        existing_count = self._collection.count()

        for i, chunk in enumerate(chunks):
            chunk_id = f"doc_{existing_count + i}"
            ids.append(chunk_id)
            texts.append(chunk.page_content)
            metadatas.append(chunk.metadata)

        self._collection.add(ids=ids, documents=texts, metadatas=metadatas)
        self.doc_count = self._collection.count()
        return len(chunks)

    # -------------------------------------------------------------------------
    # TRUY VẤN — Tối ưu retrieval + prompt
    # -------------------------------------------------------------------------

    # Ngưỡng khoảng cách cosine — chỉ loại context hoàn toàn không liên quan
    # ChromaDB cosine: 0 = identical, 2 = opposite. 1.2 giữ hầu hết kết quả liên quan
    _RELEVANCE_THRESHOLD = 1.2

    def _retrieve_contexts(self, question: str) -> list[str]:
        """
        Multi-query retrieval: query gốc + 1 biến thể rephrased
        để tăng recall. Loại context có distance quá cao (không liên quan).
        """
        if self.doc_count == 0:
            return []

        n = min(TOP_K, self.doc_count)

        # Query gốc
        results = self._collection.query(
            query_texts=[question],
            n_results=n,
            include=["documents", "distances"],
        )

        # Thu thập context + lọc theo relevance
        seen = set()
        contexts = []

        if results and results["documents"] and results["documents"][0]:
            docs = results["documents"][0]
            distances = results["distances"][0] if results.get("distances") else [0] * len(docs)

            for doc_text, dist in zip(docs, distances):
                # ChromaDB cosine distance: 0 = identical, 2 = opposite
                # Chỉ giữ context có distance < threshold
                if dist < self._RELEVANCE_THRESHOLD and doc_text not in seen:
                    seen.add(doc_text)
                    contexts.append(doc_text)

        return contexts

    # Từ khóa nhận diện hội thoại thông thường (chào hỏi, cảm ơn...)
    _GREETING_PATTERNS = {
        "chào", "xin chào", "hello", "hi", "hey", "chao", "alo",
        "cảm ơn", "cám ơn", "thanks", "thank you", "tạm biệt",
        "bye", "ok", "được", "tốt", "bạn là ai", "bạn tên gì",
        "giúp gì", "hỗ trợ", "giúp tôi", "bạn làm gì",
    }

    def _is_conversational(self, question: str) -> bool:
        """Nhận diện tin nhắn hội thoại (chào, cảm ơn, hỏi thăm...)."""
        q = question.strip().lower().rstrip("?!.,")
        # Exact match hoặc bắt đầu bằng greeting
        if q in self._GREETING_PATTERNS:
            return True
        for pattern in self._GREETING_PATTERNS:
            if q.startswith(pattern):
                return True
        # Quá ngắn (1-2 từ) thường là chào hỏi
        if len(q.split()) <= 2 and len(q) < 20:
            return True
        return False

    def _build_conversational_prompt(self, question: str, history: list[dict] = None) -> str:
        """Prompt cho hội thoại thông thường (không cần tri thức)."""
        system_prompt = get_system_prompt(self.domain)
        history_text = self._format_history(history)
        return f"""{system_prompt}

Bạn là trợ lý AI lịch sự, chuyên nghiệp. Hãy trả lời tin nhắn sau.
QUY TẮC VĂN PHONG:
- Luôn mở đầu bằng "Dạ" hoặc "Vâng".
- Xưng hô "em" (mình) và gọi khách là "anh/chị".
- Kết thúc câu bằng "ạ" khi phù hợp.
{history_text}
TIN NHẮN: {question}
TRẢ LỜI:"""

    def _format_history(self, history: list[dict] = None) -> str:
        """Format lịch sử hội thoại thành text cho prompt."""
        if not history:
            return ""
        lines = ["\nLỊCH SỬ HỘI THOẠI GẦN NHẤT:"]
        for msg in history[-10:]:
            role = "Khách" if msg["role"] == "user" else "Tư vấn"
            lines.append(f"- {role}: {msg['content'][:300]}")
        lines.append("")
        return "\n".join(lines)

    def _build_prompt(self, question: str, history: list[dict] = None) -> tuple[str, bool]:
        """Retrieve context + build prompt tối ưu."""
        contexts = self._retrieve_contexts(question)

        if not contexts:
            # Không tìm được context — kiểm tra xem là hội thoại hay câu hỏi tri thức
            if self._is_conversational(question):
                # Chào hỏi / small talk → dùng LLM trả lời trực tiếp
                return self._build_conversational_prompt(question, history), True
            elif self.doc_count == 0:
                # Chưa có tri thức nào
                return "", False
            else:
                # Có tri thức nhưng không liên quan → vẫn cố trả lời
                system_prompt = get_system_prompt(self.domain)
                fallback = f"""{system_prompt}

Người dùng hỏi một câu mà tôi không tìm thấy thông tin cụ thể trong tài liệu.
Hãy lịch sự cho biết rằng câu hỏi này nằm ngoài phạm vi tài liệu hiện có,
và gợi ý người dùng thử hỏi câu khác hoặc liên hệ trực tiếp để được hỗ trợ.

CÂU HỎI: {question}
TRẢ LỜI:"""
                return fallback, True

        # Đánh số context để LLM dễ dẫn nguồn
        numbered = []
        for i, ctx in enumerate(contexts, 1):
            numbered.append(f"[Tài liệu {i}]:\n{ctx}")

        context_text = "\n\n---\n\n".join(numbered)
        system_prompt = get_system_prompt(self.domain)
        history_text = self._format_history(history)

        full_prompt = f"""Bạn là chuyên viên tư vấn bất động sản chuyên nghiệp. Thông tin sau ĐÃ ĐƯỢC CUNG CẤP cho bạn:

{context_text}

===
NHIỆM VỤ: Trả lời câu hỏi của khách hàng DỰA TRÊN thông tin ở trên.

VĂN PHONG BẮT BUỘC:
- Mở đầu câu trả lời bằng "Dạ" hoặc "Vâng".
- Xưng "em", gọi khách là "anh/chị".
- Kết thúc câu bằng "ạ".

QUY TẮC NỘI DUNG:
1. ĐỌC KỸ toàn bộ thông tin trên rồi mới trả lời.
2. PHẢI trích xuất và sử dụng thông tin từ tài liệu để trả lời. KHÔNG được bịa thông tin.
3. Trả lời chi tiết, đầy đủ. Dùng gạch đầu dòng khi liệt kê.
4. Mỗi câu hỏi khác nhau PHẢI có câu trả lời khác nhau dựa trên nội dung tài liệu.
5. TUYỆT ĐỐI KHÔNG nói "xin lỗi", "không tìm thấy", "chưa có thông tin" nếu tài liệu có chứa nội dung liên quan.
6. Nếu có LỊCH SỬ HỘI THOẠI, hãy hiểu ngữ cảnh để trả lời follow-up chính xác.
{history_text}
CÂU HỎI: {question}
TRẢ LỜI:"""

        return full_prompt, True

    def query(self, question: str, history: list[dict] = None) -> dict:
        """Truy vấn RAG — non-streaming, sử dụng Multi-Agent Pipeline."""
        if self.doc_count == 0:
            return {
                "answer": "⚠️ Chưa có tri thức nào được nạp. Vui lòng upload tài liệu trước khi đặt câu hỏi.",
                "context_found": False,
            }

        result = self._pipeline.run(question=question, history=history)
        return {
            "answer": result["answer"],
            "context_found": result["context_found"],
        }

    def query_stream(self, question: str, history: list[dict] = None) -> dict:
        """Truy vấn RAG — streaming, sử dụng Multi-Agent Pipeline."""
        if self.doc_count == 0:
            return {
                "stream": None,
                "answer": "⚠️ Chưa có tri thức. Upload tài liệu trước.",
            }

        result = self._pipeline.run_stream(question=question, history=history)
        prompt = result["prompt"]

        def _generate():
            try:
                for chunk in self._llm.stream(prompt):
                    yield chunk
            except Exception as e:
                yield f"\n\n❌ Lỗi kết nối Ollama: {str(e)}"

        return {"stream": _generate(), "answer": ""}

    # -------------------------------------------------------------------------
    # QUẢN LÝ TRI THỨC
    # -------------------------------------------------------------------------

    def clear_knowledge(self) -> None:
        """Xóa toàn bộ vector store của partner."""
        self._chroma_client.delete_collection(self._collection_name)
        self._collection = self._chroma_client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self._embedding_fn,
        )
        self.doc_count = 0
        self.domain = "chung"

    def set_domain(self, domain: str) -> None:
        """Cập nhật domain."""
        self.domain = domain

    def get_stats(self) -> dict:
        """Thống kê engine."""
        return {
            "partner_id": self.partner_id,
            "model": self.model_name,
            "domain": self.domain,
            "doc_count": self.doc_count,
        }


# =============================================================================
# ENGINE CACHE — Lưu engine đã khởi tạo, tránh tạo lại mỗi request
# =============================================================================

_engine_cache: dict[str, PartnerRAGEngine] = {}


def get_partner_engine(partner: dict) -> PartnerRAGEngine:
    """
    Lấy hoặc tạo RAG engine cho partner.

    Args:
        partner: Dict thông tin partner (từ auth dependency).

    Returns:
        PartnerRAGEngine instance (cached).
    """
    partner_id = partner["id"]

    if partner_id not in _engine_cache:
        _engine_cache[partner_id] = PartnerRAGEngine(
            partner_id=partner_id,
            model_name=partner.get("model", DEFAULT_LLM_MODEL),
            domain=partner.get("domain", "chung"),
        )

    return _engine_cache[partner_id]


def remove_engine_cache(partner_id: str) -> None:
    """Xóa engine khỏi cache (khi xóa partner)."""
    _engine_cache.pop(partner_id, None)
