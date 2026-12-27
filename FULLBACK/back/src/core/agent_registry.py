"""
AgentRegistry - Динамическая регистрация и управление агентами.
Обрабатывает CRUD операции для агентов и синхронизацию с Khoj API.
"""
import os
import yaml
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class KhojAgentConfig:
    """Конфигурация Khoj-агента."""
    name: str              # Отображаемое имя агента
    slug: str              # Уникальный идентификатор (slug)
    persona: str           # Персона/промпт агента
    model: str = "llama3"  # Модель LLM
    tools: List[str] = field(default_factory=lambda: ["notes"])  # Доступные инструменты
    routing_hint: str = ""  # Подсказка для маршрутизатора
    is_default: bool = False  # Агент по умолчанию?
    created_at: Optional[str] = None  # Дата создания
    updated_at: Optional[str] = None  # Дата обновления

    def to_dict(self) -> Dict[str, Any]:
        """Преобразование в словарь."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KhojAgentConfig":
        """Создание из словаря."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class ExternalServiceConfig:
    """Конфигурация внешнего сервиса."""
    name: str              # Имя сервиса
    service_type: str      # Тип сервиса (research/browser/app)
    client: Optional[str] = None  # Имя класса клиента
    agent: Optional[str] = None   # Имя агента
    routing_hint: str = ""        # Подсказка для маршрутизатора
    config: Dict[str, Any] = field(default_factory=dict)  # Дополнительная конфигурация

    def to_dict(self) -> Dict[str, Any]:
        """Преобразование в словарь."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExternalServiceConfig":
        """Создание из словаря."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


class AgentRegistry:
    """
    Реестр для динамического управления агентами.
    Поддерживает CRUD операции и синхронизацию с Khoj API.
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Инициализация реестра.
        
        Args:
            config_path: Путь к agents.yaml. По умолчанию config/agents.yaml
        """
        if config_path is None:
            # Поиск конфига относительно корня проекта
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "agents.yaml"
        
        self.config_path = Path(config_path)
        self._khoj_agents: Dict[str, KhojAgentConfig] = {}
        self._external_services: Dict[str, ExternalServiceConfig] = {}
        self._router_config: Dict[str, Any] = {}
        self._settings: Dict[str, Any] = {}
        
        # Загрузка конфигурации
        self._load_config()
        
        logger.info(f"AgentRegistry инициализирован: {len(self._khoj_agents)} Khoj агентов, "
                    f"{len(self._external_services)} внешних сервисов")

    def _load_config(self) -> None:
        """Загрузка конфигурации из YAML файла."""
        if not self.config_path.exists():
            logger.warning(f"Файл конфигурации не найден: {self.config_path}")
            return

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f) or {}

            # Загрузка Khoj агентов
            for slug, agent_data in config.get('khoj_agents', {}).items():
                agent_data['slug'] = slug
                self._khoj_agents[slug] = KhojAgentConfig.from_dict(agent_data)

            # Загрузка внешних сервисов
            for name, service_data in config.get('external_services', {}).items():
                self._external_services[name] = ExternalServiceConfig.from_dict(service_data)

            # Загрузка конфигурации роутера
            self._router_config = config.get('router', {})
            
            # Загрузка настроек
            self._settings = config.get('settings', {})

            logger.info(f"Конфигурация загружена из {self.config_path}")

        except Exception as e:
            logger.error(f"Ошибка загрузки конфигурации: {e}")
            raise

    def _save_config(self) -> None:
        """Сохранение текущей конфигурации в YAML файл."""
        config = {
            'khoj_agents': {
                slug: {k: v for k, v in agent.to_dict().items() 
                       if v is not None and k != 'slug'}
                for slug, agent in self._khoj_agents.items()
            },
            'external_services': {
                name: service.to_dict()
                for name, service in self._external_services.items()
            },
            'router': self._router_config,
            'settings': self._settings
        }

        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
            logger.info(f"Конфигурация сохранена в {self.config_path}")
        except Exception as e:
            logger.error(f"Ошибка сохранения конфигурации: {e}")
            raise

    # =========================================================================
    # CRUD операции для Khoj агентов
    # =========================================================================

    def create_khoj_agent(self, agent: KhojAgentConfig) -> KhojAgentConfig:
        """
        Создание нового Khoj агента.
        
        Args:
            agent: Конфигурация агента
            
        Returns:
            Созданная конфигурация агента
            
        Raises:
            ValueError: Если агент с таким slug уже существует
        """
        if agent.slug in self._khoj_agents:
            raise ValueError(f"Агент с slug '{agent.slug}' уже существует")

        agent.created_at = datetime.utcnow().isoformat()
        agent.updated_at = agent.created_at
        self._khoj_agents[agent.slug] = agent
        self._save_config()
        
        logger.info(f"Создан Khoj агент: {agent.slug}")
        return agent

    def get_khoj_agent(self, slug: str) -> Optional[KhojAgentConfig]:
        """Получить Khoj агента по slug."""
        return self._khoj_agents.get(slug)

    def update_khoj_agent(self, slug: str, updates: Dict[str, Any]) -> KhojAgentConfig:
        """
        Обновление существующего Khoj агента.
        
        Args:
            slug: Slug агента
            updates: Словарь полей для обновления
            
        Returns:
            Обновлённая конфигурация агента
            
        Raises:
            ValueError: Если агент не найден
        """
        if slug not in self._khoj_agents:
            raise ValueError(f"Агент с slug '{slug}' не найден")

        agent = self._khoj_agents[slug]
        
        # Обновление разрешённых полей
        allowed_fields = {'name', 'persona', 'model', 'tools', 'routing_hint', 'is_default'}
        for key, value in updates.items():
            if key in allowed_fields:
                setattr(agent, key, value)

        agent.updated_at = datetime.utcnow().isoformat()
        self._save_config()
        
        logger.info(f"Обновлён Khoj агент: {slug}")
        return agent

    def delete_khoj_agent(self, slug: str) -> bool:
        """
        Удаление Khoj агента.
        
        Args:
            slug: Slug агента
            
        Returns:
            True если удалён, False если не найден
        """
        if slug not in self._khoj_agents:
            return False

        # Нельзя удалить агента по умолчанию
        agent = self._khoj_agents[slug]
        if agent.is_default:
            raise ValueError(f"Нельзя удалить агента по умолчанию '{slug}'")

        del self._khoj_agents[slug]
        self._save_config()
        
        logger.info(f"Удалён Khoj агент: {slug}")
        return True

    def list_khoj_agents(self) -> List[KhojAgentConfig]:
        """Список всех Khoj агентов."""
        return list(self._khoj_agents.values())

    # =========================================================================
    # Управление внешними сервисами
    # =========================================================================

    def get_external_service(self, name: str) -> Optional[ExternalServiceConfig]:
        """Получить внешний сервис по имени."""
        return self._external_services.get(name)

    def list_external_services(self) -> List[ExternalServiceConfig]:
        """Список всех внешних сервисов."""
        return list(self._external_services.values())

    # =========================================================================
    # Унифицированный доступ к агентам
    # =========================================================================

    def get_all_agents(self) -> Dict[str, Any]:
        """Получить всех агентов (Khoj + внешние) с их конфигурациями."""
        return {
            'khoj_agents': {slug: agent.to_dict() for slug, agent in self._khoj_agents.items()},
            'external_services': {name: svc.to_dict() for name, svc in self._external_services.items()}
        }

    def get_routing_categories(self) -> Dict[str, str]:
        """
        Получить все категории маршрутизации с подсказками.
        Используется роутером для классификации запросов.
        """
        categories = {}
        
        # Добавляем Khoj агентов
        for slug, agent in self._khoj_agents.items():
            categories[slug] = agent.routing_hint or f"Агент {agent.name}"

        # Добавляем внешние сервисы
        for name, service in self._external_services.items():
            categories[name] = service.routing_hint or f"Сервис {service.name}"

        return categories

    def get_default_agent(self) -> str:
        """Получить slug агента по умолчанию."""
        for slug, agent in self._khoj_agents.items():
            if agent.is_default:
                return slug
        return self._router_config.get('default_agent', 'jarvis')

    def get_router_config(self) -> Dict[str, Any]:
        """Получить конфигурацию роутера."""
        return self._router_config.copy()

    def get_settings(self) -> Dict[str, Any]:
        """Получить настройки реестра."""
        return self._settings.copy()

    # =========================================================================
    # Определение типа агента
    # =========================================================================

    def is_khoj_agent(self, identifier: str) -> bool:
        """Проверить, является ли идентификатор Khoj агентом."""
        return identifier in self._khoj_agents

    def is_external_service(self, identifier: str) -> bool:
        """Проверить, является ли идентификатор внешним сервисом."""
        return identifier in self._external_services

    def get_agent_type(self, identifier: str) -> Optional[str]:
        """
        Получить тип агента.
        
        Returns:
            'khoj', 'external' или None если не найден
        """
        if identifier in self._khoj_agents:
            return 'khoj'
        if identifier in self._external_services:
            return 'external'
        return None


# Синглтон экземпляр реестра
_registry_instance: Optional[AgentRegistry] = None


def get_registry() -> AgentRegistry:
    """Получить синглтон экземпляр AgentRegistry."""
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = AgentRegistry()
    return _registry_instance


def reload_registry() -> AgentRegistry:
    """Перезагрузить реестр из файла конфигурации."""
    global _registry_instance
    _registry_instance = AgentRegistry()
    return _registry_instance
