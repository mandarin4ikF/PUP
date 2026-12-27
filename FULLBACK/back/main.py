#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JARVIS - Автономный ИИ-ассистент

Главная точка входа, объединяющая:
- FastAPI сервер для управления агентами
- Голосовой ассистент с умной маршрутизацией
- Оркестратор для координации мульти-агентов

Использование:
    python main.py              # Полная система (API + Голос)
    python main.py --api-only   # Только API сервер
    python main.py --voice-only # Только голосовой ассистент
    python main.py --demo       # Демо-режим
"""
import os
import sys
import asyncio
import logging
import argparse
import threading
from pathlib import Path
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Настройка путей
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "jarvis"))

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("jarvis")

# Импортируем компоненты
from src.api.agent_routes import router as agent_router
from src.core.orchestrator import JarvisOrchestrator
from src.core.agent_registry import get_registry


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Контекстный менеджер жизненного цикла для FastAPI."""
    logger.info("🚀 Запуск JARVIS API сервера...")
    
    # Инициализация реестра при старте
    registry = get_registry()
    logger.info(f"📋 Загружено {len(registry.list_khoj_agents())} Khoj агентов")
    
    yield
    
    logger.info("🛑 Остановка JARVIS API сервера...")


# Создаём FastAPI приложение
app = FastAPI(
    title="JARVIS API",
    description="Автономный ИИ-ассистент - API управления агентами",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware для доступа из браузера
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры
app.include_router(agent_router)


@app.get("/")
async def root():
    """Корневой эндпоинт с информацией о системе."""
    registry = get_registry()
    return {
        "name": "JARVIS",
        "version": "1.0.0",
        "status": "работает",
        "agents": {
            "khoj": len(registry.list_khoj_agents()),
            "external": len(registry.list_external_services())
        }
    }


@app.get("/health")
async def health_check():
    """Проверка здоровья сервера."""
    return {"status": "ok"}


@app.post("/api/chat")
async def chat(request: dict):
    """
    Простой чат-эндпоинт через оркестратор.
    
    Тело запроса:
        query: str - Сообщение пользователя
        emotion: str (опционально) - Обнаруженная эмоция
    """
    query = request.get("query", "")
    emotion = request.get("emotion")
    
    if not query:
        return {"error": "Требуется запрос"}
    
    try:
        orchestrator = JarvisOrchestrator()
        result = await orchestrator.process(query, emotion=emotion)
        await orchestrator.close()
        
        return {
            "response": result.response,
            "agent": result.agent_used,
            "type": result.agent_type,
            "metadata": result.metadata
        }
    except Exception as e:
        logger.error(f"Ошибка чата: {e}")
        return {"error": str(e)}


def run_api_server(host: str = "0.0.0.0", port: int = 8000):
    """Запуск FastAPI сервера."""
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )


def run_voice_assistant():
    """Запуск голосового ассистента."""
    try:
        from voice_assistant_part3.jarvis_unified import start_jarvis
        start_jarvis()
    except ImportError as e:
        logger.error(f"Голосовой ассистент недоступен: {e}")
        logger.info("Убедитесь, что зависимости voice_assistant_part3 установлены")


def run_full_system(api_host: str = "0.0.0.0", api_port: int = 8000):
    """Запуск полной системы: API + голосовой ассистент."""
    logger.info("🤖 Запуск полной системы JARVIS...")
    
    # Запускаем API сервер в отдельном потоке
    api_thread = threading.Thread(
        target=run_api_server,
        args=(api_host, api_port),
        daemon=True
    )
    api_thread.start()
    logger.info(f"🌐 API сервер запущен на http://{api_host}:{api_port}")
    
    # Даём API серверу время на старт
    import time
    time.sleep(2)
    
    # Запускаем голосовой ассистент в главном потоке
    run_voice_assistant()


async def demo_mode():
    """Демо-режим оркестратора."""
    print("\n" + "=" * 60)
    print("🎭 JARVIS Демо-режим")
    print("=" * 60)
    
    orchestrator = JarvisOrchestrator()
    
    # Тестовые запросы с ожидаемой маршрутизацией
    demo_queries = [
        ("Привет, как дела?", "Общий чат → Jarvis"),
        ("Напиши функцию сортировки на Python", "Программирование → Coder"),
        ("Открой Chrome", "Запуск приложения → App"),
        ("Найди последние новости о технологиях", "Исследование → Research"),
        ("Напиши письмо начальнику об отпуске", "Написание → Writer"),
    ]
    
    for query, expected in demo_queries:
        print(f"\n📝 Запрос: {query}")
        print(f"   Ожидается: {expected}")
        
        result = await orchestrator.process(query)
        
        print(f"   ➜ Агент: {result.agent_used} ({result.agent_type})")
        print(f"   ➜ Ответ: {result.response[:100]}...")
        print("-" * 40)
    
    await orchestrator.close()
    print("\n✅ Демо завершено")


def main():
    """Главная точка входа."""
    parser = argparse.ArgumentParser(description="JARVIS - Автономный ИИ-ассистент")
    parser.add_argument("--api-only", action="store_true", help="Только API сервер")
    parser.add_argument("--voice-only", action="store_true", help="Только голосовой ассистент")
    parser.add_argument("--demo", action="store_true", help="Демо-режим")
    parser.add_argument("--host", default="0.0.0.0", help="Хост API сервера")
    parser.add_argument("--port", type=int, default=8000, help="Порт API сервера")
    
    args = parser.parse_args()
    
    # ASCII баннер JARVIS
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║       ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗            ║
    ║       ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝            ║
    ║       ██║███████║██████╔╝██║   ██║██║███████╗            ║
    ║  ██   ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║            ║
    ║  ╚█████╔╝██║  ██║██║  ██║ ╚████╔╝ ██║███████║            ║
    ║   ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝            ║
    ║                                                           ║
    ║           Автономный ИИ-ассистент v1.0                   ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    if args.demo:
        asyncio.run(demo_mode())
    elif args.api_only:
        run_api_server(args.host, args.port)
    elif args.voice_only:
        run_voice_assistant()
    else:
        run_full_system(args.host, args.port)


if __name__ == "__main__":
    main()

