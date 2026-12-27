#!/usr/bin/env python3
"""
Тест системы памяти для проверки ChromaDB integration
"""

import asyncio
import logging
import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent))

from src.core.memory import MemoryManager

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_memory_system():
    """Тестирует работу системы памяти"""
    
    print("🧠 === ТЕСТ СИСТЕМЫ ПАМЯТИ ===")
    
    try:
        # Инициализация
        print("🔧 Инициализация MemoryManager...")
        memory = MemoryManager()
        print("✅ MemoryManager инициализирован")
        
        # Тест поиска
        test_queries = [
            "programming best practices",
            "machine learning frameworks",
            "web development",
            "telegram bot",
            "AI integration",
            "nonexistent topic"
        ]
        
        print("\n🔍 Тестирование поиска:")
        for query in test_queries:
            print(f"\n📝 Запрос: '{query}'")
            result = memory.search_memory(query)
            print(f"📊 Результат:\n{result}")
            print("-" * 50)
            
        # Тест добавления новых знаний
        print("\n➕ Тестирование добавления знаний:")
        memory.add_memory(
            text="Pytest - это популярная библиотека для тестирования Python приложений. Используйте fixtures, parametrize, и pytest-cov для покрытия кода.",
            metadata={"category": "testing", "topic": "pytest"},
            doc_id="pytest_basics"
        )
        print("✅ Добавлено знание о pytest")
        
        # Поиск нового знания
        result = memory.search_memory("testing python applications")
        print(f"🔍 Поиск 'testing python applications':\n{result}")
        
        print("\n🎉 Тест системы памяти завершен успешно!")
        
    except Exception as e:
        print(f"❌ Ошибка теста памяти: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_memory_system()