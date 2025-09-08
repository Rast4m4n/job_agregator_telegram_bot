"""Настройка логирования для приложения.

Конфигурация логгера с поддержкой разных уровней
и форматирования для отладки и мониторинга работы бота.
"""
import logging
import sys
import colorlog  # type: ignore


 


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Настраивает и возвращает корневой логгер приложения.
    
    Args:
       - `level`: Уровень логирования (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        
    Returns:
       - Настроенный логгер
    """

    # Формат даты и времени
    datefmt = '%Y-%m-%d %H:%M:%S'
    
    # Сообщение логов с цветами
    console_fmt = '%(log_color)s%(levelname)s%(reset)s - %(asctime)s\n - %(cyan)s%(name)s%(reset)s\n - %(message)s'
    
    # Установка цветов в логирование
    console_formatter = colorlog.ColoredFormatter(
        console_fmt,
        datefmt=datefmt,
        log_colors={
            'DEBUG': 'cyan',
            'INFO': 'green',
            'WARNING': 'yellow',
            'ERROR': 'red',
            'CRITICAL': 'bold_red',
        },
    )
    
    
    # Настраиваем корневой логгер
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, level.upper()))
    
    # Очищаем существующие обработчики
    logger.handlers.clear()
    
    # Консольный вывод
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # Шумные логгеры, загромаждающие консоль
    noisy_loggers = [
        "apscheduler.scheduler",
        "apscheduler.executors.default",
        "telegram.ext.Application",
        "httpx",
    ]
    
    # Шумные логгеры будут отображаться выше уровня INFO
    for name in noisy_loggers:
        logger = logging.getLogger(name)
        logger.setLevel(logging.WARNING)  
        
    return logger


def get_logger(name: str) -> logging.Logger:
    """Возвращает именованный логгер для конкретного модуля.
    
    Args:
       - `name`: Имя модуля (обычно __name__)
        
    Returns:
       - Логгер с указанным именем
    """
    return logging.getLogger(name)
