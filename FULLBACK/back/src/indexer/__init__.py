"""
Модуль индексатора JARVIS
Индексатор приложений для обнаружения локальных программ
"""
import sys
from pathlib import Path

# Добавляем индексатор в путь
indexer_dir = Path(__file__).parent.parent.parent / "jarvis" / "indexer"
if indexer_dir.exists() and str(indexer_dir) not in sys.path:
    sys.path.insert(0, str(indexer_dir))

try:
    from app_indexer import scan_folders, save_index
    from aliases import ALIASES
    INDEXER_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Индексатор недоступен: {e}")
    INDEXER_AVAILABLE = False
    ALIASES = {}

__all__ = [
    'scan_folders',      # Сканирование папок
    'save_index',        # Сохранение индекса
    'ALIASES',           # Алиасы приложений
    'INDEXER_AVAILABLE'  # Флаг доступности
]

