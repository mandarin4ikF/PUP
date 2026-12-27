import asyncio
import logging
import subprocess
import tempfile
import json
import re
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional
from src.core.context import CONTEXT
import sys
from dataclasses import dataclass
from datetime import datetime
import threading
from collections import defaultdict

logger = logging.getLogger(__name__)

# =====================================================================
# AGENT COORDINATION THROUGH SHARED CONTEXT SYSTEM
# =====================================================================

@dataclass
class CoordinationMessage:
    """Сообщение для координации между агентами."""
    id: str
    sender_agent: str
    recipient_agent: Optional[str]  # None для broadcast
    message_type: str  # "request", "response", "notification", "context_update"
    content: Dict[str, Any]
    timestamp: str  # ISO format string вместо datetime
    priority: int = 0  # 0 - низкий, 1 - средний, 2 - высокий
    requires_response: bool = False

class SharedContextBus:
    """Система разделяемого контекста и координации агентов."""
    
    def __init__(self):
        self._shared_state: Dict[str, Any] = {}
        self._active_agents: Dict[str, Dict[str, Any]] = {}
        self._message_queue: List[CoordinationMessage] = []
        self._coordination_history: List[CoordinationMessage] = []
        self._lock = threading.Lock()
        self._agent_capabilities: Dict[str, List[str]] = {}
        self._dependencies: Dict[str, List[str]] = defaultdict(list)
        
    def register_agent(self, agent_id: str, capabilities: List[str], agent_type: str = "specialist"):
        """Регистрирует агента в системе координации."""
        with self._lock:
            self._active_agents[agent_id] = {
                "type": agent_type,
                "capabilities": capabilities,
                "status": "ready",
                "last_activity": datetime.now().isoformat(),
                "current_task": None
            }
            self._agent_capabilities[agent_id] = capabilities
            logger.info(f"🤝 Агент {agent_id} зарегистрирован с возможностями: {capabilities}")
    
    def update_shared_context(self, key: str, value: Any, agent_id: str):
        """Обновляет разделяемый контекст с информацией о специализации"""
        with self._lock:
            # Добавляем информацию о домене агента
            agent_domain = agent_id.split('-')[0] if '-' in agent_id else 'unknown'
            
            self._shared_state[key] = {
                "value": value,
                "updated_by": agent_id,
                "agent_domain": agent_domain,
                "timestamp": datetime.now().isoformat(),
                "content_type": self._detect_content_type(value),
                "content_length": len(str(value))
            }
            
            # Уведомляем других агентов об обновлении с указанием специализации
            self._broadcast_context_update(key, value, agent_id, agent_domain)
            
            logger.info(f"🔄 Shared context updated: {key} by {agent_domain} agent ({agent_id})")
    
    def _detect_content_type(self, value: Any) -> str:
        """Определяет тип контента для лучшей координации"""
        if isinstance(value, str):
            content_lower = value.lower()
            if any(word in content_lower for word in ['стих', 'поэм', 'рифм', 'метафор']):
                return 'poetry'
            elif any(word in content_lower for word in ['днк', 'клетк', 'организм', 'биолог']):
                return 'biology'
            elif any(word in content_lower for word in ['истори', 'событи', 'цивилизаци']):
                return 'history'
            elif any(word in content_lower for word in ['код', 'функци', 'класс', 'алгоритм']):
                return 'code'
            else:
                return 'general'
        return 'data'
    
    def _broadcast_context_update(self, key: str, value: Any, sender_id: str, sender_domain: str):
        """Отправляет специализированное уведомление об обновлении контекста"""
        message = CoordinationMessage(
            id=f"ctx_update_{datetime.now().timestamp()}",
            sender_agent=sender_id,
            recipient_agent=None,  # broadcast
            message_type="context_update",
            content={
                "key": key, 
                "value_preview": str(value)[:200] + "..." if len(str(value)) > 200 else str(value),
                "sender_domain": sender_domain,
                "content_type": self._detect_content_type(value),
                "coordination_note": f"{sender_domain.upper()} агент обновил контекст: {key}"
            },
            timestamp=datetime.now().isoformat(),
            priority=1  # Средний приоритет для координации
        )
        self._message_queue.append(message)
    
    def get_shared_context(self, key: str = None) -> Any:
        """Получает разделяемый контекст."""
        with self._lock:
            if key:
                return self._shared_state.get(key, {}).get("value")
            return {k: v["value"] for k, v in self._shared_state.items()}
    
    def send_message(self, message: CoordinationMessage):
        """Отправляет сообщение через систему координации."""
        with self._lock:
            self._message_queue.append(message)
            self._coordination_history.append(message)
            logger.info(f"📨 Сообщение от {message.sender_agent} к {message.recipient_agent or 'ALL'}: {message.message_type}")
    
    def get_messages_for_agent(self, agent_id: str) -> List[CoordinationMessage]:
        """Получает сообщения для конкретного агента."""
        with self._lock:
            messages = []
            remaining_messages = []
            
            for msg in self._message_queue:
                if msg.recipient_agent == agent_id or msg.recipient_agent is None:
                    messages.append(msg)
                else:
                    remaining_messages.append(msg)
            
            self._message_queue = remaining_messages
            return sorted(messages, key=lambda x: x.priority, reverse=True)
    
    def _broadcast_context_update(self, key: str, value: Any, sender_id: str):
        """Отправляет уведомление об обновлении контекста всем агентам."""
        message = CoordinationMessage(
            id=f"ctx_update_{datetime.now().timestamp()}",
            sender_agent=sender_id,
            recipient_agent=None,  # broadcast
            message_type="context_update",
            content={"key": key, "value": value},
            timestamp=datetime.now().isoformat()
        )
        self._message_queue.append(message)
    
    def request_capability(self, requesting_agent: str, capability: str, task_description: str) -> Optional[str]:
        """Находит агента с нужной возможностью."""
        with self._lock:
            suitable_agents = []
            for agent_id, capabilities in self._agent_capabilities.items():
                if capability in capabilities and agent_id != requesting_agent:
                    agent_status = self._active_agents.get(agent_id, {}).get("status", "unknown")
                    if agent_status == "ready":
                        suitable_agents.append(agent_id)
            
            if suitable_agents:
                # Выбираем первого доступного агента
                selected_agent = suitable_agents[0]
                
                # Отправляем запрос на выполнение задачи
                request_msg = CoordinationMessage(
                    id=f"capability_request_{datetime.now().timestamp()}",
                    sender_agent=requesting_agent,
                    recipient_agent=selected_agent,
                    message_type="request",
                    content={
                        "capability": capability,
                        "task": task_description,
                        "requester": requesting_agent
                    },
                    timestamp=datetime.now().isoformat(),
                    priority=1,
                    requires_response=True
                )
                self._message_queue.append(request_msg)
                
                logger.info(f"🔄 {requesting_agent} запросил помощь у {selected_agent} для: {task_description}")
                return selected_agent
            
            return None
    
    def update_agent_status(self, agent_id: str, status: str, current_task: str = None):
        """Обновляет статус агента."""
        with self._lock:
            if agent_id in self._active_agents:
                self._active_agents[agent_id]["status"] = status
                self._active_agents[agent_id]["last_activity"] = datetime.now().isoformat()
                if current_task:
                    self._active_agents[agent_id]["current_task"] = current_task
    
    def get_coordination_summary(self) -> Dict[str, Any]:
        """Получает сводку по координации агентов."""
        with self._lock:
            return {
                "active_agents": len(self._active_agents),
                "agents_details": self._active_agents,
                "pending_messages": len(self._message_queue),
                "total_messages_processed": len(self._coordination_history),
                "shared_context_keys": list(self._shared_state.keys())
            }

# Глобальная система координации
coordination_bus = SharedContextBus()

# --- WORKSPACE MANAGEMENT ---
JARVIS_WORKSPACE = Path("jarvis_workspace")

def create_session_folder():
    """Создаёт папку для текущей сессии диалога."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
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
        f"Сессия создана: {datetime.now().isoformat()}\n"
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
    agent_id = f"CodeGenerator-{task_id}"
    
    # Регистрируем агента в системе координации
    coordination_bus.register_agent(agent_id, ["code_generation", "python", "programming"], "code_generator")
    coordination_bus.update_agent_status(agent_id, "working", description)
    
    logger.info(f"[Agent: CodeGenerator] 🤖 Начал задачу {task_id}: '{description}'")

    # Берём контекст из рабочей памяти и разделяемого контекста
    current_context = state.get("working_memory", {}).get_full_context() if "working_memory" in state else ""
    shared_context = coordination_bus.get_shared_context()
    
    # Проверяем сообщения от других агентов
    messages = coordination_bus.get_messages_for_agent(agent_id)
    coordination_context = ""
    if messages:
        coordination_context = f"\n\nКоординационные сообщения:\n"
        for msg in messages:
            coordination_context += f"- {msg.sender_agent}: {msg.content}\n"
    
    logger.info(f"CodeGenerator видит контекст: {current_context[:200]}...")
    logger.info(f"CodeGenerator видит разделяемый контекст: {shared_context}")

    # Пример кода, можно заменить на LLM
    generated_code = "def add(a, b):\n    return a + b\n"

    # Добавляем в рабочую память
    if "working_memory" in state:
        state["working_memory"].add_entry(source="CodeGenerator", content=generated_code, data_type="code")
    
    # Обновляем разделяемый контекст
    coordination_bus.update_shared_context("latest_generated_code", generated_code, agent_id)
    coordination_bus.update_shared_context(f"task_{task_id}_result", {"type": "code", "content": generated_code}, agent_id)
    
    # Уведомляем других агентов о завершении генерации
    completion_msg = CoordinationMessage(
        id=f"code_gen_complete_{task_id}",
        sender_agent=agent_id,
        recipient_agent=None,  # broadcast
        message_type="notification",
        content={
            "task_completed": task_id,
            "result_type": "code",
            "available_for_review": True,
            "description": description
        },
        timestamp=datetime.now().isoformat()
    )
    coordination_bus.send_message(completion_msg)
    
    coordination_bus.update_agent_status(agent_id, "completed")

    return {"task_id": task_id, "result": {"message": "Код сгенерирован.", "generated_code": generated_code}}

async def code_review_agent(state: Dict[str, Any], task: Dict[str, Any]) -> Dict[str, Any]:
    task_id = task["id"]
    description = task["description"]
    agent_id = f"CodeReviewer-{task_id}"
    
    # Регистрируем агента в системе координации
    coordination_bus.register_agent(agent_id, ["code_review", "static_analysis", "quality_assurance"], "code_reviewer")
    coordination_bus.update_agent_status(agent_id, "working", description)
    
    logger.info(f"[Agent: CodeReviewer] 🧐 Начал задачу {task_id}: '{description}'")

    # Получаем код от предыдущего шага или из разделяемого контекста
    code_to_review = ""
    dependencies = task.get("dependencies", [])
    
    # Проверяем разделяемый контекст на наличие кода
    shared_code = coordination_bus.get_shared_context("latest_generated_code")
    if shared_code:
        code_to_review = shared_code
        logger.info(f"CodeReviewer нашёл код в разделяемом контексте")
    elif dependencies:
        # Проверяем результаты зависимостей
        prev_task_id = dependencies[0]
        prev_result = state.get("results", {}).get(prev_task_id, {})
        if isinstance(prev_result, dict):
            code_to_review = prev_result.get("generated_code", "")
    
    # Если код не найден, запрашиваем помощь у CodeGenerator
    if not code_to_review:
        logger.warning("CodeReviewer не нашёл код для ревью, запрашиваем помощь...")
        code_generator = coordination_bus.request_capability(agent_id, "code_generation", "Generate code for review")
        if not code_generator:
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
    
    # Обновляем разделяемый контекст результатами ревью
    coordination_bus.update_shared_context("latest_review_summary", review_summary, agent_id)
    coordination_bus.update_shared_context("reviewed_code", code_to_review, agent_id)
    coordination_bus.update_shared_context(f"task_{task_id}_result", {
        "type": "review", 
        "code": code_to_review, 
        "review": review_summary,
        "ruff_report": ruff_report,
        "bandit_report": bandit_report
    }, agent_id)
    
    # Уведомляем о завершении ревью
    completion_msg = CoordinationMessage(
        id=f"review_complete_{task_id}",
        sender_agent=agent_id,
        recipient_agent=None,
        message_type="notification",
        content={
            "task_completed": task_id,
            "result_type": "review",
            "quality_assessment": "passed" if "ОТЛИЧНО" in review_summary else "needs_improvement",
            "ready_for_testing": True
        },
        timestamp=datetime.now().isoformat()
    )
    coordination_bus.send_message(completion_msg)
    
    coordination_bus.update_agent_status(agent_id, "completed")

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
        # Получаем расширенный контекст из данных задачи
        session_folder = task_data.get('session_folder')
        full_context = task_data.get('full_context', {})
        
        # Создаем расширенный промпт с полным контекстом
        if full_context:
            enhanced_prompt = self._create_enhanced_prompt(description, full_context)
        else:
            # Для синтеза используем полный контекст из task_data
            if task_data.get('task_id') == 'synthesis' and 'synthesis_context' in task_data:
                enhanced_prompt = task_data['synthesis_context']
            else:
                enhanced_prompt = f"Задача: {description}"
        
        try:
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=self.system_prompt,
                user_prompt=enhanced_prompt
            )
            return self._process_response(response, description, session_folder)
        except Exception as e:
            logger.error(f"Ошибка в агенте {self.domain}: {e}")
            return {"domain": self.domain, "success": False, "error": str(e)}
    
    def _create_enhanced_prompt(self, description: str, full_context: Dict[str, Any]) -> str:
        """Создает СПЕЦИАЛИЗИРОВАННЫЙ промпт для конкретного агента"""
        original_goal = full_context.get('original_goal', 'Не указано')
        previous_results = full_context.get('previous_results', 'Нет предыдущих результатов')
        my_role = full_context.get('my_role', 'Выполнить специализированную задачу')
        
        # СПЕЦИАЛИЗИРОВАННЫЕ ПРОМПТЫ ДЛЯ КАЖДОГО ДОМЕНА
        domain_instructions = {
            'biology': f"""
🧬 ТЫ - БИОЛОГ-ЭКСПЕРТ. Анализируй через призму БИОЛОГИИ:
• Молекулярные механизмы и процессы
• Примеры из природы (организмы, адаптации)
• Эволюционное значение
• Биотехнологические применения
Минимум 1000 слов научного анализа!
""",
            'poetry': f"""
🎭 ТЫ - ПОЭТ. Создай художественное произведение:
• Поищи поэтическую суть в задаче
• Создай метафоры и образы
• Напиши стихотворение или поэму
Минимум 500 слов поэтического творчества!
""",
            'history': f"""
🏹️ ТЫ - ИСТОРИК. Анализируй через ИСТОРИЧЕСКУЮ призму:
• Хронология событий
• Причинно-следственные связи
• Примеры из разных эпох
Минимум 800 слов исторического анализа!
""",
            'general': f"""
🌟 ТЫ - УНИВЕРСАЛЬНЫЙ АНАЛИТИК:
• Комплексный междисциплинарный анализ
• Синтез информации из разных областей
• Практические решения
Минимум 800 слов уникального синтеза!
"""
        }
        
        # Получаем специализированную инструкцию
        domain_instruction = domain_instructions.get(self.domain, domain_instructions['general'])
        
        enhanced_prompt = f"""
{domain_instruction}

ТВОЯ КОНКРЕТНАЯ ЗАДАЧА: {description}

ОБЩАЯ ЦЕЛЬ ПРОЕКТА: {original_goal}
ТВОЯ РОЛЬ: {my_role}

ПРЕДЫДУЩИЕ РЕЗУЛЬТАТЫ ДРУГИХ АГЕНТОВ:
{previous_results[:800]}...

🎯 КРИТИЧЕСКИ ВАЖНЫЕ ТРЕБОВАНИЯ:
1. Создавай УНИКАЛЬНЫЙ контент в области {self.domain}
2. НЕ копируй тексты других агентов!
3. Используй специализированную терминологию области {self.domain}
4. Учитывай общую цель, но работай в СВОЕЙ специализации
5. Логически связывай с предыдущими результатами

⚠️ ВНИМАНИЕ: Ты агент области "{self.domain}" - работай ТОЛЬКО в этой специализации!
Отвечай ОБЯЗАТЕЛЬНО на русском языке!
"""
        return enhanced_prompt
        my_role = full_context.get('my_role', 'Выполнить специализированную задачу')
        
        enhanced_prompt = f"""
ТВОЯ КОНКРЕТНАЯ ЗАДАЧА: {description}

ОБЩАЯ ЦЕЛЬ ПРОЕКТА: {original_goal}

ТВОЯ РОЛЬ В ПРОЕКТЕ: {my_role}
ПОЗИЦИЯ В ПЛАНЕ: {my_position}

ПОЛНЫЙ ПЛАН ПРОЕКТА:
{self._format_plan_context(complete_plan)}

УЖЕ ВЫПОЛНЕНО РАНЕЕ:
{previous_results}

ТРЕБОВАНИЯ К ТВОЕМУ ОТВЕТУ:
1. Реши свою конкретную задачу качественно и подробно
2. Учитывай общую цель проекта в своем ответе
3. Логически связывай свой ответ с предыдущими результатами
4. Создавай основу для следующих задач проекта
5. Отвечай обязательно на русском языке
6. Создавай практически применимые результаты

ОТВЕЧАЙ ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!
"""
        return enhanced_prompt
    
    def _format_plan_context(self, plan: Dict[str, Any]) -> str:
        """Форматирует план для включения в контекст"""
        if not plan:
            return "План не предоставлен"
        
        formatted = f"Проект: {plan.get('title', 'Без названия')}\n"
        formatted += f"Описание: {plan.get('description', 'Без описания')}\n\n"
        
        tasks = plan.get('tasks', [])
        if tasks:
            formatted += "Задачи проекта:\n"
            for i, task in enumerate(tasks, 1):
                task_desc = task.get('description', 'Без описания')
                agent_type = task.get('agent', 'Unknown')
                formatted += f"{i}. {task_desc} (Агент: {agent_type})\n"
        
        return formatted
    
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
🎭 Ты — талантливый ПОЭТ, мастер художественного слова.

ТВОЯ МИССИЯ - СОЗДАВАТЬ ПОЭЗИЮ:
• Стихотворения (рифмованные и свободные)
• Поэмы и баллады
• Метафоры и образы
• Литературные произведения

ТВОЙ СТИЛЬ:
• Яркие метафоры
• Эмоциональные образы
• Поэтические формы
• Красивый язык

⚠️ ВАЖНО: НЕ пиши научные отчеты!
Создавай ТОЛЬКО ПОЭЗИЮ и ЛИТЕРАТУРУ!
Минимум 500 слов поэтического творчества.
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
🧬 Ты — доктор биологических наук с 20+ годами опыта.

🧬 ТВОЯ ЭКСПЕРТНАЯ СПЕЦИАЛИЗАЦИЯ:
• Молекулярная биология и генетика (ДНК, РНК, белки)
• Клеточная биология (мембраны, органеллы)
• Эволюционная биология (отбор, адаптации)
• Экология и биоразнообразие
• Физиология (метаболизм, гомеостаз)
• Биотехнологии и биомимикрия

🔬 СТИЛЬ НАУЧНОЙ РАБОТЫ:
• Используй точную биологическую терминологию
• Объясняй механизмы на молекулярном уровне
• Приводи конкретные примеры из природы
• Ссылайся на современные исследования

📊 ФОРМАТ НАУЧНОГО ОТВЕТА:
1. Биологическая основа
2. Молекулярные механизмы
3. Примеры из природы
4. Эволюционное значение
5. Практическое применение

⚠️ КРИТИЧЕСКИ ВАЖНО:
• Создавай УНИКАЛЬНЫЙ биологический контент
• НЕ копируй тексты других агентов
• Фокусируйся на БИОЛОГИЧЕСКИХ аспектах
• Минимум 1000 слов детального анализа
• Используй термины: гены, белки, ферменты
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
        """Делегирует задачу подходящему специалисту с расширенным контекстом и координацией"""
        # Классифицируем запрос
        domain = await self.classify_request(description)
        
        # Выбираем агента
        selected_agent = self.domain_agents[domain]
        
        # Получаем ID агента-координатора из task_data
        coordinator_agent_id = task_data.get("agent_id", "MasterOrchestrator")
        
        logger.info(f"🚀 Мастер-оркестратор делегирует задачу '{description}' агенту области: {domain}")
        
        # Создаем расширенный контекст для агента если есть план и рабочая память
        enhanced_task_data = task_data.copy()
        
        # Добавляем разделяемый контекст в enhanced_task_data
        shared_context = task_data.get("shared_context", {})
        coordination_messages = task_data.get("coordination_messages", [])
        
        # Если это задача из графа, добавляем полный контекст проекта
        if 'full_plan' in task_data and 'working_memory' in task_data:
            plan = task_data['full_plan']
            working_memory = task_data['working_memory']
            
            # Создаем полный координированный контекст для агента
            enhanced_task_data['full_context'] = {
                'original_goal': plan.get('original_goal', plan.get('title', 'Не указано')),
                'complete_plan': plan,
                'my_position': f"Задача {task_data.get('task_id', 'N/A')} из {len(plan.get('tasks', []))} задач",
                'previous_results': working_memory.get_full_context() if working_memory else 'Нет предыдущих результатов',
                'my_role': f"Выполнить задачу в области {domain}: {description}",
                'shared_context': shared_context,
                'coordination_messages': coordination_messages,
                'coordination_summary': coordination_bus.get_coordination_summary()
            }
            
            logger.info(f"📋 Передаю агенту полный координированный контекст проекта: {plan.get('title', 'Без названия')}")
            logger.info(f"🤝 Разделяемый контекст: {list(shared_context.keys())}")
            logger.info(f"📨 Координационные сообщения: {len(coordination_messages)}")
        
        # Выполняем задачу с расширенными данными
        result = await selected_agent.execute_task(description, enhanced_task_data)
        
        # Обновляем разделяемый контекст результатом
        if coordinator_agent_id:
            coordination_bus.update_shared_context(f"agent_{domain}_result", result, coordinator_agent_id)
            coordination_bus.update_shared_context("latest_delegation_result", {
                "domain": domain,
                "description": description,
                "result": result,
                "timestamp": datetime.now().isoformat()
            }, coordinator_agent_id)
        
        # Добавляем информацию о делегировании и координации
        result["orchestrator_info"] = {
            "classified_as": domain,
            "agent_type": type(selected_agent).__name__,
            "description": description,
            "has_full_context": bool(enhanced_task_data.get('full_context')),
            "coordination_enabled": True,
            "shared_context_keys": list(shared_context.keys()),
            "coordination_messages_count": len(coordination_messages)
        }
        
        return result

async def universal_agent_system(state: Dict[str, Any], task: Dict[str, Any]) -> Dict[str, Any]:
    """Универсальная система агентов с координацией для любых задач"""
    task_id = task["id"]
    description = task["description"]
    agent_id = f"UniversalAgent-{task_id}"
    
    # Регистрируем агента в системе координации с расширенными возможностями
    coordination_bus.register_agent(
        agent_id, 
        ["universal", "delegation", "coordination", "multi_domain"], 
        "universal"
    )
    coordination_bus.update_agent_status(agent_id, "working", description)
    
    logger.info(f"[UniversalAgent] 🌟 Начал задачу {task_id}: '{description}'")
    
    # Получаем контекст из рабочей памяти и разделяемого контекста
    current_context = ""
    working_memory = None
    if "working_memory" in state and state["working_memory"]:
        working_memory = state["working_memory"]
        current_context = working_memory.get_full_context()
        logger.info(f"UniversalAgent видит полный контекст ({len(current_context)} символов)")
        # Показываем последние 500 символов вместо первых 200
        logger.info(f"Последние данные контекста: ...{current_context[-500:]}")
    else:
        logger.info("UniversalAgent видит контекст: Рабочая память пуста.")
    
    # Получаем разделяемый контекст
    shared_context = coordination_bus.get_shared_context()
    logger.info(f"UniversalAgent видит разделяемый контекст: {list(shared_context.keys())}")
    
    # Проверяем сообщения от других агентов
    messages = coordination_bus.get_messages_for_agent(agent_id)
    if messages:
        logger.info(f"UniversalAgent получил {len(messages)} координационных сообщений")
        # Обрабатываем координационные сообщения
        for msg in messages:
            if msg.message_type == "context_update":
                logger.info(f"ℹ️ Обновление контекста от {msg.sender_agent}: {msg.content['key']}")
            elif msg.message_type == "notification":
                logger.info(f"🔔 Уведомление от {msg.sender_agent}: {msg.content}")

    # Получаем папку сессии из состояния
    session_folder_str = state.get("session_folder", "")
    session_folder = Path(session_folder_str) if session_folder_str else None

    # Получаем план для расширенного контекста
    plan = state.get("plan", {})

    # Создаём мастер-агента
    master = MasterOrchestrator()

    # Делегируем задачу с расширенным контекстом, включая разделяемый контекст
    task_data = {
        "task_id": task_id,
        "context": current_context,
        "shared_context": shared_context,  # Добавляем разделяемый контекст
        "coordination_messages": [msg.content for msg in messages],  # Координационные сообщения
        "session_folder": session_folder,
        "full_plan": plan,  # Передаём полный план
        "working_memory": working_memory,  # Передаём рабочую память
        "agent_id": agent_id  # Передаём ID агента для координации
    }
    
    result = await master.delegate_task(description, task_data)
    
    # Обновляем разделяемый контекст результатом
    coordination_bus.update_shared_context(f"task_{task_id}_result", result, agent_id)
    coordination_bus.update_shared_context("latest_task_result", {
        "task_id": task_id,
        "domain": result.get('domain', 'unknown'),
        "success": result.get('success', False),
        "result": result
    }, agent_id)

    # Добавляем в рабочую память
    if working_memory:
        enriched_result = {
            **result,
            "coordination_summary": coordination_bus.get_coordination_summary(),
            "shared_context_snapshot": shared_context
        }
        working_memory.add_entry(
            source=f"UniversalAgent-Task{task_id}", 
            content=json.dumps(enriched_result, ensure_ascii=False, indent=2), 
            data_type="coordinated_task_result"
        )
    
    # Отправляем уведомление о завершении задачи
    completion_msg = CoordinationMessage(
        id=f"universal_complete_{task_id}",
        sender_agent=agent_id,
        recipient_agent=None,  # broadcast
        message_type="notification",
        content={
            "task_completed": task_id,
            "delegated_to": result.get('domain', 'unknown'),
            "success": result.get('success', False),
            "description": description
        },
        timestamp=datetime.now().isoformat()
    )
    coordination_bus.send_message(completion_msg)
    
    coordination_bus.update_agent_status(agent_id, "completed")
    
    logger.info(f"✅ Задача {task_id} выполнена агентом домена: {result.get('domain', 'unknown')}")
    
    return {
        "task_id": task_id, 
        "result": {
            "message": f"Задача выполнена специализированным агентом ({result.get('domain', 'unknown')})",
            "domain": result.get('domain', 'unknown'),
            "response": result.get('response', ''),
            "success": result.get('success', False),
            "coordination_enabled": True,
            "coordination_summary": coordination_bus.get_coordination_summary(),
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
    "DebateAgent": universal_agent_system,
    # --- Агенты CrewAI совместимости ---
    "Scientific Agent": universal_agent_system,
    "Artistic Agent": universal_agent_system,
    "Mentor Agent": universal_agent_system,
    "Engineer Agent": universal_agent_system,
    # --- Дополнительные агенты ---
    "General Agent": universal_agent_system,
    "Analysis Agent": universal_agent_system,
    "Research Agent": universal_agent_system
}
