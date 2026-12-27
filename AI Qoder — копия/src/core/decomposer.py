import logging
from typing import List, Dict, Any, Optional
import json
import re

from pydantic import BaseModel, Field

from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

logger = logging.getLogger(__name__)


# 1. Определяем схему вывода с помощью Pydantic. Это наш "контракт" с LLM.
class Task(BaseModel):
    id: int = Field(description="Уникальный идентификатор задачи")
    description: str = Field(description="Четкое и однозначное описание подзадачи")
    agent: str = Field(description="Имя агента-исполнителя (например, UniversalAgent)")
    dependencies: List[int] = Field(description="Список id задач, от которых зависит эта задача")


class Plan(BaseModel):
    title: Optional[str] = Field(
        default="Автоматический план",
        description="Краткое и емкое название проекта"
    )
    tasks: List[Task] = Field(description="Список всех подзадач для выполнения плана")


# 2. Создаем "умный" парсер на основе нашей схемы
parser = PydanticOutputParser(pydantic_object=Plan)


def extract_json_from_text(text: str) -> str:
    """Извлекает JSON из текста, очищая его от лишних символов"""
    # Ищем JSON блок в тексте
    json_match = re.search(r'\{.*\}', text, re.DOTALL)
    if json_match:
        json_str = json_match.group()
        # Очищаем от возможных проблем
        json_str = json_str.replace('\n', ' ').replace('\t', ' ')
        # Убираем лишние пробелы
        json_str = re.sub(r'\s+', ' ', json_str)
        return json_str
    return text


def create_fallback_plan(goal: str) -> Dict[str, Any]:
    """Создает базовый план как fallback"""
    return {
        "title": "Базовый план выполнения",
        "original_goal": goal,  # IMPORTANT: Preserve original goal
        "tasks": [
            {
                "id": 1,
                "description": f"Выполнить задачу: {goal}",
                "agent": "UniversalAgent",
                "dependencies": []
            }
        ]
    }


# 3. Создаем шаблон промпта, который включает инструкции по форматированию от парсера
prompt_template = ChatPromptTemplate.from_messages([
    ("system", """Ты — 'Jarvis Planner', элитный ИИ-агент по планированию. Твоя цель — разбивать сложные цели на последовательность четких, атомарных подзадач.

КРИТИЧЕСКИ ВАЖНО:
❗ Обязательно создай валидный JSON с полями "title" и "tasks"
❗ Поле "title" — краткое название проекта
❗ Поле "tasks" — обязательный список подзадач (минимум 3-4 задач)
❗ Каждая подзадача должна иметь: id, description, agent, dependencies
❗ Используй агента: `UniversalAgent` для всех задач
❗ "id" должен быть ЧИСЛОМ (1, 2, 3, 4)
❗ "dependencies" должен быть массивом ЧИСЕЛ, например: [1, 2] или []
❗ НЕ используй строки в dependencies - только числа!
❗ Не добавляй лишний текст, только JSON!

Пример правильного ответа:
{{
  "title": "Название проекта",
  "tasks": [
    {{
      "id": 1,
      "description": "Описание первой задачи",
      "agent": "UniversalAgent",
      "dependencies": []
    }},
    {{
      "id": 2,
      "description": "Описание второй задачи",
      "agent": "UniversalAgent",
      "dependencies": [1]
    }}
  ]
}}"""),
    ("human", "Цель: {goal}\n\nАнализ Router: {analysis}")
])


class TaskDecomposer:
   def __init__(self, planning_model_name: str):
       # Инициализируем модель и "цепь" (chain) с помощью LangChain Expression Language (LCEL)
       self.model = ChatOllama(model=planning_model_name, format="json")
       self.chain = prompt_template | self.model


   async def decompose(self, goal: str, analysis: Dict[str, Any] = None) -> Dict[str, Any]:
       """
       Выполняет декомпозицию цели с помощью надежной цепи LangChain.
       Теперь учитывает анализ от Router для создания более точных планов.
       """
       logger.info(f"Запуск декомпозиции цели с помощью LangChain: '{goal}'")
       if analysis:
           logger.info(f"Используем анализ Router: {analysis}")
       
       try:
           # Подготавливаем данные для промпта
           prompt_data = {"goal": goal}
           if analysis:
               prompt_data["analysis"] = json.dumps(analysis, ensure_ascii=False)
           else:
               prompt_data["analysis"] = "Анализ недоступен"
           
           # `ainvoke` - асинхронный вызов цепи
           response = await self.chain.ainvoke(prompt_data)
           
           # Получаем текст ответа
           response_text = response.content if hasattr(response, 'content') else str(response)
           logger.info(f"Получен ответ от LLM: {response_text[:200]}...")
           
           # Извлекаем и очищаем JSON
           json_str = extract_json_from_text(response_text)
           
           try:
               # Парсим JSON
               plan_dict = json.loads(json_str)
               
               # Валидируем с помощью Pydantic
               plan_object = Plan(**plan_dict)
               plan_dict = plan_object.dict()
               
               # IMPORTANT: Preserve the original goal for synthesis
               plan_dict["original_goal"] = goal
               
               # Проверяем, что план содержит задачи
               if not plan_dict.get("tasks"):
                   raise ValueError("Сгенерированный план не содержит задач!")
               
               logger.info(f"Успешно создан план с {len(plan_dict['tasks'])} задачами")
               return plan_dict
               
           except (json.JSONDecodeError, ValueError) as e:
               logger.warning(f"Ошибка парсинга JSON: {e}. Используем fallback план.")
               return create_fallback_plan(goal)

       except Exception as e:
           logger.error(f"Ошибка во время работы цепи декомпозиции: {e}")
           logger.info("Используем fallback план")
           return create_fallback_plan(goal)
