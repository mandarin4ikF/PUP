import logging
from typing import Optional, Tuple, Dict, Any
from datetime import timedelta
from src.utils.config_loader import load_config
from src.core.context import CONTEXT
from src.core.performance_optimizer import CacheType, global_optimizer
from src.core.vector_classifier import classifier as hybrid_classifier
from src.core.enhanced_classifier import EnhancedClassifier
from src.core.ultra_fast_classifier import ultra_fast_classifier
from src.core.hyper_speed_classifier import hyper_speed_classifier


logger = logging.getLogger(__name__)

ROUTER_SYSTEM_PROMPT = """
Ты — интеллектуальный анализатор задач 'Jarvis Router'. Проведи глубокий анализ запроса и определи его характеристики.

АНАЛИЗ СЛОЖНОСТИ:
- `simple`: Простые вопросы, объяснения, базовая информация (1-2 шага)
  Примеры: "Что такое ДНК?", "Объясни фотосинтез", "Когда была битва при Ватерлоо?", "Привет", "Как дела?"

- `medium`: Анализ, сравнения, решение задач, создание простого контента (3-5 шагов)
  Примеры: "Сравни Первую и Вторую мировые войны", "Создай простой калькулятор", "Объясни процесс митоза", "Напиши стихотворение о весне"

- `complex`: Исследования, многоэтапный анализ, создание сложных проектов с продвинутыми технологиями, ПОДРОБНЫЕ АНАЛИЗЫ (5+ шагов)
  Примеры: "Создай приложение с машинным обучением", "Разработай систему с ИИ", "Создай телеграм-бота", "Исследуй влияние климата на развитие цивилизаций", "Создай веб-приложение с базой данных", "Проведи комплексный анализ лечения пневмонии", "Детальный анализ", "Comprehensive analysis", "методы лечения", "диагностика", "исследование", "создай проект"
  
ВАЖНО: Любые задачи со словами "анализ", "комплексный", "подробный", "детальный", "comprehensive", "исследование", "создай проект", "создай приложение", "разработай", "методы лечения", "диагностика" ДОЛЖНЫ быть классифицированы как "complex".

ОЦЕНКА КОНТЕКСТА:
- Определи предметную область (история, биология, физика, литература, код, медицина, etc.)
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
   Маршрутизирует запросы, используя улучшенную многослойную классификацию.
   """
   def __init__(self, config_path: str = "src/config/routing.yaml"):
       try:
           self.config = load_config(config_path)
           self.router_model = self.config.get("router_model", "phi3:mini")
           self.complexity_map = self.config.get("complexity_map", {})
           self.enhanced_classifier = EnhancedClassifier()  # New enhanced classifier
           logger.info(f"Enhanced Router инициализирован. Модель: {self.router_model}")
       except Exception as e:
           logger.critical(f"Не удалось инициализировать Router: {e}")
           raise


   @global_optimizer.cached_llm_call(cache_type=CacheType.CLASSIFICATION, ttl=timedelta(hours=24))
   async def route(self, prompt: str) -> Tuple[str, Optional[str], Dict[str, Any]]:
       """
       Revolutionary vector-based classification with multi-tier fallback.
       Tier 1: Vector Classifier (semantic analysis)
       Tier 2: Hyper-Speed Classifier (<100μs)
       Tier 3: Ultra-Fast Classifier (<10ms)
       Tier 4: Enhanced Classifier (fallback)
       Returns: (complexity, model_name, analysis_data)
       """
       try:
           logger.info(f"🚀 Vector-based анализ запроса: {prompt[:100]}...")
           
           # Tier 1: Hybrid Vector Classifier (primary method - Vector + LLM!)
           hybrid_result = await hybrid_classifier.classify_async(prompt)
           
           # If hybrid classifier has good confidence, use it immediately
           if hybrid_result.confidence > 0.6:
               logger.info(f"✅ Hybrid classification (confidence: {hybrid_result.confidence:.2f}, method: {hybrid_result.method})")
               
               complexity = hybrid_result.complexity
               domain = hybrid_result.domain
               
               # Validate complexity
               if complexity not in self.complexity_map:
                   logger.warning(f"Hybrid classifier returned unknown complexity '{complexity}'. Using 'medium'.")
                   complexity = "medium"

               model_name = self.complexity_map.get(complexity)
               
               analysis = {
                   "complexity": complexity,
                   "domain_hints": [domain],
                   "analysis_depth": "expert" if complexity == "complex" else "intermediate" if complexity == "medium" else "basic",
                   "requires_sources": complexity in ["medium", "complex"],
                   "reasoning": f"Hybrid: {hybrid_result.reasoning} (Confidence: {hybrid_result.confidence:.2f})"
               }
               
               return complexity, model_name, analysis
           
           # Tier 2: Hyper-Speed Classifier if hybrid confidence is moderate
           if hybrid_result.confidence > 0.3:
               logger.info(f"⚠️ Moderate hybrid confidence ({hybrid_result.confidence:.2f}), trying hyper-speed...")
               hyper_result = await hyper_speed_classifier.classify_hyper_speed(prompt)
               
               # Combine hybrid and hyper-speed results
               if hyper_result.confidence > 0.7 or hyper_result.confidence > hybrid_result.confidence:
                   logger.info(f"⚡ Hyper-speed classification (confidence: {hyper_result.confidence:.2f}, time: {hyper_result.processing_time_us:.0f}μs)")
                   
                   complexity = hyper_result.complexity
                   domain = hyper_result.domain
                   
                   # Validate complexity
                   if complexity not in self.complexity_map:
                       logger.warning(f"Hyper classifier returned unknown complexity '{complexity}'. Using 'medium'.")
                       complexity = "medium"

                   model_name = self.complexity_map.get(complexity)
                   
                   analysis = {
                       "complexity": complexity,
                       "domain_hints": [domain],
                       "analysis_depth": "expert" if complexity == "complex" else "intermediate" if complexity == "medium" else "basic",
                       "requires_sources": complexity in ["medium", "complex"],
                       "reasoning": f"Multi-tier: Hybrid({hybrid_result.confidence:.2f})+Hyper({hyper_result.confidence:.2f}) → {hyper_result.reasoning}"
                   }
                   
                   return complexity, model_name, analysis
           
           # Tier 3: Ultra-Fast Classifier for low hybrid confidence
           logger.info(f"⚠️ Low hybrid confidence ({hybrid_result.confidence:.2f}), trying ultra-fast...")
           fast_result = await ultra_fast_classifier.classify_ultra_fast(prompt)
           
           if fast_result.confidence > 0.5:
               logger.info(f"✅ Ultra-fast classification (confidence: {fast_result.confidence:.2f}, time: {fast_result.processing_time_ms:.1f}ms)")
               
               complexity = fast_result.complexity
               domain = fast_result.domain
               
               # Validate complexity
               if complexity not in self.complexity_map:
                   logger.warning(f"Ultra-fast classifier returned unknown complexity '{complexity}'. Using 'medium'.")
                   complexity = "medium"

               model_name = self.complexity_map.get(complexity)
               
               analysis = {
                   "complexity": complexity,
                   "domain_hints": [domain],
                   "analysis_depth": "expert" if complexity == "complex" else "intermediate" if complexity == "medium" else "basic",
                   "requires_sources": complexity in ["medium", "complex"],
                   "reasoning": f"Multi-tier: Hybrid({hybrid_result.confidence:.2f})+Ultra({fast_result.confidence:.2f}) → {fast_result.reasoning}"
               }
               
               return complexity, model_name, analysis
           
           # Tier 4: Enhanced Classifier final fallback
           logger.info(f"⚠️ All fast methods failed, using enhanced classifier...")
           classification_result = await self.enhanced_classifier.classify(prompt)
           
           complexity = classification_result.complexity
           if complexity not in self.complexity_map:
               logger.warning(f"Enhanced classifier returned unknown category '{complexity}'. Using 'medium'.")
               complexity = "medium"

           model_name = self.complexity_map.get(complexity)
           
           # Convert classification result to analysis format
           analysis = {
               "complexity": complexity,
               "domain_hints": [classification_result.domain],
               "analysis_depth": "expert" if complexity == "complex" else "intermediate" if complexity == "medium" else "basic",
               "requires_sources": complexity in ["medium", "complex"],
               "reasoning": f"Multi-tier final fallback: Hybrid({hybrid_result.confidence:.2f}) → Enhanced({classification_result.confidence:.2f}, {classification_result.method_used})"
           }
           
           logger.info(f"✅ Enhanced анализ завершен:")
           logger.info(f"   Сложность: {complexity} (Confidence: {classification_result.confidence:.2f})")
           logger.info(f"   Домен: {classification_result.domain}")
           logger.info(f"   Метод: {classification_result.method_used}")
           logger.info(f"   Модель: {model_name}")
           
           return complexity, model_name, analysis

       except Exception as e:
           logger.error(f"Ошибка при hybrid-based маршрутизации: {e}. По умолчанию 'medium'.")
           fallback_analysis = {
               "complexity": "medium",
               "domain_hints": ["general"],
               "analysis_depth": "basic",
               "requires_sources": False,
               "reasoning": "Emergency fallback due to hybrid router error"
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
