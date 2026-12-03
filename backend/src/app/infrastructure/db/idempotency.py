from uuid import UUID

from sqlalchemy import ForeignKey, String, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.idempotency import IdempotencyConflict, IdempotencyKey, IdempotencyRepository
from app.infrastructure.db.base import Base


class CreationRequestModel(Base):
    __tablename__ = "creation_requests"

    actor_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    scope: Mapped[str] = mapped_column(String(64), primary_key=True)
    key: Mapped[UUID] = mapped_column(primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    resource_id: Mapped[UUID]


class SqlAlchemyIdempotencyRepository(IdempotencyRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def reserve(
        self, actor: UUID, scope: str, attempt: IdempotencyKey, resource_id: UUID
    ) -> UUID | None:
        inserted = await self.session.scalar(
            insert(CreationRequestModel)
            .values(
                actor_id=actor,
                scope=scope,
                key=attempt.key,
                fingerprint=attempt.fingerprint,
                resource_id=resource_id,
            )
            .on_conflict_do_nothing(
                index_elements=[
                    CreationRequestModel.actor_id,
                    CreationRequestModel.scope,
                    CreationRequestModel.key,
                ]
            )
            .returning(CreationRequestModel.resource_id)
        )
        if inserted is not None:
            return None

        # A concurrent insert commits or rolls back before the unique check completes.
        existing = (
            await self.session.scalars(
                select(CreationRequestModel).where(
                    CreationRequestModel.actor_id == actor,
                    CreationRequestModel.scope == scope,
                    CreationRequestModel.key == attempt.key,
                )
            )
        ).one()
        if existing.fingerprint != attempt.fingerprint:
            raise IdempotencyConflict
        return existing.resource_id
