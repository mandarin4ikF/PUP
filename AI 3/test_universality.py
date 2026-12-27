#!/usr/bin/env python3
"""
Тест универсальности системы агентов
"""

import asyncio
import logging
import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent))

from src.core.agents import MasterOrchestrator
from src.core.context import CONTEXT

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_universality():
    """Тестирует универсальность системы агентов"""
    
    print("🌟 === ТЕСТ УНИВЕРСАЛЬНОСТИ СИСТЕМЫ АГЕНТОВ ===")
    
    try:
        # Инициализация
        print("🔧 Инициализация системы...")
        CONTEXT.initialize()
        master = MasterOrchestrator()
        print(f"✅ Система инициализирована с {len(master.domain_agents)} агентами")
        
        # Тестовые запросы для разных доменов
        test_requests = [
            # Программирование
            ("Создай простой калькулятор на Python", "code"),
            ("Разработай telegram бота", "code"),
            ("Напиши веб-приложение с ML", "code"),
            
            # Науки
            ("Объясни фотосинтез у растений", "biology"),
            ("Что такое химическая реакция горения", "chemistry"), 
            ("Объясни квантовую механику", "physics"),
            ("Опиши строение атома", "physics"),
            
            # История
            ("Расскажи о Второй мировой войне", "history"),
            ("Древние цивилизации Египта", "history"),
            
            # Медицина
            ("Симптомы простуды и лечение", "medicine"),
            ("Как работает иммунная система", "medicine"),
            
            # Творчество
            ("Напиши стихотворение о весне", "poetry"),
            ("Создай рассказ о космосе", "poetry"),
            
            # Природа
            ("Экосистема тропических лесов", "nature"),
            ("Влияние климата на животных", "nature"),
            
            # Техника
            ("Принципы работы двигателя", "engineering"),
            ("Как работают роботы", "robotics"),
        ]
        
        print("\\n🔍 Тестирование классификации:")
        correct_classifications = 0
        
        for request, expected_domain in test_requests:
            classified_domain = await master.classify_request(request)
            is_correct = classified_domain == expected_domain
            
            status = "✅" if is_correct else "❌"
            print(f"{status} '{request}' -> {classified_domain} (ожидали: {expected_domain})")
            
            if is_correct:
                correct_classifications += 1
        
        accuracy = (correct_classifications / len(test_requests)) * 100
        print(f"\\n📊 Точность классификации: {accuracy:.1f}% ({correct_classifications}/{len(test_requests)})")
        
        print(f"\\n🎉 Тест универсальности завершен!")
        print(f"💡 Система поддерживает {len(master.domain_agents)} доменов экспертизы")
        print(f"🔗 Синонимов для улучшенной классификации: {len(master.domain_synonyms)}")
        
    except Exception as e:
        print(f"❌ Ошибка теста универсальности: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await CONTEXT.close()

if __name__ == "__main__":
    asyncio.run(test_universality())