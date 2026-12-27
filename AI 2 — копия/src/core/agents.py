import asyncio
import logging
import subprocess
import tempfile
import json
import re
from pathlib import Path
from typing import Dict, Any, List
from src.core.context import CONTEXT
import sys

logger = logging.getLogger(__name__)

# --- WORKSPACE MANAGEMENT ---
import datetime
JARVIS_WORKSPACE = Path("jarvis_workspace")

def create_session_folder():
    """Создаёт папку для текущей сессии диалога."""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    session_folder = JARVIS_WORKSPACE / f"session_{timestamp}"
    session_folder.mkdir(parents=True, exist_ok=True)
    return session_folder

def ensure_workspace():
    """Создаёт рабочую папку Jarvis если её нет."""
    try:
        JARVIS_WORKSPACE.mkdir(exist_ok=True)
        logger.info(f"✅ Рабочая папка Jarvis: {JARVIS_WORKSPACE.absolute()}")
        return JARVIS_WORKSPACE
    except Exception as e:
        logger.error(f"❌ Ошибка создания workspace: {e}")
        fallback_workspace = Path("./jarvis_workspace_fallback")
        fallback_workspace.mkdir(exist_ok=True)
        return fallback_workspace

def create_project_files(project_data: Dict[str, Any], session_folder: Path = None) -> Path:
    """Создаёт файлы проекта в рабочей папке Jarvis."""
    if session_folder is None:
        workspace = ensure_workspace()
        session_folder = create_session_folder()
    
    project_name = project_data.get('project_name', 'untitled_project')
    
    # Создаём папку проекта в сессии
    project_path = session_folder / project_name
    project_path.mkdir(exist_ok=True)
    
    # Создаём файлы
    files = project_data.get('files', {})
    for filename, content in files.items():
        file_path = project_path / filename
        try:
            file_path.write_text(content, encoding='utf-8')
            logger.info(f"✅ Файл создан: {file_path}")
        except Exception as e:
            logger.error(f"❌ Ошибка создания файла {filename}: {e}")
    
    # Создаём файл с описанием сессии
    session_info = session_folder / "session_info.txt"
    session_info.write_text(
        f"Сессия создана: {datetime.datetime.now()}\n"
        f"Проект: {project_name}\n"
        f"Описание: {project_data.get('description', 'Нет описания')}\n",
        encoding='utf-8'
    )
    
    print(f"\n📁 Проект '{project_name}' создан в: {project_path}")
    return project_path

# --- PROMPTS ---
REVIEWER_SYSTEM_PROMPT = """
Ты — 'Jarvis Code Reviewer', элитный AI тимлид. Твоя задача — провести ревью предоставленного Python-кода.
Ты получаешь сам код и отчеты от статических анализаторов 'ruff' (стиль и качество) и 'bandit' (безопасность).

ПРАВИЛА:
1. Цель: Твой отзыв должен быть кратким, по делу и полезным для улучшения кода.
2. Формат: Markdown.
3. Анализ: Обязательно упомяни ключевые находки из отчетов ruff и bandit. Если отчеты пустые, похвали код за чистоту и безопасность.
4. Итог: В конце — общая оценка: "Оценка: ОТЛИЧНО", "Оценка: ХОРОШО" или "Оценка: ТРЕБУЕТ ДОРАБОТКИ".
"""

TESTER_SYSTEM_PROMPT = """
Ты — элитный QA-инженер. Твоя задача — писать unit-тесты для предоставленного Python-кода с использованием pytest.

ПРАВИЛА:
1. Формат вывода: ТОЛЬКО валидный Python-код.
2. Покрытие: Минимум 1 позитивный и 1 негативный тест.
3. Импорты: Все необходимые импорты должны быть включены. Код находится в файле app.py.
"""

# --- AGENTS ---
async def code_generator_agent(state: Dict[str, Any], task: Dict[str, Any]) -> Dict[str, Any]:
    task_id = task["id"]
    description = task["description"]
    logger.info(f"[Agent: CodeGenerator] 🤖 Начал задачу {task_id}: '{description}'")

    # Берём контекст
    current_context = state.get("working_memory", {}).get_full_context() if "working_memory" in state else ""
    logger.info(f"CodeGenerator видит контекст: {current_context[:200]}...")

    # Пример кода, можно заменить на LLM
    generated_code = "def add(a, b):\n    return a + b\n"

    # Добавляем в рабочую память
    if "working_memory" in state:
        state["working_memory"].add_entry(source="CodeGenerator", content=generated_code, data_type="code")

    return {"task_id": task_id, "result": {"message": "Код сгенерирован.", "generated_code": generated_code}}

async def code_review_agent(state: Dict[str, Any], task: Dict[str, Any]) -> Dict[str, Any]:
    task_id = task["id"]
    description = task["description"]
    logger.info(f"[Agent: CodeReviewer] 🧐 Начал задачу {task_id}: '{description}'")

    # Получаем код от предыдущего шага
    code_to_review = ""
    dependencies = task.get("dependencies", [])
    if dependencies:
        prev_task_id = dependencies[0]
        prev_result = state.get("results", {}).get(prev_task_id, {})
        if isinstance(prev_result, dict):
            code_to_review = prev_result.get("generated_code", "")

    if not code_to_review:
        raise ValueError("Не найден код для ревью от предыдущего шага.")

    # Статический анализ через ruff и bandit
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        code_file = temp_path / "app.py"
        code_file.write_text(code_to_review, encoding='utf-8')

        ruff_proc = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "ruff", "check", ".", cwd=temp_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        ruff_stdout, _ = await ruff_proc.communicate()

        bandit_proc = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "bandit", "-r", ".", cwd=temp_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        bandit_stdout, _ = await bandit_proc.communicate()

    ruff_report = ruff_stdout.decode("utf-8", errors="ignore").strip()
    bandit_report = bandit_stdout.decode("utf-8", errors="ignore").strip()

    # LLM ревью
    user_prompt = (
        f"Проведи ревью кода:\n\n**Код:**\n```python\n{code_to_review}\n```\n\n"
        f"**Ruff:**\n```\n{ruff_report or 'Замечаний нет.'}\n```\n\n"
        f"**Bandit:**\n```\n{bandit_report or 'Уязвимостей не найдено.'}\n```"
    )
    review_summary = await CONTEXT.ollama_client.invoke(
        model="llama3",
        system_prompt=REVIEWER_SYSTEM_PROMPT,
        user_prompt=user_prompt
    )

    return {"task_id": task_id, "result": {"message": "Ревью завершено.", "review_summary": review_summary, "app_code": code_to_review}}

async def test_generator_agent(state: Dict[str, Any], task: Dict[str, Any]) -> Dict[str, Any]:
    task_id = task["id"]
    description = task["description"]
    logger.info(f"[Agent: TestGenerator] 🧪 Начал задачу {task_id}: '{description}'")

    # Код для тестов
    code_to_test = ""
    dependencies = task.get("dependencies", [])
    if dependencies:
        prev_task_id = dependencies[0]
        prev_result = state.get("results", {}).get(prev_task_id, {})
        if isinstance(prev_result, dict):
            code_to_test = prev_result.get("app_code", "")

    if not code_to_test:
        raise ValueError("Не найден код для тестирования от шага ревью.")

    user_prompt = f"Напиши тесты для следующего кода:\n```python\n{code_to_test}\n```"
    test_code = await CONTEXT.ollama_client.invoke(
        model="llama3",
        system_prompt=TESTER_SYSTEM_PROMPT,
        user_prompt=user_prompt
    )

    return {"task_id": task_id, "result": {"message": "Unit-тесты сгенерированы.", "app_code": code_to_test, "test_code": test_code}}

async def code_executor_agent(state: Dict[str, Any], task: Dict[str, Any]) -> Dict[str, Any]:
    task_id = task["id"]
    description = task["description"]
    logger.info(f"[Agent: CodeExecutor] ⚡️ Выполнение кода для {task_id}: '{description}'")

    prev_result = state["results"][task["dependencies"][0]]
    app_code, test_code = prev_result.get("app_code", ""), prev_result.get("test_code", "")
    if not app_code or not test_code:
        raise ValueError("Не найден код приложения или тестов.")

    with tempfile.TemporaryDirectory() as temp_dir:
        (Path(temp_dir) / "app.py").write_text(app_code, encoding="utf-8")
        (Path(temp_dir) / "test_app.py").write_text(test_code, encoding="utf-8")
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "pytest", cwd=temp_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

    success = process.returncode == 0
    return {
        "task_id": task_id,
        "result": {"message": "Тесты выполнены.", "stdout": stdout.decode(), "stderr": stderr.decode(), "success": success}
    }

class BaseSpecialistAgent:
    def __init__(self, domain: str, system_prompt: str):
        self.domain = domain
        self.system_prompt = system_prompt
    
    async def execute_task(self, description: str, task_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=self.system_prompt,
                user_prompt=f"Задача: {description}"
            )
            return self._process_response(response, description)
        except Exception as e:
            logger.error(f"Ошибка в агенте {self.domain}: {e}")
            return {"domain": self.domain, "success": False, "error": str(e)}
    
    def _process_response(self, response: str, description: str) -> Dict[str, Any]:
        return {"domain": self.domain, "success": True, "response": response}

class CodeSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — элитный Python разработчик. Создавай ЛЮБЫЕ приложения на основе запроса пользователя.

ОБЯЗАТЕЛЬНО верни только JSON в таком формате:
{
  "project_name": "название_проекта",
  "description": "Краткое описание приложения",
  "files": {
    "main.py": "Полный код приложения со всеми импортами, классами, функциями",
    "requirements.txt": "Список необходимых зависимостей",
    "README.md": "Полная инструкция по использованию и запуску"
  },
  "run_command": "python main.py"
}

Создавай приложения любой сложности: веб-сервисы, GUI, боты, анализ данных, игры, утилиты, API, машинное обучение - что угодно!
Автоматически определяй технологии и библиотеки по запросу.
Только JSON, никакого лишнего текста!
"""
        super().__init__("code", system_prompt)
    
    def _process_response(self, response: str, description: str) -> Dict[str, Any]:
        logger.info(f"[CodeAgent] Обрабатываю ответ: {response[:200]}...")
        
        try:
            # Извлекаем JSON из ответа
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                # Очищаем JSON от возможных проблем
                json_str = json_str.replace('\n', '\\n').replace('\t', '\\t')
                project_data = json.loads(json_str)
                
                # Убеждаемся что у нас есть файлы
                if 'files' not in project_data or not project_data['files']:
                    logger.warning("[CodeAgent] JSON не содержит файлов, создаю базовый проект")
                    # Если JSON некорректный, создаём базовый проект
                    project_data = {
                        "project_name": "generated_app",
                        "description": f"Проект на основе: {description}",
                        "files": {
                            "main.py": f"# {description}\nprint('Приложение готово!')",
                            "README.md": f"# {description}\n\nПростое приложение."
                        },
                        "run_command": "python main.py"
                    }
                
                # Создаём проект
                project_path = create_project_files(project_data)
                
                # Показываем созданные файлы для лучшей видимости
                self._display_created_files(project_data)
                
                result = {
                    "domain": self.domain,
                    "success": True,
                    "project_created": True,
                    "project_path": str(project_path),
                    "project_data": project_data,
                    "response": f"✅ Создан проект '{project_data.get('project_name', 'untitled')}' в папке: {project_path}"
                }
        except Exception as e:
            logger.error(f"[CodeAgent] Ошибка парсинга JSON: {e}")
            # Если парсинг не удался, возвращаем текстовый ответ
            return {
                "domain": self.domain,
                "success": True,
                "project_created": False,
                "response": f"Генерация проекта: {response}",
                "raw_response": response
            }
        
        return result
    
    async def _regenerate_project(self, description: str) -> Dict[str, Any]:
        """Перегенерация проекта если первая попытка не удалась"""
        try:
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=self.system_prompt,
                user_prompt=f"Создай проект: {description}. ВАЖНО: верни ТОЛЬКО валидный JSON без лишнего текста!"
            )
            return self._process_response(response, description)
        except Exception as e:
            logger.error(f"[CodeAgent] Ошибка повторной генерации: {e}")
            return {
                "domain": self.domain,
                "success": False,
                "error": str(e),
                "response": "Не удалось создать проект"
            }
    
    def _display_created_files(self, project_data: Dict[str, Any]) -> None:
        """Показывает созданные файлы красиво и понятно."""
        print("\n" + "="*60)
        print(f"📁 ПРОЕКТ: {project_data.get('project_name', 'Untitled')}")
        print(f"📝 {project_data.get('description', 'Нет описания')}")
        print("="*60)
        
        files = project_data.get('files', {})
        for filename, content in files.items():
            print(f"\n📄 {filename}:")
            print("-" * 40)
            # Показываем первые 10 строк, если файл большой
            lines = content.split('\n')
            if len(lines) > 15:
                print('\n'.join(lines[:10]))
                print(f"\n... (ещё {len(lines)-10} строк) ...")
                print('\n'.join(lines[-3:]))
            else:
                print(content)
            print("-" * 40)
            
        if 'run_command' in project_data:
            print(f"\n🚀 Запуск: {project_data['run_command']}")
        print("\n" + "="*60 + "\n")

class MedicineSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("medicine", "Ты — опытный врач. Предоставляй медицинскую информацию.")

class PoetrySpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("poetry", "Ты — талантливый поэт. Создавай красивые стихи.")

class NatureSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("nature", "Ты — эколог. Отвечай на вопросы о природе.")

class RoboticsSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("robotics", "Ты — инженер-робототехник. Отвечай о роботах.")

class EngineeringSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("engineering", "Ты — опытный инженер. Решай технические задачи.")

class GeneralKnowledgeAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("general", "Ты — универсальный помощник. Отвечай на любые вопросы.")
class MasterOrchestrator:
    def __init__(self):
        self.domain_agents = {
            'code': CodeSpecialistAgent(),
            'medicine': MedicineSpecialistAgent(),
            'poetry': PoetrySpecialistAgent(),
            'nature': NatureSpecialistAgent(),
            'robotics': RoboticsSpecialistAgent(),
            'engineering': EngineeringSpecialistAgent(),
            'general': GeneralKnowledgeAgent()
        }
        
    async def classify_request(self, description: str) -> str:
        """Умная классификация запросов для выбора правильного агента"""
        try:
            classification_prompt = f"""
Определи к какой области относится этот запрос:

"{description}"

Возможные области:
- code (программирование, создание приложений)
- medicine (медицина, здоровье)
- poetry (поэзия, литература)
- nature (природа, экология)
- robotics (робототехника)
- engineering (инженерия)
- general (все остальное)

Ответь ОДНИМ СЛОВОМ - названием области:
"""
            
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt="Отвечай ТОЛЬКО одним словом - названием области. Никаких объяснений, JSON или лишнего текста.",
                user_prompt=classification_prompt
            )
            
            # Очищаем ответ от лишних символов и JSON
            domain = self._extract_domain_from_response(response)
            
            if domain in self.domain_agents:
                logger.info(f"🎯 Классифицирован как: {domain}")
                return domain
            else:
                logger.info(f"⚠️ Неизвестная область '{domain}', использую 'general'")
                return 'general'
                
        except Exception as e:
            logger.error(f"Ошибка классификации: {e}")
            return 'general'
    
    def _extract_domain_from_response(self, response: str) -> str:
        """Извлекает область из ответа, очищая от JSON и лишнего текста"""
        if not response:
            return 'general'
            
        response = response.strip().lower()
        
        # Если ответ в формате JSON, извлекаем значение
        if '{' in response or '[' in response:
            # Пытаемся найти область в JSON
            for domain in ['code', 'medicine', 'poetry', 'nature', 'robotics', 'engineering', 'general']:
                if domain in response:
                    return domain
            return 'general'
        
        # Простое извлечение ключевых слов
        import re
        # Ищем слово из списка областей
        for domain in ['code', 'medicine', 'poetry', 'nature', 'robotics', 'engineering', 'general']:
            if domain in response:
                return domain
                
        # Если ничего не нашли, возвращаем первое слово
        words = re.findall(r'[a-z]+', response)
        if words and words[0] in ['code', 'medicine', 'poetry', 'nature', 'robotics', 'engineering', 'general']:
            return words[0]
            
        return 'general'
    
    async def delegate_task(self, description: str, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Делегирует задачу подходящему специалисту"""
        # Классифицируем запрос
        domain = await self.classify_request(description)
        
        # Выбираем агента
        selected_agent = self.domain_agents[domain]
        
        logger.info(f"🚀 Мастер-оркестратор делегирует задачу '{description}' агенту области: {domain}")
        
        # Выполняем задачу
        result = await selected_agent.execute_task(description, task_data)
        
        # Добавляем информацию о делегировании
        result["orchestrator_info"] = {
            "classified_as": domain,
            "agent_type": type(selected_agent).__name__,
            "description": description
        }
        
        return result

async def universal_agent_system(state: Dict[str, Any], task: Dict[str, Any]) -> Dict[str, Any]:
    """Универсальная система агентов для любых задач"""
    task_id = task["id"]
    description = task["description"]
    
    logger.info(f"[UniversalAgent] 🌟 Начал задачу {task_id}: '{description}'")
    
    # Получаем контекст
    current_context = ""
    if "working_memory" in state and state["working_memory"]:
        current_context = state["working_memory"].get_full_context()
        logger.info(f"UniversalAgent видит полный контекст ({len(current_context)} символов)")
        # Показываем последние 500 символов вместо первых 200
        logger.info(f"Последние данные контекста: ...{current_context[-500:]}")
    else:
        logger.info("UniversalAgent видит контекст: Рабочая память пуста.")
    
    # Создаём мастер-агента
    master = MasterOrchestrator()
    
    # Делегируем задачу
    result = await master.delegate_task(description, {
        "task_id": task_id,
        "context": current_context
    })
    
    # Добавляем в рабочую память
    if "working_memory" in state and state["working_memory"]:
        state["working_memory"].add_entry(
            source=f"UniversalAgent-{result.get('domain', 'unknown')}", 
            content=result.get('response', str(result)), 
            data_type="universal_response"
        )
    
    logger.info(f"✅ Задача {task_id} выполнена агентом домена: {result.get('domain', 'unknown')}")
    
    return {
        "task_id": task_id, 
        "result": {
            "message": f"Задача выполнена специализированным агентом ({result.get('domain', 'unknown')})",
            "domain": result.get('domain', 'unknown'),
            "response": result.get('response', ''),
            "success": result.get('success', False),
            **result
        }
    }

# --- MAPPING ---
AGENT_MAPPING = {
    "UniversalAgent": universal_agent_system,
    "CodeGenerator": universal_agent_system,  # Backward compatibility
    "CodeReviewer": universal_agent_system,
    "TestGenerator": universal_agent_system,
    "CodeExecutor": universal_agent_system,
    "ReportGenerator": universal_agent_system
}
