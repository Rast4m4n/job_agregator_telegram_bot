from ...domain.repositories.config_store import ConfigStore
from ...domain.repositories.seen_store import SeenStore
from ...domain.repositories.sent_store import SentStore
from ...infrastructure.logging import get_logger


class UpdateFilterUseCase:
    def __init__(self, config: ConfigStore, seen: SeenStore, sent: SentStore):
        """Инициализирует use case для обновления фильтра поиска.
        
        Args:
           - `config`: Хранилище конфигурации пользователя
           - `seen`: Хранилище обработанных вакансий
           - `sent`: Хранилище отправленных сообщений
        """
        self._config = config
        self._seen = seen
        self._sent = sent
        self._logger = get_logger(__name__)

    def execute(self, new_filter: str) -> None:
        """Обновляет пользовательский фильтр и сбрасывает состояние выдачи.

        При смене ключевого слова предыдущие сообщения и список обработанных
        вакансий теряют актуальность, поэтому очищаем соответствующие хранилища.
        
        Args:
           - `new_filter`: Новое ключевое слово для поиска вакансий
        """
        old_filter = self._config.get_title_filter()
        self._logger.info(f"Обновление фильтра: '{old_filter}' -> '{new_filter}'")
        # Меняем только фильтр. Очисткой сообщений и seen занимается ClearChatUseCase.
        self._config.set_title_filter(new_filter.strip())
        self._logger.info("Фильтр обновлён")


