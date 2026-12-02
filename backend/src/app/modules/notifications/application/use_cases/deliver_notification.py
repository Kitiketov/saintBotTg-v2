from datetime import UTC, datetime

from app.modules.notifications.application.ports.jobs import JobsUnitOfWork, NotificationSender


class DeliverNotification:
    def __init__(self, uow: JobsUnitOfWork, sender: NotificationSender) -> None:
        self.uow = uow
        self.sender = sender

    async def execute(self) -> bool:
        async with self.uow:
            job = await self.uow.queue.claim(datetime.now(UTC))
            await self.uow.commit()
        if job is None:
            return False

        delivery = await self.sender.send(job)
        async with self.uow:
            await self.uow.queue.finish(job, delivery, datetime.now(UTC))
            await self.uow.commit()
        return True
