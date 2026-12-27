"""
Система управления задачами и очередями для оптимизации производительности.
Обеспечивает контролируемое выполнение задач с приоритетами и ограничениями.
"""

import asyncio
import logging
import time
import weakref
from typing import Dict, Any, Optional, Callable, List, Union, Coroutine
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from queue import PriorityQueue
import uuid

logger = logging.getLogger(__name__)

class TaskPriority(IntEnum):
    """Приоритеты задач (меньше число = выше приоритет)"""
    CRITICAL = 1    # Критичные системные задачи
    HIGH = 2        # Пользовательские запросы
    NORMAL = 3      # Обычные операции
    LOW = 4         # Фоновые задачи
    BACKGROUND = 5  # Очистка, статистика

class TaskType(Enum):
    """Типы задач для лучшего управления ресурсами"""
    LLM_CALL = "llm_call"           # Вызовы LLM
    FILE_OPERATION = "file_op"      # Файловые операции
    DATABASE = "database"           # Операции с базой данных
    NETWORK = "network"             # Сетевые запросы
    COMPUTATION = "computation"     # Вычислительные задачи
    MEMORY_OPERATION = "memory_op"  # Операции с памятью

@dataclass
class TaskContext:
    """Контекст выполнения задачи"""
    task_id: str
    task_type: TaskType
    priority: TaskPriority
    created_at: datetime
    timeout: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.task_id:
            self.task_id = str(uuid.uuid4())

@dataclass
class TaskResult:
    """Результат выполнения задачи"""
    task_id: str
    success: bool
    result: Any = None
    error: Optional[Exception] = None
    execution_time: float = 0.0
    retry_count: int = 0
    completed_at: datetime = field(default_factory=datetime.now)

class TaskQueue:
    """Умная очередь задач с приоритетами и ограничениями"""
    
    def __init__(self, max_concurrent_tasks: int = 10):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.completed_tasks: Dict[str, TaskResult] = {}
        self.task_semaphores: Dict[TaskType, asyncio.Semaphore] = {}
        
        # Ограничения по типам задач
        self.type_limits = {
            TaskType.LLM_CALL: 3,        # Максимум 3 одновременных LLM вызова
            TaskType.FILE_OPERATION: 5,  # Максимум 5 файловых операций
            TaskType.DATABASE: 3,        # Максимум 3 операции с БД
            TaskType.NETWORK: 8,         # Максимум 8 сетевых запросов
            TaskType.COMPUTATION: 4,     # Максимум 4 вычислительные задачи
            TaskType.MEMORY_OPERATION: 2 # Максимум 2 операции с памятью
        }
        
        # Создаем семафоры для каждого типа
        for task_type, limit in self.type_limits.items():
            self.task_semaphores[task_type] = asyncio.Semaphore(limit)
        
        # Главный семафор для общего ограничения
        self.main_semaphore = asyncio.Semaphore(max_concurrent_tasks)
        
        # Очередь с приоритетами
        self.priority_queue = asyncio.PriorityQueue()
        self.queue_processor_task = None
        self.is_processing = False
        
        # Статистика
        self.stats = {
            "total_submitted": 0,
            "total_completed": 0,
            "total_failed": 0,
            "avg_execution_time": 0.0,
            "queue_wait_times": []
        }
    
    async def start_processing(self):
        """Запускает обработку очереди"""
        if not self.is_processing:
            self.is_processing = True
            self.queue_processor_task = asyncio.create_task(self._process_queue())
            logger.info("🔄 Обработчик очереди задач запущен")
    
    async def stop_processing(self):
        """Останавливает обработку очереди"""
        self.is_processing = False
        if self.queue_processor_task:
            self.queue_processor_task.cancel()
            try:
                await self.queue_processor_task
            except asyncio.CancelledError:
                pass
        
        # Отменяем все активные задачи
        for task in self.running_tasks.values():
            task.cancel()
        
        logger.info("🔄 Обработчик очереди задач остановлен")
    
    async def submit_task(
        self,
        coro: Coroutine,
        task_type: TaskType,
        priority: TaskPriority = TaskPriority.NORMAL,
        timeout: Optional[float] = None,
        max_retries: int = 3,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Добавляет задачу в очередь
        
        Args:
            coro: Корутина для выполнения
            task_type: Тип задачи
            priority: Приоритет задачи
            timeout: Таймаут выполнения
            max_retries: Максимальное количество повторов
            metadata: Дополнительные метаданные
            
        Returns:
            ID задачи
        """
        context = TaskContext(
            task_id=str(uuid.uuid4()),
            task_type=task_type,
            priority=priority,
            created_at=datetime.now(),
            timeout=timeout,
            max_retries=max_retries,
            metadata=metadata or {}
        )
        
        # Добавляем в очередь с приоритетом
        await self.priority_queue.put((priority.value, context.created_at, context, coro))
        
        self.stats["total_submitted"] += 1
        logger.debug(f"📝 Задача {context.task_id} добавлена в очередь (тип: {task_type.value}, приоритет: {priority.name})")
        
        return context.task_id
    
    async def _process_queue(self):
        """Основной цикл обработки очереди"""
        while self.is_processing:
            try:
                # Ждем задачу из очереди
                priority_value, created_at, context, coro = await self.priority_queue.get()
                
                # Вычисляем время ожидания в очереди
                queue_wait_time = (datetime.now() - created_at).total_seconds()
                self.stats["queue_wait_times"].append(queue_wait_time)
                
                # Ограничиваем историю времён ожидания
                if len(self.stats["queue_wait_times"]) > 1000:
                    self.stats["queue_wait_times"] = self.stats["queue_wait_times"][-500:]
                
                # Запускаем выполнение задачи
                task = asyncio.create_task(self._execute_task(context, coro))
                self.running_tasks[context.task_id] = task
                
                # Помечаем задачу в очереди как обработанную
                self.priority_queue.task_done()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Ошибка в обработчике очереди: {e}")
                await asyncio.sleep(1)
    
    async def _execute_task(self, context: TaskContext, coro: Coroutine) -> TaskResult:
        """Выполняет задачу с ограничениями ресурсов"""
        start_time = time.time()
        
        try:
            # Захватываем ресурсы
            async with self.main_semaphore:
                async with self.task_semaphores[context.task_type]:
                    logger.debug(f"🚀 Запуск задачи {context.task_id}")
                    
                    # Выполняем с таймаутом если указан
                    if context.timeout:
                        result = await asyncio.wait_for(coro, timeout=context.timeout)
                    else:
                        result = await coro
                    
                    # Создаем результат
                    execution_time = time.time() - start_time
                    task_result = TaskResult(
                        task_id=context.task_id,
                        success=True,
                        result=result,
                        execution_time=execution_time,
                        retry_count=context.retry_count
                    )
                    
                    # Обновляем статистику
                    self._update_stats(task_result)
                    
                    logger.debug(f"✅ Задача {context.task_id} выполнена за {execution_time:.3f}s")
                    return task_result
                    
        except asyncio.TimeoutError:
            logger.warning(f"⏱️ Задача {context.task_id} превысила таймаут {context.timeout}s")
            return self._handle_task_failure(context, TimeoutError("Task timeout"), start_time)
            
        except Exception as e:
            logger.error(f"❌ Ошибка в задаче {context.task_id}: {e}")
            return self._handle_task_failure(context, e, start_time)
            
        finally:
            # Удаляем из активных задач
            self.running_tasks.pop(context.task_id, None)
    
    def _handle_task_failure(self, context: TaskContext, error: Exception, start_time: float) -> TaskResult:
        """Обрабатывает неудачное выполнение задачи"""
        execution_time = time.time() - start_time
        
        task_result = TaskResult(
            task_id=context.task_id,
            success=False,
            error=error,
            execution_time=execution_time,
            retry_count=context.retry_count
        )
        
        # Обновляем статистику
        self._update_stats(task_result)
        
        return task_result
    
    def _update_stats(self, result: TaskResult):
        """Обновляет статистику выполнения"""
        if result.success:
            self.stats["total_completed"] += 1
        else:
            self.stats["total_failed"] += 1
        
        # Обновляем среднее время выполнения
        total_tasks = self.stats["total_completed"] + self.stats["total_failed"]
        if total_tasks > 0:
            current_avg = self.stats["avg_execution_time"]
            new_avg = (current_avg * (total_tasks - 1) + result.execution_time) / total_tasks
            self.stats["avg_execution_time"] = new_avg
        
        # Сохраняем результат
        self.completed_tasks[result.task_id] = result
        
        # Ограничиваем размер истории результатов
        if len(self.completed_tasks) > 10000:
            # Удаляем старые результаты
            old_results = sorted(
                self.completed_tasks.items(),
                key=lambda x: x[1].completed_at
            )[:5000]
            
            for task_id, _ in old_results:
                del self.completed_tasks[task_id]
    
    async def wait_for_task(self, task_id: str, timeout: Optional[float] = None) -> TaskResult:
        """Ждет завершения задачи"""
        # Проверяем, не завершена ли уже
        if task_id in self.completed_tasks:
            return self.completed_tasks[task_id]
        
        # Ждем завершения
        start_time = time.time()
        while task_id not in self.completed_tasks:
            if timeout and (time.time() - start_time) > timeout:
                raise asyncio.TimeoutError(f"Timeout waiting for task {task_id}")
            
            await asyncio.sleep(0.1)
        
        return self.completed_tasks[task_id]
    
    def get_task_stats(self) -> Dict[str, Any]:
        """Возвращает статистику задач"""
        running_count = len(self.running_tasks)
        avg_queue_wait = sum(self.stats["queue_wait_times"]) / len(self.stats["queue_wait_times"]) if self.stats["queue_wait_times"] else 0
        
        # Статистика по типам задач
        type_stats = {}
        for task_type in TaskType:
            semaphore = self.task_semaphores[task_type]
            active = self.type_limits[task_type] - semaphore._value
            type_stats[task_type.value] = {
                "active": active,
                "limit": self.type_limits[task_type],
                "utilization": (active / self.type_limits[task_type]) * 100
            }
        
        return {
            "queue_size": self.priority_queue.qsize(),
            "running_tasks": running_count,
            "max_concurrent": self.max_concurrent_tasks,
            "total_submitted": self.stats["total_submitted"],
            "total_completed": self.stats["total_completed"],
            "total_failed": self.stats["total_failed"],
            "success_rate": (self.stats["total_completed"] / max(1, self.stats["total_submitted"])) * 100,
            "avg_execution_time": self.stats["avg_execution_time"],
            "avg_queue_wait_time": avg_queue_wait,
            "type_stats": type_stats
        }
    
    def generate_queue_report(self) -> str:
        """Генерирует отчёт о состоянии очереди"""
        stats = self.get_task_stats()
        
        report = f"""
🔄 === ОТЧЁТ О СОСТОЯНИИ ОЧЕРЕДИ ЗАДАЧ ===

📊 Общая статистика:
   • В очереди: {stats['queue_size']} задач
   • Выполняется: {stats['running_tasks']}/{stats['max_concurrent']}
   • Всего отправлено: {stats['total_submitted']}
   • Завершено успешно: {stats['total_completed']}
   • Завершено с ошибкой: {stats['total_failed']}
   • Успешность: {stats['success_rate']:.1f}%

⏱️ Производительность:
   • Среднее время выполнения: {stats['avg_execution_time']:.3f}s
   • Среднее время ожидания в очереди: {stats['avg_queue_wait_time']:.3f}s

🔧 Использование ресурсов по типам задач:"""
        
        for task_type, type_stat in stats['type_stats'].items():
            utilization = type_stat['utilization']
            active = type_stat['active']
            limit = type_stat['limit']
            
            utilization_icon = "🔴" if utilization > 80 else "🟡" if utilization > 50 else "🟢"
            
            report += f"\n   {utilization_icon} {task_type}: {active}/{limit} ({utilization:.1f}%)"
        
        return report

# Глобальная очередь задач
global_task_queue = TaskQueue(max_concurrent_tasks=15)

async def submit_optimized_task(
    coro: Coroutine,
    task_type: TaskType,
    priority: TaskPriority = TaskPriority.NORMAL,
    **kwargs
) -> str:
    """Удобная функция для отправки задач в очередь"""
    return await global_task_queue.submit_task(coro, task_type, priority, **kwargs)