#!/usr/bin/env python3
"""
Тест системы метрик качества
"""

import asyncio
import logging
import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent))

from src.core.metrics import QualityMetrics

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_metrics_system():
    """Тестирует систему метрик"""
    
    print("📊 === ТЕСТ СИСТЕМЫ МЕТРИК КАЧЕСТВА ===")
    
    try:
        # Создаем экземпляр метрик
        metrics = QualityMetrics("test_metrics")
        
        # Начинаем сессию
        session_id = "test_session_001"
        metrics.start_session(session_id)
        print(f"✅ Сессия начата: {session_id}")
        
        # Имитируем выполнение нескольких задач
        tasks = [
            {"id": "task_1", "desc": "Создать калькулятор", "domain": "code", "agent": "CodeExpert", "success": True, "response": "Калькулятор создан успешно с использованием tkinter"},
            {"id": "task_2", "desc": "Объяснить фотосинтез", "domain": "biology", "agent": "BiologyExpert", "success": True, "response": "Фотосинтез - это процесс превращения углекислого газа и воды в глюкозу"},
            {"id": "task_3", "desc": "Написать стихотворение", "domain": "poetry", "agent": "PoetryAgent", "success": True, "response": "Весна приходит тихо, неспешно, принося с собой надежду и обновление"},
            {"id": "task_4", "desc": "Ошибочная задача", "domain": "general", "agent": "GeneralAgent", "success": False, "response": "", "error": "Не удалось выполнить задачу"},
        ]
        
        print("\\n🔄 Симуляция выполнения задач:")
        
        import time
        
        for task in tasks:
            # Начинаем измерение
            context = metrics.start_task_measurement(
                task["id"], task["desc"], task["domain"], task["agent"]
            )
            
            # Имитируем работу
            time.sleep(0.1)  # Имитация времени выполнения
            
            # Заканчиваем измерение
            task_metrics = metrics.end_task_measurement(
                context, 
                task["success"], 
                task["response"],
                task.get("error")
            )
            
            status = "✅" if task["success"] else "❌"
            print(f"{status} {task['desc']} - {task_metrics.execution_time:.3f}с")
        
        # Завершаем сессию
        session_metrics = metrics.end_session()
        
        print("\\n📋 === ИТОГОВЫЕ МЕТРИКИ ===")
        print(f"🎯 Сессия: {session_metrics.session_id}")
        print(f"⏱️ Длительность: {session_metrics.session_duration:.2f}с")
        print(f"📊 Всего задач: {session_metrics.total_tasks}")
        print(f"✅ Успешных: {session_metrics.successful_tasks}")
        print(f"❌ Неудачных: {session_metrics.failed_tasks}")
        print(f"🎯 Успешность: {session_metrics.success_rate:.1f}%")
        print(f"⚡ Среднее время: {session_metrics.avg_execution_time:.3f}с")
        print(f"📝 Слов в секунду: {session_metrics.avg_words_per_second:.1f}")
        print(f"🎨 Домены: {', '.join(session_metrics.domains_used)}")
        
        # Тестируем статистику по доменам
        print("\\n🔍 === СТАТИСТИКА ПО ДОМЕНАМ ===")
        for domain in session_metrics.domains_used:
            domain_stats = metrics.get_domain_performance(domain)
            print(f"• {domain}: {domain_stats['avg_time']:.3f}с среднее, {domain_stats['total_tasks']} задач")
        
        # Тестируем статистику по агентам
        print("\\n🤖 === СТАТИСТИКА ПО АГЕНТАМ ===")
        agents = list(set(task["agent"] for task in tasks))
        for agent in agents:
            agent_stats = metrics.get_agent_performance(agent)
            print(f"• {agent}: {agent_stats['success_rate']:.1f}% успех, {agent_stats['total_tasks']} задач")
        
        # Генерируем отчет
        print("\\n" + metrics.generate_performance_report())
        
        print("\\n🎉 Тест системы метрик завершен успешно!")
        
    except Exception as e:
        print(f"❌ Ошибка теста метрик: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_metrics_system()