"""
Base Agent - Abstract base class for all agents.
"""
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class AgentResponse:
    """Standard response from an agent."""
    content: str
    agent_name: str
    success: bool = True
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "agent_name": self.agent_name,
            "success": self.success,
            "metadata": self.metadata or {}
        }


class BaseAgent(ABC):
    """
    Abstract base class for all agents.
    Provides common interface for query execution.
    """

    def __init__(self, name: str):
        """
        Initialize the agent.
        
        Args:
            name: Agent name/identifier
        """
        self.name = name
        logger.info(f"Agent '{name}' initialized")

    @abstractmethod
    async def execute(self, query: str, **kwargs) -> AgentResponse:
        """
        Execute a query.
        
        Args:
            query: User's query
            **kwargs: Additional parameters
            
        Returns:
            AgentResponse with the result
        """
        pass

    async def health_check(self) -> bool:
        """
        Check if the agent is operational.
        
        Returns:
            True if healthy, False otherwise
        """
        return True

    def get_info(self) -> Dict[str, Any]:
        """Get agent information."""
        return {
            "name": self.name,
            "type": self.__class__.__name__
        }

