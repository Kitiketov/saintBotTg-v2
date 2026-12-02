from enum import Enum


class RoomStatus(str, Enum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    REGISTRATION = "registration"

    def __str__(self) -> str:
        return str(self.value)
