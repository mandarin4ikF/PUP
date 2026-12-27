#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for native window implementation
"""
import threading
import time
import webview
from web_server import start_web_server, create_window, update_state

def test_window():
    """Test the native window implementation"""
    print("🚀 Тестирование нативного окна JARVIS...")
    
    # Start web server in a separate thread
    print("🌐 Запуск веб-сервера...")
    server_thread = threading.Thread(target=start_web_server, daemon=True)
    server_thread.start()
    
    # Wait for server to start
    time.sleep(3)
    
    # Create native window
    print("🖼️ Создание нативного окна...")
    window = create_window()
    
    # Function to simulate state changes
    def simulate_states():
        time.sleep(1)
        print("🔄 Симуляция состояния: Загрузка")
        update_state('LOADING', 'Загрузка моделей')
        
        time.sleep(2)
        print("🔄 Симуляция состояния: Готов")
        update_state('IDLE', 'Готов к работе')
        
        time.sleep(2)
        print("🔄 Симуляция состояния: Активация")
        update_state('WAKE_WORD_LISTENING', 'Обнаружено: "JARVIS"')
        
        time.sleep(2)
        print("🔄 Симуляция состояния: Слушаю")
        update_state('LISTENING', 'Слушаю ваш запрос')
        
        time.sleep(2)
        print("🔄 Симуляция состояния: Думаю")
        update_state('THINKING', 'Обдумываю ответ')
        
        time.sleep(2)
        print("🔄 Симуляция состояния: Отвечаю")
        update_state('SPEAKING', 'Отвечаю на запрос')
        
        time.sleep(2)
        print("🔄 Симуляция состояния: Готов")
        update_state('IDLE', 'Готов к работе')
        
        time.sleep(2)
        print("✅ Тест завершен")
    
    # Start state simulation in a separate thread
    state_thread = threading.Thread(target=simulate_states, daemon=True)
    state_thread.start()
    
    print("✅ Нативное окно готово!")
    print("👀 Наблюдайте за изменениями состояния")
    print("⏹️ Закройте окно для остановки теста")
    
    # Start the webview GUI
    webview.start(debug=False)

if __name__ == "__main__":
    test_window()