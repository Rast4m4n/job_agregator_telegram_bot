from ...domain.repositories.sent_store import SentStore
from ...domain.repositories.seen_store import SeenStore
from ...infrastructure.logging import get_logger


class ClearChatUseCase:
    def __init__(self, sent: SentStore, seen: SeenStore, delete_message):
        """Инициализирует use case для очистки чата.
        
        Args:
           - `sent`: Хранилище отправленных сообщений
           - `seen`: Хранилище обработанных вакансий
           - `delete_message`: Функция удаления сообщения по ID
        """
        self._sent = sent
        self._seen = seen
        self._delete_message = delete_message 
        self._logger = get_logger(__name__)

    async def execute(self) -> None:
        """Удаляет ранее отправленные сообщения от бота и синхронизирует состояние.

        Удаляет каждое сообщение от бота. Если удаление не удалось
        (например, оно уже удалено руками), ошибка игнорируется. После
        прохода сохраняем только оставшиеся `message_id` и очищаем список
        обработанных вакансий (`seen ids`), чтобы свежая выдача была полной.
        """
        sent_message_ids = list(self._sent.load())
        self._logger.info(f"Начинаем очистку чата: {len(sent_message_ids)} сообщений для удаления")

        successfully_deleted = 0
        remaining_ids = set(sent_message_ids) # Множество неудалённых id сообщений
        for message_id in sent_message_ids:
            try:
                await self._delete_message(message_id)
                if message_id in remaining_ids:
                    remaining_ids.remove(message_id)
                successfully_deleted += 1
                self._logger.debug(f"Сообщение {message_id} удалено")
            except Exception as e:
                self._logger.warning(f"Не удалось удалить сообщение {message_id}: {e}")
        
        self._sent.save(remaining_ids)
        # Дополнительно очищаем список обработанных вакансий (seen ids)
        self._seen.clear()
        
        self._logger.info(
            f"Очистка завершена: удалено {successfully_deleted} сообщений, осталось {len(remaining_ids)} неудалённых"
        )


