import json
from typing import Set

from ...domain.repositories.seen_store import SeenStore


class JsonSeenStore(SeenStore):
    def __init__(self, path: str):
        self._path = path

    def load(self) -> Set[str]:
        """Загружает множество id вакансий из JSON.

        При ошибке чтения/парсинга возвращает пустое множество.
        """
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()

    def save(self, ids: Set[str]) -> None:
        """Сохраняет множество id вакансий как JSON-список."""
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(list(ids), f)

    def clear(self) -> None:
        self.save(set())


