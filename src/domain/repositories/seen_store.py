from typing import Protocol, Set


class SeenStore(Protocol):
    """Хранилище обработанных вакансий.

    Сохраняет набор идентификаторов вакансий, которые уже были отправлены,
    чтобы не дублировать выдачу.
    """
    def load(self) -> Set[str]: ...
    def save(self, ids: Set[str]) -> None: ...
    def clear(self) -> None: ...


