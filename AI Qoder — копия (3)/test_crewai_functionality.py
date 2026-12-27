#!/usr/bin/env python3
"""
Тест для проверки работы "Совета Мыслителей" (CrewAI)
Проверяем, работает ли CrewAI или всегда активируются дебаты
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

# Настройка логирования для детального анализа
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_crewai_functionality():
    """Тестируем работу CrewAI "Совета Мыслителей"""
    
    print("🔍 === ТЕСТ ФУНКЦИОНАЛЬНОСТИ CrewAI ===")
    print("Проверяем, работает ли 'Совет Мыслителей' или всегда активируются дебаты\n")
    
    # Инициализация системы
    try:
        CONTEXT.initialize()
        print("✅ Система инициализирована\n")
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        return False
    
    # Тестовый план для улучшения
    test_plan = {
        "title": "Анализ эффективности лечения целиакии",
        "tasks": [
            {
                "id": 1,
                "description": "Исследование методов лечения целиакии",
                "agent": "UniversalAgent",
                "dependencies": []
            },
            {
                "id": 2,
                "description": "Анализ эффективности глютен-свободной диеты",
                "agent": "UniversalAgent", 
                "dependencies": [1]
            }
        ]
    }
    
    test_goal = "Провести комплексный анализ методов лечения целиакии"
    
    print(f"📋 Тестовый план:")
    print(f"   Цель: {test_goal}")
    print(f"   Задач: {len(test_plan['tasks'])}")
    print()
    
    # Тест 1: Создание CrewAI
    print("🔧 Тест 1: Создание объекта PlanRefinementCrew...")
    try:
        refinement_crew = PlanRefinementCrew()
        print("✅ PlanRefinementCrew создан успешно")
    except Exception as e:
        print(f"❌ Ошибка создания PlanRefinementCrew: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Тест 2: Запуск CrewAI
    print("\n🚀 Тест 2: Запуск CrewAI для улучшения плана...")
    try:
        # Засекаем время выполнения
        import time
        start_time = time.time()
        
        # Запускаем CrewAI
        refined_plan_str = await asyncio.to_thread(
            refinement_crew.run,
            json.dumps(test_plan, indent=2, ensure_ascii=False),
            test_goal
        )
        
        execution_time = time.time() - start_time
        print(f"⏱️ Время выполнения CrewAI: {execution_time:.2f} секунд")
        
        # Анализируем результат
        print(f"\n📊 Анализ результата CrewAI:")
        print(f"   Тип результата: {type(refined_plan_str)}")
        
        if refined_plan_str is None:
            print("❌ CrewAI вернул None")
            return False
        elif not refined_plan_str:
            print("❌ CrewAI вернул пустую строку")
            return False
        elif not refined_plan_str.strip():
            print("❌ CrewAI вернул строку только с пробелами")
            return False
        else:
            print(f"✅ CrewAI вернул строку длиной {len(refined_plan_str)} символов")
            print(f"   Первые 200 символов: {refined_plan_str[:200]}...")
        
    except Exception as e:
        print(f"❌ Ошибка выполнения CrewAI: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Тест 3: Валидация JSON результата
    print(f"\n🔍 Тест 3: Проверка валидности JSON...")
    crew_success = False
    
    if refined_plan_str and refined_plan_str.strip():
        try:
            # Пытаемся распарсить JSON
            refined_plan = json.loads(refined_plan_str)
            print("✅ JSON парсится успешно")
            
            # Проверяем структуру
            if "tasks" in refined_plan:
                print(f"✅ Найдено поле 'tasks'")
                tasks = refined_plan.get("tasks", [])
                if len(tasks) > 0:
                    print(f"✅ Найдено {len(tasks)} задач в плане")
                    crew_success = True
                else:
                    print("❌ Массив задач пустой")
            else:
                print("❌ Отсутствует поле 'tasks'")
                
            # Показываем улучшенный план
            print(f"\n📋 Улучшенный план:")
            print(json.dumps(refined_plan, indent=2, ensure_ascii=False))
            
        except json.JSONDecodeError as e:
            print(f"❌ Ошибка парсинга JSON: {e}")
            print(f"   Проблемный текст: {refined_plan_str[:500]}...")
    else:
        print("❌ Пустой или None результат")
    
    # Финальный результат
    print(f"\n🎯 === РЕЗУЛЬТАТ ТЕСТИРОВАНИЯ ===")
    if crew_success:
        print("✅ СОВЕТ МЫСЛИТЕЛЕЙ РАБОТАЕТ КОРРЕКТНО!")
        print("   CrewAI успешно улучшил план и вернул валидный JSON")
        print("   Дебаты НЕ должны активироваться в этом случае")
    else:
        print("❌ СОВЕТ МЫСЛИТЕЛЕЙ НЕ РАБОТАЕТ!")
        print("   CrewAI не смог вернуть валидный улучшенный план")
        print("   В этом случае активируются дебаты как fallback")
        
    return crew_success

if __name__ == "__main__":
    try:
        result = asyncio.run(test_crewai_functionality())
        if result:
            print("\n🎉 ТЕСТ ПРОЙДЕН: CrewAI работает!")
        else:
            print("\n💥 ТЕСТ НЕ ПРОЙДЕН: Проблемы с CrewAI!")
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n👋 Тест прерван пользователем")
    except Exception as e:
        print(f"\n💥 Критическая ошибка в тесте: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)