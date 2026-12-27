#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JARVIS with Native GUI Window
Запуск голосового помощника с нативным окном поверх всех приложений
"""
import threading
import time
import asyncio
import webview
from web_server import start_web_server, create_window

def start_jarvis_with_gui():
    """Start JARVIS with native GUI window"""
    print("🚀 Запуск JARVIS с нативным окном...")
    
    # Start web server in a separate thread
    print("🌐 Запуск веб-сервера...")
    server_thread = threading.Thread(target=start_web_server, daemon=True)
    server_thread.start()
    
    # Wait for server to start
    time.sleep(3)
    
    # Create native window
    print("🖼️ Создание нативного окна...")
    window = create_window()
    
    # Import JARVIS components after window is created
    from jarvis_unified import JARVISUnifiedSystem
    from web_server import update_state
    
    # Function to run JARVIS in a separate thread
    def run_jarvis_system():
        try:
            # Create JARVIS system
            jarvis = JARVISUnifiedSystem()
            
            # Override the start_web_interface method to not start another server
            def mock_start_web_interface():
                print("🌐 Веб-интерфейс уже запущен")
                # Just create window reference
                jarvis.window = window
            
            jarvis.start_web_interface = mock_start_web_interface
            
            # Initialize the mock web interface
            jarvis.start_web_interface()
            
            # Start wake word detection
            if not jarvis.start_wake_word_listener():
                print("⚠️ Продолжаю без wake word detection")
            
            # Set running flag
            jarvis.is_running = True
            
            print("✅ JARVIS готов к работе!")
            print("🎤 Скажите 'JARVIS' или 'COMPUTER' для активации")
            print("⏹️ Закройте окно для остановки")
            
            # Initialize state
            update_state('WAKE_WORD_LISTENING', 'Система готова к работе')
            
            # Run main loop
            asyncio.run(jarvis.main_loop())
            
        except Exception as e:
            print(f"❌ Ошибка в JARVIS системе: {e}")
    
    # Start JARVIS system in a separate thread
    jarvis_thread = threading.Thread(target=run_jarvis_system, daemon=True)
    jarvis_thread.start()
    
    # Start the webview GUI (this will block the main thread)
    print("🖥️ Запуск графического интерфейса...")
    webview.start(debug=False)

if __name__ == "__main__":
    start_jarvis_with_gui()