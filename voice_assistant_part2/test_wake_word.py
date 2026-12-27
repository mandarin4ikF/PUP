#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script to verify wake word triggers window appearance
"""
import threading
import time
from web_server import start_web_server, create_window, update_state

def test_wake_word_trigger():
    """Test that wake word triggers window appearance"""
    print("🚀 Тестирование триггера wake word...")
    
    # Start web server in a separate thread
    print("🌐 Запуск веб-сервера...")
    server_thread = threading.Thread(target=start_web_server, daemon=True)
    server_thread.start()
    
    # Wait for server to start
    time.sleep(3)
    
    # Create native window
    print("🖼️ Создание нативного окна...")
    window = create_window()
    
    print("✅ Нативное окно готово!")
    print("🔄 Тестирование состояний...")
    
    # Simulate states that would be triggered by wake word
    time.sleep(1)
    print("🔄 Симуляция состояния: Ожидание wake word (начальное состояние)")
    update_state('WAKE_WORD_LISTENING', 'Система готова к работе')
    
    time.sleep(3)
    print("🔄 Симуляция состояния: Wake word обнаружен")
    update_state('WAKE_WORD_LISTENING', 'Обнаружено: "JARVIS"')
    
    time.sleep(3)
    print("🔄 Симуляция состояния: Слушаю")
    update_state('LISTENING', 'Слушаю ваш запрос')
    
    time.sleep(3)
    print("🔄 Симуляция состояния: Думаю")
    update_state('THINKING', 'Обдумываю ответ')
    
    time.sleep(3)
    print("🔄 Симуляция состояния: Говорю")
    update_state('SPEAKING', 'Отвечаю на запрос')
    
    time.sleep(3)
    print("🔄 Симуляция состояния: Готов")
    update_state('IDLE', 'Готов к работе')
    
    print("✅ Тест завершен. Окно должно было появиться и исчезнуть.")
    print("⏹️ Закройте окно для завершения.")

if __name__ == "__main__":
    test_wake_word_trigger()