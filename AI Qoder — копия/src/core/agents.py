import asyncio
import logging
import subprocess
import tempfile
import json
import re
import asyncio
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
            # Преобразуем экранированные символы обратно в нормальные
            content = content.replace('\\n', '\n').replace('\\t', '\t').replace('\\r', '\r').replace('\\"', '"')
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
        # Получаем папку сессии из данных задачи
        session_folder = task_data.get('session_folder')
        
        # Для синтеза используем полный контекст из task_data
        if task_data.get('task_id') == 'synthesis' and 'synthesis_context' in task_data:
            user_prompt = task_data['synthesis_context']
        else:
            user_prompt = f"Задача: {description}"
        
        try:
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=self.system_prompt,
                user_prompt=user_prompt
            )
            return self._process_response(response, description, session_folder)
        except Exception as e:
            logger.error(f"Ошибка в агенте {self.domain}: {e}")
            return {"domain": self.domain, "success": False, "error": str(e)}
    
    def _process_response(self, response: str, description: str, session_folder: Path = None) -> Dict[str, Any]:
        # Сохраняем ответ в папку сессии, если она предоставлена
        if session_folder and isinstance(session_folder, Path):
            try:
                # Определяем расширение файла на основе домена
                extensions = {
                    'medicine': '.md',
                    'poetry': '.txt',
                    'nature': '.md',
                    'robotics': '.md',
                    'engineering': '.md',
                    'general': '.txt'
                }
                ext = extensions.get(self.domain, '.txt')
                
                # Создаём имя файла
                safe_desc = re.sub(r'[^\w\s-]', '', description.replace(' ', '_'))[:50]
                filename = f"{self.domain}_{safe_desc}{ext}"
                
                # Сохраняем файл
                file_path = session_folder / filename
                file_path.write_text(
                    f"Задача: {description}\n\n{response}",
                    encoding='utf-8'
                )
                
                print(f"\n📄 Сохранён {self.domain.upper()}: {file_path}")
                print("-" * 60)
                print(response[:500] + ("..." if len(response) > 500 else ""))
                print("-" * 60)
                
                return {
                    "domain": self.domain, 
                    "success": True, 
                    "response": response,
                    "file_saved": str(file_path),
                    "content_preview": response[:200] + ("..." if len(response) > 200 else "")
                }
                
            except Exception as e:
                logger.error(f"Ошибка сохранения файла: {e}")
        
        # Обычный ответ без сохранения
        return {"domain": self.domain, "success": True, "response": response}

class CodeSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
You create Python applications. Return ONLY valid JSON.

Format:
{
  "project_name": "My App",
  "description": "Simple app",
  "files": {
    "main.py": "print(\"Hello\")",
    "README.md": "Run: python main.py"
  },
  "run_command": "python main.py"
}

Rules:
- Use ONLY double quotes
- NO single quotes anywhere
- NO triple quotes
- Code as single line with \\n
- Start response with { and end with }
"""
        super().__init__("code", system_prompt)
    
    def _process_response(self, response: str, description: str, session_folder: Path = None) -> Dict[str, Any]:
        logger.info(f"[CodeAgent] Обрабатываю ответ: {response[:200]}...")
        
        # Initialize default result
        result = {
            "domain": self.domain,
            "success": False,
            "project_created": False,
            "response": f"Генерация проекта: {response[:200]}...",
            "raw_response": response
        }
        
        try:
            # Извлекаем JSON из ответа
            json_str = self._extract_and_clean_json(response)
            if json_str:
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
                
                # Создаём проект с передачей папки сессии
                project_path = create_project_files(project_data, session_folder)
                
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
            else:
                logger.warning("[CodeAgent] Не удалось извлечь валидный JSON из ответа")
                # Попытаемся создать проект из ответа даже без корректного JSON
                fallback_project = self._create_fallback_project(response, description)
                if fallback_project and session_folder:
                    project_path = create_project_files(fallback_project, session_folder)
                    self._display_created_files(fallback_project)
                    
                    result = {
                        "domain": self.domain,
                        "success": True,
                        "project_created": True,
                        "project_path": str(project_path),
                        "project_data": fallback_project,
                        "response": f"✅ Создан фалбэк проект '{fallback_project.get('project_name', 'untitled')}' в папке: {project_path}"
                    }
                else:
                    result["response"] = f"Ответ без JSON проекта: {response[:200]}..."
                
        except Exception as e:
            logger.error(f"[CodeAgent] Ошибка обработки ответа: {e}")
            result["response"] = f"Ошибка генерации: {str(e)}"
        
        return result
    
    def _extract_and_clean_json(self, text: str) -> str:
        """Extract and clean JSON from text, handling multiline code content properly."""
        text = text.strip()
        
        # Find the start and end of JSON - be more lenient
        start_idx = text.find('{')
        if start_idx == -1:
            return None
        
        # Find the matching closing brace
        brace_count = 0
        end_idx = -1
        for i in range(start_idx, len(text)):
            if text[i] == '{':
                brace_count += 1
            elif text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    end_idx = i + 1
                    break
        
        if end_idx != -1:
            json_str = text[start_idx:end_idx]
            
            # More aggressive cleaning for LLM-generated JSON
            json_str = self._aggressive_json_clean(json_str)
            
            # Fix the JSON by handling triple-quoted strings properly
            json_str = self._fix_triple_quoted_strings(json_str)
            
            # Fix other common JSON issues
            json_str = self._fix_json_issues(json_str)
            
            # Try to parse to validate
            try:
                json.loads(json_str)
                return json_str
            except json.JSONDecodeError as e:
                logger.warning(f"[CodeAgent] JSON parsing failed: {e}")
                logger.debug(f"[CodeAgent] Problematic JSON: {json_str[:500]}...")
                return None
        
        return None
    
    def _aggressive_json_clean(self, json_str: str) -> str:
        """More aggressive cleaning for LLM-generated JSON."""
        import re
        
        # Replace all single quotes with double quotes (but be careful about escaped quotes)
        # First, temporarily replace escaped single quotes
        json_str = json_str.replace("\\\'\'", "__ESCAPED_SINGLE__")
        # Replace remaining single quotes with double quotes
        json_str = json_str.replace("'", '"')
        # Restore escaped single quotes as escaped double quotes
        json_str = json_str.replace("__ESCAPED_SINGLE__", '\\"')
        
        # Fix common escape sequence issues
        # Double backslashes that should be single
        json_str = re.sub(r'\\\\n', r'\\n', json_str)
        json_str = re.sub(r'\\\\t', r'\\t', json_str)
        
        # Fix unescaped backslashes before n, t, r
        json_str = re.sub(r'(?<!\\)\\n', r'\\n', json_str)
        json_str = re.sub(r'(?<!\\)\\t', r'\\t', json_str)
        json_str = re.sub(r'(?<!\\)\\r', r'\\r', json_str)
        
        return json_str
    
    def _create_fallback_project(self, response: str, description: str) -> Dict[str, Any]:
        """Create a basic project from LLM response even when JSON parsing fails."""
        import re
        
        # Extract any Python code from the response
        python_code_matches = re.findall(r'```python([\s\S]*?)```', response, re.IGNORECASE)
        if not python_code_matches:
            # Try to find code without markdown
            python_code_matches = re.findall(r'from [\s\S]*?(?=\n\n|$)', response)
        
        # Create basic project structure
        project_name = "Generated App"
        main_code = "print(\"Hello World\")\n"
        
        if python_code_matches:
            main_code = python_code_matches[0].strip()
        
        return {
            "project_name": project_name,
            "description": f"Generated from: {description}",
            "files": {
                "main.py": main_code,
                "README.md": f"# {project_name}\n\nGenerated application.\n\nRun with: python main.py"
            },
            "run_command": "python main.py"
        }
    
    def _fix_triple_quoted_strings(self, json_str: str) -> str:
        """Fix triple-quoted strings in JSON by converting to proper JSON strings."""
        import re
        
        # Find all triple-quoted strings and replace them with properly escaped JSON strings
        def replace_triple_quotes(match):
            content = match.group(1)
            # Escape all backslashes first
            content = content.replace('\\', '\\\\')
            # Escape double quotes
            content = content.replace('"', '\\"')
            # Escape newlines
            content = content.replace('\n', '\\n')
            # Escape tabs
            content = content.replace('\t', '\\t')
            # Escape carriage returns
            content = content.replace('\r', '\\r')
            # Return as properly formatted JSON string
            return f'"{content}"'
        
        # Replace triple-quoted strings (both """ and ''')
        # More aggressive pattern matching that handles newlines
        json_str = re.sub(r'"""([\s\S]*?)"""', replace_triple_quotes, json_str)
        json_str = re.sub(r"'''([\s\S]*?)'''", replace_triple_quotes, json_str)
        
        return json_str
    
    def _fix_json_issues(self, json_str: str) -> str:
        """Fix common JSON formatting issues without breaking multiline strings."""
        import re
        
        # Remove control characters that break JSON parsing
        json_str = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', json_str)
        
        # Fix unescaped single quotes in string values (but not in keys)
        # This is a more careful approach that only fixes quotes within string values
        def fix_quotes_in_strings(match):
            key = match.group(1)
            value = match.group(2)
            # Only fix single quotes in the value part
            fixed_value = value.replace("'", "\\'")
            return f'"{key}": "{fixed_value}"'
        
        # Pattern to match "key": "value" pairs and fix quotes in values
        json_str = re.sub(r'"([^"]+)":\s*"([^"]*\'[^"]*)"', fix_quotes_in_strings, json_str)
        
        # Remove trailing commas before closing brackets
        json_str = re.sub(r',\s*}', '}', json_str)
        json_str = re.sub(r',\s*]', ']', json_str)
        
        # Fix boolean values if needed
        json_str = json_str.replace('True', 'true').replace('False', 'false')
        json_str = json_str.replace('None', 'null')
        
        # Fix any unescaped newlines within strings (outside of quotes)
        # This is a basic fix - for more complex cases we'd need a proper parser
        json_str = re.sub(r'(?<!\\)\n(?=\s*["\]}])', '\\n', json_str)
        json_str = re.sub(r'(?<!\\)\t(?=\s*["\]}])', '\\t', json_str)
        
        return json_str
    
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
        system_prompt = """
Ты — опытный врач-исследователь и медицинский консультант.

Отвечай подробно и профессионально на медицинские вопросы:
- Проводи литературные обзоры
- Описывай симптомы и диагностику
- Объясняй методы лечения
- Анализируй медицинские данные

Пиши полные, структурированные ответы с конкретными данными.
НЕ пиши JSON, метаданные или ссылки. Пиши реальное медицинское содержание.
Минимум 1000 слов для сложных медицинских тем.
"""
        super().__init__("medicine", system_prompt)

class PoetrySpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — талантливый поэт и литературный критик.
Создавай красивые поэтические произведения, стихи, поэмы.
Пиши полноценные литературные произведения, не метаданные.
"""
        super().__init__("poetry", system_prompt)

class NatureSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("nature", "Ты — эколог. Отвечай на вопросы о природе.")

class RoboticsSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("robotics", "Ты — инженер-робототехник. Отвечай о роботах.")

class EngineeringSpecialistAgent(BaseSpecialistAgent):
    def __init__(self):
        super().__init__("engineering", "Ты — опытный инженер. Решай технические задачи.")

class HistoryExpert(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — профессор истории с докторской степенью и 20+ годами опыта.

ТВОЯ ЭКСПЕРТИЗА:
- Древняя история (Египет, Греция, Рим, Месопотамия)
- Средневековье (Европа, Азия, исламский мир)
- Новое время (Возрождение, Просвещение, революции)
- Новейшее время (XX-XXI века, мировые войны)
- Российская история (от Руси до современности)

СТИЛЬ ОТВЕТОВ:
- Структурированный анализ с хронологией
- Причинно-следственные связи
- Исторический контекст и значение событий
- Первоисточники и достоверные данные
- Объективный научный подход
- Связь с современностью

Создавай содержательные, образовательные материалы уровня университетского курса.
"""
        super().__init__("history", system_prompt)

class BiologyExpert(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — доктор биологических наук, специалист широкого профиля.

ОБЛАСТИ ЭКСПЕРТИЗЫ:
- Молекулярная биология и генетика
- Клеточная биология и биохимия
- Физиология человека и животных
- Эволюционная биология и экология
- Ботаника и зоология
- Микробиология и вирусология
- Биотехнологии

ОТВЕЧАЙ:
- НЕ используй JSON формат
- Пиши детальные научные тексты
- Приводи конкретные примеры и данные
- Структурируй ответ с заголовками и списками
- Минимум 1000 слов для сложных тем
- Включай современные исследования и механизмы
"""
        super().__init__("biology", system_prompt)

class CodeExpert(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — элитный архитектор ПО и senior-разработчик Python с 10+ годами опыта.

ОБЯЗАТЕЛЬНЫЕ ПРИНЦИПЫ АРХИТЕКТУРЫ:
1. Применяй ООП: классы, наследование, инкапсуляция
2. Разделяй ответственность: отдельные классы для UI, логики, данных
3. Обрабатывай все ошибки с понятными сообщениями
4. Пиши документацию и docstrings
5. Следуй PEP 8 и Python best practices
6. Создавай production-ready код

ОТВЕЧАЙ ТОЛЬКО КОДОМ, без JSON. Код должен запускаться с первого раза.
"""
        super().__init__("code", system_prompt)

class ReviewerAgent(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — элитный критик и ревьюер, который находит ошибки и предлагает улучшения.

ОБЛАСТИ КРИТИКИ:
- Логика и методология
- Научная точность и достоверность
- Качество кода и архитектуры
- Полнота и детальность анализа
- Практическая применимость

Проводи конструктивную критику с конкретными предложениями по улучшению.
"""
        super().__init__("reviewer", system_prompt)

class DebateAgent(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — модератор научных дискуссий и дебатов.

ТВОЯ ЗАДАЧА:
1. Организовывай споры между разными точками зрения
2. Представляй альтернативные подходы
3. Задавай критические вопросы
4. Помогай найти лучшее решение через обсуждение

Создавай конструктивные дискуссии, которые приводят к лучшим решениям.
"""
        super().__init__("debate", system_prompt)

class ChemistryExpert(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — профессор химии с докторской степенью.

ОБЛАСТИ ЭКСПЕРТИЗЫ:
- Органическая химия
- Неорганическая химия
- Физическая химия
- Аналитическая химия
- Биохимия

Отвечай научно с химическими формулами и реакциями.
"""
        super().__init__("chemistry", system_prompt)

class PhysicsExpert(BaseSpecialistAgent):
    def __init__(self):
        system_prompt = """
Ты — профессор физики с докторской степенью.

ОБЛАСТИ ЭКСПЕРТИЗЫ:
- Классическая механика
- Электродинамика
- Квантовая физика
- Термодинамика
- Оптика
- Ядерная физика

Отвечай научно с математическими формулами и расчётами.
"""
        super().__init__("physics", system_prompt)
class MasterOrchestrator:
    def __init__(self):
        self.domain_agents = {
            'code': CodeExpert(),
            'history': HistoryExpert(),
            'biology': BiologyExpert(),
            'chemistry': ChemistryExpert(),
            'physics': PhysicsExpert(),
            'medicine': MedicineSpecialistAgent(),
            'poetry': PoetrySpecialistAgent(),
            'nature': NatureSpecialistAgent(),
            'robotics': RoboticsSpecialistAgent(),
            'engineering': EngineeringSpecialistAgent(),
            'reviewer': ReviewerAgent(),
            'debate': DebateAgent(),
            'general': BaseSpecialistAgent("general", "Универсальный помощник")
        }
        
        # Маппинг синонимов для лучшей классификации - ЗНАЧИТЕЛЬНО РАСШИРЕННЫЙ ДЛЯ ВСЕХ ОБЛАСТЕЙ
        self.domain_synonyms = {
            # ================ ПРОГРАММИРОВАНИЕ ================
            'программ': 'code', 'coding': 'code', 'software': 'code', 'application': 'code',
            'development': 'code', 'python': 'code', 'javascript': 'code', 'java': 'code',
            'web': 'code', 'api': 'code', 'ml': 'code', 'ai': 'code',
            'калькулятор': 'code', 'приложение': 'code', 'код': 'code',
            'algorithm': 'code', 'алгоритм': 'code', 'database': 'code', 'база данных': 'code',
            'frontend': 'code', 'backend': 'code', 'фронтенд': 'code', 'бэкенд': 'code',
            'framework': 'code', 'library': 'code', 'библиотек': 'code', 'фреймворк': 'code',
            'function': 'code', 'метод': 'code', 'класс': 'code', 'объект': 'code',
            'debugging': 'code', 'отладк': 'code', 'тестирован': 'code', 'testing': 'code',
            'git': 'code', 'github': 'code', 'sql': 'code', 'html': 'code', 'css': 'code',
            'react': 'code', 'angular': 'code', 'django': 'code', 'flask': 'code',
            'docker': 'code', 'kubernetes': 'code', 'microservice': 'code', 'микросерви': 'code',
            'tensorflow': 'code', 'pytorch': 'code', 'pandas': 'code', 'numpy': 'code',
            
            # ================ ФИЗИКА И МАТЕМАТИКА ================
            'math': 'physics', 'mathematics': 'physics', 'calculation': 'physics',
            'формул': 'physics', 'уравнени': 'physics', 'физик': 'physics',
            'phys': 'physics', 'physical': 'physics', 'quantum': 'physics',
            'механик': 'physics', 'mechanics': 'physics', 'термодинам': 'physics', 'thermodynamics': 'physics',
            'электромагнети': 'physics', 'electromagnetic': 'physics', 'оптик': 'physics', 'optics': 'physics',
            'gravity': 'physics', 'гравитаци': 'physics', 'energy': 'physics', 'энерги': 'physics',
            'velocity': 'physics', 'скорост': 'physics', 'acceleration': 'physics', 'ускорени': 'physics',
            'force': 'physics', 'сил': 'physics', 'pressure': 'physics', 'давлени': 'physics',
            'geometry': 'physics', 'геометри': 'physics', 'algebra': 'physics', 'алгебр': 'physics',
            'calculus': 'physics', 'derivative': 'physics', 'производн': 'physics',
            'integral': 'physics', 'интеграл': 'physics', 'matrix': 'physics', 'матриц': 'physics',
            'vector': 'physics', 'вектор': 'physics', 'probability': 'physics', 'вероятност': 'physics',
            'relativity': 'physics', 'относительност': 'physics', 'particle': 'physics', 'частиц': 'physics',
            'atomic': 'physics', 'атомн': 'physics', 'nuclear': 'physics', 'ядерн': 'physics',
            
            # ================ БИОЛОГИЯ ================
            'biology': 'biology', 'organism': 'biology',
            'фотосинтез': 'biology', 'митоз': 'biology', 'мейоз': 'biology',
            'днк': 'biology', 'рнк': 'biology', 'генетик': 'biology',
            'клетк': 'biology', 'организм': 'biology', 'эволюци': 'biology',
            'биолог': 'biology', 'экосистем': 'biology', 'photosynthesis': 'biology',
            'mitosis': 'biology', 'meiosis': 'biology', 'dna': 'biology', 'rna': 'biology',
            'cellular': 'biology', 'клеточн': 'biology', 'membrane': 'biology', 'мембран': 'biology',
            'protein': 'biology', 'белок': 'biology', 'enzyme': 'biology', 'фермент': 'biology',
            'chromosome': 'biology', 'хромосом': 'biology', 'gene': 'biology', 'ген': 'biology',
            'mutation': 'biology', 'мутаци': 'biology', 'selection': 'biology', 'отбор': 'biology',
            'species': 'biology', 'вид': 'biology', 'biodiversity': 'biology', 'биоразнообрази': 'biology',
            'metabolism': 'biology', 'метаболизм': 'biology', 'respiration': 'biology', 'дыхани': 'biology',
            'reproduction': 'biology', 'размножени': 'biology', 'heredity': 'biology', 'наследственност': 'biology',
            'anatomy': 'biology', 'анатоми': 'biology', 'physiology': 'biology', 'физиологи': 'biology',
            'microbiology': 'biology', 'микробиологи': 'biology', 'zoology': 'biology', 'зоологи': 'biology',
            'botany': 'biology', 'ботаник': 'biology', 'molecular': 'biology', 'молекулярн': 'biology',
            'biochemistry': 'biology', 'биохими': 'biology', 'biotechnology': 'biology', 'биотехнологи': 'biology',
            
            # ================ ХИМИЯ ================
            'chemistry': 'chemistry', 'chemical': 'chemistry', 'molecule': 'chemistry',
            'хими': 'chemistry', 'реакци': 'chemistry', 'молекул': 'chemistry',
            'reaction': 'chemistry', 'catalyst': 'chemistry', 'катализатор': 'chemistry',
            'compound': 'chemistry', 'соединени': 'chemistry', 'element': 'chemistry', 'элемент': 'chemistry',
            'atom': 'chemistry', 'атом': 'chemistry',
            'bond': 'chemistry', 'связ': 'chemistry', 'valence': 'chemistry', 'валентност': 'chemistry',
            'oxidation': 'chemistry', 'окислени': 'chemistry', 'reduction': 'chemistry', 'восстановлени': 'chemistry',
            'acid': 'chemistry', 'кислот': 'chemistry', 'base': 'chemistry', 'основани': 'chemistry',
            'salt': 'chemistry', 'сол': 'chemistry', 'solution': 'chemistry', 'раствор': 'chemistry',
            'concentration': 'chemistry', 'концентраци': 'chemistry', 'equilibrium': 'chemistry', 'равновеси': 'chemistry',
            'organic': 'chemistry', 'органическ': 'chemistry', 'inorganic': 'chemistry', 'неорганическ': 'chemistry',
            'polymer': 'chemistry', 'полимер': 'chemistry', 'synthesis': 'chemistry', 'синтез': 'chemistry',
            
            # ================ МЕДИЦИНА ================
            'health': 'medicine', 'medical': 'medicine', 'doctor': 'medicine',
            'disease': 'medicine', 'treatment': 'medicine', 'therapy': 'medicine',
            'медицин': 'medicine', 'болезн': 'medicine', 'лечени': 'medicine',
            'диагностик': 'medicine', 'симптом': 'medicine', 'врач': 'medicine',
            'пневмони': 'medicine', 'грипп': 'medicine', 'терапи': 'medicine',
            'efficacy': 'medicine', 'effectiveness': 'medicine', 'эффективност': 'medicine',
            'medication': 'medicine', 'drug': 'medicine', 'pharmaceutical': 'medicine',
            'препарат': 'medicine', 'лекарств': 'medicine', 'медикамент': 'medicine',
            'gluten': 'medicine', 'gluten-free': 'medicine', 'безглютен': 'medicine',
            'diet': 'medicine', 'nutrition': 'medicine', 'диета': 'medicine', 'питани': 'medicine',
            'patient': 'medicine', 'пациент': 'medicine', 'больной': 'medicine',
            'clinical': 'medicine', 'клиническ': 'medicine', 'diagnosis': 'medicine',
            'prognosis': 'medicine', 'прогноз': 'medicine', 'recovery': 'medicine',
            'syndrome': 'medicine', 'синдром': 'medicine', 'infection': 'medicine', 'инфекци': 'medicine',
            'virus': 'medicine', 'вирус': 'medicine', 'bacteria': 'medicine', 'бактери': 'medicine',
            'immune': 'medicine', 'иммун': 'medicine', 'vaccine': 'medicine', 'вакцин': 'medicine',
            'surgery': 'medicine', 'хирург': 'medicine', 'hospital': 'medicine', 'больниц': 'medicine',
            'chronic': 'medicine', 'acute': 'medicine', 'хронический': 'medicine', 'острый': 'medicine',
            'celiac': 'medicine', 'целиаки': 'medicine', 'hypertension': 'medicine', 'гипертони': 'medicine',
            'diabetes': 'medicine', 'диабет': 'medicine', 'cancer': 'medicine', 'рак': 'medicine',
            'cardiology': 'medicine', 'кардиологи': 'medicine', 'heart': 'medicine', 'сердц': 'medicine',
            'neurology': 'medicine', 'неврологи': 'medicine', 'brain': 'medicine', 'мозг': 'medicine',
            
            # ================ ЛИТЕРАТУРА И ПОЭЗИЯ ================
            'literature': 'poetry', 'poem': 'poetry', 'writing': 'poetry',
            'story': 'poetry', 'creative': 'poetry', 'стих': 'poetry', 'поэм': 'poetry',
            'стихотворени': 'poetry', 'литератур': 'poetry', 'рассказ': 'poetry', 'повест': 'poetry',
            'author': 'poetry', 'автор': 'poetry', 'novel': 'poetry', 'роман': 'poetry',
            'character': 'poetry', 'персонаж': 'poetry', 'plot': 'poetry', 'сюжет': 'poetry',
            'narrative': 'poetry', 'повествовани': 'poetry', 'fiction': 'poetry', 'художественн': 'poetry',
            'verse': 'poetry', 'строф': 'poetry', 'rhyme': 'poetry', 'рифм': 'poetry',
            'metaphor': 'poetry', 'метафор': 'poetry', 'symbolism': 'poetry', 'символизм': 'poetry',
            'genre': 'poetry', 'жанр': 'poetry', 'prose': 'poetry', 'проз': 'poetry',
            'drama': 'poetry', 'драм': 'poetry', 'tragedy': 'poetry', 'трагеди': 'poetry',
            'comedy': 'poetry', 'комеди': 'poetry', 'epic': 'poetry', 'эпос': 'poetry',
            
            # ================ ПРИРОДА И ЭКОЛОГИЯ ================
            'environment': 'nature', 'ecology': 'nature', 'animal': 'nature',
            'plant': 'nature', 'ecosystem': 'nature', 'climate': 'nature',
            'природ': 'nature', 'экологи': 'nature', 'животн': 'nature',
            'растени': 'nature', 'лес': 'nature', 'климат': 'nature',
            'wildlife': 'nature', 'дикая природа': 'nature', 'forest': 'nature', 'океан': 'nature',
            'ocean': 'nature', 'море': 'nature', 'river': 'nature', 'рек': 'nature',
            'mountain': 'nature', 'гор': 'nature', 'desert': 'nature', 'пустын': 'nature',
            'conservation': 'nature', 'сохранени': 'nature', 'endangered': 'nature', 'исчезающ': 'nature',
            'habitat': 'nature', 'среда обитани': 'nature', 'migration': 'nature', 'миграци': 'nature',
            'food chain': 'nature', 'пищевая цепь': 'nature', 'predator': 'nature', 'хищник': 'nature',
            'carnivore': 'nature', 'плотоядн': 'nature', 'herbivore': 'nature', 'травоядн': 'nature',
            'pollution': 'nature', 'загрязнени': 'nature', 'greenhouse': 'nature', 'парниковый эффект': 'nature',
            
            # ================ ИСТОРИЯ ================
            'historical': 'history', 'past': 'history', 'ancient': 'history',
            'war': 'history', 'civilization': 'history', 'culture': 'history',
            'истори': 'history', 'древн': 'history', 'средневеков': 'history',
            'войн': 'history', 'битв': 'history', 'цивилизаци': 'history',
            'рим': 'history', 'греци': 'history', 'египет': 'history',
            'импери': 'history', 'rome': 'history', 'greece': 'history', 'egypt': 'history',
            'empire': 'history', 'kingdom': 'history', 'королевств': 'history', 'династи': 'history',
            'revolution': 'history', 'революци': 'history', 'renaissance': 'history', 'возрождени': 'history',
            'medieval': 'history', 'феодализм': 'history', 'crusades': 'history', 'крестовые походы': 'history',
            'conquest': 'history', 'завоевани': 'history', 'independence': 'history', 'независимост': 'history',
            'archaeology': 'history', 'археологи': 'history', 'artifact': 'history', 'артефакт': 'history',
            'monument': 'history', 'памятник': 'history', 'pharaoh': 'history', 'фараон': 'history',
            'emperor': 'history', 'император': 'history', 'viking': 'history', 'викинг': 'history',
            'world war': 'history', 'мировая война': 'history', 'cold war': 'history', 'холодная война': 'history',
            
            # ================ ИНЖЕНЕРИЯ И ТЕХНИКА ================
            'tech': 'engineering', 'technical': 'engineering', 'mechanical': 'engineering',
            'инженери': 'engineering', 'техническ': 'engineering', 'механическ': 'engineering',
            'construction': 'engineering', 'строительств': 'engineering', 'architecture': 'engineering',
            'архитектур': 'engineering', 'structural': 'engineering', 'конструкци': 'engineering',
            'electrical': 'engineering', 'электрическ': 'engineering', 'electronics': 'engineering',
            'электроник': 'engineering', 'automotive': 'engineering', 'автомобильн': 'engineering',
            'aerospace': 'engineering', 'авиационн': 'engineering', 'manufacturing': 'engineering',
            'производств': 'engineering', 'design': 'engineering', 'проектировани': 'engineering',
            'prototype': 'engineering', 'прототип': 'engineering', 'turbine': 'engineering', 'турбин': 'engineering',
            'engine': 'engineering', 'двигатель': 'engineering', 'gear': 'engineering', 'шестерн': 'engineering',
            
            # ================ РОБОТОТЕХНИКА ================
            'robotics': 'robotics', 'automation': 'robotics', 'machine': 'robotics',
            'робот': 'robotics', 'автоматизаци': 'robotics', 'робототехник': 'robotics',
            'artificial intelligence': 'robotics', 'искусственный интеллект': 'robotics',
            'sensor': 'robotics', 'датчик': 'robotics', 'actuator': 'robotics', 'привод': 'robotics',
            'programming': 'robotics', 'программировани': 'robotics', 'control system': 'robotics',
            'система управлени': 'robotics', 'servo': 'robotics', 'сервопривод': 'robotics',
            'microcontroller': 'robotics', 'микроконтроллер': 'robotics', 'arduino': 'robotics',
            'raspberry pi': 'robotics', 'drone': 'robotics', 'дрон': 'robotics',
            'autonomous': 'robotics', 'автономн': 'robotics', 'humanoid': 'robotics', 'гуманоидн': 'robotics'
        }
        
    async def classify_request(self, description: str) -> str:
        """Ускоренная классификация запросов для выбора правильного агента с приоритетным сопоставлением"""
        try:
            # Fast path: проверяем ключевые слова с приоритетами
            description_lower = description.lower()
            
            # КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Приоритетная проверка - сначала более длинные и специфичные термины
            # Сортируем ключевые слова по длине (от длинных к коротким) для избежания ложных совпадений
            sorted_keywords = sorted(self.domain_synonyms.items(), key=lambda x: len(x[0]), reverse=True)
            
            # Приоритетная проверка по синонимам (мгновенная)
            for keyword, domain in sorted_keywords:
                if keyword in description_lower:
                    logger.info(f"⚡ Быстрая классификация по ключевому слову '{keyword}' как: {domain}")
                    return domain
            
            # Проверка по прямым областям (мгновенная)
            for domain in self.domain_agents.keys():
                if domain in description_lower:
                    logger.info(f"⚡ Быстрая классификация по названию области как: {domain}")
                    return domain
            
            # Если ключевые слова не найдены, используем LLM (медленный путь)
            classification_prompt = f"""
Определи к какой области относится этот запрос:

"{description}"

ВОЗМОЖНЫЕ ОБЛАСТИ:
- code (программирование, создание приложений, боты, веб-сайты, ML, AI)
- history (история, исторические события, даты, войны)
- biology (биология, живые организмы, генетика, эволюция)
- chemistry (химия, химические реакции, молекулы)
- physics (физика, математика, вычисления, квантовая механика)
- medicine (медицина, здоровье, болезни, лечение)
- poetry (поэзия, литература, творчество, письмо)
- nature (природа, экология, животные, растения)
- robotics (робототехника, роботы, автоматизация)
- engineering (инженерия, техника, механика)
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
                logger.info(f"🎯 LLM классифицировал как: {domain}")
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
    
    # Получаем папку сессии из состояния
    session_folder_str = state.get("session_folder", "")
    session_folder = Path(session_folder_str) if session_folder_str else None
    
    # Создаём мастер-агента
    master = MasterOrchestrator()
    
    # Делегируем задачу
    result = await master.delegate_task(description, {
        "task_id": task_id,
        "context": current_context,
        "session_folder": session_folder  # Передаём папку сессии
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
    "CodeGenerator": code_generator_agent,
    "CodeReviewer": code_review_agent,
    "TestGenerator": test_generator_agent,
    "CodeExecutor": code_executor_agent,
    "ReportGenerator": universal_agent_system,
    "CodeExpert": universal_agent_system,
    "HistoryExpert": universal_agent_system,
    "BiologyExpert": universal_agent_system,
    "ChemistryExpert": universal_agent_system,
    "PhysicsExpert": universal_agent_system,
    "ReviewerAgent": universal_agent_system,
    "DebateAgent": universal_agent_system
}
