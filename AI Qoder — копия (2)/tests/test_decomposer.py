import pytest
import json
from unittest.mock import MagicMock, AsyncMock

# Добавляем корневую папку проекта в sys.path для корректных импортов
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.decomposer import TaskDecomposer

@pytest.mark.asyncio
async def test_decomposer_initialization():
    """Тест инициализации декомпозера"""
    decomposer = TaskDecomposer("test_model")
    assert decomposer is not None
    assert hasattr(decomposer, 'model')
    assert hasattr(decomposer, 'chain')

@pytest.mark.asyncio
async def test_decompose_with_fallback():
    """Тест декомпозиции с fallback"""
    decomposer = TaskDecomposer("test_model")
    
    # Симулируем ошибку и проверяем fallback
    result = await decomposer.decompose("test goal")
    
    # Проверяем, что получили fallback план
    assert result is not None
    assert "title" in result
    assert "tasks" in result
    assert len(result["tasks"]) > 0
    assert result["tasks"][0]["agent"] == "UniversalAgent"