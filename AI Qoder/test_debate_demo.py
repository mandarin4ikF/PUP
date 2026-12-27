#!/usr/bin/env python3
"""
Демонстрация системы дебатов между AI агентами.
Этот скрипт показывает, как работает система дебатов для улучшения решений.
"""

import asyncio
import logging
import sys
import json
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent))

from src.core.context import CONTEXT
from src.core.debate_system import DebateSystem

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_debate_system():
    """Тестирует систему дебатов с примером улучшения плана."""
    
    print("🎯 === ДЕМОНСТРАЦИЯ СИСТЕМЫ ДЕБАТОВ ===")
    print("Показываем, как AI агенты спорят и улучшают решения\n")
    
    # Инициализация системы
    try:
        CONTEXT.initialize()
        print("✅ Система инициализирована\n")
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        return
    
    # Создаем систему дебатов
    debate_system = DebateSystem()
    print("🤖 Создана система дебатов с тремя агентами:")
    print("   • Advocate (Защитник) - находит плюсы решения")
    print("   • Critic (Критик) - находит проблемы и улучшения") 
    print("   • Moderator (Модератор) - синтезирует лучшее решение\n")
    
    # Пример исходного плана для улучшения
    original_plan = {
        "title": "Умный калькулятор с машинным обучением",
        "description": "Создание продвинутого калькулятора с возможностями ML",
        "tasks": [
            {
                "id": 1,
                "description": "Создать базовый GUI калькулятора",
                "agent": "CodeExpert",
                "dependencies": []
            },
            {
                "id": 2,
                "description": "Добавить функции машинного обучения",
                "agent": "CodeExpert", 
                "dependencies": [1]
            },
            {
                "id": 3,
                "description": "Интегрировать ML с интерфейсом",
                "agent": "CodeExpert",
                "dependencies": [2]
            }
        ]
    }
    
    print("📋 ИСХОДНЫЙ ПЛАН:")
    print(json.dumps(original_plan, indent=2, ensure_ascii=False))
    print("\n" + "="*60 + "\n")
    
    # Запуск дебатов
    print("🎭 НАЧИНАЕМ ДЕБАТЫ...\n")
    
    debate_result = await debate_system.conduct_debate(
        topic="Улучшение плана создания умного калькулятора",
        solution=json.dumps(original_plan, indent=2, ensure_ascii=False),
        context="Цель: создать инновационный калькулятор с возможностями машинного обучения для предсказания пользовательских потребностей"
    )
    
    # Показываем результаты
    if debate_result["success"]:
        print("\n" + "="*60)
        print("🎉 РЕЗУЛЬТАТЫ ДЕБАТОВ:")
        print("="*60 + "\n")
        
        print("🛡️ АРГУМЕНТЫ ЗАЩИТНИКА:")
        print("-" * 40)
        print(debate_result["advocate_arguments"])
        print("\n")
        
        print("⚔️ АРГУМЕНТЫ КРИТИКА:")
        print("-" * 40) 
        print(debate_result["critic_arguments"])
        print("\n")
        
        print("⚖️ ФИНАЛЬНАЯ РЕКОМЕНДАЦИЯ МОДЕРАТОРА:")
        print("-" * 40)
        print(debate_result["final_recommendation"])
        print("\n")
        
        # Сохраняем результаты
        workspace = Path("jarvis_workspace") 
        workspace.mkdir(exist_ok=True)
        session_folder = workspace / "debate_demo"
        session_folder.mkdir(exist_ok=True)
        
        saved_file = debate_system.save_debate_results(debate_result, str(session_folder))
        if saved_file:
            print(f"💾 Результаты сохранены в: {saved_file}")
        
        print("\n🏆 ДЕБАТЫ ЗАВЕРШЕНЫ УСПЕШНО!")
        print("Это пример того, как система улучшает планы через дискуссии агентов.")
        
    else:
        print("❌ Дебаты не удались:")
        print(debate_result.get("error", "Неизвестная ошибка"))
    
    await CONTEXT.close()

if __name__ == "__main__":
    try:
        asyncio.run(test_debate_system())
    except KeyboardInterrupt:
        print("\n👋 Демонстрация прервана пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")