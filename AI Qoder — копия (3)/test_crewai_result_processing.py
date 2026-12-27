#!/usr/bin/env python3
"""
Focused test for CrewAI result processing issue
Tests the exact point where CrewAI processing fails
"""

import asyncio
import sys
import json
import logging
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.crew import PlanRefinementCrew

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_crewai_result_processing():
    """Тестируем обработку результатов CrewAI"""
    
    print("🔍 === ТЕСТ ОБРАБОТКИ РЕЗУЛЬТАТОВ CrewAI ===")
    print("Проверяем конкретно этап обработки результатов\n")
    
    # Инициализация системы
    try:
        CONTEXT.initialize()
        print("✅ Система инициализирована\n")
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        return False
    
    # Тестовый план
    test_plan = {
        "title": "Простой тестовый план",
        "tasks": [
            {
                "id": 1,
                "description": "Простая задача для теста",
                "agent": "UniversalAgent",
                "dependencies": []
            }
        ]
    }
    
    test_goal = "Простой тест"
    
    print(f"📋 Тестовый план: {test_plan['title']}")
    
    # Создаем CrewAI объект
    print("🔧 Создание PlanRefinementCrew...")
    try:
        refinement_crew = PlanRefinementCrew()
        print("✅ PlanRefinementCrew создан")
    except Exception as e:
        print(f"❌ Ошибка создания PlanRefinementCrew: {e}")
        return False
    
    # Тестируем создание агентов без инструментов
    print("\n🧠 Тестирование создания агентов без проблемных инструментов...")
    try:
        # Отключаем проблемный memory tool временно
        refinement_crew.memory_tool = None
        
        # Создаем упрощенных агентов
        from crewai import Agent, Task, Crew, Process
        
        simple_agent = Agent(
            role='Простой агент',
            goal='Просто улучшить план',
            backstory='Ты - простой агент для тестирования',
            llm=refinement_crew.model,
            verbose=False,
            allow_delegation=False
        )
        
        simple_task = Task(
            description=f"Улучши этот план: {json.dumps(test_plan)}",
            expected_output="Улучшенный JSON план",
            agent=simple_agent
        )
        
        print("✅ Агенты созданы без инструментов")
        
        # Создаем и запускаем Crew
        print("\n🚀 Запуск простого CrewAI...")
        crew = Crew(
            agents=[simple_agent],
            tasks=[simple_task],
            process=Process.sequential,
            verbose=False
        )
        
        # Запускаем с таймаутом
        import asyncio
        try:
            crew_output = await asyncio.wait_for(
                asyncio.to_thread(crew.kickoff),
                timeout=60.0  # 60 секунд максимум
            )
            print("✅ CrewAI завершился успешно")
            
            # Тестируем обработку результата
            print(f"\n📊 Анализ результата:")
            print(f"   Тип результата: {type(crew_output)}")
            
            # Проверяем различные атрибуты результата
            if hasattr(crew_output, 'raw'):
                print(f"   crew_output.raw: {type(crew_output.raw)}")
                if crew_output.raw:
                    print(f"   raw content: {str(crew_output.raw)[:200]}...")
                    
            if hasattr(crew_output, 'json_dict'):
                print(f"   crew_output.json_dict: {crew_output.json_dict}")
                
            if hasattr(crew_output, 'pydantic'):
                print(f"   crew_output.pydantic: {crew_output.pydantic}")
            
            # Пробуем str() conversion
            str_result = str(crew_output)
            print(f"   str() результат: {str_result[:200]}...")
            
            # Тестируем наш метод обработки
            print(f"\n🔍 Тестирование метода _process_crew_output...")
            
            def mock_extract_json(text):
                """Mock функция для извлечения JSON"""
                print(f"     mock_extract_json получил: {text[:100]}...")
                return text
            
            result = refinement_crew._process_crew_output(crew_output, mock_extract_json)
            print(f"   Результат обработки: {type(result)}")
            if result:
                print(f"   Обработанный результат: {result[:200]}...")
                return True
            else:
                print(f"   ❌ Обработка вернула None")
                return False
                
        except asyncio.TimeoutError:
            print("❌ CrewAI превысил лимит времени (60 сек)")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка в тестировании: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        result = asyncio.run(test_crewai_result_processing())
        if result:
            print("\n🎉 ТЕСТ ПРОЙДЕН: Обработка результатов работает!")
        else:
            print("\n💥 ТЕСТ НЕ ПРОЙДЕН: Проблемы с обработкой результатов!")
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n👋 Тест прерван пользователем")
    except Exception as e:
        print(f"\n💥 Критическая ошибка в тесте: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)