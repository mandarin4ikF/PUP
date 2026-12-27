# ==============================================================================
# Файл: src/core/vector_classifier.py
# Назначение: Надёжная векторная классификация задач
# Описание: Заменяет хрупкую систему на устойчивую комбинацию:
#           1. Векторное сходство (основной метод)
#           2. LLM как fallback (когда векторы неуверены)
# ==============================================================================

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from sklearn.metrics.pairwise import cosine_similarity
import os
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class ClassificationResult:
    """Результат классификации."""
    domain: str  # code, biology, medicine, poetry, general и др.
    complexity: str  # simple, medium, complex
    confidence: float  # 0.0 - 1.0
    method: str  # "vector_similarity" или "llm_fallback"
    reasoning: str = ""


class ReliableVectorClassifier:
    """
    Надёжный классификатор на основе семантического сходства.
    Использует multilingual модель для лучшей работы с русским языком.
    """

    def __init__(self):
        self.model = None
        self.examples: List[Tuple[str, str, str]] = []  # (domain, complexity, text)
        self.vectors = None
        self._load_model()
        self._load_examples()
        self._encode_examples()

    def _load_model(self):
        """Загружает multilingual модель для лучшего понимания русского."""
        try:
            from sentence_transformers import SentenceTransformer
            # Лучше работает с русским, чем all-MiniLM-L6-v2
            self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            logger.info("✅ Модель загружена: paraphrase-multilingual-MiniLM-L12-v2")
        except Exception as e:
            logger.error(f"❌ Не удалось загрузить модель: {e}")
            self.model = None

    def _load_examples(self):
        """Загружает качественные эталонные примеры."""
        self.examples = [
            # === DOMAIN: code ===
            ("code", "simple", "Что такое Python?"),
            ("code", "medium", "Напиши простой калькулятор на Python"),
            ("code", "complex", "Создай веб-приложение с Django и базой данных"),

            # === DOMAIN: biology ===
            ("biology", "simple", "Что такое фотосинтез?"),
            ("biology", "medium", "Объясни процесс деления клетки"),
            ("biology", "complex", "Исследуй влияние мутаций ДНК на эволюцию видов"),

            # === DOMAIN: medicine ===
            ("medicine", "simple", "Какие симптомы у гриппа?"),
            ("medicine", "medium", "Сравни лечение пневмонии у взрослых и детей"),
            ("medicine", "complex", "Проанализируй клинические данные пациента и предложи диагноз"),

            # === DOMAIN: poetry ===
            ("poetry", "simple", "Что такое метафора?"),
            ("poetry", "medium", "Напиши стих про осень в стиле Есенина"),
            ("poetry", "complex", "Проанализируй символизм в поэзии Блока"),

            # === DOMAIN: general ===
            ("general", "simple", "Кто такой Наполеон?"),
            ("general", "medium", "Сравни демократию и авторитаризм"),
            ("general", "complex", "Разработай стратегию развития города на 10 лет"),
        ]

    def _encode_examples(self):
        """Кодирует все примеры заранее."""
        if self.model is None or not self.examples:
            return

        texts = [example[2] for example in self.examples]
        try:
            self.vectors = self.model.encode(texts)
            logger.info(f"✅ Эталонные векторы созданы: {len(self.examples)} примеров")
        except Exception as e:
            logger.error(f"❌ Ошибка кодирования примеров: {e}")
            self.vectors = None

    def classify(self, prompt: str) -> ClassificationResult:
        """
        Классифицирует запрос через векторное сравнение или LLM fallback.
        """
        if not prompt.strip():
            return ClassificationResult(
                domain="general",
                complexity="simple",
                confidence=0.3,
                method="fallback",
                reasoning="Пустой запрос"
            )

        # Попробуем векторное сходство
        vector_result = self._classify_with_vectors(prompt)
        if vector_result and vector_result.confidence >= 0.65:
            return vector_result

        # Если неуверен — используем LLM
        import asyncio
        llm_result = asyncio.run(self._classify_with_llm(prompt))
        return llm_result
    
    async def classify_async(self, prompt: str) -> ClassificationResult:
        """
        Async версия классификации для совместимости с router.
        """
        if not prompt.strip():
            return ClassificationResult(
                domain="general",
                complexity="simple",
                confidence=0.3,
                method="fallback",
                reasoning="Пустой запрос"
            )

        # Попробуем векторное сходство
        vector_result = self._classify_with_vectors(prompt)
        if vector_result and vector_result.confidence >= 0.65:
            return vector_result

        # Если неуверен — используем LLM
        llm_result = await self._classify_with_llm(prompt)
        return llm_result

    def _classify_with_vectors(self, prompt: str) -> Optional[ClassificationResult]:
        """Классификация через семантическое сходство."""
        if self.model is None or self.vectors is None:
            return None

        try:
            prompt_vec = self.model.encode([prompt])
            similarities = cosine_similarity(prompt_vec, self.vectors)[0]
            best_idx = int(np.argmax(similarities))
            best_sim = float(similarities[best_idx])

            domain, complexity, example_text = self.examples[best_idx]

            return ClassificationResult(
                domain=domain,
                complexity=complexity,
                confidence=best_sim,
                method="vector_similarity",
                reasoning=f"Ближайший пример: '{example_text}' (сходство: {best_sim:.3f})"
            )
        except Exception as e:
            logger.error(f"❌ Ошибка в векторной классификации: {e}")
            return None

    async def _classify_with_llm(self, prompt: str) -> ClassificationResult:
        """
        Fallback: используем LLM для классификации.
        Это медленнее, но надёжно.
        """
        try:
            # Импортируем правильный модуль
            from src.core.context import CONTEXT
            
            if not CONTEXT.ollama_client:
                raise Exception("Ollama client не инициализирован")

            system_msg = """
You are a request classifier. Respond ONLY with valid JSON. NO other text allowed.

Required format:
{"domain": "...", "complexity": "...", "reasoning": "..."}

Domains: code, biology, medicine, poetry, general
Complexity: simple, medium, complex

CRITICAL: Your response must start with { and end with }. No explanations, no "Here is", no additional text whatsoever!

Example valid response:
{"domain": "code", "complexity": "medium", "reasoning": "Programming task"}
            """

            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=system_msg,
                user_prompt=prompt
            )

            # Проверяем, что ответ не пустой
            if not response or not response.strip():
                raise Exception("Пустой ответ от LLM")

            # Парсим JSON с обработкой ошибок
            import json
            import re
            
            try:
                # Сначала пытаемся парсить как есть
                data = json.loads(response.strip())
            except json.JSONDecodeError as je:
                logger.warning(f"Не удалось парсить JSON ответ: {response[:100]}...")
                
                # Улучшенная экстракция JSON
                # 1. Ищем более сложные JSON структуры
                json_patterns = [
                    r'\{[^{}]*"domain"[^{}]*\}',  # JSON с domain
                    r'\{[^{}]*"complexity"[^{}]*\}',  # JSON с complexity
                    r'\{[^{}]*\}',  # Любой JSON объект
                ]
                
                data = None
                for pattern in json_patterns:
                    json_match = re.search(pattern, response, re.DOTALL)
                    if json_match:
                        try:
                            data = json.loads(json_match.group())
                            logger.info(f"JSON успешно извлечен с паттерном: {pattern}")
                            break
                        except json.JSONDecodeError:
                            continue
                
                if data is None:
                    logger.warning("JSON не найден ни одним паттерном. Используем text extraction")
                    data = self._extract_data_from_text(response)
            
            if not isinstance(data, dict):
                raise Exception(f"Ответ не является словарем: {type(data)}")

            domain = data.get("domain", "general")
            complexity = data.get("complexity", "medium")
            reasoning = data.get("reasoning", "LLM fallback")

            # Валидация
            valid_domains = {"code", "biology", "medicine", "poetry", "general"}
            valid_complexity = {"simple", "medium", "complex"}

            if domain not in valid_domains:
                domain = "general"
            if complexity not in valid_complexity:
                complexity = "medium"

            return ClassificationResult(
                domain=domain,
                complexity=complexity,
                confidence=0.85,
                method="llm_fallback",
                reasoning=f"LLM: {reasoning}"
            )

        except Exception as e:
            logger.error(f"❌ Ошибка в LLM fallback: {e}")
            # Последний fallback
            return ClassificationResult(
                domain="general",
                complexity="medium",
                confidence=0.5,
                method="emergency_fallback",
                reasoning="Все методы классификации недоступны"
            )
    
    def _extract_data_from_text(self, text: str) -> dict:
        """Извлекает данные классификации из текста, если JSON parsing не удался."""
        text_lower = text.lower()
        
        # Определяем домен по ключевым словам в ответе
        domain = "general"
        domain_patterns = {
            "code": ["code", "программ", "python", "script", "programming", "код", "javascript", "web", "app"],
            "medicine": ["medic", "здоров", "болезн", "лечени", "symptom", "симптом", "treatment", "health"],
            "biology": ["biolog", "биолог", "клетк", "днк", "cell", "dna", "evolution", "эволюция"],
            "poetry": ["poetr", "поэз", "стих", "verse", "poem", "рифм", "metaphor", "метафор"]
        }
        
        for domain_name, keywords in domain_patterns.items():
            if any(word in text_lower for word in keywords):
                domain = domain_name
                break
        
        # Определяем сложность
        complexity = "medium"  # По умолчанию
        
        complexity_patterns = {
            "simple": ["simple", "прост", "easy", "легк", "basic", "базов", "elementary"],
            "complex": ["complex", "сложн", "difficult", "трудн", "advanced", "продвинут", "sophisticated"]
        }
        
        for complexity_name, keywords in complexity_patterns.items():
            if any(word in text_lower for word in keywords):
                complexity = complexity_name
                break
        
        logger.info(f"Извлечено из текста: domain={domain}, complexity={complexity}")
        
        return {
            "domain": domain,
            "complexity": complexity,
            "reasoning": f"Извлечено из текста: {text[:50]}..."
        }


# Глобальный экземпляр
classifier = ReliableVectorClassifier()