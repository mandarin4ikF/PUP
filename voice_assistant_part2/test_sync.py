#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки синхронизации WebSocket
"""
import time
import threading
from web_server import start_web_server, update_state

def test_states_cycle():
    """Тестирует циклическое переключение состояний для проверки синхронизации"""
    states = [
        ('IDLE', 'Готов к работе'),
        ('LISTENING', 'Слушаю...'),
        ('THINKING', 'Обрабатываю запрос'), 
        ('SPEAKING', 'Отвечаю'),
        ('IDLE', 'Готов к работе')
    ]
    
    print("🔄 Начинаю тест циклического переключения состояний...")
    
    for i in range(3):  # 3 полных цикла
        print(f"\n--- Цикл {i+1} ---")
        for state, message in states:
            update_state(state, message)
            print(f"🔄 Установлено состояние: {state} - {message}")
            time.sleep(2)  # Ждем 2 секунды между переключениями

def main():
    print("🟢 JARVIS Test Sync запущен")
    print("🌐 Веб-интерфейс доступен по адресу: http://127.0.0.1:5000")
    
    # Запускаем веб-сервер в отдельном потоке
    web_thread = threading.Thread(target=start_web_server, daemon=True)
    web_thread.start()
    
    # Ждем запуска сервера
    time.sleep(3)
    
    try:
        # Устанавливаем начальное состояние
        update_state('IDLE', 'Тестирование синхронизации')
        print("✅ Сервер запущен, начинаем тест...")
        
        # Ждем немного, затем начинаем цикл тестирования
        time.sleep(2)
        test_states_cycle()
        
        print("\n✅ Тест завершен. Сервер продолжает работать.")
        print("🌐 Откройте http://127.0.0.1:5000 для проверки интерфейса")
        print("⏹️ Нажмите Ctrl+C для остановки")
        
        # Оставляем сервер работающим для ручной проверки
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n🛑 Тест остановлен")

if __name__ == "__main__":
    main()