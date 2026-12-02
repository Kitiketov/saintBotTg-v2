from enum import Enum


class PublicationRequestKind(str, Enum):
    BROADCAST = "broadcast"
    INVITE = "invite"

    def __str__(self) -> str:
        return str(self.value)
