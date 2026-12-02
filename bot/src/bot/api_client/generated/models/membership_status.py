from enum import Enum


class MembershipStatus(str, Enum):
    ACTIVE = "active"
    LEFT = "left"
    REMOVED = "removed"

    def __str__(self) -> str:
        return str(self.value)
