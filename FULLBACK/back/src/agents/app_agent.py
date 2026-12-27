"""
App Agent - Local application launcher.
"""
import logging
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from .base_agent import BaseAgent, AgentResponse

logger = logging.getLogger(__name__)


class AppAgent(BaseAgent):
    """
    Agent for launching local applications.
    Uses the existing AppLauncher from temp_jarvis project.
    """

    def __init__(self):
        """Initialize the app agent."""
        super().__init__("app")
        self._launcher = None
        self._init_launcher()

    def _init_launcher(self) -> None:
        """Initialize the app launcher."""
        try:
            # Try to import from existing project
            project_root = Path(__file__).parent.parent.parent
            temp_jarvis = project_root / "temp_jarvis"
            
            if temp_jarvis.exists() and str(temp_jarvis) not in sys.path:
                sys.path.insert(0, str(temp_jarvis))
            
            from models.app_launcher import AppLauncher
            self._launcher = AppLauncher()
            logger.info("AppLauncher initialized from temp_jarvis")
            
        except ImportError as e:
            logger.warning(f"AppLauncher not available: {e}")
            self._launcher = None

    async def execute(
        self,
        query: str,
        **kwargs
    ) -> AgentResponse:
        """
        Execute an app launch command.
        
        Args:
            query: Command like "открой Chrome" or "запусти VS Code"
            **kwargs: Additional parameters
            
        Returns:
            AgentResponse with the result
        """
        logger.info(f"Executing app command: {query}")
        
        if self._launcher is None:
            return AgentResponse(
                content="Запуск приложений недоступен. AppLauncher не найден.",
                agent_name="Запуск приложений",
                success=False,
                metadata={"error": "AppLauncher not available"}
            )
        
        try:
            result = self._launcher.execute_command(query)
            
            if result:
                return AgentResponse(
                    content=result,
                    agent_name="Запуск приложений",
                    success="Ошибка" not in result,
                    metadata={"command": query}
                )
            else:
                return AgentResponse(
                    content="Не удалось распознать команду запуска",
                    agent_name="Запуск приложений",
                    success=False,
                    metadata={"command": query}
                )
                
        except Exception as e:
            logger.error(f"App launch failed: {e}")
            return AgentResponse(
                content=f"Ошибка запуска: {str(e)}",
                agent_name="Запуск приложений",
                success=False,
                metadata={"error": str(e)}
            )

    async def health_check(self) -> bool:
        """Check if app launcher is available."""
        return self._launcher is not None

    def get_available_apps(self) -> Dict[str, str]:
        """Get list of available apps."""
        if self._launcher is None:
            return {}
        return self._launcher.app_mapping.copy()

