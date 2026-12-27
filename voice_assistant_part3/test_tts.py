#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки работы TTS модуля
"""

import sys
import os

print("🧪 Тестирование TTS модуля...")
print(f"Python версия: {sys.version}")

# Проверяем наличие модели
current_dir = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(current_dir, 'model.pt')
v4_model_path = os.path.join(current_dir, 'v4_ru.pt')

print(f"📁 Текущая директория: {current_dir}")
print(f"🔍 Проверяю model.pt: {os.path.exists(model_path)}")
print(f"🔍 Проверяю v4_ru.pt: {os.path.exists(v4_model_path)}")

if os.path.exists(model_path):
    print(f"📏 Размер model.pt: {os.path.getsize(model_path) / (1024*1024):.1f} MB")
    
if os.path.exists(v4_model_path):
    print(f"📏 Размер v4_ru.pt: {os.path.getsize(v4_model_path) / (1024*1024):.1f} MB")

print("\n🔧 Проверяю зависимости...")

# Проверяем зависимости
try:
    import torch
    print(f"✅ torch: {torch.__version__}")
except ImportError as e:
    print(f"❌ torch: {e}")

try:
    import soundfile
    print(f"✅ soundfile: {soundfile.__version__}")
except ImportError as e:
    print(f"❌ soundfile: {e}")
    
try:
    import sounddevice
    print(f"✅ sounddevice: {sounddevice.__version__}")
except ImportError as e:
    print(f"❌ sounddevice: {e}")

print("\n🧪 Тестируем импорт TTS модуля...")

try:
    from coqui_tts import speak
    print("✅ Импорт coqui_tts прошел успешно")
    
    # Тестируем функцию speak
    print("\n🗣️ Тестируем функцию speak...")
    speak("Привет! Это тест TTS модуля.")
    print("✅ Тест завершен")
    
except Exception as e:
    print(f"❌ Ошибка при тестировании TTS: {e}")
    import traceback
    traceback.print_exc()