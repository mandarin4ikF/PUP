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
# === Настройка логирования ===
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)


async def main():
    """
    Главная асинхронная функция системы Jarvis.
    
    Порядок работы:
    1. Инициализация системы (подключение к ollama, загрузка конфигов)
    2. Создание папки сессии для организации файлов
    3. Получение запроса от пользователя
    4. Маршрутизация (определение сложности и выбор модели)
    5. Создание плана (для сложных задач)
    6. Улучшение плана через "Cовет Мыслителей" (CrewAI)
    7. Выполнение плана через граф агентов
    """
    print("\n🤖 === JARVIS UNIVERSAL MULTI-SYSTEM ===")
    
    # 🏠 Блок 1: Создание сессии - каждый диалог получает свою папку
    session_folder = create_session_folder()
    print(f"📁 Сессия: {session_folder.name}")

    try:
        # 🔧 Блок 2: Инициализация - подключение к ollama и загрузка конфигурации
        CONTEXT.initialize()
        print("✅ Система готова")
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        sys.exit(1)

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
        complexity, model_name = await router.route(complex_goal)
        print(f"✅ Тип: {complexity}, модель: {model_name}")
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
            initial_plan = await decomposer.decompose(complex_goal)
            print("✅ План создан")
        except Exception as e:
            print(f"❌ Ошибка планирования: {e}")

    # 🚀 Блок 7: Улучшение плана - "Совет Мыслителей" из 4 агентов CrewAI
    final_plan = initial_plan
    if initial_plan:
        print("🧠 Улучшаю план...")
        try:
            refinement_crew = PlanRefinementCrew()
            refined_plan_str = await asyncio.to_thread(
                refinement_crew.run,
                json.dumps(initial_plan, indent=2, ensure_ascii=False),
                complex_goal
            )
            
            if refined_plan_str and refined_plan_str.strip():
                final_plan = json.loads(refined_plan_str)
                print("✅ План улучшен")
            else:
                print("⚠️ Использую первоначальный план")
                
        except Exception as e:
            print(f"❌ Ошибка улучшения: {e}")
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
            master = MasterOrchestrator()
            
            result = await master.delegate_task(complex_goal, {
                "task_id": 1,
                "context": "",
                "session_folder": session_folder
            })
            
            if result.get('success', False):
                print("✅ Задача выполнена")
                if result.get('project_created', False) or result.get('file_saved'):
                    print(f"📁 Результаты сохранены в: {session_folder}")
            else:
                print(f"⚠️ Задача выполнена с предупреждениями: {result.get('response', 'Нет ответа')}")
                
        except Exception as e:
            print(f"❌ Ошибка прямого выполнения: {e}")


# --- Точка входа ---
if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n👋 Завершение работы по команде пользователя (Ctrl+C).")
    except Exception as e:
        logger.critical(f"💥 Произошла непредвиденная ошибка: {e}")
        sys.exit(1)