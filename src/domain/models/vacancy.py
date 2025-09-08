from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass(frozen=True)
class Vacancy:
    """Модель вакансии.
    
    - `id`: str
    - `name`: str
    - `experience`: str
    - `salary_from`: Optional[int]
    - `salary_to`: Optional[int]
    - `currency`: Optional[str]
    - `url`: str
    - `published_date`: date
    """
    id: str
    name: str
    experience: str
    salary_from: Optional[int]
    salary_to: Optional[int]
    currency: Optional[str]
    url: str
    published_date: date


