#!/usr/bin/env python3
"""
Тест системы координации агентов через shared context
"""
import asyncio
import sys
import os
from pathlib import Path

# Добавляем корневую папку в sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.agents import coordination_bus, CoordinationMessage
from datetime import datetime

async def test_agent_coordination():
    """Тестирует систему координации агентов"""
    print("🚀 Тестирование системы координации агентов через shared context")
    print("=" * 70)
    
    # 1. Регистрируем агентов
    print("\n1. 📝 Регистрация агентов в системе координации:")
    coordination_bus.register_agent("CodeGenerator-1", ["code_generation", "python"], "code_generator")
    coordination_bus.register_agent("CodeReviewer-1", ["code_review", "static_analysis"], "code_reviewer")
    coordination_bus.register_agent("UniversalAgent-1", ["universal", "delegation"], "universal")
    
    # 2. Тестируем shared context
    print("\n2. 🔄 Тестирование разделяемого контекста:")
    coordination_bus.update_shared_context("project_name", "Test AI Project", "CodeGenerator-1")
    coordination_bus.update_shared_context("generated_code", "def hello(): return 'Hello World'", "CodeGenerator-1")
    coordination_bus.update_shared_context("code_quality", "excellent", "CodeReviewer-1")
    
    shared_context = coordination_bus.get_shared_context()
    print(f"   📦 Shared context keys: {list(shared_context.keys())}")
    print(f"   📦 Project name: {shared_context['project_name']}")
    print(f"   📦 Generated code: {shared_context['generated_code']}")
    print(f"   📦 Code quality: {shared_context['code_quality']}")
    
    # 3. Тестируем message passing
    print("\n3. 📨 Тестирование системы сообщений:")
    # CodeGenerator уведомляет о завершении генерации
    completion_msg = CoordinationMessage(
        id="test_msg_1",
        sender_agent="CodeGenerator-1",
        recipient_agent=None,  # broadcast
        message_type="notification",
        content={
            "task_completed": "generate_code",
            "result_type": "code",
            "available_for_review": True
        },
        timestamp=datetime.now().isoformat()
    )
    coordination_bus.send_message(completion_msg)
    
    # CodeReviewer запрашивает помощь
    request_msg = CoordinationMessage(
        id="test_msg_2",
        sender_agent="CodeReviewer-1",
        recipient_agent="CodeGenerator-1",
        message_type="request",
        content={
            "capability": "code_generation",
            "task": "Need more code to review"
        },
        timestamp=datetime.now().isoformat(),
        requires_response=True
    )
    coordination_bus.send_message(request_msg)
    
    # 4. Тестируем получение сообщений
    print("\n4. 📬 Получение сообщений:")
    universal_messages = coordination_bus.get_messages_for_agent("UniversalAgent-1")
    reviewer_messages = coordination_bus.get_messages_for_agent("CodeReviewer-1")
    generator_messages = coordination_bus.get_messages_for_agent("CodeGenerator-1")
    
    print(f"   📬 UniversalAgent получил: {len(universal_messages)} сообщений")
    print(f"   📬 CodeReviewer получил: {len(reviewer_messages)} сообщений")  
    print(f"   📬 CodeGenerator получил: {len(generator_messages)} сообщений")
    
    for msg in universal_messages:
        print(f"      • {msg.sender_agent} → {msg.recipient_agent or 'ALL'}: {msg.message_type}")
        
    # 5. Тестируем capability requests
    print("\n5. 🔍 Тестирование запросов возможностей:")
    suitable_agent = coordination_bus.request_capability("UniversalAgent-1", "code_review", "Review my code")
    print(f"   🎯 Найден агент для code_review: {suitable_agent}")
    
    # 6. Показываем coordination summary
    print("\n6. 📊 Сводка координации:")
    summary = coordination_bus.get_coordination_summary()
    print(f"   👥 Активных агентов: {summary['active_agents']}")
    print(f"   📨 Ожидающих сообщений: {summary['pending_messages']}")
    print(f"   📜 Всего обработано сообщений: {summary['total_messages_processed']}")
    print(f"   🔑 Ключи shared context: {summary['shared_context_keys']}")
    
    # 7. Детали агентов
    print("\n7. 🤖 Детали зарегистрированных агентов:")
    for agent_id, details in summary['agents_details'].items():
        print(f"   🤖 {agent_id}:")
        print(f"      Type: {details['type']}")
        print(f"      Capabilities: {details['capabilities']}")
        print(f"      Status: {details['status']}")
        print(f"      Last activity: {details['last_activity'][:19]}")
    
    print("\n✅ Тестирование координации завершено успешно!")
    return True

if __name__ == "__main__":
    asyncio.run(test_agent_coordination())