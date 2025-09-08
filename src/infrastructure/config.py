"""Конфигурация приложения с константами и настройками.

Хранение всех констант для упрощения изменения
параметров без правки кода в разных модулях.
"""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class AppConfig:
    """Основная конфигурация приложения."""
    
    # Telegram Bot настройки
    bot_token: str
    chat_id: str
    
    # HH API настройки
    hh_api_timeout: float = 30.0
    """Таймаут http-запросов"""
    hh_api_retry_attempts: int = 3
    """Повторы запросов при ошибке"""
    hh_api_retry_delay: float = 1.0
    """Пауза между повторами запросов"""

    # Пагинация вакансий
    vacancies_per_page: int = 50
    max_pages_to_fetch: int = 50  # Ограничение для предотвращения бесконечных циклов
    
    # Логирование
    log_level: str = "INFO"
    
    @classmethod
    def from_env(cls) -> 'AppConfig':
        """Создаёт конфигурацию из переменных окружения.
        
        Returns:
           - Настроенная конфигурация
            
        Raises:
           - `ValueError`: Если отсутствуют обязательные переменные
        """
        bot_token = os.getenv("TOKEN")
        if not bot_token:
            raise ValueError("Требуется TOKEN переменного окружения")
            
        chat_id = os.getenv("CHAT_ID")
        if not chat_id:
            raise ValueError("Требуется CHAT_ID переменного")
        
        return cls(
            bot_token=bot_token,
            chat_id=chat_id,
            hh_api_timeout=float(os.getenv("HH_API_TIMEOUT", "30.0")),
            hh_api_retry_attempts=int(os.getenv("HH_API_RETRY_ATTEMPTS", "3")),
            hh_api_retry_delay=float(os.getenv("HH_API_RETRY_DELAY", "1.0")),
            vacancies_per_page=int(os.getenv("VACANCIES_PER_PAGE", "50")),
            max_pages_to_fetch=int(os.getenv("MAX_PAGES_TO_FETCH", "50")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )
