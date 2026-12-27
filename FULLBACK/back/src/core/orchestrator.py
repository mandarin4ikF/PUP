"""
JarvisOrchestrator - Оркестратор запросов на базе LangGraph.
Направляет запросы к соответствующим агентам и управляет потоком диалога.
"""
import os
import logging
from typing import Dict, Any, Optional, TypedDict, Annotated, Callable
from dataclasses import dataclass
from enum import Enum
from dotenv import load_dotenv

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from .agent_registry import get_registry
from .intent_router import IntentRouter, RoutingResult
from ..services.khoj_client import KhojClient
from ..services.perplexica_client import PerplexicaClient
from ..services.fara_client import FARAClient

load_dotenv()

logger = logging.getLogger(__name__)


class OrchestratorState(Enum):
    """Состояния оркестратора для обновления UI."""
    IDLE = "IDLE"                           # Ожидание
    ROUTING = "ROUTING"                     # Маршрутизация запроса
    CALLING_KHOJ = "CALLING_KHOJ"           # Вызов Khoj агента
    CALLING_PERPLEXICA = "CALLING_PERPLEXICA"  # Вызов Perplexica
    BROWSER_ACTION = "BROWSER_ACTION"       # Действие в браузере
    LAUNCHING_APP = "LAUNCHING_APP"         # Запуск приложения
    PROCESSING = "PROCESSING"               # Обработка
    COMPLETED = "COMPLETED"                 # Завершено
    ERROR = "ERROR"                         # Ошибка


@dataclass
class OrchestratorResult:
    """Результат работы оркестратора."""
    response: str           # Текст ответа
    agent_used: str         # Использованный агент
    agent_type: str         # Тип агента (khoj/external)
    state: OrchestratorState  # Финальное состояние
    metadata: Dict[str, Any] = None  # Дополнительные данные
    
    def to_dict(self) -> Dict[str, Any]:
        """Преобразование в словарь."""
        return {
            "response": self.response,
            "agent_used": self.agent_used,
            "agent_type": self.agent_type,
            "state": self.state.value,
            "metadata": self.metadata or {}
        }


class GraphState(TypedDict):
    """Состояние для LangGraph оркестратора."""
    query: str                              # Запрос пользователя
    emotion: Optional[str]                  # Обнаруженная эмоция
    routing_result: Optional[Dict[str, Any]]  # Результат маршрутизации
    agent_response: Optional[str]           # Ответ агента
    agent_used: Optional[str]               # Использованный агент
    agent_type: Optional[str]               # Тип агента
    error: Optional[str]                    # Ошибка, если есть
    state: str                              # Текущее состояние
    metadata: Dict[str, Any]                # Метаданные


class JarvisOrchestrator:
    """
    Главный оркестратор на базе LangGraph.
    Маршрутизирует запросы к соответствующим агентам и управляет потоком диалога.
    """

    def __init__(
        self,
        state_callback: Optional[Callable[[str, str], None]] = None
    ):
        """
        Инициализация оркестратора.
        
        Args:
            state_callback: Опциональный callback для обновления состояния (статус, сообщение)
        """
        self.registry = get_registry()
        self.router = IntentRouter()
        self.state_callback = state_callback
        
        # Инициализация клиентов сервисов (ленивая загрузка)
        self._khoj = None
        self._perplexica = None
        self._fara = None
        self._app_launcher = None
        
        # Построение графа LangGraph
        self.graph = self._build_graph()
        
        logger.info("JarvisOrchestrator инициализирован")

    def _update_state(self, state: OrchestratorState, message: str = "") -> None:
        """Обновление состояния через callback, если доступен."""
        if self.state_callback:
            self.state_callback(state.value, message)
        logger.debug(f"Состояние: {state.value} - {message}")

    def _get_khoj(self) -> KhojClient:
        """Получить или создать клиент Khoj."""
        if self._khoj is None:
            self._khoj = KhojClient()
        return self._khoj

    def _get_perplexica(self) -> PerplexicaClient:
        """Получить или создать клиент Perplexica."""
        if self._perplexica is None:
            self._perplexica = PerplexicaClient()
        return self._perplexica

    def _get_fara(self) -> FARAClient:
        """Получить или создать клиент FARA."""
        if self._fara is None:
            self._fara = FARAClient()
        return self._fara

    def _build_graph(self) -> StateGraph:
        """Построение графа LangGraph."""
        workflow = StateGraph(GraphState)
        
        # Добавление узлов (nodes)
        workflow.add_node("route", self._route_node)                    # Маршрутизация
        workflow.add_node("execute_khoj", self._execute_khoj_node)      # Выполнение через Khoj
        workflow.add_node("execute_perplexica", self._execute_perplexica_node)  # Через Perplexica
        workflow.add_node("execute_fara", self._execute_fara_node)      # Через FARA (браузер)
        workflow.add_node("execute_app", self._execute_app_node)        # Запуск приложения
        workflow.add_node("finalize", self._finalize_node)              # Финализация
        
        # Устанавливаем точку входа
        workflow.set_entry_point("route")
        
        # Условные рёбра на основе результата маршрутизации
        workflow.add_conditional_edges(
            "route",
            self._routing_decision,
            {
                "khoj": "execute_khoj",
                "perplexica": "execute_perplexica",
                "fara": "execute_fara",
                "app": "execute_app",
                "error": "finalize"
            }
        )
        
        # Все узлы выполнения ведут к финализации
        workflow.add_edge("execute_khoj", "finalize")
        workflow.add_edge("execute_perplexica", "finalize")
        workflow.add_edge("execute_fara", "finalize")
        workflow.add_edge("execute_app", "finalize")
        workflow.add_edge("finalize", END)
        
        return workflow.compile()

    def _routing_decision(self, state: GraphState) -> str:
        """Решение о выборе узла выполнения на основе результата маршрутизации."""
        if state.get("error"):
            return "error"
        
        routing = state.get("routing_result", {})
        agent_type = routing.get("agent_type", "khoj")
        intent = routing.get("intent", "jarvis")
        
        if agent_type == "external":
            if intent == "research":
                return "perplexica"
            elif intent == "browser":
                return "fara"
            elif intent == "app":
                return "app"
        
        # По умолчанию используем Khoj для всех Khoj-агентов
        return "khoj"

    async def _route_node(self, state: GraphState) -> GraphState:
        """Узел маршрутизации запроса к соответствующему агенту."""
        self._update_state(OrchestratorState.ROUTING, "Определяю лучшего агента...")
        
        try:
            result = await self.router.route(state["query"])
            
            return {
                **state,
                "routing_result": {
                    "intent": result.intent,
                    "agent_type": result.agent_type,
                    "confidence": result.confidence
                },
                "agent_used": result.intent,
                "agent_type": result.agent_type,
                "state": OrchestratorState.ROUTING.value
            }
            
        except Exception as e:
            logger.error(f"Ошибка маршрутизации: {e}")
            return {
                **state,
                "error": str(e),
                "state": OrchestratorState.ERROR.value
            }

    async def _execute_khoj_node(self, state: GraphState) -> GraphState:
        """Выполнение запроса через агента Khoj."""
        agent = state.get("agent_used", "jarvis")
        self._update_state(OrchestratorState.CALLING_KHOJ, f"Спрашиваю {agent}...")
        
        try:
            khoj = self._get_khoj()
            
            # Добавляем контекст эмоции, если доступен
            query = state["query"]
            # Обработка эмоций встроена в персону агента
            
            response = await khoj.query(query, agent=agent)
            
            return {
                **state,
                "agent_response": response,
                "state": OrchestratorState.COMPLETED.value
            }
            
        except Exception as e:
            logger.error(f"Ошибка выполнения Khoj: {e}")
            return {
                **state,
                "agent_response": f"Ошибка при обращении к {agent}: {str(e)}",
                "error": str(e),
                "state": OrchestratorState.ERROR.value
            }

    async def _execute_perplexica_node(self, state: GraphState) -> GraphState:
        """Выполнение запроса через Perplexica для глубокого исследования."""
        self._update_state(OrchestratorState.CALLING_PERPLEXICA, "Исследую...")
        
        try:
            perplexica = self._get_perplexica()
            response = await perplexica.query(state["query"])
            
            return {
                **state,
                "agent_response": response,
                "agent_used": "research",
                "state": OrchestratorState.COMPLETED.value
            }
            
        except Exception as e:
            logger.error(f"Ошибка выполнения Perplexica: {e}")
            # Откат к Khoj с веб-поиском
            return {
                **state,
                "agent_response": f"Исследование недоступно. Ошибка: {str(e)}",
                "error": str(e),
                "state": OrchestratorState.ERROR.value
            }

    async def _execute_fara_node(self, state: GraphState) -> GraphState:
        """Выполнение запроса через FARA для автоматизации браузера."""
        self._update_state(OrchestratorState.BROWSER_ACTION, "Выполняю действие в браузере...")
        
        try:
            fara = self._get_fara()
            response = await fara.query(state["query"])
            
            return {
                **state,
                "agent_response": response,
                "agent_used": "browser",
                "state": OrchestratorState.COMPLETED.value
            }
            
        except Exception as e:
            logger.error(f"Ошибка выполнения FARA: {e}")
            return {
                **state,
                "agent_response": f"Ошибка браузера: {str(e)}",
                "error": str(e),
                "state": OrchestratorState.ERROR.value
            }

    async def _execute_app_node(self, state: GraphState) -> GraphState:
        """Выполнение команды запуска приложения."""
        self._update_state(OrchestratorState.LAUNCHING_APP, "Запускаю приложение...")
        
        try:
            # Импортируем запускатор приложений из существующего кода
            from pathlib import Path
            import sys
            
            # Пытаемся импортировать из существующего проекта
            project_root = Path(__file__).parent.parent.parent
            jarvis_dir = project_root / "jarvis"  # Изменено с temp_jarvis на jarvis
            
            if jarvis_dir.exists():
                sys.path.insert(0, str(jarvis_dir))
                try:
                    from models.app_launcher import AppLauncher
                    launcher = AppLauncher()
                    response = launcher.execute_command(state["query"])
                except ImportError:
                    response = "Запуск приложений недоступен"
            else:
                response = "Запуск приложений недоступен"
            
            return {
                **state,
                "agent_response": response or "Приложение запущено",
                "agent_used": "app",
                "state": OrchestratorState.COMPLETED.value
            }
            
        except Exception as e:
            logger.error(f"Ошибка запуска приложения: {e}")
            return {
                **state,
                "agent_response": f"Ошибка запуска: {str(e)}",
                "error": str(e),
                "state": OrchestratorState.ERROR.value
            }

    async def _finalize_node(self, state: GraphState) -> GraphState:
        """Финализация ответа."""
        self._update_state(OrchestratorState.COMPLETED, "Готово")
        
        # Добавляем метаданные
        metadata = state.get("metadata", {})
        metadata["agent_used"] = state.get("agent_used", "unknown")
        metadata["agent_type"] = state.get("agent_type", "unknown")
        
        if state.get("routing_result"):
            metadata["routing"] = state["routing_result"]
        
        return {
            **state,
            "metadata": metadata,
            "state": OrchestratorState.COMPLETED.value
        }

    async def process(
        self,
        query: str,
        emotion: Optional[str] = None,
        **kwargs
    ) -> OrchestratorResult:
        """
        Обработка запроса пользователя через оркестратор.
        
        Args:
            query: Текст запроса пользователя
            emotion: Обнаруженная эмоция (если есть)
            **kwargs: Дополнительные параметры
            
        Returns:
            OrchestratorResult с ответом
        """
        logger.info(f"Обработка запроса: {query[:50]}...")
        
        # Инициализация начального состояния
        initial_state: GraphState = {
            "query": query,
            "emotion": emotion,
            "routing_result": None,
            "agent_response": None,
            "agent_used": None,
            "agent_type": None,
            "error": None,
            "state": OrchestratorState.IDLE.value,
            "metadata": kwargs
        }
        
        try:
            # Запуск графа
            final_state = await self.graph.ainvoke(initial_state)
            
            return OrchestratorResult(
                response=final_state.get("agent_response", "Нет ответа"),
                agent_used=final_state.get("agent_used", "unknown"),
                agent_type=final_state.get("agent_type", "unknown"),
                state=OrchestratorState(final_state.get("state", "COMPLETED")),
                metadata=final_state.get("metadata", {})
            )
            
        except Exception as e:
            logger.error(f"Ошибка оркестратора: {e}")
            return OrchestratorResult(
                response=f"Ошибка обработки: {str(e)}",
                agent_used="error",
                agent_type="error",
                state=OrchestratorState.ERROR,
                metadata={"error": str(e)}
            )

    def process_sync(
        self,
        query: str,
        emotion: Optional[str] = None,
        **kwargs
    ) -> OrchestratorResult:
        """
        Синхронная версия process().
        
        Args:
            query: Текст запроса пользователя
            emotion: Обнаруженная эмоция (если есть)
            **kwargs: Дополнительные параметры
            
        Returns:
            OrchestratorResult с ответом
        """
        import asyncio
        
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(self.process(query, emotion, **kwargs))

    async def close(self) -> None:
        """Закрытие всех подключений к сервисам."""
        if self._khoj:
            await self._khoj.close()
        if self._perplexica:
            await self._perplexica.close()
        if self._fara:
            await self._fara.close()
        logger.info("Оркестратор закрыт")
