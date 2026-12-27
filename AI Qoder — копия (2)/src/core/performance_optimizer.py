"""
Модуль оптимизации производительности системы.
Кэширование, управление ресурсами и архитектурная оптимизация.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional, Callable, TypeVar, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from functools import wraps
import json
import hashlib

logger = logging.getLogger(__name__)

T = TypeVar('T')

class CacheType(Enum):
    """Типы кэширования"""
    LLM_RESPONSE = "llm_response"
    CLASSIFICATION = "classification"
    ANALYSIS = "analysis"
    GENERAL = "general"
    MEMORY_SEARCH = "memory_search"

@dataclass
class CacheEntry:
    """Запись в кэше"""
    key: str
    value: Any
    created_at: datetime
    ttl: timedelta
    cache_type: CacheType
    access_count: int = 0
    last_accessed: Optional[datetime] = None

class PerformanceOptimizer:
    """Система оптимизации производительности"""
    
    def __init__(self, max_cache_size: int = 1000):
        self.max_cache_size = max_cache_size
        self.cache: Dict[str, CacheEntry] = {}
        self.performance_stats = {
            "cache_hits": 0,
            "cache_misses": 0,
            "optimization_suggestions": []
        }
        self.initialized = False
        logger.info("PerformanceOptimizer инициализирован")
    
    async def initialize(self):
        """Асинхронная инициализация оптимизатора"""
        try:
            # Очистка устаревших записей при запуске
            await self._cleanup_expired_cache()
            self.initialized = True
            logger.info("PerformanceOptimizer успешно инициализирован")
        except Exception as e:
            logger.error(f"Ошибка инициализации PerformanceOptimizer: {e}")
            self.initialized = True  # Продолжаем работу даже при ошибке
    
    def _generate_cache_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Генерирует ключ для кэширования"""
        # Создаем хэш на основе имени функции и аргументов
        content = f"{func_name}:{str(args)}:{str(sorted(kwargs.items()))}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def cached_llm_call(self, cache_type: CacheType = CacheType.LLM_RESPONSE, 
                       ttl: timedelta = timedelta(hours=1)):
        """Декоратор для кэширования вызовов LLM"""
        def decorator(func: Callable[..., T]) -> Callable[..., T]:
            @wraps(func)
            async def wrapper(*args, **kwargs) -> T:
                # Генерируем ключ кэша
                cache_key = self._generate_cache_key(func.__name__, args, kwargs)
                
                # Проверяем наличие в кэше
                cached_result = self._get_from_cache(cache_key, cache_type)
                if cached_result is not None:
                    self.performance_stats["cache_hits"] += 1
                    logger.debug(f"Cache hit для {func.__name__}")
                    return cached_result
                
                # Вызываем функцию и кэшируем результат
                self.performance_stats["cache_misses"] += 1
                result = await func(*args, **kwargs)
                self._put_in_cache(cache_key, result, cache_type, ttl)
                logger.debug(f"Результат {func.__name__} закэширован")
                return result
            
            return wrapper
        return decorator
    
    def _get_from_cache(self, key: str, cache_type: CacheType) -> Optional[Any]:
        """Получает значение из кэша"""
        entry = self.cache.get(key)
        if entry is None:
            return None
        
        # Проверяем TTL
        if datetime.now() - entry.created_at > entry.ttl:
            del self.cache[key]
            return None
        
        # Обновляем статистику доступа
        entry.access_count += 1
        entry.last_accessed = datetime.now()
        
        return entry.value
    
    def _put_in_cache(self, key: str, value: Any, cache_type: CacheType, ttl: timedelta):
        """Помещает значение в кэш"""
        # Очищаем кэш если превышен лимит
        if len(self.cache) >= self.max_cache_size:
            self._evict_lru_entries()
        
        entry = CacheEntry(
            key=key,
            value=value,
            created_at=datetime.now(),
            ttl=ttl,
            cache_type=cache_type
        )
        
        self.cache[key] = entry
    
    def _evict_lru_entries(self, count: int = 100):
        """Удаляет наименее используемые записи"""
        # Сортируем по времени последнего доступа
        sorted_entries = sorted(
            self.cache.items(),
            key=lambda x: x[1].last_accessed or x[1].created_at
        )
        
        # Удаляем старые записи
        for i in range(min(count, len(sorted_entries))):
            key, _ = sorted_entries[i]
            del self.cache[key]
        
        logger.debug(f"Удалено {min(count, len(sorted_entries))} записей из кэша")
    
    async def _cleanup_expired_cache(self):
        """Очищает устаревшие записи кэша"""
        current_time = datetime.now()
        expired_keys = []
        
        for key, entry in self.cache.items():
            if current_time - entry.created_at > entry.ttl:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.cache[key]
        
        if expired_keys:
            logger.info(f"Очищено {len(expired_keys)} устаревших записей кэша")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Возвращает статистику кэша"""
        total_requests = self.performance_stats["cache_hits"] + self.performance_stats["cache_misses"]
        hit_rate = (self.performance_stats["cache_hits"] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            "cache_size": len(self.cache),
            "max_cache_size": self.max_cache_size,
            "cache_hits": self.performance_stats["cache_hits"],
            "cache_misses": self.performance_stats["cache_misses"],
            "hit_rate_percent": round(hit_rate, 2),
            "cache_types": {ct.value: sum(1 for e in self.cache.values() if e.cache_type == ct) 
                          for ct in CacheType}
        }
    
    def generate_optimization_report(self) -> str:
        """Генерирует отчет об оптимизации"""
        stats = self.get_cache_stats()
        
        report = f"""📊 === ОТЧЕТ ОБ ОПТИМИЗАЦИИ ===
💾 Кэш:
   • Размер: {stats['cache_size']}/{stats['max_cache_size']}
   • Попаданий: {stats['cache_hits']}
   • Промахов: {stats['cache_misses']}
   • Эффективность: {stats['hit_rate_percent']}%

🔧 Рекомендации:"""
        
        # Добавляем рекомендации на основе статистики
        if stats['hit_rate_percent'] < 30:
            report += "\n   • Низкая эффективность кэша - рассмотрите увеличение TTL"
        elif stats['hit_rate_percent'] > 80:
            report += "\n   • Отличная эффективность кэша"
        
        if stats['cache_size'] > stats['max_cache_size'] * 0.9:
            report += "\n   • Кэш почти заполнен - рассмотрите увеличение размера"
        
        return report
    
    def clear_cache(self, cache_type: Optional[CacheType] = None):
        """Очищает кэш полностью или по типу"""
        if cache_type is None:
            self.cache.clear()
            logger.info("Кэш полностью очищен")
        else:
            keys_to_remove = [k for k, v in self.cache.items() if v.cache_type == cache_type]
            for key in keys_to_remove:
                del self.cache[key]
            logger.info(f"Очищен кэш типа {cache_type.value}: {len(keys_to_remove)} записей")

# Глобальный экземпляр
global_optimizer = PerformanceOptimizer()

# Удобные декораторы для экспорта
cached_llm_call = global_optimizer.cached_llm_call
