@echo off
echo ========================================
echo    JARVIS Unified Voice Assistant
echo ========================================
echo.
echo Выберите режим запуска:
echo [1] Полная система (с Picovoice)
echo [2] Demo режим (без Picovoice)  
echo [3] Простая версия (оригинал)
echo [4] Floating Window версия (плавающее окно)
echo [5] Выход
echo.
set /p choice="Введите номер (1-5): "

if "%choice%"=="1" (
    echo.
    echo 🚀 Запуск полной системы JARVIS...
    echo 🎤 Скажите "JARVIS" или "COMPUTER" для активации
    echo 🌐 Веб-интерфейс: http://127.0.0.1:5000
    echo ⏹️ Нажмите Ctrl+C для остановки
    echo.
    python jarvis_unified.py
) else if "%choice%"=="2" (
    echo.
    echo 🎬 Запуск demo режима JARVIS...
    echo 🌐 Веб-интерфейс: http://127.0.0.1:5000
    echo.
    python jarvis_unified.py --demo
) else if "%choice%"=="3" (
    echo.
    echo 🔧 Запуск простой версии JARVIS...
    echo.
    python main_with_ui.py
) else if "%choice%"=="4" (
    echo.
    echo 🖼️ Запуск JARVIS с плавающим окном...
    echo 🎤 Скажите "JARVIS" или "COMPUTER" для активации
    echo ⏹️ Нажмите Ctrl+C для остановки
    echo.
    python start_jarvis_floating.py
) else if "%choice%"=="5" (
    echo Выход...
    exit /b
) else (
    echo Неверный выбор!
    pause
    goto :eof
)

pause