@echo off
echo ========================================
echo        JARVIS Voice Assistant
echo          с веб-интерфейсом
echo ========================================
echo.

echo 🔧 Проверяем зависимости...
pip install -r requirements_web.txt >nul 2>&1

echo 🚀 Запускаем JARVIS...
echo 🌐 Веб-интерфейс будет доступен по адресу: http://127.0.0.1:5000
echo.
echo Для остановки нажмите Ctrl+C
echo.

python main_with_ui.py

pause