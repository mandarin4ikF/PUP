"""
Модуль голосового интерфейса JARVIS
Предоставляет чистый интерфейс к компонентам голосового ассистента
"""
import sys
from pathlib import Path

# Добавляем voice_assistant_part3 в путь
voice_dir = Path(__file__).parent.parent.parent / "jarvis" / "voice_assistant_part3"
if voice_dir.exists() and str(voice_dir) not in sys.path:
    sys.path.insert(0, str(voice_dir))

# Реэкспортируем компоненты
try:
    from whisper_recognizer import recognize_from_microphone, preload_whisper_model
    from coqui_tts import speak, preload_tts_model
    from ollama_client import ask_ollama
    from web_server import start_web_server, update_state, socketio, emit_response_text
    from emotion_integration import EmotionAnalyzer, get_emotional_prompt
    from jarvis_unified import JARVISUnifiedSystem, start_jarvis
    
    VOICE_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Голосовые компоненты недоступны: {e}")
    VOICE_AVAILABLE = False

__all__ = [
    'recognize_from_microphone',  # Распознавание речи
    'preload_whisper_model',      # Предзагрузка Whisper
    'speak',                      # Синтез речи
    'preload_tts_model',          # Предзагрузка TTS
    'ask_ollama',                 # Запрос к Ollama
    'start_web_server',           # Запуск веб-сервера
    'update_state',               # Обновление состояния UI
    'socketio',                   # Socket.IO инстанс
    'emit_response_text',         # Отправка текста ответа
    'EmotionAnalyzer',            # Анализатор эмоций
    'get_emotional_prompt',       # Эмоциональный промпт
    'JARVISUnifiedSystem',        # Объединённая система
    'start_jarvis',               # Запуск JARVIS
    'VOICE_AVAILABLE'             # Флаг доступности
]

