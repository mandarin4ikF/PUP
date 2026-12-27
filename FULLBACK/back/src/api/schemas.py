"""
Pydantic схемы для API запросов и ответов.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    """Схема для создания нового агента."""
    slug: str = Field(..., description="Уникальный идентификатор агента", pattern="^[a-z0-9_-]+$")
    name: str = Field(..., description="Отображаемое имя агента")
    persona: str = Field(..., description="Системный промпт/персона агента")
    model: str = Field(default="llama3", description="Модель LLM")
    tools: List[str] = Field(default_factory=lambda: ["notes"], description="Доступные инструменты")
    routing_hint: str = Field(default="", description="Ключевые слова/фразы для маршрутизации к этому агенту")
    is_default: bool = Field(default=False, description="Является ли агентом по умолчанию")

    class Config:
        json_schema_extra = {
            "example": {
                "slug": "translator",
                "name": "Переводчик",
                "persona": "Ты профессиональный переводчик, свободно владеющий всеми языками.",
                "model": "llama3",
                "tools": ["notes"],
                "routing_hint": "Запросы на перевод, конвертация языков",
                "is_default": False
            }
        }


class AgentUpdate(BaseModel):
    """Схема для обновления существующего агента."""
    name: Optional[str] = Field(None, description="Отображаемое имя агента")
    persona: Optional[str] = Field(None, description="Системный промпт/персона агента")
    model: Optional[str] = Field(None, description="Модель LLM")
    tools: Optional[List[str]] = Field(None, description="Доступные инструменты")
    routing_hint: Optional[str] = Field(None, description="Ключевые слова для маршрутизации")
    is_default: Optional[bool] = Field(None, description="Является ли агентом по умолчанию")

    class Config:
        json_schema_extra = {
            "example": {
                "persona": "Ты эксперт-переводчик...",
                "routing_hint": "Переведи, перевод, язык"
            }
        }


class AgentResponse(BaseModel):
    """Схема ответа с данными агента."""
    slug: str                         # Уникальный идентификатор
    name: str                         # Отображаемое имя
    persona: str                      # Системный промпт
    model: str                        # Модель LLM
    tools: List[str]                  # Доступные инструменты
    routing_hint: str                 # Подсказка для маршрутизации
    is_default: bool                  # Агент по умолчанию?
    created_at: Optional[str] = None  # Дата создания
    updated_at: Optional[str] = None  # Дата обновления
    agent_type: str = "khoj"          # Тип: 'khoj' или 'external'


class AgentListResponse(BaseModel):
    """Схема для списка всех агентов."""
    khoj_agents: List[AgentResponse]           # Khoj агенты
    external_services: List[Dict[str, Any]]    # Внешние сервисы
    total_count: int                           # Общее количество


class RoutingCategoriesResponse(BaseModel):
    """Схема для категорий маршрутизации."""
    categories: Dict[str, str]  # Категория -> подсказка
    default_agent: str          # Агент по умолчанию


class StatusResponse(BaseModel):
    """Общий ответ со статусом."""
    status: str              # Статус операции
    message: str             # Сообщение
    slug: Optional[str] = None  # Slug агента (если применимо)


class SyncRequest(BaseModel):
    """Схема запроса синхронизации."""
    force: bool = Field(default=False, description="Принудительная синхронизация даже без изменений")


class SyncResponse(BaseModel):
    """Схема ответа синхронизации."""
    status: str                    # Статус: completed/partial
    synced_agents: List[str]       # Список синхронизированных агентов
    errors: List[str] = []         # Список ошибок
