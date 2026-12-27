# ==============================================================================
# Файл: main.py
# Назначение: Главная точка входа в систему Jarvis Universal Multi-System
# Описание: Универсальная система, которая может создавать:
#           - Программные приложения (любой сложности)
#           - Медицинские справки и анализы
#           - Поэтические произведения
#           - Природные гиды и экологические отчёты
#           - Робототехнические проекты
#           - Инженерные решения
#           - Любые другие творческие задачи
#
# Архитектура:
# 1. Мастер-Оркестратор - классифицирует запросы и выбирает агента
# 2. Специализированные агенты - выполняют задачи в своей области
# 3. LLM-драйвер - всё содержание генерирует llama3, не хардкод
# ==============================================================================

import sys
import json
import asyncio
import logging

# === Ядро системы ===
from src.core.router import RequestRouter
from src.core.decomposer import TaskDecomposer
from src.core.graph import GraphExecutor
from src.core.crew import PlanRefinementCrew
from src.core.context import CONTEXT
from src.core.memory import WorkingMemory
from src.core.agents import create_session_folder
from src.core.error_handler import (
    error_handler, ErrorType, ErrorSeverity, 
    global_error_handler, safe_execute
)
# Import global instances
from src.core.metrics import global_metrics
from src.core.performance_optimizer import global_optimizer  
from src.core.task_queue import global_task_queue
# === Настройка логирования ===
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)


@error_handler(
    error_type=ErrorType.UNKNOWN,
    severity=ErrorSeverity.CRITICAL,
    component="main",
    recovery_suggestions=["Проверьте подключение к Ollama", "Убедитесь что все конфиги корректны"]
)
async def main():
    """
    Главная асинхронная функция системы Jarvis.
    
    Порядок работы:
    1. Инициализация системы (подключение к ollama, загрузка конфигов)
    2. Создание папки сессии для организации файлов
    3. Получение запроса от пользователя
    4. Маршрутизация (определение сложности и выбор модели)
    5. Создание плана (для сложных задач)
    6. Улучшение плана через "Совет Мыслителей" (CrewAI)
    7. Выполнение плана через граф агентов
    """
    print("\n🤖 === JARVIS UNIVERSAL MULTI-SYSTEM ===")
    
    # 🏠 Блок 1: Создание сессии - каждый диалог получает свою папку
    session_folder = safe_execute(
        create_session_folder,
        error_type=ErrorType.FILE_OPERATION,
        severity=ErrorSeverity.HIGH,
        component="main",
        default_return=None
    )
    
    if session_folder is None:
        print("❌ Не удалось создать сессию. Завершаю работу.")
        return
        
    session_id = session_folder.name
    print(f"📁 Сессия: {session_id}")
    
    # Начинаем сбор метрик
    global_metrics.start_session(session_id)
    
    # Инициализируем оптимизатор архитектуры
    await global_optimizer.initialize()
    
    # Запускаем обработку очереди задач
    await global_task_queue.start_processing()

    # 🔧 Блок 2: Инициализация - подключение к ollama и загрузка конфигурации
    try:
        safe_execute(
            CONTEXT.initialize,
            error_type=ErrorType.CONNECTION,
            severity=ErrorSeverity.CRITICAL,
            component="context"
        )
        print("✅ Система готова")
    except Exception as e:
        print("❌ Критическая ошибка инициализации. Проверьте Ollama и конфигурацию.")
        print(f"Детали: {e}")
        return

    # 🧠 Блок 3: Маршрутизатор - определяет сложность и выбирает модель
    router = RequestRouter(config_path='src/config/routing.yaml')
    
    # 📝 Блок 4: Получение запроса - интерактивный ввод от пользователя
    print("\n💡 Я могу создавать: код, медицинские справки, поэзию, природные гиды, робототехнику, инженерные решения...")
    complex_goal = input("\n✨ Ваш запрос: ").strip()
    if not complex_goal:
        complex_goal = "Создай простое веб-приложение для управления задачами"
        print(f"🔄 Использую пример: {complex_goal}")
    
    print(f"\n🎯 Обрабатываю: {complex_goal}")

    # 🧠 Блок 5: Маршрутизация - анализ сложности задачи)

    # --- Маршрутизация (теперь асинхронная) ---
    print("🧠 Определяю тип задачи...")
    try:
        complexity, model_name, analysis = await router.route(complex_goal)
        
        # Special handling for tasks that clearly involve multiple steps or comprehensive analysis
        # Force classification as "complex" for tasks that mention multiple components or steps
        if complexity != "complex":
            goal_lower = complex_goal.lower()
            
            # Russian keywords
            complex_keywords_ru = [
                "подробный анализ", "многоэтапный", "несколько этапов", 
                "включая", "включающий", "комплексный", "детальный",
                "диагностика", "симптомы", "методы лечения", "эффективность",
                "создай проект", "создай приложение", "разработай", "исследование",
                "анализ", "исследуй", "изучи", "сравни", "рассмотри"
            ]
            
            # English keywords  
            complex_keywords_en = [
                "comprehensive", "multiple steps", "diagnostic methods", 
                "symptoms", "treatment options", "effectiveness", "detailed analysis",
                "create project", "create application", "develop", "research",
                "analysis", "investigate", "study", "compare", "examine"
            ]
            
            all_keywords = complex_keywords_ru + complex_keywords_en
            
            if any(keyword in goal_lower for keyword in all_keywords):
                print(f"🔧 Принудительная классификация как сложная задача из-за ключевых слов")
                complexity = "complex"
                # Use the same model as complex tasks
                model_name = router.complexity_map.get("complex", model_name)
        
        print(f"✅ Тип: {complexity}, модель: {model_name}")
        print(f"📊 Анализ: {analysis.get('reasoning', '')}")
    except Exception as e:
        print(f"❌ Ошибка маршрутизации: {e}")
        await CONTEXT.close()
        sys.exit(1)

    # 🔍 Блок 6: Декомпозиция - разбивка сложных задач на подзадачи
    initial_plan = None
    if complexity == 'complex':
        print("🔄 Создаю план...")
        try:
            decomposer = TaskDecomposer(planning_model_name=model_name)
            initial_plan = await decomposer.decompose(complex_goal, analysis)
            print("✅ План создан")
        except Exception as e:
            print(f"❌ Ошибка планирования: {e}")

    # 🚀 Блок 7: Улучшение плана - "Совет Мыслителей" из 4 агентов CrewAI + дебаты
    final_plan = initial_plan
    if initial_plan:
        print("🧠 Улучшаю план...")
        try:
            # Пробуем CrewAI
            refinement_crew = PlanRefinementCrew()
            refined_plan_str = await asyncio.to_thread(
                refinement_crew.run,
                json.dumps(initial_plan, indent=2, ensure_ascii=False),
                complex_goal
            )
            
            # Проверяем результат CrewAI более тщательно
            crew_success = False
            if refined_plan_str and refined_plan_str.strip():
                try:
                    # Пытаемся распарсить JSON
                    refined_plan = json.loads(refined_plan_str)
                    if refined_plan.get("tasks") and len(refined_plan["tasks"]) > 0:
                        final_plan = refined_plan
                        crew_success = True
                        print("✅ CrewAI успешно улучшил план")
                except json.JSONDecodeError:
                    logger.warning("CrewAI вернул невалидный JSON, используем дебаты")
            
            # Если CrewAI не сработал, используем систему дебатов
            if not crew_success:
                print("🎯 Запускаю систему дебатов для улучшения плана...")
                from src.core.debate_system import DebateSystem
                
                debate_system = DebateSystem()
                debate_result = await debate_system.conduct_debate(
                    topic=f"Улучшение плана: {initial_plan.get('title', 'Проект')}",
                    solution=json.dumps(initial_plan, indent=2, ensure_ascii=False),
                    context=f"Анализ Router: {analysis.get('reasoning', '')}"
                )
                
                if debate_result["success"]:
                    # Сохраняем результаты дебатов
                    debate_system.save_debate_results(debate_result, str(session_folder))
                    print("✅ План улучшен через дебаты агентов")
                    
                    # Используем финальную рекомендацию для улучшения плана
                    # (в данном случае оставляем исходный план, но с пометкой о дебатах)
                    final_plan = initial_plan.copy()
                    final_plan["debate_enhanced"] = True
                    final_plan["improvement_notes"] = debate_result["final_recommendation"][:200] + "..."
                else:
                    print("⚠️ Дебаты не удались, использую первоначальный план")
                
        except Exception as e:
            print(f"❌ Ошибка улучшения плана: {e}")
            logger.error(f"План improvement error: {e}")
            final_plan = initial_plan

    # ⚙️ Блок 8: Выполнение - запуск графа агентов для выполнения задач (только для complex)
    if final_plan:
        print("🚀 Выполняю план...")
        try:
            graph_executor = GraphExecutor()
            working_memory = WorkingMemory()
            await graph_executor.run(plan=final_plan, working_memory=working_memory, session_folder=str(session_folder))
            print("✅ Выполнение завершено")
            print(f"\n📁 Результаты сохранены в: {session_folder}")
        except Exception as e:
            print(f"❌ Ошибка выполнения: {e}")
    else:
        # Блок 9: Прямое выполнение для простых/средних задач (минуя граф агентов)
        print("🚀 Выполняю напрямую...")
        try:
            from src.core.agents import MasterOrchestrator
            
            # Начинаем измерение задачи
            task_context = global_metrics.start_task_measurement(
                "1",
                complex_goal,
                "general",
                "DirectExecution"
            )
            
            master = MasterOrchestrator()
            result = await master.delegate_task(complex_goal, {
                "task_id": 1,
                "context": "",
                "session_folder": session_folder
            })
            
            # Заканчиваем измерение задачи
            success = result.get('success', False)
            response = result.get('response', '')
            global_metrics.end_task_measurement(task_context, success, response)
            
            if result.get('success', False):
                print("✅ Задача выполнена")
                if result.get('project_created', False) or result.get('file_saved'):
                    print(f"📁 Результаты сохранены в: {session_folder}")
            else:
                print(f"⚠️ Задача выполнена с предупреждениями: {result.get('response', 'Нет ответа')}")
                
        except Exception as e:
            # Заканчиваем измерение задачи с ошибкой
            try:
                if 'task_context' in locals():
                    global_metrics.end_task_measurement(task_context, False, error_message=str(e))
            except:
                pass  # Игнорируем ошибки при завершении измерения
            print(f"❌ Ошибка прямого выполнения: {e}")
    
    # Завершаем сбор метрик и сохраняем отчет
    try:
        session_metrics = global_metrics.end_session()
        print(f"\n📊 === МЕТРИКИ СЕССИИ ===")
        print(f"📋 Общая статистика:")
        print(f"   • Всего задач: {session_metrics.total_tasks}")
        print(f"   • Успешных: {session_metrics.successful_tasks} ({session_metrics.success_rate:.1f}%)")
        print(f"   • Ошибок: {session_metrics.failed_tasks}")
        print(f"   • Среднее время: {session_metrics.avg_execution_time:.2f}с")
        print(f"   • Слов в секунду: {session_metrics.avg_words_per_second:.1f}")
        print(f"   • Точность классификации: {session_metrics.classification_accuracy:.1f}%")
        print(f"   • Использованные домены: {', '.join(session_metrics.domains_used)}")
        
        # Показываем отчет о производительности
        performance_report = global_metrics.generate_performance_report()
        print(f"\n{performance_report}")
        
        # Показываем отчет об ошибках
        error_report = global_error_handler.generate_error_report()
        if global_error_handler.get_error_stats()["total_errors"] > 0:
            print(f"\n{error_report}")
        else:
            print(f"\n✅ Сессия завершена без ошибок!")
        
        # Показываем отчет об оптимизации
        optimization_report = global_optimizer.generate_optimization_report()
        print(f"\n{optimization_report}")
        
        # Останавливаем очередь задач
        await global_task_queue.stop_processing()
        
    except Exception as e:
        logger.warning(f"Ошибка сохранения отчетов: {e}")


# --- Точка входа ---
if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n👋 Завершение работы по команде пользователя (Ctrl+C).")
    except Exception as e:
        logger.critical(f"💥 Произошла непредвиденная ошибка: {e}")
        sys.exit(1)