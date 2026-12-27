#!/usr/bin/env python3
"""
Тест исправлений агентов
"""
import asyncio
import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent))

from src.core.router import RequestRouter
from src.core.decomposer import TaskDecomposer
from src.core.graph import GraphExecutor
from src.core.context import CONTEXT
from src.core.memory import WorkingMemory
from src.core.agents import create_session_folder, AGENT_MAPPING

async def test_agent_fix():
    """Тестирует исправления агентов"""
    
    print("🔧 === ТЕСТ ИСПРАВЛЕНИЙ АГЕНТОВ ===")
    
    try:
        # Инициализация
        print("🔧 Инициализация системы...")
        CONTEXT.initialize()
        print("✅ Система инициализирована")
        
        # Создание сессии
        session_folder = create_session_folder()
        print(f"📁 Сессия создана: {session_folder}")
        
        # Проверяем доступные агенты
        print(f"\n🤖 Доступные агенты ({len(AGENT_MAPPING)}):")
        for agent_name in AGENT_MAPPING.keys():
            print(f"  ✅ {agent_name}")
        
        # Создаем простой план для тестирования
        test_plan = {
            "title": "Тест агентов",
            "original_goal": "Протестировать работу агентов",
            "tasks": [
                {
                    "id": 1,
                    "description": "Create a simple analysis",
                    "agent": "UniversalAgent",
                    "dependencies": []
                },
                {
                    "id": 2,
                    "description": "Collaborate with scientist", 
                    "agent": "Scientific Agent",
                    "dependencies": [1]
                },
                {
                    "id": 3,
                    "description": "Work with artistic agent",
                    "agent": "Artistic Agent", 
                    "dependencies": [1]
                },
                {
                    "id": 4,
                    "description": "Mentor guidance",
                    "agent": "Mentor Agent",
                    "dependencies": [2, 3]
                }
            ]
        }
        
        print(f"\n📋 Тестовый план создан с {len(test_plan['tasks'])} задачами")
        
        # Проверяем что все агенты из плана доступны
        missing_agents = []
        for task in test_plan['tasks']:
            agent_name = task['agent']
            if agent_name not in AGENT_MAPPING:
                missing_agents.append(agent_name)
        
        if missing_agents:
            print(f"❌ Отсутствующие агенты: {missing_agents}")
        else:
            print("✅ Все агенты из плана доступны")
        
        # Запускаем граф
        print("\n🚀 Запуск GraphExecutor...")
        working_memory = WorkingMemory()
        graph_executor = GraphExecutor()
        
        await graph_executor.run(
            plan=test_plan,
            working_memory=working_memory,
            session_folder=str(session_folder)
        )
        
        print("✅ Тест завершен успешно")
        
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Закрываем контекст
        try:
            await CONTEXT.close()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(test_agent_fix())