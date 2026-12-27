"""
Browser Agent - Web automation via FARA/Playwright.
"""
import logging
from typing import Dict, Any, Optional
from .base_agent import BaseAgent, AgentResponse
from ..services.fara_client import FARAClient

logger = logging.getLogger(__name__)


class BrowserAgent(BaseAgent):
    """
    Agent for browser automation.
    Handles web actions like booking, ordering, form filling.
    """

    def __init__(self, headless: bool = False):
        """
        Initialize the browser agent.
        
        Args:
            headless: Run browser in headless mode
        """
        super().__init__("browser")
        self.headless = headless
        self._client: Optional[FARAClient] = None

    def _get_client(self) -> FARAClient:
        """Get or create the FARA client."""
        if self._client is None:
            self._client = FARAClient(headless=self.headless)
        return self._client

    async def execute(
        self,
        query: str,
        **kwargs
    ) -> AgentResponse:
        """
        Execute a browser action.
        
        Args:
            query: Description of the action to perform
            **kwargs: Additional parameters
            
        Returns:
            AgentResponse with the result
        """
        client = self._get_client()
        
        logger.info(f"Executing browser action: {query[:50]}...")
        
        try:
            response = await client.query(query)
            
            return AgentResponse(
                content=response,
                agent_name="Браузер",
                success=True,
                metadata={"source": "fara"}
            )
            
        except Exception as e:
            logger.error(f"Browser action failed: {e}")
            return AgentResponse(
                content=f"Ошибка браузера: {str(e)}",
                agent_name="Браузер",
                success=False,
                metadata={"error": str(e)}
            )

    async def navigate(self, url: str) -> AgentResponse:
        """Navigate to a URL."""
        client = self._get_client()
        result = await client.navigate(url)
        return AgentResponse(
            content=result,
            agent_name="Браузер",
            success="Ошибка" not in result
        )

    async def search(self, query: str, engine: str = "google") -> AgentResponse:
        """Perform a web search."""
        client = self._get_client()
        result = await client.web_search(query, engine)
        return AgentResponse(
            content=result,
            agent_name="Браузер",
            success="Ошибка" not in result
        )

    async def health_check(self) -> bool:
        """Check if browser automation is available."""
        client = self._get_client()
        return await client.health_check()

    async def close(self) -> None:
        """Close the browser."""
        if self._client:
            await self._client.close()
            self._client = None

