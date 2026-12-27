import logging
from typing import Optional, Tuple, Dict, Any
from datetime import timedelta
from src.utils.config_loader import load_config
from src.core.context import CONTEXT
from src.core.performance_optimizer import CacheType, global_optimizer


logger = logging.getLogger(__name__)

ROUTER_SYSTEM_PROMPT = """
Ты — интеллектуальный анализатор задач 'Jarvis Router'. Проведи глубокий анализ запроса и определи его характеристики.

АНАЛИЗ СЛОЖНОСТИ:
- `simple`: Простые вопросы, объяснения, базовая информация (1-2 шага)
  Примеры: "Что такое ДНК?", "Объясни фотосинтез", "Когда была битва при Ватерлоо?"

- `medium`: Анализ, сравнения, решение задач, создание простого контента (3-5 шагов)
  Примеры: "Сравни Первую и Вторую мировые войны", "Создай простой калькулятор", "Объясни процесс митоза"

- `complex`: Исследования, многоэтапный анализ, создание сложных проектов с продвинутыми технологиями (5+ шагов)
  Примеры: "Создай приложение с машинным обучением", "Разработай систему с ИИ", "Создай телеграм-бота", "Исследуй влияние климата на развитие цивилизаций", "Создай веб-приложение с базой данных"
  
  ВАЖНО: Задачи, которые требуют создания ПОДРОБНОГО АНАЛИЗА с НЕСКОЛЬКИМИ ЭТАПАМИ, МНОЖЕСТВЕННЫХ КОМПОНЕНТОВ или ИССЛЕДОВАНИЙ ДОЛЖНЫ быть классифицированы как "complex", даже если кажутся средней сложности.

ОЦЕНКА КОНТЕКСТА:
- Определи предметную область (история, биология, физика, литература, etc.)
- Оцени требуемую глубину анализа (поверхностный, средний, экспертный)
- Выяви потребность в источниках и фактах
- Определи творческий vs аналитический подход

ФОРМАТ ОТВЕТА (строго JSON):
{
  "complexity": "simple|medium|complex",
  "domain_hints": ["biology", "education"],
  "analysis_depth": "basic|intermediate|expert",
  "requires_sources": true,
  "reasoning": "Краткое объяснение решения"
}

Запрос: {prompt}
"""


class RequestRouter:
   """
   Маршрутизирует запросы, используя LLM для интеллектуальной классификации.
   """
   def __init__(self, config_path: str = "src/config/routing.yaml"):
       try:
           self.config = load_config(config_path)
           self.router_model = self.config.get("router_model", "phi3:mini")
           self.complexity_map = self.config.get("complexity_map", {})
           logger.info(f"LLM-Роутер инициализирован. Модель для маршрутизации: {self.router_model}")
       except Exception as e:
           logger.critical(f"Не удалось инициализировать LLM-Роутер: {e}")
           raise


   @global_optimizer.cached_llm_call(cache_type=CacheType.CLASSIFICATION, ttl=timedelta(hours=24))
   async def route(self, prompt: str) -> Tuple[str, Optional[str], Dict[str, Any]]:
       """
       Классифицирует промпт с помощью LLM и возвращает уровень сложности, модель и анализ.
       Returns: (complexity, model_name, analysis_data)
       """
       try:
           logger.info(f"🧠 Анализирую запрос: {prompt[:100]}...")
           
           # Получаем анализ от LLM
           raw_classification = await CONTEXT.ollama_client.invoke(
               model=self.router_model,
               system_prompt=ROUTER_SYSTEM_PROMPT,
               user_prompt=prompt
           )
          
           # Парсим JSON ответ
           analysis = self._parse_analysis(raw_classification)
           complexity = analysis.get("complexity", "medium")

           if complexity not in self.complexity_map:
               logger.warning(f"LLM-роутер вернул неизвестную категорию '{complexity}'. По умолчанию используется 'medium'.")
               complexity = "medium"

           model_name = self.complexity_map.get(complexity)
           
           logger.info(f"✅ Анализ завершен:")
           logger.info(f"   Сложность: {complexity}")
           logger.info(f"   Домены: {analysis.get('domain_hints', [])}")
           logger.info(f"   Глубина: {analysis.get('analysis_depth', 'basic')}")
           logger.info(f"   Модель: {model_name}")
           
           return complexity, model_name, analysis

       except Exception as e:
           logger.error(f"Ошибка при LLM-маршрутизации: {e}. По умолчанию используется 'medium'.")
           fallback_analysis = {
               "complexity": "medium",
               "domain_hints": ["general"],
               "analysis_depth": "basic",
               "requires_sources": False,
               "reasoning": "Fallback due to router error"
           }
           return "medium", self.complexity_map.get("medium"), fallback_analysis

   def _parse_analysis(self, raw_response: str) -> Dict[str, Any]:
       """Парсит JSON ответ от LLM с fallback логикой."""
       import json
       import re
       
       try:
           # Ищем JSON в ответе
           json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
           if json_match:
               json_str = json_match.group()
               analysis = json.loads(json_str)
               
               # Валидация обязательных полей
               if "complexity" not in analysis:
                   analysis["complexity"] = "medium"
               
               if analysis["complexity"] not in ["simple", "medium", "complex"]:
                   analysis["complexity"] = "medium"
               
               return analysis
               
       except Exception as e:
           logger.warning(f"Ошибка парсинга анализа: {e}")
       
       # Fallback анализ
       return {
           "complexity": "medium",
           "domain_hints": ["general"],
           "analysis_depth": "basic",
           "requires_sources": False,
           "reasoning": "Fallback analysis due to parsing error"
       }
