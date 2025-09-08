from typing import Iterable, Protocol
from ..models.vacancy import Vacancy


class VacancyProvider(Protocol):
    """Поставщик вакансий из внешнего источника."""
    async def search_by_title(self, title_substring: str, page: int, per_page: int) -> Iterable[Vacancy]:
        ...

    async def pages_count(self, title_substring: str, per_page: int) -> int:
        ...


