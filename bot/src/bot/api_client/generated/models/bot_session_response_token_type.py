from enum import Enum


class BotSessionResponseTokenType(str, Enum):
    BEARER = "bearer"

    def __str__(self) -> str:
        return str(self.value)
