"""
Intent Router - Классификация запросов на базе LLM.
Маршрутизирует запросы пользователей к соответствующим агентам на основе намерений.
"""
import os
import logging
import json
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
import httpx
from dotenv import load_dotenv

from .agent_registry import get_registry

load_dotenv()

logger = logging.getLogger(__name__)


@dataclass
class RoutingResult:
    """Результат маршрутизации намерения."""
    intent: str              # Определённое намерение (slug агента)
    agent_type: str          # Тип агента: 'khoj' или 'external'
    confidence: float        # Уверенность в классификации (0-1)
    original_query: str      # Оригинальный запрос
    reasoning: Optional[str] = None  # Обоснование выбора (опционально)


class IntentRouter:
    """
    Роутер намерений на базе LLM.
    Классифицирует запросы пользователей и направляет их к соответствующим агентам.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        ollama_url: Optional[str] = None,
        temperature: float = 0.1
    ):
        """
        Инициализация роутера.
        
        Args:
            model: Модель LLM для классификации
            ollama_url: URL Ollama API
            temperature: Температура LLM для классификации
        """
        self.registry = get_registry()
        router_config = self.registry.get_router_config()
        
        self.model = model or router_config.get("model", "llama3")
        self.ollama_url = ollama_url or os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.temperature = temperature or router_config.get("temperature", 0.1)
        self.max_retries = router_config.get("max_retries", 2)
        self.default_agent = self.registry.get_default_agent()
        
        # Построение системного промпта с категориями
        self._system_prompt = self._build_system_prompt()
        
        # Кэш для повторяющихся запросов
        self._cache: Dict[str, RoutingResult] = {}
        self._cache_enabled = self.registry.get_settings().get("cache_routing_decisions", True)
        
        logger.info(f"IntentRouter инициализирован: model={self.model}, default={self.default_agent}")

    def _build_system_prompt(self) -> str:
        """Построение системного промпта для классификации."""
        categories = self.registry.get_routing_categories()
        
        category_text = "\n".join(
            f"- `{name}`: {hint}"
            for name, hint in categories.items()
        )
        
        return f"""Ты — классификатор намерений для голосового ассистента Jarvis.
Анализируй запрос пользователя и классифицируй его в ОДНУ из следующих категорий.

Категории:
{category_text}

Правила:
1. Отвечай ТОЛЬКО названием категории, ничего больше.
2. Без кавычек, JSON, объяснений или пунктуации.
3. Только одно слово в нижнем регистре.
4. Если не уверен, отвечай "{self.default_agent}".

Примеры:
- "Напиши код для сортировки" → coder
- "Открой Chrome" → app
- "Закажи билеты на поезд" → browser
- "Что нового в мире технологий?" → research
- "Привет, как дела?" → jarvis
- "Напиши письмо начальнику" → writer
- "Найди в моих заметках про проект" → researcher
"""

    async def route(self, query: str) -> RoutingResult:
        """
        Маршрутизация запроса к соответствующему агенту.
        
        Args:
            query: Текст запроса пользователя
            
        Returns:
            RoutingResult с выбранным агентом
        """
        # Проверка кэша
        cache_key = query.lower().strip()
        if self._cache_enabled and cache_key in self._cache:
            logger.debug(f"Попадание в кэш: {query[:50]}...")
            return self._cache[cache_key]
        
        # Быстрая проверка на команды запуска приложений
        app_result = self._check_app_command(query)
        if app_result:
            return app_result
        
        # Классификация через LLM
        intent = await self._classify_with_llm(query)
        
        # Определение типа агента
        agent_type = self.registry.get_agent_type(intent) or "khoj"
        
        result = RoutingResult(
            intent=intent,
            agent_type=agent_type,
            confidence=0.9 if intent != self.default_agent else 0.5,
            original_query=query
        )
        
        # Кэширование результата
        if self._cache_enabled:
            self._cache[cache_key] = result
        
        logger.info(f"Маршрутизировано к '{intent}' ({agent_type}): {query[:50]}...")
        return result

    def _check_app_command(self, query: str) -> Optional[RoutingResult]:
        """Проверка, является ли запрос командой запуска приложения."""
        query_lower = query.lower()
        
        # Триггерные слова для запуска приложений
        app_triggers = [
            "открой", "открыть", "запусти", "запустить", 
            "включи", "включить", "open", "launch", "start"
        ]
        
        if any(trigger in query_lower for trigger in app_triggers):
            # Проверка на ключевые слова браузера (означают веб-действие)
            browser_keywords = ["сайт", "страницу", "website", "page", "url"]
            if not any(kw in query_lower for kw in browser_keywords):
                return RoutingResult(
                    intent="app",
                    agent_type="external",
                    confidence=0.95,
                    original_query=query,
                    reasoning="Обнаружена команда запуска приложения"
                )
        
        return None

    async def _classify_with_llm(self, query: str) -> str:
        """Классификация запроса через LLM."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            for attempt in range(self.max_retries):
                try:
                    response = await client.post(
                        f"{self.ollama_url}/api/chat",
                        json={
                            "model": self.model,
                            "messages": [
                                {"role": "system", "content": self._system_prompt},
                                {"role": "user", "content": query}
                            ],
                            "stream": False,
                            "options": {
                                "temperature": self.temperature,
                                "num_predict": 20
                            }
                        }
                    )
                    response.raise_for_status()
                    
                    data = response.json()
                    content = data.get("message", {}).get("content", "").strip().lower()
                    
                    # Очистка ответа
                    content = content.strip('`"\'').split()[0] if content else ""
                    
                    # Валидация намерения
                    categories = self.registry.get_routing_categories()
                    if content in categories:
                        return content
                    
                    logger.warning(f"Неизвестное намерение '{content}', используем default")
                    return self.default_agent
                    
                except Exception as e:
                    logger.warning(f"Попытка классификации {attempt + 1} не удалась: {e}")
                    if attempt == self.max_retries - 1:
                        logger.error("Все попытки классификации не удались, используем default")
                        return self.default_agent
        
        return self.default_agent

    def route_sync(self, query: str) -> RoutingResult:
        """
        Синхронная версия route() для не-async контекстов.
        
        Args:
            query: Текст запроса пользователя
            
        Returns:
            RoutingResult с выбранным агентом
        """
        import asyncio
        
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(self.route(query))

    def clear_cache(self) -> None:
        """Очистка кэша маршрутизации."""
        self._cache.clear()
        logger.info("Кэш маршрутизации очищен")

    def get_stats(self) -> Dict[str, Any]:
        """Получить статистику роутера."""
        return {
            "model": self.model,
            "default_agent": self.default_agent,
            "cache_size": len(self._cache),
            "categories": list(self.registry.get_routing_categories().keys())
        }
