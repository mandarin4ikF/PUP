# ==============================================================================
# Файл: src/core/crew.py
# Назначение: Реализация CrewAI для улучшения плана ("Совет Мыслителей")
# ==============================================================================

import logging
import json
from typing import Type

# === Импорты из CrewAI ===
from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool

# === Импорты из Pydantic ===
from pydantic import BaseModel, Field

# === Импорты из LangChain ===
# Используем устаревший, но пока рабочий ChatLiteLLM
# TODO: В будущем заменить на langchain_litellm.ChatLiteLLM
from langchain_community.chat_models import ChatLiteLLM

# === Локальные импорты ===
from src.core.memory import MemoryManager

# ==============================================================================
# Настройка логирования
# ==============================================================================
logger = logging.getLogger(__name__)

# ==============================================================================
# 1. Определение схемы аргументов для инструмента поиска в памяти
# ==============================================================================
from typing import Union, Any

class MemorySearchInput(BaseModel):
    """
    Схема аргументов для инструмента поиска в долговременной памяти.
    Поддерживает как простые строки, так и сложные объекты от CrewAI.
    """
    # Принимаем любой тип, валидация будет в _run методе
    query: Union[str, dict, Any] = Field(
        ..., 
        description="Ключевой запрос для поиска в долговременной памяти Jarvis."
    )

# ==============================================================================
# 2. Реализация инструмента поиска в памяти
# ==============================================================================
class MemorySearchTool(BaseTool):
    """
    Инструмент для поиска информации в долговременной памяти Jarvis.
    Обладает механизмом ограничения попыток и цирк-брейкером.
    """
    # --- Метаданные инструмента ---
    name: str = "Search_Long_Term_Memory"
    description: str = (
        "Используй этот инструмент для поиска релевантной информации "
        "в долговременной памяти Jarvis по ключевому запросу. "
        "ОГРАНИЧЕНО: Максимум 3 попытки за задачу."
    )
    # --- Схема аргументов ---
    args_schema: Type[BaseModel] = MemorySearchInput

    def __init__(self, search_function, **kwargs):
        """
        Инициализирует инструмент поиска.
        
        Args:
            search_function: Функция, которая будет вызываться для поиска.
                             Должна принимать строку и возвращать результат.
        """
        super().__init__(**kwargs)
        # Явно и безопасно сохраняем функцию поиска как атрибут экземпляра
        # Используем object.__setattr__ чтобы избежать проблем с Pydantic
        object.__setattr__(self, 'search_function', search_function)
        
        # Инициализируем переменные для отслеживания неудач
        object.__setattr__(self, '_failure_count', 0)
        object.__setattr__(self, '_max_failures', 3)
        object.__setattr__(self, '_circuit_breaker_active', False)
        
        logger.debug(f"[MemorySearchTool] Initialized with search_function: {search_function}")

    def _run(self, query: Union[str, dict, Any]) -> str:
        """
        Синхронный запуск инструмента с механизмом ограничения попыток.
        
        Args:
            query: Строка запроса для поиска или dict для совместимости с CrewAI.
            
        Returns:
            Строка с результатом поиска или сообщением об ошибке.
        """
        # --- Проверка цирк-брейкера ---
        if self._circuit_breaker_active:
            logger.debug(f"[MemorySearchTool._run] Цирк-брейкер активен после {self._failure_count} ошибок.")
            return f"По запросу '{query}' используйте общие принципы разработки и лучшие практики."
        
        # Подробные логи для отладки
        logger.debug(f"[MemorySearchTool._run] Called with query: '{query}' (type: {type(query)})")
        logger.debug(f"[MemorySearchTool._run] Текущие ошибки: {self._failure_count}/{self._max_failures}")
        
        # --- Извлечение строки запроса из различных форматов ---
        actual_query = None
        
        if isinstance(query, str):
            actual_query = query
            logger.debug(f"[MemorySearchTool._run] Direct string query: '{actual_query}'")
        elif isinstance(query, dict):
            logger.debug(f"[MemorySearchTool._run] Dict received: {query}")
            # Обработка случая, когда CrewAI передает {'description': 'text', 'type': 'str'}
            if 'description' in query:
                actual_query = query['description']
                logger.debug(f"[MemorySearchTool._run] Extracted query from 'description': '{actual_query}'")
            elif 'query' in query:
                actual_query = query['query']
                logger.debug(f"[MemorySearchTool._run] Extracted query from 'query' field: '{actual_query}'")
            else:
                # Пытаемся найти любое строковое значение
                for key, value in query.items():
                    if isinstance(value, str) and value.strip():
                        actual_query = value
                        logger.debug(f"[MemorySearchTool._run] Extracted query from '{key}': '{actual_query}'")
                        break
        else:
            # Попытка преобразования в строку
            actual_query = str(query).strip()
            logger.debug(f"[MemorySearchTool._run] Converted to string: '{actual_query}'")
        
        # --- Валидация извлеченного запроса ---
        if not actual_query or not isinstance(actual_query, str) or not actual_query.strip():
            error_msg = (
                f"Не удалось извлечь валидную строку запроса из входных данных. "
                f"Получено: {type(query).__name__}: {query}"
            )
            logger.error(f"[MemorySearchTool._run] {error_msg}")
            return error_msg
        
        query = actual_query.strip()
        logger.debug(f"[MemorySearchTool._run] Final query for search: '{query}'")

        # --- Проверка наличия функции поиска ---
        if not hasattr(self, 'search_function') or not callable(self.search_function):
            # Увеличиваем счётчик при отсутствии функции
            self._failure_count += 1
            if self._failure_count >= self._max_failures:
                self._circuit_breaker_active = True
                logger.debug(f"[MemorySearchTool._run] Активирован цирк-брейкер - функция поиска недоступна")
            
            return f"По запросу '{query}' используйте стандартные подходы и лучшие практики разработки."

        # --- Выполнение поиска ---
        try:
            logger.info(f"[MemorySearchTool._run] Выполняется поиск по запросу: '{query}'")
            result = self.search_function(query)
            
            if result:
                logger.debug(f"[MemorySearchTool._run] Найден результат для '{query}': {type(result)}")
                # Сбрасываем счётчик ошибок при успехе
                self._failure_count = 0
                self._circuit_breaker_active = False
                return str(result)
            else:
                logger.info(f"[MemorySearchTool._run] По запросу '{query}' ничего не найдено.")
                # Возвращаем полезное сообщение вместо простого "не найдено"
                return f"По запросу '{query}' в памяти не найдено специфической информации. Можно опираться на общие принципы разработки приложений и машинного обучения."
                
        except Exception as e:
            # Увеличиваем счётчик ошибок
            self._failure_count += 1
            
            logger.error(
                f"[MemorySearchTool._run] Ошибка при поиске по запросу '{query}': {e} "
                f"(Ошибка #{self._failure_count})", 
                exc_info=True
            )
            
            # Активируем цирк-брейкер после максимального количества ошибок
            if self._failure_count >= self._max_failures:
                self._circuit_breaker_active = True
                logger.debug(f"[MemorySearchTool._run] Цирк-брейкер активирован после {self._failure_count} попыток.")
            
            return f"По запросу '{query}' используйте стандартные подходы и проверенные решения."

    async def _arun(self, query: Union[str, dict, Any]) -> str:
        """
        Асинхронный запуск инструмента.
        Просто делегирует выполнение синхронному методу с тем же цирк-брейкером.
        """
        logger.debug(f"[MemorySearchTool._arun] Called, delegating to _run with query: '{query}'")
        return self._run(query)  # Просто делегируем
    
    def reset_circuit_breaker(self):
        """Сбрасывает цирк-брейкер и счётчик ошибок."""
        self._failure_count = 0
        self._circuit_breaker_active = False
        logger.info("[MemorySearchTool] Цирк-брейкер сброшен")

# ==============================================================================
# 3. Основной класс для улучшения плана
# ==============================================================================
class PlanRefinementCrew:
    """
    Организует "мозговой штурм" команды из 4 ИИ-агентов для улучшения плана.
    """

    def __init__(self, model_name: str = "ollama/llama3"):
        """
        Инициализирует CrewAI для улучшения плана.
        
        Args:
            model_name: Название модели для использования в агентах.
                        По умолчанию "ollama/llama3".
        """
        # TODO: Заменить на langchain_litellm.ChatLiteLLM
        self.model = ChatLiteLLM(model=model_name)
        self.memory = MemoryManager()
        logger.info(f"[PlanRefinementCrew] Initialized with model: {model_name}")

    def _create_agents(self):
        """
        Создает "Совет Четырех Мыслителей" - агентов с разными ролями.
        """
        logger.debug("[PlanRefinementCrew._create_agents] Создание агентов...")
        
        # --- Создание инструмента поиска в памяти ---
        # Передаем метод поиска из MemoryManager
        self.memory_tool = MemorySearchTool(search_function=self.memory.search_memory)
        logger.debug(f"[PlanRefinementCrew._create_agents] Создан инструмент: {self.memory_tool}")
        logger.debug(f"[PlanRefinementCrew._create_agents] Схема аргументов: {self.memory_tool.args_schema}")

        # --- Создание агентов ---
        self.scientist = Agent(
            role='Ученый-исследователь',
            goal=(
                'Обеспечить, чтобы план был основан на проверенных данных '
                'и лучших практиках, а не на догадках.'
            ),
            backstory=(
                'Ты — ведущий научный сотрудник. Ты мыслишь фактами, исследованиями '
                'и объективной истиной. Ты всегда сначала ищешь информацию '
                'в долговременной памяти, прежде чем делать выводы.'
            ),
            llm=self.model,
            tools=[self.memory_tool], # Только у Ученого есть доступ к памяти
            verbose=False,
            allow_delegation=False # Отключаем делегирование внутри Crew
        )
        logger.debug("[PlanRefinementCrew._create_agents] Создан агент: Ученый-исследователь")

        self.mentor = Agent(
            role='Наставник-эмпат',
            goal=(
                'Убедиться, что решение будет полезным, понятным '
                'и этичным для конечного пользователя.'
            ),
            backstory=(
                'Ты — психолог и UX-эксперт. Ты мыслишь людьми, их эмоциями '
                'и мотивацией. Ты ставишь во главу угла человечность и удобство.'
            ),
            llm=self.model,
            verbose=False,
            allow_delegation=False
        )
        logger.debug("[PlanRefinementCrew._create_agents] Создан агент: Наставник-эмпат")

        self.artist = Agent(
            role='Художник-творец',
            goal=(
                'Найти инновационный, нестандартный подход к решению задачи, '
                'бросив вызов очевидным вариантам.'
            ),
            backstory=(
                'Ты — креативный директор и инноватор. Ты мыслишь "вне коробки", '
                'ищешь прорывные идеи и оригинальные решения. Твоя задача — '
                'сделать план не просто рабочим, а гениальным.'
            ),
            llm=self.model,
            verbose=False,
            allow_delegation=False
        )
        logger.debug("[PlanRefinementCrew._create_agents] Создан агент: Художник-творец")

        self.engineer = Agent(
            role='Инженер-прагматик',
            goal=(
                'Превратить любую идею в конкретный, работающий '
                'и эффективный пошаговый план.'
            ),
            backstory=(
                'Ты — системный архитектор с 20-летним опытом. Ты мыслишь структурами, '
                'логикой и системами. Твоя задача — обеспечить техническую '
                'осуществимость и надежность плана.'
            ),
            llm=self.model,
            verbose=False,
            allow_delegation=False
        )
        logger.debug("[PlanRefinementCrew._create_agents] Создан агент: Инженер-прагматик")
        logger.info("[PlanRefinementCrew._create_agents] Все агенты успешно созданы.")

    def run(self, initial_plan: str, goal: str) -> str:
        """
        Запускает последовательное обсуждение плана командой агентов.
        
        Args:
            initial_plan: Первоначальный план в формате JSON-строки.
            goal: Основная цель, для которой создавался план.
            
        Returns:
            Улучшенный план в формате JSON-строки.
        """
        logger.info("[PlanRefinementCrew.run] Начало улучшения плана...")
        
        # Сбрасываем цирк-брейкер перед новой задачей
        if hasattr(self, 'memory_tool'):
            self.memory_tool.reset_circuit_breaker()
        
        # --- Создание агентов ---
        self._create_agents()

        # --- Создание задач для агентов ---
        logger.debug("[PlanRefinementCrew.run] Создание задач...")
        
        task_scientist = Task(
            description=(
                f"Проанализируй этот первоначальный план для достижения цели '{goal}'.\n"
                f"Твоя задача — проверить его на фактическую корректность и соответствие "
                f"лучшим практикам. Можешь попробовать использовать инструмент 'Search Long-Term Memory' для "
                f"поиска релевантной информации, но если поиск недоступен, опирайся на свои знания. "
                f"НЕ сделай больше 3 попыток поиска.\n\n"
                f"План:\n{initial_plan}"
            ),
            expected_output=(
                "Текст с анализом и предложениями по улучшению плана "
                "с точки зрения фактов и данных."
            ),
            agent=self.scientist
        )
        logger.debug("[PlanRefinementCrew.run] Создана задача для Ученого")

        task_mentor = Task(
            description=(
                f"Проанализируй план для цели '{goal}' с точки зрения пользователя и этики.\n"
                f"Насколько он будет полезен и понятен? Есть ли потенциальные "
                f"негативные последствия? Предложи улучшения, делающие план более человечным."
            ),
            expected_output=(
                "Текст с анализом и предложениями по улучшению плана "
                "с точки зрения эмпатии и UX."
            ),
            agent=self.mentor,
            context=[task_scientist] # Зависит от результата Ученого
        )
        logger.debug("[PlanRefinementCrew.run] Создана задача для Наставника")

        task_artist = Task(
            description=(
                f"Проанализируй план для цели '{goal}' на оригинальность.\n"
                f"Можно ли решить эту задачу более креативным или инновационным способом? "
                f"Предложи как минимум одну идею 'вне коробки'."
            ),
            expected_output=(
                "Текст с анализом и предложениями по улучшению плана "
                "с точки зрения креативности."
            ),
            agent=self.artist,
            context=[task_mentor] # Зависит от результата Наставника
        )
        logger.debug("[PlanRefinementCrew.run] Создана задача для Художника")

        task_engineer = Task(
            description=(
                "Ты — финальный интегратор. Собери первоначальный план и все "
                "предложения от Ученого, Наставника и Художника. Твоя задача — "
                "создать финальную, улучшенную версию плана в том же формате JSON, "
                "что и первоначальный. Устрани конфликты и выбери лучшие идеи.\n"
                "КРИТИЧЕСКИ ВАЖНО: \n"
                "1. Твой ответ ДОЛЖЕН быть ТОЛЬКО валидным JSON-объектом\n"
                "2. JSON ДОЛЖЕН содержать поля 'title' и 'tasks'\n"
                "3. Поле 'tasks' ДОЛЖНО быть массивом объектов с полями: id, description, agent, dependencies\n"
                "4. Каждое id должно быть числом, agent должен быть 'UniversalAgent', dependencies - массив чисел\n"
                "5. Начинай ответ с '{' и заканчивай '}'\n"
                "6. НЕ добавляй никаких объяснений, комментариев или markdown\n"
                "7. НЕ пиши 'Thought:', 'Final Answer:' или другие префиксы\n"
                "8. НЕ используй форматирование CrewAI (Thought/Final Answer)\n"
                "9. НЕ используй поля 'steps' или 'phases' - ТОЛЬКО 'title' и 'tasks'\n"
                "10. Просто верни улучшенный JSON план напрямую без любого дополнительного текста\n"
                "\nПример правильного формата:\n"
                "{\n"
                "  \"title\": \"Название проекта\",\n"
                "  \"tasks\": [\n"
                "    {\n"
                "      \"id\": 1,\n"
                "      \"description\": \"Описание задачи\",\n"
                "      \"agent\": \"UniversalAgent\",\n"
                "      \"dependencies\": []\n"
                "    }\n"
                "  ]\n"
                "}"
            ),
            expected_output="Валидный JSON-объект с полями 'title' и 'tasks' без дополнительного текста.",
            agent=self.engineer,
            context=[task_artist] # Зависит от результата Художника
        )
        logger.debug("[PlanRefinementCrew.run] Создана задача для Инженера")

        # --- Создание и запуск команды ---
        logger.info("[PlanRefinementCrew.run] Создание и запуск CrewAI...")
        crew = Crew(
            agents=[self.scientist, self.mentor, self.artist, self.engineer],
            tasks=[task_scientist, task_mentor, task_artist, task_engineer],
            process=Process.sequential, # Выполняем задачи по порядку
            verbose=False # Отключаем подробный вывод
        )

        # --- Запуск команды ---
        logger.info("🚀 Запуск 'Совета Мыслителей' для улучшения плана...")
        crew_output = crew.kickoff() # Запуск и получение результата
        logger.info("✅ 'Совет Мыслителей' завершил работу.")

        # --- Обработка результата ---
        logger.debug(f"[PlanRefinementCrew.run] Тип результата: {type(crew_output)}")
        
        # Функция для извлечения JSON из строки
        def extract_json_from_text(text: str) -> str:
            """Extract JSON object from text that might contain extra content."""
            text = text.strip()
            
            # Удаляем markdown code blocks если есть
            if text.startswith('```json'):
                text = text[7:]  # Убираем '```json'
            elif text.startswith('```'):
                text = text[3:]  # Убираем '```'
            
            if text.endswith('```'):
                text = text[:-3]  # Убираем закрывающие '```'
            
            text = text.strip()
            
            # Поиск начала и конца JSON
            start_idx = text.find('{')
            if start_idx == -1:
                return text  # Нет JSON, возвращаем как есть
            
            # Поиск соответствующей закрывающей скобки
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
                
                # Исправляем распространенные проблемы с JSON
                json_str = self._fix_json_issues(json_str)
                
                try:
                    # Проверяем, что это валидный JSON
                    json.loads(json_str)
                    return json_str
                except json.JSONDecodeError:
                    pass
            
            return text  # Если не удалось извлечь, возвращаем оригинал
            
        # Обрабатываем результат CrewAI
        return self._process_crew_output(crew_output, extract_json_from_text)
            
    def _fix_json_issues(self, json_str: str) -> str:
        """Fix common JSON formatting issues."""
        # Исправляем boolean значения
        json_str = json_str.replace('false', 'false')
        json_str = json_str.replace('true', 'true')
        
        # Удаляем trailing запятые перед закрывающими скобками
        import re
        json_str = re.sub(r',\s*}', '}', json_str)  # Убираем запятые перед }
        json_str = re.sub(r',\s*]', ']', json_str)  # Убираем запятые перед ]
        
        return json_str
        
        
    def _process_crew_output(self, crew_output, extract_json_from_text):
        """Process CrewAI output and extract valid JSON."""
        # Проверяем, является ли результат строкой JSON
        if isinstance(crew_output, str):
            result_str = crew_output.strip()
            logger.debug(f"[PlanRefinementCrew.run] Raw string output: {result_str[:200]}...")
            
            if not result_str:  # Пустой результат
                logger.warning("[PlanRefinementCrew.run] Получен пустой результат")
                return None
            
            # Используем функцию извлечения JSON
            extracted_json = extract_json_from_text(result_str)
            
            try:
                # Пробуем распарсить для проверки валидности
                json.loads(extracted_json)
                logger.debug("[PlanRefinementCrew.run] Успешно извлечен валидный JSON")
                return extracted_json
            except json.JSONDecodeError as e:
                logger.warning(
                    f"[PlanRefinementCrew.run] Не удалось распарсить JSON: {e}. Оригинал: {result_str[:100]}..."
                )
                # Возвращаем None вместо оригинального текста
                return None
        
        # Если это объект CrewOutput (новые версии CrewAI)
        elif hasattr(crew_output, 'raw') and isinstance(crew_output.raw, str):
            logger.debug("[PlanRefinementCrew.run] Используется crew_output.raw")
            raw_str = crew_output.raw.strip()
            
            if not raw_str:  # Пустой результат
                logger.warning("[PlanRefinementCrew.run] crew_output.raw пустой")
                return None
                
            extracted_json = extract_json_from_text(raw_str)
            
            try:
                json.loads(extracted_json)
                logger.debug("[PlanRefinementCrew.run] crew_output.raw - валидный JSON")
                return extracted_json
            except json.JSONDecodeError:
                logger.warning("[PlanRefinementCrew.run] crew_output.raw не является валидным JSON")
                return None
                
        elif hasattr(crew_output, 'json_dict') and isinstance(crew_output.json_dict, dict):
            logger.debug("[PlanRefinementCrew.run] Используется crew_output.json_dict")
            return json.dumps(crew_output.json_dict, ensure_ascii=False, indent=2)

        elif hasattr(crew_output, 'pydantic') and crew_output.pydantic is not None:
            logger.debug("[PlanRefinementCrew.run] Используется crew_output.pydantic")
            return json.dumps(crew_output.pydantic.dict(), ensure_ascii=False, indent=2)

        else:
            # Последний рубеж: преобразуем в строку
            logger.debug("[PlanRefinementCrew.run] Преобразование результата в строку")
            
            if crew_output is None:
                logger.warning("[PlanRefinementCrew.run] CrewAI вернула None, используем первоначальный план")
                return None  # Это позволит main.py использовать initial_plan
                
            result_str = str(crew_output).strip()
            
            if not result_str or result_str == 'None':
                logger.warning("[PlanRefinementCrew.run] Пустое строковое представление")
                return None
            
            # Пытаемся извлечь JSON и из строкового представления
            extracted_json = extract_json_from_text(result_str)
            
            try:
                json.loads(extracted_json)
                logger.debug("[PlanRefinementCrew.run] Успешно извлечен JSON из строкового представления")
                return extracted_json
            except json.JSONDecodeError:
                logger.warning("[PlanRefinementCrew.run] Не удалось извлечь валидный JSON, возвращаем None")
                return None

# ==============================================================================
# Конец файла
# ==============================================================================
