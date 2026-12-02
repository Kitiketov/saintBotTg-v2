import asyncio
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from pydantic import SecretStr
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from app.container_factory import create_container
from app.core.config import Settings
from app.di import AppContainer
from app.modules.rooms.application.use_cases.cancel_room import CancelRoom
from app.modules.rooms.application.use_cases.complete_room import CompleteRoom
from app.modules.rooms.application.use_cases.create_room import CreateRoom
from app.modules.rooms.application.use_cases.get_invitation import GetInvitation
from app.modules.rooms.application.use_cases.join_room import JoinRoom
from app.modules.rooms.application.use_cases.leave_room import LeaveRoom
from app.modules.rooms.application.use_cases.preview_invitation import PreviewInvitation
from app.modules.rooms.application.use_cases.promote_member import PromoteMember
from app.modules.rooms.application.use_cases.rotate_invitation import RotateInvitation
from app.modules.rooms.domain.entities.membership import MembershipStatus, Role
from app.modules.rooms.domain.entities.room import ExchangeType, RoomSettings, RoomStatus
from app.modules.rooms.domain.errors import InvitationNotFound, RoomConflict
from app.modules.rooms.infrastructure.persistence.models import (
    InvitationModel,
    MembershipModel,
    RoomAuditModel,
    RoomModel,
)
from app.modules.users.domain.entities.user import User
from app.modules.users.infrastructure.persistence.models import UserModel


@dataclass(frozen=True)
class RoomFixture:
    container: AppContainer
    engine: AsyncEngine
    room_id: UUID
    users: tuple[User, User, User]
    invitation_code: str


@pytest_asyncio.fixture
async def room() -> AsyncIterator[RoomFixture]:
    url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for rooms integration tests")
    settings = Settings(database_url=SecretStr(url), telegram_bot_username="SantaTestBot")
    container = create_container(settings)
    engine = container.get(AsyncEngine)
    first, second, third = (User(uuid4(), label) for label in ("First", "Second", "Third"))
    users = first, second, third
    now = datetime.now(UTC)
    try:
        async with engine.begin() as conn:
            await conn.execute(
                insert(UserModel),
                [
                    {
                        "id": user.id,
                        "display_name": user.display_name,
                        "created_at": now,
                        "updated_at": now,
                    }
                    for user in users
                ],
            )
        created = await container.get(CreateRoom).execute(
            first, "Room fixture", True, RoomSettings(None, None, "RUB", None, ExchangeType.SECRET)
        )
        invitation = await container.get(GetInvitation).execute(first.id, created.id)
        yield RoomFixture(container, engine, created.id, users, invitation.code)
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(delete(RoomModel).where(RoomModel.created_by == first.id))
                await conn.execute(delete(UserModel).where(UserModel.id.in_([u.id for u in users])))
        finally:
            await engine.dispose()


@pytest.mark.asyncio
async def test_concurrent_retries_join_once_and_concurrent_admin_departures_keep_an_admin(
    room: RoomFixture,
) -> None:
    first, second, third = room.users
    joined = await asyncio.gather(
        *(room.container.get(JoinRoom).execute(second.id, room.invitation_code) for _ in range(8))
    )
    second_member = joined[0].require_member(second.id)
    assert {result.require_member(second.id).id for result in joined} == {second_member.id}
    await room.container.get(JoinRoom).execute(third.id, room.invitation_code)
    await room.container.get(PromoteMember).execute(first.id, room.room_id, second_member.id)
    results = await asyncio.gather(
        *(room.container.get(LeaveRoom).execute(user.id, room.room_id) for user in (first, second)),
        return_exceptions=True,
    )
    assert results.count(None) == 1
    (failure,) = (result for result in results if isinstance(result, RoomConflict))
    assert failure.code == "last_admin"

    async with room.engine.connect() as conn:
        active_admins = await conn.scalar(
            select(func.count())
            .select_from(MembershipModel)
            .where(
                MembershipModel.room_id == room.room_id,
                MembershipModel.status == MembershipStatus.ACTIVE,
                MembershipModel.role == Role.ADMIN,
            )
        )
        changes = await conn.scalars(
            select(RoomAuditModel.action).where(RoomAuditModel.room_id == room.room_id)
        )
        assert active_admins == 1
        assert set(changes) == {"admin_promoted", "member_left"}


@pytest.mark.asyncio
async def test_expired_code_and_concurrent_rotation_leave_a_single_current_code(
    room: RoomFixture,
) -> None:
    first, second, _ = room.users
    async with room.engine.begin() as conn:
        await conn.execute(
            update(InvitationModel)
            .where(InvitationModel.room_id == room.room_id)
            .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
        )
    with pytest.raises(InvitationNotFound):
        await room.container.get(PreviewInvitation).execute(second.id, room.invitation_code)

    rotated = await asyncio.gather(
        *(room.container.get(RotateInvitation).execute(first.id, room.room_id) for _ in range(2))
    )
    assert rotated[0].code != rotated[1].code
    current = await room.container.get(GetInvitation).execute(first.id, room.room_id)
    (replaced,) = [invitation for invitation in rotated if invitation.code != current.code]
    with pytest.raises(InvitationNotFound):
        await room.container.get(JoinRoom).execute(second.id, replaced.code)
    preview = await room.container.get(PreviewInvitation).execute(second.id, current.code)
    assert preview.can_join


@pytest.mark.asyncio
async def test_active_room_rejects_join_and_cancel_but_keeps_departed_membership(
    room: RoomFixture,
) -> None:
    first, second, third = room.users
    joined = await room.container.get(JoinRoom).execute(second.id, room.invitation_code)
    member = joined.require_member(second.id)
    # B4 will own the transition into active status. Seed it to verify the B2 transitions out.
    async with room.engine.begin() as conn:
        await conn.execute(
            update(RoomModel)
            .where(RoomModel.id == room.room_id)
            .values(status=RoomStatus.ACTIVE, started_at=datetime.now(UTC))
        )
    with pytest.raises(RoomConflict, match="registration is closed"):
        await room.container.get(JoinRoom).execute(third.id, room.invitation_code)
    with pytest.raises(RoomConflict):
        await room.container.get(CancelRoom).execute(first.id, room.room_id)

    await room.container.get(LeaveRoom).execute(second.id, room.room_id)
    async with room.engine.connect() as conn:
        record = (
            await conn.execute(
                select(MembershipModel.status, MembershipModel.left_at).where(
                    MembershipModel.id == member.id
                )
            )
        ).one()
        assert record.status == MembershipStatus.LEFT
        assert record.left_at is not None
    completed = await room.container.get(CompleteRoom).execute(first.id, room.room_id)
    assert completed.status is RoomStatus.COMPLETED
