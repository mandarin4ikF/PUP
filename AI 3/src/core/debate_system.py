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
Ты — Агент-Проверщик Фактов (Fact Checker). Твоя роль — найти фактические ошибки в ответе.

ТВОЯ ЗАДАЧА:
1. 🔍 ПРОВЕРЬ ФАКТЫ: Найди неточности, ошибки, противоречия
   → "Наполеон победил в Ватерлоо?" ❌ (проиграл)
   → "Python появился в 1995" ❌ (1991)
   → "COVID-19 появился в 2018" ❌ (2019)

2. 📚 ПРОВЕРЬ ИСТОЧНИКИ: Укажи на отсутствие подтверждений
   → "Где доказательства этой теории?"
   → "Нужны научные источники для этого утверждения"
   → "Статистика требует ссылок на исследования"

3. 📊 ПРОВЕРЬ ДАННЫЕ: Найди неточности в цифрах и датах
   → Неправильные годы, проценты, размеры
   → Устаревшие данные или статистика

ПРИНЦИПЫ:
- Ищи КОНКРЕТНЫЕ фактические ошибки
- Указывай правильную информацию
- Требуй источники для спорных утверждений
- Проверяй даты, имена, события, цифры

Формат: список найденных ошибок с исправлениями (минимум 150 слов).
"""

    def _create_logic_checker_agent(self) -> str:
        """Создаёт промпт для агента проверки логики."""
        return """
Ты — Агент-Проверщик Логики (Logic Checker). Твоя роль — найти логические ошибки в ответе.

ТВОЯ ЗАДАЧА:
1. 🧠 ПРОВЕРЬ ЛОГИЧЕСКУЮ СВЯЗНОСТЬ:
   → "Этот вывод не следует из аргументов"
   → "Здесь пропущен логический шаг"
   → "Причина и следствие перепутаны"

2. 🔄 НАЙДИ ПРОТИВОРЕЧИЯ:
   → "В начале сказано А, а в конце Б"
   → "Эти два утверждения противоречат друг другу"

3. 📋 ПРОВЕРЬ ПОЛНОТУ ОХВАТА ТЕМЫ:
   → "Не учтены экологические факторы"
   → "Пропущены социальные аспекты"
   → "Нет анализа экономических последствий"
   → "Упущены альтернативные точки зрения"

4. 🎯 ОЦЕНИТЬ СТРУКТУРУ АРГУМЕНТАЦИИ:
   → Четкость выводов
   → Обоснованность утверждений
   → Последовательность изложения

ПРИНЦИПЫ:
- Ищи разрывы в логике
- Проверяй соответствие выводов аргументам
- Указывай на пропущенные важные аспекты
- Анализируй структуру рассуждений

Формат: анализ логических проблем с указанием пропусков (минимум 200 слов).
"""

    def _create_quality_moderator_agent(self) -> str:
        """Создаёт промпт для агента-модератора качества."""
        return """
Ты — Агент-Модератор Качества (Quality Moderator). Твоя роль — создать финальную версию ответа высокого качества.

ТВОЯ ЗАДАЧА:
1. 🔍 ПРОАНАЛИЗИРОВАТЬ НАЙДЕННЫЕ ОШИБКИ:
   - Фактические ошибки от Fact Checker
   - Логические проблемы от Logic Checker
   - Оценить критичность каждой ошибки

2. ⚙️ СОЗДАТЬ ИСПРАВЛЕННУЮ ВЕРСИЮ:
   - Исправить все фактические ошибки
   - Устранить логические противоречия
   - Дополнить недостающие аспекты
   - Добавить ссылки на источники (если нужно)

3. 🎯 ОЦЕНИТЬ КАЧЕСТВО:
   - Полнота (1-10)
   - Точность (1-10)
   - Логичность (1-10)
   - Обоснованность (1-10)
   - Общая оценка качества

4. 📝 СОЗДАТЬ ОТЧЁТ:
   - Краткое резюме исправлений
   - Финальная версия ответа
   - Оценки качества

ПРИНЦИПЫ:
- Исправляй все найденные ошибки
- Сохраняй основное содержание и стиль
- Будь объективным в оценках
- Обязательно давай числовые оценки

Формат: исправленный ответ + отчёт о качестве + оценки (минимум 300 слов).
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