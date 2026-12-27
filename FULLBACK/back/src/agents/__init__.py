"""
Агенты JARVIS - Обёртки для различных типов агентов

Модули:
- base_agent: Базовый класс агента
- khoj_agents: Обёртки для Khoj агентов
- research_agent: Агент исследования (Perplexica)
- browser_agent: Агент браузера (FARA)
- app_agent: Агент запуска приложений
"""
from .base_agent import BaseAgent
from .khoj_agents import KhojAgentWrapper
from .research_agent import ResearchAgent
from .browser_agent import BrowserAgent
from .app_agent import AppAgent

__all__ = [
    'BaseAgent',
    'KhojAgentWrapper',
    'ResearchAgent',
    'BrowserAgent',
    'AppAgent'
]
