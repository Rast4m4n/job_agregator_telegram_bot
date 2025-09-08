import httpx
import asyncio
from datetime import datetime
from typing import Iterable

from ...domain.models.vacancy import Vacancy
from ...domain.repositories.vacancy_provider import VacancyProvider
from ..logging import get_logger
from ..config import AppConfig


class HHVacancyProvider(VacancyProvider):
    """Провайдер вакансий из HH.ru API с обработкой ошибок и retry-логикой."""
    
    BASE_URL = "https://api.hh.ru/vacancies"
    
    def __init__(self, config: AppConfig):
        """Инициализирует провайдер с конфигурацией.
        
        Args:
           - `config`: Конфигурация приложения с настройками API
        """
        self._config = config
        self._logger = get_logger(__name__)
    
    async def search_by_title(self, title_substring: str, page: int, per_page: int) -> Iterable[Vacancy]:
        """Запрашивает вакансии у HH.ru, фильтруя по названию.

        Возвращает список `Vacancy`, преобразованных из ответа API.
        При ошибках API возвращает пустой список и логирует проблему.
        
        Args:
           - `title_substring`: Подстрока для поиска в названии
           - `page`: Номер страницы (начиная с 0)
           - `per_page`: Количество вакансий на странице
            
        Returns:
            Список вакансий или пустой список при ошибке
        """
        params = {
            "text": title_substring, 
            "search_field": "name", 
            "page": page, 
            "per_page": min(per_page, self._config.vacancies_per_page)
        }
        
        try:
            response_data = await self._make_request(params)
            items = response_data.get("items", [])
            
            self._logger.info(f"Получено {len(items)} вакансий для '{title_substring}' (стр. {page})")
            return [self._map_vacancy(item) for item in items]
            
        except Exception as e:
            self._logger.error(f"Ошибка при получении вакансий для '{title_substring}': {e}")
            return []

    async def pages_count(self, title_substring: str, per_page: int) -> int:
        """Возвращает количество страниц для заданного фильтра и размера страницы.
        
        Args:
           - `title_substring`: Подстрока для поиска в названии
           - `per_page`: Количество вакансий на странице
            
        Returns:
            Количество страниц или 0 при ошибке
        """
        params = {
            "text": title_substring, 
            "search_field": "name", 
            "page": 0, 
            "per_page": min(per_page, self._config.vacancies_per_page)
        }
        
        try:
            response_data = await self._make_request(params)
            pages = int(response_data.get("pages", 0))
            
            # Ограничиваем максимальное количество страниц для предотвращения бесконечных циклов
            max_pages = min(pages, self._config.max_pages_to_fetch)
            self._logger.info(f"Найдено {pages} страниц для '{title_substring}', будет обработано {max_pages}")
            
            return max_pages
            
        except Exception as e:
            self._logger.error(f"Ошибка при получении количества страниц для '{title_substring}': {e}")
            return 0
    
    async def _make_request(self, params: dict) -> dict:
        """Выполняет HTTP-запрос к HH API с retry-логикой.
        
        Args:
           - `params`: Параметры запроса
            
        Returns:
            JSON-ответ от API
            
        Raises:
           - `httpx.HTTPError`: При ошибках HTTP после всех попыток
           - `ValueError`: При некорректном JSON-ответе
        """
        timeout = httpx.Timeout(self._config.hh_api_timeout)
        
        for attempt in range(self._config.hh_api_retry_attempts):
            try:
                # выполняем get запрос с заданным интервалом
                # Если статус не ~= 200, бросит HTTPStatusError
                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.get(self.BASE_URL, params=params)
                    response.raise_for_status()
                    
                    data = response.json()
                    if not isinstance(data, dict):
                        raise ValueError("Некорректный формат ответа от HH API")
                    
                    return data
            # Перехват ≠ 200 статусы и сетевые ошибки
            except httpx.HTTPError as e:
                self._logger.warning(f"HTTP ошибка при запросе к HH API (попытка {attempt + 1}): {e}")
                if attempt == self._config.hh_api_retry_attempts - 1:
                    raise
            # Перехват любых ошибок
            except Exception as e:
                self._logger.warning(f"Ошибка при запросе к HH API (попытка {attempt + 1}): {e}")
                if attempt == self._config.hh_api_retry_attempts - 1:
                    raise
            
            # Задержка перед следующей попыткой
            if attempt < self._config.hh_api_retry_attempts - 1:
                await asyncio.sleep(self._config.hh_api_retry_delay)
        
        raise httpx.HTTPError("Исчерпаны все попытки запроса к HH API")

    def _map_vacancy(self, vacancy) -> Vacancy:
        """Маппит json HH.ru к модели `Vacancy`."""
        salary = vacancy.get("salary") or {}
        return Vacancy(
            id=vacancy["id"],
            name=vacancy["name"],
            experience=vacancy["experience"]["name"],
            salary_from=salary.get("from"),
            salary_to=salary.get("to"),
            currency=salary.get("currency"),
            url=vacancy["alternate_url"],
            published_date=datetime.fromisoformat(vacancy["published_at"][:-14]).date(),
        )


