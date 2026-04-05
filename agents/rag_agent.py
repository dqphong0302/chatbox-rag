"""
agents/rag_agent.py — RAG Optimization Agent
=============================================
Tối ưu retrieval pipeline:
1. Query Rewriting — viết lại câu hỏi mơ hồ/ngắn
2. Multi-Query — tạo biến thể query để tăng recall
3. Context Re-ranking — sắp xếp lại theo relevance
4. Context Compression — cắt bỏ phần thừa
"""

import logging
from sentence_transformers import CrossEncoder as STCrossEncoder
from chromadb.api.models.Collection import Collection

from agents.base import BaseAgent, AgentResult

logger = logging.getLogger(__name__)

# Cross-Encoder singleton for reranking
_reranker_instance = None

def _get_reranker(model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
    global _reranker_instance
    if _reranker_instance is None:
        logger.info(f"[RAG Agent] Loading reranker: {model_name}")
        _reranker_instance = STCrossEncoder(model_name)
    return _reranker_instance


class RAGAgent(BaseAgent):
    """Agent chuyên tối ưu hóa quá trình truy xuất tri thức."""

    # Ngưỡng cosine distance — chỉ loại bỏ context hoàn toàn vô nghĩa
    RELEVANCE_THRESHOLD = 1.2

    # Từ khóa mơ hồ cần rewrite
    _VAGUE_PATTERNS = {
        "nó", "cái đó", "loại nào", "bao nhiêu", "gì vậy",
        "thế nào", "sao", "có không", "được không",
    }

    def __init__(self, collection: Collection, llm=None, top_k: int = 5):
        self._collection = collection
        self._llm = llm
        self._top_k = top_k
        self._reranker = _get_reranker()

    @property
    def name(self) -> str:
        return "🔍 RAG Agent"

    @property
    def description(self) -> str:
        return "Tối ưu retrieval: query rewrite, multi-query, re-rank context"

    def execute(
        self,
        question: str,
        history: list[dict] | None = None,
        **kwargs,
    ) -> AgentResult:
        """
        Pipeline retrieval tối ưu:
        1. Rewrite query nếu mơ hồ (dùng history context)
        2. Multi-query retrieval
        3. Re-rank & compress context
        """
        doc_count = self._collection.count()
        if doc_count == 0:
            return AgentResult(data=[], metadata={"doc_count": 0})

        # Step 1: Query Rewriting — làm rõ câu hỏi mơ hồ dựa trên history
        enriched_query = self._rewrite_query(question, history)

        # Step 2: Multi-Query Retrieval
        all_contexts = self._multi_query_retrieve(enriched_query, question)

        # Step 3: Re-rank — sắp xếp theo relevance
        ranked = self._rerank(all_contexts, question)

        # Step 4: Compress — chỉ giữ top contexts
        compressed = self._compress(ranked, max_contexts=4)

        logger.info(
            f"[RAG Agent] query='{question[:50]}' → "
            f"rewrite='{enriched_query[:50]}' → "
            f"{len(compressed)} contexts"
        )

        return AgentResult(
            data=compressed,
            metadata={
                "original_query": question,
                "enriched_query": enriched_query,
                "total_retrieved": len(all_contexts),
                "after_rerank": len(ranked),
                "final_count": len(compressed),
                "doc_count": doc_count,
            },
        )

    # -----------------------------------------------------------------
    # Step 1: Query Rewriting
    # -----------------------------------------------------------------
    def _rewrite_query(self, question: str, history: list[dict] | None) -> str:
        """
        Nếu câu hỏi ngắn/mơ hồ, bổ sung context từ history.
        VD: history có "Sunrise City giá bao nhiêu", user hỏi "có loại nào"
        → rewrite thành "Sunrise City có loại căn nào"
        """
        q_lower = question.strip().lower()
        words = q_lower.split()

        # Câu hỏi đủ rõ (> 5 từ, có danh từ riêng) → giữ nguyên
        if len(words) > 5:
            return question

        # Không có history → giữ nguyên
        if not history:
            return question

        # Tìm chủ đề gần nhất từ history
        topic = self._extract_topic_from_history(history)
        if not topic:
            return question

        # Kiểm tra xem câu hỏi có mơ hồ không
        is_vague = (
            len(words) <= 4
            or any(p in q_lower for p in self._VAGUE_PATTERNS)
        )

        if is_vague:
            # Bổ sung topic vào câu hỏi
            enriched = f"{topic} {question}"
            logger.info(f"[RAG Agent] Rewrite: '{question}' → '{enriched}'")
            return enriched

        return question

    def _extract_topic_from_history(self, history: list[dict]) -> str:
        """Trích xuất chủ đề chính từ lịch sử hội thoại."""
        # Duyệt ngược tìm câu hỏi user gần nhất có chứa noun phrases
        for msg in reversed(history):
            if msg["role"] == "user":
                text = msg["content"]
                # Tìm tên riêng (từ viết hoa hoặc keywords quan trọng)
                keywords = [
                    "sunrise", "suncity", "marina", "garden", "shophouse",
                    "căn hộ", "biệt thự", "nhà phố", "penthouse", "condotel",
                    "dự án", "tòa", "tower",
                ]
                text_lower = text.lower()
                for kw in keywords:
                    if kw in text_lower:
                        # Trả về phần quan trọng của câu hỏi trước đó
                        return text.split("?")[0].split("giá")[0].strip()
                # Nếu câu dài > 3 từ, lấy làm topic
                if len(text.split()) > 3:
                    return text.split("?")[0].strip()

        return ""

    # -----------------------------------------------------------------
    # Step 2: Multi-Query Retrieval
    # -----------------------------------------------------------------
    def _multi_query_retrieve(
        self, primary_query: str, original_query: str
    ) -> list[dict]:
        """
        Truy vấn ChromaDB với nhiều biến thể query:
        - Query chính (đã rewrite)
        - Query gốc (nếu khác)
        """
        n = min(self._top_k, self._collection.count())
        if n == 0:
            return []

        queries = [primary_query]
        if primary_query != original_query:
            queries.append(original_query)

        seen = set()
        results = []

        for query in queries:
            res = self._collection.query(
                query_texts=[query],
                n_results=n,
                include=["documents", "distances"],
            )

            if res and res["documents"] and res["documents"][0]:
                docs = res["documents"][0]
                dists = res["distances"][0] if res.get("distances") else [0] * len(docs)

                for doc, dist in zip(docs, dists):
                    if dist < self.RELEVANCE_THRESHOLD and doc not in seen:
                        seen.add(doc)
                        results.append({"text": doc, "distance": dist, "query": query})

        return results

    # -----------------------------------------------------------------
    # Step 3: Re-ranking
    # -----------------------------------------------------------------
    def _rerank(self, contexts: list[dict], question: str) -> list[dict]:
        """
        Re-rank contexts dùng Cross-Encoder model.
        Cross-Encoder tính semantic similarity chính xác hơn cosine distance.
        """
        if not contexts:
            return []

        try:
            # Cross-Encoder score (question, context) pairs
            pairs = [(question, ctx["text"][:512]) for ctx in contexts]
            scores = self._reranker.predict(pairs)

            for ctx, score in zip(contexts, scores):
                ctx["rerank_score"] = float(score)

            # Sort by rerank_score (higher = more relevant)
            ranked = sorted(contexts, key=lambda x: x["rerank_score"], reverse=True)

            logger.info(
                f"[RAG Agent] Reranked {len(contexts)} contexts. "
                f"Top score: {ranked[0]['rerank_score']:.3f}" if ranked else ""
            )
            return ranked

        except Exception as e:
            logger.warning(f"[RAG Agent] Reranker failed, fallback to distance: {e}")
            # Fallback: sort by distance (lower = better)
            return sorted(contexts, key=lambda x: x["distance"])

    # -----------------------------------------------------------------
    # Step 4: Context Compression
    # -----------------------------------------------------------------
    def _compress(self, contexts: list[dict], max_contexts: int = 4) -> list[str]:
        """Giữ tối đa N contexts tốt nhất. Cắt text quá dài."""
        compressed = []
        for ctx in contexts[:max_contexts]:
            text = ctx["text"]
            # Cắt nếu quá dài (> 800 chars)
            if len(text) > 800:
                text = text[:800] + "..."
            compressed.append(text)
        return compressed
