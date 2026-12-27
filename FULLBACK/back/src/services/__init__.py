"""
Клиенты внешних сервисов JARVIS

Модули:
- khoj_client: Клиент Khoj AI для чата и поиска
- perplexica_client: Клиент Perplexica для глубокого веб-исследования
- fara_client: Клиент FARA/Playwright для автоматизации браузера
- base_service: Базовый класс для всех клиентов
"""
from .base_service import BaseService
from .khoj_client import KhojClient
from .perplexica_client import PerplexicaClient
from .fara_client import FARAClient

__all__ = [
    'BaseService',
    'KhojClient',
    'PerplexicaClient',
    'FARAClient'
]
