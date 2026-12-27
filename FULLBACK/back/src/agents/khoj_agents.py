"""
Khoj Agent Handler - Routes to appropriate Khoj agent.
"""
import logging
from typing import Dict, Any, Optional
from .base_agent import BaseAgent, AgentResponse
from ..services.khoj_client import KhojClient
from ..core.agent_registry import get_registry

logger = logging.getLogger(__name__)


class KhojAgentHandler(BaseAgent):
    """
    Handler for Khoj-based agents.
    Routes queries to the appropriate Khoj agent (jarvis, coder, researcher, writer).
    """

    def __init__(self):
        """Initialize the Khoj agent handler."""
        super().__init__("khoj_handler")
        self.registry = get_registry()
        self._client: Optional[KhojClient] = None

    def _get_client(self) -> KhojClient:
        """Get or create the Khoj client."""
        if self._client is None:
            self._client = KhojClient()
        return self._client

    async def execute(
        self,
        query: str,
        agent: str = "jarvis",
        emotion: Optional[str] = None,
        **kwargs
    ) -> AgentResponse:
        """
        Execute a query via the specified Khoj agent.
        
        Args:
            query: User's query
            agent: Khoj agent slug (jarvis, coder, researcher, writer)
            emotion: Detected emotion for context
            **kwargs: Additional parameters
            
        Returns:
            AgentResponse with the result
        """
        client = self._get_client()
        
        # Get agent config
        agent_config = self.registry.get_khoj_agent(agent)
        agent_name = agent_config.name if agent_config else agent.title()
        
        logger.info(f"Executing query via Khoj agent: {agent}")
        
        try:
            # Query Khoj with the specified agent
            response = await client.query(
                prompt=query,
                agent=agent,
                **kwargs
            )
            
            return AgentResponse(
                content=response,
                agent_name=agent_name,
                success=True,
                metadata={
                    "agent_slug": agent,
                    "emotion": emotion
                }
            )
            
        except Exception as e:
            logger.error(f"Khoj agent {agent} failed: {e}")
            return AgentResponse(
                content=f"Ошибка при обращении к {agent_name}: {str(e)}",
                agent_name=agent_name,
                success=False,
                metadata={"error": str(e)}
            )

    async def health_check(self) -> bool:
        """Check if Khoj is available."""
        client = self._get_client()
        return await client.health_check()

    async def close(self) -> None:
        """Close the client connection."""
        if self._client:
            await self._client.close()
            self._client = None

