#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки новых состояний (wake word и эмоции)
"""
import time
import threading
from web_server import start_web_server, update_state

def test_new_states():
    """Тестирует новые состояния wake word и эмоций"""
    print("🔄 Начинаю тест новых состояний...")
    
    # Тест 1: Wake Word состояния
    print("\n--- Тест 1: Wake Word Detection ---")
    update_state('WAKE_WORD_LISTENING', 'Ожидание ключевого слова')
    time.sleep(2)
    
    update_state('WAKE_WORD_LISTENING', wake_word='jarvis')
    time.sleep(2)
    
    # Тест 2: Эмоции
    print("\n--- Тест 2: Emotion Analysis ---")
    update_state('LISTENING', 'Записываю речь пользователя')
    time.sleep(2)
    
    update_state('EMOTION_ANALYZING', 'Анализирую эмоцию')
    time.sleep(2)
    
    update_state('EMOTION_ANALYZING', emotion='радость')
    time.sleep(2)
    
    update_state('THINKING', 'Генерирую эмоциональный ответ')
    time.sleep(2)
    
    # Тест 3: Полный цикл с эмоциями
    print("\n--- Тест 3: Полный цикл ---")
    emotions = ['грусть', 'удивление', 'гнев', 'спокойствие', 'восторг']
    
    for emotion in emotions:
        print(f"Тестирую эмоцию: {emotion}")
        update_state('WAKE_WORD_LISTENING', 'Ожидание команды')
        time.sleep(1)
        
        update_state('LISTENING', 'Слушаю пользователя')
        time.sleep(1)
        
        update_state('EMOTION_ANALYZING', emotion=emotion)
        time.sleep(1.5)
        
        update_state('THINKING', f'Обдумываю ответ с учетом эмоции: {emotion}')
        time.sleep(1)
        
        update_state('SPEAKING', f'Отвечаю эмоционально ({emotion})')
        time.sleep(1.5)
        
        update_state('IDLE', 'Готов к работе')
        time.sleep(1)
    
    print("\n✅ Все тесты завершены!")

def main():
    print("🟢 JARVIS New States Test запущен")
    print("🌐 Веб-интерфейс доступен по адресу: http://127.0.0.1:5000")
    
    # Запускаем веб-сервер в отдельном потоке
    web_thread = threading.Thread(target=start_web_server, daemon=True)
    web_thread.start()
    
    # Ждем запуска сервера
    time.sleep(3)
    
    try:
        # Устанавливаем начальное состояние
        update_state('IDLE', 'Готов к тестированию новых состояний')
        print("✅ Сервер запущен, начинаем тест новых состояний...")
        
        # Ждем немного, затем начинаем тестирование
        time.sleep(2)
        test_new_states()
        
        print("\n✅ Тестирование завершено. Сервер продолжает работать.")
        print("🌐 Откройте http://127.0.0.1:5000 для проверки интерфейса")
        print("⏹️ Нажмите Ctrl+C для остановки")
        
        # Оставляем сервер работающим
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n🛑 Тест остановлен")

if __name__ == "__main__":
    main()