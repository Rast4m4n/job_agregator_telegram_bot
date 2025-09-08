from typing import Protocol, Set


class SentStore(Protocol):
    """Хранилище идентификаторов отправленных сообщений в чате.

    Нужно для возможности удаления сообщений (очистка чата) и
    синхронизации состояния при перезапусках бота.
    """
    def load(self) -> Set[int]: ...
    def save(self, ids: Set[int]) -> None: ...
    def clear(self) -> None: ...


