#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Обертка для Picovoice с поддержкой сигнализации и интеграции в основную систему.
Не изменяет оригинальную логику picovoice_listener.py
"""
import struct
import pyaudio
import pvporcupine
import threading
import time
from typing import Callable, Optional
import queue

class PicovoiceWakeWordListener:
    """
    Обертка для Picovoice wake word detection с поддержкой callback'ов
    """
    
    def __init__(self, 
                 keywords: list = ["computer", "jarvis"],
                 access_key: str = 'xvf6vqM2ZIKEQyF9KMf8F6Ln+XakRNPVasHc0wkOrIl0FYke5wygYw==',
                 on_wake_word_detected: Optional[Callable] = None):
        """
        Инициализация Picovoice слушателя
        
        Args:
            keywords: Список ключевых слов для распознавания
            access_key: Ключ доступа Picovoice
            on_wake_word_detected: Callback функция при обнаружении wake word
        """
        self.keywords = keywords
        self.access_key = access_key
        self.on_wake_word_detected = on_wake_word_detected
        
        # Инициализируем Picovoice компоненты
        self.porcupine = None
        self.pa = None
        self.audio_stream = None
        
        # Контроль потока
        self.is_listening = False
        self.listen_thread = None
        self.stop_event = threading.Event()
        
        # Очередь для communication с основной системой
        self.event_queue = queue.Queue()
        
        print("🎤 Picovoice Wake Word Listener инициализирован")
    
    def initialize_picovoice(self):
        """Инициализирует Picovoice компоненты (из оригинального кода)"""
        try:
            # Создаем Porcupine с ключевыми словами
            self.porcupine = pvporcupine.create(
                keywords=self.keywords, 
                access_key=self.access_key
            )
            
            # Инициализируем PyAudio
            self.pa = pyaudio.PyAudio()
            
            # Создаем аудио поток
            self.audio_stream = self.pa.open(
                rate=self.porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.porcupine.frame_length
            )
            
            print(f"✅ Picovoice инициализирован: {self.keywords}")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка инициализации Picovoice: {e}")
            return False
    
    def _listen_loop(self):
        """
        Основной цикл слушания (адаптирован из picovoice_listener.py)
        """
        print("👂 Начинаю слушать wake words...")
        
        while not self.stop_event.is_set():
            try:
                # Читаем аудио данные (оригинальная логика)
                pcm = self.audio_stream.read(self.porcupine.frame_length, exception_on_overflow=False)
                pcm = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
                
                # Обрабатываем через Porcupine (оригинальная логика)
                keyword_index = self.porcupine.process(pcm)
                
                # Если обнаружено ключевое слово
                if keyword_index >= 0:
                    detected_keyword = self.keywords[keyword_index] if keyword_index < len(self.keywords) else "unknown"
                    print(f"🎯 Wake Word обнаружено: {detected_keyword}")
                    
                    # Отправляем событие в очередь
                    self.event_queue.put({
                        'type': 'wake_word_detected',
                        'keyword': detected_keyword,
                        'index': keyword_index,
                        'timestamp': time.time()
                    })
                    
                    # Вызываем callback если он установлен
                    if self.on_wake_word_detected:
                        self.on_wake_word_detected(detected_keyword, keyword_index)
                        
            except Exception as e:
                if not self.stop_event.is_set():
                    print(f"⚠️ Ошибка в цикле слушания: {e}")
                    time.sleep(0.1)
        
        print("👂 Остановка слушания wake words")
    
    def start_listening(self):
        """Запускает слушание в отдельном потоке"""
        if self.is_listening:
            print("⚠️ Слушание уже активно")
            return False
        
        if not self.initialize_picovoice():
            return False
        
        self.is_listening = True
        self.stop_event.clear()
        
        # Запускаем поток слушания
        self.listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.listen_thread.start()
        
        print("🎤 Picovoice слушание запущено")
        return True
    
    def stop_listening(self):
        """Останавливает слушание и очищает ресурсы"""
        if not self.is_listening:
            return
        
        print("⏹️ Останавливаю Picovoice...")
        
        # Сигнализируем о завершении
        self.stop_event.set()
        self.is_listening = False
        
        # Ждем завершения потока
        if self.listen_thread and self.listen_thread.is_alive():
            self.listen_thread.join(timeout=2.0)
        
        # Очищаем ресурсы
        try:
            if self.audio_stream:
                self.audio_stream.close()
                self.audio_stream = None
            
            if self.pa:
                self.pa.terminate()
                self.pa = None
            
            if self.porcupine:
                self.porcupine.delete()
                self.porcupine = None
                
        except Exception as e:
            print(f"⚠️ Ошибка при очистке ресурсов Picovoice: {e}")
        
        print("✅ Picovoice остановлен")
    
    def get_event(self, timeout: float = 0.1):
        """
        Получает событие из очереди (неблокирующий вызов)
        
        Args:
            timeout: Таймаут ожидания события
            
        Returns:
            dict или None: Событие или None если событий нет
        """
        try:
            return self.event_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def has_events(self):
        """Проверяет наличие событий в очереди"""
        return not self.event_queue.empty()
    
    def __enter__(self):
        """Context manager support"""
        self.start_listening()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager support"""
        self.stop_listening()

# Пример использования и тестирование
if __name__ == "__main__":
    def on_wake_word(keyword, index):
        print(f"🔥 Callback: обнаружено '{keyword}' (индекс: {index})")
    
    # Создаем слушатель
    listener = PicovoiceWakeWordListener(
        on_wake_word_detected=on_wake_word
    )
    
    try:
        print("🎤 Тест Picovoice Wake Word Listener")
        print("💬 Скажите 'computer' или 'jarvis' для тестирования")
        print("⏹️ Нажмите Ctrl+C для остановки")
        
        # Запускаем слушание
        listener.start_listening()
        
        # Основной цикл мониторинга событий
        while True:
            # Проверяем события
            event = listener.get_event(timeout=0.5)
            if event:
                print(f"📢 Получено событие: {event}")
            
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\n🛑 Остановка тестирования...")
    finally:
        listener.stop_listening()
        print("✅ Тест завершен")