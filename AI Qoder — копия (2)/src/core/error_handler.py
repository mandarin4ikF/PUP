"""
Система комплексной обработки ошибок для AI 3.
Обеспечивает централизованное управление ошибками, восстановление и детальное логирование.
"""

import logging
import traceback
import functools
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Union, Type, Callable, List
from enum import Enum

logger = logging.getLogger(__name__)

class ErrorSeverity(Enum):
    """Уровни критичности ошибок"""
    LOW = "low"           # Некритичные ошибки, не влияющие на работу
    MEDIUM = "medium"     # Средние ошибки, частичное влияние на функционал
    HIGH = "high"         # Серьезные ошибки, значительное влияние
    CRITICAL = "critical" # Критичные ошибки, полная остановка работы

class ErrorType(Enum):
    """Типы ошибок в системе"""
    CONNECTION = "connection"           # Ошибки подключения (Ollama, ChromaDB)
    VALIDATION = "validation"          # Ошибки валидации данных
    PARSING = "parsing"               # Ошибки парсинга JSON/YAML
    AGENT_EXECUTION = "agent_execution" # Ошибки выполнения агентов
    FILE_OPERATION = "file_operation"  # Ошибки работы с файлами
    MEMORY = "memory"                 # Ошибки системы памяти
    PLANNING = "planning"             # Ошибки планирования и декомпозиции
    ROUTING = "routing"               # Ошибки маршрутизации
    SANDBOX = "sandbox"               # Ошибки выполнения кода в песочнице
    UNKNOWN = "unknown"               # Неизвестные ошибки

class ErrorInfo:
    """Информация об ошибке для централизованной обработки"""
    
    def __init__(
        self,
        error: Exception,
        error_type: ErrorType,
        severity: ErrorSeverity,
        context: Dict[str, Any] = None,
        component: str = "",
        operation: str = "",
        recovery_suggestions: List[str] = None
    ):
        self.error = error
        self.error_type = error_type
        self.severity = severity
        self.context = context or {}
        self.component = component
        self.operation = operation
        self.recovery_suggestions = recovery_suggestions or []
        self.timestamp = datetime.now()
        self.traceback = traceback.format_exc()

    def to_dict(self) -> Dict[str, Any]:
        """Преобразует информацию об ошибке в словарь для логирования"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "error_type": self.error_type.value,
            "severity": self.severity.value,
            "component": self.component,
            "operation": self.operation,
            "error_message": str(self.error),
            "error_class": self.error.__class__.__name__,
            "context": self.context,
            "recovery_suggestions": self.recovery_suggestions,
            "traceback": self.traceback
        }

class ErrorHandler:
    """Централизованный обработчик ошибок"""
    
    def __init__(self, error_log_path: str = "jarvis_workspace/errors"):
        self.error_log_path = Path(error_log_path)
        self.error_log_path.mkdir(parents=True, exist_ok=True)
        self.error_stats = {
            "total_errors": 0,
            "by_type": {},
            "by_severity": {},
            "by_component": {}
        }
        
    def handle_error(self, error_info: ErrorInfo) -> Optional[Any]:
        """
        Централизованная обработка ошибки
        
        Args:
            error_info: Информация об ошибке
            
        Returns:
            Результат восстановления или None
        """
        # Обновляем статистику
        self._update_stats(error_info)
        
        # Логируем ошибку
        self._log_error(error_info)
        
        # Сохраняем детальную информацию
        self._save_error_details(error_info)
        
        # Пытаемся восстановиться
        recovery_result = self._attempt_recovery(error_info)
        
        return recovery_result
        
    def _update_stats(self, error_info: ErrorInfo):
        """Обновляет статистику ошибок"""
        self.error_stats["total_errors"] += 1
        
        # По типу
        error_type = error_info.error_type.value
        self.error_stats["by_type"][error_type] = self.error_stats["by_type"].get(error_type, 0) + 1
        
        # По критичности
        severity = error_info.severity.value
        self.error_stats["by_severity"][severity] = self.error_stats["by_severity"].get(severity, 0) + 1
        
        # По компоненту
        component = error_info.component
        self.error_stats["by_component"][component] = self.error_stats["by_component"].get(component, 0) + 1
        
    def _log_error(self, error_info: ErrorInfo):
        """Логирует ошибку с соответствующим уровнем"""
        message = f"[{error_info.component}] {error_info.operation}: {error_info.error}"
        
        if error_info.severity == ErrorSeverity.CRITICAL:
            logger.critical(message)
        elif error_info.severity == ErrorSeverity.HIGH:
            logger.error(message)
        elif error_info.severity == ErrorSeverity.MEDIUM:
            logger.warning(message)
        else:
            logger.info(message)
            
    def _save_error_details(self, error_info: ErrorInfo):
        """Сохраняет детальную информацию об ошибке в файл"""
        try:
            timestamp = error_info.timestamp.strftime("%Y%m%d_%H%M%S")
            filename = f"error_{timestamp}_{error_info.error_type.value}.json"
            filepath = self.error_log_path / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(error_info.to_dict(), f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            logger.warning(f"Не удалось сохранить детали ошибки: {e}")
            
    def _attempt_recovery(self, error_info: ErrorInfo) -> Optional[Any]:
        """Пытается восстановиться от ошибки"""
        try:
            if error_info.error_type == ErrorType.CONNECTION:
                return self._recover_connection(error_info)
            elif error_info.error_type == ErrorType.PARSING:
                return self._recover_parsing(error_info)
            elif error_info.error_type == ErrorType.VALIDATION:
                return self._recover_validation(error_info)
            elif error_info.error_type == ErrorType.AGENT_EXECUTION:
                return self._recover_agent_execution(error_info)
            # Добавить другие типы восстановления
            
        except Exception as recovery_error:
            logger.error(f"Ошибка во время восстановления: {recovery_error}")
            
        return None
        
    def _recover_connection(self, error_info: ErrorInfo) -> Optional[Any]:
        """Восстановление от ошибок подключения"""
        logger.info("Попытка восстановления подключения...")
        # Можно добавить retry логику, переключение на резервные сервисы
        return None
        
    def _recover_parsing(self, error_info: ErrorInfo) -> Optional[Any]:
        """Восстановление от ошибок парсинга"""
        logger.info("Попытка восстановления от ошибки парсинга...")
        # Можно попробовать альтернативные методы парсинга, fallback значения
        return None
        
    def _recover_validation(self, error_info: ErrorInfo) -> Optional[Any]:
        """Восстановление от ошибок валидации"""
        logger.info("Попытка восстановления от ошибки валидации...")
        # Можно использовать значения по умолчанию, исправить данные
        return None
        
    def _recover_agent_execution(self, error_info: ErrorInfo) -> Optional[Any]:
        """Восстановление от ошибок выполнения агентов"""
        logger.info("Попытка восстановления от ошибки агента...")
        # Можно переключиться на другого агента, использовать fallback логику
        return None
        
    def get_error_stats(self) -> Dict[str, Any]:
        """Возвращает статистику ошибок"""
        return self.error_stats.copy()
        
    def generate_error_report(self) -> str:
        """Генерирует отчет об ошибках"""
        stats = self.get_error_stats()
        
        report = f"""
📊 === ОТЧЕТ ОБ ОШИБКАХ ===

📈 Общая статистика:
   • Всего ошибок: {stats['total_errors']}

🏷️ По типу ошибок:"""
        
        for error_type, count in stats['by_type'].items():
            report += f"\n   • {error_type}: {count}"
            
        report += "\n\n⚠️ По критичности:"
        for severity, count in stats['by_severity'].items():
            report += f"\n   • {severity}: {count}"
            
        report += "\n\n🔧 По компонентам:"
        for component, count in stats['by_component'].items():
            report += f"\n   • {component}: {count}"
            
        return report

# Глобальный обработчик ошибок
global_error_handler = ErrorHandler()

def error_handler(
    error_type: ErrorType = ErrorType.UNKNOWN,
    severity: ErrorSeverity = ErrorSeverity.MEDIUM,
    component: str = "",
    recovery_suggestions: List[str] = None
):
    """
    Декоратор для автоматической обработки ошибок
    
    Args:
        error_type: Тип ошибки
        severity: Критичность ошибки
        component: Компонент, где происходит ошибка
        recovery_suggestions: Предложения по восстановлению
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                error_info = ErrorInfo(
                    error=e,
                    error_type=error_type,
                    severity=severity,
                    context={"args": str(args), "kwargs": str(kwargs)},
                    component=component,
                    operation=func.__name__,
                    recovery_suggestions=recovery_suggestions or []
                )
                
                recovery_result = global_error_handler.handle_error(error_info)
                
                # Если восстановление не удалось и ошибка критичная, поднимаем исключение
                if recovery_result is None and severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                    raise
                    
                return recovery_result
                
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_info = ErrorInfo(
                    error=e,
                    error_type=error_type,
                    severity=severity,
                    context={"args": str(args), "kwargs": str(kwargs)},
                    component=component,
                    operation=func.__name__,
                    recovery_suggestions=recovery_suggestions or []
                )
                
                recovery_result = global_error_handler.handle_error(error_info)
                
                # Если восстановление не удалось и ошибка критичная, поднимаем исключение
                if recovery_result is None and severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                    raise
                    
                return recovery_result
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator

def safe_execute(
    func: Callable,
    *args,
    error_type: ErrorType = ErrorType.UNKNOWN,
    severity: ErrorSeverity = ErrorSeverity.MEDIUM,
    component: str = "",
    default_return: Any = None,
    **kwargs
) -> Any:
    """
    Безопасное выполнение функции с обработкой ошибок
    
    Args:
        func: Функция для выполнения
        error_type: Тип ошибки
        severity: Критичность
        component: Компонент
        default_return: Значение по умолчанию при ошибке
        *args, **kwargs: Аргументы функции
        
    Returns:
        Результат выполнения или default_return
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        error_info = ErrorInfo(
            error=e,
            error_type=error_type,
            severity=severity,
            context={"args": str(args), "kwargs": str(kwargs)},
            component=component,
            operation=func.__name__
        )
        
        recovery_result = global_error_handler.handle_error(error_info)
        return recovery_result if recovery_result is not None else default_return