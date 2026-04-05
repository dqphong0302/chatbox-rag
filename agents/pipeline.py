"""
agents/pipeline.py — Agent Pipeline Orchestrator
=================================================
Điều phối 3 agents: RAG → LLM → Answer
"""

import logging
from agents.base import AgentResult
from agents.rag_agent import RAGAgent
from agents.llm_agent import LLMAgent

logger = logging.getLogger(__name__)


class AgentPipeline:
    """
    Điều phối RAG Agent + LLM Agent theo pipeline:

    User Question → [RAG Agent] → contexts → [LLM Agent] → answer
    """

    def __init__(self, rag_agent: RAGAgent, llm_agent: LLMAgent):
        self.rag_agent = rag_agent
        self.llm_agent = llm_agent

    def run(
        self,
        question: str,
        history: list[dict] | None = None,
    ) -> dict:
        """
        Chạy full pipeline:
        1. RAG Agent tìm context tốt nhất
        2. LLM Agent sinh câu trả lời tối ưu
        """
        # Step 1: RAG Agent — tìm context
        rag_result = self.rag_agent.execute(
            question=question,
            history=history,
        )

        contexts = rag_result.data if rag_result.success else []

        # Step 2: LLM Agent — sinh câu trả lời
        llm_result = self.llm_agent.execute(
            question=question,
            contexts=contexts,
            history=history,
        )

        # Combine metadata
        metadata = {
            "rag": rag_result.metadata,
            "llm": llm_result.metadata,
        }

        logger.info(
            f"[Pipeline] "
            f"RAG: {rag_result.metadata.get('final_count', 0)} contexts, "
            f"LLM: type={llm_result.metadata.get('question_type', '?')} "
            f"len={llm_result.metadata.get('answer_length', 0)}"
        )

        return {
            "answer": llm_result.data,
            "context_found": len(contexts) > 0 or llm_result.success,
            "metadata": metadata,
        }

    def run_stream(
        self,
        question: str,
        history: list[dict] | None = None,
    ) -> dict:
        """
        Streaming version — RAG Agent tìm context, trả về prompt cho streaming.
        """
        # Step 1: RAG Agent
        rag_result = self.rag_agent.execute(
            question=question,
            history=history,
        )

        contexts = rag_result.data if rag_result.success else []

        # Step 2: LLM Agent — chỉ build prompt, không generate
        q_type = self.llm_agent._classify_question(question)

        if q_type == "greeting":
            prompt = self.llm_agent._build_greeting_prompt(question, history)
        elif not contexts:
            prompt = self.llm_agent._build_no_context_prompt(question)
        else:
            prompt = self.llm_agent._build_rag_prompt(question, contexts, history, q_type)

        return {
            "prompt": prompt,
            "context_found": len(contexts) > 0,
            "metadata": {"rag": rag_result.metadata, "question_type": q_type},
        }
