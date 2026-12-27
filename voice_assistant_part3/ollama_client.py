import requests
import os
import threading
import time
import hashlib
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()

# Импортируем конфигурацию
try:
    from config import (
        OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT, OLLAMA_MAX_TOKENS,
        OLLAMA_TEMPERATURE, OLLAMA_TOP_P, OLLAMA_NUM_CTX,
        OLLAMA_USE_SESSION, OLLAMA_CACHE_SHORT_REQUESTS, OLLAMA_CACHE_THRESHOLD,
        get_ollama_config, PERFORMANCE_LOGGING
    )
except ImportError:
    # Настройки по умолчанию если config.py недоступен
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
    OLLAMA_TIMEOUT = 10
    OLLAMA_MAX_TOKENS = 100
    OLLAMA_TEMPERATURE = 0.7
    OLLAMA_TOP_P = 0.9
    OLLAMA_NUM_CTX = 2048
    OLLAMA_USE_SESSION = True
    OLLAMA_CACHE_SHORT_REQUESTS = True
    OLLAMA_CACHE_THRESHOLD = 200
    PERFORMANCE_LOGGING = True

# Глобальная переиспользуемая HTTP сессия
_session = None
_session_lock = threading.Lock()

# Кэш для коротких запросов
_response_cache = {}
_cache_lock = threading.Lock()
MAX_CACHE_SIZE = 50

def get_session():
    """Получаем переиспользуемую HTTP сессию для ускорения запросов"""
    global _session
    if _session is None:
        with _session_lock:
            if _session is None:
                _session = requests.Session()
                _session.headers.update({
                    'Content-Type': 'application/json',
                    'Connection': 'keep-alive'
                })
                # Настройки для оптимизации соединения
                adapter = requests.adapters.HTTPAdapter(
                    pool_connections=1,
                    pool_maxsize=1,
                    max_retries=1
                )
                _session.mount('http://', adapter)
                _session.mount('https://', adapter)
    return _session

def _hash_prompt(prompt):
    """Создает хэш для кэширования запроса"""
    return hashlib.md5(prompt.lower().strip().encode('utf-8')).hexdigest()[:16]

def _get_cached_response(prompt_hash):
    """Получает ответ из кэша если есть"""
    with _cache_lock:
        return _response_cache.get(prompt_hash)

def _cache_response(prompt_hash, response):
    """Сохраняет ответ в кэш с ограничением размера"""
    with _cache_lock:
        if len(_response_cache) >= MAX_CACHE_SIZE:
            # Удаляем старые записи (простая FIFO стратегия)
            oldest_key = next(iter(_response_cache))
            del _response_cache[oldest_key]
        _response_cache[prompt_hash] = response

def _ask_ollama_direct(prompt):
    """Прямой запрос к Ollama без кэширования"""
    start_time = time.time() if PERFORMANCE_LOGGING else None
    
    try:
        # Получаем конфигурацию
        config = get_ollama_config() if 'get_ollama_config' in globals() else {
            'url': OLLAMA_URL,
            'model': OLLAMA_MODEL,
            'timeout': OLLAMA_TIMEOUT,
            'options': {
                'temperature': OLLAMA_TEMPERATURE,
                'top_p': OLLAMA_TOP_P,
                'num_ctx': OLLAMA_NUM_CTX,
                'num_predict': OLLAMA_MAX_TOKENS
            }
        }
        
        # Используем сессию или обычный requests
        if OLLAMA_USE_SESSION:
            session = get_session()
            response = session.post(
                f"{config['url']}/api/generate",
                json={
                    "model": config['model'],
                    "prompt": prompt,
                    "stream": False,
                    "options": config['options']
                },
                timeout=config['timeout']
            )
        else:
            response = requests.post(
                f"{config['url']}/api/generate",
                json={
                    "model": config['model'],
                    "prompt": prompt,
                    "stream": False,
                    "options": config['options']
                },
                timeout=config['timeout']
            )
        
        response.raise_for_status()
        data = response.json()
        result = data.get("response", "⚠️ Нет ответа от модели.")
        
        if PERFORMANCE_LOGGING and start_time:
            duration = time.time() - start_time
            tokens = len(result.split())
            print(f"🤖 Ollama ответил за {duration:.2f}s ({tokens} слов)")
        
        return result
        
    except requests.exceptions.Timeout:
        return "❌ Превышено время ожидания ответа от Ollama"
    except requests.exceptions.ConnectionError:
        return "❌ Не удается подключиться к Ollama серверу"
    except Exception as e:
        return f"❌ Ошибка при обращении к Ollama: {e}"

def ask_ollama(prompt):
    """Основная функция с опциональным кэшированием коротких запросов"""
    if not prompt or not prompt.strip():
        return "⚠️ Пустой запрос"
    
    # Для коротких запросов используем кэш
    if OLLAMA_CACHE_SHORT_REQUESTS and len(prompt) <= OLLAMA_CACHE_THRESHOLD:
        prompt_hash = _hash_prompt(prompt)
        
        # Проверяем кэш
        cached_response = _get_cached_response(prompt_hash)
        if cached_response:
            if PERFORMANCE_LOGGING:
                print("💾 Ответ получен из кэша")
            return cached_response
        
        # Получаем новый ответ и кэшируем его
        response = _ask_ollama_direct(prompt)
        if not response.startswith("❌"):
            _cache_response(prompt_hash, response)
        return response
    else:
        # Для длинных запросов идем напрямую
        return _ask_ollama_direct(prompt)

def clear_ollama_cache():
    """Очищает кэш ответов Ollama"""
    global _response_cache
    with _cache_lock:
        _response_cache.clear()
    print("🗑️ Кэш Ollama очищен")

def get_cache_stats():
    """Возвращает статистику кэша"""
    with _cache_lock:
        return {
            'size': len(_response_cache),
            'max_size': MAX_CACHE_SIZE,
            'usage': f"{len(_response_cache)}/{MAX_CACHE_SIZE}"
        }
