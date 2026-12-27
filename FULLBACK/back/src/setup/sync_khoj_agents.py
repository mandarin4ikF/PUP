#!/usr/bin/env python3
"""
Скрипт синхронизации агентов Khoj

Читает определения агентов из config/agents.yaml и создаёт/обновляет их в Khoj.
Запустите после старта Docker сервисов для настройки агентов.

Использование:
    python -m src.setup.sync_khoj_agents
    # или
    python src/setup/sync_khoj_agents.py
"""
import asyncio
import logging
import sys
from pathlib import Path

# Добавляем корень проекта в путь
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core.agent_registry import AgentRegistry
from src.services.khoj_client import KhojClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def sync_agents():
    """Синхронизация всех агентов из конфига в Khoj."""
    print("🔄 Синхронизация агентов с Khoj...")
    
    # Загружаем реестр
    registry = AgentRegistry()
    agents = registry.list_khoj_agents()
    
    if not agents:
        print("⚠️ Агенты в конфиге не найдены")
        return
    
    print(f"📋 Найдено {len(agents)} агентов для синхронизации")
    
    # Подключаемся к Khoj
    khoj = KhojClient()
    
    # Проверяем доступность
    if not await khoj.health_check():
        print("❌ Khoj недоступен. Убедитесь, что он запущен:")
        print("   docker-compose up -d khoj")
        return
    
    print("✅ Подключено к Khoj")
    
    # Синхронизируем каждого агента
    synced = []
    errors = []
    
    for agent in agents:
        try:
            print(f"  → Синхронизация: {agent.slug} ({agent.name})")
            
            await khoj.create_or_update_agent(
                slug=agent.slug,
                name=agent.name,
                persona=agent.persona,
                model=agent.model
            )
            
            synced.append(agent.slug)
            print(f"    ✅ {agent.slug} синхронизирован")
            
        except Exception as e:
            errors.append(f"{agent.slug}: {str(e)}")
            print(f"    ❌ {agent.slug} ошибка: {e}")
    
    # Итоги
    print("\n" + "=" * 50)
    print("📊 Итоги синхронизации")
    print("=" * 50)
    print(f"✅ Синхронизировано: {len(synced)}")
    print(f"❌ Ошибки: {len(errors)}")
    
    if synced:
        print(f"\nСинхронизированные агенты: {', '.join(synced)}")
    
    if errors:
        print("\nОшибки:")
        for error in errors:
            print(f"  - {error}")
    
    await khoj.close()


async def list_khoj_agents():
    """Список всех агентов в Khoj."""
    print("📋 Получение списка агентов из Khoj...")
    
    khoj = KhojClient()
    
    if not await khoj.health_check():
        print("❌ Khoj недоступен")
        return
    
    agents = await khoj.list_agents()
    
    if not agents:
        print("Агенты в Khoj не найдены")
        return
    
    print(f"Найдено {len(agents)} агентов:")
    for agent in agents:
        print(f"  - {agent.get('slug', 'неизвестно')}: {agent.get('name', 'Неизвестно')}")
    
    await khoj.close()


async def main():
    """Главная точка входа."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Синхронизация агентов Khoj")
    parser.add_argument("--list", action="store_true", help="Показать агентов в Khoj")
    parser.add_argument("--sync", action="store_true", help="Синхронизировать агентов в Khoj")
    
    args = parser.parse_args()
    
    if args.list:
        await list_khoj_agents()
    elif args.sync:
        await sync_agents()
    else:
        # По умолчанию: синхронизация
        await sync_agents()


if __name__ == "__main__":
    asyncio.run(main())
