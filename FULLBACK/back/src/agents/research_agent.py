"""
Research Agent - Deep web research via Perplexica.
"""
import logging
from typing import Dict, Any, Optional
from .base_agent import BaseAgent, AgentResponse
from ..services.perplexica_client import PerplexicaClient

logger = logging.getLogger(__name__)


class ResearchAgent(BaseAgent):
    """
    Agent for deep web research using Perplexica.
    Handles complex research queries that require multi-source analysis.
    """

    def __init__(self):
        """Initialize the research agent."""
        super().__init__("research")
        self._client: Optional[PerplexicaClient] = None

    def _get_client(self) -> PerplexicaClient:
        """Get or create the Perplexica client."""
        if self._client is None:
            self._client = PerplexicaClient()
        return self._client

    async def execute(
        self,
        query: str,
        focus_mode: str = "webSearch",
        depth: str = "balanced",
        **kwargs
    ) -> AgentResponse:
        """
        Execute a research query.
        
        Args:
            query: Research question
            focus_mode: Type of search (webSearch, academicSearch, etc.)
            depth: Research depth (quick, balanced, comprehensive)
            **kwargs: Additional parameters
            
        Returns:
            AgentResponse with research results
        """
        client = self._get_client()
        
        logger.info(f"Executing research query: {query[:50]}...")
        
        try:
            # Map depth to optimization mode
            optimization_map = {
                "quick": "speed",
                "balanced": "balanced",
                "comprehensive": "quality"
            }
            optimization = optimization_map.get(depth, "balanced")
            
            response = await client.search(
                query=query,
                focus_mode=focus_mode,
                optimization_mode=optimization
            )
            
            return AgentResponse(
                content=response,
                agent_name="Исследователь",
                success=True,
                metadata={
                    "focus_mode": focus_mode,
                    "depth": depth,
                    "source": "perplexica"
                }
            )
            
        except Exception as e:
            logger.error(f"Research failed: {e}")
            return AgentResponse(
                content=f"Ошибка исследования: {str(e)}",
                agent_name="Исследователь",
                success=False,
                metadata={"error": str(e)}
            )

    async def health_check(self) -> bool:
        """Check if Perplexica is available."""
        client = self._get_client()
        return await client.health_check()

    async def close(self) -> None:
        """Close the client connection."""
        if self._client:
            await self._client.close()
            self._client = None

