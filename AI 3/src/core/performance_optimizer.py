"""
Система оптимизации производительности и архитектуры AI 3.
Включает кэширование, пулы ресурсов, асинхронное выполнение и мониторинг.
"""

import asyncio
import logging
import time
import json
import weakref
from typing import Dict, Any, Optional, List, Callable, Union
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import threading
import sys

# Опциональные зависимости
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

logger = logging.getLogger(__name__)

class CacheType(Enum):
    """Типы кэширования"""
    LLM_RESPONSE = "llm_response"
    CLASSIFICATION = "classification"
    MEMORY_SEARCH = "memory_search"
    PLAN_DECOMPOSITION = "plan_decomposition"

@dataclass
class CacheEntry:
    """Запись в кэше"""
    key: str
    value: Any
    created_at: datetime
    access_count: int = 0
    last_accessed: datetime = None
    ttl: Optional[timedelta] = None
    
    def __post_init__(self):
        if self.last_accessed is None:
            self.last_accessed = self.created_at
    
    def is_expired(self) -> bool:
        """Проверяет истёк ли TTL"""
        if self.ttl is None:
            return False
        return datetime.now() > self.created_at + self.ttl
    
    def access(self) -> Any:
        """Получает значение и обновляет статистику доступа"""
        self.access_count += 1
        self.last_accessed = datetime.now()
        return self.value

class SmartCache:
    """Умный кэш с TTL, LRU и статистикой"""
    
    def __init__(self, max_size: int = 1000, default_ttl: timedelta = timedelta(hours=1)):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache: Dict[str, CacheEntry] = {}
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "total_requests": 0
        }
        self._lock = threading.RLock()
    
    def _make_key(self, cache_type: CacheType, *args, **kwargs) -> str:
        """Создаёт ключ кэша из аргументов"""
        key_data = {
            "type": cache_type.value,
            "args": str(args),
            "kwargs": sorted(kwargs.items())
        }
        return json.dumps(key_data, sort_keys=True)
    
    def get(self, cache_type: CacheType, *args, **kwargs) -> Optional[Any]:
        """Получает значение из кэша"""
        key = self._make_key(cache_type, *args, **kwargs)
        
        with self._lock:
            self.stats["total_requests"] += 1
            
            if key not in self.cache:
                self.stats["misses"] += 1
                return None
            
            entry = self.cache[key]
            
            # Проверяем истечение TTL
            if entry.is_expired():
                del self.cache[key]
                self.stats["misses"] += 1
                return None
            
            self.stats["hits"] += 1
            return entry.access()
    
    def set(self, cache_type: CacheType, value: Any, ttl: Optional[timedelta] = None, *args, **kwargs):
        """Сохраняет значение в кэш"""
        key = self._make_key(cache_type, *args, **kwargs)
        ttl = ttl or self.default_ttl
        
        with self._lock:
            # Проверяем лимит размера и очищаем при необходимости
            if len(self.cache) >= self.max_size:
                self._evict_lru()
            
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.now(),
                ttl=ttl
            )
            
            self.cache[key] = entry
    
    def _evict_lru(self):
        """Удаляет наименее недавно используемые записи"""
        if not self.cache:
            return
        
        # Находим самую старую по времени доступа
        oldest_key = min(
            self.cache.keys(),
            key=lambda k: self.cache[k].last_accessed
        )
        
        del self.cache[oldest_key]
        self.stats["evictions"] += 1
    
    def clear_expired(self):
        """Очищает истёкшие записи"""
        with self._lock:
            expired_keys = [
                key for key, entry in self.cache.items()
                if entry.is_expired()
            ]
            for key in expired_keys:
                del self.cache[key]
    
    def get_stats(self) -> Dict[str, Any]:
        """Возвращает статистику кэша"""
        with self._lock:
            total = self.stats["total_requests"]
            hit_rate = (self.stats["hits"] / total * 100) if total > 0 else 0
            
            return {
                **self.stats,
                "hit_rate": hit_rate,
                "cache_size": len(self.cache),
                "max_size": self.max_size
            }

class ResourcePool:
    """Пул ресурсов для ограничения одновременных операций"""
    
    def __init__(self, max_concurrent: int = 5):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.active_tasks = 0
        self.total_tasks = 0
        self.queue_wait_times = []
        self._lock = asyncio.Lock()
    
    async def acquire(self):
        """Захватывает ресурс из пула"""
        start_time = time.time()
        await self.semaphore.acquire()
        wait_time = time.time() - start_time
        
        async with self._lock:
            self.active_tasks += 1
            self.total_tasks += 1
            self.queue_wait_times.append(wait_time)
            
            # Ограничиваем историю времён ожидания
            if len(self.queue_wait_times) > 1000:
                self.queue_wait_times = self.queue_wait_times[-500:]
    
    async def release(self):
        """Освобождает ресурс"""
        async with self._lock:
            self.active_tasks -= 1
        self.semaphore.release()
    
    async def __aenter__(self):
        await self.acquire()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.release()
    
    def get_stats(self) -> Dict[str, Any]:
        """Возвращает статистику пула ресурсов"""
        avg_wait_time = sum(self.queue_wait_times) / len(self.queue_wait_times) if self.queue_wait_times else 0
        
        return {
            "active_tasks": self.active_tasks,
            "total_tasks": self.total_tasks,
            "avg_wait_time": avg_wait_time,
            "max_concurrent": self.semaphore._value + self.active_tasks
        }

@dataclass
class SystemMetrics:
    """Метрики системы"""
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    active_tasks: int
    cache_hit_rate: float
    avg_response_time: float
    timestamp: datetime

class PerformanceMonitor:
    """Монитор производительности системы"""
    
    def __init__(self, check_interval: int = 30):
        self.check_interval = check_interval
        self.metrics_history: List[SystemMetrics] = []
        self.response_times: List[float] = []
        self.is_monitoring = False
        self._monitor_task = None
    
    def start_monitoring(self):
        """Запускает мониторинг"""
        if not self.is_monitoring:
            self.is_monitoring = True
            self._monitor_task = asyncio.create_task(self._monitor_loop())
            logger.info("🔍 Мониторинг производительности запущен")
    
    def stop_monitoring(self):
        """Останавливает мониторинг"""
        self.is_monitoring = False
        if self._monitor_task:
            self._monitor_task.cancel()
        logger.info("🔍 Мониторинг производительности остановлен")
    
    async def _monitor_loop(self):
        """Основной цикл мониторинга"""
        while self.is_monitoring:
            try:
                metrics = self._collect_metrics()
                self.metrics_history.append(metrics)
                
                # Ограничиваем историю
                if len(self.metrics_history) > 1000:
                    self.metrics_history = self.metrics_history[-500:]
                
                # Проверяем критические состояния
                self._check_critical_conditions(metrics)
                
                await asyncio.sleep(self.check_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Ошибка мониторинга: {e}")
                await asyncio.sleep(5)
    
    def _collect_metrics(self) -> SystemMetrics:
        """Собирает текущие метрики системы"""
        if PSUTIL_AVAILABLE:
            # CPU и память
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            try:
                disk = psutil.disk_usage('/')
                disk_percent = disk.percent
            except:
                # На Windows может не работать '/'
                try:
                    disk = psutil.disk_usage('C:\\')
                    disk_percent = disk.percent
                except:
                    disk_percent = 0.0
            
            memory_percent = memory.percent
        else:
            # Заглушки если psutil недоступен
            cpu_percent = 0.0
            memory_percent = 0.0
            disk_percent = 0.0
        
        # Средняя скорость ответа
        avg_response_time = sum(self.response_times) / len(self.response_times) if self.response_times else 0
        
        # Получаем метрики из глобального оптимизатора
        try:
            # Получаем метрики из пулов ресурсов и кэша
            from src.core.performance_optimizer import global_optimizer
            active_tasks = global_optimizer.llm_pool.active_tasks + global_optimizer.io_pool.active_tasks
            cache_stats = global_optimizer.cache.get_stats()
            cache_hit_rate = cache_stats.get("hit_rate", 0) if cache_stats.get("total_requests", 0) > 0 else 0
        except Exception as e:
            logger.warning(f"Не удалось получить метрики оптимизатора: {e}")
            active_tasks = 0
            cache_hit_rate = 0
        
        return SystemMetrics(
            cpu_usage=cpu_percent,
            memory_usage=memory_percent,
            disk_usage=disk_percent,
            active_tasks=active_tasks,
            cache_hit_rate=cache_hit_rate,
            avg_response_time=avg_response_time,
            timestamp=datetime.now()
        )
    
    def _check_critical_conditions(self, metrics: SystemMetrics):
        """Проверяет критические состояния системы"""
        if metrics.cpu_usage > 90:
            logger.warning(f"⚠️ Высокая загрузка CPU: {metrics.cpu_usage:.1f}%")
        
        if metrics.memory_usage > 85:
            logger.warning(f"⚠️ Высокое потребление памяти: {metrics.memory_usage:.1f}%")
        
        if metrics.avg_response_time > 30:
            logger.warning(f"⚠️ Медленное время ответа: {metrics.avg_response_time:.1f}s")
    
    def record_response_time(self, response_time: float):
        """Записывает время ответа"""
        self.response_times.append(response_time)
        
        # Ограничиваем историю
        if len(self.response_times) > 1000:
            self.response_times = self.response_times[-500:]
    
    def get_performance_report(self) -> str:
        """Генерирует отчёт о производительности"""
        if not self.metrics_history:
            return "📊 Нет данных мониторинга"
        
        latest = self.metrics_history[-1]
        
        # Средние значения за последний час
        recent_metrics = [
            m for m in self.metrics_history
            if (datetime.now() - m.timestamp) < timedelta(hours=1)
        ]
        
        if recent_metrics:
            avg_cpu = sum(m.cpu_usage for m in recent_metrics) / len(recent_metrics)
            avg_memory = sum(m.memory_usage for m in recent_metrics) / len(recent_metrics)
            avg_response = sum(m.avg_response_time for m in recent_metrics) / len(recent_metrics)
        else:
            avg_cpu = latest.cpu_usage
            avg_memory = latest.memory_usage
            avg_response = latest.avg_response_time
        
        report = f"""
📊 === ОТЧЁТ О ПРОИЗВОДИТЕЛЬНОСТИ ===

🖥️ Ресурсы системы:
   • CPU: {latest.cpu_usage:.1f}% (среднее за час: {avg_cpu:.1f}%)
   • Память: {latest.memory_usage:.1f}% (среднее за час: {avg_memory:.1f}%)
   • Диск: {latest.disk_usage:.1f}%

⚡ Производительность:
   • Среднее время ответа: {avg_response:.2f}s
   • Активных задач: {latest.active_tasks}
   • Hitrate кэша: {latest.cache_hit_rate:.1f}%

🕐 Последнее обновление: {latest.timestamp.strftime('%H:%M:%S')}
        """
        
        return report.strip()

class ArchitectureOptimizer:
    """Главный класс оптимизации архитектуры"""
    
    def __init__(self):
        self.cache = SmartCache(max_size=2000, default_ttl=timedelta(hours=2))
        self.llm_pool = ResourcePool(max_concurrent=3)  # Ограничение на LLM вызовы
        self.io_pool = ResourcePool(max_concurrent=10)  # Ограничение на I/O операции
        self.monitor = PerformanceMonitor()
        self.optimization_enabled = True
        self._cleanup_task = None
        
        # Отложенная инициализация асинхронных компонентов
        self._initialized = False
    
    async def initialize(self):
        """Асинхронная инициализация"""
        if not self._initialized:
            # Запускаем мониторинг
            self.monitor.start_monitoring()
            
            # Запускаем очистку кэша
            self._cleanup_task = asyncio.create_task(self._cache_cleanup_loop())
            
            self._initialized = True
            logger.info("🚀 Оптимизатор архитектуры инициализирован")
    
    async def _cache_cleanup_loop(self):
        """Периодическая очистка кэша"""
        while True:
            try:
                await asyncio.sleep(300)  # Каждые 5 минут
                self.cache.clear_expired()
                logger.debug("🧹 Выполнена очистка кэша")
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Ошибка очистки кэша: {e}")
    
    def cached_llm_call(self, cache_type: CacheType = CacheType.LLM_RESPONSE, ttl: Optional[timedelta] = None):
        """Декоратор для кэширования LLM вызовов"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                if not self.optimization_enabled:
                    return await func(*args, **kwargs)
                
                # Проверяем кэш
                cached_result = self.cache.get(cache_type, *args, **kwargs)
                if cached_result is not None:
                    logger.debug(f"🎯 Кэш попадание для {func.__name__}")
                    return cached_result
                
                # Ограничиваем количество одновременных LLM вызовов
                async with self.llm_pool:
                    start_time = time.time()
                    
                    try:
                        result = await func(*args, **kwargs)
                        
                        # Сохраняем в кэш только успешные результаты
                        if result is not None:
                            self.cache.set(cache_type, result, ttl, *args, **kwargs)
                        
                        # Записываем время ответа
                        response_time = time.time() - start_time
                        self.monitor.record_response_time(response_time)
                        
                        return result
                        
                    except Exception as e:
                        logger.error(f"Ошибка в кэшированном вызове {func.__name__}: {e}")
                        raise
                        
            return wrapper
        return decorator
    
    def optimized_io(self):
        """Декоратор для оптимизации I/O операций"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                if not self.optimization_enabled:
                    return await func(*args, **kwargs)
                
                async with self.io_pool:
                    return await func(*args, **kwargs)
                    
            return wrapper
        return decorator
    
    def get_optimization_stats(self) -> Dict[str, Any]:
        """Возвращает статистику оптимизации"""
        cache_stats = self.cache.get_stats()
        llm_pool_stats = self.llm_pool.get_stats()
        io_pool_stats = self.io_pool.get_stats()
        
        return {
            "optimization_enabled": self.optimization_enabled,
            "cache": cache_stats,
            "llm_pool": llm_pool_stats,
            "io_pool": io_pool_stats,
            "performance": self.monitor.get_performance_report()
        }
    
    def generate_optimization_report(self) -> str:
        """Генерирует отчёт об оптимизации"""
        stats = self.get_optimization_stats()
        
        report = f"""
🚀 === ОТЧЁТ ОБ ОПТИМИЗАЦИИ АРХИТЕКТУРЫ ===

💾 Кэширование:
   • Размер кэша: {stats['cache']['cache_size']}/{stats['cache']['max_size']}
   • Hit rate: {stats['cache']['hit_rate']:.1f}%
   • Всего запросов: {stats['cache']['total_requests']}
   • Попаданий: {stats['cache']['hits']}
   • Промахов: {stats['cache']['misses']}
   • Вытеснений: {stats['cache']['evictions']}

🔄 Пулы ресурсов:
   • LLM пул: {stats['llm_pool']['active_tasks']} активных задач
   • I/O пул: {stats['io_pool']['active_tasks']} активных задач
   • Среднее время ожидания LLM: {stats['llm_pool']['avg_wait_time']:.3f}s
   • Среднее время ожидания I/O: {stats['io_pool']['avg_wait_time']:.3f}s

{stats['performance']}

✅ Статус оптимизации: {'Включена' if stats['optimization_enabled'] else 'Отключена'}
        """
        
        return report.strip()
    
    def __del__(self):
        """Очистка ресурсов"""
        if hasattr(self, 'monitor'):
            self.monitor.stop_monitoring()

# Глобальный экземпляр оптимизатора
global_optimizer = ArchitectureOptimizer()

# Удобные декораторы для экспорта
cached_llm_call = global_optimizer.cached_llm_call
optimized_io = global_optimizer.optimized_io