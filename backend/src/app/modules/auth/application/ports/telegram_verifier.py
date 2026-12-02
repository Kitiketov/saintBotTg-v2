from abc import ABC, abstractmethod
from datetime import datetime

from app.modules.auth.domain.entities.telegram_identity import TelegramIdentity


class TelegramVerifier(ABC):
    @abstractmethod
    def verify(self, init_data: str, now: datetime) -> TelegramIdentity:
        """Return the identity contained in an authentic Telegram payload."""
