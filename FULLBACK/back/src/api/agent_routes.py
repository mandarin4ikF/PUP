"""
FastAPI роуты для управления агентами.
Предоставляет CRUD эндпоинты для управления агентами Jarvis.
"""
import logging
from typing import List
from fastapi import APIRouter, HTTPException, status

from .schemas import (
    AgentCreate, AgentUpdate, AgentResponse, AgentListResponse,
    RoutingCategoriesResponse, StatusResponse, SyncRequest, SyncResponse
)
from ..core.agent_registry import (
    get_registry, reload_registry, KhojAgentConfig
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("/", response_model=AgentListResponse)
async def list_agents():
    """
    Список всех зарегистрированных агентов (Khoj агенты и внешние сервисы).
    """
    registry = get_registry()
    
    # Формируем список Khoj агентов
    khoj_agents = [
        AgentResponse(
            slug=agent.slug,
            name=agent.name,
            persona=agent.persona,
            model=agent.model,
            tools=agent.tools,
            routing_hint=agent.routing_hint,
            is_default=agent.is_default,
            created_at=agent.created_at,
            updated_at=agent.updated_at,
            agent_type="khoj"
        )
        for agent in registry.list_khoj_agents()
    ]
    
    # Формируем список внешних сервисов
    external_services = [
        service.to_dict()
        for service in registry.list_external_services()
    ]
    
    return AgentListResponse(
        khoj_agents=khoj_agents,
        external_services=external_services,
        total_count=len(khoj_agents) + len(external_services)
    )


@router.get("/categories", response_model=RoutingCategoriesResponse)
async def get_routing_categories():
    """
    Получить все категории маршрутизации с подсказками.
    Используется роутером для классификации запросов.
    """
    registry = get_registry()
    
    return RoutingCategoriesResponse(
        categories=registry.get_routing_categories(),
        default_agent=registry.get_default_agent()
    )


@router.get("/{slug}", response_model=AgentResponse)
async def get_agent(slug: str):
    """
    Получить агента по slug.
    """
    registry = get_registry()
    agent = registry.get_khoj_agent(slug)
    
    if agent is None:
        # Проверяем, не внешний ли это сервис
        service = registry.get_external_service(slug)
        if service is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Агент '{slug}' не найден"
            )
        # Возвращаем информацию о внешнем сервисе
        return AgentResponse(
            slug=slug,
            name=service.name,
            persona="",
            model="",
            tools=[],
            routing_hint=service.routing_hint,
            is_default=False,
            agent_type="external"
        )
    
    return AgentResponse(
        slug=agent.slug,
        name=agent.name,
        persona=agent.persona,
        model=agent.model,
        tools=agent.tools,
        routing_hint=agent.routing_hint,
        is_default=agent.is_default,
        created_at=agent.created_at,
        updated_at=agent.updated_at,
        agent_type="khoj"
    )


@router.post("/", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(agent_data: AgentCreate):
    """
    Создать нового Khoj агента.
    Агент сохраняется в конфиг и может быть синхронизирован с Khoj API.
    """
    registry = get_registry()
    
    try:
        agent = KhojAgentConfig(
            slug=agent_data.slug,
            name=agent_data.name,
            persona=agent_data.persona,
            model=agent_data.model,
            tools=agent_data.tools,
            routing_hint=agent_data.routing_hint,
            is_default=agent_data.is_default
        )
        
        created_agent = registry.create_khoj_agent(agent)
        
        logger.info(f"Создан агент: {agent_data.slug}")
        
        return AgentResponse(
            slug=created_agent.slug,
            name=created_agent.name,
            persona=created_agent.persona,
            model=created_agent.model,
            tools=created_agent.tools,
            routing_hint=created_agent.routing_hint,
            is_default=created_agent.is_default,
            created_at=created_agent.created_at,
            updated_at=created_agent.updated_at,
            agent_type="khoj"
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Не удалось создать агента: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Не удалось создать агента: {str(e)}"
        )


@router.put("/{slug}", response_model=AgentResponse)
async def update_agent(slug: str, updates: AgentUpdate):
    """
    Обновить существующего Khoj агента.
    """
    registry = get_registry()
    
    try:
        # Отфильтровываем None значения
        update_dict = {k: v for k, v in updates.model_dump().items() if v is not None}
        
        if not update_dict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нет полей для обновления"
            )
        
        updated_agent = registry.update_khoj_agent(slug, update_dict)
        
        logger.info(f"Обновлён агент: {slug}")
        
        return AgentResponse(
            slug=updated_agent.slug,
            name=updated_agent.name,
            persona=updated_agent.persona,
            model=updated_agent.model,
            tools=updated_agent.tools,
            routing_hint=updated_agent.routing_hint,
            is_default=updated_agent.is_default,
            created_at=updated_agent.created_at,
            updated_at=updated_agent.updated_at,
            agent_type="khoj"
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Не удалось обновить агента: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Не удалось обновить агента: {str(e)}"
        )


@router.delete("/{slug}", response_model=StatusResponse)
async def delete_agent(slug: str):
    """
    Удалить Khoj агента.
    Нельзя удалить агента по умолчанию.
    """
    registry = get_registry()
    
    try:
        deleted = registry.delete_khoj_agent(slug)
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Агент '{slug}' не найден"
            )
        
        logger.info(f"Удалён агент: {slug}")
        
        return StatusResponse(
            status="deleted",
            message=f"Агент '{slug}' успешно удалён",
            slug=slug
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Не удалось удалить агента: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Не удалось удалить агента: {str(e)}"
        )


@router.post("/sync", response_model=SyncResponse)
async def sync_agents(request: SyncRequest = SyncRequest()):
    """
    Синхронизация агентов из конфига в Khoj API.
    Создаёт/обновляет агентов в Khoj на основе текущей конфигурации.
    """
    from ..services.khoj_client import KhojClient
    
    registry = get_registry()
    synced = []
    errors = []
    
    try:
        khoj = KhojClient()
        
        for agent in registry.list_khoj_agents():
            try:
                await khoj.create_or_update_agent(
                    slug=agent.slug,
                    name=agent.name,
                    persona=agent.persona,
                    model=agent.model
                )
                synced.append(agent.slug)
                logger.info(f"Синхронизирован агент в Khoj: {agent.slug}")
            except Exception as e:
                error_msg = f"Не удалось синхронизировать {agent.slug}: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
        
        return SyncResponse(
            status="completed" if not errors else "partial",
            synced_agents=synced,
            errors=errors
        )
        
    except Exception as e:
        logger.error(f"Синхронизация не удалась: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Синхронизация не удалась: {str(e)}"
        )


@router.post("/reload", response_model=StatusResponse)
async def reload_config():
    """
    Перезагрузить конфигурацию агентов из файла.
    Полезно после ручного редактирования agents.yaml.
    """
    try:
        reload_registry()
        logger.info("Реестр агентов перезагружен")
        
        return StatusResponse(
            status="reloaded",
            message="Конфигурация агентов успешно перезагружена"
        )
        
    except Exception as e:
        logger.error(f"Не удалось перезагрузить конфиг: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Не удалось перезагрузить конфиг: {str(e)}"
        )
