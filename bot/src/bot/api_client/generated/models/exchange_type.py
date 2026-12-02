from enum import Enum


class ExchangeType(str, Enum):
    SECRET = "secret"
    TOGETHER = "together"

    def __str__(self) -> str:
        return str(self.value)
