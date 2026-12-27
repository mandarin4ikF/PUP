"""
FARA Client - Автоматизация браузера с помощью Microsoft FARA или Playwright.
Обрабатывает веб-действия: бронирование, заказы, заполнение форм.
"""
import os
import logging
import asyncio
from typing import Dict, Any, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)

# Playwright будет импортирован при необходимости для избежания оверхеда при старте
_playwright = None
_browser = None


class FARAClient:
    """
    Клиент для автоматизации браузера.
    
    Использует Playwright для управления браузером с опциональной моделью FARA для принятия решений.
    GitHub: https://github.com/microsoft/fara
    """

    def __init__(
        self,
        headless: bool = False,
        timeout: float = 60.0,
        use_fara_model: bool = False
    ):
        """
        Инициализация FARA/Playwright клиента.
        
        Args:
            headless: Запускать браузер в headless режиме
            timeout: Таймаут по умолчанию для операций
            use_fara_model: Использовать модель FARA-7B для принятия решений (требует GPU)
        """
        self.headless = headless
        self.timeout = timeout * 1000  # Playwright использует миллисекунды
        self.use_fara_model = use_fara_model
        
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        
        logger.info(f"FARAClient инициализирован (headless={headless}, use_fara={use_fara_model})")

    async def _init_browser(self) -> None:
        """Инициализация браузера, если ещё не выполнена."""
        if self._browser is not None:
            return

        try:
            from playwright.async_api import async_playwright
            
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless,
                args=['--disable-blink-features=AutomationControlled']
            )
            self._context = await self._browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            self._page = await self._context.new_page()
            self._page.set_default_timeout(self.timeout)
            
            logger.info("Браузер успешно инициализирован")
            
        except Exception as e:
            logger.error(f"Не удалось инициализировать браузер: {e}")
            raise

    async def health_check(self) -> bool:
        """Проверить доступность автоматизации браузера."""
        try:
            from playwright.async_api import async_playwright
            return True
        except ImportError:
            logger.warning("Playwright не установлен")
            return False

    async def query(self, prompt: str, **kwargs) -> str:
        """
        Выполнить действие в браузере на основе промпта.
        
        Args:
            prompt: Описание действия для выполнения
            **kwargs: Дополнительные параметры
            
        Returns:
            Результат действия
        """
        # Парсим промпт для определения действия
        action = self._parse_action(prompt)
        
        if action["type"] == "navigate":
            return await self.navigate(action["url"])
        elif action["type"] == "search":
            return await self.web_search(action["query"])
        elif action["type"] == "click":
            return await self.click(action["selector"])
        elif action["type"] == "fill":
            return await self.fill_form(action["fields"])
        else:
            return await self.execute_task(prompt)

    def _parse_action(self, prompt: str) -> Dict[str, Any]:
        """Парсинг промпта для определения типа действия."""
        prompt_lower = prompt.lower()
        
        # Проверка навигации по URL
        if any(word in prompt_lower for word in ["открой", "перейди", "зайди", "navigate to", "open"]):
            # Извлекаем URL, если есть
            import re
            url_match = re.search(r'https?://[^\s]+', prompt)
            if url_match:
                return {"type": "navigate", "url": url_match.group()}
            
            # Проверяем популярные сайты
            if "google" in prompt_lower:
                return {"type": "navigate", "url": "https://google.com"}
            if "yandex" in prompt_lower or "яндекс" in prompt_lower:
                return {"type": "navigate", "url": "https://yandex.ru"}
                
        # Проверка веб-поиска
        if any(word in prompt_lower for word in ["найди", "поищи", "search for", "look up"]):
            # Извлекаем поисковый запрос
            for prefix in ["найди", "поищи", "search for", "look up"]:
                if prefix in prompt_lower:
                    query = prompt_lower.split(prefix, 1)[1].strip()
                    return {"type": "search", "query": query}
        
        # По умолчанию - сложная задача
        return {"type": "complex", "prompt": prompt}

    async def navigate(self, url: str) -> str:
        """
        Перейти по URL.
        
        Args:
            url: URL для навигации
            
        Returns:
            Заголовок страницы или сообщение об ошибке
        """
        await self._init_browser()
        
        try:
            await self._page.goto(url, wait_until='domcontentloaded')
            title = await self._page.title()
            logger.info(f"Перешёл на: {url} - {title}")
            return f"Открыл страницу: {title}"
        except Exception as e:
            logger.error(f"Навигация не удалась: {e}")
            return f"Ошибка навигации: {str(e)}"

    async def web_search(self, query: str, engine: str = "google") -> str:
        """
        Выполнить веб-поиск.
        
        Args:
            query: Поисковый запрос
            engine: Поисковая система (google, yandex, duckduckgo)
            
        Returns:
            Сводка результатов поиска
        """
        await self._init_browser()
        
        search_urls = {
            "google": f"https://www.google.com/search?q={query}",
            "yandex": f"https://yandex.ru/search/?text={query}",
            "duckduckgo": f"https://duckduckgo.com/?q={query}"
        }
        
        url = search_urls.get(engine, search_urls["google"])
        
        try:
            await self._page.goto(url, wait_until='domcontentloaded')
            await self._page.wait_for_timeout(2000)  # Ждём результаты
            
            # Извлекаем результаты поиска
            results = await self._extract_search_results()
            
            return f"Найдено результатов: {len(results)}\n\n" + "\n".join(results[:5])
            
        except Exception as e:
            logger.error(f"Поиск не удался: {e}")
            return f"Ошибка поиска: {str(e)}"

    async def _extract_search_results(self) -> List[str]:
        """Извлечь результаты поиска с текущей страницы."""
        try:
            # Пробуем формат результатов Google
            results = await self._page.query_selector_all('div.g h3')
            if results:
                return [await r.inner_text() for r in results[:10]]
            
            # Пробуем общие ссылки
            links = await self._page.query_selector_all('a[href]')
            titles = []
            for link in links[:20]:
                text = await link.inner_text()
                if len(text) > 10 and len(text) < 100:
                    titles.append(text)
            return titles[:10]
            
        except Exception as e:
            logger.warning(f"Не удалось извлечь результаты: {e}")
            return []

    async def click(self, selector: str) -> str:
        """Кликнуть по элементу на странице."""
        await self._init_browser()
        
        try:
            await self._page.click(selector)
            return f"Кликнул на элемент: {selector}"
        except Exception as e:
            logger.error(f"Клик не удался: {e}")
            return f"Ошибка клика: {str(e)}"

    async def fill_form(self, fields: Dict[str, str]) -> str:
        """
        Заполнить поля формы на странице.
        
        Args:
            fields: Словарь селектор -> значение
            
        Returns:
            Сообщение о результате
        """
        await self._init_browser()
        
        filled = []
        errors = []
        
        for selector, value in fields.items():
            try:
                await self._page.fill(selector, value)
                filled.append(selector)
            except Exception as e:
                errors.append(f"{selector}: {str(e)}")
        
        if errors:
            return f"Заполнено: {len(filled)}, Ошибки: {len(errors)}"
        return f"Заполнено {len(filled)} полей"

    async def execute_task(self, task_description: str) -> str:
        """
        Выполнить сложную браузерную задачу с помощью LLM.
        
        Этот метод использует LLM для планирования и выполнения многошаговых браузерных задач.
        
        Args:
            task_description: Описание задачи на естественном языке
            
        Returns:
            Результат задачи
        """
        await self._init_browser()
        
        # Для MVP используем простую реализацию
        # Полная интеграция FARA использовала бы модель Fara-7B здесь
        
        try:
            # Делаем скриншот для анализа
            screenshot = await self._page.screenshot()
            
            # Получаем контент страницы
            content = await self._page.content()
            
            # Пока возвращаем placeholder
            # В полной реализации здесь была бы модель FARA
            return (
                f"Задача получена: {task_description}\n"
                f"Текущая страница: {await self._page.title()}\n"
                f"Для выполнения сложных задач требуется модель FARA-7B."
            )
            
        except Exception as e:
            logger.error(f"Выполнение задачи не удалось: {e}")
            return f"Ошибка выполнения задачи: {str(e)}"

    async def screenshot(self, path: Optional[str] = None) -> bytes:
        """Сделать скриншот текущей страницы."""
        await self._init_browser()
        
        if path:
            await self._page.screenshot(path=path)
            return b""
        return await self._page.screenshot()

    async def get_page_content(self) -> str:
        """Получить текстовый контент текущей страницы."""
        await self._init_browser()
        return await self._page.inner_text('body')

    async def close(self) -> None:
        """Закрыть браузер и освободить ресурсы."""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
        logger.info("Браузер закрыт")
