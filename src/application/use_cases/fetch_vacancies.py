from datetime import date
from ...domain.models.vacancy import Vacancy
from ...domain.repositories.vacancy_provider import VacancyProvider
from ...domain.repositories.seen_store import SeenStore
from ...infrastructure.logging import get_logger
from ...infrastructure.config import AppConfig


class FetchVacanciesUseCase:
    def __init__(self, provider: VacancyProvider, seen: SeenStore, send_markdown, config: AppConfig):
        """Инициализирует use case для получения и отправки вакансий.
        
        Args:
           - `provider`: Провайдер вакансий (например, HH API)
           - `seen`: Хранилище обработанных вакансий
           - `send_markdown`: Функция отправки сообщений в Telegram
           - `config`: Конфигурация приложения
        """
        self._provider = provider
        self._seen = seen
        self._send_markdown = send_markdown  # async function(text) -> message_id
        self._config = config
        self._logger = get_logger(__name__)

    async def execute(self, title_filter: str) -> int:
        """Ищет вакансии по фильтру и отправляет новые за сегодня в чат.

        Возвращает количество отправленных сообщений. Дедупликация основана
        на `seen` — сохраняем id вакансий после успешной отправки.
        
        Args:
            - `title_filter:` Ключевое слово для поиска вакансий
            
        Returns:
           - Количество успешно отправленных сообщений
        """
        self._logger.info(f"Начинаем поиск вакансий по фильтру: '{title_filter}'")
        
        today = date.today()
        seen = set(self._seen.load())
        total_sent = 0

        page, per_page = 0, self._config.vacancies_per_page
        pages = await self._provider.pages_count(title_filter, per_page)
        
        self._logger.info(f"Будет обработано {pages} страниц по {per_page} вакансий на странице")
        
        while page < pages:
            self._logger.debug(f"Обрабатываем страницу {page + 1} из {pages}")
            
            vacancies = await self._provider.search_by_title(title_filter, page, per_page)
            for vacancy in vacancies:
                if vacancy.id in seen:
                    self._logger.debug(f"Вакансия {vacancy.id} уже была отправлена, пропускаем")
                    continue
                    
                if vacancy.published_date != today:
                    self._logger.debug(f"Вакансия {vacancy.id} не за сегодня ({vacancy.published_date}), пропускаем")
                    continue
                
                try:
                    message_text = self._format_message(vacancy)
                    await self._send_markdown(message_text)
                    seen.add(vacancy.id)
                    total_sent += 1
                    self._logger.info(f"Отправлена вакансия: {vacancy.name} (ID: {vacancy.id})")
                except Exception as e:
                    self._logger.error(f"Ошибка при отправке вакансии {vacancy.id}: {e}")
                    
            page += 1

        self._seen.save(seen)
        self._logger.info(f"Поиск завершён. Отправлено {total_sent} новых вакансий")
        return total_sent

    def _format_message(self, vacancy: Vacancy) -> str:
        """Готовит компактный markdown-текст для отправки в Telegram."""
        salary_from = ''
        salary_to = ''
        if vacancy.salary_from != None:
            salary_from = f"От {vacancy.salary_from} {vacancy.currency}" if vacancy.salary_from != None else ""
        if vacancy.salary_to != None:
            salary_to = f"До {vacancy.salary_to} {vacancy.currency}" if vacancy.salary_to != None else ""
        salary = f'\nЗарплата: {salary_from} {salary_to}' if vacancy.salary_from or vacancy.salary_to != None else ''
        return f"*{vacancy.name}*\n\nОпыт: {vacancy.experience}\n{salary}\n\n{vacancy.url}"
      

