from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.domain.entities.telegram_identity import public_telegram_username
from app.modules.auth.infrastructure.persistence.telegram_profile import telegram_username_for_user
from app.modules.rooms.application.ports.assignments import AssignmentsRepository
from app.modules.rooms.domain.entities.assignment import Assignment
from app.modules.rooms.domain.errors import RoomNotFound
from app.modules.rooms.infrastructure.persistence.assignment import AssignmentModel
from app.modules.rooms.infrastructure.persistence.models import MembershipModel
from app.modules.users.domain.entities.user import User
from app.modules.users.infrastructure.persistence.models import UserModel


class SqlAlchemyAssignmentsRepository(AssignmentsRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, room_id: UUID, pairs: tuple[tuple[UUID, UUID], ...]) -> None:
        await self.session.execute(
            insert(AssignmentModel),
            [
                {
                    "id": uuid4(),
                    "room_id": room_id,
                    "giver_membership_id": giver,
                    "recipient_membership_id": recipient,
                }
                for giver, recipient in pairs
            ],
        )

    async def for_giver(self, room_id: UUID, membership_id: UUID) -> Assignment:
        row = await self.session.scalar(
            select(AssignmentModel).where(
                AssignmentModel.room_id == room_id,
                AssignmentModel.giver_membership_id == membership_id,
            )
        )
        if row is None:
            raise RoomNotFound
        return Assignment(row.id, row.recipient_membership_id, row.revealed_at, row.gift_ready_at)

    async def reveal(self, assignment_id: UUID, now: datetime) -> None:
        await self.session.execute(
            update(AssignmentModel)
            .where(AssignmentModel.id == assignment_id)
            .values(revealed_at=now)
        )

    async def set_ready(self, assignment_id: UUID, at: datetime | None) -> None:
        await self.session.execute(
            update(AssignmentModel)
            .where(AssignmentModel.id == assignment_id)
            .values(gift_ready_at=at)
        )

    async def recipient(self, membership_id: UUID) -> User:
        row = (
            await self.session.execute(
                select(UserModel.id, UserModel.display_name, telegram_username_for_user())
                .join(MembershipModel, MembershipModel.user_id == UserModel.id)
                .where(MembershipModel.id == membership_id)
            )
        ).one()
        user_id, name, username = row
        return User(user_id, name, public_telegram_username(username))
