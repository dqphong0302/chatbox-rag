"""
agents/base.py — Base Agent Interface
=======================================
Interface chung cho mọi agent trong hệ thống multi-agent.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentResult:
    """Kết quả trả về từ mỗi agent."""
    data: Any = None
    metadata: dict = field(default_factory=dict)
    success: bool = True
    error: str | None = None


class BaseAgent(ABC):
    """Base class cho tất cả agents."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Tên agent."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Mô tả vai trò agent."""
        ...

    @abstractmethod
    def execute(self, **kwargs) -> AgentResult:
        """Thực thi nhiệm vụ chính của agent."""
        ...

    def __repr__(self):
        return f"<{self.name}>"
