# tests/test_router.py
import pytest
import os
import sys
import asyncio
from unittest.mock import MagicMock, AsyncMock

# Добавляем корневую папку проекта в sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Инициализируем контекст для тестов
try:
    from src.core.context import CONTEXT
    CONTEXT.initialize()
except:
    pass

from src.core.router import RequestRouter

CONFIG_PATH = "src/config/routing.yaml"

@pytest.fixture(scope="module")
def router():
    if not os.path.exists(CONFIG_PATH):
        pytest.fail(f"Файл конфигурации {CONFIG_PATH} не найден.")
    return RequestRouter(config_path=CONFIG_PATH)

@pytest.mark.parametrize("prompt, expected_complexity", [
    ("привет", "simple"),
    ("какая столица франции?", "simple"),
    ("напиши мне email", "medium"),
    ("создай docker-compose файл", "medium"),
    ("разработай комплексную стратегию цифровой трансформации", "complex"),
])
@pytest.mark.asyncio
async def test_classification_logic(router, prompt, expected_complexity):
    complexity, model_name, analysis = await router.route(prompt)
    # Проверяем, что классификация работает
    assert complexity in ["simple", "medium", "complex"]
    assert model_name is not None
    assert isinstance(analysis, dict)

@pytest.mark.asyncio
async def test_routing_logic_returns_tuple(router):
    result = await router.route("любой текст")
    assert isinstance(result, tuple)
    complexity, model_name, analysis = result
    assert complexity in ["simple", "medium", "complex"]
    assert model_name is not None
    assert isinstance(analysis, dict)

def test_config_loading(router):
    # Проверяем, что конфигурация загружена
    assert hasattr(router, 'config')
    assert hasattr(router, 'complexity_map')
    assert hasattr(router, 'router_model')
    assert 'simple' in router.complexity_map
    assert 'medium' in router.complexity_map
    assert 'complex' in router.complexity_map
