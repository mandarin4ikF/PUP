#!/usr/bin/env python3
"""
Тест новой системы проверки качества ответов
"""

import asyncio
import logging
import sys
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

async def test_quality_check():
    """Тестирует новую систему проверки качества ответов."""
    
    print("🔍 === ДЕМОНСТРАЦИЯ НОВОЙ СИСТЕМЫ ПРОВЕРКИ КАЧЕСТВА ===")
    print("Показываем, как AI агенты проверяют факты, логику и создают улучшенные ответы\n")
    
    # Инициализация системы
    try:
        CONTEXT.initialize()
        print("✅ Система инициализирована\n")
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        return
    
    # Создаем систему проверки качества
    quality_system = DebateSystem()
    print("🤖 Создана система проверки качества с тремя агентами:")
    print("   • Fact Checker (Проверщик фактов) - ищет фактические ошибки")
    print("   • Logic Checker (Проверщик логики) - находит логические проблемы") 
    print("   • Quality Moderator (Модератор качества) - создает исправленную версию\n")
    
    # Тестовые ответы с разными типами ошибок
    test_responses = [
        {
            "topic": "История: Битва при Ватерлоо",
            "domain": "history",
            "response": """
Битва при Ватерлоо произошла в 1816 году, когда Наполеон Бонапарт одержал решающую победу над союзными войсками. 
Эта победа позволила Наполеону вернуться к власти во Франции и продолжить свои завоевания в Европе.
Битва длилась 3 дня, и в ней участвовало более 500 000 солдат с обеих сторон.
"""
        },
        {
            "topic": "Биология: Фотосинтез",
            "domain": "biology", 
            "response": """
Фотосинтез - это процесс, при котором растения поглощают кислород и выделяют углекислый газ.
Этот процесс происходит в корнях растений с помощью хлорофилла.
Таким образом, растения очищают воздух от кислорода и насыщают его углекислым газом.
"""
        },
        {
            "topic": "Программирование: Python",
            "domain": "programming",
            "response": """
Python был создан в 1995 году Гвидо ван Россумом в Microsoft.
Это компилируемый язык программирования, который работает быстрее C++.
Python не поддерживает объектно-ориентированное программирование и используется только для веб-разработки.
"""
        }
    ]
    
    print("📋 ТЕСТИРОВАНИЕ ПРОВЕРКИ КАЧЕСТВА:")
    print("="*60 + "\n")
    
    for i, test_case in enumerate(test_responses, 1):
        print(f"🧪 ТЕСТ {i}: {test_case['topic']}")
        print(f"📍 Область: {test_case['domain']}")
        print("\n📝 ИСХОДНЫЙ ОТВЕТ (с ошибками):")
        print("-" * 40)
        print(test_case['response'])
        print("\n" + "="*60 + "\n")
        
        print("🔍 НАЧИНАЕМ ПРОВЕРКУ КАЧЕСТВА...\n")
        
        # Запуск проверки качества
        quality_result = await quality_system.check_response_quality(
            response=test_case['response'],
            topic=test_case['topic'],
            domain=test_case['domain']
        )
        
        # Показываем результаты
        if quality_result["success"]:
            print("🎉 РЕЗУЛЬТАТЫ ПРОВЕРКИ КАЧЕСТВА:")
            print("="*60 + "\n")
            
            print("🔍 НАЙДЕННЫЕ ФАКТИЧЕСКИЕ ОШИБКИ:")
            print("-" * 40)
            print(quality_result["fact_check_issues"])
            print("\n")
            
            print("🧠 ЛОГИЧЕСКИЕ ПРОБЛЕМЫ:")
            print("-" * 40) 
            print(quality_result["logic_check_issues"])
            print("\n")
            
            print("✅ ИСПРАВЛЕННАЯ ВЕРСИЯ:")
            print("-" * 40)
            print(quality_result["improved_response"])
            print("\n")
            
            # Сохраняем результаты
            workspace = Path("jarvis_workspace") 
            workspace.mkdir(exist_ok=True)
            session_folder = workspace / "quality_check_demo"
            session_folder.mkdir(exist_ok=True)
            
            saved_file = quality_system.save_quality_check_results(quality_result, str(session_folder))
            if saved_file:
                print(f"💾 Результаты сохранены в: {saved_file}")
            
        else:
            print("❌ Проверка качества не удалась:")
            print(quality_result.get("error", "Неизвестная ошибка"))
        
        print("\n" + "="*80 + "\n")
        
        if i < len(test_responses):
            print("Переходим к следующему тесту...\n")
    
    print("🏆 ВСЕ ТЕСТЫ ПРОВЕРКИ КАЧЕСТВА ЗАВЕРШЕНЫ!")
    print("\n📊 ИТОГИ:")
    print("✅ Система успешно проверяет факты, логику и полноту")
    print("✅ Создает исправленные версии ответов") 
    print("✅ Сохраняет подробные отчеты о проверке")
    print("\n💡 Теперь дебаты = проверка качества ответа!")
    
    await CONTEXT.close()

if __name__ == "__main__":
    try:
        asyncio.run(test_quality_check())
    except KeyboardInterrupt:
        print("\n👋 Демонстрация прервана пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")