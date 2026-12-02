from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import and_, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.infrastructure.persistence.models import UserIdentityModel
from app.modules.notifications.application.ports.jobs import JobQueue
from app.modules.notifications.domain.job import Delivery, Event, Job, JobStatus
from app.modules.notifications.infrastructure.persistence.models import (
    NotificationJobModel,
    TelegramChannelModel,
    TelegramDispatchModel,
)

MAX_ATTEMPTS = 8
LEASE_TIME = timedelta(seconds=60)
BROADCAST_INTERVAL = timedelta(milliseconds=50)
CHAT_INTERVAL = timedelta(seconds=1)


class SqlAlchemyJobQueue(JobQueue):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _dispatch_lock(self) -> TelegramDispatchModel:
        return (
            await self.session.scalars(
                select(TelegramDispatchModel).where(TelegramDispatchModel.id == 1).with_for_update()
            )
        ).one()

    async def claim(self, now: datetime) -> Job | None:
        dispatch = await self._dispatch_lock()
        if dispatch.next_send_at > now:
            return None

        result = await self.session.execute(
            select(NotificationJobModel, UserIdentityModel.provider_subject)
            .outerjoin(
                UserIdentityModel,
                and_(
                    NotificationJobModel.user_id == UserIdentityModel.user_id,
                    UserIdentityModel.provider == "telegram",
                ),
            )
            .outerjoin(
                TelegramChannelModel, TelegramChannelModel.user_id == NotificationJobModel.user_id
            )
            .where(
                or_(
                    and_(
                        NotificationJobModel.status == JobStatus.PENDING,
                        NotificationJobModel.next_attempt_at <= now,
                    ),
                    and_(
                        NotificationJobModel.status == JobStatus.SENDING,
                        NotificationJobModel.locked_until <= now,
                    ),
                ),
                or_(
                    TelegramChannelModel.user_id.is_(None), TelegramChannelModel.next_send_at <= now
                ),
            )
            .order_by(NotificationJobModel.next_attempt_at, NotificationJobModel.id)
            .limit(1)
            .with_for_update(of=NotificationJobModel, skip_locked=True)
        )
        row = result.first()
        if row is None:
            return None
        model, telegram_subject = row
        if telegram_subject is None or model.attempts >= MAX_ATTEMPTS:
            model.status = JobStatus.FAILED
            model.last_error = (
                "no_telegram_identity" if telegram_subject is None else "lease_expired"
            )
            model.lease_token = None
            model.locked_until = None
            return None

        chat_id = int(telegram_subject)
        dispatch.next_send_at = now + BROADCAST_INTERVAL
        await self.session.execute(
            insert(TelegramChannelModel)
            .values(
                user_id=model.user_id,
                chat_id=chat_id,
                next_send_at=now + CHAT_INTERVAL,
                updated_at=now,
            )
            .on_conflict_do_update(
                index_elements=[TelegramChannelModel.user_id],
                set_={"next_send_at": now + CHAT_INTERVAL},
            )
        )
        token = uuid4()
        model.status = JobStatus.SENDING
        model.attempts += 1
        model.lease_token = token
        model.locked_until = now + LEASE_TIME
        return Job(model.id, model.user_id, Event(model.event), chat_id, model.attempts, token)

    async def finish(self, job: Job, delivery: Delivery, now: datetime) -> bool:
        # Rate-limit feedback from Telegram applies to every worker using this bot.
        dispatch = await self._dispatch_lock() if delivery.retry_after is not None else None
        model = await self.session.scalar(
            select(NotificationJobModel)
            .where(
                NotificationJobModel.id == job.id,
                NotificationJobModel.status == JobStatus.SENDING,
                NotificationJobModel.lease_token == job.lease_token,
                NotificationJobModel.locked_until > now,
            )
            .with_for_update()
        )
        if model is None:
            return False
        model.locked_until = None
        model.lease_token = None
        model.last_error = delivery.error
        if delivery.error is None:
            model.status = JobStatus.SENT
            model.sent_at = now
        elif delivery.retryable and model.attempts < MAX_ATTEMPTS:
            model.status = JobStatus.PENDING
            backoff = min(5 * 2 ** (model.attempts - 1), 900)
            model.next_attempt_at = now + timedelta(seconds=max(backoff, delivery.retry_after or 0))
        else:
            model.status = JobStatus.FAILED

        if dispatch is not None and delivery.retry_after is not None:
            dispatch.next_send_at = max(
                dispatch.next_send_at,
                now + timedelta(seconds=delivery.retry_after),
            )
        if delivery.error in (None, "chat_unavailable"):
            await self.session.execute(
                update(TelegramChannelModel)
                .where(TelegramChannelModel.user_id == job.user_id)
                .values(reachable=delivery.error is None, updated_at=now)
            )
        return True
