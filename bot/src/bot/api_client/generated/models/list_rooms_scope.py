from enum import Enum


class ListRoomsScope(str, Enum):
    ACTIVE = "active"
    HISTORY = "history"

    def __str__(self) -> str:
        return str(self.value)
