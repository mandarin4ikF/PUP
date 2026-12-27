import time
import threading

import pyaudio
import numpy as np
import webrtcvad
import torch
from faster_whisper import WhisperModel

# Импортируем конфигурацию
try:
    from config import (
        WHISPER_MODEL_SIZE, WHISPER_BEAM_SIZE, WHISPER_USE_GPU, WHISPER_COMPUTE_TYPE,
        WHISPER_CPU_THREADS, WHISPER_NUM_WORKERS, WHISPER_TEMPERATURE, WHISPER_BEST_OF,
        WHISPER_CONDITION_ON_PREVIOUS_TEXT, WHISPER_NO_SPEECH_THRESHOLD, 
        WHISPER_COMPRESSION_RATIO_THRESHOLD, get_whisper_config, get_vad_config,
        AUDIO_SAMPLE_RATE, AUDIO_CHANNELS, AUDIO_CHUNK_SIZE, PERFORMANCE_LOGGING
    )
except ImportError:
    # Настройки по умолчанию, если config.py не доступен
    WHISPER_MODEL_SIZE = "small"
    WHISPER_BEAM_SIZE = 1
    WHISPER_USE_GPU = torch.cuda.is_available()
    WHISPER_COMPUTE_TYPE = "int8_float16" if WHISPER_USE_GPU else "int8"
    WHISPER_CPU_THREADS = 4
    WHISPER_NUM_WORKERS = 1
    WHISPER_TEMPERATURE = 0.0
    WHISPER_BEST_OF = 1
    WHISPER_CONDITION_ON_PREVIOUS_TEXT = False
    WHISPER_NO_SPEECH_THRESHOLD = 0.6
    WHISPER_COMPRESSION_RATIO_THRESHOLD = 2.4
    AUDIO_SAMPLE_RATE = 16000
    AUDIO_CHANNELS = 1
    AUDIO_CHUNK_SIZE = 480
    PERFORMANCE_LOGGING = True

# Получаем VAD конфигурацию
try:
    vad_config = get_vad_config()
    VAD_AGGRESSIVENESS = vad_config['aggressiveness']
    VAD_FRAME_DURATION = vad_config['frame_duration']
    SILENCE_TIMEOUT = vad_config['silence_timeout']
    MAX_UTTERANCE = vad_config['max_utterance']
    START_MULTIPLIER = vad_config['start_multiplier']
    END_MULTIPLIER = vad_config['end_multiplier']
    CALIBRATE_SECONDS = vad_config['calibrate_seconds']
    TARGET_RMS = vad_config['target_rms']
    EMA_ALPHA = vad_config['ema_alpha']
except:
    # Настройки по умолчанию
    VAD_AGGRESSIVENESS = 3
    VAD_FRAME_DURATION = 30
    SILENCE_TIMEOUT = 1.0
    MAX_UTTERANCE = 8.0
    START_MULTIPLIER = 3.0
    END_MULTIPLIER = 1.3
    CALIBRATE_SECONDS = 0.8
    TARGET_RMS = 0.07
    EMA_ALPHA = 0.25

# Попытка импортировать noisereduce (опционально для шумоподавления)
try:
    import noisereduce as nr
    USE_NOISEREDUCE = True
except ImportError:
    USE_NOISEREDUCE = False

# -------------- Настройки из конфигурации --------------
FORMAT = pyaudio.paInt16
CHANNELS = AUDIO_CHANNELS
RATE = AUDIO_SAMPLE_RATE

CHUNK_MS = VAD_FRAME_DURATION  # Размер аудио-фрейма в миллисекундах
CHUNK_SIZE = AUDIO_CHUNK_SIZE

# ----------------------------------------

# Добавляем кэширование модели
_whisper_model_cache = None
_model_loading = False

def create_model(size=WHISPER_MODEL_SIZE):
    """
    Загружает faster-whisper модель с кэшированием и оптимизацией
    """
    global _whisper_model_cache, _model_loading
    
    if _whisper_model_cache is not None:
        return _whisper_model_cache
    
    if _model_loading:
        # Ждем завершения загрузки в другом потоке
        while _model_loading and _whisper_model_cache is None:
            time.sleep(0.1)
        return _whisper_model_cache
    
    _model_loading = True
    
    try:
        # Получаем конфигурацию из config.py
        whisper_config = get_whisper_config() if 'get_whisper_config' in globals() else {
            'device': 'cuda' if WHISPER_USE_GPU else 'cpu',
            'compute_type': WHISPER_COMPUTE_TYPE,
            'cpu_threads': WHISPER_CPU_THREADS,
            'num_workers': WHISPER_NUM_WORKERS
        }
        
        device = whisper_config['device']
        compute_type = whisper_config['compute_type']
        
        if PERFORMANCE_LOGGING:
            start_time = time.time()
            print(f"[model] Загружаю модель: size={size}, device={device}, compute_type={compute_type}")
        
        _whisper_model_cache = WhisperModel(
            size,
            device=device,
            compute_type=compute_type,
            cpu_threads=whisper_config.get('cpu_threads', 4),
            num_workers=whisper_config.get('num_workers', 1)
        )
        
        if PERFORMANCE_LOGGING:
            duration = time.time() - start_time
            print(f"[model] Модель успешно загружена за {duration:.2f}s: device={device}, compute_type={compute_type}")
        
        return _whisper_model_cache
        
    except Exception as e:
        print(f"[model] Ошибка загрузки модели: {e}")
        # Fallback на CPU с минимальными настройками
        try:
            _whisper_model_cache = WhisperModel(size, device="cpu", compute_type="int8")
            print(f"[model] Загружена fallback модель на CPU")
            return _whisper_model_cache
        except Exception as e2:
            raise RuntimeError(f"Не удалось загрузить модель: {e2}")
    finally:
        _model_loading = False

def preload_whisper_model():
    """Предзагрузка Whisper модели (для использования в async режиме)"""
    global _whisper_model_cache
    if _whisper_model_cache is None:
        _whisper_model_cache = create_model()
    return _whisper_model_cache is not None

model = create_model()

def recognize_from_microphone():
    """
    Записывает аудио с микрофона, используя VAD и RMS для определения речи.
    После окончания записи (пауза по тишине или превышение лимита),
    выполняет шумоподавление (опционально), нормализацию и передает аудио в faster-whisper.
    """

    vad = webrtcvad.Vad(VAD_AGGRESSIVENESS)  # Используем конфигурацию для детекции речи

    audio_interface = pyaudio.PyAudio()
    stream = audio_interface.open(format=FORMAT,
                                  channels=CHANNELS,
                                  rate=RATE,
                                  input=True,
                                  frames_per_buffer=CHUNK_SIZE)

    stop_flag = {"stop": False}

    def wait_for_enter():
        input("🎤 Говорите. Нажмите Enter, чтобы остановить запись вручную...\n")
        stop_flag["stop"] = True

    threading.Thread(target=wait_for_enter, daemon=True).start()

    print("🔊 Запускаем короткую калибровку фона, пожалуйста, тишина...")
    calib_frames = []
    calib_end_time = time.time() + CALIBRATE_SECONDS
    while time.time() < calib_end_time:
        try:
            data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
        except Exception as e:
            print(f"Ошибка чтения во время калибровки: {e}")
            continue
        arr = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
        calib_frames.append(arr)

    ambient_rms = float(np.sqrt(np.mean(np.concatenate(calib_frames) ** 2))) if calib_frames else 1e-4

    # Вычисляем пороги начала и окончания речи на основе фонового шума
    start_threshold = max(ambient_rms * START_MULTIPLIER, 1e-4)
    end_threshold = max(ambient_rms * END_MULTIPLIER, 1e-4)

    # Если фоновый уровень слишком низкий — сообщаем, но продолжаем
    if ambient_rms < 0.005:
        print(f"📉 Внимание: уровень фонового шума очень низкий (RMS={ambient_rms:.5f}). "
              f"Проверьте микрофон или громкость.")

    print("🎙️ Готов к записи. Начинайте говорить.")

    frames = []
    recording = False
    silence_duration = 0.0
    recorded_time = 0.0
    ema_energy = ambient_rms

    while not stop_flag["stop"]:
        try:
            data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
        except Exception as e:
            print(f"Ошибка чтения аудио: {e}")
            continue

        # Проверяем, есть ли речь с помощью VAD
        is_speech = vad.is_speech(data, RATE)

        # Конвертируем в float32 [-1..1]
        frame = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0

        # RMS для текущего кадра
        frame_rms = float(np.sqrt(np.mean(frame ** 2)))

        # Сглаживаем громкость для устойчивого порога
        ema_energy = EMA_ALPHA * frame_rms + (1 - EMA_ALPHA) * ema_energy

        # Запускаем запись если есть речь по VAD или громкость выше порога начала
        if not recording:
            if is_speech or ema_energy > start_threshold:
                recording = True
                frames = []
                silence_duration = 0.0
                recorded_time = 0.0
                print("🔴 Запись началась...")

        if recording:
            frames.append(frame)
            recorded_time += CHUNK_MS / 1000.0

            # Если речь или громкость выше порога окончания — сбрасываем таймер тишины
            if is_speech or ema_energy > end_threshold:
                silence_duration = 0.0
            else:
                silence_duration += CHUNK_MS / 1000.0

            # Если пауза слишком длинная — завершаем запись
            if silence_duration > SILENCE_TIMEOUT:
                print(f"🔇 Таймаут тишины ({silence_duration:.2f} сек) — заканчиваем запись.")
                break

            # Если превысили максимально допустимую длину — завершаем
            if recorded_time > MAX_UTTERANCE:
                print("⏱️ Максимальная длительность записи достигнута — заканчиваем.")
                break

    # Закрываем аудио поток
    try:
        stream.stop_stream()
        stream.close()
    except Exception:
        pass
    audio_interface.terminate()

    if not frames:
        print("⛔ Ничего не записано.")
        return ""

    full_audio = np.concatenate(frames)

    # Автоматическая регулировка громкости (AGC)
    current_rms = float(np.sqrt(np.mean(full_audio ** 2))) + 1e-9
    gain = TARGET_RMS / current_rms
    gain = float(max(0.5, min(gain, 10.0)))  # ограничиваем усиление
    full_audio = full_audio * gain

    # Опциональное шумоподавление, если есть библиотека noisereduce
    if USE_NOISEREDUCE:
        try:
            full_audio = nr.reduce_noise(y=full_audio, sr=RATE)
        except Exception as e:
            print(f"noisereduce ошибка: {e}")

    # Нормализация по пику (чтобы не клиппить)
    peak = np.max(np.abs(full_audio)) + 1e-9
    full_audio = full_audio / peak * 0.99

    # Передаём в модель с оптимизированными параметрами для лучшего качества
    print("🧠 Распознавание...")
    start_time = time.time() if PERFORMANCE_LOGGING else None
    
    try:
        # Используем улучшенные параметры для лучшего распознавания
        segments, info = model.transcribe(
            full_audio.astype(np.float32),
            language="ru",
            beam_size=WHISPER_BEAM_SIZE,
            best_of=WHISPER_BEST_OF,
            temperature=WHISPER_TEMPERATURE,
            condition_on_previous_text=WHISPER_CONDITION_ON_PREVIOUS_TEXT,
            no_speech_threshold=WHISPER_NO_SPEECH_THRESHOLD,
            compression_ratio_threshold=WHISPER_COMPRESSION_RATIO_THRESHOLD,
            # Дополнительные параметры для лучшего качества
            word_timestamps=False,  # Отключаем для скорости
            initial_prompt="Привет, я могу помочь. Ответь на вопрос. Поговорить о."  # Подсказка для контекста
        )
        
        # Обрабатываем результат с фильтрацией коротких сегментов
        valid_segments = []
        for segment in segments:
            # Фильтруем слишком короткие сегменты
            if len(segment.text.strip()) > 1:
                valid_segments.append(segment.text.strip())
        
        text = " ".join(valid_segments).strip()
        
        # Пост-обработка текста
        if text:
            # Убираем лишние пробелы и нормализуем
            text = ' '.join(text.split())
            
            # Проверяем качество распознавания
            if hasattr(info, 'language_probability') and info.language_probability < 0.8:
                print(f"⚠️ Низкая вероятность языка: {info.language_probability:.2f}")
            
        if PERFORMANCE_LOGGING and start_time:
            duration = time.time() - start_time
            confidence = getattr(info, 'language_probability', 0.0)
            print(f"✅ Распознано за {duration:.2f}s (уверенность: {confidence:.2f}): {text}")
        else:
            print("✅ Распознано:", text)
            
        return text
    except Exception as e:
        print(f"⚠️ Ошибка распознавания: {e}")
        return ""

if __name__ == "__main__":
    recognize_from_microphone()
