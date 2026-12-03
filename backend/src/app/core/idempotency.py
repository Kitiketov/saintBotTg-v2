from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class IdempotencyKey:
    key: UUID
    fingerprint: str


class IdempotencyConflict(Exception):
    """The key already belongs to a different request."""


class IdempotencyRepository(ABC):
    @abstractmethod
    async def reserve(
        self, actor: UUID, scope: str, attempt: IdempotencyKey, resource_id: UUID
    ) -> UUID | None:
        """Reserve a new creation in the current transaction or return the existing ID."""
