import logging
from typing import List, Dict, Any, Optional
import json
import re

from pydantic import BaseModel, Field

from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

logger = logging.getLogger(__name__)


# 1. Определяем улучшенную схему вывода с иерархией и метаданными
class TaskMetadata(BaseModel):
    """Метаданные задачи для улучшенного планирования."""
    estimated_duration: int = Field(default=30, description="Примерная длительность в минутах")
    complexity_level: int = Field(default=3, description="Уровень сложности от 1 до 5")
    priority: str = Field(default="medium", description="Приоритет: low, medium, high, critical")
    risk_level: str = Field(default="medium", description="Уровень риска: low, medium, high")
    required_skills: List[str] = Field(default=[], description="Необходимые навыки")
    success_criteria: List[str] = Field(default=[], description="Критерии успеха")


class Task(BaseModel):
    id: int = Field(description="Уникальный идентификатор задачи")
    description: str = Field(description="Четкое и однозначное описание подзадачи")
    agent: str = Field(description="Имя агента-исполнителя (например, UniversalAgent)")
    dependencies: List[int] = Field(description="Список id задач, от которых зависит эта задача")
    parent_id: Optional[int] = Field(default=None, description="ID родительской задачи для иерархии")
    subtasks: List[int] = Field(default=[], description="Список ID подзадач")
    metadata: Optional[TaskMetadata] = Field(default=None, description="Метаданные задачи")
    context: Dict[str, Any] = Field(default={}, description="Контекст выполнения задачи")


class Plan(BaseModel):
    title: Optional[str] = Field(
        default="Автоматический план",
        description="Краткое и емкое название проекта"
    )
    tasks: List[Task] = Field(description="Список всех подзадач для выполнения плана")
    milestones: List[Dict[str, Any]] = Field(default=[], description="Ключевые этапы проекта")
    estimated_duration: int = Field(default=0, description="Общая оценка времени в минутах")
    complexity_analysis: Dict[str, Any] = Field(default={}, description="Анализ сложности проекта")
    risk_assessment: Dict[str, Any] = Field(default={}, description="Оценка рисков")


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


def create_fallback_plan(goal: str, complexity: str = "medium", domain: str = "general") -> Dict[str, Any]:
    """Создает улучшенный базовый план как fallback"""
    
    # Создаем адаптивные задачи на основе сложности
    if complexity == "simple":
        tasks = [
            {
                "id": 1,
                "description": f"Выполнить задачу: {goal}",
                "agent": "UniversalAgent",
                "dependencies": [],
                "parent_id": None,
                "subtasks": [],
                "metadata": {
                    "estimated_duration": 15,
                    "complexity_level": 1,
                    "priority": "medium",
                    "risk_level": "low",
                    "required_skills": ["базовые навыки"],
                    "success_criteria": ["выполнено корректно"]
                },
                "context": {"domain": domain, "complexity": complexity}
            }
        ]
    elif complexity == "complex":
        tasks = [
            {
                "id": 1,
                "description": f"Анализ и планирование: {goal}",
                "agent": "UniversalAgent",
                "dependencies": [],
                "parent_id": None,
                "subtasks": [2, 3],
                "metadata": {
                    "estimated_duration": 45,
                    "complexity_level": 4,
                    "priority": "high",
                    "risk_level": "medium",
                    "required_skills": ["анализ", "планирование"],
                    "success_criteria": ["четкий план", "анализ рисков"]
                },
                "context": {"domain": domain, "complexity": complexity}
            },
            {
                "id": 2,
                "description": f"Реализация основной части: {goal}",
                "agent": "UniversalAgent",
                "dependencies": [1],
                "parent_id": 1,
                "subtasks": [],
                "metadata": {
                    "estimated_duration": 60,
                    "complexity_level": 4,
                    "priority": "high",
                    "risk_level": "high",
                    "required_skills": ["реализация", "технические навыки"],
                    "success_criteria": ["рабочий продукт"]
                },
                "context": {"domain": domain, "complexity": complexity}
            },
            {
                "id": 3,
                "description": f"Тестирование и оптимизация: {goal}",
                "agent": "UniversalAgent",
                "dependencies": [2],
                "parent_id": 1,
                "subtasks": [],
                "metadata": {
                    "estimated_duration": 30,
                    "complexity_level": 3,
                    "priority": "medium",
                    "risk_level": "low",
                    "required_skills": ["тестирование", "оптимизация"],
                    "success_criteria": ["пройдены все тесты"]
                },
                "context": {"domain": domain, "complexity": complexity}
            }
        ]
    else:  # medium
        tasks = [
            {
                "id": 1,
                "description": f"Планирование: {goal}",
                "agent": "UniversalAgent",
                "dependencies": [],
                "parent_id": None,
                "subtasks": [2],
                "metadata": {
                    "estimated_duration": 20,
                    "complexity_level": 2,
                    "priority": "medium",
                    "risk_level": "low",
                    "required_skills": ["планирование"],
                    "success_criteria": ["ясный план"]
                },
                "context": {"domain": domain, "complexity": complexity}
            },
            {
                "id": 2,
                "description": f"Выполнение: {goal}",
                "agent": "UniversalAgent",
                "dependencies": [1],
                "parent_id": 1,
                "subtasks": [],
                "metadata": {
                    "estimated_duration": 40,
                    "complexity_level": 3,
                    "priority": "high",
                    "risk_level": "medium",
                    "required_skills": ["выполнение"],
                    "success_criteria": ["цель достигнута"]
                },
                "context": {"domain": domain, "complexity": complexity}
            }
        ]
    
    # Создаем милестоуны
    milestones = [
        {
            "name": "Начало проекта",
            "tasks": [1],
            "deadline": "первый этап"
        }
    ]
    
    if len(tasks) > 1:
        milestones.append({
            "name": "Завершение проекта",
            "tasks": [t["id"] for t in tasks],
            "deadline": "конечный этап"
        })
    
    total_duration = sum(t["metadata"]["estimated_duration"] for t in tasks)
    
    return {
        "title": f"План выполнения: {goal[:30]}...",
        "original_goal": goal,
        "tasks": tasks,
        "milestones": milestones,
        "estimated_duration": total_duration,
        "complexity_analysis": {
            "overall_complexity": complexity,
            "domain": domain,
            "key_challenges": ["требуется детальный анализ"]
        },
        "risk_assessment": {
            "main_risks": ["ограниченное время", "сложность задачи"],
            "mitigation": ["поэтапное выполнение", "регулярный контроль"]
        }
    }


# 3. Создаем улучшенный шаблон промпта с иерархией и контекстом
prompt_template = ChatPromptTemplate.from_messages([
    ("system", """Ты — 'Jarvis Enhanced Planner', элитный ИИ-агент по стратегическому планированию. 
Твоя цель — создавать совершенные иерархические планы с учетом сложности, рисков и контекста.

🎯 КЛЮЧЕВЫЕ ПРИНЦИПЫ ПЛАНИРОВАНИЯ:

1️⃣ ИЕРАРХИЧНОСТЬ:
   • Создавай главные задачи (родительские) и подзадачи (с parent_id)
   • Подзадачи должны иметь parent_id ссылку на главную задачу
   • Главные задачи должны иметь subtasks список ID подзадач

2️⃣ МЕТАДАННЫЕ ДЛЯ КАЖДОЙ ЗАДАЧИ:
   • estimated_duration: реальная оценка времени (минуты)
   • complexity_level: 1(просто) - 5(очень сложно)
   • priority: "low", "medium", "high", "critical"
   • risk_level: "low", "medium", "high"
   • required_skills: список навыков
   • success_criteria: критерии успешного выполнения

3️⃣ КОНТЕКСТНОЕ ПЛАНИРОВАНИЕ:
   • Анализируй сложность и домен задачи
   • Адаптируй план под специфику домена
   • Учитывай риски и ограничения

4️⃣ ТЕХНИЧЕСКИЕ ТРЕБОВАНИЯ:
   ❗ Обязательно создай валидный JSON
   ❗ Поле "tasks" — обязательный список (минимум 3-5 задач)
   ❗ "id" должен быть ЧИСЛОМ (1, 2, 3, 4)
   ❗ "dependencies" должен быть массивом ЧИСЕЛ, например: [1, 2] или []
   ❗ НЕ используй строки в dependencies - только числа!
   ❗ Не добавляй лишний текст, только JSON!

📋 ПРИМЕР ПЛАНА С ИЕРАРХИЕЙ:
{{
  "title": "Название проекта",
  "tasks": [
    {{
      "id": 1,
      "description": "Анализ требований и планирование",
      "agent": "UniversalAgent",
      "dependencies": [],
      "parent_id": null,
      "subtasks": [2, 3],
      "metadata": {{
        "estimated_duration": 45,
        "complexity_level": 3,
        "priority": "high",
        "risk_level": "medium",
        "required_skills": ["анализ", "планирование"],
        "success_criteria": ["четкие требования", "детальный план"]
      }},
      "context": {{}}
    }},
    {{
      "id": 2,
      "description": "Сбор и анализ требований",
      "agent": "UniversalAgent",
      "dependencies": [],
      "parent_id": 1,
      "subtasks": [],
      "metadata": {{
        "estimated_duration": 30,
        "complexity_level": 2,
        "priority": "high",
        "risk_level": "low",
        "required_skills": ["анализ"],
        "success_criteria": ["полные требования"]
      }},
      "context": {{}}
    }}
  ],
  "milestones": [
    {{
      "name": "Анализ завершен",
      "tasks": [1, 2],
      "deadline": "конец первого этапа"
    }}
  ],
  "estimated_duration": [СУММА ВСЕХ estimated_duration ИЗ ЗАДАЧ],
  "complexity_analysis": {{
    "overall_complexity": "medium",
    "key_challenges": ["сложность интеграции"]
  }},
  "risk_assessment": {{
    "high_risk_areas": ["техническая сложность"],
    "mitigation_strategies": ["поэтапное выполнение"]
  }}
}}"""),
    ("human", "Цель: {goal}\n\nАнализ Router: {analysis}\n\nДомен: {domain}\nСложность: {complexity}")
])


class TaskDecomposer:
   def __init__(self, planning_model_name: str):
       # Инициализируем модель и "цепь" (chain) с помощью LangChain Expression Language (LCEL)
       self.model = ChatOllama(model=planning_model_name, format="json")
       self.chain = prompt_template | self.model


   async def decompose(self, goal: str, analysis: Dict[str, Any] = None) -> Dict[str, Any]:
       """
       Выполняет улучшенную декомпозицию цели с иерархией и контекстом.
       Использует анализ от Router для создания более точных планов.
       """
       logger.info(f"🚀 Запуск улучшенной декомпозиции: '{goal}'")
       
       # Извлекаем информацию из анализа
       complexity = "medium"
       domain = "general"
       domain_hints = []
       
       if analysis:
           complexity = analysis.get("complexity", "medium")
           domain_hints = analysis.get("domain_hints", [])
           domain = domain_hints[0] if domain_hints else "general"
           logger.info(f"📈 Используем анализ: сложность={complexity}, домен={domain}")
       
       try:
           # Подготавливаем расширенные данные для промпта
           prompt_data = {
               "goal": goal,
               "analysis": json.dumps(analysis, ensure_ascii=False) if analysis else "Анализ недоступен",
               "domain": domain,
               "complexity": complexity
           }
           
           # `ainvoke` - асинхронный вызов улучшенной цепи
           response = await self.chain.ainvoke(prompt_data)
           
           # Получаем текст ответа
           response_text = response.content if hasattr(response, 'content') else str(response)
           logger.info(f"📝 Получен ответ от LLM: {len(response_text)} символов")
           
           # Извлекаем и очищаем JSON
           json_str = extract_json_from_text(response_text)
           
           try:
               # Парсим JSON
               plan_dict = json.loads(json_str)
               
               # Валидируем с помощью Pydantic
               plan_object = Plan(**plan_dict)
               plan_dict = plan_object.dict()
               
               # Важно: сохраняем оригинальную цель для синтеза
               plan_dict["original_goal"] = goal
               
               # Проверяем, что план содержит задачи
               if not plan_dict.get("tasks"):
                   raise ValueError("Сгенерированный план не содержит задач!")
               
               # Постобработка: добавляем метаданные для задач без них
               for task in plan_dict["tasks"]:
                   if "metadata" not in task or not task["metadata"]:
                       task["metadata"] = {
                           "estimated_duration": 30,
                           "complexity_level": 3,
                           "priority": "medium",
                           "risk_level": "medium",
                           "required_skills": ["общие навыки"],
                           "success_criteria": ["задача выполнена"]
                       }
                   
                   # Добавляем контекст
                   if "context" not in task:
                       task["context"] = {
                           "domain": domain,
                           "complexity": complexity,
                           "original_goal": goal,
                           "analysis": analysis
                       }
               
               # Добавляем отсутствующие поля плана
               if "estimated_duration" not in plan_dict:
                   plan_dict["estimated_duration"] = sum(
                       task.get("metadata", {}).get("estimated_duration", 30) 
                       for task in plan_dict["tasks"]
                   )
               
               if "complexity_analysis" not in plan_dict:
                   plan_dict["complexity_analysis"] = {
                       "overall_complexity": complexity,
                       "domain": domain,
                       "total_tasks": len(plan_dict["tasks"]),
                       "key_challenges": ["многоэтапность", "скоординированность"]
                   }
               
               if "risk_assessment" not in plan_dict:
                   plan_dict["risk_assessment"] = {
                       "main_risks": ["сложность задачи", "временные ограничения"],
                       "mitigation": ["поэтапное выполнение", "мониторинг прогресса"]
                   }
               
               logger.info(f"✅ Успешно создан улучшенный план с {len(plan_dict['tasks'])} задачами")
               logger.info(f"📈 Общая оценка времени: {plan_dict.get('estimated_duration', 0)} мин")
               
               return plan_dict
               
           except (json.JSONDecodeError, ValueError) as e:
               logger.warning(f"⚠️ Ошибка парсинга JSON: {e}. Используем улучшенный fallback.")
               return create_fallback_plan(goal, complexity, domain)

       except Exception as e:
           logger.error(f"❌ Ошибка во время работы улучшенной цепи: {e}")
           logger.info("🔄 Используем улучшенный fallback план")
           return create_fallback_plan(goal, complexity, domain)
