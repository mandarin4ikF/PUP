"""
Система метрик качества для AI 3 проекта.
Измеряет производительность, качество результатов и успешность выполнения задач.
"""

import time
import logging
import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
from collections import defaultdict
import statistics

logger = logging.getLogger(__name__)

@dataclass
class TaskMetrics:
    """Метрики для отдельной задачи"""
    task_id: str
    description: str
    domain: str
    agent_type: str
    start_time: float
    end_time: float
    success: bool
    error_message: Optional[str] = None
    response_length: int = 0
    classification_accuracy: bool = True
    
    @property
    def execution_time(self) -> float:
        """Время выполнения в секундах"""
        return self.end_time - self.start_time
    
    @property
    def words_per_second(self) -> float:
        """Скорость генерации (слов в секунду)"""
        if self.execution_time <= 0:
            return 0
        # Приблизительно 5 символов на слово
        words = self.response_length / 5
        return words / self.execution_time

@dataclass
class SessionMetrics:
    """Метрики для всей сессии"""
    session_id: str
    start_time: float
    end_time: float
    total_tasks: int
    successful_tasks: int
    failed_tasks: int
    total_response_length: int
    domains_used: List[str]
    avg_execution_time: float
    avg_words_per_second: float
    classification_accuracy: float
    
    @property
    def success_rate(self) -> float:
        """Процент успешных задач"""
        if self.total_tasks == 0:
            return 0
        return (self.successful_tasks / self.total_tasks) * 100
    
    @property
    def session_duration(self) -> float:
        """Общая продолжительность сессии"""
        return self.end_time - self.start_time

class QualityMetrics:
    """Система измерения качества и производительности"""
    
    def __init__(self, metrics_dir: str = "metrics"):
        self.metrics_dir = Path(metrics_dir)
        self.metrics_dir.mkdir(exist_ok=True)
        
        self.current_session_id: Optional[str] = None
        self.session_start_time: Optional[float] = None
        self.task_metrics: List[TaskMetrics] = []
        
        # Накопленная статистика
        self.domain_stats = defaultdict(list)  # domain -> [execution_times]
        self.agent_stats = defaultdict(list)   # agent_type -> [success_rates]
        
        logger.info(f"QualityMetrics инициализирован. Папка: {self.metrics_dir}")
    
    def start_session(self, session_id: str):
        """Начинает новую сессию измерений"""
        self.current_session_id = session_id
        self.session_start_time = time.time()
        self.task_metrics = []
        logger.info(f"🎯 Начата сессия метрик: {session_id}")
    
    def start_task_measurement(self, task_id: str, description: str, domain: str, agent_type: str) -> Dict[str, Any]:
        """Начинает измерение задачи и возвращает контекст"""
        return {
            "task_id": task_id,
            "description": description,
            "domain": domain,
            "agent_type": agent_type,
            "start_time": time.time()
        }
    
    def end_task_measurement(self, task_context: Dict[str, Any], success: bool, 
                           response: str = "", error_message: Optional[str] = None,
                           expected_domain: Optional[str] = None):
        """Заканчивает измерение задачи"""
        end_time = time.time()
        
        # Проверяем точность классификации
        classification_accuracy = True
        if expected_domain:
            classification_accuracy = task_context["domain"] == expected_domain
        
        metrics = TaskMetrics(
            task_id=task_context["task_id"],
            description=task_context["description"],
            domain=task_context["domain"],
            agent_type=task_context["agent_type"],
            start_time=task_context["start_time"],
            end_time=end_time,
            success=success,
            error_message=error_message,
            response_length=len(response),
            classification_accuracy=classification_accuracy
        )
        
        self.task_metrics.append(metrics)
        
        # Обновляем накопленную статистику
        self.domain_stats[metrics.domain].append(metrics.execution_time)
        self.agent_stats[metrics.agent_type].append(1.0 if success else 0.0)
        
        logger.info(f"📊 Задача {metrics.task_id}: {metrics.execution_time:.2f}с, "
                   f"{'✅' if success else '❌'}, {metrics.response_length} символов")
        
        return metrics
    
    def end_session(self) -> SessionMetrics:
        """Заканчивает сессию и возвращает итоговые метрики"""
        if not self.current_session_id or not self.session_start_time:
            raise ValueError("Сессия не была начата")
        
        end_time = time.time()
        
        # Вычисляем итоговую статистику
        total_tasks = len(self.task_metrics)
        successful_tasks = sum(1 for m in self.task_metrics if m.success)
        failed_tasks = total_tasks - successful_tasks
        total_response_length = sum(m.response_length for m in self.task_metrics)
        domains_used = list(set(m.domain for m in self.task_metrics))
        
        execution_times = [m.execution_time for m in self.task_metrics]
        avg_execution_time = statistics.mean(execution_times) if execution_times else 0
        
        wps_values = [m.words_per_second for m in self.task_metrics if m.words_per_second > 0]
        avg_words_per_second = statistics.mean(wps_values) if wps_values else 0
        
        classification_accuracies = [1.0 if m.classification_accuracy else 0.0 for m in self.task_metrics]
        classification_accuracy = statistics.mean(classification_accuracies) * 100 if classification_accuracies else 0
        
        session_metrics = SessionMetrics(
            session_id=self.current_session_id,
            start_time=self.session_start_time,
            end_time=end_time,
            total_tasks=total_tasks,
            successful_tasks=successful_tasks,
            failed_tasks=failed_tasks,
            total_response_length=total_response_length,
            domains_used=domains_used,
            avg_execution_time=avg_execution_time,
            avg_words_per_second=avg_words_per_second,
            classification_accuracy=classification_accuracy
        )
        
        # Сохраняем метрики
        self._save_session_metrics(session_metrics)
        
        logger.info(f"🏁 Сессия завершена: {session_metrics.success_rate:.1f}% успех, "
                   f"{session_metrics.avg_execution_time:.2f}с средн. время")
        
        return session_metrics
    
    def _save_session_metrics(self, session_metrics: SessionMetrics):
        """Сохраняет метрики сессии в файл"""
        try:
            filename = f"session_{session_metrics.session_id}_{int(session_metrics.start_time)}.json"
            filepath = self.metrics_dir / filename
            
            # Сохраняем основные метрики сессии
            session_data = {
                "session_metrics": asdict(session_metrics),
                "task_metrics": [asdict(m) for m in self.task_metrics]
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"💾 Метрики сохранены: {filepath}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения метрик: {e}")
    
    def get_domain_performance(self, domain: str) -> Dict[str, float]:
        """Возвращает статистику производительности для домена"""
        if domain not in self.domain_stats:
            return {"avg_time": 0, "min_time": 0, "max_time": 0, "total_tasks": 0}
        
        times = self.domain_stats[domain]
        return {
            "avg_time": statistics.mean(times),
            "min_time": min(times),
            "max_time": max(times),
            "total_tasks": len(times)
        }
    
    def get_agent_performance(self, agent_type: str) -> Dict[str, float]:
        """Возвращает статистику производительности для типа агента"""
        if agent_type not in self.agent_stats:
            return {"success_rate": 0, "total_tasks": 0}
        
        successes = self.agent_stats[agent_type]
        return {
            "success_rate": statistics.mean(successes) * 100,
            "total_tasks": len(successes)
        }
    
    def generate_performance_report(self) -> str:
        """Генерирует отчет о производительности системы"""
        report = ["🏆 === ОТЧЕТ О ПРОИЗВОДИТЕЛЬНОСТИ СИСТЕМЫ ===\\n"]
        
        # Статистика по доменам
        if self.domain_stats:
            report.append("📊 ПРОИЗВОДИТЕЛЬНОСТЬ ПО ДОМЕНАМ:")
            for domain, times in self.domain_stats.items():
                if times:
                    avg_time = statistics.mean(times)
                    report.append(f"  • {domain}: {avg_time:.2f}с среднее время, {len(times)} задач")
        
        # Статистика по агентам
        if self.agent_stats:
            report.append("\\n🤖 ПРОИЗВОДИТЕЛЬНОСТЬ ПО АГЕНТАМ:")
            for agent_type, successes in self.agent_stats.items():
                if successes:
                    success_rate = statistics.mean(successes) * 100
                    report.append(f"  • {agent_type}: {success_rate:.1f}% успех, {len(successes)} задач")
        
        return "\\n".join(report)

# Глобальный экземпляр для использования во всей системе
global_metrics = QualityMetrics()

def measure_task(task_id: str, description: str, domain: str, agent_type: str):
    """Декоратор для измерения производительности задач"""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            context = global_metrics.start_task_measurement(task_id, description, domain, agent_type)
            try:
                result = await func(*args, **kwargs)
                success = result.get('success', True) if isinstance(result, dict) else True
                response = result.get('response', '') if isinstance(result, dict) else str(result)
                global_metrics.end_task_measurement(context, success, response)
                return result
            except Exception as e:
                global_metrics.end_task_measurement(context, False, error_message=str(e))
                raise
        
        def sync_wrapper(*args, **kwargs):
            context = global_metrics.start_task_measurement(task_id, description, domain, agent_type)
            try:
                result = func(*args, **kwargs)
                success = result.get('success', True) if isinstance(result, dict) else True
                response = result.get('response', '') if isinstance(result, dict) else str(result)
                global_metrics.end_task_measurement(context, success, response)
                return result
            except Exception as e:
                global_metrics.end_task_measurement(context, False, error_message=str(e))
                raise
        
        return async_wrapper if hasattr(func, '__code__') and 'async' in str(func) else sync_wrapper
    return decorator