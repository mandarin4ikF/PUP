"""
Система управления очередью задач.
Обеспечивает параллельную обработку задач с ограничением ресурсов.
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional, Callable, Awaitable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid

logger = logging.getLogger(__name__)

class TaskStatus(Enum):
    """Статусы задач"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskPriority(Enum):
    """Приоритеты задач"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class Task:
    """Задача для выполнения"""
    id: str
    name: str
    func: Callable[..., Awaitable[Any]]
    args: tuple = field(default_factory=tuple)
    kwargs: dict = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: TaskStatus = TaskStatus.PENDING
    result: Any = None
    error: Optional[Exception] = None
    retry_count: int = 0
    max_retries: int = 0

@dataclass
class QueueStats:
    """Статистика очереди"""
    total_tasks: int = 0
    pending_tasks: int = 0
    running_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    cancelled_tasks: int = 0
    average_execution_time: float = 0.0

class TaskQueue:
    """Система управления очередью задач"""
    
    def __init__(self, max_concurrent_tasks: int = 3, max_queue_size: int = 100):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.max_queue_size = max_queue_size
        
        # Основная очередь задач (приоритетная)
        self.task_queue: asyncio.PriorityQueue = asyncio.PriorityQueue(maxsize=max_queue_size)
        self.running_tasks: Dict[str, Task] = {}
        self.completed_tasks: Dict[str, Task] = {}
        
        # Семафор для ограничения количества одновременных задач
        self.semaphore = asyncio.Semaphore(max_concurrent_tasks)
        
        # Управление жизненным циклом
        self.is_processing = False
        self.worker_tasks: List[asyncio.Task] = []
        
        logger.info(f"TaskQueue инициализирована: {max_concurrent_tasks} одновременных задач")
    
    async def add_task(
        self, 
        func: Callable[..., Awaitable[Any]], 
        *args, 
        name: str = None,
        priority: TaskPriority = TaskPriority.NORMAL,
        max_retries: int = 0,
        **kwargs
    ) -> str:
        """Добавляет задачу в очередь"""
        
        task_id = str(uuid.uuid4())
        task_name = name or f"Task-{task_id[:8]}"
        
        task = Task(
            id=task_id,
            name=task_name,
            func=func,
            args=args,
            kwargs=kwargs,
            priority=priority,
            max_retries=max_retries
        )
        
        try:
            # Добавляем в приоритетную очередь (меньшее число = выше приоритет)
            priority_value = -priority.value  # Инвертируем для правильной сортировки
            await self.task_queue.put((priority_value, datetime.now(), task))
            logger.info(f"Задача добавлена в очередь: {task_name} (ID: {task_id})")
            return task_id
        except asyncio.QueueFull:
            logger.error(f"Очередь заполнена! Не удалось добавить задачу: {task_name}")
            raise RuntimeError("Очередь задач переполнена")
    
    async def start_processing(self):
        """Запускает обработку очереди задач"""
        if self.is_processing:
            logger.warning("Обработка очереди уже запущена")
            return
        
        self.is_processing = True
        logger.info("Запуск обработки очереди задач...")
        
        # Создаем worker-ы для обработки задач
        for i in range(self.max_concurrent_tasks):
            worker_task = asyncio.create_task(self._worker(f"Worker-{i+1}"))
            self.worker_tasks.append(worker_task)
        
        logger.info(f"Запущено {len(self.worker_tasks)} обработчиков задач")
    
    async def stop_processing(self):
        """Останавливает обработку очереди задач"""
        if not self.is_processing:
            return
        
        logger.info("Остановка обработки очереди задач...")
        self.is_processing = False
        
        # Отменяем все worker-ы
        for worker_task in self.worker_tasks:
            worker_task.cancel()
        
        # Ждем завершения всех worker-ов
        if self.worker_tasks:
            await asyncio.gather(*self.worker_tasks, return_exceptions=True)
        
        self.worker_tasks.clear()
        logger.info("Обработка очереди остановлена")
    
    async def _worker(self, worker_name: str):
        """Worker для обработки задач из очереди"""
        logger.debug(f"{worker_name} запущен")
        
        try:
            while self.is_processing:
                try:
                    # Получаем задачу из очереди с таймаутом
                    priority, created_time, task = await asyncio.wait_for(
                        self.task_queue.get(), timeout=1.0
                    )
                    
                    # Выполняем задачу
                    await self._execute_task(task, worker_name)
                    
                except asyncio.TimeoutError:
                    # Таймаут получения задачи - это нормально, продолжаем
                    continue
                except Exception as e:
                    logger.error(f"Ошибка в {worker_name}: {e}")
                    
        except asyncio.CancelledError:
            logger.debug(f"{worker_name} отменен")
        except Exception as e:
            logger.error(f"Критическая ошибка в {worker_name}: {e}")
    
    async def _execute_task(self, task: Task, worker_name: str):
        """Выполняет отдельную задачу"""
        async with self.semaphore:
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.now()
            self.running_tasks[task.id] = task
            
            logger.info(f"{worker_name} выполняет задачу: {task.name}")
            
            try:
                # Выполняем функцию задачи
                result = await task.func(*task.args, **task.kwargs)
                
                # Успешное завершение
                task.result = result
                task.status = TaskStatus.COMPLETED
                task.completed_at = datetime.now()
                
                logger.info(f"Задача выполнена успешно: {task.name}")
                
            except Exception as e:
                logger.error(f"Ошибка выполнения задачи {task.name}: {e}")
                task.error = e
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.now()
                
                # Пробуем повторить задачу если есть попытки
                if task.retry_count < task.max_retries:
                    task.retry_count += 1
                    task.status = TaskStatus.PENDING
                    task.started_at = None
                    task.completed_at = None
                    
                    # Возвращаем задачу в очередь
                    priority_value = -task.priority.value
                    await self.task_queue.put((priority_value, datetime.now(), task))
                    logger.info(f"Задача возвращена в очередь для повтора: {task.name} (попытка {task.retry_count}/{task.max_retries})")
                    
                    # Убираем из running_tasks
                    if task.id in self.running_tasks:
                        del self.running_tasks[task.id]
                    return
            
            finally:
                # Перемещаем задачу в completed_tasks
                if task.id in self.running_tasks:
                    del self.running_tasks[task.id]
                self.completed_tasks[task.id] = task
    
    def get_task_status(self, task_id: str) -> Optional[TaskStatus]:
        """Возвращает статус задачи"""
        # Проверяем в выполняющихся задачах
        if task_id in self.running_tasks:
            return self.running_tasks[task_id].status
        
        # Проверяем в завершенных задачах
        if task_id in self.completed_tasks:
            return self.completed_tasks[task_id].status
        
        return None
    
    def get_task_result(self, task_id: str) -> Any:
        """Возвращает результат выполнения задачи"""
        if task_id in self.completed_tasks:
            task = self.completed_tasks[task_id]
            if task.status == TaskStatus.COMPLETED:
                return task.result
            elif task.status == TaskStatus.FAILED:
                raise task.error
        
        return None
    
    def get_queue_stats(self) -> QueueStats:
        """Возвращает статистику очереди"""
        completed_tasks = [t for t in self.completed_tasks.values() if t.status == TaskStatus.COMPLETED]
        failed_tasks = [t for t in self.completed_tasks.values() if t.status == TaskStatus.FAILED]
        cancelled_tasks = [t for t in self.completed_tasks.values() if t.status == TaskStatus.CANCELLED]
        
        # Вычисляем среднее время выполнения
        avg_execution_time = 0.0
        if completed_tasks:
            execution_times = []
            for task in completed_tasks:
                if task.started_at and task.completed_at:
                    execution_time = (task.completed_at - task.started_at).total_seconds()
                    execution_times.append(execution_time)
            
            if execution_times:
                avg_execution_time = sum(execution_times) / len(execution_times)
        
        return QueueStats(
            total_tasks=len(self.completed_tasks) + len(self.running_tasks) + self.task_queue.qsize(),
            pending_tasks=self.task_queue.qsize(),
            running_tasks=len(self.running_tasks),
            completed_tasks=len(completed_tasks),
            failed_tasks=len(failed_tasks),
            cancelled_tasks=len(cancelled_tasks),
            average_execution_time=avg_execution_time
        )
    
    def get_status_report(self) -> str:
        """Генерирует отчет о состоянии очереди"""
        stats = self.get_queue_stats()
        
        report = f"""🔄 === СОСТОЯНИЕ ОЧЕРЕДИ ЗАДАЧ ===
📊 Общая статистика:
   • Всего задач: {stats.total_tasks}
   • В очереди: {stats.pending_tasks}
   • Выполняется: {stats.running_tasks}
   • Завершено: {stats.completed_tasks}
   • Ошибок: {stats.failed_tasks}
   • Отменено: {stats.cancelled_tasks}

⏱️ Производительность:
   • Среднее время выполнения: {stats.average_execution_time:.2f}с
   • Максимум одновременных задач: {self.max_concurrent_tasks}
   • Размер очереди: {self.max_queue_size}
   • Обработка активна: {'✅' if self.is_processing else '❌'}"""
        
        return report

# Глобальный экземпляр
global_task_queue = TaskQueue()