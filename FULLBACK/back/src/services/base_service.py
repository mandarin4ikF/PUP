"""
Базовый класс сервиса для всех клиентов внешних сервисов.
"""
import os
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class BaseService(ABC):
    """
    Абстрактный базовый класс для всех клиентов сервисов.
    Предоставляет общую функциональность для HTTP запросов, обработки ошибок и т.д.
    """

    def __init__(self, base_url: str, timeout: float = 30.0):
        """
        Инициализация клиента сервиса.
        
        Args:
            base_url: Базовый URL сервиса
            timeout: Таймаут запросов в секундах
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        
        logger.info(f"{self.__class__.__name__} инициализирован с base_url={self.base_url}")

    async def _get_client(self) -> httpx.AsyncClient:
        """Получить или создать HTTP клиент."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers=self._get_default_headers()
            )
        return self._client

    def _get_default_headers(self) -> Dict[str, str]:
        """Получить заголовки по умолчанию. Переопределить в подклассах."""
        return {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Выполнить HTTP запрос к сервису.
        
        Args:
            method: HTTP метод (GET, POST, PUT, DELETE)
            endpoint: API эндпоинт
            data: Тело запроса для POST/PUT
            params: Query параметры
            headers: Дополнительные заголовки
            
        Returns:
            Данные ответа в виде словаря
        """
        client = await self._get_client()
        
        try:
            response = await client.request(
                method=method,
                url=endpoint,
                json=data,
                params=params,
                headers=headers
            )
            response.raise_for_status()
            
            if response.headers.get("content-type", "").startswith("application/json"):
                return response.json()
            return {"content": response.text}
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP ошибка {e.response.status_code}: {e.response.text}")
            raise
        except httpx.RequestError as e:
            logger.error(f"Ошибка запроса: {e}")
            raise
        except Exception as e:
            logger.error(f"Неожиданная ошибка: {e}")
            raise

    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Выполнить GET запрос."""
        return await self._request("GET", endpoint, params=params)

    async def post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Выполнить POST запрос."""
        return await self._request("POST", endpoint, data=data)

    async def put(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Выполнить PUT запрос."""
        return await self._request("PUT", endpoint, data=data)

    async def delete(self, endpoint: str) -> Dict[str, Any]:
        """Выполнить DELETE запрос."""
        return await self._request("DELETE", endpoint)

    async def close(self) -> None:
        """Закрыть HTTP клиент."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Проверить доступность сервиса.
        
        Returns:
            True если сервис доступен, False иначе
        """
        pass

    @abstractmethod
    async def query(self, prompt: str, **kwargs) -> str:
        """
        Отправить запрос к сервису.
        
        Args:
            prompt: Запрос пользователя
            **kwargs: Дополнительные параметры
            
        Returns:
            Ответ от сервиса
        """
        pass
