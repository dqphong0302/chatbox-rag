"""
agents/llm_agent.py — LLM Optimization Agent
==============================================
Tối ưu việc sinh câu trả lời:
1. Question Classification — phân loại câu hỏi
2. Dynamic Prompt — chọn prompt phù hợp loại câu hỏi
3. Tone Enforcement — đảm bảo văn phong dạ/ạ
4. Answer Validation — kiểm tra chất lượng câu trả lời
"""

import logging
from langchain_ollama import OllamaLLM

from agents.base import BaseAgent, AgentResult

logger = logging.getLogger(__name__)


# =============================================================================
# QUESTION TYPES
# =============================================================================

class QuestionType:
    GREETING = "greeting"         # Chào hỏi, cảm ơn
    LISTING = "listing"           # Liệt kê: "có những gì", "danh sách"
    DETAIL = "detail"             # Chi tiết: "giá bao nhiêu", "ở đâu"
    COMPARISON = "comparison"     # So sánh: "khác gì", "nào tốt hơn"
    YES_NO = "yes_no"             # Có/Không: "có không", "được không"
    ADVICE = "advice"             # Tư vấn: "nên mua gì", "phù hợp"
    GENERAL = "general"           # Chung


# Từ khóa nhận diện hội thoại
_GREETING_PATTERNS = {
    "chào", "xin chào", "hello", "hi", "hey", "alo",
    "cảm ơn", "cám ơn", "thanks", "tạm biệt", "bye",
    "bạn là ai", "bạn tên gì", "giúp gì", "hỗ trợ",
}


class LLMAgent(BaseAgent):
    """Agent chuyên tối ưu hóa chất lượng câu trả lời từ LLM."""

    def __init__(self, llm: OllamaLLM, domain: str = "chung"):
        self._llm = llm
        self.domain = domain

    @property
    def name(self) -> str:
        return "🤖 LLM Agent"

    @property
    def description(self) -> str:
        return "Tối ưu prompt, phân loại câu hỏi, đảm bảo văn phong lịch sự"

    def execute(
        self,
        question: str,
        contexts: list[str],
        history: list[dict] | None = None,
        **kwargs,
    ) -> AgentResult:
        """
        Pipeline sinh câu trả lời:
        1. Classify question type
        2. Build optimal prompt based on type
        3. Generate answer
        4. Validate & post-process
        """
        # Step 1: Phân loại câu hỏi
        q_type = self._classify_question(question)

        # Step 2: Build prompt tối ưu
        if q_type == QuestionType.GREETING:
            prompt = self._build_greeting_prompt(question, history)
        elif not contexts:
            prompt = self._build_no_context_prompt(question)
        else:
            prompt = self._build_rag_prompt(question, contexts, history, q_type)

        # Step 3: Generate
        try:
            answer = self._llm.invoke(prompt)
        except Exception as e:
            return AgentResult(
                data=f"❌ Lỗi kết nối: {e}",
                success=False,
                error=str(e),
            )

        # Step 4: Post-process — đảm bảo tone
        answer = self._enforce_tone(answer)

        logger.info(
            f"[LLM Agent] type={q_type}, "
            f"contexts={len(contexts)}, "
            f"answer_len={len(answer)}"
        )

        return AgentResult(
            data=answer,
            metadata={
                "question_type": q_type,
                "prompt_length": len(prompt),
                "answer_length": len(answer),
                "contexts_used": len(contexts),
            },
        )

    # -----------------------------------------------------------------
    # Step 1: Question Classification
    # -----------------------------------------------------------------
    def _classify_question(self, question: str) -> str:
        """Phân loại câu hỏi để chọn prompt strategy phù hợp."""
        q = question.strip().lower().rstrip("?!.,")

        # Greeting check
        if q in _GREETING_PATTERNS:
            return QuestionType.GREETING
        for p in _GREETING_PATTERNS:
            if q.startswith(p):
                return QuestionType.GREETING
        if len(q.split()) <= 2 and len(q) < 15:
            return QuestionType.GREETING

        # Listing patterns
        listing_kw = ["danh sách", "liệt kê", "có những", "các loại", "bao gồm", "gồm những"]
        if any(kw in q for kw in listing_kw):
            return QuestionType.LISTING

        # Comparison patterns
        compare_kw = ["khác gì", "so sánh", "nào tốt", "hay hơn", "khác nhau"]
        if any(kw in q for kw in compare_kw):
            return QuestionType.COMPARISON

        # Yes/No patterns
        yesno_kw = ["có không", "được không", "có thể", "phải không"]
        if any(kw in q for kw in yesno_kw):
            return QuestionType.YES_NO

        # Advice patterns
        advice_kw = ["nên mua", "phù hợp", "gợi ý", "tư vấn", "đề xuất", "ngân sách"]
        if any(kw in q for kw in advice_kw):
            return QuestionType.ADVICE

        # Detail (default for information-seeking)
        return QuestionType.DETAIL

    # -----------------------------------------------------------------
    # Step 2: Prompt Builders
    # -----------------------------------------------------------------
    def _format_history(self, history: list[dict] | None) -> str:
        if not history:
            return ""
        lines = ["\nLỊCH SỬ HỘI THOẠI:"]
        for msg in history[-10:]:
            role = "Khách" if msg["role"] == "user" else "Tư vấn"
            lines.append(f"- {role}: {msg['content'][:300]}")
        return "\n".join(lines) + "\n"

    def _build_greeting_prompt(self, question: str, history: list[dict] | None) -> str:
        history_text = self._format_history(history)
        return f"""Bạn là trợ lý AI lịch sự, chuyên nghiệp.

NGÔN NGỮ: TUYỆT ĐỐI CHỈ trả lời bằng tiếng Việt. KHÔNG dùng tiếng Trung, tiếng Anh hay bất kỳ ngôn ngữ nào khác.

QUY TẮC VĂN PHONG:
- Mở đầu bằng "Dạ" hoặc "Vâng".
- Xưng "em", gọi khách là "anh/chị".
- Kết thúc câu bằng "ạ".
- Nếu khách giới thiệu tên, hãy gọi đúng tên.
{history_text}
TIN NHẮN: {question}
TRẢ LỜI (tiếng Việt):"""

    def _build_no_context_prompt(self, question: str) -> str:
        return f"""Bạn là chuyên viên tư vấn lịch sự.

NGÔN NGỮ: TUYỆT ĐỐI CHỈ trả lời bằng tiếng Việt. KHÔNG dùng tiếng Trung hay ngôn ngữ khác.

Anh/chị hỏi một câu nằm ngoài phạm vi tài liệu hiện có.
Hãy lịch sự thông báo và gợi ý liên hệ hotline hoặc thử câu hỏi khác.
Văn phong: mở đầu "Dạ", xưng "em", gọi "anh/chị", kết thúc "ạ".

CÂU HỎI: {question}
TRẢ LỜI (tiếng Việt):"""

    def _build_rag_prompt(
        self,
        question: str,
        contexts: list[str],
        history: list[dict] | None,
        q_type: str,
    ) -> str:
        # Đánh số context
        numbered = [f"[Tài liệu {i}]:\n{ctx}" for i, ctx in enumerate(contexts, 1)]
        context_text = "\n\n---\n\n".join(numbered)
        history_text = self._format_history(history)

        # Chọn hướng dẫn theo loại câu hỏi
        type_instructions = {
            QuestionType.LISTING: "Liệt kê đầy đủ bằng gạch đầu dòng, có đánh số.",
            QuestionType.COMPARISON: "So sánh rõ ràng theo bảng hoặc gạch đầu dòng đối chiếu.",
            QuestionType.YES_NO: "Trả lời Có/Không trước, rồi giải thích ngắn gọn.",
            QuestionType.ADVICE: "Đưa ra gợi ý cụ thể dựa trên ngân sách/nhu cầu, có phân tích pros/cons.",
            QuestionType.DETAIL: "Trả lời chi tiết, cung cấp số liệu cụ thể nếu có.",
            QuestionType.GENERAL: "Trả lời tự nhiên, thân thiện.",
        }
        type_hint = type_instructions.get(q_type, "")

        return f"""Bạn là chuyên viên tư vấn chuyên nghiệp. Thông tin sau ĐÃ ĐƯỢC CUNG CẤP:

{context_text}

===
NGÔN NGỮ: CHỈ trả lời bằng tiếng Việt. KHÔNG dùng tiếng Trung hay ngôn ngữ khác.
VĂN PHONG: Mở đầu "Dạ", xưng "em", gọi khách "anh/chị", kết thúc "ạ".

HƯỚNG DẪN: {type_hint}

QUY TẮC:
1. ĐỌC KỸ tài liệu rồi mới trả lời.
2. PHẢI trích xuất thông tin từ tài liệu. KHÔNG bịa.
3. TUYỆT ĐỐI KHÔNG nói "xin lỗi", "không tìm thấy" nếu tài liệu có nội dung liên quan.
4. Nếu có LỊCH SỬ, hiểu ngữ cảnh follow-up.
5. Nếu lịch sử hội thoại đã có từ 2 câu hỏi trở lên và khách chưa cung cấp SĐT, hãy TỰ NHIÊN gợi ý cuối câu: "Nếu anh/chị cần tư vấn chi tiết hơn, anh/chị có thể để lại tên và số điện thoại để em liên hệ hỗ trợ thêm ạ."
{history_text}
CÂU HỎI: {question}
TRẢ LỜI:"""

    # -----------------------------------------------------------------
    # Step 4: Post-processing
    # -----------------------------------------------------------------
    def _enforce_tone(self, answer: str) -> str:
        """Đảm bảo câu trả lời có tone lịch sự."""
        answer = answer.strip()

        # Đảm bảo bắt đầu bằng "Dạ" hoặc "Vâng"
        if not answer.lower().startswith(("dạ", "vâng")):
            answer = "Dạ, " + answer[0].lower() + answer[1:]

        return answer
