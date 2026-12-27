import logging
import chromadb
from chromadb.utils import embedding_functions
from typing import List, Dict, Any
from collections import deque
from datetime import timedelta

# Импортируем систему оптимизации
try:
    from .performance_optimizer import CacheType, global_optimizer
    OPTIMIZATION_AVAILABLE = True
except ImportError:
    OPTIMIZATION_AVAILABLE = False


logger = logging.getLogger(__name__)


class WorkingMemory:
   """
   Управляет контекстом (рабочей памятью) для ОДНОЙ конкретной задачи.
   Работает по принципу FIFO (первый вошел, первый вышел) при переполнении.
   """
   def __init__(self, max_entries: int = 10):
       self.max_entries = max_entries
       # Используем deque для эффективного добавления и удаления элементов с обоих концов
       self.entries = deque(maxlen=self.max_entries)
       logger.info(f"Рабочая память инициализирована с лимитом в {max_entries} записей.")


   def add_entry(self, source: str, content: str, data_type: str = "text"):
       """Добавляет новую запись в рабочую память."""
       entry = {
           "source": source, # Например, 'CodeGenerator' или 'User'
           "type": data_type, # Например, 'code', 'text', 'review'
           "content": content
       }
       self.entries.append(entry)
       logger.info(f"В рабочую память добавлена запись от '{source}'.")


   def get_full_context(self) -> str:
       """Возвращает весь текущий контекст в виде одной строки."""
       if not self.entries:
           return "Рабочая память пуста."
      
       context_str = "--- НАЧАЛО КОНТЕКСТА РАБОЧЕЙ ПАМЯТИ ---\n\n"
       for entry in self.entries:
           context_str += f"Источник: {entry['source']} (Тип: {entry['type']})\n"
           context_str += f"Содержимое:\n{entry['content']}\n\n"
       context_str += "--- КОНЕЦ КОНТЕКСТА РАБОЧЕЙ ПАМЯТИ ---"
       return context_str


class MemoryManager:
   """
   Управляет долговременной векторной памятью Jarvis с помощью ChromaDB.
   """
   def __init__(self, db_path: str = "jarvis_memory", collection_name: str = "main_collection"):
       try:
           self.client = chromadb.PersistentClient(path=db_path)
           self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
               model_name="paraphrase-multilingual-MiniLM-L12-v2"
           )
           self.collection = self.client.get_or_create_collection(
               name=collection_name,
               embedding_function=self.embedding_function
           )
           
           # Инициализируем базовые знания если коллекция пуста
           if self.collection.count() == 0:
               logger.info("Коллекция пуста, добавляем базовые знания...")
               self._populate_base_knowledge()
               
           logger.info(f"MemoryManager инициализирован. Записей в памяти: {self.collection.count()}")
       except Exception as e:
           logger.critical(f"Не удалось инициализировать ChromaDB: {e}")
           raise

   def _populate_base_knowledge(self):
       """Добавляет базовые знания в память при первом запуске."""
       base_knowledge = [
           {
               "id": "coding_best_practices",
               "text": "Лучшие практики программирования: используйте ООП, разделяйте логику и UI, обрабатывайте ошибки, пишите документацию, следуйте принципам SOLID, используйте типизацию, пишите тесты.",
               "metadata": {"category": "programming", "topic": "best_practices"}
           },
           {
               "id": "ml_frameworks",
               "text": "Популярные ML фреймворки: scikit-learn для классического ML, TensorFlow и PyTorch для глубокого обучения, Pandas для обработки данных, NumPy для численных вычислений.",
               "metadata": {"category": "machine_learning", "topic": "frameworks"}
           },
           {
               "id": "web_development",
               "text": "Веб-разработка на Python: Flask для легких приложений, Django для больших проектов, FastAPI для API, SQLAlchemy для баз данных, Jinja2 для шаблонов.",
               "metadata": {"category": "web_development", "topic": "frameworks"}
           },
           {
               "id": "telegram_bots",
               "text": "Разработка Telegram ботов: используйте python-telegram-bot library, обрабатывайте команды через handlers, храните состояние в базе данных, используйте async/await для производительности.",
               "metadata": {"category": "bots", "topic": "telegram"}
           },
           {
               "id": "ai_integration",
               "text": "Интеграция ИИ в приложения: используйте OpenAI API или локальные модели через Ollama, обрабатывайте rate limits, кэшируйте результаты, валидируйте входные данные.",
               "metadata": {"category": "ai", "topic": "integration"}
           }
       ]
       
       for knowledge in base_knowledge:
           try:
               self.add_memory(
                   text=knowledge["text"],
                   metadata=knowledge["metadata"],
                   doc_id=knowledge["id"]
               )
           except Exception as e:
               logger.warning(f"Не удалось добавить базовое знание {knowledge['id']}: {e}")
       
       logger.info(f"Добавлено {len(base_knowledge)} базовых знаний в память")


   def add_memory(self, text: str, metadata: Dict[str, Any], doc_id: str):
       """Добавляет фрагмент текста в долговременную память."""
       self.collection.add(documents=[text], metadatas=[metadata], ids=[doc_id])


   def search_memory(self, query: str, n_results: int = 3) -> str:
       """Ищет наиболее релевантную информацию в памяти и возвращает строку."""
       # Кэшируем поиск по памяти если доступна оптимизация
       if OPTIMIZATION_AVAILABLE:
           return self._cached_search_memory(query, n_results)
       else:
           return self._search_memory_impl(query, n_results)
   
   @global_optimizer.cached_llm_call(cache_type=CacheType.MEMORY_SEARCH, ttl=timedelta(hours=6))
   def _cached_search_memory(self, query: str, n_results: int = 3) -> str:
       """Кэшированная версия поиска по памяти"""
       return self._search_memory_impl(query, n_results)
   
   def _search_memory_impl(self, query: str, n_results: int = 3) -> str:
       """Ищет наиболее релевантную информацию в памяти и возвращает строку."""
       try:
           logger.debug(f"MemoryManager.search_memory: поиск по запросу '{query}'")
           
           if not query or not query.strip():
               return "Пустой запрос. Используйте общие принципы разработки."
           
           results = self.collection.query(query_texts=[query.strip()], n_results=n_results)
           
           if not results or not results.get("documents") or not results["documents"][0]:
               logger.debug(f"MemoryManager.search_memory: ничего не найдено по запросу '{query}'")
               return f"По запросу '{query}' в памяти не найдено специфической информации. Можно опираться на общие принципы разработки."
           
           # Формируем ответ из найденных результатов
           response_parts = []
           documents = results["documents"][0]
           metadatas = results.get("metadatas", [[]])[0]
           distances = results.get("distances", [[]])[0]
           
           for i, doc in enumerate(documents):
               metadata = metadatas[i] if i < len(metadatas) else {}
               distance = distances[i] if i < len(distances) else 1.0
               
               # Показываем только релевантные результаты (дистанция < 1.0)
               if distance < 1.0:
                   category = metadata.get("category", "общее")
                   response_parts.append(f"[{category.upper()}]: {doc}")
           
           if response_parts:
               response = "\n\n".join(response_parts)
               logger.debug(f"MemoryManager.search_memory: найдено {len(response_parts)} релевантных результатов")
               return response
           else:
               return f"По запросу '{query}' найдено мало релевантной информации. Используйте общие принципы разработки."
               
       except Exception as e:
           logger.error(f"MemoryManager.search_memory: ошибка поиска: {e}")
           return f"Ошибка поиска в памяти. Используйте общие принципы разработки."

   def search_memory_detailed(self, query: str, n_results: int = 3) -> List[Dict[str, Any]]:
       """Возвращает детальные результаты поиска (для обратной совместимости)."""
       results = self.collection.query(query_texts=[query], n_results=n_results)
       found_docs = []
       if results and results["documents"]:
           for i, doc in enumerate(results["documents"][0]):
               found_docs.append({
                   "id": results["ids"][0][i],
                   "document": doc,
                   "metadata": results["metadatas"][0][i],
                   "distance": results["distances"][0][i]
               })
       return found_docs
