from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import TypeVar


T = TypeVar("T")


@dataclass(slots=True)
class Pagination:
    page: int
    per_page: int
    total_count: int

    @property
    def pages(self) -> int:
        return (
            int(ceil(self.total_count / float(self.per_page)))
            if self.total_count
            else 1
        )

    @property
    def has_prev(self) -> bool:
        return self.page > 1

    @property
    def has_next(self) -> bool:
        return self.page < self.pages

    @property
    def prev_page(self) -> int:
        return self.page - 1 if self.has_prev else -1

    @property
    def next_page(self) -> int:
        return self.page + 1 if self.has_next else -1


def paginate_items(items: list[T], page: int, per_page: int) -> list[T]:
    start = (page - 1) * per_page
    end = page * per_page
    return items[start:end]
