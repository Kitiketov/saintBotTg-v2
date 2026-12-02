from datetime import UTC, datetime
from uuid import UUID

from app.modules.auth.application.ports.unit_of_work import AuthUnitOfWork


class RevokeSession:
    def __init__(self, uow: AuthUnitOfWork) -> None:
        self.uow = uow

    async def execute(self, session_id: UUID) -> None:
        async with self.uow:
            await self.uow.auth.revoke_session(session_id, datetime.now(UTC))
            await self.uow.commit()
