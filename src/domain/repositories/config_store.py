from typing import Protocol


class ConfigStore(Protocol):
    """Абстракция для конфигурации пользователя.

    Позволяет читать/сохранять фильтр по названию вакансии.
    """
    def get_title_filter(self, default: str = "") -> str: ...
    def set_title_filter(self, value: str) -> None: ...


