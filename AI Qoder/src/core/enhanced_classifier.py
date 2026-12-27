"""
Enhanced Multi-Layer Classification System for Improved Accuracy
Combines rule-based, pattern-based, and LLM-based classification
"""

import re
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from src.core.context import CONTEXT

logger = logging.getLogger(__name__)

@dataclass
class ClassificationResult:
    """Result of classification with confidence and reasoning"""
    complexity: str
    domain: str
    confidence: float
    reasoning: str
    method_used: str

class EnhancedClassifier:
    """
    Multi-layer classifier that combines multiple approaches for maximum accuracy
    """
    
    def __init__(self):
        self.complexity_patterns = self._init_complexity_patterns()
        self.domain_patterns = self._init_domain_patterns()
        self.complexity_keywords = self._init_complexity_keywords()
        self.domain_keywords = self._init_domain_keywords()
        
    def _init_complexity_patterns(self) -> Dict[str, List[str]]:
        """Initialize regex patterns for complexity detection"""
        return {
            'simple': [
                r'^(что|когда|где|кто|как дела|привет|hello|hi)\b',
                r'\b(определение|что такое|как называется|simple|basic)\b',
                r'^[а-яa-z\s]{1,20}\?$',  # Short questions
            ],
            'medium': [
                r'\b(сравн|различ|объясн|опиш|расскаж|создай простой|write.*poem|compare)\b',
                r'\b(процесс|механизм|принцип|алгоритм|метод)\b',
                r'\b(стихотворение|рассказ|поэм|story|poem)\b',
            ],
            'complex': [
                r'\b(анализ|исследован|разработ|создай.*приложение|создай.*систему)\b',
                r'\b(комплексн|подробн|детальн|comprehensive|detailed|in-depth)\b',
                r'\b(машинн.*обучен|искусственн.*интеллект|нейронн.*сеть|ml|ai|deep learning)\b',
                r'\b(веб-приложение|телеграм.*бот|базой.*данных|database|api)\b',
                r'\b(диагностик|лечени|терапи|методы.*лечения|diagnosis|treatment)\b',
            ]
        }
    
    def _init_domain_patterns(self) -> Dict[str, List[str]]:
        """Initialize regex patterns for domain detection"""
        return {
            'biology': [
                r'\b(фотосинтез|митоз|мейоз|днк|рнк|генетик|эволюц|клетк|организм)\b',
                r'\b(биолог|живых.*организм|экосистем|биоценоз|photosynthesis|dna|rna)\b',
                r'\b(белок|фермент|мутаци|наследств|популяци|видообразован)\b',
            ],
            'history': [
                r'\b(истори|древн|средневеков|война|битва|цивилизаци|империи)\b',
                r'\b(рим|греци|египет|месопотами|персия|history|ancient|medieval)\b',
                r'\b(век|эпоха|период|династи|правител|король|царь|император)\b',
            ],
            'medicine': [
                r'\b(медицин|болезн|лечени|диагностик|симптом|терапи|врач)\b',
                r'\b(пневмони|грипп|рак|диабет|гипертони|medicine|disease|treatment)\b',
                r'\b(препарат|лекарств|клиник|госпитал|здоровь|патолог)\b',
            ],
            'code': [
                r'\b(програм|код|приложени|разработ|python|javascript|html|css)\b',
                r'\b(алгоритм|функци|класс|метод|переменн|массив|цикл|условие)\b',
                r'\b(создай.*калькулятор|создай.*сайт|бот|веб.*приложение|api)\b',
            ],
            'physics': [
                r'\b(физик|механик|термодинамик|квантов|электродинамик|оптик)\b',
                r'\b(силы|энерги|импульс|момент|волны|частиц|атом|молекул)\b',
                r'\b(формул|уравнени|закон.*ньютона|закон.*ома|einstein)\b',
            ],
            'chemistry': [
                r'\b(хими|реакци|элемент|соединени|молекул|атом|ион)\b',
                r'\b(кислот|щелоч|соль|окислени|восстановлени|катализ)\b',
                r'\b(органическ.*хими|неорганическ.*хими|биохими|chemistry)\b',
            ],
            'poetry': [
                r'\b(стих|поэм|рифм|стихотворени|verse|poem|poetry|rhyme)\b',
                r'\b(литератур|рассказ|повест|роман|creative.*writing)\b',
                r'\b(метафор|эпитет|сравнени|аллегори|метр|ритм)\b',
            ],
            'nature': [
                r'\b(природ|экологи|животн|растени|лес|климат|погод)\b',
                r'\b(заповедник|национальн.*парк|биосфер|environment|ecology)\b',
                r'\b(флор|фаун|биоразнообрази|сохранени.*природ)\b',
            ],
            'engineering': [
                r'\b(инженер|техник|механизм|устройств|конструкци|машин)\b',
                r'\b(двигател|мотор|турбин|генератор|engineering|mechanical)\b',
                r'\b(строительств|архитектур|проектировани|чертеж)\b',
            ],
            'robotics': [
                r'\b(робот|роботехник|автоматизаци|робототехник|automation)\b',
                r'\b(сенсор|актуатор|манипулятор|android|cyborg|ai.*robot)\b',
                r'\b(промышленн.*робот|сервисн.*робот|robotics)\b',
            ]
        }
    
    def _init_complexity_keywords(self) -> Dict[str, List[str]]:
        """Initialize keyword lists for complexity detection"""
        return {
            'simple': [
                'что', 'когда', 'где', 'кто', 'как', 'привет', 'hello', 'hi',
                'определение', 'что такое', 'как называется', 'basic', 'simple'
            ],
            'medium': [
                'сравни', 'объясни', 'опиши', 'расскажи', 'создай простой',
                'compare', 'explain', 'describe', 'процесс', 'механизм',
                'стихотворение', 'рассказ', 'poem', 'story'
            ],
            'complex': [
                'анализ', 'исследование', 'разработай', 'создай приложение',
                'создай систему', 'комплексный', 'подробный', 'детальный',
                'comprehensive', 'detailed', 'in-depth', 'машинное обучение',
                'искусственный интеллект', 'веб-приложение', 'телеграм бот',
                'база данных', 'диагностика', 'лечение', 'методы лечения'
            ]
        }
    
    def _init_domain_keywords(self) -> Dict[str, List[str]]:
        """Initialize keyword lists for domain detection"""
        return {
            'biology': [
                'фотосинтез', 'митоз', 'мейоз', 'днк', 'рнк', 'генетика',
                'эволюция', 'клетка', 'организм', 'биология', 'экосистема',
                'photosynthesis', 'dna', 'rna', 'genetics', 'evolution'
            ],
            'history': [
                'история', 'древний', 'средневековый', 'война', 'битва',
                'цивилизация', 'империя', 'рим', 'греция', 'египет',
                'history', 'ancient', 'medieval', 'civilization'
            ],
            'medicine': [
                'медицина', 'болезнь', 'лечение', 'диагностика', 'симптом',
                'терапия', 'врач', 'пневмония', 'грипп', 'medicine',
                'disease', 'treatment', 'diagnosis', 'здоровье'
            ],
            'code': [
                'программа', 'код', 'приложение', 'разработка', 'python',
                'javascript', 'алгоритм', 'функция', 'класс', 'калькулятор',
                'сайт', 'бот', 'веб приложение', 'programming', 'coding'
            ],
            'physics': [
                'физика', 'механика', 'термодинамика', 'квантовый',
                'электродинамика', 'оптика', 'силы', 'энергия', 'формула',
                'physics', 'quantum', 'energy', 'force'
            ],
            'chemistry': [
                'химия', 'реакция', 'элемент', 'соединение', 'молекула',
                'атом', 'кислота', 'щелочь', 'chemistry', 'reaction'
            ],
            'poetry': [
                'стих', 'поэма', 'рифма', 'стихотворение', 'литература',
                'рассказ', 'poem', 'poetry', 'literature', 'creative writing'
            ],
            'nature': [
                'природа', 'экология', 'животные', 'растения', 'лес',
                'климат', 'погода', 'nature', 'ecology', 'environment'
            ],
            'engineering': [
                'инженер', 'техника', 'механизм', 'устройство', 'двигатель',
                'мотор', 'engineering', 'mechanical', 'машина'
            ],
            'robotics': [
                'робот', 'робототехника', 'автоматизация', 'сенсор',
                'robotics', 'automation', 'android', 'промышленный робот'
            ]
        }
    
    async def classify(self, text: str) -> ClassificationResult:
        """
        Main classification method using multi-layer approach
        """
        text_lower = text.lower()
        
        # Layer 1: Pattern-based classification (highest confidence)
        pattern_result = self._classify_by_patterns(text_lower)
        if pattern_result.confidence > 0.8:
            return pattern_result
        
        # Layer 2: Keyword-based classification
        keyword_result = self._classify_by_keywords(text_lower)
        if keyword_result.confidence > 0.7:
            return keyword_result
        
        # Layer 3: LLM-based classification (fallback)
        llm_result = await self._classify_by_llm(text)
        
        # Combine results for final decision
        return self._combine_results(pattern_result, keyword_result, llm_result)
    
    def _classify_by_patterns(self, text: str) -> ClassificationResult:
        """Classify using regex patterns"""
        complexity_scores = {'simple': 0, 'medium': 0, 'complex': 0}
        domain_scores = {}
        
        # Check complexity patterns
        for complexity, patterns in self.complexity_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    complexity_scores[complexity] += 1
        
        # Check domain patterns
        for domain, patterns in self.domain_patterns.items():
            domain_scores[domain] = 0
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    domain_scores[domain] += 1
        
        # Determine best matches
        best_complexity = max(complexity_scores, key=complexity_scores.get)
        best_domain = max(domain_scores, key=domain_scores.get) if domain_scores else 'general'
        
        max_complexity_score = complexity_scores[best_complexity]
        max_domain_score = domain_scores.get(best_domain, 0)
        
        # Calculate confidence
        total_patterns = sum(len(patterns) for patterns in self.complexity_patterns.values())
        complexity_confidence = min(max_complexity_score / 3, 1.0)  # Max 3 patterns per category
        domain_confidence = min(max_domain_score / 2, 1.0)  # Max 2 patterns for high confidence
        
        overall_confidence = (complexity_confidence + domain_confidence) / 2
        
        return ClassificationResult(
            complexity=best_complexity if max_complexity_score > 0 else 'medium',
            domain=best_domain if max_domain_score > 0 else 'general',
            confidence=overall_confidence,
            reasoning=f"Pattern match: complexity={max_complexity_score}, domain={max_domain_score}",
            method_used="pattern_based"
        )
    
    def _classify_by_keywords(self, text: str) -> ClassificationResult:
        """Classify using keyword matching"""
        complexity_scores = {'simple': 0, 'medium': 0, 'complex': 0}
        domain_scores = {}
        
        # Check complexity keywords
        for complexity, keywords in self.complexity_keywords.items():
            for keyword in keywords:
                if keyword.lower() in text:
                    complexity_scores[complexity] += 1
        
        # Check domain keywords
        for domain, keywords in self.domain_keywords.items():
            domain_scores[domain] = 0
            for keyword in keywords:
                if keyword.lower() in text:
                    domain_scores[domain] += 1
        
        # Determine best matches
        best_complexity = max(complexity_scores, key=complexity_scores.get)
        best_domain = max(domain_scores, key=domain_scores.get) if domain_scores else 'general'
        
        max_complexity_score = complexity_scores[best_complexity]
        max_domain_score = domain_scores.get(best_domain, 0)
        
        # Calculate confidence
        complexity_confidence = min(max_complexity_score / 2, 1.0)
        domain_confidence = min(max_domain_score / 3, 1.0)
        
        overall_confidence = (complexity_confidence + domain_confidence) / 2
        
        return ClassificationResult(
            complexity=best_complexity if max_complexity_score > 0 else 'medium',
            domain=best_domain if max_domain_score > 0 else 'general',
            confidence=overall_confidence,
            reasoning=f"Keyword match: complexity={max_complexity_score}, domain={max_domain_score}",
            method_used="keyword_based"
        )
    
    async def _classify_by_llm(self, text: str) -> ClassificationResult:
        """Classify using LLM as fallback"""
        try:
            system_prompt = """
Ты - эксперт по классификации задач. Определи сложность и домен запроса.

СЛОЖНОСТЬ:
- simple: Короткие вопросы, приветствия, базовые определения
- medium: Объяснения, сравнения, создание простого контента
- complex: Анализ, исследования, создание сложных проектов

ДОМЕНЫ:
biology, history, medicine, code, physics, chemistry, poetry, nature, engineering, robotics, general

Ответь ТОЛЬКО в формате: complexity:domain:confidence
Пример: complex:biology:0.9
"""
            
            response = await CONTEXT.ollama_client.invoke(
                model="llama3",
                system_prompt=system_prompt,
                user_prompt=f"Классифицируй: {text}"
            )
            
            # Parse response
            parts = response.strip().split(':')
            if len(parts) >= 3:
                complexity = parts[0].strip()
                domain = parts[1].strip()
                try:
                    # Clean confidence value by removing extra characters
                    confidence_str = parts[2].strip().replace('}', '').replace('"', '').replace('confidence', '').strip()
                    confidence = float(confidence_str)
                except (ValueError, IndexError):
                    confidence = 0.5  # Default confidence
                
                return ClassificationResult(
                    complexity=complexity,
                    domain=domain,
                    confidence=confidence,
                    reasoning=f"LLM classification: {response}",
                    method_used="llm_based"
                )
                
        except Exception as e:
            logger.error(f"LLM classification error: {e}")
        
        # Fallback
        return ClassificationResult(
            complexity='medium',
            domain='general',
            confidence=0.3,
            reasoning="LLM fallback due to error",
            method_used="fallback"
        )
    
    def _combine_results(self, pattern_result: ClassificationResult, 
                        keyword_result: ClassificationResult, 
                        llm_result: ClassificationResult) -> ClassificationResult:
        """Combine results from different methods"""
        
        # Weight the results by confidence and method reliability
        pattern_weight = pattern_result.confidence * 0.4
        keyword_weight = keyword_result.confidence * 0.3
        llm_weight = llm_result.confidence * 0.3
        
        # If pattern or keyword has high confidence, prefer it
        if pattern_result.confidence > 0.8:
            return pattern_result
        elif keyword_result.confidence > 0.7:
            return keyword_result
        else:
            # Use the result with highest weighted confidence
            results = [
                (pattern_result, pattern_weight),
                (keyword_result, keyword_weight),
                (llm_result, llm_weight)
            ]
            
            best_result, best_weight = max(results, key=lambda x: x[1])
            
            return ClassificationResult(
                complexity=best_result.complexity,
                domain=best_result.domain,
                confidence=best_weight,
                reasoning=f"Combined: {best_result.reasoning}",
                method_used="combined"
            )