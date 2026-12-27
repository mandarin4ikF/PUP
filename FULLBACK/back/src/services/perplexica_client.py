"""
Perplexica Client - REST API клиент для Perplexica AI поиска.
Обрабатывает глубокий веб-поиск и мульти-источниковый анализ.
"""
import os
import logging
from typing import Dict, Any, Optional, List
from .base_service import BaseService

logger = logging.getLogger(__name__)


class PerplexicaClient(BaseService):
    """
    Клиент для взаимодействия с Perplexica AI-поиском.
    
    Perplexica предоставляет глубокий веб-поиск с цитированием источников.
    GitHub: https://github.com/ItzCrazyKns/Perplexica
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: float = 120.0
    ):
        """
        Инициализация клиента Perplexica.
        
        Args:
            base_url: URL бэкенда Perplexica (по умолчанию из env или localhost:3001)
            timeout: Таймаут запросов (длиннее для исследовательских запросов)
        """
        url = base_url or os.getenv("PERPLEXICA_URL", "http://localhost:3001")
        super().__init__(url, timeout)

    async def health_check(self) -> bool:
        """Проверка доступности Perplexica."""
        try:
            response = await self.get("/api/health")
            return True
        except Exception as e:
            logger.warning(f"Проверка здоровья Perplexica не удалась: {e}")
            return False

    async def query(
        self,
        prompt: str,
        focus_mode: str = "webSearch",
        optimization_mode: str = "balanced",
        **kwargs
    ) -> str:
        """
        Выполнить исследовательский запрос через Perplexica.
        
        Args:
            prompt: Исследовательский вопрос
            focus_mode: Фокус поиска (webSearch, academicSearch, youtubeSearch и т.д.)
            optimization_mode: Баланс скорости и качества (speed, balanced, quality)
            **kwargs: Дополнительные параметры
            
        Returns:
            Ответ исследования с источниками
        """
        return await self.search(prompt, focus_mode, optimization_mode)

    async def search(
        self,
        query: str,
        focus_mode: str = "webSearch",
        optimization_mode: str = "balanced"
    ) -> str:
        """
        Выполнить поисковый запрос.
        
        Args:
            query: Поисковый запрос
            focus_mode: Тип фокуса поиска
                - webSearch: Общий веб-поиск
                - academicSearch: Академические статьи и исследования
                - youtubeSearch: Видео YouTube
                - redditSearch: Обсуждения Reddit
                - writingAssistant: Помощь в написании
            optimization_mode: Баланс качества и скорости
                - speed: Быстрее, но менее тщательно
                - balanced: Хороший баланс
                - quality: Медленнее, но более полно
                
        Returns:
            Результаты поиска с источниками
        """
        data = {
            "chatModel": {
                "provider": "ollama",
                "model": os.getenv("PERPLEXICA_MODEL", "llama3")
            },
            "embeddingModel": {
                "provider": "ollama", 
                "model": os.getenv("PERPLEXICA_EMBEDDING_MODEL", "nomic-embed-text")
            },
            "focusMode": focus_mode,
            "optimizationMode": optimization_mode,
            "query": query,
            "history": []
        }

        try:
            response = await self.post("/api/search", data)
            
            # Извлекаем ответ и источники
            if isinstance(response, dict):
                answer = response.get("message", "")
                sources = response.get("sources", [])
                
                # Форматируем ответ с источниками
                if sources:
                    source_text = "\n\nИсточники:\n" + "\n".join(
                        f"- {s.get('title', 'Неизвестно')}: {s.get('url', '')}"
                        for s in sources[:5]  # Ограничиваем 5 источниками
                    )
                    return answer + source_text
                return answer
                
            return str(response)
            
        except Exception as e:
            logger.error(f"Поиск Perplexica не удался: {e}")
            raise

    async def research(
        self,
        topic: str,
        depth: str = "comprehensive"
    ) -> Dict[str, Any]:
        """
        Выполнить глубокое исследование темы.
        
        Args:
            topic: Тема исследования
            depth: Глубина исследования (quick, balanced, comprehensive)
            
        Returns:
            Результаты исследования со структурированной информацией
        """
        # Маппинг глубины на режим оптимизации
        optimization_map = {
            "quick": "speed",        # Быстро
            "balanced": "balanced",  # Сбалансированно
            "comprehensive": "quality"  # Полно
        }
        
        optimization_mode = optimization_map.get(depth, "balanced")
        
        # Выполняем поиск
        result = await self.search(
            query=topic,
            focus_mode="webSearch",
            optimization_mode=optimization_mode
        )
        
        return {
            "topic": topic,
            "depth": depth,
            "result": result,
            "source": "perplexica"
        }

    async def get_suggestions(self, query: str) -> List[str]:
        """
        Получить предложения поиска для частичного запроса.
        
        Args:
            query: Частичный запрос
            
        Returns:
            Список предложений
        """
        try:
            response = await self.get("/api/suggestions", params={"q": query})
            return response if isinstance(response, list) else []
        except Exception as e:
            logger.warning(f"Не удалось получить предложения: {e}")
            return []
