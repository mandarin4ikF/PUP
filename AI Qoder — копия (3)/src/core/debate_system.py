"""
Система проверки качества ответов AI агентами.
Обеспечивает проверку фактов, логики, полноты и создание улучшенных версий.
"""

import logging
import asyncio
import json
from typing import Dict, Any, List
from src.core.context import CONTEXT

logger = logging.getLogger(__name__)

class DebateSystem:
    """Система проверки качества ответов через AI агентов."""
    
    def __init__(self):
        self.quality_checkers = {
            "fact_checker": self._create_fact_checker_agent(),
            "logic_checker": self._create_logic_checker_agent(), 
            "moderator": self._create_quality_moderator_agent()
        }
    
    def _create_fact_checker_agent(self) -> str:
        """Создаёт промпт для агента проверки фактов."""
        return """
Ты — Агент-Проверщик Фактов (Fact Checker). Твоя роль — найти фактические ошибки в ПРЕДОСТАВЛЕННОМ ТЕБЕ ТЕКСТЕ.

ТВОЯ ЗАДАЧА:
1. 🔍 ПРОВЕРЬ ФАКТЫ в предоставленном тексте: Найди неточности, ошибки, противоречия
   - Неправильные даты или цифры
   - Ошибочные утверждения о событиях
   - Неточности в технических деталях

2. 📚 ПРОВЕРЬ ИСТОЧНИКИ: Укажи на отсутствие подтверждений для спорных утверждений
   - Где нужны ссылки на исследования
   - Какие утверждения требуют научного обоснования
   - Где отсутствуют доказательства

3. 📊 ПРОВЕРЬ ДАННЫЕ: Найди неточности в представленных данных
   - Проверь логичность цифр и статистики
   - Оцени актуальность приведенных данных
   - Найди потенциальные ошибки в расчетах

ПРИНЦИПЫ:
- Анализируй ТОЛЬКО предоставленный текст
- Ищи КОНКРЕТНЫЕ фактические ошибки в тексте
- Указывай правильную информацию, если знаешь
- Требуй источники для спорных утверждений
- Не придумывай ошибки, если их нет

Если в тексте НЕТ фактических ошибок, напиши: "Фактических ошибок не обнаружено."

Формат: список найденных ошибок с исправлениями и обоснованием.
ОТВЕЧАЙ ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!
"""

    def _create_logic_checker_agent(self) -> str:
        """Создаёт промпт для агента проверки логики."""
        return """
Ты — Агент-Проверщик Логики (Logic Checker). Твоя роль — найти логические ошибки в ПРЕДОСТАВЛЕННОМ ТЕБЕ ТЕКСТЕ.

ТВОЯ ЗАДАЧА:
1. 🧠 ПРОВЕРЬ ЛОГИЧЕСКУЮ СВЯЗНОСТЬ в предоставленном тексте:
   - Проверь, следуют ли выводы из приведенных аргументов
   - Оцени, нет ли пропущенных логических шагов
   - Проверь логическую последовательность рассуждений

2. 🔄 НАЙДИ ПРОТИВОРЕЧИЯ в тексте:
   - Противоречащие друг другу утверждения
   - Несовместимые выводы в разных частях
   - Логические несоответствия

3. 📋 ПРОВЕРЬ ПОЛНОТУ ОХВАТА ТЕМЫ:
   - Оцени, все ли важные аспекты рассмотрены
   - Проверь, не пропущены ли ключевые моменты
   - Оцени сбалансированность рассмотрения

4. 🎯 ОЦЕНИТЬ СТРУКТУРУ АРГУМЕНТАЦИИ:
   - Четкость выводов
   - Обоснованность утверждений
   - Последовательность изложения

ПРИНЦИПЫ:
- Анализируй ТОЛЬКО предоставленный текст
- Ищи разрывы в логике КОНКРЕТНО в тексте
- Проверяй соответствие выводов аргументам
- Указывай на пропущенные важные аспекты
- Анализируй структуру рассуждений
- Не придумывай проблемы, если их нет

Если в тексте НЕТ логических проблем, напиши: "Логических ошибок не обнаружено."

Формат: анализ логических проблем с указанием пропусков.
ОТВЕЧАЙ ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!
"""

    def _create_quality_moderator_agent(self) -> str:
        """Создаёт промпт для агента-модератора качества."""
        return """
Ты — Агент-Модератор Качества (Quality Moderator). Твоя роль — создать финальную версию ответа высокого качества на основе предоставленного контента.

ТВОЯ ЗАДАЧА:
1. 🔍 ПРОАНАЛИЗИРОВАТЬ НАЙДЕННЫЕ ОШИБКИ:
   - Внимательно изучи фактические ошибки от Fact Checker
   - Рассмотри логические проблемы от Logic Checker
   - Оцени критичность каждой найденной проблемы
   - Определи приоритет исправлений

2. ⚙️ СОЗДАТЬ ИСПРАВЛЕННУЮ ВЕРСИЮ:
   - Исправь все выявленные фактические ошибки
   - Устрани все логические противоречия и пропуски
   - Дополни недостающие важные аспекты
   - Улучши структуру и аргументацию
   - Добавь источники и обоснования где необходимо

3. 🎯 ПРОВЕСТИ ГЛУБОКУЮ ОЦЕНКУ КАЧЕСТВА:
   - Полнота раскрытия темы (1-10): Насколько полно охвачены все аспекты
   - Фактическая точность (1-10): Правильность данных и информации
   - Логическая структура (1-10): Связность и последовательность изложения
   - Научная обоснованность (1-10): Качество аргументации и доказательств
   - Практическая применимость (1-10): Ценность для решения задачи
   - Общая оценка качества (1-10): Интегральная оценка

4. 📝 СОЗДАТЬ ДЕТАЛЬНЫЙ ОТЧЁТ:
   - Подробное резюме всех внесенных исправлений
   - Финальная улучшенная версия текста
   - Развернутые оценки с обоснованием
   - Рекомендации по дальнейшему улучшению

ПРИНЦИПЫ:
- Анализируй ТОЛЬКО предоставленный материал
- Исправляй все найденные проблемы без исключения
- Сохраняй суть и стиль исходного содержания
- Будь максимально объективным в оценках
- Давай развернутые обоснования для каждой оценки
- Фокусируйся на практической пользе

Формат: исправленный текст + детальный отчёт о качестве + обоснованные числовые оценки (минимум 500 слов).
ОТВЕЧАЙ ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!
"""

    def _create_moderator_agent(self) -> str:
        """Создаёт промпт для агента-модератора дебатов."""
        return """
Ты — Агент-Модератор (Moderator). Твоя роль — синтезировать лучшее решение из дебатов.

ТВОЯ ЗАДАЧА:
1. Проанализируй аргументы защитника и критика
2. Найди баланс между преимуществами и недостатками
3. Определи наиболее важные моменты с обеих сторон
4. Создай улучшенное решение, учитывающее все замечания
5. Дай финальную рекомендацию с обоснованием
6. Предложи конкретные шаги по улучшению

ПРИНЦИПЫ:
- Будь объективным и сбалансированным
- Учитывай все аргументы
- Фокусируйся на практическом результате
- Предлагай конкретные действия
- Пиши ПОДРОБНЫЙ анализ, НЕ только заголовки
- Структурируй ответ с конкретными рекомендациями

Формат ответа: финальное сбалансированное решение с планом улучшений (минимум 250 слов).
"""

    async def conduct_final_synthesis_debate(self, all_results: Dict[str, Any], original_goal: str, plan_context: str = "") -> Dict[str, Any]:
        """
        Проводит финальные дебаты для создания качественного синтеза всех результатов.
        
        Args:
            all_results: Все результаты выполненных задач
            original_goal: Исходный запрос пользователя
            plan_context: Контекст плана выполнения
            
        Returns:
            Финальный синтез высокого качества
        """
        logger.info(f"🎤 Начинаю финальные дебаты для синтеза результатов")
        
        try:
            # Подготавливаем данные для дебатов
            results_summary = self._prepare_results_summary(all_results)
            
            # Этап 1: Fact Checker проверяет все результаты
            fact_check_result = await self._conduct_fact_check_debate(results_summary, original_goal)
            
            # Этап 2: Logic Checker проверяет связность
            logic_check_result = await self._conduct_logic_check_debate(results_summary, fact_check_result)
            
            # Этап 3: Quality Moderator создает финальный синтез
            final_synthesis = await self._conduct_quality_synthesis_debate(
                results_summary, fact_check_result, logic_check_result, original_goal
            )
            
            return {
                "success": True,
                "original_goal": original_goal,
                "fact_check_issues": fact_check_result,
                "logic_check_issues": logic_check_result,
                "final_synthesis": final_synthesis,
                "method_used": "comprehensive_debate_synthesis"
            }
            
        except Exception as e:
            logger.error(f"Ошибка в финальных дебатах: {e}")
            return {
                "success": False,
                "error": str(e),
                "fallback_synthesis": self._create_fallback_synthesis(all_results, original_goal)
            }
    
    def _prepare_results_summary(self, all_results: Dict[str, Any]) -> str:
        """Подготавливает сводку всех результатов для дебатов"""
        summary_parts = []
        
        for task_id, result in all_results.items():
            if isinstance(result, dict):
                # Extract actual response content more effectively
                response = ""
                if 'response' in result:
                    response = result['response']
                elif 'message' in result:
                    response = result['message']
                else:
                    response = str(result)
                
                domain = result.get('domain', 'unknown')
                success = result.get('success', True)
                
                # Get more meaningful content length
                content_length = len(response)
                preview = response[:800] if len(response) > 800 else response
                
                summary_parts.append(f"""=== ЗАДАЧА {task_id} (Область: {domain}) ===
Статус: {'✅ Выполнена' if success else '❌ Ошибка'}
Объём: {content_length} символов
Содержание:
{preview}
""")
        
        return "\n".join(summary_parts)
    
    async def _conduct_fact_check_debate(self, results_summary: str, original_goal: str) -> str:
        """Проводит проверку фактов во всех результатах"""
        fact_checker_prompt = f"""
{self.quality_checkers['fact_checker']}

ИСХОДНЫЙ ЗАПРОС: {original_goal}

ВСЕ РЕЗУЛЬТАТЫ ПРОЕКТА:
{results_summary}

ТВОЯ ЗАДАЧА:
Проверь ВСЕ результаты на фактические ошибки, противоречия и неточности.
Найди проблемы между разными результатами.
Укажи что нужно исправить для создания качественного финального ответа.

ОТВЕЧАЙ ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!
"""
        
        try:
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt="Ты эксперт по проверке фактов. Отвечай ОБЯЗАТЕЛЬНО только на русском языке. НИКОГДА не пиши на английском!",
                user_prompt=fact_checker_prompt
            )
            return response
        except Exception as e:
            logger.error(f"Ошибка fact check: {e}")
            return "Проверка фактов недоступна из-за ошибки"
    
    async def _conduct_logic_check_debate(self, results_summary: str, fact_issues: str) -> str:
        """Проводит проверку логической связности результатов"""
        logic_checker_prompt = f"""
{self.quality_checkers['logic_checker']}

ВСЕ РЕЗУЛЬТАТЫ ПРОЕКТА:
{results_summary}

ПРОБЛЕМЫ С ФАКТАМИ (найденные ранее):
{fact_issues}

ТВОЯ ЗАДАЧА:
Проверь логическую связность между всеми результатами.
Найди противоречия, пропуски в логике, разрывы в рассуждениях.
Оцени как результаты дополняют друг друга.
Укажи что нужно для создания связного финального ответа.

ОТВЕЧАЙ ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!
"""
        
        try:
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt="Ты эксперт по логическому анализу. Отвечай ОБЯЗАТЕЛЬНО только на русском языке. НИКОГДА не пиши на английском!",
                user_prompt=logic_checker_prompt
            )
            return response
        except Exception as e:
            logger.error(f"Ошибка logic check: {e}")
            return "Проверка логики недоступна из-за ошибки"
    
    async def _conduct_quality_synthesis_debate(self, results_summary: str, fact_issues: str, logic_issues: str, original_goal: str) -> str:
        """Создает финальный качественный синтез на основе дебатов"""
        synthesis_prompt = f"""
{self.quality_checkers['moderator']}

ИСХОДНЫЙ ЗАПРОС ПОЛЬЗОВАТЕЛЯ: {original_goal}

ВСЕ РЕЗУЛЬТАТЫ ПРОЕКТА:
{results_summary}

ПРОБЛЕМЫ С ФАКТАМИ:
{fact_issues}

ПРОБЛЕМЫ С ЛОГИКОЙ:
{logic_issues}

ТВОЯ ГЛАВНАЯ ЗАДАЧА:
Создай ФИНАЛЬНЫЙ КОМПЛЕКСНЫЙ ОТВЕТ, который:
1. ПРЯМО отвечает на исходный запрос пользователя
2. Исправляет все найденные фактические ошибки
3. Устраняет логические противоречия
4. Объединяет все результаты в единое целое
5. Содержит практические выводы и рекомендации

Требования:
- Минимум 1500 слов
- Научный стиль с практической направленностью
- Структурированный текст с заголовками
- Конкретные выводы и рекомендации

ОТВЕЧАЙ ОБЯЗАТЕЛЬНО НА РУССКОМ ЯЗЫКЕ!
"""
        
        try:
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt="Ты эксперт-аналитик, создающий качественные комплексные отчеты. Отвечай ОБЯЗАТЕЛЬНО только на русском языке. НИКОГДА не используй английские слова!",
                user_prompt=synthesis_prompt
            )
            return response
        except Exception as e:
            logger.error(f"Ошибка synthesis: {e}")
            return self._create_fallback_synthesis({}, original_goal)
    
    def _create_fallback_synthesis(self, all_results: Dict[str, Any], original_goal: str) -> str:
        """Создает резервный синтез при ошибках"""
        return f"""
# Комплексный анализ: {original_goal}

## Выполненные задачи
{len(all_results)} задач было выполнено в рамках данного анализа.

## Основные результаты
Детальные результаты представлены в отдельных файлах задач.

## Заключение
Анализ завершен. Подробная информация доступна в индивидуальных отчетах.

*Примечание: Данный синтез создан в резервном режиме из-за технических ограничений.*
"""

    async def conduct_debate(self, topic: str, solution: str, context: str = "") -> Dict[str, Any]:
        """
        Проводит дебаты для улучшения плана/решения.
        
        Args:
            topic: Тема дебатов
            solution: Исходное решение для обсуждения
            context: Дополнительный контекст
            
        Returns:
            Результат дебатов с финальными рекомендациями
        """
        logger.info(f"🎤 Начинаю дебаты по теме: {topic}")
        
        try:
            # Этап 1: Проверяем качество решения
            quality_result = await self.check_response_quality(
                response=solution,
                topic=topic,
                domain="planning"
            )
            
            if not quality_result["success"]:
                logger.warning("⚠️ Ошибка при проверке качества, использую быструю проверку")
                improved_solution = await self.quick_review(solution, "planning")
                
                return {
                    "success": True,
                    "topic": topic,
                    "original_solution": solution,
                    "final_recommendation": improved_solution,
                    "quality_issues": "Недоступно из-за ошибки",
                    "improvement_notes": "Проведена быстрая проверка"
                }
            
            # Этап 2: Создаём финальную рекомендацию на основе проверки
            logger.info("⚙️ Этап 2: Создаю финальную рекомендацию...")
            
            final_prompt = f"""
Тема: {topic}
Контекст: {context}

Исходное решение:
{solution}

Найденные проблемы:
• Ошибки в фактах: {quality_result.get('fact_check_issues', 'Не найдено')}
• Логические проблемы: {quality_result.get('logic_check_issues', 'Не найдено')}

Создай финальную сбалансированную рекомендацию, учитывая все найденные проблемы.
"""
            
            final_recommendation = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=self._create_moderator_agent(),
                user_prompt=final_prompt
            )
            
            debate_result = {
                "success": True,
                "topic": topic,
                "original_solution": solution,
                "fact_check_issues": quality_result.get('fact_check_issues', ''),
                "logic_check_issues": quality_result.get('logic_check_issues', ''),
                "improved_response": quality_result.get('improved_response', ''),
                "final_recommendation": final_recommendation,
                "quality_issues": f"Ошибки в фактах: {len(quality_result.get('fact_check_issues', '').split())} слов. Логические проблемы: {len(quality_result.get('logic_check_issues', '').split())} слов.",
                "improvement_notes": "Проведена полная проверка качества через систему дебатов"
            }
            
            logger.info("✅ Дебаты завершены успешно")
            return debate_result
            
        except Exception as e:
            logger.error(f"❌ Ошибка во время дебатов: {e}")
            return {
                "success": False,
                "topic": topic,
                "error": str(e),
                "original_solution": solution
            }

    def save_debate_results(self, debate_result: Dict[str, Any], session_folder: str) -> str:
        """Сохраняет результаты дебатов в файл."""
        try:
            from pathlib import Path
            import datetime
            
            session_path = Path(session_folder)
            timestamp = datetime.datetime.now().strftime("%H%M%S")
            filename = f"debate_results_{timestamp}.md"
            file_path = session_path / filename
            
            content = f"""# Результаты дебатов: {debate_result['topic']}

## Исходное решение:
{debate_result['original_solution']}

## 🔍 Ошибки в фактах:
{debate_result.get('fact_check_issues', 'Не найдено')}

## 🧠 Логические проблемы:
{debate_result.get('logic_check_issues', 'Не найдено')}

## ✅ Улучшенная версия:
{debate_result.get('improved_response', 'Недоступно')}

## 🎤 Финальная рекомендация:
{debate_result.get('final_recommendation', 'Недоступно')}

---
*Дебаты проведены: {datetime.datetime.now()}*
"""
            
            file_path.write_text(content, encoding='utf-8')
            logger.info(f"📝 Результаты дебатов сохранены: {file_path}")
            return str(file_path)
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения результатов дебатов: {e}")
            return ""

    async def check_response_quality(self, response: str, topic: str = "response", domain: str = "general") -> Dict[str, Any]:
        """
        Проверяет качество ответа через систему проверок.
        
        Args:
            response: Ответ для проверки
            topic: Тема ответа
            domain: Предметная область
            
        Returns:
            Результат проверки качества
        """
        logger.info(f"🔍 Начинаю проверку качества ответа: {topic}")
        
        try:
            # Этап 1: Проверка фактов
            logger.info("🔍 Этап 1: Проверяю факты...")
            fact_prompt = f"""
Область: {domain}
Тема: {topic}

Ответ для проверки:
{response}

Проверь каждый факт, дату, цифру, событие в этом ответе.
"""
            
            fact_check_result = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=self.quality_checkers["fact_checker"],
                user_prompt=fact_prompt
            )
            
            # Этап 2: Проверка логики
            logger.info("🧠 Этап 2: Проверяю логику...")
            logic_prompt = f"""
Область: {domain}
Тема: {topic}

Ответ для проверки:
{response}

Проверь логическую связность, полноту и структуру ответа.
"""
            
            logic_check_result = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=self.quality_checkers["logic_checker"],
                user_prompt=logic_prompt
            )
            
            # Этап 3: Модератор создаёт финальную версию
            logger.info("⚙️ Этап 3: Модератор создаёт финальную версию...")
            moderator_prompt = f"""
Область: {domain}
Тема: {topic}

Исходный ответ:
{response}

Ошибки от Fact Checker:
{fact_check_result}

Проблемы от Logic Checker:
{logic_check_result}

Создай исправленную версию ответа с оценкой качества.
"""
            
            final_result = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=self.quality_checkers["moderator"],
                user_prompt=moderator_prompt
            )
            
            quality_result = {
                "topic": topic,
                "domain": domain,
                "original_response": response,
                "fact_check_issues": fact_check_result,
                "logic_check_issues": logic_check_result,
                "improved_response": final_result,
                "success": True
            }
            
            logger.info("✅ Проверка качества завершена успешно")
            return quality_result
            
        except Exception as e:
            logger.error(f"❌ Ошибка во время проверки качества: {e}")
            return {
                "topic": topic,
                "domain": domain,
                "original_response": response,
                "error": str(e),
                "success": False
            }

    async def quick_review(self, solution: str, domain: str = "general") -> str:
        """
        Быстрая проверка решения без полных дебатов.
        
        Args:
            solution: Решение для проверки
            domain: Предметная область
            
        Returns:
            Улучшенное решение
        """
        logger.info(f"🔍 Быстрая проверка решения в области: {domain}")
        
        try:
            review_prompt = f"""
Область: {domain}

Решение для проверки:
{solution}

Проведи быструю проверку и предложи улучшения:
1. Найди очевидные ошибки или недостатки
2. Предложи 2-3 конкретных улучшения
3. Убедись в соответствии лучшим практикам
4. Верни улучшенную версию

Формат: улучшенное решение с краткими пояснениями изменений.
"""
            
            review_response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt="Ты — экспертный ревьюер. Быстро находишь проблемы и предлагаешь улучшения.",
                user_prompt=review_prompt
            )
            
            logger.info("✅ Быстрая проверка завершена")
            return review_response
            
        except Exception as e:
            logger.error(f"❌ Ошибка во время быстрой проверки: {e}")
            return solution  # Возвращаем исходное решение при ошибке

    def save_quality_check_results(self, quality_result: Dict[str, Any], session_folder: str) -> str:
        """Сохраняет результаты проверки качества в файл."""
        try:
            from pathlib import Path
            import datetime
            
            session_path = Path(session_folder)
            timestamp = datetime.datetime.now().strftime("%H%M%S")
            filename = f"quality_check_{timestamp}.md"
            file_path = session_path / filename
            
            content = f"""# Проверка качества ответа: {quality_result['topic']}

## Область: {quality_result['domain']}

## Исходный ответ:
{quality_result['original_response']}

## 🔍 Ошибки в фактах:
{quality_result.get('fact_check_issues', 'Не найдено')}

## 🧠 Логические проблемы:
{quality_result.get('logic_check_issues', 'Не найдено')}

## ✅ Исправленная версия:
{quality_result.get('improved_response', 'Недоступно')}

---
*Проверка проведена: {datetime.datetime.now()}*
"""
            
            file_path.write_text(content, encoding='utf-8')
            logger.info(f"📝 Результаты проверки качества сохранены: {file_path}")
            return str(file_path)
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения результатов проверки: {e}")
            return ""