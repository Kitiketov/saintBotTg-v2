from datetime import UTC, datetime

from app.modules.auth.application.ports.unit_of_work import AuthUnitOfWork

SESSION_CLEANUP_BATCH_SIZE = 1000


class CleanupSessions:
    def __init__(self, uow: AuthUnitOfWork) -> None:
        self.uow = uow

    async def execute(self) -> int:
        async with self.uow:
            removed = await self.uow.auth.remove_inactive_sessions(
                datetime.now(UTC), SESSION_CLEANUP_BATCH_SIZE
            )
            await self.uow.commit()
        return removed
