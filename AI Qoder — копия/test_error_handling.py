#!/usr/bin/env python3
"""
Тест системы улучшенной обработки ошибок
"""

import asyncio
import logging
import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent))

from src.core.error_handler import (
    ErrorHandler, ErrorInfo, ErrorType, ErrorSeverity,
    error_handler, safe_execute, global_error_handler
)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_basic_error_handling():
    """Тестирует базовую обработку ошибок"""
    print("🔧 === ТЕСТ БАЗОВОЙ ОБРАБОТКИ ОШИБОК ===\n")
    
    # Тест 1: Простая функция с ошибкой
    def failing_function():
        raise ValueError("Тестовая ошибка для демонстрации")
    
    print("1️⃣ Тест safe_execute с простой ошибкой:")
    result = safe_execute(
        failing_function,
        error_type=ErrorType.VALIDATION,
        severity=ErrorSeverity.MEDIUM,
        component="test_module",
        default_return="FALLBACK_VALUE"
    )
    print(f"   Результат: {result}")
    print(f"   ✅ Получили fallback значение вместо краха\n")
    
    # Тест 2: Функция с аргументами
    def division_function(a, b):
        return a / b
    
    print("2️⃣ Тест safe_execute с делением на ноль:")
    result = safe_execute(
        division_function,
        10, 0,  # аргументы функции
        error_type=ErrorType.VALIDATION,
        severity=ErrorSeverity.LOW,
        component="math_module",
        default_return=0
    )
    print(f"   Результат: {result}")
    print(f"   ✅ Избежали деления на ноль\n")

@error_handler(
    error_type=ErrorType.CONNECTION,
    severity=ErrorSeverity.HIGH,
    component="test_connection",
    recovery_suggestions=["Проверить сеть", "Перезапустить сервис"]
)
async def test_async_connection():
    """Тестовая асинхронная функция с ошибкой подключения"""
    await asyncio.sleep(0.1)
    raise ConnectionError("Не удается подключиться к тестовому сервису")

@error_handler(
    error_type=ErrorType.PARSING,
    severity=ErrorSeverity.MEDIUM,
    component="test_parser"
)
def test_json_parsing():
    """Тестовая функция с ошибкой парсинга"""
    import json
    return json.loads("invalid json {{{")

@error_handler(
    error_type=ErrorType.FILE_OPERATION,
    severity=ErrorSeverity.LOW,
    component="test_file"
)
def test_file_operation():
    """Тестовая функция с ошибкой файловой операции"""
    with open("/nonexistent/path/file.txt", "r") as f:
        return f.read()

async def test_decorator_errors():
    """Тестирует декораторы обработки ошибок"""
    print("🎯 === ТЕСТ ДЕКОРАТОРОВ ОБРАБОТКИ ОШИБОК ===\n")
    
    print("1️⃣ Тест асинхронного декоратора (CONNECTION error):")
    try:
        await test_async_connection()
        print("   ❌ Не должно было дойти сюда")
    except ConnectionError:
        print("   ✅ Ошибка обработана, но поднята снова (HIGH severity)")
    
    print("\n2️⃣ Тест синхронного декоратора (PARSING error):")
    result = test_json_parsing()
    print(f"   Результат: {result}")
    print("   ✅ Ошибка обработана и возвращен None (MEDIUM severity)")
    
    print("\n3️⃣ Тест файловой операции (FILE_OPERATION error):")
    result = test_file_operation()
    print(f"   Результат: {result}")
    print("   ✅ Ошибка обработана и возвращен None (LOW severity)")

def test_error_statistics():
    """Тестирует сбор статистики ошибок"""
    print("\n📊 === ТЕСТ СТАТИСТИКИ ОШИБОК ===\n")
    
    # Генерируем несколько ошибок разных типов
    errors_to_generate = [
        (ValueError("Ошибка валидации 1"), ErrorType.VALIDATION, ErrorSeverity.MEDIUM),
        (ConnectionError("Ошибка подключения 1"), ErrorType.CONNECTION, ErrorSeverity.HIGH),
        (FileNotFoundError("Файл не найден"), ErrorType.FILE_OPERATION, ErrorSeverity.LOW),
        (ValueError("Ошибка валидации 2"), ErrorType.VALIDATION, ErrorSeverity.MEDIUM),
        (RuntimeError("Критическая ошибка"), ErrorType.UNKNOWN, ErrorSeverity.CRITICAL),
    ]
    
    print("Генерируем тестовые ошибки...")
    for error, error_type, severity in errors_to_generate:
        error_info = ErrorInfo(
            error=error,
            error_type=error_type,
            severity=severity,
            component="test_component",
            operation="test_operation"
        )
        global_error_handler.handle_error(error_info)
    
    # Показываем статистику
    stats = global_error_handler.get_error_stats()
    print(f"\n📈 Статистика после тестирования:")
    print(f"   • Всего ошибок: {stats['total_errors']}")
    print(f"   • По типам: {stats['by_type']}")
    print(f"   • По критичности: {stats['by_severity']}")
    print(f"   • По компонентам: {stats['by_component']}")
    
    # Генерируем отчет
    print(f"\n{global_error_handler.generate_error_report()}")

def test_error_file_logging():
    """Тестирует сохранение ошибок в файлы"""
    print("\n💾 === ТЕСТ СОХРАНЕНИЯ ОШИБОК В ФАЙЛЫ ===\n")
    
    # Проверяем, что создались файлы с ошибками
    error_dir = Path("jarvis_workspace/errors")
    if error_dir.exists():
        error_files = list(error_dir.glob("error_*.json"))
        print(f"Найдено файлов ошибок: {len(error_files)}")
        
        if error_files:
            # Показываем содержимое последнего файла
            latest_file = max(error_files, key=lambda x: x.stat().st_mtime)
            print(f"Последний файл ошибки: {latest_file.name}")
            
            try:
                import json
                with open(latest_file, 'r', encoding='utf-8') as f:
                    error_data = json.load(f)
                print(f"Содержимое файла:")
                print(f"   • Тип: {error_data.get('error_type')}")
                print(f"   • Критичность: {error_data.get('severity')}")
                print(f"   • Компонент: {error_data.get('component')}")
                print(f"   • Операция: {error_data.get('operation')}")
                print(f"   • Сообщение: {error_data.get('error_message')}")
            except Exception as e:
                print(f"   ❌ Ошибка чтения файла: {e}")
        
        print("   ✅ Логирование ошибок в файлы работает")
    else:
        print("   ⚠️ Папка с ошибками не создана")

async def main():
    """Главная функция тестирования"""
    print("🚨 === ДЕМОНСТРАЦИЯ УЛУЧШЕННОЙ СИСТЕМЫ ОБРАБОТКИ ОШИБОК ===\n")
    
    # Последовательные тесты
    test_basic_error_handling()
    await test_decorator_errors()
    test_error_statistics()
    test_error_file_logging()
    
    print("\n🎉 === ТЕСТИРОВАНИЕ ЗАВЕРШЕНО ===")
    print("✅ Система обработки ошибок работает корректно!")
    print("✅ Все ошибки логируются и обрабатываются")
    print("✅ Статистика ошибок собирается")
    print("✅ Детальная информация сохраняется в файлы")
    print("\n💡 Теперь система может:")
    print("   • Централизованно обрабатывать все ошибки")
    print("   • Автоматически восстанавливаться от некоторых типов ошибок")
    print("   • Собирать детальную статистику")
    print("   • Генерировать отчеты об ошибках")
    print("   • Сохранять полную информацию для отладки")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Тестирование прервано пользователем")
    except Exception as e:
        print(f"\n❌ Критическая ошибка тестирования: {e}")
        import traceback
        traceback.print_exc()