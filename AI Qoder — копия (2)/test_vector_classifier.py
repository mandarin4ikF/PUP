#!/usr/bin/env python3
"""
Тест векторной классификации системы Jarvis AI
"""
import asyncio
import sys
from pathlib import Path

# Добавляем корневую папку в sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.vector_classifier import ReliableVectorClassifier
from src.core.context import CONTEXT

async def test_vector_classification():
    """Тестирует векторную классификацию"""
    print("🚀 Тестирование векторной классификации")
    print("=" * 50)
    
    # Инициализируем контекст
    try:
        CONTEXT.initialize()
        print("✅ Контекст инициализирован")
    except Exception as e:
        print(f"⚠️ Не удалось инициализировать контекст: {e}")
        print("   Тестируем только векторную классификацию без LLM fallback")
    
    # Создаем классификатор
    classifier = ReliableVectorClassifier()
    
    # Тестовые запросы на разных языках
    test_queries = [
        # Программирование
        ("Создай калькулятор на Python", "code"),
        ("Write a web application", "code"),
        ("Напиши функцию для сортировки", "code"),
        
        # Медицина
        ("Что такое пневмония?", "medicine"),
        ("How to treat hypertension?", "medicine"),
        ("Симптомы гриппа", "medicine"),
        
        # Биология
        ("Что такое фотосинтез?", "biology"),
        ("Explain DNA replication", "biology"),
        ("Процесс митоза", "biology"),
        
        # Поэзия
        ("Напиши стих про осень", "poetry"),
        ("Write a poem about love", "poetry"),
        ("Сочини балладу", "poetry"),
        
        # Общие
        ("Привет, как дела?", "general"),
        ("What is the weather today?", "general"),
        ("Расскажи анекдот", "general")
    ]
    
    print(f"🧪 Тестируем {len(test_queries)} запросов...")
    print()
    
    correct_predictions = 0
    total_tests = len(test_queries)
    
    for i, (query, expected_domain) in enumerate(test_queries, 1):
        print(f"📝 Тест {i}/{total_tests}: '{query[:50]}{'...' if len(query) > 50 else ''}'")
        
        try:
            # Классификация
            result = await classifier.classify_async(query)
            
            # Проверка результата
            is_correct = result.domain == expected_domain
            if is_correct:
                correct_predictions += 1
                status = "✅"
            else:
                status = "❌"
            
            print(f"   {status} Ожидали: {expected_domain}, Получили: {result.domain}")
            print(f"      Confidence: {result.confidence:.3f}, Method: {result.method}")
            print(f"      Reasoning: {result.reasoning}")
            print()
            
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
            print()
    
    # Результаты
    accuracy = (correct_predictions / total_tests) * 100
    print("=" * 50)
    print(f"📊 РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ:")
    print(f"   ✅ Правильно классифицировано: {correct_predictions}/{total_tests}")
    print(f"   📈 Точность: {accuracy:.1f}%")
    
    if accuracy >= 80:
        print(f"   🎉 ОТЛИЧНО! Система показывает высокую точность")
    elif accuracy >= 60:
        print(f"   👍 ХОРОШО! Система работает удовлетворительно")
    else:
        print(f"   ⚠️ ТРЕБУЕТ УЛУЧШЕНИЯ: Низкая точность классификации")
    
    return accuracy >= 60

async def test_multilingual_support():
    """Тестирует поддержку многоязычности"""
    print("\n🌍 Тестирование многоязычной поддержки:")
    print("-" * 40)
    
    classifier = ReliableVectorClassifier()
    
    multilingual_tests = [
        ("Создай Python скрипт", "code", "русский"),
        ("Create Python script", "code", "английский"),
        ("Лечение гипертонии", "medicine", "русский"),
        ("Treatment of hypertension", "medicine", "английский"),
        ("Стихи о природе", "poetry", "русский"),
        ("Nature poetry", "poetry", "английский")
    ]
    
    for query, expected, language in multilingual_tests:
        result = await classifier.classify_async(query)
        status = "✅" if result.domain == expected else "❌"
        print(f"   {status} {language}: '{query}' → {result.domain} (conf: {result.confidence:.3f})")
    
    return True

async def cleanup():
    """Очищаем ресурсы"""
    try:
        await CONTEXT.close()
    except:
        pass  # Игнорируем ошибки закрытия

if __name__ == "__main__":
    asyncio.run(test_vector_classification())
    asyncio.run(test_multilingual_support())
    asyncio.run(cleanup())