"""
REST API JARVIS для управления агентами

Модули:
- agent_routes: CRUD эндпоинты для агентов
- schemas: Pydantic схемы запросов и ответов
"""
from .agent_routes import router
from .schemas import (
    AgentCreate,
    AgentUpdate,
    AgentResponse,
    AgentListResponse,
    RoutingCategoriesResponse,
    StatusResponse,
    SyncRequest,
    SyncResponse
)

__all__ = [
    'router',
    'AgentCreate',
    'AgentUpdate',
    'AgentResponse',
    'AgentListResponse',
    'RoutingCategoriesResponse',
    'StatusResponse',
    'SyncRequest',
    'SyncResponse'
]
