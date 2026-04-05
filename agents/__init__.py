"""
agents/ — Multi-Agent Architecture
====================================
3 agents chuyên biệt phối hợp xử lý chatbot query:
- RAGAgent: tối ưu retrieval
- LLMAgent: tối ưu response
- DemoAgent: tự động tạo demo & test
"""

from agents.base import BaseAgent
from agents.rag_agent import RAGAgent
from agents.llm_agent import LLMAgent
from agents.demo_agent import DemoAgent
from agents.pipeline import AgentPipeline

__all__ = ["BaseAgent", "RAGAgent", "LLMAgent", "DemoAgent", "AgentPipeline"]
