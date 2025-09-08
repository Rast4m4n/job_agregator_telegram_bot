import telegram
from dotenv import load_dotenv

from ..infrastructure.hh.hh_vacancy_provider import HHVacancyProvider
from ..infrastructure.storage.json_seen_store import JsonSeenStore
from ..infrastructure.storage.json_sent_store import JsonSentStore
from ..infrastructure.storage.json_config_store import JsonConfigStore
from ..infrastructure.config import AppConfig
from ..infrastructure.logging import setup_logging, get_logger
from ..application.use_cases.update_filter import UpdateFilterUseCase
from ..application.use_cases.fetch_vacancies import FetchVacanciesUseCase
from ..application.use_cases.clear_chat import ClearChatUseCase


def build_container():
    """Создаёт простой DI-контейнер для сборки зависимостей.

    - Загружает переменные окружения и создаёт конфигурацию
    - Настраивает логирование
    - Инициализирует инфраструктурные адаптеры (HH, JSON-хранилища)
    - Собирает use-case'ы, прокидывая им необходимые зависимости
    - Возвращает словарь с объектами для последующего использования в боте
    """
    load_dotenv()
    
    # Создаём конфигурацию из переменных окружения
    app_config = AppConfig.from_env()
    
    # Настраиваем логирование
    setup_logging(app_config.log_level)
    logger = get_logger(__name__)
    logger.info("Инициализация DI-контейнера")

    bot = telegram.Bot(token=app_config.bot_token)

    # Инициализируем адаптеры
    provider = HHVacancyProvider(app_config)
    seen = JsonSeenStore("seen_ids.json")
    sent = JsonSentStore("sent_messages.json")
    config = JsonConfigStore("config.json")

    async def send_markdown(text: str) -> int:
        """Отправляет сообщение в чат в формате Markdown и возвращает message_id.
        
        Args:
           - `text`: Текст сообщения в формате Markdown
            
        Returns:
           - `ID` отправленного сообщения
            
        Raises:
            - `telegram.error.TelegramError`: При ошибках отправки
        """
        try:
            msg = await bot.send_message(
                chat_id=app_config.chat_id, 
                text=text, 
                parse_mode='Markdown'
            )
            logger.debug(f"Сообщение отправлено с ID: {msg.message_id}")
            # Сохраняем message_id для последующей очистки чата
            current_message = set(sent.load())
            current_message.add(msg.message_id)
            sent.save(current_message)
            return msg.message_id
        except Exception as e:
            logger.error(f"Ошибка при отправке сообщения: {e}")
            raise

    async def delete_message(message_id: int) -> None:
        """Удаляет сообщение по message_id из заданного чата.
        
        Args:
            - `message_id`: ID сообщения для удаления
            
        Raises:
            - `telegram.error.TelegramError`: При ошибках удаления
        """
        try:
            await bot.delete_message(chat_id=app_config.chat_id, message_id=message_id)
            logger.debug(f"Сообщение {message_id} удалено")
        except Exception as e:
            logger.warning(f"Не удалось удалить сообщение {message_id}: {e}")

    # Собираем use-case'ы с зависимостями
    update_filter = UpdateFilterUseCase(config, seen, sent)
    fetch_vacancies = FetchVacanciesUseCase(provider, seen, send_markdown, app_config)
    clear_chat = ClearChatUseCase(sent, seen, delete_message)

    logger.info("DI-контейнер успешно собран")
    
    return {
        "bot": bot,
        "config": config,
        "app_config": app_config,
        "update_filter": update_filter,
        "fetch_vacancies": fetch_vacancies,
        "clear_chat": clear_chat,
    }


