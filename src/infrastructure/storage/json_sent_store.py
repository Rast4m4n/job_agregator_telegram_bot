import json
from typing import Set

from ...domain.repositories.sent_store import SentStore


class JsonSentStore(SentStore):
    def __init__(self, path: str):
        self._path = path

    def load(self) -> Set[int]:
        """Загружает множество id сообщений из JSON, либо пустое множество."""
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()

    def save(self, ids: Set[int]) -> None:
        """Сохраняет множество id сообщений как JSON-список."""
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(list(ids), f)

    def clear(self) -> None:
        self.save(set())


