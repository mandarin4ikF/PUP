import logging
import asyncio
import httpx
from typing import Dict, Any
from datetime import timedelta

# Импортируем систему оптимизации
from .performance_optimizer import CacheType, global_optimizer


logger = logging.getLogger(__name__)


class OllamaClient:
   """Асинхронный клиент для взаимодействия с API Ollama."""
   def __init__(self, config: Dict[str, Any]):
       self.base_url = config.get("base_url", "http://localhost:11434")
       self.timeout = config.get("request_timeout", 180.0)
       self.max_retries = config.get("max_retries", 3)
       self.retry_delay = config.get("retry_delay", 1.0)
       self.client = httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout)


   @global_optimizer.cached_llm_call(cache_type=CacheType.LLM_RESPONSE, ttl=timedelta(hours=1))
   async def invoke(self, model: str, system_prompt: str, user_prompt: str) -> str:
       payload = {
           "model": model,
           "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
           "stream": False
       }
       # Only use JSON format when explicitly requested in system prompt
       # Check for positive JSON requests, ignore negative mentions
       system_lower = system_prompt.lower()
       
       json_requested = (
           "return only valid json" in system_lower or
           "return json" in system_lower or
           "output json" in system_lower or
           "format: json" in system_lower or
           "только json" in system_lower or
           ("json" in system_lower and ("return" in system_lower or "format" in system_lower))
       )
       
       # Exclude negative mentions
       json_forbidden = (
           "не пиши json" in system_lower or
           "no json" in system_lower or
           "without json" in system_lower or
           "не используй json" in system_lower
       )
       
       use_json = json_requested and not json_forbidden
       
       if use_json:
           payload["format"] = "json"


       last_exception = None
       for attempt in range(self.max_retries):
           try:
               response = await self.client.post("/api/chat", json=payload)
               response.raise_for_status()
               content = response.json().get("message", {}).get("content", "")
               if not content: raise ValueError("Ответ LLM не содержит 'content'.")
               return content.strip()
           except (httpx.RequestError, httpx.HTTPStatusError) as e:
               last_exception = e
               delay = self.retry_delay * (2 ** attempt)
               await asyncio.sleep(delay)
       raise ConnectionError("Не удалось подключиться к Ollama.") from last_exception


   async def close(self):
       await self.client.aclose()